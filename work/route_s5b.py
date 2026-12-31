"""s5 final attempt:
1. brute-force: any legal F<->B via-switch cell inside the F.Cu pocket?
2. if locked: route s5 with start_layers=(1,) [B.Cu], goal=via(148.36,134.4), goal_layers=(0,1)
   (electrically identical to U11.47 pad: existing track connects via(148.36,134.4) to U11.47)
"""
import json, sys
from collections import deque
import numpy as np
WORK = '/home/testuser/projects/mppt_100w_controller/work'
sys.path.insert(0, WORK)
import grid_router3 as G

router = G.GridRouter(f'{WORK}/geo_p1.json')
p1 = json.load(open(f'{WORK}/p1_stubs.json'))
router.commit_items(p1['new_items'])

freeF, freeB, _ = router.free_mask('/GND', 'signal', 0.25)
viaF, viaB, _ = router.via_free_mask('/GND', False)

# flood F pocket from start
si, sj = G.cell_of(146.8, 133.0)
seen = np.zeros(G.NY * G.NX, dtype=bool)
q = deque([(si, sj)]); seen[sj * G.NX + si] = True
pocket = []
while q:
    i, j = q.popleft(); pocket.append((i, j))
    for di, dj in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)):
        a, b = i+di, j+dj
        if 0 <= a < G.NX and 0 <= b < G.NY and not seen[b*G.NX+a] and freeF[b*G.NX+a]:
            # diagonal corner check like astar
            if di and dj and (not freeF[j*G.NX+a] or not freeF[b*G.NX+i]): continue
            seen[b*G.NX+a] = True; q.append((a, b))

switches = [(i, j) for (i, j) in pocket
            if viaF[j*G.NX+i] and freeB[j*G.NX+i] and viaB[j*G.NX+i]]
print(f'pocket cells: {len(pocket)}; legal F->B switch cells: {len(switches)}')
for (i, j) in switches[:10]:
    x, y = G.center_of(i, j)
    print(f'   switch at ({x:.2f},{y:.2f})')

if not switches:
    print('POCKET IS VIA-LOCKED -> routing s5 from B.Cu start')
    res, err = router.route_pair('/GND', (146.8, 133.0), (148.36, 134.4), kind='signal',
                                 width=0.25, via_cost=0.5, b_penalty=1.5, time_limit=60.0,
                                 start_layers=(1,), goal_layers=(0, 1))
    if res is None:
        print(f'FAIL: {err}')
    else:
        L = sum(((it['b'][0]-it['a'][0])**2 + (it['b'][1]-it['a'][1])**2)**0.5
                for it in res if it['type'] == 'track')
        print(f'OK s5-Bstart: len {L:.2f}mm, {len(res)} items')
        for it in res:
            if it['type'] == 'track':
                print(f"   T L{it['layer']} ({it['a'][0]:.4f},{it['a'][1]:.4f})->({it['b'][0]:.4f},{it['b'][1]:.4f})")
            else:
                print(f"   V ({it['p'][0]:.4f},{it['p'][1]:.4f})")
        json.dump(res, open(f'{WORK}/s5_bstart.json', 'w'), indent=1)