#!/usr/bin/env python3.15
"""Render actual F.Cu copper occupancy around island G. '#'=foreign copper, '3'=/3V3 copper, '.'=empty."""
import json, math, fnmatch
import numpy as np
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
RES=0.1;X0,Y0=96.0,57.0
W=0.3;VIA_SIZE=0.6;CLR_DEF=0.15;CLR_PWR=0.25
NET='/3V3'
P8A=['*BUCK_VIN*','/SW','*VOUT*','*PV_IN*','*PV_PROT*','*BAT_PROT*','*Q2_SRC*']
def clr(net):
    u=(net or '').upper()
    return CLR_PWR if any(fnmatch.fnmatch(u,p.upper()) for p in P8A) else CLR_DEF
D=json.load(open(f'{WORK}/all_copper.json'))
PTH=json.load(open(f'{WORK}/pth_pads.json'))
pth_set={(p['ref'],p['pad']) for p in PTH}
fpmap={f['ref']:f for f in D['footprints']}
def pad_angle(p):
    fp=fpmap.get(p['ref']);rot=fp['rot'] if fp else 0.0;return rot+p['orient']
# region
RX0,RX1,RY0,RY1,STEP=143.0,153.0,128.0,141.0,0.25
nx=int((RX1-RX0)/STEP);ny=int((RY1-RY0)/STEP)
grid=[['.']*nx for _ in range(ny)]
def setc(x,y,ch,overwrite=False):
    i=int((x-RX0)/STEP);j=int((y-RY0)/STEP)
    if 0<=i<nx and 0<=j<ny:
        if overwrite or grid[j][i]=='.':grid[j][i]=ch
def in_obb(px,py,p):
    fp=fpmap.get(p['ref']);rot=fp['rot'] if fp else 0.0;th=math.radians(rot+p['orient'])
    dx=px-p['x'];dy=py-p['y'];u=dx*math.cos(th)+dy*math.sin(th);v=-dx*math.sin(th)+dy*math.cos(th)
    return abs(u)<=p['w']/2 and abs(v)<=p['h']/2
def on_seg(px,py,ax,ay,bx,by,r):
    dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
    if L2<=1e-12:d=math.hypot(px-ax,py-ay)
    else:
        t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2));d=math.hypot(px-(ax+t*dx),py-(ay+t*dy))
    return d<=r
# foreign F.Cu copper first (#), then /3V3 (3) on top
for p in D['pads']:
    if p['layer']!='F.Cu':continue
    for j in range(ny):
        for i in range(nx):
            px=RX0+(i+0.5)*STEP;py=RY0+(j+0.5)*STEP
            if in_obb(px,py,p):grid[j][i]='3' if p['net']==NET else '#'
for t in D['tracks']:
    if t['layer']!=0:continue
    r=t['width']/2
    for j in range(ny):
        for i in range(nx):
            px=RX0+(i+0.5)*STEP;py=RY0+(j+0.5)*STEP
            if on_seg(px,py,t['a'][0],t['a'][1],t['b'][0],t['b'][1],r):grid[j][i]='3' if t['net']==NET else '#'
for v in D['vias']:
    r=v['size']/2
    for j in range(ny):
        for i in range(nx):
            px=RX0+(i+0.5)*STEP;py=RY0+(j+0.5)*STEP
            if math.hypot(px-v['x'],py-v['y'])<=r:grid[j][i]='3' if v['net']==NET else '#'
# mark G anchors
for name,(ax,ay) in {'P':(147.862,136.0518),'L':(147.862,134.764),'M':(147.862,135.4)}.items():
    setc(ax,ay,name,overwrite=True)
# x-axis ruler every 1mm
print('    '+''.join(str(int((RX0+i*STEP)//1%10)) if abs((RX0+i*STEP)%1.0)<0.13 else ' ' for i in range(nx)))
for j in range(ny-1,-1,-1):
    y=RY0+j*STEP
    lab=f"{y:6.2f}" if abs(y%1.0)<0.13 else "      "
    print(lab+''.join(grid[j]))
print("P=U11.48 pad  L=T2 loose end  M=T2 midpoint  #=foreign F.Cu copper  3=/3V3 copper  .=empty")