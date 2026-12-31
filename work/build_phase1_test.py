#!/usr/bin/env python3
"""Phase 1 test: scoped deletions + 7 user stubs via grid_router3.

Steps: copy board -> delete 4 dangling vias + orphan tails (/GND + /EF_ITIMER only)
-> extract fresh geo -> route 7 stubs (F.Cu start/goal, multi-layer allowed)
-> write stub items JSON. Board is NOT modified yet (routing only writes JSON).
"""
import json, shutil, subprocess, sys, os

PROJ = '/home/testuser/projects/mppt_100w_controller'
WORK = os.path.join(PROJ, 'work')
SCRATCH = '/home/testuser/.agent_eda/cache/scratch'
PY = '/usr/bin/python3.15'
TEST_BOARD = os.path.join(WORK, 'phase1_test.kicad_pcb')

# ---- 1. copy board ----
shutil.copy2(os.path.join(PROJ, 'mppt_100w_controller.kicad_pcb'), TEST_BOARD)
print('copied board ->', TEST_BOARD)

# ---- 2. scoped deletion list (/GND + /EF_ITIMER only; NO other nets) ----
del_list = {
    'tracks': [
        # tails of via (163.8,85.6)
        {'net': '/GND', 'a': [163.45, 85.25], 'b': [163.8, 85.6], 'layer': 0, 'reason': 'tail of deleted dangling via'},
        # tail of via (164.0,89.6) + its feed (80049f30) -- CIN_C3.2 re-fed by stub7
        {'net': '/GND', 'a': [163.9, 89.5], 'b': [164.0, 89.6], 'layer': 0, 'reason': 'tail of deleted dangling via'},
        {'net': '/GND', 'a': [162.45, 89.5], 'b': [163.9, 89.5], 'layer': 0, 'reason': 'orphaned feed of deleted dangling via'},
        # chain of via (129.2,101.4) -- stub2 re-anchors at C_IN1.2 (129.1272,100.2128)
        {'net': '/GND', 'a': [129.1272, 100.2128], 'b': [129.1272, 101.3272], 'layer': 0, 'reason': 'chain of deleted dangling via'},
        {'net': '/GND', 'a': [129.1272, 101.3272], 'b': [129.2, 101.4], 'layer': 0, 'reason': 'chain of deleted dangling via'},
        # EF_ITIMER dangling via branches
        {'net': '/EF_ITIMER', 'a': [174.2, 139.82], 'b': [174.2, 140.62], 'layer': 0, 'reason': 'EF_ITIMER dangling via branch'},
        {'net': '/EF_ITIMER', 'a': [174.2, 140.62], 'b': [174.04, 140.64], 'layer': 0, 'reason': 'EF_ITIMER dangling via branch'},
    ],
    'vias': [
        {'net': '/GND', 'p': [163.8, 85.6], 'reason': 'dangling via (user item 1)'},
        {'net': '/GND', 'p': [129.2, 101.4], 'reason': 'dangling via (user item 1)'},
        {'net': '/GND', 'p': [164.0, 89.6], 'reason': 'dangling via (user item 1)'},
        {'net': '/EF_ITIMER', 'p': [174.04, 140.64], 'reason': 'dangling via (user item 1)'},
    ],
}
DELFILE = os.path.join(WORK, 'p1_del_list.json')
json.dump(del_list, open(DELFILE, 'w'), indent=1)
r = subprocess.run([PY, os.path.join(WORK, 'delete_items.py'), TEST_BOARD, DELFILE],
                   capture_output=True, text=True)
print('delete_items:', r.stdout.strip(), r.stderr.strip()[-300:] if r.returncode else '')
if r.returncode != 0:
    sys.exit('delete failed')

# ---- 3. fresh geo from test board ----
GEOP1 = os.path.join(WORK, 'geo_p1.json')
r = subprocess.run([PY, os.path.join(WORK, 'extract_geo.py'), TEST_BOARD, GEOP1],
                   capture_output=True, text=True)
print('extract_geo rc:', r.returncode, r.stdout.strip()[-200:])
if r.returncode != 0:
    sys.exit('extract failed')

# ---- 4. route the 7 stubs ----
sys.path.insert(0, WORK)
from grid_router3 import GridRouter
router = GridRouter(GEOP1)

STUBS = [
    ('s1', (129.1272, 105.2328), (129.2, 102.8)),        # C_IPV1.2 -> C_RETRY1.2 (user gap 1)
    ('s2', (129.1272, 100.2128), (129.2, 102.8)),        # C_IN1.2 -> C_RETRY1.2 (re-anchored; user gap 2)
    ('s3', (142.3128, 125.3128), (142.6, 117.8)),        # island B3 -> island 1 (user gap 3)
    ('s4', (145.4, 111.4), (141.2072, 117.7828)),        # island 2 -> R_BAT2.2 (user gap 4)
    ('s5', (146.8, 133.0), (148.36, 136.05)),            # C1 -> U11.47 (user gap 5)
    ('s6', (163.45, 85.25), (165.35, 87.75)),            # CIN_C2 junc -> 9565346f junc (user gap 6)
    ('s7', (165.35, 87.75), (162.45, 89.5)),             # 9565346f junc -> CIN_C3.2 (user gap 7)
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
    nl0 = sum(1 for it in res if it['type'] == 'track' and it.get('layer') == 0)
    nl2 = sum(1 for it in res if it['type'] == 'track' and it.get('layer') == 2)
    print(f'OK {label}: len {L:.2f}mm tracks F{nl0}/B{nl2} vias {nv}', flush=True)
    for it in res:
        print('   ', it['type'], it.get('layer', ''), it.get('a', it.get('p')), '->', it.get('b', ''))

OUT = os.path.join(WORK, 'p1_stubs.json')
json.dump({'new_items': items, 'failures': fails}, open(OUT, 'w'), indent=1)
print(f'\nwrote {OUT}: {len(items)} items, failures={fails}')