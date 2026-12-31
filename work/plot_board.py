#!/usr/bin/env python3
"""Render board geometry JSON to SVG (optionally filtered/highlighted)."""
import json, sys, math

GEO = sys.argv[1]
OUT = sys.argv[2]
HILITE = sys.argv[3].split(',') if len(sys.argv) > 3 and sys.argv[3] else []
LAYER = sys.argv[4] if len(sys.argv) > 4 else 'F'
X0, Y0, X1, Y1 = [float(v) for v in sys.argv[5].split(',')] if len(sys.argv) > 5 else [96.5, 58.0, 217.5, 148.5]
S = 14.0
W, H = (X1 - X0) * S, (Y1 - Y0) * S
def px(x): return (x - X0) * S
def py(y): return (y - Y0) * S

geo = json.load(open(GEO))
svg = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">']
svg.append(f'<rect width="100%" height="100%" fill="white"/>')
# grid every 5mm
for gx in range(int(X0 // 5 * 5), int(X1) + 1, 5):
    if gx < X0: continue
    svg.append(f'<line x1="{px(gx):.1f}" y1="0" x2="{px(gx):.1f}" y2="{H:.1f}" stroke="#ececec" stroke-width="0.8"/>')
    svg.append(f'<text x="{px(gx)+2:.1f}" y="13" font-size="12" fill="#999">{gx}</text>')
for gy in range(int(Y0 // 5 * 5), int(Y1) + 1, 5):
    if gy < Y0: continue
    svg.append(f'<line x1="0" y1="{py(gy):.1f}" x2="{W:.1f}" y2="{py(gy):.1f}" stroke="#ececec" stroke-width="0.8"/>')
    svg.append(f'<text x="2" y="{py(gy)+13:.1f}" font-size="12" fill="#999">{gy}</text>')

def poly_d(pts):
    return 'M ' + ' L '.join(f'{px(x):.2f},{py(y):.2f}' for x, y in pts) + ' Z'

# board edge
svg.append(f'<rect x="{px(geo["edge"][0]):.2f}" y="{py(geo["edge"][1]):.2f}" width="{(geo["edge"][2]-geo["edge"][0])*S:.2f}" height="{(geo["edge"][3]-geo["edge"][1])*S:.2f}" fill="none" stroke="#000" stroke-width="2"/>')

def layer_of(item):
    return item.get('layer', 0)

# pads
for p in geo['pads']:
    layers = geo['copper'] if p['through'] else [p['layer']]
    on = (0 in layers) if LAYER == 'F' else (31 in layers)
    if not on: continue
    hi = p['net'] in HILITE
    col = '#1f77b4' if not HILITE else ('#e60000' if hi else '#dddddd')
    op = 1.0 if not HILITE else (1.0 if hi else 0.35)
    pts = p['poly'] if p.get('poly') else [
        (p['x']-p['w']/2, p['y']-p['h']/2), (p['x']+p['w']/2, p['y']-p['h']/2),
        (p['x']+p['w']/2, p['y']+p['h']/2), (p['x']-p['w']/2, p['y']+p['h']/2)]
    svg.append(f'<path d="{poly_d(pts)}" fill="{col}" fill-opacity="{op*0.85:.2f}" stroke="#333" stroke-width="0.4"/>')
    if hi:
        svg.append(f'<circle cx="{px(p["x"]):.1f}" cy="{py(p["y"]):.1f}" r="3" fill="#00a000"/>')
        svg.append(f'<text x="{px(p["x"])+4:.1f}" y="{py(p["y"])-3:.1f}" font-size="11" fill="#005000">{p["ref"]}.{p["pin"]}</text>')

# tracks
for t in geo['tracks']:
    on = (t['layer'] == 0) if LAYER == 'F' else (t['layer'] == 31)
    if not on: continue
    hi = t['net'] in HILITE
    if HILITE:
        col = '#e60000' if hi else '#cccccc'
        op = 0.95 if hi else 0.25
    else:
        col = '#cc3333' if t['width'] >= 1.99 else '#cc8800'
        op = 0.85
    w = max(1.0, t['width'] * S)
    svg.append(f'<line x1="{px(t["a"][0]):.2f}" y1="{py(t["a"][1]):.2f}" x2="{px(t["b"][0]):.2f}" y2="{py(t["b"][1]):.2f}" stroke="{col}" stroke-opacity="{op:.2f}" stroke-width="{w:.1f}" stroke-linecap="round"/>')

# vias
for v in geo['vias']:
    hi = v['net'] in HILITE
    col = '#008000' if not HILITE else ('#e60000' if hi else '#bbbbbb')
    r = v['size'] / 2 * S
    svg.append(f'<circle cx="{px(v["p"][0]):.2f}" cy="{py(v["p"][1]):.2f}" r="{r:.2f}" fill="none" stroke="{col}" stroke-width="1.2"/>')
    svg.append(f'<circle cx="{px(v["p"][0]):.2f}" cy="{py(v["p"][1]):.2f}" r="{max(1.0, v["drill"]/2*S):.2f}" fill="none" stroke="{col}" stroke-width="0.6"/>')

# footprint refs (centres)
if not HILITE:
    for fp in geo['footprints']:
        svg.append(f'<text x="{px(fp["x"]):.1f}" y="{py(fp["y"]):.1f}" font-size="10" fill="#444" text-anchor="middle">{fp["ref"]}</text>')
svg.append('</svg>')
open(OUT, 'w').write('\n'.join(svg))
print('wrote', OUT)
