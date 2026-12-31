#!/usr/bin/env python3.15
"""Replicate router routeB mask exactly; report what blocks direct viaA->viaB lines."""
import json, math, fnmatch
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
routeB=np.zeros((NY,NX),bool);srcB=np.zeros((NY,NX),object)
def _win(cx_,cy_,R):
    return max(0,gx(cx_-R)-1),min(NX-1,gx(cx_+R)+1),max(0,gy(cy_-R)-1),min(NY-1,gy(cy_+R)+1)
def mark_obb(cx_,cy_,a,b,ang,thr,tag):
    th=math.radians(ang);ca,sa=math.cos(th),math.sin(th);R=math.hypot(a,b)+thr
    i0,i1,j0,j1=_win(cx_,cy_,R)
    if i1<i0 or j1<j0:return
    xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=xs-cx_;dy=ys-cy_;u=dx*ca+dy*sa;v=-dx*sa+dy*ca
    du=np.maximum(0,np.abs(u)-a);dv=np.maximum(0,np.abs(v)-b);dist=np.hypot(du,dv)
    sel=dist<=thr
    routeB[j0:j1+1,i0:i1+1][sel]=True
    srcB[j0:j1+1,i0:i1+1][sel]=tag
def mark_seg(ax,ay,bx,by,thr,tag):
    i0=max(0,gx(min(ax,bx)-thr)-1);i1=min(NX-1,gx(max(ax,bx)+thr)+1)
    j0=max(0,gy(min(ay,by)-thr)-1);j1=min(NY-1,gy(max(ay,by)+thr)+1)
    if i1<i0 or j1<j0:return
    xs=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];ys=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
    if L2<=1e-12:dist=np.hypot(xs-ax,ys-ay)
    else:
        t=np.clip(((xs-ax)*dx+(ys-ay)*dy)/L2,0,1);dist=np.hypot(xs-(ax+t*dx),ys-(ay+t*dy))
    sel=dist<=thr
    routeB[j0:j1+1,i0:i1+1][sel]=True
    srcB[j0:j1+1,i0:i1+1][sel]=tag
for p in D['pads']:
    if p['net']==NET:continue
    c=clr(p['net']);thr_r=W/2+c+SAFETY
    pth=is_pth(p);layersB=(p['layer']=='B.Cu')
    if layersB or pth:
        mark_obb(p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_r,f"{p['ref']}.{p['pad']}({p['net']})")
for t in D['tracks']:
    if t['net']==NET:continue
    if t['layer']!=2:continue
    c=clr(t['net']);thr_r=W/2+c+t['width']/2+SAFETY
    mark_seg(t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_r,f"trk({t['net']})")
for v in D['vias']:
    if v['net']==NET:continue
    c=clr(v['net']);thr_r=W/2+c+v['size']/2+SAFETY
    mark_seg(v['x'],v['y'],v['x'],v['y'],thr_r,f"via({v['net']})")
ii=np.arange(NX);jj=np.arange(NY)
XS=X0+(ii+0.5)*RES;YS=Y0+(jj+0.5)*RES
outside=(XS[None,:]<BRD[0]+EDGE)|(XS[None,:]>BRD[2]-EDGE)|(YS[:,None]<BRD[1]+EDGE)|(YS[:,None]>BRD[3]-EDGE)
routeB|=outside;srcB[outside]='EDGE'
print('routeB free %:',round(100*float((~routeB).sum())/routeB.size,1))
routes=json.load(open(f'{WORK}/routes_3v3.json'))
for r in routes:
    if r['layer']!='B.Cu':continue
    va,vb=r['vias'][0][:2],r['vias'][1][:2]
    straight=math.hypot(vb[0]-va[0],vb[1]-va[1])
    n=int(straight/RES)+1
    blockers={}
    for k in range(n+1):
        tt=k/n;x=va[0]+(vb[0]-va[0])*tt;y=va[1]+(vb[1]-va[1])*tt
        if routeB[gy(y),gx(x)]:
            s=srcB[gy(y),gx(x)];blockers[s]=blockers.get(s,0)+1
    top=sorted(blockers.items(),key=lambda kv:-kv[1])[:6]
    print(f"link {r['id']:2d} {r['name']:20s} path={r['len']:6.1f} straight={straight:5.1f} blockedCells={sum(blockers.values())}/{n+1}")
    print(f"      top blockers on direct line: {top}")