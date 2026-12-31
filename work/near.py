import json, math, sys
g=json.load(open(sys.argv[1]))
def seg_dist(ax,ay,bx,by,px,py):
    dx,dy=bx-ax,by-ay; L2=dx*dx+dy*dy
    if L2==0: return math.hypot(px-ax,py-ay)
    t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(ax+t*dx-px, ay+t*dy-py)
def near(x,y,r):
    print(f'=== near ({x},{y}) r={r}')
    for t in g['tracks']:
        d=seg_dist(t['a'][0],t['a'][1],t['b'][0],t['b'][1],x,y)
        if d<r+t['width']/2:
            print(f"  T L{t['layer']} {t['net']:15s} w{t['width']} {t['a']}->{t['b']} d={d:.2f} len={math.hypot(t['b'][0]-t['a'][0],t['b'][1]-t['a'][1]):.2f}")
    for v in g['vias']:
        d=math.hypot(v['p'][0]-x,v['p'][1]-y)
        if d<r+v['size']/2:
            print(f"  V {v['net']:15s} {v['p']} {v['size']} d={d:.2f}")
    for p in g['pads']:
        if math.hypot(p['x']-x,p['y']-y)<r+0.6:
            print(f"  P {p['net']:15s} {p['ref']}.{p['pin']} ({p['x']},{p['y']}) {p['w']}x{p['h']} L{p['layer']}")
for a in sys.argv[2:]:
    x,y,r=a.split(',')
    near(float(x),float(y),float(r))
