#!/usr/bin/env python3
"""Generate 0.25mm outward escape stubs for IC pads on unconnected nets (reserve fan-out)."""
import sys, json, math
sys.path.insert(0, 'work')
from validate_items import load_obstacles, required_clearance, pad_poly
from shapely.geometry import LineString, Point, box
from shapely.strtree import STRtree
from grid_router import GridRouter, cell_of, NX, POWER_NETS

GEO = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_p1.json'
DRC = sys.argv[2] if len(sys.argv) > 2 else 'work/drc_p1.json'
OUT = sys.argv[3] if len(sys.argv) > 3 else 'work/escapes.json'
W = 0.25

geo = json.load(open(GEO))
drc = json.load(open(DRC))
un = set()
for u in drc['unconnected_items']:
    for it in u['items']:
        if '[/' in it['description']:
            un.add('/' + it['description'].split('[/')[1].split(']')[0])
un.discard('/GND')

r = GridRouter(GEO)
obs, holes = load_obstacles(geo)
trees = {l: STRtree([o[1] for o in obs[l]]) for l in (0, 2)}

# group pads by ref
by_ref = {}
for p in geo['pads']:
    by_ref.setdefault(p['ref'], []).append(p)

def existing_connection(p):
    net = p['net']; pp = pad_poly(p)
    for t in geo['tracks']:
        if t['net'] != net: continue
        if LineString([t['a'], t['b']]).intersects(pp.buffer(0.02)): return True
    for v in geo['vias']:
        if v['net'] != net: continue
        if Point(v['p']).buffer(v['size']/2).intersects(pp.buffer(0.02)): return True
    return False

def seg_ok(net, a, b, accepted):
    line = LineString([a, b]); half = W / 2.0
    # existing obstacles layer 0
    for ci in trees[0].query(line.buffer(half + 0.45)):
        onet, og, okind, oref, ox, oy = obs[0][int(ci)]
        if onet == net: continue
        gap = line.distance(og) - half
        if gap < required_clearance(net, onet) - 1e-4:
            return False, (onet, okind, oref, round(gap, 3))
    # accepted stubs (all on F.Cu)
    for onet, oline in accepted:
        if onet == net: continue
        gap = line.distance(oline) - half - half
        if gap < required_clearance(net, onet) - 1e-4:
            return False, (onet, 'stub', round(gap, 3))
    return True, None

cands = []
for ref, pads in by_ref.items():
    if not ref.startswith('U') or len(pads) < 4:
        continue
    cx = sum(p['x'] for p in pads) / len(pads)
    cy = sum(p['y'] for p in pads) / len(pads)
    for p in pads:
        if p['net'] not in un: continue
        if p.get('through'): continue
        if existing_connection(p): continue
        if ref == 'U3' and str(p['pin']) in ('7','8','9','10','11','12'): continue
        dx, dy = p['x'] - cx, p['y'] - cy
        if abs(dx) >= abs(dy):
            d = (1.0 if dx > 0 else -1.0, 0.0)
            ext = p['w'] / 2.0
        else:
            d = (0.0, 1.0 if dy > 0 else -1.0)
            ext = p['h'] / 2.0
        for extra in (0.95, 0.75, 0.55, 0.40):
            a = (round(p['x'], 4), round(p['y'], 4))
            b = (round(p['x'] + d[0] * (ext + extra), 4), round(p['y'] + d[1] * (ext + extra), 4))
            # endpoint must be in free grid
            kind = 'thin_power' if p['net'] in POWER_NETS else 'signal'
            freeF, _, _ = r.free_mask(p['net'], kind, W)
            i, j = cell_of(*b)
            if not freeF[j * NX + i]: continue
            ok, why = seg_ok(p['net'], a, b, [(s['net'], LineString([s['a'], s['b']])) for s in cands])
            if ok:
                cands.append({'net': p['net'], 'layer': 0, 'width': W,
                              'a': [a[0], a[1]], 'b': [b[0], b[1]],
                              'ref': ref, 'pin': p['pin'], 'note': 'IC escape stub'})
                break
        else:
            print('REJECT', ref, p['pin'], p['net'], 'at', round(p['x'], 2), round(p['y'], 2), 'last', why)

json.dump({'stubs': cands}, open(OUT, 'w'), indent=1)
print('accepted stubs', len(cands))
for s in cands:
    print(' ', s['ref'] + '.' + s['pin'], s['net'], s['a'], '->', s['b'])
