#!/usr/bin/env python3.15
"""Sweep SAFETY: does reducing mask margin open the sealed B.Cu pockets?"""
import json, math, fnmatch, sys
from collections import deque
import numpy as np
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
RES=0.1;X0,Y0=96.0,57.0;NX=1220;NY=930
W=0.3;VIA_SIZE=0.6;CLR_DEF=0.15;CLR_PWR=0.25;EDGE=0.5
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
fpmap={f['ref']:f for f in D['footprints']}
def pad_angle(p):
    fp=fpmap.get(p['ref']);rot=fp['rot'] if fp else 0.0;return rot+p['orient']
def is_pth(p):return (p['ref'],p['pad']) in pth_set
# pre-extract obstacle primitives (layer, kind, geom, net)
padsB=[];trksB=[];viasB=[]
for p in D['pads']:
    if p['net']==NET:continue
    pth=is_pth(p);lay=p['layer']
    if lay=='B.Cu' or pth:
        padsB.append((p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),clr(p['net'])))
for t in D['tracks']:
    if t['net']==NET or t['layer']!=2:continue
    trksB.append((t['a'][0],t['a'][1],t['b'][0],t['b'][1],t['width'],clr(t['net'])))
for v in D['vias']:
    if v['net']==NET:continue
    viasB.append((v['x'],v['y'],v['size'],clr(v['net'])))
ii=np.arange(NX);jj=np.arange(NY)
XS=X0+(ii+0.5)*RES;YS=Y0+(jj+0.5)*RES
outside=(XS[None,:]<BRD[0]+EDGE)|(XS[None,:]>BRD[2]-EDGE)|(YS[:,None]<BRD[1]+EDGE)|(YS[:,None]>BRD[3]-EDGE)
def _win(cx_,cy_,R):return max(0,gx(cx_-R)-1),min(NX-1,gx(cx_+R)+1),max(0,gy(cy_-R)-1),min(NY-1,gy(cy_+R)+1)
def build(SAFETY):
    m=np.zeros((NY,NX),bool)
    def mobb(cx_,cy_,a,b,ang,thr):
        th=math.radians(ang);ca,sa=math.cos(th),math.sin(th);R=math.hypot(a,b)+thr
        i0,i1,j0,j1=_win(cx_,cy_,R)
        if i1<i0 or j1<j0:return
        xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
        dx=xs-cx_;dy=ys-cy_;u=dx*ca+dy*sa;v=-dx*sa+dy*ca
        du=np.maximum(0,np.abs(u)-a);dv=np.maximum(0,np.abs(v)-b)
        m[j0:j1+1,i0:i1+1][np.hypot(du,dv)<=thr]=True
    def mseg(ax,ay,bx,by,thr):
        i0=max(0,gx(min(ax,bx)-thr)-1);i1=min(NX-1,gx(max(ax,bx)+thr)+1)
        j0=max(0,gy(min(ay,by)-thr)-1);j1=min(NY-1,gy(max(ay,by)+thr)+1)
        if i1<i0 or j1<j0:return
        xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
        dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
        if L2<=1e-12:dist=np.hypot(xs-ax,ys-ay)
        else:
            t=np.clip(((xs-ax)*dx+(ys-ay)*dy)/L2,0,1);dist=np.hypot(xs-(ax+t*dx),ys-(ay+t*dy))
        m[j0:j1+1,i0:i1+1][dist<=thr]=True
    for x,y,a,b,ang,c in padsB:mobb(x,y,a,b,ang,W/2+c+SAFETY)
    for ax,ay,bx,by,w,c in trksB:mseg(ax,ay,bx,by,W/2+c+w/2+SAFETY)
    for x,y,s,c in viasB:mseg(x,y,x,y,W/2+c+s/2+SAFETY)
    m|=outside
    return m
DIRS=[(1,0),(-1,0),(0,1),(0,-1),(1,1),(1,-1),(-1,1),(-1,-1)]
def reach(m,si,sj,ti,tj):
    if m[sj,si]:
        found=None
        for r in range(1,31):
            for di in range(-r,r+1):
                for dj in range(-r,r+1):
                    if max(abs(di),abs(dj))!=r:continue
                    i,j=si+di,sj+dj
                    if 0<=i<NX and 0<=j<NY and not m[j,i]:found=(i,j);break
                if found:break
            if found:break
        if not found:return (False,-1)
        si,sj=found
    seen=np.zeros((NY,NX),bool);seen[sj,si]=True;q=deque([(si,sj)]);cnt=0
    while q:
        i,j=q.popleft();cnt+=1
        if i==ti and j==tj:return (True,cnt)
        for di,dj in DIRS:
            ni,nj=i+di,j+dj
            if not(0<=ni<NX and 0<=nj<NY):continue
            if seen[nj,ni] or m[nj,ni]:continue
            if di and dj and (m[j,i+dj] or m[j+dj,i]):continue
            seen[nj,ni]=True;q.append((ni,nj))
    return (False,cnt)
routes=json.load(open(f'{WORK}/routes_3v3.json'))
links=[(r['id'],r['name'],r['a'],r['b']) for r in routes]
for SAFETY in (0.0,0.03,0.08):
    m=build(SAFETY)
    res=[]
    for lid,name,a,b in links:
        si,sj=gx(a[0]),gy(a[1]);ti,tj=gx(b[0]),gy(b[1])
        ok,cnt=reach(m,si,sj,ti,tj)
        res.append((lid,name,ok,cnt,not m[sj,si],not m[tj,ti]))
    nreach=sum(1 for r in res if r[2])
    print(f'=== SAFETY={SAFETY}  B.Cu free={100*(~m).mean():.1f}%  reachable={nreach}/15 ===')
    for lid,name,ok,cnt,sf,gf in res:
        if not ok or lid in (3,6,7,8,11):
            print(f'   link {lid:2d} {name:20s} reach={ok} cnt={cnt:7d} startFree={sf} goalFree={gf}')