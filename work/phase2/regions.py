#!/usr/bin/python3.15
"""Region queries over all_copper.json: list copper items in a box, grouped."""
import json, sys, math
from collections import Counter

D = json.load(open('/home/testuser/projects/mppt_100w_controller/work/phase2/all_copper.json'))

def in_box(x, y, x0, y0, x1, y1):
    return x0 <= x <= x1 and y0 <= y <= y1

def query(x0, y0, x1, y1, label=''):
    print(f'=== REGION {label}: ({x0},{y0})-({x1},{y1}) ===')
    pads = [p for p in D['pads'] if in_box(p['x'], p['y'], x0, y0, x1, y1)]
    trks = [t for t in D['tracks'] if (in_box(*t['a'], x0, y0, x1, y1) and in_box(*t['b'], x0, y0, x1, y1))]
    vias = [v for v in D['vias'] if in_box(v['x'], v['y'], x0, y0, x1, y1)]
    print(f'  pads: {len(pads)}  tracks(fully inside): {len(trks)}  vias: {len(vias)}')
    # pads grouped by ref
    byref = Counter(p['ref'] for p in pads)
    print('  pad refs:', dict(sorted(byref.items())))
    # non-/3V3,/GND nets detail
    for p in sorted(pads, key=lambda p: (p['ref'], p['pad'])):
        if p['net'] not in ('/GND',):
            print(f"    PAD {p['ref']}.{p['pad']} [{p['net']}] @ ({p['x']:.3f},{p['y']:.3f}) {p['w']:.2f}x{p['h']:.2f} shape{p['shape']} L:{p['layer']} orient:{p['orient']:.1f}")
    lnets = Counter(t['net'] for t in trks)
    print('  track nets:', dict(lnets.most_common(12)))
    vnets = Counter(v['net'] for v in vias)
    print('  via nets:', dict(vnets.most_common(12)))
    return pads, trks, vias

if __name__ == '__main__':
    # layer distribution
    lt = Counter(t['layer'] for t in D['tracks'])
    print('track layer distribution (0=F.Cu,31=B.Cu):', dict(lt))
    # U11 footprint
    u11 = [f for f in D['footprints'] if f['ref'] == 'U11']
    print('U11 fp:', u11)
    u11pads = [p for p in D['pads'] if p['ref'] == 'U11']
    print(f'U11 pads: {len(u11pads)}')
    for p in sorted(u11pads, key=lambda p: int(p['pad']) if p['pad'].isdigit() else 999):
        print(f"  U11.{p['pad']} [{p['net']}] @ ({p['x']:.4f},{p['y']:.4f}) {p['w']:.2f}x{p['h']:.2f} orient:{p['orient']:.1f}")