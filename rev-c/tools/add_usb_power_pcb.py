"""Apply the 2026-12-05 USB-power schematic change to the routed Rev C board, like Tools > Update PCB from Schematic,
without disturbing the rest of the layout.

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I rev-c/tools/add_usb_power_pcb.py

- U3.2, U3.3 and C12.1 move from +5V to REG3V3_IN.
- The +5V stub copper that served only those pads is re-netted to REG3V3_IN. Stub pieces that touch remaining +5V copper
  are deleted, so no short is left. The script stops if any other +5V pad would lose its connection.
- D2 (USB_VBUS -> REG3V3_IN) and D8 (+5V -> REG3V3_IN), SOD-323, are placed at the nearest clear spot to U3 on its side,
  linked to their schematic symbols. Their connections are left as ratsnest for the interactive router.
- Zones are refilled and the board is saved in place."""
import os, sys, math, collections
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_revc import U, ROOT, LIBDIR   # deterministic schematic UUIDs

BOARD = os.path.join(HERE, "..", "kicad", "FC01-RevC.kicad_pcb")
b = pcbnew.LoadBoard(BOARD)
MM = pcbnew.FromMM; mm = pcbnew.ToMM
CU = list(b.GetEnabledLayers().CuStack())
if b.FindFootprintByReference("D2") or b.FindFootprintByReference("D8"):
    raise SystemExit("D2/D8 already on the board - nothing to do")

def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
REG = net("REG3V3_IN"); P5 = b.FindNet("+5V")

def pname(p): return f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"
def layers(i): return {L for L in CU if i.IsOnLayer(L)}
def points(i):
    if isinstance(i, pcbnew.PAD) or i.Type() == pcbnew.PCB_VIA_T: return [i.GetPosition()]
    return [i.GetStart(), i.GetEnd()]
def touches(a, c):
    if not layers(a) & layers(c): return False
    return any(c.HitTest(p, 1000) for p in points(a)) or any(a.HitTest(p, 1000) for p in points(c))

def p5_items():
    return [t for t in b.GetTracks() if t.GetNetCode() == P5.GetNetCode()] + [p for p in b.GetPads() if p.GetNetCode() == P5.GetNetCode()]

# ---- 1. find the stub copper of the pads that move
moving = [p for p in b.GetPads() if pname(p) in ("U3.2", "U3.3", "C12.1")]
assert len(moving) == 3, [pname(p) for p in moving]
items = p5_items()
stub = set(); frontier = list(moving)
while frontier:                      # tracks reachable from the moving pads without passing a via or another pad
    x = frontier.pop()
    for t in items:
        if id(t) in stub or isinstance(t, pcbnew.PAD) or t.Type() == pcbnew.PCB_VIA_T: continue
        if touches(x, t):
            stub.add(id(t)); frontier.append(t)
stub_items = [t for t in items if id(t) in stub]
others = [t for t in items if id(t) not in stub and t not in moving]
delete = [t for t in stub_items if any(touches(t, o) for o in others)]
renet = [t for t in stub_items if t not in delete]

# ---- 2. check the remaining +5V copper stays one connected piece
keep = [t for t in others]
adj = collections.defaultdict(set)
for i, a in enumerate(keep):
    for j in range(i + 1, len(keep)):
        if touches(a, keep[j]): adj[i].add(j); adj[j].add(i)
seen = set(); st = [0]
while st:
    k = st.pop()
    if k in seen: continue
    seen.add(k); st += list(adj[k])
lost = [pname(keep[k]) for k in range(len(keep)) if k not in seen and isinstance(keep[k], pcbnew.PAD)]
if lost: raise SystemExit(f"+5V would lose {lost}; edit the layout by hand instead")

for p in moving: p.SetNet(REG)
for t in renet: t.SetNet(REG)
for t in delete: b.Remove(t)
# re-netted stub ends that now sit within clearance of a +5V via are dead ends: drop them, repeat until none
vias5 = [v for v in b.GetTracks() if v.Type() == pcbnew.PCB_VIA_T and v.GetNetCode() == P5.GetNetCode()]
while True:
    near = [t for t in renet if t in list(b.GetTracks()) and any(
        min(math.dist((mm(q.x), mm(q.y)), (mm(v.GetPosition().x), mm(v.GetPosition().y))) for q in points(t))
        < mm(v.GetWidth(pcbnew.F_Cu)) / 2 + mm(t.GetWidth()) / 2 + 0.15 for v in vias5)]
    if not near: break
    for t in near: b.Remove(t); renet.remove(t); delete.append(t)
print(f"moved pads {[pname(p) for p in moving]}; re-netted {len(renet)} stub tracks; deleted {len(delete)} links to +5V")

# ---- 3. place D2 / D8 at the nearest clear spot to their feed point, on either side
outline = b.GetBoardEdgesBoundingBox()
holes = []                                        # drilled pads block both sides
for p in b.GetPads():
    if p.GetDrillSize().x > 0:
        hb = p.GetBoundingBox(); hb.Inflate(MM(0.25)); holes.append(hb)
def crt(f):
    s = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    return s.BBox() if s.OutlineCount() else f.GetBoundingBox(False)

def search(fp, side_b, target, taken):
    cu_layer = pcbnew.B_Cu if side_b else pcbnew.F_Cu
    others_fp = [f for f in b.GetFootprints() if f.IsFlipped() == side_b and f is not fp]
    blocks = [crt(o) for o in others_fp + [t for t in taken if t.IsFlipped() == side_b]]
    copper = [t for t in b.GetTracks() if t.IsOnLayer(cu_layer)] +              [p for p in b.GetPads() if p.IsOnLayer(cu_layer) and p.GetParentFootprint() is not fp]
    if fp.IsFlipped() != side_b: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    for r in range(0, 120):                       # spiral, 0.25 mm steps, up to 30 mm away
        for k in range(max(1, 8 * r)):
            a = 2 * math.pi * k / max(1, 8 * r); x = target[0] + 0.25 * r * math.cos(a); y = target[1] + 0.25 * r * math.sin(a)
            for rot in (0, 90, 180, 270):
                fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); fp.SetOrientationDegrees(rot)
                bb = crt(fp)
                if not (outline.GetLeft() + MM(0.8) < bb.GetLeft() and bb.GetRight() < outline.GetRight() - MM(0.8)
                        and outline.GetTop() + MM(0.8) < bb.GetTop() and bb.GetBottom() < outline.GetBottom() - MM(0.8)): continue
                if any(bb.Intersects(c) for c in blocks) or any(bb.Intersects(h) for h in holes): continue
                ok = True
                for pad in fp.Pads():
                    pb = pad.GetBoundingBox(); pb.Inflate(MM(0.15))
                    if any(c.GetBoundingBox().Intersects(pb) and c.GetNetCode() != pad.GetNetCode() for c in copper):
                        ok = False; break
                if ok: return (x, y, rot)
    return None

def place(ref, pins, target, taken):
    fp = pcbnew.FootprintLoad(os.path.join(LIBDIR, "Diode_SMD.pretty"), "D_SOD-323")
    fp.SetFPIDAsString("Diode_SMD:D_SOD-323"); fp.SetReference(ref); fp.SetValue("B5819WS"); fp.SetField("MPN", "B5819WS")
    for fld in fp.GetFields():
        if fld.GetName() == "MPN": fld.SetVisible(False)   # KiCad 10 creates a new field visible on the silkscreen
    fp.SetPath(pcbnew.KIID_PATH(f"/{ROOT}/{U(ref, 'sym')}"))
    b.Add(fp)                                     # Flip needs the board
    for pad in fp.Pads(): pad.SetNet(net(pins[pad.GetNumber()]))
    found = [(side, search(fp, side, target, taken)) for side in (True, False)]
    found = [(side, f) for side, f in found if f]
    if not found: raise SystemExit(f"no clear spot for {ref}")
    side, (x, y, rot) = min(found, key=lambda sf: math.dist(sf[1][:2], target))
    if fp.IsFlipped() != side: fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); fp.SetOrientationDegrees(rot)
    print(f"{ref} placed at ({x:.2f}, {y:.2f}) rot {rot} on {'B' if side else 'F'}.Cu, "
          f"{math.dist((x, y), target):.1f} mm from target {target}")
    return fp

d8 = place("D8", {"1": "REG3V3_IN", "2": "+5V"}, (23.89, 12.24), [])        # the +5V via that used to feed U3
d2 = place("D2", {"1": "REG3V3_IN", "2": "USB_VBUS"}, (24.44, 9.95), [d8])  # nearest USB_VBUS copper to U3

# ---- 4. refill zones and save
filler = pcbnew.ZONE_FILLER(b); filler.Fill(b.Zones())
b.Save(BOARD)
print("saved", os.path.normpath(BOARD))
