#!/usr/bin/python3.15
import json, math, fnmatch
import numpy as np
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
D=json.load(open(f'{WORK}/all_copper.json'))
PTH={(p['ref'],p['pad']) for p in json.load(open(f'{WORK}/pth_pads.json'))}
NET='/3V3'; RES=0.1; X0,Y0=96.0,57.0; NX=1220; NY=930
W=0.3; SAFETY=0.08; CLR_DEF=0.15; CLR_PWR=0.25
P8A=['*BUCK_VIN*','/SW','*VOUT*','*PV_IN*','*PV_PROT*','*BAT_PROT*','*Q2_SRC*']
def clr(net):
    u=(net or '').upper()
    return CLR_PWR if any(fnmatch.fnmatch(u,p.upper()) for p in P8A) else CLR_DEF
def gx(x):
    v=int(math.floor((x-X0)/RES)); return min(max(v,0),NX-1)
def gy(y):
    v=int(math.floor((y-Y0)/RES)); return min(max(v,0),NY-1)
def cx(i): return X0+(i+0.5)*RES
def cy(j): return Y0+(j+0.5)*RES
fpmap={f['ref']:f for f in D['footprints']}
def pang(p):
    fp=fpmap.get(p['ref']); return (fp['rot'] if fp else 0)+p['orient']
routeF=np.zeros((NY,NX),bool)
def _win(cx_,cy_,R):
    return max(0,gx(cx_-R)-1),min(NX-1,gx(cx_+R)+1),max(0,gy(cy_-R)-1),min(NY-1,gy(cy_+R)+1)
def mark_obb(mask,cx_,cy_,a,b,ang,thr):
    th=math.radians(ang);ca,sa=math.cos(th),math.sin(th);R=math.hypot(a,b)+thr
    i0,i1,j0,j1=_win(cx_,cy_,R)
    if i1<i0 or j1<j0:return
    X=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];Y=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=X-cx_;dy=Y-cy_;u=dx*ca+dy*sa;v=-dx*sa+dy*ca
    du=np.maximum(0.,np.abs(u)-a);dv=np.maximum(0.,np.abs(v)-b);dist=np.hypot(du,dv)
    mask[j0:j1+1,i0:i1+1][dist<=thr]=True
def mark_seg(mask,ax,ay,bx,by,thr):
    i0,i1=max(0,gx(min(ax,bx)-thr)-1),min(NX-1,gx(max(ax,bx)+thr)+1)
    j0,j1=max(0,gy(min(ay,by)-thr)-1),min(NY-1,gy(max(ay,by)+thr)+1)
    if i1<i0 or j1<j0:return
    X=(X0+(np.arange(i0,i1+1)+0.5)*RES)[None,:];Y=(Y0+(np.arange(j0,j1+1)+0.5)*RES)[:,None]
    dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
    if L2<=1e-12:dist=np.hypot(X-ax,Y-ay)
    else:
        t=np.clip(((X-ax)*dx+(Y-ay)*dy)/L2,0.,1.);dist=np.hypot(X-(ax+t*dx),Y-(ay+t*dy))
    mask[j0:j1+1,i0:i1+1][dist<=thr]=True
for p in D['pads']:
    if p['net']==NET:continue
    c=clr(p['net']);thr=W/2+c+SAFETY;a=p['w']/2;b=p['h']/2;ang=pang(p)
    pth=(p['ref'],p['pad']) in PTH
    if pth or p['layer']=='F.Cu':
        mark_obb(routeF,p['x'],p['y'],a,b,ang,thr)
for t in D['tracks']:
    if t['net']==NET or t['layer']!=0:continue
    c=clr(t['net']);thr=W/2+c+t['width']/2+SAFETY
    mark_seg(routeF,t['a'][0],t['a'][1],t['b'][0],t['b'][1],thr)
for v in D['vias']:
    if v['net']==NET:continue
    c=clr(v['net']);thr=W/2+c+v['size']/2+SAFETY
    mark_seg(routeF,v['x'],v['y'],v['x'],v['y'],thr)
# TEST 1: is U11.42 pad centre blocked?
i=gx(150.861952);j=gy(136.051833)
print('U11.42 cell (i,j)=',(i,j),'centre=',(round(cx(i),3),round(cy(j),3)),'blocked=',bool(routeF[j,i]))
# check a few U11 bottom pads
for padno,px,py in [('42',150.861952,136.051833),('44',151.861952,136.051833),('48',147.862,136.051833),('36',154.7745,137.4643)]:
    i=gx(px);j=gy(py);print(f'  U11.{padno} @({px},{py}) cell blocked=',bool(routeF[j,i]))
# TEST 2: los for link7 seg0
def los(free,p1,p2):
    ax,ay=p1;bx,by=p2;n=int(math.hypot(bx-ax,by-ay)/(RES*0.5))+1
    blocked=[]
    for k in range(n+1):
        t=k/n;x=ax+(bx-ax)*t;y=ay+(by-ay)*t;ii=gx(x);jj=gy(y)
        if not free[jj,ii]:blocked.append((round(x,2),round(y,2)))
    return (len(blocked)==0),blocked[:8]
R=json.load(open(f'{WORK}/routes_3v3.json'))
l7=[r for r in R if r['id']==7][0]
print('link7 pts',l7['pts'])
p1=tuple(l7['pts'][0]);p2=tuple(l7['pts'][1])
ok,bl=los(routeF,p1,p2)
print('los(seg0) clear=',ok,'first blocked samples=',bl)
# J4 region checks
print('--- J4 mask checks ---')
for label,px,py in [('J4.1 cell',100.0,133.689602),('J4.2 centre',100.0,136.23),
                    ('cell(31,780)',cx(31),cy(780)),('cell(40,781)',cx(40),cy(781)),
                    ('seg9 mid',100.0,135.15),('gap pt',100.0,134.95)]:
    i=gx(px);j=gy(py)
    print(f'  {label} @({round(px,2)},{round(py,2)}) cell=({i},{j}) centre=({round(cx(i),2)},{round(cy(j),2)}) blocked={bool(routeF[j,i])}')
# print mask column x=100.05 (i=40) for y 133..137
i=40
print('  routeF col i=40 (x=100.05), j for y=133.0..137.2:')
row=''
for jj in range(gy(133.0),gy(137.2)+1):
    row+='#' if routeF[jj,i] else '.'
print('   ',row,'(y from 133.0 step 0.1)')