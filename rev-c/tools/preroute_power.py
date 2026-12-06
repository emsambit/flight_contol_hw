"""Lay the Rev C high-current copper as locked tracks and via clusters before autorouting the rest.

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I rev-c/tools/preroute_power.py

All existing tracks and vias are removed first. Coordinates are board mm (origin top-left, 40 x 40 outline) and were
checked against the placed pads (tools/placement_plan.json): every clearance below is >= 0.12 mm copper, >= 0.2 mm hole.

- VBAT_IN (battery J3 -> Q1 source): J3.1 to a 4-via cluster beside H3, a 2.2 mm In3.Cu strip up the left edge and
  across under H1, and a 3-via cluster at Q1.3. About 38 mm; In4.Cu gets a parallel zone in import_route.py.
- VBAT (Q1 drain -> TPS63061 VIN and its input caps): short B.Cu paths through the C6/C5 (0.3 mm) and C5/U10 (0.36 mm) gaps.
- BB_L1 / BB_L2 (TPS63061 switch nodes -> L1) and +5V (U10 VOUT -> C7 -> C8): 0.6-0.7 mm B.Cu.
- SERVO_V (J17 servo supply -> J11..J14 pin 2 -> D6): 1.5 mm on F.Cu and B.Cu with two stitching vias.
The router must treat these as fixed: the DSN export marks locked copper as protected."""
import os
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "..", "kicad", "FC01-RevC.kicad_pcb")
MM = pcbnew.FromMM
F, B, IN3 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In3_Cu
b = None

def add_power(board):
    """Add the locked power copper to `board` (also called by import_route.py: Freerouting's .ses carries no fixed wires)."""
    global b
    b = board
    _lay()

def path(net, layer, w, pts):
    n = b.FindNet(net)
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
        t.SetWidth(MM(w)); t.SetLayer(layer); t.SetNet(n); t.SetLocked(True); b.Add(t)
def vias(net, pts, d=0.5, drill=0.25):
    n = b.FindNet(net)
    for x, y in pts:
        v = pcbnew.PCB_VIA(b); v.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); v.SetViaType(pcbnew.VIATYPE_THROUGH)
        v.SetLayerPair(F, B); v.SetWidth(MM(d)); v.SetDrill(MM(drill)); v.SetNet(n); v.SetLocked(True); b.Add(v)

def _lay():
    # ---- VBAT_IN
    J3V = [(7.3, 33.25), (8.1, 33.25), (7.3, 34.05), (8.1, 34.05)]
    Q1V = [(8.0, 7.7), (8.75, 7.6), (9.5, 7.6)]
    vias("VBAT_IN", J3V + Q1V)
    path("VBAT_IN", F, 1.5, [(10.05, 35.4), (10.05, 34.4), (7.7, 33.65)])
    path("VBAT_IN", IN3, 2.2, [(7.7, 33.65), (7.7, 32.3), (2.4, 32.3), (1.65, 31.55), (1.65, 8.75), (2.4, 8.0), (9.2, 8.0)])
    for x, y in Q1V: path("VBAT_IN", B, 0.6, [(9.36, 8.6), (x, y)])

    # ---- VBAT
    path("VBAT", B, 0.8, [(11.24, 9.55), (11.24, 10.55)])
    path("VBAT", B, 0.6, [(11.24, 10.55), (8.84, 10.55)])
    path("VBAT", B, 0.3, [(8.84, 10.55), (8.84, 13.65)])
    path("VBAT", B, 0.36, [(10.9, 10.55), (10.9, 13.9)])
    path("VBAT", B, 0.6, [(7.82, 13.65), (10.9, 13.65)])
    for y in (12.9, 13.4, 13.9): path("VBAT", B, 0.25, [(10.9, y), (11.6, y)])

    # ---- TPS63061 switch nodes and output
    path("BB_L1", B, 0.7, [(11.62, 14.6), (11.91, 17.8)])
    path("BB_L2", B, 0.7, [(14.57, 14.6), (14.29, 17.8)])
    path("+5V", B, 0.6, [(14.57, 13.65), (16.33, 13.65), (18.38, 13.65)])

    # ---- SERVO_V
    SV = [(31.6, 32.9), (32.3, 32.2)]
    vias("SERVO_V", SV, d=0.6, drill=0.3)
    path("SERVO_V", F, 1.5, [(29.3, 33.5), (31.0, 33.5), (33.79, 30.71), (33.79, 18.72)])
    path("SERVO_V", B, 1.5, [(33.79, 18.72), (33.79, 30.7)])
    path("SERVO_V", B, 1.0, [(33.79, 30.7), (32.3, 32.2), (31.6, 32.9), (31.7, 33.0), (31.7, 34.6), (30.4, 35.9)])

    # ---- U11 (CC2500) exposed pad: 5 GND vias into the planes (TI SWRS040C sec. 28), placed where no other net runs
    # on any layer below the pad. Filled and capped (POFV), so they do not wick solder from the pad.
    vias("GND", [(28.05, 6.85), (28.65, 6.85), (29.25, 6.85), (27.95, 8.65), (28.55, 8.75)], d=0.4, drill=0.2)
    # U10 (TPS63061) PGND: the pad sits under U1's pin-1 corner, so no via fits in it; the only free spots for extra
    # plane stitching are beside the pad and beside C8's ground.
    vias("GND", [(14.1, 11.9), (18.73, 11.0)], d=0.4, drill=0.2)



if __name__ == "__main__":
    import subprocess, sys
    if "--clean" in sys.argv:              # separate process: KiCad 10 SWIG breaks after Remove() in a session
        bb = pcbnew.LoadBoard(BOARD); gone = list(bb.GetTracks())
        for t in gone: bb.Remove(t)
        bb.Save(BOARD); raise SystemExit(0)
    subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--clean"], check=True)
    bd = pcbnew.LoadBoard(BOARD); add_power(bd); bd.Save(BOARD)
    print("pre-routed power copper saved")
