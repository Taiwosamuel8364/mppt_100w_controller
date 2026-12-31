#!/usr/bin/env python3
"""Connect each DRC unconnected pair directly using current board geometry."""
import sys, json, math, re, time
sys.path.insert(0, 'work')
from grid_router import GridRouter, cell_of, NX, POWER_NETS
from shapely.geometry import Polygon, LineString, Point, box

GEO = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_sig.json'
DRC = sys.argv[2] if len(sys.argv) > 2 else 'work/test_sig_drc.json'
OUT = sys.argv[3] if len(sys.argv) > 3 else 'work/pairs_fix.json'

geo = json.load(open(GEO))
drc = json.load(open(DRC))
r = GridRouter(GEO)

def pad_poly(p):
    if p.get('poly'):
        poly = Polygon(p['poly'])
        if not poly.is_valid: poly = poly.buffer(0)
        return poly
    return box(p['x']-p['w']/2, p['y']-p['h']/2, p['x']+p['w']/2, p['y']+p['h']/2)

pads_by_ref = {(p['ref'], p['pin']): p for p in geo['pads']}
tracks = geo['tracks']; vias = geo['vias']

def parse_net(desc):
    m = re.search(r'\[(/[^\]]+)\]', desc)
    return m.group(1) if m else None

def find_item(it):
    desc = it['description']; pos = it['pos']; net = parse_net(desc)
    x, y = pos['x'], pos['y']
    if desc.startswith('Pad ') or desc.startswith('PTH pad '):
        m = re.match(r'(?:PTH )?[Pp]ad (\S+) \[[^\]]+\] of (\S+) on', desc)
        if m:
            pin, ref = m.group(1), m.group(2)
            p = pads_by_ref.get((ref, pin))
            if p is None:
                # try pos match
                best = None
                for pp in geo['pads']:
                    if pp['ref'] == ref and pp['net'] == net:
                        d = math.hypot(pp['x']-x, pp['y']-y)
                        if best is None or d < best[0]: best = (d, pp)
                p = best[1] if best else None
            if p:
                return {'kind': 'pad', 'net': net, 'layer': 0 if p['layer'] == 0 or p['through'] else 2,
                        'pts': [(p['x'], p['y'], 0)], 'label': desc}
    if desc.startswith('Track '):
        m = re.search(r'length ([\d.]+) mm', desc)
        L = float(m.group(1)) if m else None
        m2 = re.search(r'on ([FB])\.Cu', desc)
        layer = 0 if (m2 and m2.group(1) == 'F') else 2
        cands = []
        for t in tracks:
            if t['net'] != net or (0 if t['layer'] == 0 else 2) != layer: continue
            l = math.hypot(t['b'][0]-t['a'][0], t['b'][1]-t['a'][1])
            if L is not None and abs(l - L) > 0.02: continue
            # KiCad DRC track pos is the start endpoint
            d = math.hypot(t['a'][0]-x, t['a'][1]-y)
            cands.append((d, t))
        if cands:
            cands.sort(key=lambda c: c[0])
            t = cands[0][1]
            lr = 0 if layer == 0 else 1
            return {'kind': 'track', 'net': net, 'layer': layer,
                    'pts': [(t['a'][0], t['a'][1], lr), (t['b'][0], t['b'][1], lr)], 'label': desc,
                    'geom': LineString([t['a'], t['b']])}
    if desc.startswith('Via '):
        best = None
        for v in vias:
            if v['net'] != net: continue
            d = math.hypot(v['p'][0]-x, v['p'][1]-y)
            if best is None or d < best[0]: best = (d, v)
        if best and best[0] < 0.05:
            v = best[1]
            return {'kind': 'via', 'net': net, 'layer': 2,
                    'pts': [(v['p'][0], v['p'][1], 1)], 'label': desc}
    return None

items_out = []
log = []
fail = []
t0 = time.time()
pairs = []
for u in drc['unconnected_items']:
    if len(u['items']) != 2: continue
    a = find_item(u['items'][0]); b = find_item(u['items'][1])
    if a is None or b is None:
        fail.append(('parse', u['items'][0]['description'], u['items'][1]['description'])); continue
    if a['net'] == '/GND' or b['net'] == '/GND': continue
    pairs.append((a, b))

print('pairs to route', len(pairs))
for idx, (a, b) in enumerate(pairs):
    net = a['net']
    kind = 'thin_power' if net in POWER_NETS else 'signal'
    # candidate point combos sorted by distance
    combos = []
    for pa in a['pts']:
        for pb in b['pts']:
            combos.append((math.hypot(pa[0]-pb[0], pa[1]-pb[1]), pa, pb))
    combos.sort(key=lambda c: c[0])
    res = None; chosen = None
    for d, pa, pb in combos[:6]:
        rres, err = r.route_pair(net, pa[:2], pb[:2], kind=kind, width=0.25,
                                 via_cost=0.5, time_limit=8.0, power_via=False, b_penalty=2.0,
                                 start_layers=(pa[2],), goal_layers=(pb[2],))
        if rres is not None:
            res = rres; chosen = (pa, pb, d); break
    if res is None:
        # retry with other policy on closest combo
        d, pa, pb = combos[0]
        rres, err = r.route_pair(net, pa[:2], pb[:2], kind=kind, width=0.25,
                                 via_cost=0.2, time_limit=8.0, power_via=False, b_penalty=1.0,
                                 start_layers=(pa[2],), goal_layers=(pb[2],))
        if rres is not None:
            res = rres; chosen = (pa, pb, d)
    if res is None:
        print(f'FAIL {idx} {net}: {a["label"][:45]} || {b["label"][:45]} closest {combos[0][0]:.1f} {err}', flush=True)
        fail.append((net, a['label'], b['label'])); continue
    for it in res:
        items_out.append(it)
        if it['type'] == 'track':
            r.add_track_to_grids(it['net'], it['layer'], it['a'], it['b'], it['width'])
        else:
            r.add_via_to_grids(it['net'], it['p'], it['size'], it['drill'])
    L = sum(math.hypot(t['b'][0]-t['a'][0], t['b'][1]-t['a'][1]) for t in res if t['type'] == 'track')
    nv = sum(1 for t in res if t['type'] == 'via')
    print(f'OK {idx} {net}: {a["label"][:35]} || {b["label"][:35]} len {L:.1f} vias {nv} t {time.time()-t0:.0f}s', flush=True)
    json.dump({'new_items': items_out, 'failures': fail}, open(OUT, 'w'), indent=1)

json.dump({'new_items': items_out, 'failures': fail}, open(OUT, 'w'), indent=1)
print('done items', len(items_out), 'fail', len(fail))
for f in fail: print(' FAIL', f)
