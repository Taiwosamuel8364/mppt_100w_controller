"""s5 with goal pinned to B.Cu layer (works around nearest_free F.Cu tie preference).
Route: F.Cu stub from via(146.8,133.0) -> switch via -> B.Cu -> via(148.36,134.4)
(via(148.36,134.4) is in the same /GND component as U11.47 via existing track;
 also sits inside island-0 fill -> helps zone pour merge)."""
import json, sys
WORK = '/home/testuser/projects/mppt_100w_controller/work'
sys.path.insert(0, WORK)
from grid_router3 import GridRouter

router = GridRouter(f'{WORK}/geo_p1.json')
p1 = json.load(open(f'{WORK}/p1_stubs.json'))
router.commit_items(p1['new_items'])

res, err = router.route_pair('/GND', (146.8, 133.0), (148.36, 134.4), kind='signal',
                             width=0.25, via_cost=0.5, b_penalty=1.5, time_limit=60.0,
                             start_layers=(0,), goal_layers=(1,))
if res is None:
    print(f'FAIL: {err}')
else:
    L = sum(((it['b'][0]-it['a'][0])**2 + (it['b'][1]-it['a'][1])**2)**0.5
            for it in res if it['type'] == 'track')
    nf = sum(1 for it in res if it['type'] == 'track' and it.get('layer') == 0)
    nb = sum(1 for it in res if it['type'] == 'track' and it.get('layer') == 2)
    nv = sum(1 for it in res if it['type'] == 'via')
    print(f'OK s5: len {L:.2f}mm tracks F{nf}/B{nb} vias {nv}, {len(res)} items')
    for it in res:
        if it['type'] == 'track':
            print(f"   T L{it['layer']} ({it['a'][0]:.4f},{it['a'][1]:.4f})->({it['b'][0]:.4f},{it['b'][1]:.4f})")
        else:
            print(f"   V ({it['p'][0]:.4f},{it['p'][1]:.4f})")
    json.dump(res, open(f'{WORK}/s5_final.json', 'w'), indent=1)