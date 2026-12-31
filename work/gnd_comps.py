import json, math, sys
from shapely.geometry import Polygon, LineString, Point, box
g=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'work/geo_cur.json'))
isl=json.load(open('work/zone_islands.json'))
items=[]
def pad_poly(p):
    if p.get('poly'):
        poly=Polygon(p['poly'])
        if not poly.is_valid: poly=poly.buffer(0)
        return poly
    return box(p['x']-p['w']/2,p['y']-p['h']/2,p['x']+p['w']/2,p['y']+p['h']/2)
for p in g['pads']:
    if p['net']!='/GND': continue
    layers={0,2} if p['through'] else ({0} if p['layer']==0 else {2})
    items.append({'kind':'pad','label':f"{p['ref']}.{p['pin']}",'layers':layers,'geom':pad_poly(p)})
for t in g['tracks']:
    if t['net']!='/GND': continue
    items.append({'kind':'track','label':f"trk{t['a']}-{t['b']}",'layers':{0 if t['layer']==0 else 2},'geom':LineString([t['a'],t['b']]).buffer(t['width']/2)})
for v in g['vias']:
    if v['net']!='/GND': continue
    items.append({'kind':'via','label':f"via{v['p']}",'layers':{0,2},'geom':Point(v['p']).buffer(v['size']/2)})
for i,o in enumerate(isl):
    poly=Polygon(o['outer'],o['holes']).buffer(0)
    items.append({'kind':'zone','label':f'zone{i} area{poly.area:.1f}','layers':{2},'geom':poly})
n=len(items)
par=list(range(n))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: par[rb]=ra
for i in range(n):
    bi=items[i]['geom'].bounds
    li=items[i]['layers']
    for j in range(i+1,n):
        if not (li.intersection(items[j]['layers'])): continue
        bj=items[j]['geom'].bounds
        if bi[2]<bj[0]-0.01 or bj[2]<bi[0]-0.01 or bi[3]<bj[1]-0.01 or bj[3]<bi[1]-0.01: continue
        if items[i]['geom'].intersects(items[j]['geom']):
            union(i,j)
comps={}
for i in range(n):
    comps.setdefault(find(i),[]).append(i)
print('GND components:', len(comps))
for r,idxs in sorted(comps.items(), key=lambda kv:-len(kv[1])):
    labs=[items[i]['label'] for i in idxs]
    kinds={}
    for i in idxs: kinds[items[i]['kind']]=kinds.get(items[i]['kind'],0)+1
    print(f'--- comp size {len(idxs)} {kinds}')
    shown=[l for l in labs if not l.startswith('zone')]
    print('   ', shown[:80])
    print('   zones:', [l for l in labs if l.startswith('zone')])
