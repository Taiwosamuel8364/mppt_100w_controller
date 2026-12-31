#!/usr/bin/env python3.15
"""Scan for via-legal cells near island G (U11.48+T2). Uses router viaF/viaB masks."""
import json, math, fnmatch
import numpy as np
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
RES=0.1;X0,Y0=96.0,57.0;NX=1220;NY=930
W=0.3;SAFETY=0.03;VIA_SIZE=0.6;CLR_DEF=0.15;CLR_PWR=0.25;EDGE=0.5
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
viaF=np.zeros((NY,NX),bool);viaB=np.zeros((NY,NX),bool)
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
    c=clr(p['net']);thr_v=VIA_SIZE/2+c+SAFETY;pth=is_pth(p);lay=p['layer']
    lF=True;lB=True
    if not pth:lF=(lay=='F.Cu');lB=(lay=='B.Cu')
    if lF:mobb(viaF,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_v)
    if lB or pth:mobb(viaB,p['x'],p['y'],p['w']/2,p['h']/2,pad_angle(p),thr_v)
for t in D['tracks']:
    if t['net']==NET:continue
    c=clr(t['net']);thr_v=VIA_SIZE/2+c+t['width']/2+SAFETY
    if t['layer']==0:mseg(viaF,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_v)
    elif t['layer']==2:mseg(viaB,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr_v)
for v in D['vias']:
    if v['net']==NET:continue
    c=clr(v['net']);thr_v=VIA_SIZE/2+c+v['size']/2+SAFETY
    mseg(viaF,v['x'],v['y'],v['x'],v['y'],thr_v);mseg(viaB,v['x'],v['y'],v['x'],v['y'],thr_v)
ii=np.arange(NX);jj=np.arange(NY)
XS=X0+(ii+0.5)*RES;YS=Y0+(jj+0.5)*RES
outside=(XS[None,:]<BRD[0]+EDGE)|(XS[None,:]>BRD[2]-EDGE)|(YS[:,None]<BRD[1]+EDGE)|(YS[:,None]>BRD[3]-EDGE)
viaF|=outside;viaB|=outside

# island G anchor points: U11.48 pad, T2 loose end, T2 mid
anchors={'U11.48':(147.862,136.0518),'T2_loose':(147.862,134.764),'T2_mid':(147.862,135.4)}
for name,(ax,ay) in anchors.items():
    ai,aj=gx(ax),gy(ay)
    R=30  # 3mm
    cands=[]
    for di in range(-R,R+1):
        for dj in range(-R,R+1):
            i,j=ai+di,aj+dj
            if not(0<=i<NX and 0<=j<NY):continue
            if not viaF[j,i] and not viaB[j,i]:  # via-legal on both layers
                d=math.hypot(cx(i)-ax,cy(j)-ay)
                if d<=3.0:cands.append((d,cx(i),cy(j)))
    cands.sort()
    print(f"=== {name} ({ax},{ay}): {len(cands)} via-legal cells within 3mm ===")
    for d,x,y in cands[:12]:
        print(f"   d={d:.2f}  ({x:.3f},{y:.3f})")