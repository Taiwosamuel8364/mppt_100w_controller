#!/usr/bin/env python3
"""Classify remaining unconnected pairs by free-space reachability."""
import sys, json, math, re, time
import numpy as np
sys.path.insert(0,'work')
from grid_router2 import GridRouter, cell_of, NX, NY
from collections import deque

GEO=sys.argv[1] if len(sys.argv)>1 else 'work/geo_cur.json'
DRC=sys.argv[2] if len(sys.argv)>2 else 'work/refill_drc.json'
r=GridRouter(GEO)
geo=r.geo
drc=json.load(open(DRC))
pads_by_ref={(p['ref'],p['pin']):p for p in geo['pads']}
tracks=geo['tracks']; vias=geo['vias']

def parse_net(desc):
    m=re.search(r'\[(/[^\]]+)\]',desc); return m.group(1) if m else None

def find_item(it):
    desc=it['description']; x=it['pos']['x']; y=it['pos']['y']; net=parse_net(desc)
    if desc.startswith('Pad ') or desc.startswith('PTH pad '):
        m=re.match(r'(?:PTH )?[Pp]ad (\S+) \[[^\]]+\] of (\S+?)(?: on|$)',desc)
        pin,ref=m.group(1),m.group(2)
        p=pads_by_ref.get((ref,pin))
        if p is None:
            best=None
            for pp in geo['pads']:
                if pp['ref']==ref and pp['net']==net:
                    dd=math.hypot(pp['x']-x,pp['y']-y)
                    if best is None or dd<best[0]: best=(dd,pp)
            p=best[1]
        if p['through']: layers=(0,1)
        elif p['layer']==0: layers=(0,)
        else: layers=(1,)
        return {'kind':'pad','net':net,'label':p['ref']+'.'+p['pin'],'pt':(p['x'],p['y']),'layers':layers,'poly':p}
    if desc.startswith('Track '):
        m=re.search(r'length ([\d.]+) mm',desc); L=float(m.group(1))
        m2=re.search(r'on ([FB])\.Cu',desc); layer=0 if m2.group(1)=='F' else 2
        best=None
        for t in tracks:
            if t['net']!=net or t['layer']!=layer: continue
            l=math.hypot(t['b'][0]-t['a'][0],t['b'][1]-t['a'][1])
            if abs(l-L)>0.005: continue
            dd=min(math.hypot(t['a'][0]-x,t['a'][1]-y),math.hypot(t['b'][0]-x,t['b'][1]-y))
            if best is None or dd<best[0]: best=(dd,t)
        t=best[1]
        return {'kind':'track','net':net,'label':f'track@{t["a"]}','pt':tuple(t['a']),'pt2':tuple(t['b']),'layers':(0,) if layer==0 else (1,),'track':t}
    if desc.startswith('Via '):
        best=None
        for v in vias:
            if v['net']!=net: continue
            dd=math.hypot(v['p'][0]-x,v['p'][1]-y)
            if best is None or dd<best[0]: best=(dd,v)
        v=best[1]
        return {'kind':'via','net':net,'label':f'via@{v["p"]}','pt':tuple(v['p']),'layers':(0,1),'via':v}
    if desc.startswith('Zone'):
        return {'kind':'zone','net':net,'label':'zone','pt':None,'layers':()}
    return None

def combined_comp(net, pt, layers, kind='signal', w=0.25, max_cells=400000):
    freeF,freeB,_=r.free_mask(net,kind,w)
    fF=np.frombuffer(freeF,dtype=np.uint8).reshape(NY,NX)
    fB=np.frombuffer(freeB,dtype=np.uint8).reshape(NY,NX)
    vF,vB,_=r.via_free_mask(net,False)
    vFa=np.frombuffer(vF,dtype=np.uint8).reshape(NY,NX)
    N=NY*NX
    seen=np.zeros(2*N,dtype=bool)
    i0,j0=cell_of(*pt)
    q=deque()
    for li in layers:
        f=fF if li==0 else fB
        if f[j0,i0] and not seen[li*N+j0*NX+i0]:
            seen[li*N+j0*NX+i0]=1; q.append(li*N+j0*NX+i0)
    fflat=[fF.ravel(),fB.ravel()]; vflat=vFa.ravel()
    cnt=0
    while q:
        idx=q.popleft(); cnt+=1
        if cnt>max_cells: return seen, cnt, True
        li=0 if idx<N else 1; k=idx-li*N
        j,i=divmod(k,NX)
        fl=fflat[li]
        for di,dj in ((1,0),(-1,0),(0,1),(0,-1)):
            ni=i+di; nj=j+dj
            if 0<=ni<NX and 0<=nj<NY:
                nk=nj*NX+ni; nidx=li*N+nk
                if fl[nk] and not seen[nidx]:
                    seen[nidx]=1; q.append(nidx)
        if vflat[k]:
            oli=1-li; nidx=oli*N+k
            if fflat[oli][k] and not seen[nidx]:
                seen[nidx]=1; q.append(nidx)
    return seen, cnt, False

if __name__=='__main__':
    rows=[]
    for idx,u in enumerate(drc['unconnected_items']):
        a=find_item(u['items'][0]); b=find_item(u['items'][1])
        if a is None or b is None or a['net']=='/GND': continue
        net=a['net']
        seen,cnt,capped=combined_comp(net,a['pt'],a['layers'])
        # check if b anchor reachable
        reach=False
        for bp in [b['pt']] + ([b['pt2']] if 'pt2' in b else []):
            i,j=cell_of(*bp)
            for li in b['layers']:
                if seen[li*NY*NX+j*NX+i]: reach=True
        # bbox of comp
        bb=''
        if not capped:
            for li in (0,1):
                m=seen[li*NY*NX:(li+1)*NY*NX].reshape(NY,NX)
                ys,xs=np.where(m)
                if len(xs): bb+=f'L{li}:{len(xs)} x{97+xs.min()*0.1:.1f}-{97+xs.max()*0.1:.1f} y{58.5+ys.min()*0.1:.1f}-{58.5+ys.max()*0.1:.1f} '
        print(f'{idx:2d} {net:15s} A={a["label"]:24s} B={b["label"]:24s} comp={cnt}{"+" if capped else ""} reachB={reach} {bb}', flush=True)
        rows.append({'idx':idx,'net':net,'a':a['label'],'b':b['label'],'comp':cnt,'capped':capped,'reach':reach})
    json.dump(rows, open('work/pair_reach.json','w'), indent=1)
