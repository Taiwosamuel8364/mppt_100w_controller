#!/usr/bin/env python3
"""Second-pass router: connect remaining unconnected nets on current board geometry."""
import sys, json, math, time
sys.path.insert(0, 'work')
from grid_router import GridRouter, cell_of, NX, POWER_NETS
from shapely.geometry import Polygon, LineString, Point, box

GEO = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_sig.json'
DRC = sys.argv[2] if len(sys.argv) > 2 else 'work/test_sig_drc.json'
OUT = sys.argv[3] if len(sys.argv) > 3 else 'work/stage_signal2.json'

r = GridRouter(GEO)
items = []
log = []

def pad_poly(p):
    if p.get('poly'):
        poly = Polygon(p['poly'])
        if not poly.is_valid: poly = poly.buffer(0)
        return poly
    return box(p['x']-p['w']/2, p['y']-p['h']/2, p['x']+p['w']/2, p['y']+p['h']/2)

drc = json.load(open(DRC))
un_nets = set()
for u in drc['unconnected_items']:
    for it in u['items']:
        if '[/' in it['description']:
            un_nets.add('/' + it['description'].split('[/')[1].split(']')[0])
un_nets.discard('/GND')
print('unconnected nets', len(un_nets), sorted(un_nets))

# precompute same-net track/via intersection with pads per net
pad_touched = {}
for p in r.pads:
    pp = pad_poly(p).buffer(0.02); net = p['net']; hit = False
    for t in r.tracks:
        if t['net'] != net: continue
        if LineString([t['a'], t['b']]).intersects(pp): hit = True; break
    if not hit:
        for v in r.vias:
            if v['net'] != net: continue
            if Point(v['p']).buffer(v['size']/2).intersects(pp): hit = True; break
    pad_touched[(p['ref'], p['pin'], net)] = hit

def build_net(net):
    its = []
    for p in r.pads:
        if p['net'] != net: continue
        layers = {0, 2} if p['through'] else ({0} if p['layer'] == 0 else {2})
        anc = [] if pad_touched[(p['ref'], p['pin'], net)] else [(p['x'], p['y'], 0 if p['layer'] == 0 else (1 if p['layer'] == 2 else 0))]
        its.append({'kind': 'pad', 'layers': layers, 'geom': pad_poly(p),
                    'anchors': anc, 'label': p['ref'] + '.' + p['pin']})
    for t in r.tracks:
        if t['net'] != net: continue
        lr = 0 if t['layer'] == 0 else 1
        its.append({'kind': 'track', 'layers': {0 if t['layer'] == 0 else 2},
                    'geom': LineString([t['a'], t['b']]).buffer(t['width'] / 2.0),
                    'anchors': [(t['a'][0], t['a'][1], lr), (t['b'][0], t['b'][1], lr)], 'label': 'track'})
    for v in r.vias:
        if v['net'] != net: continue
        its.append({'kind': 'via', 'layers': {0, 2}, 'geom': Point(v['p']).buffer(v['size'] / 2.0),
                    'anchors': [(v['p'][0], v['p'][1], 1)], 'label': 'via'})
    n = len(its)
    par = list(range(n))
    def find(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: par[rb] = ra
    geoms = [it['geom'].buffer(0.02) for it in its]
    for i in range(n):
        for j in range(i + 1, n):
            if not (its[i]['layers'] & its[j]['layers']): continue
            if geoms[i].intersects(geoms[j]): union(i, j)
    comps = {}
    for i, it in enumerate(its):
        comps.setdefault(find(i), []).append(it)
    comp_list = []
    for its_c in comps.values():
        anchors = []
        for it in its_c:
            anchors.extend(it['anchors'])
        seen = set(); ua = []
        for a in anchors:
            k = (round(a[0], 3), round(a[1], 3), a[2])
            if k not in seen:
                seen.add(k); ua.append(a)
        if ua:
            comp_list.append({'anchors': ua, 'labels': [it['label'] for it in its_c if it['kind'] == 'pad']})
    return comp_list

def try_route(net, a, b, vc=0.5, bp=2.0, tl=6.0, start_layers=(0,), goal_layers=(0,)):
    kind = 'thin_power' if net in POWER_NETS else 'signal'
    res, err = r.route_pair(net, a, b, kind=kind, width=0.25, via_cost=vc,
                            time_limit=tl, power_via=False, b_penalty=bp,
                            start_layers=start_layers, goal_layers=goal_layers)
    return res, err

def add_res(net, res):
    for it in res:
        items.append(it)
        if it['type'] == 'track':
            r.add_track_to_grids(it['net'], it['layer'], it['a'], it['b'], it['width'])
        else:
            r.add_via_to_grids(it['net'], it['p'], it['size'], it['drill'])

_cache = {}
def _count(n):
    if n not in _cache:
        _cache[n] = len(build_net(n))
    return _cache[n]
# sort by number of DRC unconnected items per net (fast)
_un_count = {}
for u in drc['unconnected_items']:
    for it in u['items']:
        if '[/' in it['description']:
            nn = '/' + it['description'].split('[/')[1].split(']')[0]
            _un_count[nn] = _un_count.get(nn, 0) + 1
nets_sorted = sorted(un_nets, key=lambda n: _un_count.get(n, 99))
t0 = time.time(); fail_nets = {}
for ni, net in enumerate(nets_sorted):
    if net in _cache:
        comps = _cache.pop(net)
    else:
        comps = build_net(net)
    if len(comps) <= 1:
        continue
    routed = 0
    while len(comps) > 1:
        pairs = []
        for i in range(len(comps)):
            for j in range(i + 1, len(comps)):
                for a in comps[i]['anchors']:
                    for b in comps[j]['anchors']:
                        d = math.hypot(a[0] - b[0], a[1] - b[1])
                        pairs.append((d, i, j, a, b))
        pairs.sort(key=lambda x: x[0])
        res = None; chosen = None
        for d, i, j, a, b in pairs[:3]:
            res, err = try_route(net, a[:2], b[:2], start_layers=(a[2],), goal_layers=(b[2],))
            if res is not None:
                chosen = (i, j, a, b, d); break
        if res is None:
            for vc, bp in ((0.3, 1.0), (1.0, 0.5)):
                for d, i, j, a, b in pairs[:2]:
                    res, err = try_route(net, a[:2], b[:2], vc=vc, bp=bp, tl=4.0, start_layers=(a[2],), goal_layers=(b[2],))
                    if res is not None:
                        chosen = (i, j, a, b, d); break
                if res is not None: break
        if res is None:
            print(f'FAIL {net}: {len(comps)} comps left; closest {pairs[0][0]:.1f} {err}', flush=True)
            fail_nets[net] = f'{len(comps)} comps left'
            break
        i, j, a, b, d = chosen
        add_res(net, res); routed += 1
        new_anchors = list(comps[i]['anchors'])
        for it in res:
            if it['type'] == 'track':
                lr = 0 if it['layer'] == 0 else 1
                new_anchors.append((it['a'][0], it['a'][1], lr)); new_anchors.append((it['b'][0], it['b'][1], lr))
        new_anchors.extend(comps[j]['anchors'])
        seen = set(); ua = []
        for aa in new_anchors:
            k = (round(aa[0], 3), round(aa[1], 3), aa[2])
            if k not in seen:
                seen.add(k); ua.append(aa)
        comps[i] = {'anchors': ua, 'labels': comps[i]['labels'] + comps[j]['labels']}
        comps.pop(j)
    print(f'[{ni+1}/{len(nets_sorted)}] {net}: routed {routed} links t {time.time()-t0:.0f}s', flush=True)
    json.dump({'new_items': items, 'failures': fail_nets}, open(OUT, 'w'), indent=1)

json.dump({'new_items': items, 'failures': fail_nets}, open(OUT, 'w'), indent=1)
print('wrote', OUT, 'items', len(items), 'fail nets', len(fail_nets), 'elapsed', round(time.time()-t0, 1))
