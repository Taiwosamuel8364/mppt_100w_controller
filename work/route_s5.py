"""Try s5 variants: goal = via(148.36,134.4) [island-0 fill, electrically = U11.47]
vs original pad goal. Commits the 6 routed stubs first."""
import json, sys, time
WORK = '/home/testuser/projects/mppt_100w_controller/work'
sys.path.insert(0, WORK)
from grid_router3 import GridRouter

router = GridRouter(f'{WORK}/geo_p1.json')
p1 = json.load(open(f'{WORK}/p1_stubs.json'))
router.commit_items(p1['new_items'])
print('committed', len(p1['new_items']), 'items from 6 stubs')

for label, goal, gl in [
    ('s5-via-goal', (148.36, 134.4), (0, 1)),
    ('s5-pad-goal', (148.362, 136.052), (0,)),
]:
    res, err = router.route_pair('/GND', (146.8, 133.0), goal, kind='signal', width=0.25,
                                 via_cost=0.5, b_penalty=1.5, time_limit=30.0,
                                 start_layers=(0,), goal_layers=gl)
    if res is None:
        print(f'FAIL {label}: {err}')
    else:
        L = sum(((it['b'][0]-it['a'][0])**2 + (it['b'][1]-it['a'][1])**2)**0.5 for it in res if it['type']=='track')
        nv = sum(1 for it in res if it['type']=='via')
        nf = sum(1 for it in res if it['type']=='track' and it.get('layer')==0)
        nb = sum(1 for it in res if it['type']=='track' and it.get('layer')==2)
        print(f'OK {label}: len {L:.2f}mm tracks F{nf}/B{nb} vias {nv}')
        for it in res:
            if it['type']=='track':
                print(f"   T L{it['layer']} ({it['a'][0]:.4f},{it['a'][1]:.4f})->({it['b'][0]:.4f},{it['b'][1]:.4f})")
            else:
                print(f"   V ({it['p'][0]:.4f},{it['p'][1]:.4f})")
        json.dump(res, open(f'{WORK}/s5_{label}.json','w'), indent=1)