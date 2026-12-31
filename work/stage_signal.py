#!/usr/bin/env python3
"""Stage SIGNAL: route all remaining low-current nets at 0.25 mm with short B.Cu jumpers."""
import sys, json, math, time
sys.path.insert(0, 'work')
from grid_router import GridRouter, cell_of, NX, POWER_NETS
from shapely.geometry import Polygon, LineString, Point, box

GEO = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_power.json'
DRC = sys.argv[2] if len(sys.argv) > 2 else 'work/drc_after_power.json'
OUT = sys.argv[3] if len(sys.argv) > 3 else 'work/stage_signal.json'

r = GridRouter(GEO)
items = []
log = []

def pad_poly(p):
    if p.get('poly'):
        poly = Polygon(p['poly'])
        if not poly.is_valid: poly = poly.buffer(0)
        return poly
    return box(p['x']-p['w']/2, p['y']-p['h']/2, p['x']+p['w']/2, p['y']+p['h']/2)

# nets still unconnected from DRC
drc = json.load(open(DRC))
un_nets = set()
for u in drc['unconnected_items']:
    for it in u['items']:
        desc = it['description']
        if '[/' in desc:
            un_nets.add('/' + desc.split('[/')[1].split(']')[0])
un_nets.discard('/GND')
print('unconnected nets', len(un_nets))

# Pre-place IC escape stubs (reserve fan-out from fine-pitch pins)
import os
STUB_FILE = 'work/escapes.json'
stub_pads = {}
if os.path.exists(STUB_FILE):
    esc = json.load(open(STUB_FILE))
    for s in esc['stubs']:
        items.append({'type': 'track', 'net': s['net'], 'layer': 0, 'width': s['width'],
                      'a': s['a'], 'b': s['b']})
        r.tracks.append({'net': s['net'], 'layer': 0, 'width': s['width'],
                         'a': s['a'], 'b': s['b']})
        r.add_track_to_grids(s['net'], 0, s['a'], s['b'], s['width'])
        if 'ref' in s:
            stub_pads[(s['ref'], s['pin'])] = (s['b'][0], s['b'][1], 0)
    print('loaded escape stubs', len(esc['stubs']))

FAN_FILE = 'work/u3_fanout.json'
if os.path.exists(FAN_FILE):
    fan = json.load(open(FAN_FILE))
    for it in fan['new_items']:
        if it['type'] == 'track':
            items.append(it)
            r.tracks.append({'net': it['net'], 'layer': it['layer'], 'width': it['width'],
                             'a': it['a'], 'b': it['b']})
            r.add_track_to_grids(it['net'], it['layer'], it['a'], it['b'], it['width'])
        else:
            items.append(it)
            r.vias.append({'net': it['net'], 'p': it['p'], 'size': it['size'], 'drill': it['drill']})
            r.add_via_to_grids(it['net'], it['p'], it['size'], it['drill'])
    fan_anchors = {'7': (174.04, 140.64, 1), '8': (175.0, 140.62, 1), '9': (175.66, 140.5, 1),
                   '10': (176.28, 140.7, 1), '11': (176.94, 140.62, 1), '12': (178.8, 139.82, 0)}
    for pin, anc in fan_anchors.items():
        stub_pads[('U3', pin)] = anc
    print('loaded u3 fanout', len(fan['new_items']))


stub_pad_centers = set()
for _p in r.pads:
    if (_p['ref'], _p['pin']) in stub_pads:
        stub_pad_centers.add((round(_p['x'], 3), round(_p['y'], 3)))

# Build per-net copper items with layer sets and geometry
def build_net(net):
    its = []
    for p in r.pads:
        if p['net'] != net: continue
        layers = {0, 2} if p['through'] else ({0} if p['layer'] == 0 else {2})
        anc = [stub_pads.get((p['ref'], p['pin']), (p['x'], p['y'], 0))]
        its.append({'kind': 'pad', 'layers': layers, 'geom': pad_poly(p),
                    'anchors': anc, 'label': p['ref'] + '.' + p['pin']})
    for t in r.tracks:
        if t['net'] != net: continue
        layers = {0 if t['layer'] == 0 else 2}
        lr = 0 if t['layer'] == 0 else 1
        anc_t = []
        for ep in (t['a'], t['b']):
            if (round(ep[0], 3), round(ep[1], 3)) in stub_pad_centers: continue
            anc_t.append((ep[0], ep[1], lr))
        its.append({'kind': 'track', 'layers': layers,
                    'geom': LineString([t['a'], t['b']]).buffer(t['width'] / 2.0),
                    'anchors': anc_t, 'label': 'track'})
    for v in r.vias:
        if v['net'] != net: continue
        its.append({'kind': 'via', 'layers': {0, 2}, 'geom': Point(v['p']).buffer(v['size'] / 2.0),
                    'anchors': [(v['p'][0], v['p'][1], 1)], 'label': 'via'})
    # union-find with layer overlap and geometry intersection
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
        # dedupe anchors
        seen = set(); ua = []
        for a in anchors:
            k = (round(a[0], 3), round(a[1], 3), a[2])
            if k not in seen:
                seen.add(k); ua.append(a)
        comp_list.append({'anchors': ua, 'labels': [it['label'] for it in its_c if it['kind'] == 'pad']})
    return comp_list

def try_route(net, a, b, vc=0.5, bp=2.0, tl=15.0, start_layers=(0,), goal_layers=(0,)):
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

PRIORITY = ['/3V3', '/VREF_3V0', '/5V_AUX', '/I_PV_SENSE', '/PV_SENSE', '/TEMP_SENSE', '/EF_OUT',
            '/U4_VCAP', '/LO', '/Q2_G', '/SWCLK', '/DBG_TX', '/LM5116_EN', '/BAT_DIV', '/VCC', '/HB',
            '/VCCX_5V', '/AUX_PG', '/BATOUT_SENSE', '/EF_EN', '/EF_PG', '/COMP', '/LM_FB']
_porder = {n: i for i, n in enumerate(PRIORITY)}
nets_sorted = sorted(un_nets, key=lambda n: (_porder.get(n, 999), len(build_net(n))))
t0 = time.time()
fail_nets = {}
for ni, net in enumerate(nets_sorted):
    comps = build_net(net)
    if len(comps) <= 1:
        continue
    routed = 0
    while len(comps) > 1:
        # find closest anchor pair across components
        best = None
        pairs = []
        for i in range(len(comps)):
            for j in range(i + 1, len(comps)):
                for a in comps[i]['anchors']:
                    for b in comps[j]['anchors']:
                        d = math.hypot(a[0] - b[0], a[1] - b[1])
                        pairs.append((d, i, j, a, b))
        pairs.sort(key=lambda x: x[0])
        res = None
        chosen = None
        for d, i, j, a, b in pairs[:4]:
            res, err = try_route(net, a[:2], b[:2], start_layers=(a[2],), goal_layers=(b[2],))
            if res is not None:
                chosen = (i, j, a, b, d); break
        if res is None:
            # single quick retry with different via policy
            for vc, bp in ((0.3, 3.0),):
                for d, i, j, a, b in pairs[:1]:
                    res, err = try_route(net, a[:2], b[:2], vc=vc, bp=bp, tl=5.0, start_layers=(a[2],), goal_layers=(b[2],))
                    if res is not None:
                        chosen = (i, j, a, b, d); break
        if res is None:
            print(f'FAIL {net}: no route between {len(comps)} comps; closest {pairs[0][:1]} {err}')
            fail_nets[net] = f'{len(comps)} comps left'
            break
        i, j, a, b, d = chosen
        add_res(net, res)
        routed += 1
        # merge comps j into i; add path endpoints as anchors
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
    L = sum(math.hypot(it['b'][0]-it['a'][0], it['b'][1]-it['a'][1]) for it in items if it['net'] == net and it['type'] == 'track')
    bl = sum(math.hypot(it['b'][0]-it['a'][0], it['b'][1]-it['a'][1]) for it in items if it['net'] == net and it['type'] == 'track' and it['layer'] == 2)
    nv = sum(1 for it in items if it['net'] == net and it['type'] == 'via')
    print(f'[{ni+1}/{len(nets_sorted)}] {net}: routed {routed} links len {L:.1f} Bcu {bl:.1f} vias {nv} t {time.time()-t0:.0f}s', flush=True)
    json.dump({'new_items': items, 'failures': fail_nets}, open(OUT, 'w'), indent=1)

json.dump({'new_items': items, 'failures': fail_nets}, open(OUT, 'w'), indent=1)
print('wrote', OUT, 'items', len(items), 'fail nets', len(fail_nets), 'elapsed', round(time.time()-t0, 1))
