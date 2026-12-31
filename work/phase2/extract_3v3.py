#!/usr/bin/python3.15
"""Extract all /3V3 copper items (pads, tracks, vias) + zones from the board."""
import pcbnew, json

b = pcbnew.LoadBoard('/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pcb')
net = b.FindNet('/3V3')
code = net.GetNetCode()
out = {'pads': [], 'tracks': [], 'vias': [], 'zones': []}
for fp in b.GetFootprints():
    for pad in fp.Pads():
        n = pad.GetNet()
        if n is not None and n.GetNetCode() == code:
            p = pad.GetPosition()
            out['pads'].append({'ref': fp.GetReference(), 'pad': pad.GetPadName(),
                'x': p.x / 1e6, 'y': p.y / 1e6, 'layer': pad.GetLayerName()})
for t in b.GetTracks():
    n = t.GetNet()
    if n is not None and n.GetNetCode() == code:
        if isinstance(t, pcbnew.PCB_VIA):
            p = t.GetPosition()
            out['vias'].append({'p': [p.x / 1e6, p.y / 1e6], 'size': t.GetWidth() / 1e6,
                'drill': t.GetDrill() / 1e6, 'uuid': t.GetUuid().AsString()})
        else:
            s, e = t.GetStart(), t.GetEnd()
            out['tracks'].append({'a': [s.x / 1e6, s.y / 1e6], 'b': [e.x / 1e6, e.y / 1e6],
                'layer': int(t.GetLayer()), 'width': t.GetWidth() / 1e6})
for z in b.Zones():
    bb = z.GetBoundingBox()
    out['zones'].append({'net': z.GetNetname(), 'layer': int(z.GetLayer()),
        'filled': bool(z.IsFilled()),
        'bbox': [bb.GetX() / 1e6, bb.GetY() / 1e6, bb.GetEnd().x / 1e6, bb.GetEnd().y / 1e6]})
json.dump(out, open('/home/testuser/projects/mppt_100w_controller/work/phase2/threev3_items.json', 'w'), indent=1)
print('pads:', len(out['pads']), 'tracks:', len(out['tracks']), 'vias:', len(out['vias']), 'zones:', len(out['zones']))
for p in out['pads']:
    print(f"  PAD {p['ref']}.{p['pad']} @ ({p['x']:.4f},{p['y']:.4f}) {p['layer']}")
for t in out['tracks']:
    print(f"  TRK L{t['layer']} w{t['width']:.2f} ({t['a'][0]:.4f},{t['a'][1]:.4f})->({t['b'][0]:.4f},{t['b'][1]:.4f}) {t['uuid'][:8]}")
for v in out['vias']:
    print(f"  VIA ({v['p'][0]:.4f},{v['p'][1]:.4f}) s{v['size']:.2f} d{v['drill']:.2f} {v['uuid'][:8]}")
for z in out['zones']:
    print('  ZONE', z['net'], 'layer', z['layer'], 'filled', z['filled'], 'outline pts', len(z['outline']))