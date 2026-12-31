"""Diagnose s5 blockage on geo_p1 (6 stubs committed):
1. flood-fill F.Cu and B.Cu free cells from (146.8,133.0); report extents
2. check goal cells (148.36,134.4) / (148.362,136.052) reachability
3. list all copper within corridor x[145.5,150] y[130.5,138] with nets
4. same flood-fill on geo_r1.json (gnd_fix board) for comparison
"""
import json, sys
from collections import deque
import numpy as np
WORK = '/home/testuser/projects/mppt_100w_controller/work'
sys.path.insert(0, WORK)
import grid_router3 as G

def flood(mask, si, sj):
    NX, NY = G.NX, G.NY
    seen = np.zeros(NY * NX, dtype=bool)
    q = deque([(si, sj)])
    seen[sj * NX + si] = True
    n = 0
    while q:
        i, j = q.popleft(); n += 1
        for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
            a, b = i+di, j+dj
            if 0 <= a < NX and 0 <= b < NY and not seen[b * NX + a] and mask[b * NX + a]:
                seen[b * NX + a] = True; q.append((a, b))
    return seen, n

def extent(seen):
    idx = np.nonzero(seen)[0]
    if len(idx) == 0: return None
    js = idx // G.NX; is_ = idx % G.NX
    return (G.X0+is_.min()*0.1, G.Y0+js.min()*0.1, G.X0+is_.max()*0.1, G.Y0+js.max()*0.1)

for geo_name in ('geo_p1.json', 'geo_r1.json'):
    path = f'{WORK}/{geo_name}'
    try:
        router = G.GridRouter(path)
    except Exception as e:
        print(f'{geo_name}: LOAD FAIL {e}'); continue
    if geo_name == 'geo_p1.json':
        p1 = json.load(open(f'{WORK}/p1_stubs.json'))
        router.commit_items(p1['new_items'])
    freeF, freeB, _ = router.free_mask('/GND', 'signal', 0.25)
    si, sj = G.cell_of(146.8, 133.0)
    # snap start to nearest free (same as router)
    def snap(mask, i0, j0, maxr=30):
        for r in range(maxr+1):
            for dj in range(-r, r+1):
                for di in range(-r, r+1):
                    if max(abs(di),abs(dj)) != r: continue
                    i, j = i0+di, j0+dj
                    if 0 <= i < G.NX and 0 <= j < G.NY and mask[j * G.NX + i]:
                        return i, j
        return None
    sF = snap(freeF, si, sj); sB = snap(freeB, si, sj)
    print(f'\n===== {geo_name} =====')
    print('start cell', (si, sj), 'snapped F:', sF, 'B:', sB)
    for tag, mask, s in (('F', freeF, sF), ('B', freeB, sB)):
        if s is None:
            print(f'  {tag}: no free start cell'); continue
        seen, n = flood(mask, s[0], s[1])
        ext = extent(seen)
        print(f'  {tag}: reachable {n} cells, extent x[{ext[0]:.2f},{ext[2]:.2f}] y[{ext[1]:.2f},{ext[3]:.2f}]')
        for goal in ((148.36, 134.4), (148.362, 136.052)):
            gi, gj = G.cell_of(*goal)
            gs = snap(mask, gi, gj)
            if gs is None:
                print(f'     goal {goal}: no free cell within 3mm')
            else:
                print(f'     goal {goal}: snapped {gs} reachable={bool(seen[gs[1] * G.NX + gs[0]])}')