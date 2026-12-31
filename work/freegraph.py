import sys, time, numpy as np
sys.path.insert(0,'work')
from grid_router2 import GridRouter, cell_of, NX, NY
from collections import deque

def comp_of(r, net, pt, kind='signal', w=0.25, max_cells=None):
    freeF,freeB,_=r.free_mask(net,kind,w)
    fF=np.frombuffer(freeF,dtype=np.uint8).reshape(NY,NX)
    fB=np.frombuffer(freeB,dtype=np.uint8).reshape(NY,NX)
    vF,vB,_=r.via_free_mask(net,False)
    vFa=np.frombuffer(vF,dtype=np.uint8).reshape(NY,NX)
    N=NY*NX
    seen=np.zeros(2*N,dtype=bool)
    i0,j0=cell_of(*pt)
    q=deque(); start=j0*NX+i0
    for li,f in ((0,fF),(1,fB)):
        if f[j0,i0] and not seen[li*N+start]:
            seen[li*N+start]=1; q.append(li*N+start)
    fflat=[fF.ravel(),fB.ravel()]; vflat=vFa.ravel()
    cnt=0
    while q:
        idx=q.popleft(); cnt+=1
        if max_cells and cnt>max_cells: break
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
    return seen, cnt, fF, fB, vFa

def report(r, net, pt, **kw):
    seen,cnt,fF,fB,vFa=comp_of(r,net,pt,**kw)
    print(f'{net} {pt}: combined comp cells {cnt}')
    for li in (0,1):
        m=seen[li*NY*NX:(li+1)*NY*NX].reshape(NY,NX)
        ys,xs=np.where(m)
        if len(xs): print(f'   L{li}: {len(xs)} cells bbox x {97+xs.min()*0.1:.1f}-{97+xs.max()*0.1:.1f} y {58.5+ys.min()*0.1:.1f}-{58.5+ys.max()*0.1:.1f}')
    return seen,cnt

if __name__=='__main__':
    r=GridRouter(sys.argv[1] if len(sys.argv)>1 else 'work/geo_cur.json')
    net=sys.argv[2]; x=float(sys.argv[3]); y=float(sys.argv[4])
    report(r,net,(x,y))
