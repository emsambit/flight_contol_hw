"""Import a Freerouting session into the Rev C board, add the servo-power copper and refill the planes.

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I rev-c/tools/import_route.py route.ses

Routing flow (see ROUTING-STATUS.md):
  1. tools/place_parts.py + tools/placement_plan.json place the parts.
  1b. tools/preroute_power.py lays the high-current copper as locked tracks (exported to the router as fixed wires).
  2. Export a DSN without the F.Cu/B.Cu GND pours, with In1/In2/In4 typed "power" so Freerouting keeps signals off the
     planes, and route it with Freerouting 2.6 (Java 25).
  3. This script imports the .ses, adds the SERVO_V copper (F.Cu and B.Cu) and the VBAT_IN In4.Cu strip above the GND
     pours, re-locks the power copper and refills every zone.
  4. Check with `kicad-cli pcb drc --schematic-parity --refill-zones`."""
import os, sys
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "..", "kicad", "FC01-RevC.kicad_pcb")
MM = pcbnew.FromMM

# KiCad 10's SWIG wrappers stop working after a Remove() in a session, so the clean-up runs in its own process and
# removes everything only after collecting it.
if sys.argv[1] == "--clean":
    b = pcbnew.LoadBoard(BOARD)
    gone = list(b.GetTracks()) + [z for z in b.Zones() if z.GetZoneName() in ("SERVO_V copper", "VBAT_IN In4")]
    for x in gone: b.Remove(x)
    b.Save(BOARD); raise SystemExit(0)
import subprocess
subprocess.run([sys.executable, "-I", os.path.abspath(__file__), "--clean"], check=True)
b = pcbnew.LoadBoard(BOARD)
if not pcbnew.ImportSpecctraSES(b, sys.argv[1]): raise SystemExit("SES import failed")
sys.path.insert(0, HERE)
from preroute_power import add_power
add_power(b)                                       # the .ses has no fixed wiring: re-lay the locked power copper

# SERVO_V: J17.1 (servo BEC input) -> servo header pin-2 column (x 33.79) J14..J11, plus C15/C16/D6.
# One polygon per outer layer; it keeps clearance from other nets' copper when filled.
SERVO = [(32.95, 14.3), (34.70, 14.3), (34.70, 30.55), (33.60, 31.65), (30.70, 34.55), (27.75, 34.55),
         (27.75, 32.35), (30.55, 32.35), (32.95, 29.95)]
net = b.FindNet("SERVO_V")
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(net); z.SetZoneName("SERVO_V copper")
    ol = z.Outline(); ol.NewOutline()                 # build in place: SetOutline() with a Python-owned set crashes
    for x, y in SERVO: ol.Append(MM(x), MM(y))
    z.SetAssignedPriority(10); z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.2))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL)
    b.Add(z)
# VBAT_IN: a 2.2 mm In4.Cu strip under the In3.Cu strip from preroute_power.py, above the In4 GND plane. Together they
# halve the battery-feed resistance. It only meets the VBAT_IN via clusters at J3 and Q1.
STRIP = [(7.7, 33.65), (7.7, 32.3), (2.4, 32.3), (1.65, 31.55), (1.65, 8.75), (2.4, 8.0), (9.2, 8.0)]
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.In4_Cu); z.SetNet(b.FindNet("VBAT_IN")); z.SetZoneName("VBAT_IN In4")
ol = z.Outline()
for (x0, y0), (x1, y1) in zip(STRIP, STRIP[1:]):
    t = pcbnew.PCB_TRACK(b); t.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); t.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1)))
    t.SetWidth(MM(2.2)); t.SetLayer(pcbnew.In4_Cu)
    t.TransformShapeToPolygon(ol, pcbnew.In4_Cu, 0, MM(0.005), pcbnew.ERROR_INSIDE)
ol.Simplify()
z.SetAssignedPriority(10); z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.2))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); b.Add(z)
for t in b.GetTracks():                          # Freerouting necks down to 0.06-0.075 mm at some pads: JLC 6-layer minimum
    if t.Type() != pcbnew.PCB_VIA_T and t.GetWidth() < MM(0.1): t.SetWidth(MM(0.1))   # is 0.09, the board rule 0.1
for t in b.GetTracks():                          # keep the hand-laid power copper locked
    if t.GetNetname() in ("VBAT_IN", "VBAT", "SERVO_V", "BB_L1", "BB_L2") and (t.Type() == pcbnew.PCB_VIA_T or t.GetWidth() >= MM(0.3)):
        t.SetLocked(True)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
b.Save(BOARD)
n = [t for t in b.GetTracks()]
print("tracks", sum(1 for t in n if t.Type() != pcbnew.PCB_VIA_T), "vias", sum(1 for t in n if t.Type() == pcbnew.PCB_VIA_T))
