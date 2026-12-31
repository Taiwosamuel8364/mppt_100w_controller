import json, sys, math
from shapely.geometry import Polygon, LineString, Point, box
g=json.load(open(sys.argv[1] if len(sys.argv)>1 else 'work/geo_trim.json'))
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
    items.append({'kind':'pad','label':f"{p['ref']}.{p['pin']}",'pt':(p['x'],p['y']),'layers':layers,'geom':pad_poly(p)})
for t in g['tracks']:
    if t['net']!='/GND': continue
    items.append({'kind':'track','label':f"trk{t['a']}-{t['b']}",'pt':tuple(t['a']),'layers':{0 if t['layer']==0 else 2},'geom':LineString([t['a'],t['b']]).buffer(t['width']/2)})
for v in g['vias']:
    if v['net']!='/GND': continue
    items.append({'kind':'via','label':f"via{v['p']}",'pt':tuple(v['p']),'layers':{0,2},'geom':Point(v['p']).buffer(v['size']/2)})
for i,o in enumerate(isl):
    poly=Polygon(o['outer'],o['holes']).buffer(0)
    items.append({'kind':'zone','label':f'zone{i}','pt':None,'layers':{2},'geom':poly})
n=len(items); par=list(range(n))
def find(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
def union(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: par[rb]=ra
for i in range(n):
    bi=items[i]['geom'].bounds; li=items[i]['layers']
    for j in range(i+1,n):
        if not li.intersection(items[j]['layers']): continue
        bj=items[j]['geom'].bounds
        if bi[2]<bj[0]-0.01 or bj[2]<bi[0]-0.01 or bi[3]<bj[1]-0.01 or bj[3]<bi[1]-0.01: continue
        if items[i]['geom'].intersects(items[j]['geom']): union(i,j)
comps={}
for i in range(n): comps.setdefault(find(i),[]).append(i)
main_key=max(comps, key=lambda k: len(comps[k]))
main=comps[main_key]
anchors=[]
for i in main:
    it=items[i]
    if it['kind']=='via': anchors.append({'label':it['label'],'pt':it['pt'],'layers':[0,1]})
    elif it['kind']=='pad': anchors.append({'label':it['label'],'pt':it['pt'],'layers':[0,1] if len(it['layers'])==2 else ([0] if 0 in it['layers'] else [1])})
small=[]
for k,idxs in comps.items():
    if k==main_key: continue
    small.append({'items':[{'kind':items[i]['kind'],'label':items[i]['label'],'pt':items[i]['pt']} for i in idxs]})
json.dump({'anchors':anchors,'small':small}, open('work/gnd_anchor.json','w'), indent=1)
print('main items', len(main), 'anchors', len(anchors), 'small comps', len(small))
