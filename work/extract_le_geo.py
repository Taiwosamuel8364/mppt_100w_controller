#!/usr/bin/python3
"""Build LineExplore-compatible geo JSON (with existing tracks/vias as pre_items)."""
import json, sys
sys.path.insert(0, '/home/testuser/agent_eda/tools')
sys.path.insert(0, '/home/testuser/agent_eda/tools/pcb_workflow/router_tool/engine')
import pcbnew
import board_geometry

BOARD = sys.argv[1]
OUT = sys.argv[2]
DRC = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {
    'trace_width': 0.25, 'clearance': 0.18, 'via_drill': 0.3,
    'via_annular_ring': 0.15, 'via_track_width': 0.6,
    'outline_clearance': 0.5, 'hole_clearance': 0.25,
}
geo = board_geometry.extract_geometry(BOARD, DRC, verbose=True)
geo['drc'] = DRC

b = pcbnew.LoadBoard(BOARD)
pre = []
for t in b.GetTracks():
    net = (t.GetNetname() or '').strip()
    if t.GetClass() == 'PCB_TRACK':
        pre.append({'type': 'track', 'net': net, 'layer': int(t.GetLayer()),
                    'width': round(t.GetWidth() / 1e6, 4),
                    'a': [round(t.GetStart().x / 1e6, 4), round(t.GetStart().y / 1e6, 4)],
                    'b': [round(t.GetEnd().x / 1e6, 4), round(t.GetEnd().y / 1e6, 4)],
                    'pre': True})
    elif t.GetClass() == 'PCB_VIA':
        pre.append({'type': 'via', 'net': net,
                    'p': [round(t.GetPosition().x / 1e6, 4), round(t.GetPosition().y / 1e6, 4)],
                    'size': round(t.GetWidth(pcbnew.F_Cu) / 1e6, 4),
                    'drill': round(t.GetDrillValue() / 1e6, 4), 'pre': True})
geo['pre_items'] = pre
# Zone layer ids in geo are already ints; keep zone_map but the routing wrapper clears it.
json.dump(geo, open(OUT, 'w'))
print('wrote', OUT, 'pads', len(geo['pads']), 'pre', len(pre),
      'zone_fills', len(geo['zone_fills']), 'copper', geo['copper'])
