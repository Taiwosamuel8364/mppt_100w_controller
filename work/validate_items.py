#!/usr/bin/env python3
"""Exact clearance / via-in-pad validator for proposed new items against a board geo."""
import json, sys, math
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union
from shapely.strtree import STRtree

POWER_NETS = {'/BUCK_VIN', '/SW', '/VOUT', '/PV_IN', '/PV_PROT', '/BAT_PROT', '/Q2_SRC'}

def pad_poly(p):
    if p.get('poly'):
        poly = Polygon(p['poly'])
        if not poly.is_valid: poly = poly.buffer(0)
        return poly
    return box(p['x']-p['w']/2, p['y']-p['h']/2, p['x']+p['w']/2, p['y']+p['h']/2)

def load_obstacles(geo):
    """Return per-layer list of (net, geom, kind, ref, hole_r, hole_xy)."""
    obs = {0: [], 2: []}
    holes = []
    for p in geo['pads']:
        poly = pad_poly(p)
        layers = [0, 2] if p['through'] else [p['layer']]
        for l in layers:
            obs[l].append((p['net'], poly, 'pad', p['ref'] + '.' + p['pin'], p['x'], p['y']))
        if p['through'] and p.get('drill', 0) > 0:
            holes.append((p['x'], p['y'], p['drill'] / 2.0, p['net']))
    for t in geo['tracks']:
        l = 0 if t['layer'] == 0 else 2
        g = LineString([t['a'], t['b']]).buffer(t['width'] / 2.0)
        obs[l].append((t['net'], g, 'track', f"{t['width']}mm@{t['a']}", t['a'][0], t['a'][1]))
    for v in geo['vias']:
        disc = Point(v['p']).buffer(v['size'] / 2.0)
        for l in (0, 2):
            obs[l].append((v['net'], disc, 'via', str(v['p']), v['p'][0], v['p'][1]))
        holes.append((v['p'][0], v['p'][1], v['drill'] / 2.0, v['net']))
    return obs, holes

def required_clearance(net_a, net_b):
    ca = 0.25 if net_a in POWER_NETS else 0.15
    cb = 0.25 if net_b in POWER_NETS else 0.15
    return max(ca, cb)

def validate(geo, items, verbose=True):
    obs, holes = load_obstacles(geo)
    trees = {l: STRtree([o[1] for o in obs[l]]) if obs[l] else None for l in (0, 2)}
    issues = []
    new_holes = []
    new_obs = {0: [], 2: []}
    for idx, it in enumerate(items):
        net = it['net']
        if it['type'] == 'track':
            l = 0 if it['layer'] == 0 else 2
            w = it['width']
            line = LineString([it['a'], it['b']])
            cand = trees[l].query(line.buffer(w / 2 + 0.4), predicate='intersects') if trees[l] else []
            # also check bbox candidates within clearance using distance
            cand2 = trees[l].query(line.buffer(w / 2 + 0.3)) if trees[l] else []
            checked = set()
            min_gap = 9e9; min_info = None
            for ci in cand2:
                onet, og, okind, oref, ox, oy = obs[l][int(ci)]
                if onet == net: continue
                gap = line.distance(og) - w / 2.0
                req = required_clearance(net, onet)
                if gap < req - 1e-4:
                    issues.append({'idx': idx, 'kind': 'clearance', 'item': it, 'other': (onet, okind, oref),
                                   'gap': round(gap, 4), 'required': req})
                if gap < min_gap:
                    min_gap = gap; min_info = (onet, okind, oref)
            # new-vs-new check
            for onet, og, okind, oref in new_obs[l]:
                if onet == net: continue
                gap = line.distance(og) - w / 2.0
                req = required_clearance(net, onet)
                if gap < req - 1e-4:
                    issues.append({'idx': idx, 'kind': 'new_clearance', 'item': it, 'other': (onet, okind, oref),
                                   'gap': round(gap, 4), 'required': req})
            new_obs[l].append((net, line.buffer(w / 2.0), 'newtrack', str(it['a'])))
        elif it['type'] == 'via':
            p = Point(it['p'])
            vr = it['size'] / 2.0; hr = it['drill'] / 2.0
            for l in (0, 2):
                if not trees[l]: continue
                for ci in trees[l].query(p.buffer(vr + 0.35), predicate='intersects'):
                    onet, og, okind, oref, ox, oy = obs[l][int(ci)]
                    if onet == net: continue
                    gap = p.distance(og) - vr
                    req = required_clearance(net, onet)
                    if gap < req - 1e-4:
                        issues.append({'idx': idx, 'kind': 'via_clearance', 'item': it,
                                       'other': (onet, okind, oref, l), 'gap': round(gap, 4), 'required': req})
            # via-in-pad guard: via copper vs ANY pad copper (all layers)
            for p2 in geo['pads']:
                poly = pad_poly(p2)
                gap = p.distance(poly) - vr
                if gap < 0.10 - 1e-4:
                    issues.append({'idx': idx, 'kind': 'via_in_pad', 'item': it,
                                   'other': (p2['net'], p2['ref'] + '.' + p2['pin']), 'gap': round(gap, 4), 'required': 0.10})
            # hole-to-hole vs existing holes
            for hx, hy, hrad, hnet in holes:
                d = math.hypot(hx - it['p'][0], hy - it['p'][1])
                if d - hrad - hr < 0.25 - 1e-4:
                    issues.append({'idx': idx, 'kind': 'hole_clearance', 'item': it,
                                   'other': ('hole', hnet, (hx, hy)), 'gap': round(d - hrad - hr, 4), 'required': 0.25})
            # vs previously accepted new vias
            for nh in new_holes:
                d = math.hypot(nh[0] - it['p'][0], nh[1] - it['p'][1])
                if d - nh[2] - hr < 0.25 - 1e-4:
                    issues.append({'idx': idx, 'kind': 'new_via_hole', 'item': it,
                                   'other': ('new_hole', nh[:2]), 'gap': round(d - nh[2] - hr, 4), 'required': 0.25})
            # vs previously accepted new tracks/vias on both layers
            for l in (0, 2):
                for onet, og, okind, oref in new_obs[l]:
                    if onet == net: continue
                    gap = p.distance(og) - vr
                    req = required_clearance(net, onet)
                    if gap < req - 1e-4:
                        issues.append({'idx': idx, 'kind': 'new_via_clearance', 'item': it,
                                       'other': (onet, okind, oref, l), 'gap': round(gap, 4), 'required': req})
            disc = p.buffer(vr)
            for l in (0, 2):
                new_obs[l].append((net, disc, 'newvia', str(it['p'])))
            new_holes.append((it['p'][0], it['p'][1], hr, net))
    if verbose:
        print('validate: items', len(items), 'issues', len(issues))
        from collections import Counter
        print(Counter(i['kind'] for i in issues))
        for i in issues[:40]:
            print(' ', i['kind'], i['item'].get('net'), i['item'].get('a', i['item'].get('p')),
                  'vs', i['other'], 'gap', i['gap'], 'req', i['required'])
    return issues

if __name__ == '__main__':
    geo = json.load(open(sys.argv[1]))
    data = json.load(open(sys.argv[2]))
    items = data['new_items'] if isinstance(data, dict) else data
    validate(geo, items)
