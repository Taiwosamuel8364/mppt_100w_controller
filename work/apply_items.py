#!/usr/bin/python3
"""Add new track/via items from a route JSON to the board (addition only)."""
import pcbnew, json, sys

BOARD = sys.argv[1]
ROUTES = sys.argv[2]
b = pcbnew.LoadBoard(BOARD)
data = json.load(open(ROUTES))
items = data['new_items'] if isinstance(data, dict) else data
n_tr = n_via = 0
for it in items:
    net = b.FindNet(it['net'])
    if net is None:
        print('NO NET', it['net']); continue
    if it['type'] == 'track':
        t = pcbnew.PCB_TRACK(b)
        t.SetStart(pcbnew.VECTOR2I(int(round(it['a'][0] * 1e6)), int(round(it['a'][1] * 1e6))))
        t.SetEnd(pcbnew.VECTOR2I(int(round(it['b'][0] * 1e6)), int(round(it['b'][1] * 1e6))))
        t.SetLayer(int(it.get('layer', 0)))
        t.SetWidth(int(round(it['width'] * 1e6)))
        t.SetNet(net)
        b.Add(t); n_tr += 1
    elif it['type'] == 'via':
        v = pcbnew.PCB_VIA(b)
        v.SetPosition(pcbnew.VECTOR2I(int(round(it['p'][0] * 1e6)), int(round(it['p'][1] * 1e6))))
        v.SetWidth(int(round(it['size'] * 1e6)))
        v.SetDrill(int(round(it['drill'] * 1e6)))
        v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(net)
        b.Add(v); n_via += 1
pcbnew.SaveBoard(BOARD, b)
print('added tracks', n_tr, 'vias', n_via)
