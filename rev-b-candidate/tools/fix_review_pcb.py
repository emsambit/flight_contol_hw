"""Rev B design-review fixes, PCB side (run after fix_review_sch.py). Re-check with KiCad DRC + schematic parity."""
import os, sys, math
import pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from route_lite import Grid, MM, mm
HERE = os.path.dirname(os.path.abspath(__file__)); PCB = os.path.join(HERE, "..", "kicad", "FC01-RevA.kicad_pcb")
b = pcbnew.LoadBoard(PCB)
if b.FindFootprintByReference("D4"): sys.exit("already applied")
def net(name):
    n = b.FindNet(name)
    if n is None: n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
def pad(ref, num): return [p for p in b.FindFootprintByReference(ref).Pads() if p.GetNumber() == num][0]

# 1. values / MPN
for ref, val, mpn in (("L1", "3.9 uH", "XAL4020-392MEC"), ("R1", "Ferrite 120R@100MHz", "BLM18PG121SN1D")):
    f = b.FindFootprintByReference(ref); f.SetValue(val); f.SetField("MPN", mpn)

# 2. prune the U1 PC5 branch of BMP_CSB
pad("U1", "33").SetNet(net("unconnected-(U1-PC5-Pad33)"))
def ends(t): return [(mm(t.GetStart().x), mm(t.GetStart().y)), (mm(t.GetEnd().x), mm(t.GetEnd().y))]
removed = 0
while True:
    items = [t for t in b.GetTracks() if t.GetNetname() == "BMP_CSB"]
    pads = [p for f in b.GetFootprints() for p in f.Pads() if p.GetNetname() == "BMP_CSB"]
    dead = []
    for t in items:
        is_via = t.Type() == pcbnew.PCB_VIA_T
        pts = [(mm(t.GetPosition().x), mm(t.GetPosition().y))] if is_via else ends(t)
        for (x, y) in pts:
            hits = 0
            for o in items:
                if o is t: continue
                if o.Type() == pcbnew.PCB_VIA_T:
                    if math.hypot(mm(o.GetPosition().x) - x, mm(o.GetPosition().y) - y) < 0.05: hits += 1
                elif any(math.hypot(ex - x, ey - y) < 0.01 for ex, ey in ends(o)) and (is_via or o.GetLayer() == t.GetLayer()): hits += 1
            for p in pads:
                bb = p.GetBoundingBox()
                if mm(bb.GetLeft()) <= x <= mm(bb.GetRight()) and mm(bb.GetTop()) <= y <= mm(bb.GetBottom()): hits += 1
            if is_via and hits < 2 or not is_via and hits == 0: dead.append(t); break
    if not dead: break
    for t in dead: b.Delete(t); removed += 1
print("BMP_CSB: removed", removed, "dangling items")

# 3. ESP_EN / ESP_BOOT become global nets; connect U1 PA8 / PA10
for old, new in (("/ESP32-C3 local diagnostics/ESP_EN", "ESP_EN"), ("/ESP32-C3 local diagnostics/ESP_BOOT", "ESP_BOOT")):
    nn = net(new)
    for t in b.GetTracks():
        if t.GetNetname() == old: t.SetNet(nn)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname() == old: p.SetNet(nn)
pad("U1", "65").SetNet(net("ESP_EN")); pad("U1", "64").SetNet(net("ESP_BOOT"))   # PC8 / PC7
for src, n in ((("U1", "65"), "ESP_EN"), (("U1", "64"), "ESP_BOOT")):
    g = Grid(b); g.build(n, 0.2)
    p = pad(*src); x, y = mm(p.GetPosition().x), mm(p.GetPosition().y)
    goal = g.goal_cells(n)
    i, j = g.ij(x, y); k = int(0.6 / 0.05)            # the source pad itself is not a goal
    goal["F.Cu"][max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] = False
    path = g.route([("F.Cu", x, y)], goal)
    if path is None: sys.exit(f"no route for {n}")
    print(n, "routed:", g.commit(path, net(n), 0.2), "tracks/vias, cells", len(path))

# 4. D4 B5819WS (USB_VBUS -> VIN_5V): place by search, then route both pads
sympath = open(os.path.join(HERE, "d4_symbol.txt")).read().strip()
lib = os.path.join(HERE, "..", "libraries", "Diode_SMD.pretty")
g = Grid(b); g.build("", 0.4)   # all copper as obstacles for placement scoring
tgtA, tgtK = (19.65, 39.76), (27.23, 41.27)
best = None
courts = []
for f in b.GetFootprints():
    for lay in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        cy = f.GetCourtyard(lay)
        if cy.OutlineCount(): r = cy.BBox(); courts.append((lay, mm(r.GetLeft()), mm(r.GetTop()), mm(r.GetRight()), mm(r.GetBottom())))
for side in ("F", "B"):
    f = pcbnew.FootprintLoad(lib, "D_SOD-323"); b.Add(f)          # one probe footprint on the board (Flip needs a parent)
    if side == "B": f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    for rot in (0, 90, 180, 270):
        for xi in range(36, 58):
            for yi in range(72, 92):
                x, y = xi * 0.5, yi * 0.5
                f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); f.SetOrientationDegrees(rot)
                lay = pcbnew.F_CrtYd if side == "F" else pcbnew.B_CrtYd
                cr = f.GetCourtyard(lay).BBox(); L_, T_, R_, B_ = mm(cr.GetLeft()), mm(cr.GetTop()), mm(cr.GetRight()), mm(cr.GetBottom())
                if any(l == lay and L_ < r and R_ > l2 and T_ < bt and B_ > t for l, l2, t, r, bt in courts): continue
                ok = True; pp = {}
                for p in f.Pads():
                    bb = p.GetBoundingBox(); cx, cy_ = mm(bb.GetCenter().x), mm(bb.GetCenter().y)
                    hw, hh = mm(bb.GetWidth()) / 2, mm(bb.GetHeight()) / 2; pp[p.GetNumber()] = (cx, cy_)
                    ln = "F.Cu" if side == "F" else "B.Cu"
                    for jj in range(-2, 3):
                        for ii in range(-2, 3):
                            a, c_ = g.ij(cx + ii * hw / 2, cy_ + jj * hh / 2)
                            if not (0 <= a < g.nx and 0 <= c_ < g.ny) or not g.free[ln][c_, a]: ok = False
                if not ok: continue
                score = math.dist(pp["2"], tgtA) + math.dist(pp["1"], tgtK) + (0 if side == "F" else 1.0)
                if best is None or score < best[0]: best = (score, side, rot, x, y)
    b.Delete(f)
if best is None: sys.exit("no free spot for D4")
_, side, rot, x, y = best
d4 = pcbnew.FootprintLoad(lib, "D_SOD-323"); d4.SetFPIDAsString("Diode_SMD:D_SOD-323"); d4.SetReference("D4"); d4.SetValue("B5819WS")
d4.SetField("MPN", "B5819WS"); d4.SetPath(pcbnew.KIID_PATH(sympath)); d4.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); d4.SetOrientationDegrees(rot)
b.Add(d4)
if side == "B": d4.Flip(d4.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
for fld in d4.GetFields():   # SetField creates a visible silkscreen field: hide MPN on fab, keep the reference clear of SW2/J2
    if fld.GetName() == "MPN": fld.SetVisible(False); fld.SetLayer(pcbnew.F_Fab if side == "F" else pcbnew.B_Fab)
    if fld.GetName() == "Reference": fld.SetPosition(pcbnew.VECTOR2I(MM(x + 2.5), MM(y - 1.65)))
pad("D4", "1").SetNet(net("VIN_5V")); pad("D4", "2").SetNet(net("/USB_VBUS"))
print("D4 placed", side, rot, x, y)
ln = "F.Cu" if side == "F" else "B.Cu"
for num, n in (("2", "/USB_VBUS"), ("1", "VIN_5V")):
    g = Grid(b); g.build(n, 0.4)
    p = pad("D4", num); px, py = mm(p.GetPosition().x), mm(p.GetPosition().y)
    goal = g.goal_cells(n); i, j = g.ij(px, py); k = int(0.8 / 0.05)
    goal[ln][max(0, j - k):j + k + 1, max(0, i - k):i + k + 1] = False
    path = g.route([(ln, px, py)], goal, via_cost=2.0)
    if path is None: sys.exit(f"no route for D4 pad {num} ({n})")
    print("D4", n, "routed:", g.commit(path, net(n), 0.4), "tracks/vias")
b.Save(PCB); print("saved")
