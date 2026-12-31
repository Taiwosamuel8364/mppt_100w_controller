#!/usr/bin/python3
"""Extract exact board geometry (pads, tracks, vias, edges, zones) to JSON."""
import json, math, sys
import pcbnew

BOARD = sys.argv[1] if len(sys.argv) > 1 else 'mppt_100w_controller.kicad_pcb'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'work/geo_current.json'

def mm(v): return v / 1_000_000.0

b = pcbnew.LoadBoard(BOARD)
copper = [int(l) for l in b.GetEnabledLayers().CuStack()]

pads = []
for fp in b.GetFootprints():
    ref = fp.GetReference()
    for p in fp.Pads():
        net = (p.GetNetname() or '').strip()
        pos = p.GetPosition()
        through = bool(p.HasHole())
        if not through:
            layer = None
            for cl in copper:
                if p.IsOnLayer(cl):
                    layer = int(cl); break
            if layer is None:
                continue
        else:
            layer = int(copper[0])
        poly = None
        try:
            eps = p.GetEffectivePolygon(int(layer), 0)
            ring = eps.Outline(0)
            pts = [(round(mm(ring.CPoint(i).x), 4), round(mm(ring.CPoint(i).y), 4))
                   for i in range(ring.PointCount())]
            if len(pts) >= 3:
                poly = pts
        except Exception:
            poly = None
        sz = p.GetSize()
        bb = p.GetBoundingBox()
        hole = 0.0
        if through:
            dsz = p.GetDrillSize()
            hole = round(mm(max(dsz.x, dsz.y)) / 2.0, 4)
        pads.append({
            'net': net, 'ref': ref, 'pin': p.GetNumber(),
            'x': round(mm(pos.x), 4), 'y': round(mm(pos.y), 4),
            'w': round(mm(sz.x), 4), 'h': round(mm(sz.y), 4),
            'hw': round(mm(bb.GetWidth()) / 2.0, 4),
            'hh': round(mm(bb.GetHeight()) / 2.0, 4),
            'through': through, 'layer': layer, 'hole': hole,
            'poly': poly, 'attr': int(p.GetAttribute()),
            'shape': int(p.GetShape()),
            'rot': round(p.GetOrientationDegrees(), 3),
        })

tracks, vias = [], []
for t in b.GetTracks():
    net = (t.GetNetname() or '').strip()
    if t.GetClass() == 'PCB_TRACK':
        tracks.append({
            'type': 'track', 'net': net, 'layer': int(t.GetLayer()),
            'width': round(mm(t.GetWidth()), 4),
            'a': [round(mm(t.GetStart().x), 4), round(mm(t.GetStart().y), 4)],
            'b': [round(mm(t.GetEnd().x), 4), round(mm(t.GetEnd().y), 4)],
            'locked': bool(t.IsLocked()), 'uuid': t.m_Uuid.AsString(),
        })
    elif t.GetClass() == 'PCB_VIA':
        vias.append({
            'type': 'via', 'net': net,
            'p': [round(mm(t.GetPosition().x), 4), round(mm(t.GetPosition().y), 4)],
            'size': round(mm(t.GetWidth(pcbnew.F_Cu)), 4),
            'drill': round(mm(t.GetDrillValue()), 4),
            'locked': bool(t.IsLocked()), 'uuid': t.m_Uuid.AsString(),
        })

edges = []
for d in b.GetDrawings():
    if d.GetLayer() == pcbnew.Edge_Cuts:
        try:
            if d.GetShape() == pcbnew.S_SEGMENT:
                s, e = d.GetStart(), d.GetEnd()
                edges.append([round(mm(s.x), 4), round(mm(s.y), 4),
                              round(mm(e.x), 4), round(mm(e.y), 4)])
        except Exception:
            pass

zones = []
for z in b.Zones():
    zs = {'net': z.GetNetname(), 'layer': int(z.GetLayer()),
          'filled': bool(z.IsFilled()),
          'outline': [[round(mm(z.GetPosition().x), 4), round(mm(z.GetPosition().y), 4)]]}
    try:
        poly = z.Outline()
        pts = []
        for i in range(poly.OutlineCount()):
            o = poly.Outline(i)
            pts.append([(round(mm(o.CPoint(j).x), 4), round(mm(o.CPoint(j).y), 4))
                        for j in range(o.PointCount())])
        zs['outline_pts'] = pts
        zs['clearance'] = round(mm(z.GetLocalClearance()), 4)
    except Exception as e:
        zs['err'] = str(e)
    zones.append(zs)

fps = []
for fp in b.GetFootprints():
    fp_pos = fp.GetPosition()
    fps.append({'ref': fp.GetReference(), 'value': fp.GetValue(),
                'x': round(mm(fp_pos.x), 3), 'y': round(mm(fp_pos.y), 3),
                'layer': int(fp.GetLayer()),
                'fpid': fp.GetFPIDAsString()})

bb = b.GetBoardEdgesBoundingBox()
geo = {
    'copper': copper,
    'edge': [round(mm(bb.GetX()), 4), round(mm(bb.GetY()), 4),
             round(mm(bb.GetX() + bb.GetWidth()), 4),
             round(mm(bb.GetY() + bb.GetHeight()), 4)],
    'pads': pads, 'tracks': tracks, 'vias': vias,
    'edges': edges, 'zones': zones, 'footprints': fps,
}
json.dump(geo, open(OUT, 'w'))
print('wrote', OUT, 'pads', len(pads), 'tracks', len(tracks), 'vias', len(vias),
      'edges', len(edges), 'zones', len(zones))
