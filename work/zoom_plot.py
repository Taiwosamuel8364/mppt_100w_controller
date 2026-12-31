#!/usr/bin/env python3
"""Zoomed board plot with 1mm grid and pad labels."""
import json, sys
GEO, OUT = sys.argv[1], sys.argv[2]
X0, Y0, X1, Y1 = [float(v) for v in sys.argv[3].split(',')]
HILITE = sys.argv[4].split(',') if len(sys.argv) > 4 and sys.argv[4] else []
S = 32.0
W, H = (X1-X0)*S, (Y1-Y0)*S
def px(x): return (x-X0)*S
def py(y): return (y-Y0)*S
geo=json.load(open(GEO))
svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{W:.0f}" height="{H:.0f}" viewBox="0 0 {W:.0f} {H:.0f}">',
     '<rect width="100%" height="100%" fill="white"/>']
for gx in range(int(X0), int(X1)+1):
    svg.append(f'<line x1="{px(gx):.1f}" y1="0" x2="{px(gx):.1f}" y2="{H:.1f}" stroke="#f0f0f0" stroke-width="0.7"/>')
    svg.append(f'<text x="{px(gx)+2:.1f}" y="11" font-size="10" fill="#aaa">{gx}</text>')
for gy in range(int(Y0), int(Y1)+1):
    svg.append(f'<line x1="0" y1="{py(gy):.1f}" x2="{W:.1f}" y2="{py(gy):.1f}" stroke="#f0f0f0" stroke-width="0.7"/>')
    svg.append(f'<text x="2" y="{py(gy)+11:.1f}" font-size="10" fill="#aaa">{gy}</text>')
def poly_d(pts): return 'M '+' L '.join(f'{px(x):.2f},{py(y):.2f}' for x,y in pts)+' Z'
for p in geo['pads']:
    layers = geo['copper'] if p['through'] else [p['layer']]
    if 0 not in layers: continue
    hi = p['net'] in HILITE
    col = '#e60000' if hi else '#2a6fdb'
    op = 0.95 if hi else 0.8
    if HILITE and not hi: op=0.35
    pts=p.get('poly') or [(p['x']-p['w']/2,p['y']-p['h']/2),(p['x']+p['w']/2,p['y']-p['h']/2),(p['x']+p['w']/2,p['y']+p['h']/2),(p['x']-p['w']/2,p['y']+p['h']/2)]
    svg.append(f'<path d="{poly_d(pts)}" fill="{col}" fill-opacity="{op:.2f}" stroke="#222" stroke-width="0.4"/>')
    if p['x']>X0-1 and p['x']<X1+1 and p['y']>Y0-1 and p['y']<Y1+1:
        svg.append(f'<text x="{px(p["x"])+2:.1f}" y="{py(p["y"])-2:.1f}" font-size="8" fill="#000">{p["ref"]}.{p["pin"]}</text>')
for t in geo['tracks']:
    if t['layer']!=0: continue
    hi = t['net'] in HILITE
    col = '#e60000' if hi else ('#cc6600' if t['width']>=1.99 else '#cc9900')
    op = 0.8 if (not HILITE or hi) else 0.25
    svg.append(f'<line x1="{px(t["a"][0]):.2f}" y1="{py(t["a"][1]):.2f}" x2="{px(t["b"][0]):.2f}" y2="{py(t["b"][1]):.2f}" stroke="{col}" stroke-opacity="{op:.2f}" stroke-width="{max(1.0,t["width"]*S):.1f}" stroke-linecap="round"/>')
for v in geo['vias']:
    svg.append(f'<circle cx="{px(v["p"][0]):.2f}" cy="{py(v["p"][1]):.2f}" r="{v["size"]/2*S:.2f}" fill="none" stroke="#008000" stroke-width="1.2"/>')
svg.append('</svg>')
open(OUT,'w').write('\n'.join(svg))
print('wrote',OUT)
