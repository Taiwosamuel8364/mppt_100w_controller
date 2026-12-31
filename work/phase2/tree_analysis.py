#!/usr/bin/env python3.15
"""Reconstruct /3V3 islands + the 15 DRC pairs as a tree; quantify impact of island G."""
import json, math
d=json.load(open('threev3_items.json'))
pads=d['pads']; tracks=d['tracks']
# --- build node list: pads + track endpoints, merge coincident points ---
nodes=[]  # (x,y,label)
def add(x,y,lab):
    for i,(nx,ny,_) in enumerate(nodes):
        if abs(nx-x)<0.05 and abs(ny-y)<0.05: return i
    nodes.append((x,y,lab)); return len(nodes)-1
for p in pads:
    add(p['x'],p['y'],f"{p['ref']}.{p['pad']}")
for ti,t in enumerate(tracks):
    a=add(t['a'][0],t['a'][1],f"T{ti}a"); b=add(t['b'][0],t['b'][1],f"T{ti}b")
# --- union-find ---
par=list(range(len(nodes)))
def find(x):
    while par[x]!=x: par[x]=par[par[x]]; x=par[x]
    return x
def uni(a,b):
    ra,rb=find(a),find(b)
    if ra!=rb: par[ra]=rb
# each track joins its two endpoints
for t in tracks:
    ai=min((i for i,(x,y,_) in enumerate(nodes) if abs(x-t['a'][0])<0.05 and abs(y-t['a'][1])<0.05),key=lambda i:i)
    bi=min((i for i,(x,y,_) in enumerate(nodes) if abs(x-t['b'][0])<0.05 and abs(y-t['b'][1])<0.05),key=lambda i:i)
    uni(ai,bi)
islands={}
for i,(x,y,lab) in enumerate(nodes):
    islands.setdefault(find(i),[]).append((x,y,lab))
isl_list=sorted(islands.keys())
isl_id={r:chr(65+k) for k,r in enumerate(isl_list)}
def island_of(x,y):
    best=None;bd=1e9
    for r in isl_list:
        for (nx,ny,_) in islands[r]:
            dd=math.hypot(nx-x,ny-y)
            if dd<bd:bd=dd;best=r
    return isl_id[best],bd
print(f"{len(nodes)} nodes -> {len(isl_list)} islands")
for r in isl_list:
    labs=",".join(l for _,_,l in islands[r])
    print(f"  {isl_id[r]}: {labs}")
# --- DRC pairs ---
drc=json.load(open('/home/testuser/.agent_eda/cache/scratch/drc_phase2_base.json'))
pairs=[]
for u in drc['unconnected_items']:
    desc=u.get('description','')
    if '/3V3' not in desc and '3V3' not in desc: continue
    its=u['items']
    if len(its)!=2: continue
    p1=its[0]['pos']; p2=its[1]['pos']
    i1,_=island_of(p1['x'],p1['y']); i2,_=island_of(p2['x'],p2['y'])
    pairs.append((i1,i2))
print(f"\n{len(pairs)} /3V3 DRC pairs:")
from collections import defaultdict
deg=defaultdict(int)
for a,b in pairs: deg[a]+=1; deg[b]+=1
for a,b in pairs: print(f"  {a}-{b}")
print("degrees:", dict(sorted(deg.items())))
# --- components after removing G ---
G='G'
adj=defaultdict(set)
for a,b in pairs:
    if a==G or b==G: continue
    adj[a].add(b); adj[b].add(a)
seen=set(); comps=[]
for n in list(set(list(deg.keys()))):
    if n==G or n in seen: continue
    stack=[n]; comp=set()
    while stack:
        x=stack.pop()
        if x in comp: continue
        comp.add(x); stack.extend(adj[x]-comp)
    seen|=comp; comps.append(sorted(comp))
print(f"\nRemoving G -> {len(comps)} components among non-G islands:")
for c in comps: print(f"  {'+'.join(c)}")
print(f"G edges: {[f'{a}-{b}' for a,b in pairs if a==G or b==G]}")