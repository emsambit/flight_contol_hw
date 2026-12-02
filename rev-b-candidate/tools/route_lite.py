"""Minimal clearance-aware grid router for small KiCad 10 edits (pcbnew API + numpy, no scipy).

Raster: 0.05 mm cells over the board outline. A cell is free for a new track on a layer when every foreign-net item on
that layer is at least (item half-width + clearance + track half-width) away; a via cell must satisfy the via radius
against foreign items on every copper layer (planes excluded: zone fills re-clear around new copper on refill).
A* over (layer, x, y) with 8-way moves on the signal layers and via moves where allowed. The result is always re-checked
with KiCad's own DRC; this router only proposes geometry."""
import heapq, math
import numpy as np
import pcbnew

RES = 0.05
MM = pcbnew.FromMM; mm = pcbnew.ToMM

class Grid:
    def __init__(self, board, route_layers=("F.Cu", "In2.Cu", "B.Cu"), clearance=0.2, margin=0.01, edge=0.5):
        self.b = board; self.clr = clearance; self.margin = margin
        bb = board.GetBoardEdgesBoundingBox()
        # grid snapped to round 0.05 mm coordinates so pad centre lines fall exactly on rows/columns
        self.x0, self.y0 = math.floor(mm(bb.GetLeft()) / RES) * RES, math.floor(mm(bb.GetTop()) / RES) * RES
        self.x1, self.y1 = mm(bb.GetRight()), mm(bb.GetBottom())
        self.nx = int((self.x1 - self.x0) / RES) + 1; self.ny = int((self.y1 - self.y0) / RES) + 1
        self.layers = list(route_layers); self.lid = {n: board.GetLayerID(n) for n in self.layers}
        self.copper = [board.GetLayerName(l) for l in range(pcbnew.PCB_LAYER_ID_COUNT) if pcbnew.IsCopperLayer(l) and board.IsLayerEnabled(l)]
        self.edge = edge
        self.items = self._collect()

    def _collect(self):
        """list of (net, layer-names set, shape) ; shape = ('seg', x0,y0,x1,y1,r) | ('box', cx,cy,hw,hh) | ('circ', cx,cy,r)"""
        out = []
        for t in self.b.GetTracks():
            if t.Type() == pcbnew.PCB_VIA_T:
                p = t.GetPosition(); out.append((t.GetNetname(), set(self.copper), ("circ", mm(p.x), mm(p.y), mm(t.GetWidth(pcbnew.F_Cu)) / 2)))
            else:
                s, e = t.GetStart(), t.GetEnd()
                out.append((t.GetNetname(), {t.GetLayerName()}, ("seg", mm(s.x), mm(s.y), mm(e.x), mm(e.y), mm(t.GetWidth()) / 2)))
        for f in self.b.GetFootprints():
            for p in f.Pads():
                bb = p.GetBoundingBox(); cx, cy = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
                hw, hh = mm(bb.GetWidth()) / 2, mm(bb.GetHeight()) / 2
                lays = {self.b.GetLayerName(l) for l in p.GetLayerSet().Seq() if pcbnew.IsCopperLayer(l)}
                if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: lays = set(self.copper); hw += 0.05; hh += 0.05
                out.append((p.GetNetname(), lays, ("box", cx, cy, hw, hh)))
        return out

    def _mask_item(self, mask, shape, infl):
        k = shape[0]
        if k == "seg": xa, ya, xb, yb, r = shape[1:]; lo_x, hi_x, lo_y, hi_y = min(xa, xb) - r, max(xa, xb) + r, min(ya, yb) - r, max(ya, yb) + r
        elif k == "box": cx, cy, hw, hh = shape[1:]; lo_x, hi_x, lo_y, hi_y = cx - hw, cx + hw, cy - hh, cy + hh
        else: cx, cy, r = shape[1:]; lo_x, hi_x, lo_y, hi_y = cx - r, cx + r, cy - r, cy + r
        i0 = max(0, int((lo_x - infl - self.x0) / RES) - 1); i1 = min(self.nx, int((hi_x + infl - self.x0) / RES) + 2)
        j0 = max(0, int((lo_y - infl - self.y0) / RES) - 1); j1 = min(self.ny, int((hi_y + infl - self.y0) / RES) + 2)
        if i0 >= i1 or j0 >= j1: return
        X = self.x0 + np.arange(i0, i1) * RES; Y = self.y0 + np.arange(j0, j1) * RES
        XX, YY = np.meshgrid(X, Y)
        if k == "seg":
            vx, vy = xb - xa, yb - ya; L2 = vx * vx + vy * vy
            u = np.zeros_like(XX) if L2 == 0 else np.clip(((XX - xa) * vx + (YY - ya) * vy) / L2, 0, 1)
            d = np.hypot(XX - (xa + u * vx), YY - (ya + u * vy)) - r
        elif k == "box":
            d = np.hypot(np.maximum(np.abs(XX - cx) - hw, 0), np.maximum(np.abs(YY - cy) - hh, 0))
        else:
            d = np.hypot(XX - cx, YY - cy) - r
        mask[j0:j1, i0:i1] |= d < infl

    def build(self, net, width, via_d=0.6, extra_free=()):
        """free[layer] (track centre allowed), viaok (via centre allowed) for a new item of `net`."""
        hw = width / 2; self.width = width; self.via_d = via_d
        self.free = {}
        for ln in self.layers:
            m = np.zeros((self.ny, self.nx), bool)
            for n, lays, sh in self.items:
                if n != net and ln in lays: self._mask_item(m, sh, hw + self.clr + self.margin)
            self.free[ln] = ~m
        v = np.zeros((self.ny, self.nx), bool)
        for n, lays, sh in self.items:
            if n != net: self._mask_item(v, sh, via_d / 2 + self.clr + self.margin)
        self.viaok = ~v
        # board edge keep-out
        e = int(math.ceil((self.edge + hw) / RES)); ev = int(math.ceil((self.edge + via_d / 2) / RES))
        for ln in self.layers:
            f = self.free[ln]; f[:e, :] = f[-e:, :] = False; f[:, :e] = f[:, -e:] = False
        self.viaok[:ev, :] = self.viaok[-ev:, :] = False; self.viaok[:, :ev] = self.viaok[:, -ev:] = False
        for ln, x, y, r in extra_free:   # e.g. the start pad itself
            self._carve(ln, x, y, r)

    def _carve(self, ln, x, y, r):
        i, j = self.ij(x, y); k = int(r / RES) + 1
        self.free[ln][max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] = True

    def ij(self, x, y): return int(round((x - self.x0) / RES)), int(round((y - self.y0) / RES))
    def xy(self, i, j): return self.x0 + i * RES, self.y0 + j * RES

    def goal_cells(self, net):
        g = {ln: np.zeros((self.ny, self.nx), bool) for ln in self.layers}
        for n, lays, sh in self.items:
            if n != net: continue
            for ln in self.layers:
                if ln not in lays: continue
                if sh[0] == "seg": s2 = ("seg",) + sh[1:5] + (0.0,); self._mask_item(g[ln], s2, 0.03)
                elif sh[0] == "box": cx, cy, hw, hh = sh[1:]; self._mask_item(g[ln], ("box", cx, cy, max(hw - 0.08, 0.01), max(hh - 0.08, 0.01)), 0.0)
                else: self._mask_item(g[ln], ("circ", sh[1], sh[2], max(sh[3] - 0.1, 0.02)), 0.0)
        return g

    def route(self, starts, goal, via_cost=3.0, max_expand=3_000_000, avoid_goal_layers=()):
        """starts: list of (layer, x, y); goal: dict layer -> bool mask. Returns list of (layer, i, j) or None."""
        L = {n: k for k, n in enumerate(self.layers)}
        goal_pts = [(L[ln], *np.argwhere(goal[ln])[:, ::-1].T) for ln in self.layers if goal[ln].any()]
        if not goal_pts: raise RuntimeError("no goal cells")
        gx = np.concatenate([p[1] for p in goal_pts]); gy = np.concatenate([p[2] for p in goal_pts])
        cx, cy = gx.mean(), gy.mean()
        def h(i, j): return math.hypot(i - cx, j - cy) * RES * 0.9
        openq = []; came = {}; cost = {}
        for ln, x, y in starts:
            i, j = self.ij(x, y); s = (L[ln], i, j); cost[s] = 0; heapq.heappush(openq, (h(i, j), 0, s)); came[s] = None
        moves = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.4142), (1, -1, 1.4142), (-1, 1, 1.4142), (-1, -1, 1.4142)]
        n = 0; layers = self.layers
        while openq:
            f, c, s = heapq.heappop(openq); n += 1
            if n > max_expand: return None
            if c > cost.get(s, 1e18): continue
            l, i, j = s
            if goal[layers[l]][j, i] and came[s] is not None:
                path = [];
                while s is not None: path.append(s); s = came[s]
                return path[::-1]
            for di, dj, w in moves:
                a, b_ = i + di, j + dj
                if 0 <= a < self.nx and 0 <= b_ < self.ny and (self.free[layers[l]][b_, a] or goal[layers[l]][b_, a]):
                    if di and dj and not (self.free[layers[l]][j, a] or self.free[layers[l]][b_, i]): continue
                    t = (l, a, b_); nc = c + w * RES
                    if nc < cost.get(t, 1e18): cost[t] = nc; came[t] = s; heapq.heappush(openq, (nc + h(a, b_), nc, t))
            if self.viaok[j, i]:
                for l2 in range(len(layers)):
                    if l2 != l and (self.free[layers[l2]][j, i] or goal[layers[l2]][j, i]):
                        t = (l2, i, j); nc = c + via_cost
                        if nc < cost.get(t, 1e18): cost[t] = nc; came[t] = s; heapq.heappush(openq, (nc + h(i, j), nc, t))
        return None

    def commit(self, path, net_item, width=None, via_d=0.6, drill=0.3):
        """turn a cell path into tracks/vias on the board; returns (n_tracks, n_vias)."""
        width = width or self.width; b = self.b; nt = nv = 0
        def add_track(ln, p0, p1):
            t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(p0[0]), MM(p0[1]))); t.SetEnd(pcbnew.VECTOR2I(MM(p1[0]), MM(p1[1])))
            t.SetWidth(MM(width)); t.SetLayer(b.GetLayerID(ln)); t.SetNet(net_item); b.Add(t)
        runs = [[path[0]]]
        for p in path[1:]:
            if p[0] == runs[-1][-1][0]: runs[-1].append(p)
            else: runs.append([p])
        for k, run in enumerate(runs):
            pts = [run[0]]
            for a, b_, c_ in zip(run, run[1:], run[2:]):
                if (b_[1] - a[1], b_[2] - a[2]) != (c_[1] - b_[1], c_[2] - b_[2]): pts.append(b_)
            if len(run) > 1: pts.append(run[-1])
            for p0, p1 in zip(pts, pts[1:]):
                add_track(self.layers[run[0][0]], self.xy(p0[1], p0[2]), self.xy(p1[1], p1[2])); nt += 1
            if k + 1 < len(runs):   # layer change -> via at the shared cell
                v = pcbnew.PCB_VIA(b); x, y = self.xy(run[-1][1], run[-1][2]); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
                v.SetViaType(pcbnew.VIATYPE_THROUGH); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(MM(via_d)); v.SetDrill(MM(drill))
                v.SetNet(net_item); b.Add(v); nv += 1
        return nt, nv