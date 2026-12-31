#!/usr/bin/python3
"""Refill all copper zones on a board (in place). Usage: pour_zones.py BOARD"""
import pcbnew, sys

path = sys.argv[1]
b = pcbnew.LoadBoard(path)
zones = list(b.Zones())
print(f'zones: {len(zones)}')
filler = pcbnew.ZONE_FILLER(b)
ok = filler.Fill(zones, True)  # True = refill even if already filled
print('fill result:', ok)
# report filled polygon counts per zone
for z in zones:
    try:
        data = z.GetFilledPolysList(z.GetLayer())
        print(f'zone {z.GetNetname()} layer {z.GetLayer()}: {len(data)} filled polys')
    except Exception as e:
        print(f'zone {z.GetNetname()}: report failed {e}')
pcbnew.SaveBoard(path, b)
print('saved', path)