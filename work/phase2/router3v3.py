#!/usr/bin/python3.15
"""Phase-2 /3V3 incremental router: free-space grid + A* over F.Cu (primary) and
B.Cu (jumper fallback with vias). Emits route geometry JSON. Does NOT modify the board."""
import json, math, heapq, fnmatch, sys, time
import numpy as np

BOARD = '/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pcb'
WORK  = '/home/testuser/projects/mppt_100w_controller/work/phase2'

RES = 0.1
X0, Y0, X1, Y1 = 96.0, 57.0, 218.0, 150.0
NX = int(round((X1 - X0) / RES)); NY = int(round((Y1 - Y0) / RES))
W = 0.3                 # route width (within user 0.25-0.5)
SAFETY = 0.03           # extra mask margin to absorb grid quantisation (0.08 over-seals dense B.Cu pockets)
VIA_SIZE = 0.6; VIA_DRILL = 0.3
CLR_DEF = 0.15; CLR_PWR = 0.25
EDGE = 0.5              # keep copper this far inside board rect
BRD = (97.0, 58.5, 217.0, 148.5)
NET = '/3V3'

P8A = ['*BUCK_VIN*', '/SW', '*VOUT*', '*PV_IN*', '*PV_PROT*', '*BAT_PROT*', '*Q2_SRC*']
def clr(net):
    u = (net or '').upper()
    return CLR_PWR if any(fnmatch.fnmatch(u, p.upper()) for p in P8A) else CLR_DEF

D = json.load(open(f'{WORK}/all_copper.json'))
PTH = json.load(open(f'{WORK}/pth_pads.json'))
pth_set = {(p['ref'], p['pad']) for p in PTH}

def gx(x):
    v = int(math.floor((x - X0) / RES))
    return min(max(v, 0), NX - 1)
def gy(y):
    v = int(math.floor((y - Y0) / RES))
    return min(max(v, 0), NY - 1)
def cx(i): return X0 + (i + 0.5) * RES
def cy(j): return Y0 + (j + 0.5) * RES

# ---- obstacle geometry per layer ----
# layer ids in file: F.Cu=0, B.Cu=2
def pad_angle(p, fpmap):
    fp = fpmap.get(p['ref'])
    rot = fp['rot'] if fp else 0.0
    return rot + p['orient']

fpmap = {f['ref']: f for f in D['footprints']}

def is_pth(p):
    return (p['ref'], p['pad']) in pth_set

# build masks: route (W/2+clr) and via (VIA_SIZE/2+clr), per layer
routeF = np.zeros((NY, NX), bool); routeB = np.zeros((NY, NX), bool)
viaF   = np.zeros((NY, NX), bool); viaB   = np.zeros((NY, NX), bool)
# True = blocked

def _win(cx_, cy_, R):
    i0 = max(0, gx(cx_ - R) - 1); i1 = min(NX - 1, gx(cx_ + R) + 1)
    j0 = max(0, gy(cy_ - R) - 1); j1 = min(NY - 1, gy(cy_ + R) + 1)
    return i0, i1, j0, j1

def mark_obb(mask, cx_, cy_, a, b, ang_deg, thr):
    th = math.radians(ang_deg); ca, sa = math.cos(th), math.sin(th)
    R = math.hypot(a, b) + thr
    i0, i1, j0, j1 = _win(cx_, cy_, R)
    if i1 < i0 or j1 < j0: return
    xs = np.arange(i0, i1 + 1); ys = np.arange(j0, j1 + 1)
    X = cx(xs) [None, :] if False else (X0 + (xs + 0.5) * RES)[None, :]
    Y = (Y0 + (ys + 0.5) * RES)[:, None]
    dx = X - cx_; dy = Y - cy_
    u = dx * ca + dy * sa; v = -dx * sa + dy * ca
    du = np.maximum(0.0, np.abs(u) - a); dv = np.maximum(0.0, np.abs(v) - b)
    dist = np.hypot(du, dv)
    sub = mask[j0:j1 + 1, i0:i1 + 1]
    sub[dist <= thr] = True

def mark_seg(mask, ax, ay, bx, by, thr):
    i0, i1 = max(0, gx(min(ax, bx) - thr) - 1), min(NX - 1, gx(max(ax, bx) + thr) + 1)
    j0, j1 = max(0, gy(min(ay, by) - thr) - 1), min(NY - 1, gy(max(ay, by) + thr) + 1)
    if i1 < i0 or j1 < j0: return
    xs = (X0 + (np.arange(i0, i1 + 1) + 0.5) * RES)[None, :]
    ys = (Y0 + (np.arange(j0, j1 + 1) + 0.5) * RES)[:, None]
    dx = bx - ax; dy = by - ay; L2 = dx * dx + dy * dy
    if L2 <= 1e-12:
        dist = np.hypot(xs - ax, ys - ay)
    else:
        t = np.clip(((xs - ax) * dx + (ys - ay) * dy) / L2, 0.0, 1.0)
        dist = np.hypot(xs - (ax + t * dx), ys - (ay + t * dy))
    sub = mask[j0:j1 + 1, i0:i1 + 1]
    sub[dist <= thr] = True

t0 = time.time()
# pads
for p in D['pads']:
    if p['net'] == NET: continue
    c = clr(p['net']); thr_r = W / 2 + c + SAFETY; thr_v = VIA_SIZE / 2 + c + SAFETY
    a = p['w'] / 2; b = p['h'] / 2; ang = pad_angle(p, fpmap)
    pth = is_pth(p)
    layersF = True; layersB = True
    if not pth:
        lay = p['layer']
        layersF = (lay == 'F.Cu'); layersB = (lay == 'B.Cu')
    if layersF:
        mark_obb(routeF, p['x'], p['y'], a, b, ang, thr_r)
        mark_obb(viaF,   p['x'], p['y'], a, b, ang, thr_v)
    if layersB or pth:
        mark_obb(routeB, p['x'], p['y'], a, b, ang, thr_r)
        mark_obb(viaB,   p['x'], p['y'], a, b, ang, thr_v)
    if pth and not layersB:
        mark_obb(routeB, p['x'], p['y'], a, b, ang, thr_r)
        mark_obb(viaB,   p['x'], p['y'], a, b, ang, thr_v)
# tracks
for t in D['tracks']:
    if t['net'] == NET: continue
    c = clr(t['net']); thr_r = W / 2 + c + t['width'] / 2 + SAFETY; thr_v = VIA_SIZE / 2 + c + t['width'] / 2 + SAFETY
    ax, ay = t['a']; bx, by = t['b']
    if t['layer'] == 0:
        mark_seg(routeF, ax, ay, bx, by, thr_r); mark_seg(viaF, ax, ay, bx, by, thr_v)
    elif t['layer'] == 2:
        mark_seg(routeB, ax, ay, bx, by, thr_r); mark_seg(viaB, ax, ay, bx, by, thr_v)
# vias (PTH -> both layers)
for v in D['vias']:
    if v['net'] == NET: continue
    c = clr(v['net']); thr_r = W / 2 + c + v['size'] / 2 + SAFETY; thr_v = VIA_SIZE / 2 + c + v['size'] / 2 + SAFETY
    mark_seg(routeF, v['x'], v['y'], v['x'], v['y'], thr_r); mark_seg(viaF, v['x'], v['y'], v['x'], v['y'], thr_v)
    mark_seg(routeB, v['x'], v['y'], v['x'], v['y'], thr_r); mark_seg(viaB, v['x'], v['y'], v['x'], v['y'], thr_v)
# board edge: block outside rect shrunk by EDGE
ii = np.arange(NX); jj = np.arange(NY)
XS = X0 + (ii + 0.5) * RES; YS = Y0 + (jj + 0.5) * RES
outside = (XS[None, :] < BRD[0] + EDGE) | (XS[None, :] > BRD[2] - EDGE) | \
          (YS[:, None] < BRD[1] + EDGE) | (YS[:, None] > BRD[3] - EDGE)
for m in (routeF, routeB, viaF, viaB):
    m |= outside
print(f'masks built in {time.time()-t0:.1f}s; free F={100*(~routeF).mean():.1f}% B={100*(~routeB).mean():.1f}%', file=sys.stderr)

# ---- A* ----
DIRS = [(1,0,RES),( -1,0,RES),(0,1,RES),(0,-1,RES),
        (1,1,RES*math.sqrt(2)),(1,-1,RES*math.sqrt(2)),(-1,1,RES*math.sqrt(2)),(-1,-1,RES*math.sqrt(2))]

def astar(free, sx, sy, tx, ty, max_exp=500000):
    si = gx(sx); sj = gy(sy); ti = gx(tx); tj = gy(ty)
    # clamp into window
    si = min(max(si,0),NX-1); sj=min(max(sj,0),NY-1); ti=min(max(ti,0),NX-1); tj=min(max(tj,0),NY-1)
    if free[sj, si]:
        # nudge start to nearest free
        found = None
        for r in range(1, 30):
            done=False
            for di in range(-r,r+1):
                for dj in range(-r,r+1):
                    if max(abs(di),abs(dj))!=r: continue
                    i,j=si+di,sj+dj
                    if 0<=i<NX and 0<=j<NY and not free[j,i]: found=(i,j);done=True;break
                if done:break
            if done:break
        if found is None: return None
        si,sj=found
    if free[tj, ti]:
        found=None
        for r in range(1,30):
            done=False
            for di in range(-r,r+1):
                for dj in range(-r,r+1):
                    if max(abs(di),abs(dj))!=r: continue
                    i,j=ti+di,tj+dj
                    if 0<=i<NX and 0<=j<NY and not free[j,i]: found=(i,j);done=True;break
                if done:break
            if done:break
        if found is None: return None
        ti,tj=found
    INF=float('inf')
    g=np.full((NY,NX),INF,dtype=np.float32)
    came=np.full(NY*NX,-1,dtype=np.int32)
    h0=math.hypot(cx(ti)-cx(si),cy(tj)-cy(sj))
    g[sj,si]=0.0
    open_h=[(h0,0, sj*NX+si)]
    closed=np.zeros((NY,NX),bool)
    exp=0
    while open_h:
        f,_,cur=heapq.heappop(open_h)
        i=cur%NX; j=cur//NX
        if closed[j,i]: continue
        closed[j,i]=True; exp+=1
        if exp>max_exp: return None
        if i==ti and j==tj:
            # reconstruct
            path=[]; c=cur
            while c!=-1:
                path.append((c%NX,c//NX)); c=int(came[c])
            path.reverse(); return path
        gc=g[j,i]
        for di,dj,step in DIRS:
            ni,nj=i+di,j+dj
            if not(0<=ni<NX and 0<=nj<NY): continue
            if closed[nj,ni] or free[nj,ni]: continue
            # no corner cutting for diagonals
            if di and dj:
                if free[j,i+dj] or free[j+dj,i]: continue
            ng=gc+step
            if ng<g[nj,ni]:
                g[nj,ni]=ng; came[nj*NX+ni]=cur
                h=math.hypot(cx(ti)-cx(ni),cy(tj)-cy(nj))
                heapq.heappush(open_h,(ng+h,0,nj*NX+ni))
    return None

def los(free, p1, p2):
    """line of sight: sample segment, all cells free?"""
    ax,ay=p1; bx,by=p2
    n=int(math.hypot(bx-ax,by-ay)/(RES*0.5))+1
    for k in range(n+1):
        t=k/n; x=ax+(bx-ax)*t; y=ay+(by-ay)*t
        i=gx(x); j=gy(y)
        if not(0<=i<NX and 0<=j<NY) or free[j,i]: return False
    return True

def stringpull(free, path_cells):
    pts=[(cx(i),cy(j)) for i,j in path_cells]
    if len(pts)<=2: return pts
    out=[pts[0]]; k=0; n=len(pts)
    while k<n-1:
        far=k+1
        for m in range(n-1, k, -1):   # scan from far end down; first clear = farthest visible
            if los(free,pts[k],pts[m]):
                far=m
                break
        out.append(pts[far]); k=far
    return out

# ---- links ----
# (id, name, a, b) anchors
L = [
 (1,'J4.1-CVB1.1',(100.000,133.690),(137.700,142.250)),
 (2,'CVB1.1-CVDD3.1',(137.700,142.250),(140.200,138.750)),
 (3,'CVDD1.1-CVDD4.1',(140.700,132.250),(143.975,135.250)),
 (4,'CVDD4.1-T1',(143.975,135.250),(144.762,137.464)),
 (5,'T1-CVDD3.1',(144.762,137.464),(140.200,138.750)),
 (6,'T2-T1',(147.862,134.764),(144.762,137.464)),
 (7,'T2-U11.36',(147.862,134.764),(154.7745,137.4643)),
 (8,'CVDD2.1-T2',(148.700,132.000),(147.862,134.764)),
 (9,'CVDD2.1-RPG_EF1',(148.700,132.000),(153.237,102.723)),
 (10,'RNRST1-U11.24',(157.600,142.500),(153.362,144.3768)),
 (11,'RNRST1-U11.36',(157.600,142.500),(154.7745,137.4643)),
 (12,'CLDO3-RNRST1',(185.850,134.800),(157.600,142.500)),
 (13,'U9.5-CLDO3',(188.000,137.800),(185.850,134.800)),
 (14,'FB2-CLDO3',(193.425,131.000),(185.850,134.800)),
 (15,'RPG_AUX1-FB2',(207.600,126.600),(193.425,131.000)),
]

def find_via(free_vF, free_vB, ax, ay, stub_from, rad=2.5):
    """nearest cell to (ax,ay) free on both via masks AND with a clear F.Cu
    line-of-sight from stub_from (the pad anchor) so the pad->via stub is legal.
    Returns (x,y) or None."""
    rmax=int(rad/RES)
    for r in range(0,rmax+1):
        cands=[]
        for di in range(-r,r+1):
            for dj in range(-r,r+1):
                if max(abs(di),abs(dj))!=r: continue
                i=gx(ax)+di; j=gy(ay)+dj
                if not(0<=i<NX and 0<=j<NY): continue
                if not free_vF[j,i] and not free_vB[j,i]:
                    cands.append((di*di+dj*dj,i,j))
        if cands:
            cands.sort()
            for _,i,j in cands:
                if los(routeF,(stub_from[0],stub_from[1]),(cx(i),cy(j))):
                    return (cx(i),cy(j))
            # none had clear stub LOS at this radius; keep searching outward
        # (continue expanding radius)
    return None

results=[]
for lid,name,a,b in L:
    rec={'id':lid,'name':name,'a':list(a),'b':list(b)}
    # try F.Cu
    pa=astar(routeF,a[0],a[1],b[0],b[1])
    if pa is not None:
        pts=stringpull(routeF,pa)
        pts[0]=list(a); pts[-1]=list(b)
        length=sum(math.hypot(pts[k+1][0]-pts[k][0],pts[k+1][1]-pts[k][1]) for k in range(len(pts)-1))
        rec['layer']='F.Cu'; rec['pts']=[[round(x,4),round(y,4)] for x,y in pts]
        rec['vias']=[]; rec['len']=round(length,2); rec['viaF_len']=None
        results.append(rec)
        print(f'link {lid:2d} {name:22s} F.Cu  len={rec["len"]:6.2f}mm wp={len(pts)}', file=sys.stderr)
        continue
    # fallback B.Cu with vias
    va=find_via(viaF,viaB,a[0],a[1],a)
    vb=find_via(viaF,viaB,b[0],b[1],b)
    if va is None or vb is None:
        rec['layer']='FAIL'; rec['pts']=[]; rec['vias']=[]; rec['len']=None
        results.append(rec)
        print(f'link {lid:2d} {name:22s} FAIL (no F.Cu path; via a={va} b={vb})', file=sys.stderr)
        continue
    # B.Cu path between via positions; free ONLY the two via endpoint cells in routeB
    rB=routeB.copy()
    rB[gy(va[1]),gx(va[0])]=False
    rB[gy(vb[1]),gx(vb[0])]=False
    pb=astar(rB,va[0],va[1],vb[0],vb[1])
    if pb is None:
        rec['layer']='FAIL'; rec['pts']=[]; rec['vias']=[]; rec['len']=None
        results.append(rec)
        print(f'link {lid:2d} {name:22s} FAIL (B.Cu no path)', file=sys.stderr)
        continue
    bpts=stringpull(rB,pb)
    bpts[0]=list(va); bpts[-1]=list(vb)
    blen=sum(math.hypot(bpts[k+1][0]-bpts[k][0],bpts[k+1][1]-bpts[k][1]) for k in range(len(bpts)-1))
    rec['layer']='B.Cu'; rec['pts']=[[round(x,4),round(y,4)] for x,y in bpts]
    rec['vias']=[[round(va[0],4),round(va[1],4),VIA_SIZE,VIA_DRILL],
                 [round(vb[0],4),round(vb[1],4),VIA_SIZE,VIA_DRILL]]
    rec['len']=round(blen,2)
    # F.Cu stub lengths pad->via
    rec['stubA']=round(math.hypot(va[0]-a[0],va[1]-a[1]),3)
    rec['stubB']=round(math.hypot(vb[0]-b[0],vb[1]-b[1]),3)
    # explicit F.Cu stub segments (pad -> via), straight lines verified by find_via LOS
    rec['stubA_pts']=[[round(a[0],4),round(a[1],4)],[round(va[0],4),round(va[1],4)]]
    rec['stubB_pts']=[[round(vb[0],4),round(vb[1],4)],[round(b[0],4),round(b[1],4)]]
    results.append(rec)
    print(f'link {lid:2d} {name:22s} B.Cu  len={rec["len"]:6.2f}mm wp={len(bpts)} viaA={va} viaB={vb} stubA={rec["stubA"]} stubB={rec["stubB"]}', file=sys.stderr)

json.dump(results,open(f'{WORK}/routes_3v3.json','w'),indent=1)
print('\nwrote routes_3v3.json', file=sys.stderr)
fcu=sum(1 for r in results if r['layer']=='F.Cu'); bcu=sum(1 for r in results if r['layer']=='B.Cu'); fail=sum(1 for r in results if r['layer']=='FAIL')
print(f'SUMMARY: F.Cu={fcu} B.Cu={bcu} FAIL={fail}', file=sys.stderr)