"""Export the Rev C board for Freerouting (step 2 of the flow in import_route.py).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I rev-c/tools/export_dsn.py out.dsn
  java25 -jar freerouting.jar -de out.dsn -do out.ses -mp 60 -mt 4 --gui.enabled=false   (Freerouting 2.6 needs Java 25)

- The F.Cu/B.Cu pours (GND, SERVO_V) are left out, so the router does not see them as obstacles; import_route.py refills them.
- In1.Cu (GND), In2.Cu (+3V3) and In4.Cu (GND) are typed "power": Freerouting connects plane nets to them with vias and routes
  no signals on them. Signals use F.Cu, In3.Cu and B.Cu.
- Locked copper from preroute_power.py is exported as fixed wiring.
- The routing outline is inset 0.5 mm, because Freerouting ignores the board's copper-to-edge clearance.
The board file itself is not changed."""
import sys
import pcbnew
import os
BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "FC01-RevC.kicad_pcb")
out = sys.argv[1]
b = pcbnew.LoadBoard(BOARD)
for z in [z for z in b.Zones()]:
    if z.GetLayer() in (pcbnew.F_Cu, pcbnew.B_Cu) or z.GetZoneName() == "VBAT_IN In4": b.Remove(z)
if not pcbnew.ExportSpecctraDSN(b, out): raise SystemExit("DSN export failed")
s = open(out).read()
for L in ("In1.Cu", "In2.Cu", "In4.Cu"):
    a = f"    (layer {L}\n      (type signal)"
    if s.count(a) != 1: raise SystemExit(f"unexpected DSN layer block for {L}")
    s = s.replace(a, f"    (layer {L}\n      (type power)")
# Freerouting does not apply KiCad's 0.5 mm copper-to-edge rule: give it an outline inset by 0.5 mm (no pad is closer).
edge = "(path pcb 0  40000 -40000  0 -40000  0 0  40000 0  40000 -40000)"
if s.count(edge) != 1: raise SystemExit("unexpected DSN boundary")
s = s.replace(edge, "(path pcb 0  39500 -39500  500 -39500  500 -500  39500 -500  39500 -39500)")
open(out, "w").write(s)
print("wrote", out)
