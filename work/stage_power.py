#!/usr/bin/env python3
"""Stage POWER: critical power nets + Kelvin pairs on current board geometry.
Order: Q2_SRC -> VOUT -> PV_IN -> PV_PROT/Kelvin -> BAT_PROT -> BUCK_VIN -> EF_OUT -> SW.
"""
import sys, json, math, time
sys.path.insert(0, 'work')
from grid_router import GridRouter, B_LAYER, cell_of, NX, POWER_NETS
from shapely.geometry import LineString, Point, Polygon, box
from shapely.strtree import STRtree

GEO = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_current.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'work/stage_power.json'

r = GridRouter(GEO)
items = []
all_tracks = [dict(t) for t in r.tracks]
log = []

_POWER_NETS = POWER_NETS
def _pad_poly(p):
    if p.get('poly'):
        poly = Polygon(p['poly'])
        if not poly.is_valid: poly = poly.buffer(0)
        return poly
    return box(p['x']-p['w']/2, p['y']-p['h']/2, p['x']+p['w']/2, p['y']+p['h']/2)
def _req_clr(a, b):
    return max(0.25 if a in _POWER_NETS else 0.15, 0.25 if b in _POWER_NETS else 0.15)
_vobs = {0: [], 2: []}
_vholes = []
_vpads = []
for _p in r.pads:
    _poly = _pad_poly(_p)
    _vpads.append(_poly)
    for _l in ([0, 2] if _p['through'] else [0 if _p['layer'] == 0 else 2]):
        _vobs[_l].append((_p['net'], _poly))
    if _p['through'] and _p.get('hole', 0) > 0:
        _vholes.append((_p['x'], _p['y'], _p['hole'], _p['net']))
for _t in r.tracks:
    _l = 0 if _t['layer'] == 0 else 2
    _vobs[_l].append((_t['net'], LineString([_t['a'], _t['b']]).buffer(_t['width']/2)))
for _v in r.vias:
    _g = Point(_v['p']).buffer(_v['size']/2)
    _vobs[0].append((_v['net'], _g)); _vobs[2].append((_v['net'], _g))
    _vholes.append((_v['p'][0], _v['p'][1], _v['drill']/2, _v['net']))
_vtrees = {l: STRtree([o[1] for o in _vobs[l]]) for l in (0, 2)}
def exact_via_ok(net, p, size, drill):
    pt = Point(p); vr = size/2; hr = drill/2
    for l in (0, 2):
        for ci in _vtrees[l].query(pt.buffer(vr + 0.4), predicate='intersects'):
            onet, og = _vobs[l][int(ci)]
            if onet == net: continue
            if pt.distance(og) - vr < _req_clr(net, onet) - 1e-4:
                return False
    for poly in _vpads:
        if pt.distance(poly) - vr < 0.10 - 1e-4:
            return False
    for hx, hy, hrad, hnet in _vholes:
        if math.hypot(hx - p[0], hy - p[1]) - hrad - hr < 0.25 - 1e-4:
            return False
    return True

def add_track(net, layer, a, b, w, note=''):
    it = {'type': 'track', 'net': net, 'layer': layer, 'width': round(w, 4),
          'a': [round(a[0], 4), round(a[1], 4)], 'b': [round(b[0], 4), round(b[1], 4)]}
    items.append(it)
    all_tracks.append({'net': net, 'layer': layer, 'width': round(w, 4),
                       'a': it['a'], 'b': it['b']})
    r.add_track_to_grids(net, layer, it['a'], it['b'], round(w, 4))
    return it

def add_via(net, p, size=0.6, drill=0.3, note=''):
    it = {'type': 'via', 'net': net, 'size': size, 'drill': drill,
          'p': [round(p[0], 4), round(p[1], 4)]}
    items.append(it)
    r.add_via_to_grids(net, it['p'], size, drill)
    return it

def add_path(net, pts, layer, w, note=''):
    for a, b in zip(pts, pts[1:]):
        if math.hypot(a[0]-b[0], a[1]-b[1]) < 1e-4: continue
        add_track(net, layer, a, b, w, note)

def via_ok(net, p, power=False):
    vfF, vfB, _ = r.via_free_mask(net, power)
    i, j = cell_of(*p)
    if not (vfF[j*NX+i] and vfB[j*NX+i]): return False
    size, drill = (1.0, 0.5) if power else (0.6, 0.3)
    return exact_via_ok(net, p, size, drill)

def add_power_via_cluster(net, P, tracks_res, count=3, size=1.0, drill=0.5):
    dirs = []
    for t in tracks_res:
        if t['type'] != 'track': continue
        for end, other in ((t['a'], t['b']), (t['b'], t['a'])):
            if math.hypot(end[0]-P[0], end[1]-P[1]) < 0.02:
                dx, dy = other[0]-end[0], other[1]-end[1]
                L = math.hypot(dx, dy)
                if L > 1e-6: dirs.append((dx/L, dy/L))
    if not dirs: dirs = [(1.0, 0.0)]
    cands = [P]
    for dx, dy in dirs[:4]:
        for off in (0.45, -0.45, 0.85, -0.85, 1.05, -1.05):
            cands.append((P[0]+dx*off, P[1]+dy*off))
        px_, py_ = -dy, dx
        for off in (0.7, -0.7, 1.0, -1.0):
            cands.append((P[0]+px_*off, P[1]+py_*off))
    segs_f = [(t['a'], t['b']) for t in tracks_res if t['type'] == 'track' and t['layer'] == 0]
    segs_b = [(t['a'], t['b']) for t in tracks_res if t['type'] == 'track' and t['layer'] == 2]
    def dist(p, segs):
        pt = Point(p)
        return min((pt.distance(LineString([a, b])) for a, b in segs), default=9e9)
    chosen = []
    def try_c(c):
        if len(chosen) >= count: return
        if dist(c, segs_f) > 1.35 or dist(c, segs_b) > 1.35: return
        if any(math.hypot(c[0]-q[0], c[1]-q[1]) < drill + 0.25 + 0.02 for q in chosen): return
        if not via_ok(net, c, power=True): return
        chosen.append(c)
    for c in cands:
        try_c(c)
    if len(chosen) < count:
        # dense grid search within 1.3mm of P
        for r_ in (0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3):
            n = int(round(r_ / 0.1))
            for dj in range(-n, n + 1):
                for di in range(-n, n + 1):
                    if max(abs(di), abs(dj)) != n: continue
                    if math.hypot(di, dj) * 0.1 > 1.35 + 1e-9: continue
                    try_c((P[0] + di * 0.1, P[1] + dj * 0.1))
            if len(chosen) >= count: break
    for c in chosen:
        add_via(net, c, size, drill)
    log.append(f'via cluster {net} at {P}: placed {len(chosen)}/{count}')
    print(log[-1])
    return len(chosen)

def route_astar(net, a, b, kind, w, vc=1.0, bp=10.0, tl=25.0, power_via=None, cluster=False, count=3, note='', extra_tracks=None):
    if power_via is None:
        power_via = (w >= 1.99)
    res, err = r.route_pair(net, a, b, kind=kind, width=w, via_cost=vc,
                            time_limit=tl, power_via=power_via, b_penalty=bp)
    if res is None:
        log.append(f'FAIL {net} {kind} {w} {a}->{b}: {err}')
        print(log[-1]); return None
    tracks_res = [it for it in res if it['type'] == 'track']
    vias_res = [it for it in res if it['type'] == 'via']
    for it in tracks_res:
        items.append(it)
        all_tracks.append({'net': net, 'layer': it['layer'], 'width': it['width'],
                           'a': it['a'], 'b': it['b']})
        r.add_track_to_grids(net, it['layer'], it['a'], it['b'], it['width'])
    if cluster and vias_res:
        ctracks = tracks_res + list(extra_tracks or [])
        for v in vias_res:
            add_power_via_cluster(net, v['p'], ctracks, count=count,
                                  size=v['size'], drill=v['drill'])
    else:
        for v in vias_res:
            items.append(v)
            r.add_via_to_grids(net, v['p'], v['size'], v['drill'])
    L = sum(math.hypot(t['b'][0]-t['a'][0], t['b'][1]-t['a'][1]) for t in tracks_res)
    bl = sum(math.hypot(t['b'][0]-t['a'][0], t['b'][1]-t['a'][1]) for t in tracks_res if t['layer'] == 2)
    log.append(f'OK {net} {kind} {w}mm {a}->{b}: len {L:.1f} Bcu {bl:.1f} vias {len(vias_res)} {note}')
    print(log[-1])
    return res

def nearest_track_point(net, pt, kind, w, layer=0, min_frac=0.05):
    freeF, freeB, _ = r.free_mask(net, kind, w)
    free = freeF if layer == 0 else freeB
    best = None
    for t in all_tracks:
        if t['net'] != net or t.get('layer', 0) != layer: continue
        a, b = t['a'], t['b']
        dx, dy = b[0]-a[0], b[1]-a[1]
        L2 = dx*dx + dy*dy
        if L2 < 1e-9: continue
        tpar = max(min_frac, min(1-min_frac, ((pt[0]-a[0])*dx + (pt[1]-a[1])*dy) / L2))
        q = (a[0]+dx*tpar, a[1]+dy*tpar)
        d = math.hypot(q[0]-pt[0], q[1]-pt[1])
        if best is not None and d >= best[0]: continue
        qs = (round(q[0]/0.05)*0.05, round(q[1]/0.05)*0.05)
        i, j = cell_of(*qs)
        if free[j*NX+i]:
            best = (d, qs)
        else:
            for frac in (0.5, 0.35, 0.65, 0.2, 0.8):
                qq = (a[0]+dx*frac, a[1]+dy*frac)
                qs2 = (round(qq[0]/0.05)*0.05, round(qq[1]/0.05)*0.05)
                ii, jj = cell_of(*qs2)
                if free[jj*NX+i]:
                    dd = math.hypot(qs2[0]-pt[0], qs2[1]-pt[1])
                    if best is None or dd < best[0]:
                        best = (dd, qs2)
    if best is None:
        raise RuntimeError(f'no free target on {net}')
    return best[1]

def branch(net, src, target=None, kind='thin_power', w=0.25, vc=1.0, bp=10.0, tl=25.0, note=''):
    if target is None:
        target = nearest_track_point(net, src, kind, w, layer=0)
    return route_astar(net, src, target, kind, w, vc, bp, tl, power_via=False, cluster=False,
                       note=note or f'branch->{target}')

# =====================================================================
# 1. /Q2_SRC
# =====================================================================
print('=== /Q2_SRC ===')
add_track('/Q2_SRC', 0, (164.0, 72.73), (164.0, 75.27), 1.0, 'Q2 source 1.0mm neck pins1-3')
add_path('/Q2_SRC', [(157.35, 80.05), (154.5, 78.5), (150.0, 78.5), (150.0, 80.5)], 0, 2.0,
         'Q2 trunk F.Cu into R_CS_OUT1 pad1 (avoids pad2)')
route_astar('/Q2_SRC', (164.0, 74.0), (157.35, 80.05), 'power', 2.0, vc=1.0, bp=10.0, tl=25.0,
            power_via=True, cluster=True, count=3, note='Q2 trunk to B.Cu transition',
            extra_tracks=[{'type': 'track', 'layer': 0, 'a': [157.35, 80.05], 'b': [154.5, 78.5]},
                          {'type': 'track', 'layer': 0, 'a': [154.5, 78.5], 'b': [150.0, 78.5]},
                          {'type': 'track', 'layer': 0, 'a': [150.0, 78.5], 'b': [150.0, 80.5]}])
add_track('/Q2_SRC', 0, (152.45, 81.0864), (153.45, 81.0864), 0.25, 'Kelvin tap pad1-pad2')
add_path('/Q2_SRC', [(154.0912, 81.0864), (155.3, 82.3), (156.5, 84.0), (156.5, 91.6), (157.8, 91.6)], 0, 0.25, 'CS sense F')
add_via('/Q2_SRC', (157.8, 91.6), 0.6, 0.3)
add_path('/Q2_SRC', [(157.8, 91.6), (161.2, 91.6)], 2, 0.25, 'CS sense cross BUCK_VIN on B')
add_via('/Q2_SRC', (161.2, 91.6), 0.6, 0.3)
add_path('/Q2_SRC', [(161.2, 91.6), (164.75, 91.6), (164.75, 87.05), (166.8, 87.05)], 0, 0.25, 'CS sense F')
add_via('/Q2_SRC', (166.8, 87.05), 0.6, 0.3)
add_path('/Q2_SRC', [(166.8, 87.05), (168.4, 87.05)], 2, 0.25, 'CS sense cross VOUT on B')
add_via('/Q2_SRC', (168.4, 87.05), 0.6, 0.3)
add_path('/Q2_SRC', [(168.4, 87.05), (174.0, 87.05), (174.8, 87.05), (174.8, 85.46), (173.54, 85.46)], 0, 0.25, 'CS sense F to U1.12')
add_path('/GND', [(154.0912, 88.5564), (155.5, 88.5564), (155.5, 92.3), (157.0, 92.3)], 0, 0.25, 'CSG sense F')
add_via('/GND', (157.0, 92.3), 0.6, 0.3)
add_path('/GND', [(157.0, 92.3), (162.0, 92.3)], 2, 0.25, 'CSG sense cross BUCK_VIN on B')
add_via('/GND', (162.0, 92.3), 0.6, 0.3)
add_path('/GND', [(162.0, 92.3), (165.35, 92.3), (165.35, 87.75), (166.0, 87.75)], 0, 0.25, 'CSG sense F')
add_via('/GND', (166.0, 87.75), 0.6, 0.3)
add_path('/GND', [(166.0, 87.75), (169.3, 87.75)], 2, 0.25, 'CSG sense cross VOUT on B')
add_via('/GND', (169.3, 87.75), 0.6, 0.3)
add_path('/GND', [(169.3, 87.75), (171.0, 87.75), (171.0, 87.9)], 0, 0.25, 'CSG sense F to GND via at U1')
add_via('/GND', (171.0, 87.9), 0.6, 0.3)

# =====================================================================
# 2. /VOUT
# =====================================================================
print('=== /VOUT ===')
add_path('/VOUT', [(202.6, 86.0), (202.6, 85.2), (205.34, 85.2), (205.34, 93.5)], 0, 2.0, 'COUT_C1/C2 feed')
add_path('/VOUT', [(205.34, 85.2), (211.0, 85.2), (211.0, 93.25)], 0, 2.0, 'COUT_C3/C4 feed')
_vout_f1 = [(202.6, 86.0), (180.75, 107.85), (174.45, 107.85), (173.55, 108.15),
            (163.45, 118.25), (163.25, 118.95), (163.25, 132.65)]
_vout_b = [(163.25, 132.65), (166.35, 139.45)]
_vout_f2 = [(166.35, 139.45), (166.55, 139.55)]
add_path('/VOUT', _vout_f1, 0, 2.0, 'VOUT trunk F.Cu COUT->B.Cu')
add_path('/VOUT', _vout_b, 2, 2.0, 'VOUT trunk short B.Cu crossing')
add_path('/VOUT', _vout_f2, 0, 2.0, 'VOUT trunk F.Cu after crossing')
_vout_tracks = ([{'type': 'track', 'layer': 0, 'a': list(a), 'b': list(b)} for a, b in zip(_vout_f1, _vout_f1[1:])]
                + [{'type': 'track', 'layer': 2, 'a': list(a), 'b': list(b)} for a, b in zip(_vout_b, _vout_b[1:])]
                + [{'type': 'track', 'layer': 0, 'a': list(a), 'b': list(b)} for a, b in zip(_vout_f2, _vout_f2[1:])])
for _P in [(163.25, 132.65), (166.35, 139.45)]:
    add_power_via_cluster('/VOUT', _P, _vout_tracks, count=3, size=1.0, drill=0.5)
add_path('/VOUT', [(166.55, 139.55), (169.95, 139.45), (171.75, 137.55), (172.45, 137.05), (173.05, 136.95)],
         0, 2.0, 'VOUT trunk F.Cu to U3 neck point')
add_path('/VOUT', [(173.05, 136.95), (175.95, 137.41)], 0, 1.0, 'VOUT 1.0mm neck into U3 pad25')

# =====================================================================
# 3. /PV_IN
# =====================================================================
print('=== /PV_IN ===')
add_track('/PV_IN', 0, (168.6, 126.33), (168.6, 128.5), 1.0, 'Q3 source 1.0mm neck pins1-3')
route_astar('/PV_IN', (101.34, 65.5), (168.4, 125.5), 'power', 2.0, vc=1.0, bp=10.0, tl=35.0,
            power_via=True, cluster=True, count=3, note='J1->Q3 2.0mm main trunk')
branch('/PV_IN', (127.577, 100.213), note='C_IN1.1 branch')
branch('/PV_IN', (138.6, 99.4), note='C_IN2.2 branch')
branch('/PV_IN', (180.863, 145.75), note='U2.3 branch')
branch('/PV_IN', (183.137, 143.85), note='U2.6 branch')
branch('/PV_IN', (197.0, 115.2), note='D1.1 branch')

# =====================================================================
# 4. /PV_PROT + Kelvin pair to U6
# =====================================================================
print('=== /PV_PROT + Kelvin ===')
add_path('/PV_PROT', [(133.73, 73.2), (136.35, 73.2), (136.35, 84.6), (136.45, 84.7),
                      (136.45, 87.1), (135.275, 87.1)], 0, 0.25, 'Kelvin PV_PROT pad2->U6.2')
add_path('/BUCK_VIN', [(141.2, 73.2), (139.3, 73.2), (139.3, 82.6), (139.55, 82.9), (139.55, 83.5)], 0, 0.25, 'Kelvin BUCK_VIN pad3 F')
add_via('/BUCK_VIN', (139.55, 83.5), 0.6, 0.3)
add_path('/BUCK_VIN', [(139.55, 83.5), (134.0, 84.0)], 2, 0.25, 'Kelvin BUCK_VIN cross BAT_F on B')
add_via('/BUCK_VIN', (134.0, 84.0), 0.6, 0.3)
add_path('/BUCK_VIN', [(134.0, 84.0), (134.0, 87.75), (135.275, 87.75)], 0, 0.25, 'Kelvin BUCK_VIN F to U6.3')
add_track('/PV_PROT', 0, (133.73, 74.0), (133.73, 74.7), 0.25, 'Kelvin tap pad1-pad2')
add_track('/BUCK_VIN', 0, (141.2, 74.0), (141.2, 74.7), 0.25, 'Kelvin tap pad3-pad4')
branch('/PV_PROT', (151.587, 105.233), note='R_PV1.1 to PV_PROT main')
branch('/PV_PROT', (183.137, 145.75), note='U2.4 to PV_PROT main')

# =====================================================================
# 5. /BAT_PROT
# =====================================================================
print('=== /BAT_PROT ===')
route_astar('/BAT_PROT', (173.95, 119.23), (182.8, 120.3), 'power', 2.0, vc=1.0, bp=10.0, tl=25.0,
            power_via=True, cluster=True, count=3, note='Q4.5->Q5.3 2.0mm')
branch('/BAT_PROT', (139.557, 115.273), target=(173.0, 119.0), kind='thin_power', w=0.25,
       note='R_BAT1.1 sense to BAT_PROT node')

# =====================================================================
# 6. /BUCK_VIN
# =====================================================================
print('=== /BUCK_VIN ===')
route_astar('/BUCK_VIN', (159.5, 81.0), (154.524, 74.0), 'power', 2.0, vc=1.0, bp=10.0, tl=25.0,
            power_via=True, cluster=True, count=3, note='CIN_C bank -> Q1/BUCK_VIN main')
branch('/BUCK_VIN', (167.64, 80.27), note='U1.1 branch')
branch('/BUCK_VIN', (170.7, 89.5), note='D4.1 branch')
branch('/BUCK_VIN', (179.85, 104.5), note='R_UV1.1 branch')
branch('/BUCK_VIN', (199.925, 126.8), note='C_AIN1.1 branch')
branch('/BUCK_VIN', (205.45, 130.8), note='C_AIN2.1 branch')
branch('/BUCK_VIN', (212.35, 129.0), note='R_AUV1.1 branch')
branch('/BUCK_VIN', (208.875, 114.47), note='U8.2 branch')

# =====================================================================
# 7. /EF_OUT
# =====================================================================
print('=== /EF_OUT ===')
branch('/EF_OUT', (175.8, 114.1), target=(170.1, 118.6), kind='thin_power', w=0.25, note='U4.3 to EF_OUT bus')
branch('/EF_OUT', (178.07, 112.2), target=(175.8, 114.1), kind='thin_power', w=0.25, note='U4.6 to U4.3')
branch('/EF_OUT', (123.5672, 125.3128), target=(127.5772, 125.3128), kind='thin_power', w=0.25, note='C_EFOUT1 to C_OUT1')
branch('/EF_OUT', (127.5772, 125.3128), target=(133.1372, 95.1928), kind='thin_power', w=0.25, note='C_OUT1 to C_OUT2')
branch('/EF_OUT', (133.1372, 95.1928), target=(168.275, 120.175), kind='thin_power', w=0.25, note='C_OUT2 to EF_OUT main')

# =====================================================================
# 8. /SW branches
# =====================================================================
print('=== /SW ===')
branch('/SW', (173.54, 80.27), note='U1.20 SW sense branch')
branch('/SW', (178.0, 88.0), note='C_BST1.2 branch')
branch('/SW', (135.938, 102.8), note='R_SNUB1.1 branch')

json.dump({'new_items': items, 'log': log}, open(OUT, 'w'), indent=1)
print('wrote', OUT, 'items', len(items))
