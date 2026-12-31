"""Check proposed stub-4 B.Cu detour against all foreign B.Cu copper (shapely).
Path: (141.75,114.45) -> (141.45,116.90) -> (141.55,117.45)
Rules: clearance 0.15 (Default class); my track half-width 0.125.
Foreign B.Cu copper buffers: track w/2+0.15, via size/2+0.15, pad poly +0.15.
Same-net (/GND) and my own new items excluded. F.Cu copper excluded (different layer)."""
import json
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union

g = json.load(open('/home/testuser/projects/mppt_100w_controller/work/geo_p1.json'))
p1 = json.load(open('/home/testuser/projects/mppt_100w_controller/work/p1_stubs_all.json'))

PATH = [(141.75, 114.45), (141.45, 116.90), (141.55, 117.45)]
my_line = LineString(PATH)
CLR = 0.15
HW = 0.125
need = HW + CLR  # 0.275 from my centerline

# my own items to exclude (same net /GND): my vias + my tracks
my_pts = [tuple(it['p']) for it in p1['new_items'] if it['type'] == 'via']
my_segs = [LineString([it['a'], it['b']]) for it in p1['new_items']
           if it['type'] == 'track' and it['net'] == '/GND']

viol = []
# 1. B.Cu foreign tracks
for t in g['tracks']:
    if t['layer'] != 2 or t['net'] == '/GND':
        continue
    seg = LineString([t['a'], t['b']])
    d = my_line.distance(seg)
    req = need + t['width'] / 2
    if d < req - 1e-9:
        viol.append(('track', t['net'], t['a'], t['b'], round(d, 4), round(req, 4)))
# 2. vias (all layers - via annular rings exist on B.Cu too)
for v in g['vias']:
    if v['net'] == '/GND':
        continue
    p = Point(v['p'])
    d = my_line.distance(p)
    req = need + v['size'] / 2
    if d < req - 1e-9:
        viol.append(('via', v['net'], v['p'], None, round(d, 4), round(req, 4)))
# 3. B.Cu pads (through-hole or B.Cu layer) - use bounding poly approx via hw/hh
for pd in g['pads']:
    if pd['net'] == '/GND':
        continue
    if not (pd.get('through') or pd.get('layer') == 2):
        continue
    # approximate pad as its polygon if present, else rect
    if pd.get('poly'):
        from shapely.geometry import Polygon
        padg = Polygon(pd['poly'])
    else:
        padg = box(pd['x']-pd['hw'], pd['y']-pd['hh'], pd['x']+pd['hw'], pd['y']+pd['hh'])
    d = my_line.distance(padg)
    if d < CLR - 1e-9:  # pad edge to my track edge: centerline dist must be >= CLR + HW + pad... padg is edge already
        viol.append(('pad', f"{pd['ref']}.{pd['pin']}", (pd['x'], pd['y']), None, round(d, 4), CLR))

print(f'proposed path violations: {len(viol)}')
for v in viol:
    print('  ', v)

# also report min distances to nearest foreign B.Cu items for info
near = []
for t in g['tracks']:
    if t['layer'] == 2 and t['net'] != '/GND':
        near.append((my_line.distance(LineString([t['a'], t['b']])), 'T', t['net']))
for v in g['vias']:
    if v['net'] != '/GND':
        near.append((my_line.distance(Point(v['p'])), 'V', v['net']))
near.sort()
print('nearest foreign B.Cu copper:', [(round(d,3), k, n) for d, k, n in near[:6]])