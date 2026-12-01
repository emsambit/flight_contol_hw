"""Fix the 6 DRC errors Rev B introduced (KiCad 10 pcbnew API). Run with KiCad's python:
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" tools/fix_drc_revb.py kicad/FC01-RevA.kicad_pcb
1. R20 courtyard overlapped U10: move R20 0.6 mm down (y 12.95 -> 13.55), re-route its VDD_3V3 and GPIO8 strap stubs.
2. R19 courtyard overlapped U10 and there is no free spot on F.Cu (3V3 trunk at x=33, C26 below the module):
   flip R19 to B.Cu in place, connect each pad to the existing F.Cu nets with one 0.6/0.3 mm via.
3. Four 0.1964-0.1989 mm clearances (rule 0.200 mm): move one GND via 15 um, narrow three short VDD_3V3 segments by 0.02 mm.
Idempotent checks: aborts if the board does not look like the unfixed Rev B."""
import sys, pcbnew
path = sys.argv[1]
b = pcbnew.LoadBoard(path)
MM = pcbnew.FromMM; mm = pcbnew.ToMM
def P(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
def near(v, x, y, tol=0.002): return abs(mm(v.x) - x) < tol and abs(mm(v.y) - y) < tol
def net(name):
    n = b.FindNet(name)
    if n is None: sys.exit(f"net {name} not found")
    return n
def find_track(x0, y0, x1, y1, layer=pcbnew.F_Cu):
    for t in b.GetTracks():
        if t.Type() == pcbnew.PCB_TRACE_T and t.GetLayer() == layer and (
                (near(t.GetStart(), x0, y0) and near(t.GetEnd(), x1, y1)) or (near(t.GetStart(), x1, y1) and near(t.GetEnd(), x0, y0))):
            return t
    sys.exit(f"track ({x0},{y0})->({x1},{y1}) not found - board already fixed or changed?")
def add_track(x0, y0, x1, y1, w, n, layer=pcbnew.F_Cu):
    t = pcbnew.PCB_TRACK(b); t.SetStart(P(x0, y0)); t.SetEnd(P(x1, y1)); t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(n); b.Add(t)
def add_via(x, y, n, dia=0.6, drill=0.3):
    v = pcbnew.PCB_VIA(b); v.SetPosition(P(x, y)); v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetWidth(MM(dia)); v.SetDrill(MM(drill)); v.SetNet(n); b.Add(v)

V33 = net("VDD_3V3")
GPIO2 = net("/ESP32-C3 local diagnostics/ESP_GPIO2_STRAP")
GPIO8 = net("/ESP32-C3 local diagnostics/ESP_GPIO8_STRAP")

# ---- 1. R20 down 0.6 mm
r20 = b.FindFootprintByReference("R20")
if not near(r20.GetPosition(), 43.4, 12.95): sys.exit("R20 not at its Rev B position")
r20.SetPosition(P(43.4, 13.55))
for seg in ((42.575, 12.95, 42.6, 13.0), (42.6, 13.0, 43.8, 14.2), (43.8, 14.2, 43.8, 15.0)):
    b.Delete(find_track(*seg))
add_track(42.575, 13.55, 43.8, 14.775, 0.3, V33)      # 45 deg, clears R20 pad 2 by ~0.4 mm
add_track(43.8, 14.775, 43.8, 15.0, 0.3, V33)         # into R18 pad 1 (VDD_3V3), as before
b.Delete(find_track(44.225, 12.95, 44.2, 12.8))
add_track(44.225, 13.55, 44.2, 12.8, 0.2, GPIO8)      # strap stub to U10 pad 22 (existing 44.2,12.8 -> 44.2,11.8 kept)

# ---- 2. R19 to the bottom side
r19 = b.FindFootprintByReference("R19")
if not near(r19.GetPosition(), 33.975, 6.93) or r19.GetLayer() != pcbnew.F_Cu: sys.exit("R19 not at its Rev B position")
r19.Flip(r19.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
pads = {p.GetNumber(): p.GetPosition() for p in r19.Pads()}
print("R19 now on", r19.GetLayerName(), {k: (round(mm(v.x), 3), round(mm(v.y), 3)) for k, v in pads.items()})
b.Delete(find_track(33.975, 7.76, 33.0, 7.76))        # old F.Cu VDD stub to the F-side pad 1
add_via(33.975, 8.75, V33); add_track(33.975, 8.75, 33.0, 8.75, 0.3, V33)                 # F.Cu to 3V3 trunk
add_track(33.975, 8.75, mm(pads["1"].x), mm(pads["1"].y), 0.3, V33, pcbnew.B_Cu)          # B.Cu to pad 1
add_via(33.975, 5.35, GPIO2); add_track(33.975, 5.35, 33.975, 6.1, 0.2, GPIO2)            # F.Cu to existing strap trace (via clears 3V3 at y=4.5)
add_track(33.975, 5.35, mm(pads["2"].x), mm(pads["2"].y), 0.2, GPIO2, pcbnew.B_Cu)         # B.Cu to pad 2

# ---- 3. clearance shortfalls
via = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and near(t.GetPosition(), 26.0, 33.0)]
if len(via) != 1: sys.exit("GND via at (26,33) not found")
via[0].SetPosition(P(26.015, 33.0))
find_track(25.9, 32.9, 26.0, 33.0).SetEnd(P(26.015, 33.0)) if near(find_track(25.9, 32.9, 26.0, 33.0).GetEnd(), 26.0, 33.0) \
    else find_track(25.9, 32.9, 26.0, 33.0).SetStart(P(26.015, 33.0))
for (x0, y0, x1, y1), w in (((4.0989, 7.75, 4.0989, 8.7853), 0.23),      # vs C21 pad 2 (GND)
                             ((5.5233, 31.5, 5.5233, 31.3108), 0.48),     # vs U9 pad 2 (I2C_SCL)
                             ((36.428, 18.7866, 36.428, 22.45), 0.28)):   # vs C29 pad 1 (BUCK_BST)
    find_track(x0, y0, x1, y1).SetWidth(MM(w))

b.Save(path)
print("saved", path)
