#!/usr/bin/env python3
"""Diagnose signal pads trapped in tiny pockets with no via access."""
import sys, json
sys.path.insert(0, 'work')
from grid_router import GridRouter, cell_of, NX, NY, NC
from collections import deque

geo = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_p1.json'
drcp = sys.argv[2] if len(sys.argv) > 2 else 'work/drc_p1.json'
r = GridRouter(geo)
drc = json.load(open(drcp))
un = set()
for u in drc['unconnected_items']:
    for it in u['items']:
        if '[/' in it['description']:
            un.add('/' + it['description'].split('[/')[1].split(']')[0])
un.discard('/GND')
bad = []
for net in sorted(un):
    ps = [p for p in r.pads if p['net'] == net]
    freeF, freeB, _ = r.free_mask(net, 'signal', 0.25)
    vfF, vfB, _ = r.via_free_mask(net, False)
    for p in ps:
        i, j = cell_of(p['x'], p['y'])
        if not freeF[j*NX + i]:
            bad.append((net, p['ref'] + '.' + p['pin'], 'BLOCKED', round(p['x'], 2), round(p['y'], 2)))
            continue
        idx = j*NX + i
        seen = bytearray(NC); q = deque([idx]); seen[idx] = 1; cnt = 0; vias = 0
        while q and cnt < 20000:
            k = q.popleft(); cnt += 1
            if vfF[k] and vfB[k]: vias += 1
            jj, ii = divmod(k, NX)
            for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ni, nj = ii + di, jj + dj
                if 0 <= ni < NX and 0 <= nj < NY:
                    kk = nj*NX + ni
                    if freeF[kk] and not seen[kk]:
                        seen[kk] = 1; q.append(kk)
        if cnt < 20000 and vias == 0:
            bad.append((net, p['ref'] + '.' + p['pin'], f'trapped {cnt}', round(p['x'], 2), round(p['y'], 2)))
print('problem pads', len(bad))
for b in bad:
    print(' ', b)
