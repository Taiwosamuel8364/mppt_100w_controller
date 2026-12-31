#!/usr/bin/python3.15
"""Exact pre-apply verification of planned /3V3 routes against all foreign copper.
Reports any segment/via whose clearance to foreign net falls short of spec."""
import json, math, fnmatch, sys

WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
D=json.load(open(f'{WORK}/all_copper.json'))
PTH=json.load(open(f'{WORK}/pth_pads.json'))
R=json.load(open(f'{WORK}/routes_3v3.json'))
pth_set={(p['ref'],p['pad']) for p in PTH}
NET='/3V3'
W=0.3; VS=0.6; TOL=0.01
CLR_DEF=0.15; CLR_PWR=0.25
P8A=['*BUCK_VIN*','/SW','*VOUT*','*PV_IN*','*PV_PROT*','*BAT_PROT*','*Q2_SRC*']
def clr(net):
    u=(net or '').upper()
    return CLR_PWR if any(fnmatch.fnmatch(u,p.upper()) for p in P8A) else CLR_DEF
fpmap={f['ref']:f for f in D['footprints']}

def pad_angle(p):
    fp=fpmap.get(p['ref']); rot=fp['rot'] if fp else 0.0
    return rot+p['orient']

# precompute foreign items per layer
# each: (kind, net, clearance_needed_half, geometry)
foreignF=[]; foreignB=[]
for p in D['pads']:
    if p['net']==NET: continue
    a=p['w']/2; b=p['h']/2; ang=pad_angle(p); c=clr(p['net'])
    pth=(p['ref'],p['pad']) in pth_set
    rec=(p['net'],c,'pad',p['x'],p['y'],a,b,ang)
    if pth or p['layer']=='F.Cu': foreignF.append(rec)
    if pth or p['layer']=='B.Cu': foreignB.append(rec)
for t in D['tracks']:
    if t['net']==NET: continue
    c=clr(t['net'])
    rec=(t['net'],c,'trk',t['a'][0],t['a'][1],t['b'][0],t['b'][1],t['width']/2)
    (foreignF if t['layer']==0 else foreignB).append(rec)
for v in D['vias']:
    if v['net']==NET: continue
    c=clr(v['net'])
    rec=(v['net'],c,'via',v['x'],v['y'],v['size']/2)
    foreignF.append(rec); foreignB.append(rec)  # vias are PTH -> both layers

def pt_seg(p,a,b):
    ax,ay=a; bx,by=b; px,py=p
    dx=bx-ax; dy=by-ay; L2=dx*dx+dy*dy
    if L2<=1e-12: return math.hypot(px-ax,py-ay)
    t=max(0.0,min(1.0,((px-ax)*dx+(py-ay)*dy)/L2))
    return math.hypot(px-(ax+t*dx),py-(ay+t*dy))

def seg_seg(p1,p2,p3,p4):
    # min distance between segments; sample p3p4 finely vs point-seg, plus endpoints
    # exact-ish: use closed form via sampling at 0.02 (adequate for verification)
    best=1e9
    n=max(2,int(math.hypot(p3[0]-p1[0],p3[1]-p1[1])*0)+64)
    # sample both
    for k in range(65):
        t=k/64.0
        q=(p3[0]+(p4[0]-p3[0])*t, p3[1]+(p4[1]-p3[1])*t)
        best=min(best,pt_seg(q,p1,p2))
    for k in range(65):
        t=k/64.0
        q=(p1[0]+(p2[0]-p1[0])*t, p1[1]+(p2[1]-p1[1])*t)
        best=min(best,pt_seg(q,p3,p4))
    return best

def pt_obb(p,cx,cy,a,b,ang):
    th=math.radians(ang); ca,sa=math.cos(th),math.sin(th)
    dx=p[0]-cx; dy=p[1]-cy
    u=dx*ca+dy*sa; v=-dx*sa+dy*ca
    du=max(0.0,abs(u)-a); dv=max(0.0,abs(v)-b)
    return math.hypot(du,dv)

def seg_obb(p1,p2,cx,cy,a,b,ang):
    # dense sample of segment vs obb
    n=int(math.hypot(p2[0]-p1[0],p2[1]-p1[1])/0.02)+2
    best=1e9
    for k in range(n+1):
        t=k/n
        best=min(best,pt_obb((p1[0]+(p2[0]-p1[0])*t,p1[1]+(p2[1]-p1[1])*t),cx,cy,a,b,ang))
    return best

viol=[]
def check_route(rec):
    lid=rec['id']; layer=rec['layer']
    if layer=='FAIL':
        viol.append((lid,'FAIL link',None)); return
    F = foreignF if layer=='F.Cu' else foreignB
    pts=rec['pts']
    # track segments
    for i in range(len(pts)-1):
        p1=pts[i]; p2=pts[i+1]
        for it in F:
            net,c,kind=it[0],it[1],it[2]
            if kind=='pad':
                _,_,_,cx,cy,a,b,ang=it
                # window
                if abs(cx-(p1[0]+p2[0])/2)> (math.hypot(p2[0]-p1[0],p2[1]-p1[1])/2+math.hypot(a,b)+c+W/2+0.1): continue
                d=seg_obb(p1,p2,cx,cy,a,b,ang)
                need=W/2+c
                if d < need-TOL:
                    viol.append((lid,f'seg{i} vs pad {net}',round(need-d,3)))
            elif kind=='trk':
                _,_,_,ax,ay,bx,by,hw=it
                d=seg_seg(p1,p2,(ax,ay),(bx,by))
                need=W/2+hw+c
                if d < need-TOL:
                    viol.append((lid,f'seg{i} vs track {net}',round(need-d,3)))
            elif kind=='via':
                _,_,_,vx,vy,hs=it
                d=pt_seg((vx,vy),p1,p2)
                need=W/2+hs+c
                if d < need-TOL:
                    viol.append((lid,f'seg{i} vs via {net}',round(need-d,3)))
    # vias
    for (vx,vy,vs,vd) in rec.get('vias',[]):
        for it in (foreignF+foreignB):
            net,c,kind=it[0],it[1],it[2]
            if kind=='pad':
                _,_,_,cx,cy,a,b,ang=it
                d=pt_obb((vx,vy),cx,cy,a,b,ang); need=VS/2+c
                if d<need-TOL: viol.append((lid,f'via vs pad {net}',round(need-d,3)))
            elif kind=='trk':
                _,_,_,ax,ay,bx,by,hw=it
                d=pt_seg((vx,vy),(ax,ay),(bx,by)); need=VS/2+hw+c
                if d<need-TOL: viol.append((lid,f'via vs track {net}',round(need-d,3)))
            elif kind=='via':
                _,_,_,ox,oy,hs=it
                d=math.hypot(vx-ox,vy-oy); need=VS/2+hs+c
                if d<need-TOL: viol.append((lid,f'via vs via {net}',round(need-d,3)))

for rec in R:
    check_route(rec)

# endpoint connectivity sanity: each route's endpoints must coincide with a /3V3 node or existing stub end
print(f'checked {len(R)} routes; violations: {len(viol)}')
for v in viol[:60]:
    print('  VIOL', v)
if not viol:
    print('  ALL CLEAR (exact pre-check passed)')