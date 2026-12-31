#!/usr/bin/python3.15
"""Extract ALL copper (pads w/ geometry, tracks, vias) + outline + netclasses for clearance planning."""
import pcbnew, json, math

BOARD = '/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pcb'
b = pcbnew.LoadBoard(BOARD)

# net name -> code map
nets = {}
ni = b.GetNetInfo()
for i in range(ni.GetNetCount()):
    item = ni.GetNetItem(i)
    if item is not None:
        nets[i] = item.GetNetname()


def to_deg(a):
    if a is None:
        return 0.0
    if isinstance(a, (int, float)):
        return float(a)
    for m in ('AsDegrees', 'AsWdegrees', 'AsWDegrees'):
        if hasattr(a, m):
            try:
                return float(getattr(a, m)())
            except Exception:
                pass
    try:
        return float(a)
    except Exception:
        return 0.0

out = {'footprints': [], 'pads': [], 'tracks': [], 'vias': [], 'outline': [], 'netclasses': []}

for fp in list(b.GetFootprints()):
    fp_pos = fp.GetPosition()
    out['footprints'].append({'ref': fp.GetReference(), 'x': fp_pos.x / 1e6, 'y': fp_pos.y / 1e6,
        'rot': to_deg(fp.GetOrientation()),
        'layers': fp.GetLayerName(), 'svg': True})
    for pad in fp.Pads():
        p = pad.GetPosition()
        sz = pad.GetSize()
        n = pad.GetNet()
        out['pads'].append({'ref': fp.GetReference(), 'pad': pad.GetPadName(),
            'net': nets.get(n.GetNetCode(), '') if n else '',
            'x': p.x / 1e6, 'y': p.y / 1e6,
            'w': sz.x / 1e6, 'h': sz.y / 1e6,
            'shape': int(pad.GetShape()), 'layer': pad.GetLayerName(),
            'orient': to_deg(pad.GetOrientation())})

for t in b.GetTracks():
    n = t.GetNet()
    netname = nets.get(n.GetNetCode(), '') if n else ''
    if isinstance(t, pcbnew.PCB_VIA):
        p = t.GetPosition()
        try:
            vsize = t.GetWidth(pcbnew.B_Cu) / 1e6
        except Exception:
            vsize = t.GetDrill() / 1e6 * 2
        out['vias'].append({'net': netname, 'x': p.x / 1e6, 'y': p.y / 1e6,
            'size': vsize, 'drill': t.GetDrill() / 1e6})
    else:
        s, e = t.GetStart(), t.GetEnd()
        out['tracks'].append({'net': netname, 'a': [s.x / 1e6, s.y / 1e6], 'b': [e.x / 1e6, e.y / 1e6],
            'layer': int(t.GetLayer()), 'width': t.GetWidth() / 1e6})

# board outline (Edge.Cuts)
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        cls = d.GetClass()
        if cls == 'PCB_LINE' or cls == 'PCB_SHAPE':
            try:
                s, e = d.GetStart(), d.GetEnd()
                out['outline'].append({'type': 'line', 'a': [s.x / 1e6, s.y / 1e6], 'b': [e.x / 1e6, e.y / 1e6]})
            except Exception:
                pass
        elif cls == 'PCB_ARC':
            try:
                c = d.GetCenter(); s = d.GetStart(); e = d.GetEnd()
                out['outline'].append({'type': 'arc', 'c': [c.x / 1e6, c.y / 1e6],
                    'a': [s.x / 1e6, s.y / 1e6], 'b': [e.x / 1e6, e.y / 1e6]})
            except Exception:
                pass

# netclasses from project
pro = json.load(open('/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pro'))
nc = pro.get('net_settings', {}).get('classes', [])
for c in nc:
    out['netclasses'].append({'name': c.get('name'), 'clearance': c.get('clearance'),
        'track_width': c.get('track_width'), 'via_diameter': c.get('via_diameter'),
        'via_drill': c.get('via_drill')})
out['net_class_assignments'] = pro.get('net_settings', {}).get('net_class_assignments', [])

json.dump(out, open('/home/testuser/projects/mppt_100w_controller/work/phase2/all_copper.json', 'w'))
print('footprints:', len(out['footprints']), 'pads:', len(out['pads']),
      'tracks:', len(out['tracks']), 'vias:', len(out['vias']), 'outline:', len(out['outline']))
print('netclasses:')
for c in out['netclasses']:
    print('  ', c)
print('assignments:')
for a in out['net_class_assignments']:
    print('  ', a)