#!/usr/bin/env python3
"""Search valid U3 bottom-pin fanout (pins 7-11 vias, pin 12 right escape). Fast exact check."""
import sys, json, math
sys.path.insert(0, 'work')
from validate_items import load_obstacles, required_clearance, pad_poly
from shapely.geometry import LineString, Point
from shapely.strtree import STRtree

geo = json.load(open('work/geo_p1.json'))
obs, holes = load_obstacles(geo)
trees = {l: STRtree([o[1] for o in obs[l]]) for l in (0, 2)}
pad_polys = [pad_poly(p) for p in geo['pads']]
pad_tree = STRtree(pad_polys)

def check_items(items):
    new_obs = {0: [], 2: []}
    new_holes = []
    for it in items:
        net = it['net']
        if it['type'] == 'track':
            l = 0 if it['layer'] == 0 else 2
            w = it['width']; line = LineString([it['a'], it['b']])
            for ci in trees[l].query(line.buffer(w/2 + 0.45)):
                onet, og, okind, oref, ox, oy = obs[l][int(ci)]
                if onet == net: continue
                if line.distance(og) - w/2 < required_clearance(net, onet) - 1e-4:
                    return False
            for onet, og in new_obs[l]:
                if onet == net: continue
                if line.distance(og) - w/2 < required_clearance(net, onet) - 1e-4:
                    return False
            new_obs[l].append((net, line.buffer(w/2)))
        else:
            p = Point(it['p']); vr = it['size']/2; hr = it['drill']/2
            for l in (0, 2):
                for ci in trees[l].query(p.buffer(vr + 0.45)):
                    onet, og, okind, oref, ox, oy = obs[l][int(ci)]
                    if onet == net: continue
                    if p.distance(og) - vr < required_clearance(net, onet) - 1e-4:
                        return False
                for onet, og in new_obs[l]:
                    if onet == net: continue
                    if p.distance(og) - vr < required_clearance(net, onet) - 1e-4:
                        return False
            for pi in pad_tree.query(p.buffer(vr + 0.12), predicate='intersects'):
                if p.distance(pad_polys[int(pi)]) - vr < 0.10 - 1e-4:
                    return False
            for hx, hy, hrad, hnet in holes:
                if math.hypot(hx-it['p'][0], hy-it['p'][1]) - hrad - hr < 0.25 - 1e-4:
                    return False
            for hx, hy, hrad in new_holes:
                if math.hypot(hx-it['p'][0], hy-it['p'][1]) - hrad - hr < 0.25 - 1e-4:
                    return False
            disc = p.buffer(vr)
            for l in (0, 2): new_obs[l].append((net, disc))
            new_holes.append((it['p'][0], it['p'][1], hr))
    return True

pins = {
    7: ('/EF_ITIMER', 174.7, 139.82),
    8: ('/EF_ILIM', 175.2, 139.82),
    9: ('/EF_IMON', 175.7, 139.82),
    10: ('/EF_RETRY', 176.2, 139.82),
    11: ('/EF_NRETRY', 176.7, 139.82),
}
def items_for(pin, vx, vy):
    net, px, py = pins[pin]
    if pin == 7:
        pts = [(px, py), (174.2, 139.82), (174.2, 140.62), (vx, vy)]
    else:
        pts = [(px, py), (vx, vy)]
    its = []
    for a, b in zip(pts, pts[1:]):
        if abs(a[0]-b[0]) < 1e-9 and abs(a[1]-b[1]) < 1e-9: continue
        its.append({'type': 'track', 'net': net, 'layer': 0, 'width': 0.25,
                    'a': [round(a[0], 4), round(a[1], 4)], 'b': [round(b[0], 4), round(b[1], 4)]})
    its.append({'type': 'via', 'net': net, 'size': 0.5, 'drill': 0.3,
                'p': [round(vx, 4), round(vy, 4)]})
    return its

cands = {}
for pin in pins:
    cl = []
    if pin == 7:
        xs = [round(173.84 + 0.04*i, 2) for i in range(6)]
        ys = [round(140.56 + 0.04*i, 2) for i in range(4)]
    else:
        xs = [round(pins[pin][1] - 0.36 + 0.04*i, 2) for i in range(19)]
        ys = [round(140.50 + 0.04*i, 2) for i in range(7)]
    for vx in xs:
        for vy in ys:
            its = items_for(pin, vx, vy)
            if check_items(its):
                cl.append({'x': vx, 'y': vy, 'items': its})
    cands[pin] = cl
    print('pin', pin, pins[pin][0], 'candidates', len(cl), flush=True)

order = sorted(pins, key=lambda p: len(cands[p]))
chosen = {}
nodes = [0]
def dfs(k, acc):
    if k == len(order): return True
    nodes[0] += 1
    if nodes[0] > 4000: return False
    pin = order[k]
    cl = sorted(cands[pin], key=lambda c: (abs(c['y']-140.62) + abs(c['x']-pins[pin][1])*0.5))
    for c in cl[:60]:
        trial = acc + c['items']
        if not check_items(trial): continue
        chosen[pin] = c
        if dfs(k+1, trial): return True
        del chosen[pin]
    return False

ok = dfs(0, [])
print('SOLUTION' if ok else 'NO SOLUTION')
if ok:
    out = []
    for pin in pins:
        c = chosen[pin]
        print('pin', pin, pins[pin][0], 'via', c['x'], c['y'])
        out.extend(c['items'])
    t12 = {'type': 'track', 'net': '/EF_OV', 'layer': 0, 'width': 0.25,
           'a': [177.2, 139.82], 'b': [178.8, 139.82]}
    print('pin12 ok', check_items(out + [t12]))
    out.append(t12)
    json.dump({'new_items': out}, open('work/u3_fanout.json', 'w'), indent=1)
    print('wrote work/u3_fanout.json', len(out))
