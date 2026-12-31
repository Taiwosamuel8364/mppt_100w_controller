#!/usr/bin/python3
"""Remove tracks matching net/width/endpoints from the board; log removals."""
import pcbnew, json, sys

BOARD = sys.argv[1]
SPEC = sys.argv[2]      # JSON list of {net,width,a,b}
LOG = sys.argv[3] if len(sys.argv) > 3 else None

spec = json.load(open(SPEC))
b = pcbnew.LoadBoard(BOARD)
removed = []
remaining = list(spec)
to_remove = []
for t in b.GetTracks():
    if t.GetClass() != 'PCB_TRACK':
        continue
    s, e = t.GetStart(), t.GetEnd()
    a = (round(s.x / 1e6, 4), round(s.y / 1e6, 4))
    bb = (round(e.x / 1e6, 4), round(e.y / 1e6, 4))
    for idx, sp in enumerate(remaining):
        if sp is None: continue
        sa = (round(sp['a'][0], 4), round(sp['a'][1], 4))
        sb = (round(sp['b'][0], 4), round(sp['b'][1], 4))
        if (t.GetNetname() == sp['net'] and
                abs(t.GetWidth() / 1e6 - sp['width']) < 1e-3 and
                ((a == sa and bb == sb) or (a == sb and bb == sa))):
            to_remove.append((t, sp))
            remaining[idx] = None
            break
for t, sp in to_remove:
    removed.append({'net': sp['net'], 'width': sp['width'], 'layer': int(t.GetLayer()),
                    'a': sp['a'], 'b': sp['b'],
                    'length': round(((sp['a'][0]-sp['b'][0])**2 + (sp['a'][1]-sp['b'][1])**2) ** 0.5, 3),
                    'uuid': t.m_Uuid.AsString()})
    b.Remove(t)
pcbnew.SaveBoard(BOARD, b)
print('removed', len(removed), 'of', len(spec), 'specified tracks')
for r in removed:
    print('  ', r['net'], r['width'], r['a'], '->', r['b'], 'len', r['length'])
for sp in remaining:
    if sp is not None:
        print('  NOT FOUND:', sp)
if LOG:
    json.dump({'removed': removed}, open(LOG, 'w'), indent=1)
