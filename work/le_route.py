#!/usr/bin/env python3
"""Route selected nets with the LineExplore engine on an existing board geometry.

Usage: le_route.py geo.json out.json [--nets a,b,c] [--exclude a,b] [--via-cost 8]
                     [--width 0.25] [--clearance 0.18] [--time 300]
"""
import sys, json, time, argparse, math
sys.path.insert(0, '/home/user/agent_eda/tools/pcb_workflow/router_tool/engine')
sys.path.insert(0, '/home/testuser/agent_eda/tools/pcb_workflow/router_tool/engine')
from search_model import Pad
import route_planner

ap = argparse.ArgumentParser()
ap.add_argument('geo')
ap.add_argument('out')
ap.add_argument('--nets', default='')
ap.add_argument('--exclude', default='')
ap.add_argument('--via-cost', type=float, default=8.0)
ap.add_argument('--time', type=float, default=300.0)
ap.add_argument('--width', type=float, default=0.25)
ap.add_argument('--clearance', type=float, default=0.18)
ap.add_argument('--allow-ripup', action='store_true')
ap.add_argument('--power-class', default='')  # comma nets with 2.0/0.25 rules
args = ap.parse_args()

geo = json.load(open(args.geo))
drc = dict(geo.get('drc') or {})
drc['trace_width'] = args.width
drc['clearance'] = args.clearance
if args.power_class:
    drc['net_classes'] = [{
        'name': 'Power_8A', 'nets': args.power_class.split(','),
        'trace_width': 2.0, 'clearance': 0.25,
        'via_drill': 0.5, 'via_annular_ring': 0.25, 'via_track_width': 1.0,
    }]
geo['drc'] = drc

# Build pad objects grouped by net
multi_all = {}
for d in geo['pads']:
    multi_all.setdefault(d['net'], []).append(Pad(d))

want = set(args.nets.split(',')) if args.nets else set(n for n in multi_all if len(multi_all[n]) >= 2)
if args.exclude:
    want -= set(args.exclude.split(','))
# Only nets with >=2 pads and not /GND
multi = {n: multi_all[n] for n in want if n in multi_all and len(multi_all[n]) >= 2 and n != '/GND'}
repair_multi = {n: ps for n, ps in multi_all.items() if len(ps) >= 2 and n != '/GND'}
order = sorted(multi, key=lambda n: route_planner._span(multi, n))
print('routing', len(order), 'nets:', order, flush=True)

geo['zone_map'] = {}  # no GND stitching pass
t0 = time.time()
items, failures, stats = route_planner._attempt(
    geo, args.via_cost, multi, {}, order, True, 0,
    repair_multi=repair_multi, protected_nets=set(),
    ripup_budget=0.0, deadline=t0 + args.time,
    route_deadline=t0 + args.time, allow_ripup=args.allow_ripup)
new_items = [it for it in items if not it.get('pre')]
out = {'new_items': new_items, 'failures': failures, 'stats': stats,
       'nets': order, 'elapsed': round(time.time() - t0, 1)}
json.dump(out, open(args.out, 'w'), indent=1)
print('DONE elapsed', out['elapsed'], 'items', len(new_items),
      'tracks', sum(1 for i in new_items if i['type'] == 'track'),
      'vias', sum(1 for i in new_items if i['type'] == 'via'),
      'failed nets', len(failures))
for n, f in failures.items():
    print(' FAIL', n, f[:4])
print('stats', json.dumps({k: stats.get(k) for k in ('pairs', 'vias', 'wirelength')}))
