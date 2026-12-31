#!/usr/bin/python3.15
"""Apply planned /3V3 routes to the board: add tracks + vias on net /3V3, save.
Backs up the board first. Width 0.3 mm (within 0.25-0.5 spec)."""
import pcbnew, json, shutil, time, sys

BOARD='/home/testuser/projects/mppt_100w_controller/mppt_100w_controller.kicad_pcb'
WORK='/home/testuser/projects/mppt_100w_controller/work/phase2'
W=0.3
R=json.load(open(f'{WORK}/routes_3v3.json'))

# backup
ts=time.strftime('%Y%m%d_%H%M%S')
bak=f'{WORK}/board_backup_phase2pre_{ts}.kicad_pcb'
shutil.copy2(BOARD,bak)
print('backup ->',bak)

board=pcbnew.LoadBoard(BOARD)
net=board.GetNetsByName()['/3V3']
nc=net.GetNetCode()
print('net /3V3 code',nc)

added_t=0; added_v=0; skipped=0
for rec in R:
    if rec['layer']=='FAIL':
        skipped+=1; continue
    layer = pcbnew.F_Cu if rec['layer']=='F.Cu' else pcbnew.B_Cu
    pts=rec['pts']
    for i in range(len(pts)-1):
        x0,y0=pts[i]; x1,y1=pts[i+1]
        if abs(x0-x1)<1e-9 and abs(y0-y1)<1e-9:  # zero-length guard
            continue
        t=pcbnew.PCB_TRACK(board)
        t.SetNet(net)
        t.SetStartX(int(round(x0*1e6))); t.SetStartY(int(round(y0*1e6)))
        t.SetEndX(int(round(x1*1e6)));   t.SetEndY(int(round(y1*1e6)))
        t.SetWidth(int(round(W*1e6)))
        t.SetLayer(layer)
        board.Add(t); added_t+=1
    for (vx,vy,vs,vd) in rec.get('vias',[]):
        v=pcbnew.PCB_VIA(board)
        v.SetNet(net)
        v.SetPosition(pcbnew.VECTOR2I(int(round(vx*1e6)),int(round(vy*1e6))))
        v.SetWidth(int(round(vs*1e6))); v.SetDrill(int(round(vd*1e6)))
        v.SetLayer(pcbnew.F_Cu)
        board.Add(v); added_v+=1

print(f'added {added_t} tracks, {added_v} vias (skipped {skipped} FAIL links)')
board.Save(BOARD)
print('saved',BOARD)

# self-check: reload and count /3V3 copper
b2=pcbnew.LoadBoard(BOARD)
ni=b2.GetNetInfo(); netinfo=None
for i in range(ni.GetNetCount()):
    n=ni.GetNetItem(i)
    if n.GetNetname()=='/3V3': netinfo=n; break
tc=0
for t in b2.GetTracks():
    if t.GetNetname()=='/3V3': tc+=1
print(f'reload check: /3V3 track/via items on board = {tc}')