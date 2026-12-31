#!/usr/bin/env python3.15
"""Can island G's anchors reach a via-legal cell via an F.Cu trace (routeF flood-fill)?"""
import json, math, fnmatch
from collections import deque
import numpy as np
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
RES=0.1;X0,Y0=96.0,57.0;NX=1220;NY=930
import sys
W=float(sys.argv[2]) if len(sys.argv)>2 else 0.3;SAFETY=float(sys.argv[1]) if len(sys.argv)>1 else 0.03;VIA_SIZE=0.6;CLR_DEF=0.15;CLR_PWR=0.25;EDGE=0.5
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
routeF=np.zeros((NY,NX),bool);viaF=np.zeros((NY,NX),bool);viaB=np.zeros((NY,NX),bool)
def _win(x,y,R):return max(0,gx(x-R)-1),min(NX-1,gx(x+R)+1),max(0,gy(y-R)-1),min(NY-1,gy(y+R)+1)
def mobb(m,x,y,a,b,ang,thr):
    th=math.radians(ang);ca,sa=math.cos(th),math.sin(th);R=math.hypot(a,b)+thr
    i0,i1,j0,j1=_win(x,y,R)
    if i1<i0 or j1<j0:return
    xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=xs-x;dy=ys-y;u=dx*ca+dy*sa;v=-dx*sa+dy*ca
    du=np.maximum(0,np.abs(u)-a);dv=np.maximum(0,np.abs(v)-b)
    m[j0:j1+1,i0:i1+1][np.hypot(du,dv)<=thr]=True
def mseg(m,ax,ay,bx,by,thr):
    i0=max(0,gx(min(ax,bx)-thr)-1);i1=min(NX-1,gx(max(ax,bx)+thr)+1)
    j0=max(0,gy(min(ay,by)-thr)-1);j1=min(NY-1,gy(max(ay,by)+thr)+1)
    if i1<i0 or j1<j0:return
    xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
    if L2<=1e-12:dist=np.hypot(xs-ax,ys-ay)
    else:
        t=np.clip(((xs-ax)*dx+(ys-ay)*dy)/L2,0,1);dist=np.hypot(xs-(ax+t*dx),ys-(ay+t*dy))
    m[j0:j1+1,i0:i1+1][dist<=thr]=True
for p in D['pads']:
    if p['net']==NET:continue
    c=clr(p['net']);thr_r=W/2+c+SAFETY;thr_v=VIA_SIZE/2+c+SAFETY;pth=is_pth(p);lay=p['layer']
    lF=True;lB=True
    if not pth:lF=(lay=='F.Cu');lB=(lay=='B.Cu')
    if lF:mobb(routeF,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_r);mobb(viaF,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_v)
    if lB or pth:mobb(viaB,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_v)
for t in D['tracks']:
    if t['net']==NET:continue
    c=clr(t['net']);thr_r=W/2+c+t['width']/2+SAFETY;thr_v=VIA_SIZE/2+c+t['width']/2+SAFETY
    if t['layer']==0:mseg(routeF,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_r);mseg(viaF,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_v)
for v in D['vias']:
    if v['net']==NET:continue
    c=clr(v['net']);thr_r=W/2+c+v['size']/2+SAFETY;thr_v=VIA_SIZE/2+c+v['size']/2+SAFETY
    mseg(routeF,v['x'],v['y'],v['x'],v['y'],thr_r);mseg(viaF,v['x'],v['y'],v['x'],v['y'],thr_v);mseg(viaB,v['x'],v['y'],v['x'],v['y'],thr_v)
ii=np.arange(NX);jj=np.arange(NY)
XS=X0+(ii+0.5)*RES;YS=Y0+(jj+0.5)*RES
outside=(XS[None,:]<BRD[0]+EDGE)|(XS[None,:]>BRD[2]-EDGE)|(YS[:,None]<BRD[1]+EDGE)|(YS[:,None]>BRD[3]-EDGE)
for m in (routeF,viaF,viaB):m|=outside
print('routeF free=%.1f%%'%(100*(~routeF).mean()))
DIRS=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
def flood(m,si,sj):
    seen=np.zeros((NY,NX),bool);seen[sj,si]=True;q=deque([(si,sj)])
    while q:
        i,j=q.popleft()
        for di,dj in DIRS:
            ni,nj=i+di,j+dj
            if not(0<=ni<NX and 0<=nj<NY):continue
            if seen[nj,ni] or m[nj,ni]:continue
            if di and dj and (m[j,i+dj] or m[j+dj,i]):continue
            seen[nj,ni]=True;q.append((ni,nj))
    return seen
def nudge(m,si,sj):
    if not m[sj,si]:return (si,sj)
    for r in range(1,40):
        for di in range(-r,r+1):
            for dj in range(-r,r+1):
                if max(abs(di),abs(dj))!=r:continue
                i,j=si+di,sj+dj
                if 0<=i<NX and 0<=j<NY and not m[j,i]:return (i,j)
    return None
for name,(ax,ay) in {'U11.48':(147.862,136.0518),'T2_loose':(147.862,134.764),'T2_mid':(147.862,135.4)}.items():
    si,sj=gx(ax),gy(ay)
    nd=nudge(routeF,si,sj)
    if nd is None:
        print(f"{name}: anchor cell blocked on routeF, no free cell within 4mm -> F.Cu pocket sealed");continue
    si,sj=nd
    seen=flood(routeF,si,sj)
    cnt=int(seen.sum())
    js,iss=np.nonzero(seen)
    bb=(cx(iss.min()),cy(js.min()),cx(iss.max()),cy(js.max())) if cnt else None
    # nearest via-legal cell in reachable set
    best=None
    R=40
    ai,aj=gx(ax),gy(ay)
    for di in range(-R,R+1):
        for dj in range(-R,R+1):
            i,j=ai+di,aj+dj
            if not(0<=i<NX and 0<=j<NY):continue
            if seen[j,i] and (not viaF[j,i]) and (not viaB[j,i]):
                d=math.hypot(cx(i)-ax,cy(j)-ay)
                if best is None or d<best[0]:best=(d,cx(i),cy(j))
    # reaches C_VDD2 pad (148.7,132.0)?
    cvdd=any(seen[gy(132.0)+dj, gx(148.7)+di] for dj in range(-3,4) for di in range(-3,4) if 0<=gy(132.0)+dj<NY and 0<=gx(148.7)+di<NX)
    print(f"{name}: reach={cnt} bbox={[round(v,2) for v in bb] if bb else None} via-legal={('d=%.2f (%.3f,%.3f)'%best) if best else 'NONE'} reaches_C_VDD2={cvdd}")