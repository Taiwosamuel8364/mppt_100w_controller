#!/usr/bin/env python3
"""Route the 7 Phase-1 /GND stubs on geo_p1.json (post-deletion test board).

F.Cu start/goal, multi-layer allowed (via_cost=0.5, b_penalty=1.5 -- same
parameters as the proven gnd_fix run). Commits each route before the next so
later stubs avoid earlier stubs' copper. Writes p1_stubs.json.
"""
import json, os, sys

WORK = '/home/testuser/projects/mppt_100w_controller/work'
sys.path.insert(0, WORK)
from grid_router3 import GridRouter

router = GridRouter(os.path.join(WORK, 'geo_p1.json'))

STUBS = [
    ('s1', (129.1272, 105.2328), (129.2, 102.8)),   # C_IPV1.2 -> C_RETRY1.2  (user gap 1)
    ('s2', (129.1272, 100.2128), (129.2, 102.8)),   # C_IN1.2  -> C_RETRY1.2  (re-anchored; user gap 2)
    ('s3', (142.3128, 125.3128), (142.6, 117.8)),   # island B3 -> island 1   (user gap 3)
    ('s4', (145.4, 111.4), (141.2072, 117.7828)),   # island 2 -> R_BAT2.2    (user gap 4)
    ('s5', (146.8, 133.0), (148.36, 136.05)),       # C1 -> U11.47            (user gap 5)
    ('s6', (163.45, 85.25), (165.35, 87.75)),       # CIN_C2 junc -> junc     (user gap 6)
    ('s7', (165.35, 87.75), (162.45, 89.5)),        # junc -> CIN_C3.2        (user gap 7)
]

items, fails = [], []
for label, a, b in STUBS:
    res, err = router.route_pair('/GND', a, b, kind='signal', width=0.25,
                                 via_cost=0.5, b_penalty=1.5, time_limit=30.0,
                                 start_layers=(0,), goal_layers=(0,))
    if res is None:
        print(f'FAIL {label} {a}->{b}: {err}', flush=True)
        fails.append(label)
        continue
    router.commit_items(res)
    items.extend(res)
    L = sum(((it['b'][0]-it['a'][0])**2 + (it['b'][1]-it['a'][1])**2)**0.5
            for it in res if it['type'] == 'track')
    nv = sum(1 for it in res if it['type'] == 'via')
    nf = sum(1 for it in res if it['type'] == 'track' and it.get('layer') == 0)
    nb = sum(1 for it in res if it['type'] == 'track' and it.get('layer') == 2)
    print(f'OK {label}: len {L:.2f}mm  tracks F{nf}/B{nb}  vias {nv}', flush=True)
    for it in res:
        if it['type'] == 'track':
            print(f"    T L{it['layer']} ({it['a'][0]:.4f},{it['a'][1]:.4f})->({it['b'][0]:.4f},{it['b'][1]:.4f})")
        else:
            print(f"    V ({it['p'][0]:.4f},{it['p'][1]:.4f})")

OUT = os.path.join(WORK, 'p1_stubs.json')
json.dump({'new_items': items, 'failures': fails}, open(OUT, 'w'), indent=1)
print(f'\nwrote {OUT}: {len(items)} items, failures={fails}')