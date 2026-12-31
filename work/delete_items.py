#!/usr/bin/python3
"""Delete listed tracks/vias from a board (fresh process; removal only)."""
import pcbnew, json, sys, math
BOARD=sys.argv[1]; DELFILE=sys.argv[2]
b=pcbnew.LoadBoard(BOARD)
d=json.load(open(DELFILE))
def mm(v): return v/1e6
removed=[]; notfound=[]
tracks=list(b.GetTracks())
for spec in d['tracks']:
    net=spec['net']; a=spec['a']; bpt=spec['b']; layer=spec.get('layer')
    hit=None
    for t in tracks:
        if t.GetClass()!='PCB_TRACK': continue
        if (t.GetNetname() or '').strip()!=net: continue
        ta=[round(mm(t.GetStart().x),4),round(mm(t.GetStart().y),4)]
        tb=[round(mm(t.GetEnd().x),4),round(mm(t.GetEnd().y),4)]
        if layer is not None and int(t.GetLayer())!=layer: continue
        if (abs(ta[0]-a[0])<1e-3 and abs(ta[1]-a[1])<1e-3 and abs(tb[0]-bpt[0])<1e-3 and abs(tb[1]-bpt[1])<1e-3) or \
           (abs(ta[0]-bpt[0])<1e-3 and abs(ta[1]-bpt[1])<1e-3 and abs(tb[0]-a[0])<1e-3 and abs(tb[1]-a[1])<1e-3):
            hit=t; break
    if hit is None: notfound.append(('track',spec)); continue
    b.Remove(hit); removed.append(('track',spec))
for spec in d['vias']:
    net=spec['net']; p=spec['p']
    hit=None
    for t in tracks:
        if t.GetClass()!='PCB_VIA': continue
        if (t.GetNetname() or '').strip()!=net: continue
        vp=[round(mm(t.GetPosition().x),4),round(mm(t.GetPosition().y),4)]
        if abs(vp[0]-p[0])<1e-3 and abs(vp[1]-p[1])<1e-3:
            hit=t; break
    if hit is None: notfound.append(('via',spec)); continue
    b.Remove(hit); removed.append(('via',spec))
pcbnew.SaveBoard(BOARD,b)
print('removed', len(removed), 'not found', len(notfound))
for n in notfound: print(' NOTFOUND', n)
