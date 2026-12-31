#!/usr/bin/env python3.15
"""Ground-truth probe: all copper within R of given points, read DIRECTLY from the board."""
import sys, math
import pcbnew
BOARD='/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pcb'
b=pcbnew.LoadBoard(BOARD)
def pt_seg(px,py,ax,ay,bx,by):
    dx=bx-ax;dy=by-ay;L2=dx*dx+dy*dy
    if L2<=1e-12:return math.hypot(px-ax,py-ay)
    t=max(0,min(1,((px-ax)*dx+(py-ay)*dy)/L2));return math.hypot(px-(ax+t*dx),py-(ay+t*dy))
R=1.6
for (tx,ty,label) in [(147.9,134.4,'strip bottom (below T2 loose end)'),(147.9,136.6,'strip top (above U11.48)')]:
    print(f"=== copper within {R}mm of ({tx},{ty}) : {label} ===")
    rows=[]
    for fp in b.Footprints():
        for pad in fp.Pads():
            p=pad.GetPosition();d=math.hypot(p.x-tx,p.y-ty)
            if d<=R+0.8:
                rows.append((d,f"PAD  {fp.GetReference()}.{pad.GetPadName()} net={pad.GetNetname()} layer={pad.GetLayerName()} pos=({p.x/1e6:.3f},{p.y/1e6:.3f}) size=({pad.GetSize().x/1e6:.2f}x{pad.GetSize().y/1e6:.2f})"))
    for t in b.GetTracks():
        s=t.GetStart();e=t.GetEnd();d=pt_seg(tx,ty,s.x/1e6,s.y/1e6,e.x/1e6,e.y/1e6)
        if d<=R:
            kind='VIA ' if t.Type()==pcbnew.PCB_VIA_T else 'TRK '
            rows.append((d,f"{kind} net={t.GetNetname()} layer={b.GetLayerName(t.GetLayer())} ({s.x/1e6:.3f},{s.y/1e6:.3f})->({e.x/1e6:.3f},{e.y/1e6:.3f}) w={t.GetWidth()/1e6:.2f}"))
    rows.sort()
    for d,s in rows[:25]:print(f"  {d:.3f}mm  {s}")
    print()