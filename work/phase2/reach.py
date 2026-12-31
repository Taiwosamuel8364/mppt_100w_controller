#!/usr/bin/env python3.15
"""Per-layer reachability for all 15 /3V3 links: is start/goal free, and is goal
reachable from start on F.Cu / B.Cu separately? (flood-fill, per incremental-routing ref)"""
import json, math, fnmatch
from collections import deque
import numpy as np
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
RES=0.1;X0,Y0=96.0,57.0;NX=1220;NY=930
W=0.3;SAFETY=0.08;VIA_SIZE=0.6;CLR_DEF=0.15;CLR_PWR=0.25;EDGE=0.5
BRD=(97.0,58.5,217.0,148.5);NET='/3V3'
P8A=['*BUCK_VIN*','/SW','*VOUT*','*PV_IN*','*PV_PROT*','*BAT_PROT*','*Q2_SRC*']
def clr(net):
    u=(net or '').upper()
    return CLR_PWR if any(fnmatch.fnmatch(u,p.upper()) for p in P8A) else CLR_DEF
D=json.load(open(f'{WORK}/all_copper.json'))
PTH=json.load(open(f'{WORK}/pth_pads.json'))
pth_set={(p['ref'],p['pad']) for p in PTH}
def gx(x):return min(max(int(math.floor((x-X0)/RES)),0),NX-1)
def gy(y):return min(max(int(math.floor((y-Y0)/RES)),0),NY-1)
def cx(i):return X0+(i+0.5)*RES
def cy(j):return Y0+(j+0.5)*RES
fpmap={f['ref']:f for f in D['footprints']}
def pad_angle(p):
    fp=fpmap.get(p['ref']);rot=fp['rot'] if fp else 0.0;return rot+p['orient']
def is_pth(p):return (p['ref'],p['pad']) in pth_set
routeF=np.zeros((NY,NX),bool);routeB=np.zeros((NY,NX),bool)
def _win(cx_,cy_,R):return max(0,gx(cx_-R)-1),min(NX-1,gx(cx_+R)+1),max(0,gy(cy_-R)-1),min(NY-1,gy(cy_+R)+1)
def mark_obb(mask,cx_,cy_,a,b,ang,thr):
    th=math.radians(ang);ca,sa=math.cos(th),math.sin(th);R=math.hypot(a,b)+thr
    i0,i1,j0,j1=_win(cx_,cy_,R)
    if i1<i0 or j1<j0:return
    xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=xs-cx_;dy=ys-cy_;u=dx*ca+dy*sa;v=-dx*sa+dy*ca
    du=np.maximum(0,np.abs(u)-a);dv=np.maximum(0,np.abs(v)-b);dist=np.hypot(du,dv)
    mask[j0:j1+1,i0:i1+1][dist<=thr]=True
def mark_seg(mask,ax,ay,bx,by,thr):
    i0=max(0,gx(min(ax,bx)-thr)-1);i1=min(NX-1,gx(max(ax,bx)+thr)+1)
    j0=max(0,gy(min(ay,by)-thr)-1);j1=min(NY-1,gy(max(ay,by)+thr)+1)
    if i1<i0 or j1<j0:return
    xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
    if L2<=1e-12:dist=np.hypot(xs-ax,ys-ay)
    else:
        t=np.clip(((xs-ax)*dx+(ys-ay)*dy)/L2,0,1);dist=np.hypot(xs-(ax+t*dx),ys-(ay+t*dy))
    mask[j0:j1+1,i0:i1+1][dist<=thr]=True
for p in D['pads']:
    if p['net']==NET:continue
    c=clr(p['net']);thr_r=W/2+c+SAFETY;pth=is_pth(p);lay=p['layer']
    layersF=(lay=='F.Cu');layersB=(lay=='B.Cu')
    if layersF:mark_obb(routeF,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_r)
    if layersB or pth:mark_obb(routeB,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_r)
for t in D['tracks']:
    if t['net']==NET:continue
    c=clr(t['net']);thr_r=W/2+c+t['width']/2+SAFETY
    if t['layer']==0:mark_seg(routeF,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_r)
    elif t['layer']==2:mark_seg(routeB,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_r)
for v in D['vias']:
    if v['net']==NET:continue
    c=clr(v['net']);thr_r=W/2+c+v['size']/2+SAFETY
    mark_seg(routeF,v['x'],v['y'],v['x'],v['y'],thr_r)
    mark_seg(routeB,v['x'],v['y'],v['x'],v['y'],thr_r)
ii=np.arange(NX);jj=np.arange(NY)
XS=X0+(ii+0.5)*RES;YS=Y0+(jj+0.5)*RES
outside=(XS[None,:]<BRD[0]+EDGE)|(XS[None,:]>BRD[2]-EDGE)|(YS[:,None]<BRD[1]+EDGE)|(YS[:,None]>BRD[3]-EDGE)
routeF|=outside;routeB|=outside
print('free F=%.1f%% B=%.1f%%'%(100*(~routeF).mean(),100*(~routeB).mean()))

DIRS=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
def reach(mask,si,sj,ti,tj):
    """BFS from (si,sj) over free cells; return (goal_reached, reachable_cell_count)."""
    if mask[sj,si]:
        # nudge start to nearest free within 3mm
        found=None
        for r in range(1,31):
            for di in range(-r,r+1):
                for dj in range(-r,r+1):
                    if max(abs(di),abs(dj))!=r:continue
                    i,j=si+di,sj+dj
                    if 0<=i<NX and 0<=j<NY and not mask[j,i]:found=(i,j);break
                if found:break
            if found:break
        if not found:return (False,-1,si,sj)
        si,sj=found
    seen=np.zeros((NY,NX),bool);seen[sj,si]=True;q=deque([(si,sj)]);cnt=0
    while q:
        i,j=q.popleft();cnt+=1
        if i==ti and j==tj:return (True,cnt,si,sj)
        for di,dj in DIRS:
            ni,nj=i+di,j+dj
            if not(0<=ni<NX and 0<=nj<NY):continue
            if seen[nj,ni] or mask[nj,ni]:continue
            if di and dj and (mask[j,i+dj] or mask[j+dj,i]):continue
            seen[nj,ni]=True;q.append((ni,nj))
    return (False,cnt,si,sj)

routes=json.load(open(f'{WORK}/routes_3v3.json'))
# use the link endpoints a,b from the router's L table via routes_3v3 a/b
for r in routes:
    a,b=r['a'],r['b']
    si,sj=gx(a[0]),gy(a[1]);ti,tj=gx(b[0]),gy(b[1])
    fF=routeF[sj,si];fB=routeB[sj,si];gF=routeF[tj,ti];gB=routeB[tj,ti]
    rF=reach(routeF,si,sj,ti,tj);rB=reach(routeB,si,sj,ti,tj)
    print(f"link {r['id']:2d} {r['name']:20s} start freeF={not fF} freeB={not fB} | goal freeF={not gF} freeB={not gB} | reachF={rF[0]} reachB={rB[0]} (Fcnt={rF[1]} Bcnt={rB[1]})")