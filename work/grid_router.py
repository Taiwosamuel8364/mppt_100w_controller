#!/usr/bin/env python3
"""Fast 2-layer grid router for incremental KiCad PCB routing.

Geometry comes from geo JSON produced by extract_geo.py.  The router builds
per-layer ownership grids (net id covering each cell after inflation), so
clearance rules are enforced exactly per net class.  Emitted items are plain
dicts compatible with apply_items.py.
"""
import json, math, heapq, time, sys
import numpy as np
from shapely.geometry import Polygon, LineString, Point, box
from shapely.ops import unary_union

X0, Y0 = 97.0, 58.5
X1, Y1 = 217.0, 148.5
RES = 0.1
NX = int(round((X1 - X0) / RES))
NY = int(round((Y1 - Y0) / RES))
NC = NX * NY
F_LAYER = 0
B_LAYER = 2  # pcbnew B_Cu in KiCad 10
POWER_NETS = {'/BUCK_VIN', '/SW', '/VOUT', '/PV_IN', '/PV_PROT', '/BAT_PROT', '/Q2_SRC'}
HIGH_CURRENT_NETS = POWER_NETS | {'/BAT_OUT', '/BAT_F', '/EF_OUT'}

def mm(v): return v
def cell_of(x, y):
    i = int((x - X0) / RES); j = int((y - Y0) / RES)
    return max(0, min(NX - 1, i)), max(0, min(NY - 1, j))
def center_of(i, j):
    return (X0 + (i + 0.5) * RES, Y0 + (j + 0.5) * RES)

class Grid:
    """Owner grid for one inflation rule: -2 empty, -1 mixed nets, >=0 net id."""
    def __init__(self):
        self.owner = np.full((2, NY, NX), -2, dtype=np.int16)

    def add(self, layer_idx, poly, net_id, inflate):
        if poly.is_empty: return
        if inflate > 0:
            poly = poly.buffer(inflate, join_style=1, quad_segs=4)
            if not poly.is_valid: poly = poly.buffer(0)
        minx, miny, maxx, maxy = poly.bounds
        i0 = max(0, int((minx - X0) / RES) - 1)
        i1 = min(NX - 1, int((maxx - X0) / RES) + 1)
        j0 = max(0, int((miny - Y0) / RES) - 1)
        j1 = min(NY - 1, int((maxy - Y0) / RES) + 1)
        if i1 < i0 or j1 < j0: return
        xs = X0 + (np.arange(i0, i1 + 1) + 0.5) * RES
        ys = Y0 + (np.arange(j0, j1 + 1) + 0.5) * RES
        XX, YY = np.meshgrid(xs, ys)
        try:
            import shapely
            inside = shapely.contains_xy(poly, XX, YY)
        except Exception:
            # fallback point-in-polygon
            geoms = poly.geoms if hasattr(poly, 'geoms') else [poly]
            inside = np.zeros(XX.shape, dtype=bool)
            for g in geoms:
                inside |= shapely.contains_xy(g, XX, YY)
        sub = self.owner[layer_idx, j0:j1 + 1, i0:i1 + 1]
        cur = sub[inside]
        new = np.where(cur == -2, net_id, np.where(cur == net_id, net_id, -1)).astype(np.int16)
        sub[inside] = new

class GridRouter:
    def __init__(self, geo_path):
        geo = json.load(open(geo_path))
        self.geo = geo
        self.pads = geo['pads']
        self.tracks = geo['tracks']
        self.vias = geo['vias']
        self.edges = geo['edges']
        # net ids: real nets get 0.. ; pads with no net get unique ids >= 5000
        names = []
        seen = {}
        for p in self.pads:
            n = p['net']
            if n and n not in seen:
                seen[n] = len(names); names.append(n)
        for t in self.tracks:
            n = t['net']
            if n and n not in seen:
                seen[n] = len(names); names.append(n)
        self.net_id = seen
        self.id_net = {v: k for k, v in seen.items()}
        self.unnamed_base = 5000
        self.pad_nid = []
        un = self.unnamed_base
        for p in self.pads:
            if p['net'] in seen:
                self.pad_nid.append(seen[p['net']])
            else:
                self.pad_nid.append(un); un += 1
        self.power_ids = {seen[n] for n in POWER_NETS if n in seen}
        self.hc_ids = {seen[n] for n in HIGH_CURRENT_NETS if n in seen}
        self.grids = {}
        self._build_grids()

    # ---------- geometry helpers ----------
    @staticmethod
    def pad_poly(p):
        if p.get('poly'):
            poly = Polygon(p['poly'])
            if not poly.is_valid: poly = poly.buffer(0)
            return poly
        return box(p['x'] - p['w'] / 2, p['y'] - p['h'] / 2,
                   p['x'] + p['w'] / 2, p['y'] + p['h'] / 2)

    def _build_grids(self):
        # configs: name -> (inflate, filter_power_only)
        # signal 0.25 track default: tight all 0.125+0.15+0.03 ; power-clear ring 0.125+0.25+0.03
        # power-net 0.25 track: wide all 0.415
        # 2.0 track: power all 1.0+0.25+0.03=1.28
        # vias: sig 0.3+0.15+0.03=0.48 ; sig power-clear 0.3+0.25+0.03=0.58
        #        power via 0.5+0.25+0.03=0.78
        cfgs = {
            'tight':   (0.315, False),
            'wide':    (0.415, False),
            'power':   (1.290, False),
            'pwrclr':  (0.415, True),
            'vtight':  (0.560, False),
            'vwide':   (0.660, False),
            'vpower':  (0.860, False),
            'vpwrclr': (0.660, True),
            'neck':    (0.860, False),
            'half':    (0.520, False),
        }
        for name, (inf, ponly) in cfgs.items():
            self.grids[name] = Grid()
        # add pads
        for p, nid in zip(self.pads, self.pad_nid):
            poly = self.pad_poly(p)
            layers = [0, 1] if p['through'] else [0 if p['layer'] == 0 else 1]
            for li in layers:
                for name, (inf, ponly) in cfgs.items():
                    if ponly and nid not in self.power_ids: continue
                    self.grids[name].add(li, poly, nid, inf)
        # add tracks (all existing tracks are F.Cu; handle B too)
        for t in self.tracks:
            nid = self.net_id.get(t['net'], -99)
            if nid < 0: continue
            li = 0 if t['layer'] == 0 else 1
            line = LineString([t['a'], t['b']]).buffer(t['width'] / 2.0)
            for name, (inf, ponly) in cfgs.items():
                if ponly and nid not in self.power_ids: continue
                self.grids[name].add(li, line, nid, inf)
        # add vias (both layers)
        for v in self.vias:
            nid = self.net_id.get(v['net'], -99)
            if nid < 0: continue
            disc = Point(v['p']).buffer(v['size'] / 2.0)
            for li in (0, 1):
                for name, (inf, ponly) in cfgs.items():
                    if ponly and nid not in self.power_ids: continue
                    self.grids[name].add(li, disc, nid, inf)
        # via-in-pad and hole-to-hole masks
        self.pad_block_via = Grid()  # any pad buffered 0.3+0.10 for signal via
        self.pad_block_via_pwr = Grid()
        for p, nid in zip(self.pads, self.pad_nid):
            poly = self.pad_poly(p)
            layers = [0, 1] if p['through'] else [0 if p['layer'] == 0 else 1]
            for li in layers:
                self.pad_block_via.add(li, poly, 1, 0.40)
                self.pad_block_via_pwr.add(li, poly, 1, 0.60)
        self.hole_grid = Grid()  # holes buffered for signal via hole (0.15+0.25+0.05=0.45)
        self.hole_grid_pwr = Grid()  # 0.25+0.25+0.05=0.55
        for p in self.pads:
            if p['through'] and p['hole'] > 0:
                disc = Point(p['x'], p['y']).buffer(p['hole'])
                for li in (0, 1):
                    self.hole_grid.add(li, disc, 1, 0.45)
                    self.hole_grid_pwr.add(li, disc, 1, 0.55)
        for v in self.vias:
            disc = Point(v['p']).buffer(v['drill'] / 2.0)
            for li in (0, 1):
                self.hole_grid.add(li, disc, 1, 0.45)
                self.hole_grid_pwr.add(li, disc, 1, 0.55)
        self._free_cache = {}
        self._via_free_cache = {}

    def add_track_to_grids(self, net, layer, a, b, width):
        nid = self.net_id.get(net)
        if nid is None: return
        li = 0 if layer == 0 else 1
        line = LineString([a, b]).buffer(width / 2.0)
        for name, (inf, ponly) in {'tight': (0.315, False), 'wide': (0.415, False),
                                   'power': (1.290, False), 'pwrclr': (0.415, True),
                                   'vtight': (0.560, False), 'vwide': (0.660, False),
                                   'vpower': (0.860, False), 'vpwrclr': (0.660, True),
                                   'neck': (0.860, False), 'half': (0.520, False)}.items():
            if ponly and nid not in self.power_ids: continue
            self.grids[name].add(li, line, nid, inf)
        self._free_cache.clear(); self._via_free_cache.clear()

    def add_via_to_grids(self, net, p, size, drill):
        nid = self.net_id.get(net)
        if nid is None: return
        disc = Point(p).buffer(size / 2.0)
        hole = Point(p).buffer(drill / 2.0)
        for li in (0, 1):
            for name, (inf, ponly) in {'tight': (0.315, False), 'wide': (0.415, False),
                                       'power': (1.290, False), 'pwrclr': (0.415, True),
                                       'vtight': (0.560, False), 'vwide': (0.660, False),
                                       'vpower': (0.860, False), 'vpwrclr': (0.660, True),
                                   'neck': (0.860, False), 'half': (0.520, False)}.items():
                if ponly and nid not in self.power_ids: continue
                self.grids[name].add(li, disc, nid, inf)
            self.hole_grid.add(li, hole, 1, 0.45)
            self.hole_grid_pwr.add(li, hole, 1, 0.55)
        self._free_cache.clear(); self._via_free_cache.clear()

    # ---------- free masks ----------
    def _blocked_owner(self, grid, nid):
        o = grid.owner
        return (o != -2) & (o != nid)

    def free_mask(self, net, kind='signal', width=0.25):
        """kind: 'signal' (default net 0.25), 'power' (2.0 track), 'thin_power' (0.25 on Power_8A net)"""
        key = (net, kind, width)
        if key in self._free_cache: return self._free_cache[key]
        nid = self.net_id.get(net)
        if nid is None: raise KeyError(net)
        if kind == 'power':
            b = self._blocked_owner(self.grids['power'], nid)
        elif kind == 'thin_power':
            b = self._blocked_owner(self.grids['wide'], nid)
        elif kind == 'neck':
            b = self._blocked_owner(self.grids['neck'], nid)
        elif kind == 'half':
            b = self._blocked_owner(self.grids['half'], nid)
        else:
            b = self._blocked_owner(self.grids['tight'], nid) | self._blocked_owner(self.grids['pwrclr'], nid)
        # board edge keep-in
        half = width / 2.0 + 0.5 + 0.02
        i0 = int(math.ceil((0.0 + half) / RES)) + 1
        i1 = NX - i0
        j0 = int(math.ceil((0.0 + half) / RES)) + 1
        j1 = NY - j0
        b[:, :j0, :] = True; b[:, j1:, :] = True
        b[:, :, :i0] = True; b[:, :, i1:] = True
        free = (~b).astype(np.uint8)
        res = (free[0].tobytes(), free[1].tobytes(), b)
        self._free_cache[key] = res
        return res

    def via_free_mask(self, net, power_via=False):
        key = (net, power_via)
        if key in self._via_free_cache: return self._via_free_cache[key]
        nid = self.net_id.get(net)
        if power_via:
            b = self._blocked_owner(self.grids['vpower'], nid)
            b |= self._blocked_owner(self.pad_block_via_pwr, -1) | self._blocked_owner(self.hole_grid_pwr, -1)
        else:
            b = self._blocked_owner(self.grids['vtight'], nid) | self._blocked_owner(self.grids['vpwrclr'], nid)
            b |= self._blocked_owner(self.pad_block_via, -1) | self._blocked_owner(self.hole_grid, -1)
        half = (1.0 if power_via else 0.6) / 2.0 + 0.5 + 0.02
        i0 = int(math.ceil(half / RES)) + 1; i1 = NX - i0
        j0 = int(math.ceil(half / RES)) + 1; j1 = NY - j0
        b[:, :j0, :] = True; b[:, j1:, :] = True
        b[:, :, :i0] = True; b[:, :, i1:] = True
        free = (~b).astype(np.uint8)
        res = (free[0].tobytes(), free[1].tobytes(), b)
        self._via_free_cache[key] = res
        return res

    # ---------- A* ----------
    def astar(self, net, start_xy, goal_xy, kind='signal', width=0.25,
              start_layers=(0,), goal_layers=(0,), via_cost=8.0,
              power_via=False, time_limit=20.0, b_penalty=1.0):
        freeF, freeB, _ = self.free_mask(net, kind, width)
        viaF, viaB, _ = self.via_free_mask(net, power_via)
        free_layers = (freeF, freeB)
        via_layers = (viaF, viaB)
        si, sj = cell_of(*start_xy)
        gi, gj = cell_of(*goal_xy)
        # snap start/goal to nearest free cell on an allowed layer
        def nearest_free(i0, j0, layers, maxr=30):
            best = None
            for r in range(maxr + 1):
                for dj in range(-r, r + 1):
                    for di in range(-r, r + 1):
                        if max(abs(di), abs(dj)) != r: continue
                        i, j = i0 + di, j0 + dj
                        if i < 0 or j < 0 or i >= NX or j >= NY: continue
                        for li in layers:
                            if free_layers[li][j * NX + i]:
                                d = di * di + dj * dj
                                if best is None or d < best[0]:
                                    best = (d, li, i, j)
                if best is not None and r >= 2: break
            return best
        s = nearest_free(si, sj, start_layers)
        g = nearest_free(gi, gj, goal_layers)
        if s is None or g is None:
            return None, 'no free start/goal cell'
        _, sl, si, sj = s
        _, gl, gi, gj = g
        start_idx = sl * NC + sj * NX + si
        goal_idx = gl * NC + gj * NX + gi
        # heuristic
        def h(i, j):
            dx = abs(i - gi); dy = abs(j - gj)
            return (max(dx, dy) + 0.41421356 * min(dx, dy)) * RES
        total = 2 * NC
        gscore = np.full(total, np.inf, dtype=np.float32)
        parent = np.full(total, -1, dtype=np.int32)
        closed = bytearray(total)
        gscore[start_idx] = 0.0
        heap = [(h(si, sj), 0.0, start_idx)]
        t0 = time.time()
        found = False
        expansions = 0
        nbrs = [(-1, 0, 1.0), (1, 0, 1.0), (0, -1, 1.0), (0, 1, 1.0),
                (-1, -1, 1.41421356), (-1, 1, 1.41421356),
                (1, -1, 1.41421356), (1, 1, 1.41421356)]
        while heap:
            f, gcur, idx = heapq.heappop(heap)
            if closed[idx]: continue
            closed[idx] = 1
            if idx == goal_idx:
                found = True; break
            expansions += 1
            if (expansions & 8191) == 0 and time.time() - t0 > time_limit:
                return None, 'timeout'
            li = 0 if idx < NC else 1
            rem = idx - li * NC
            j, i = divmod(rem, NX)
            fl = free_layers[li]
            for di, dj, step in nbrs:
                ni = i + di; nj = j + dj
                if ni < 0 or nj < 0 or ni >= NX or nj >= NY: continue
                if not fl[nj * NX + ni]: continue
                if di and dj:
                    if not fl[j * NX + ni] or not fl[nj * NX + i]: continue
                cost = step * RES * (b_penalty if li == 1 else 1.0)
                nidx = li * NC + nj * NX + ni
                if closed[nidx]: continue
                ng = gcur + cost
                if ng < gscore[nidx]:
                    gscore[nidx] = ng
                    parent[nidx] = idx
                    heapq.heappush(heap, (ng + h(ni, nj), ng, nidx))
            # via switch at same cell
            if via_layers[li][j * NX + i]:
                oli = 1 - li
                if free_layers[oli][j * NX + i] and via_layers[oli][j * NX + i]:
                    nidx = oli * NC + j * NX + i
                    if not closed[nidx]:
                        ng = gcur + via_cost
                        if ng < gscore[nidx]:
                            gscore[nidx] = ng
                            parent[nidx] = idx
                            heapq.heappush(heap, (ng + h(i, j), ng, nidx))
        if not found:
            return None, 'no path'
        # reconstruct
        path = []
        cur = goal_idx
        while cur != -1:
            li = 0 if cur < NC else 1
            rem = cur - li * NC
            j, i = divmod(rem, NX)
            path.append((li, i, j))
            cur = int(parent[cur])
        path.reverse()
        return {'path': path, 'start_cell': (sl, si, sj), 'goal_cell': (gl, gi, gj),
                'expansions': expansions, 'time': time.time() - t0}, None

    def simplify_cells(self, path, net, kind, width, start_xy, goal_xy, b_penalty=1.0):
        """Split by layer, collapse collinear runs, greedy grid line-of-sight, add exact endpoints."""
        freeF, freeB, _ = self.free_mask(net, kind, width)
        free_layers = (freeF, freeB)
        runs = []
        cur = [path[0]]
        for st in path[1:]:
            if st[0] == cur[-1][0]:
                cur.append(st)
            else:
                runs.append(cur); cur = [st]
        runs.append(cur)
        def line_ok(li, a, b):
            fl = free_layers[li]
            dx = b[0] - a[0]; dy = b[1] - a[1]
            L = math.hypot(dx, dy)
            n = max(1, int(L / 0.04))
            for k in range(n + 1):
                x = a[0] + dx * k / n; y = a[1] + dy * k / n
                i, j = cell_of(x, y)
                if not fl[j * NX + i]: return False
            return True
        items = []
        for ri, run in enumerate(runs):
            li = run[0][0]
            pts = [center_of(i, j) for (_, i, j) in run]
            # exact endpoints on first/last run
            if ri == 0:
                pts = [start_xy] + pts
            if ri == len(runs) - 1:
                pts = pts + [goal_xy]
            # collapse consecutive duplicates
            p2 = [pts[0]]
            for p in pts[1:]:
                if math.hypot(p[0] - p2[-1][0], p[1] - p2[-1][1]) > 1e-6:
                    p2.append(p)
            pts = p2
            if len(pts) < 2: continue
            # greedy LOS smoothing
            out = [pts[0]]
            k = 0
            while k < len(pts) - 1:
                # farthest visible point
                best = k + 1
                for m in range(len(pts) - 1, k, -1):
                    if line_ok(li, pts[k], pts[m]):
                        best = m; break
                if best == k + 1:
                    # ensure direct segment is at least grid-valid; if not, keep
                    pass
                out.append(pts[best])
                k = best
            # emit segments
            layer = 0 if li == 0 else B_LAYER
            for a, b in zip(out, out[1:]):
                if math.hypot(a[0] - b[0], a[1] - b[1]) < 1e-4: continue
                items.append({'type': 'track', 'net': net, 'layer': layer,
                              'width': round(width, 4),
                              'a': [round(a[0], 4), round(a[1], 4)],
                              'b': [round(b[0], 4), round(b[1], 4)]})
        # vias at layer transitions: 1.0/0.5 only for wide power tracks
        wide = width >= 1.99 and net in POWER_NETS
        via_size = 1.0 if wide else 0.6
        via_drill = 0.5 if wide else 0.3
        for r0, r1 in zip(runs, runs[1:]):
            li0, i0, j0 = r0[-1]
            li1, i1, j1 = r1[0]
            x, y = center_of(i0, j0)
            items.append({'type': 'via', 'net': net, 'size': via_size,
                          'drill': via_drill,
                          'p': [round(x, 4), round(y, 4)]})
        return items

    def route_pair(self, net, start_xy, goal_xy, kind='signal', width=0.25,
                   start_layers=(0,), goal_layers=(0,), via_cost=8.0,
                   time_limit=20.0, power_via=False, b_penalty=1.0):
        res, err = self.astar(net, start_xy, goal_xy, kind, width, start_layers,
                              goal_layers, via_cost, power_via, time_limit, b_penalty)
        if res is None:
            return None, err
        items = self.simplify_cells(res['path'], net, kind, width, start_xy, goal_xy, b_penalty)
        return items, None

    def commit_items(self, items):
        for it in items:
            if it['type'] == 'track':
                self.add_track_to_grids(it['net'], it['layer'], it['a'], it['b'], it['width'])
            elif it['type'] == 'via':
                self.add_via_to_grids(it['net'], it['p'], it['size'], it['drill'])


# ---------- free-space connectivity probe ----------
def free_components(router, net, kind, width):
    freeF, freeB, _ = router.free_mask(net, kind, width)
    # simple flood fill from a pad of the net using scipy-less BFS on downsampled grid?
    # use union-find over all free cells via numpy labeling is unavailable; do BFS from each pad
    return freeF, freeB


if __name__ == '__main__':
    # quick probe: connectivity of power pads in 2mm free space
    geo = sys.argv[1] if len(sys.argv) > 1 else 'work/geo_current.json'
    r = GridRouter(geo)
    print('grids built; nets', len(r.net_id))
    t = time.time()
    # report free component reachability for each 2mm pad pair via BFS from first pad cell
    from collections import deque
    def flood(free, start):
        seen = bytearray(NC)
        i, j = cell_of(*start)
        # find nearest free
        if not free[j * NX + i]:
            found = False
            for rr in range(1, 30):
                for dj in range(-rr, rr + 1):
                    for di in range(-rr, rr + 1):
                        ii, jj = i + di, j + dj
                        if 0 <= ii < NX and 0 <= jj < NY and free[jj * NX + ii]:
                            i, j = ii, jj; found = True; break
                    if found: break
                if found: break
        q = deque([j * NX + i]); seen[j * NX + i] = 1
        while q:
            idx = q.popleft()
            jj, ii = divmod(idx, NX)
            for di, dj in ((1,0),(-1,0),(0,1),(0,-1)):
                ni, nj = ii + di, jj + dj
                if 0 <= ni < NX and 0 <= nj < NY:
                    k = nj * NX + ni
                    if free[k] and not seen[k]:
                        seen[k] = 1; q.append(k)
        return seen
    for net in sorted(HIGH_CURRENT_NETS):
        if net not in r.net_id: continue
        pads = [p for p in r.pads if p['net'] == net]
        freeF, freeB, _ = r.free_mask(net, 'power', 2.0)
        seen = flood(freeF, (pads[0]['x'], pads[0]['y']))
        reach = []
        for p in pads:
            i, j = cell_of(p['x'], p['y'])
            reach.append((p['ref'] + '.' + p['pin'], bool(seen[j * NX + i])))
        print(net, 'pads reachable in 2.0mm F.Cu free space:', reach)
    print('probe seconds', round(time.time() - t, 1))
