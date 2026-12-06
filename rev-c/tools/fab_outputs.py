"""Build the Rev C fabrication package into rev-c/fab/ and list every via that lands in an SMD pad.

  python rev-c/tools/fab_outputs.py            (any Python 3; it calls kicad-cli and KiCad's own python)

Outputs (rev-c/fab/):
  gerbers/      Gerber X2 for all 6 copper layers, masks, paste, silk, Edge.Cuts, plus Excellon drill (PTH/NPTH split) and job file
  FC01-RevC-gerbers.zip
  FC01-RevC-cpl.csv   pick-and-place, both sides, JLC column names (Designator, Mid X, Mid Y, Layer, Rotation)
  FC01-RevC-bom-jlc.csv  JLC BOM (Comment, Designator, Footprint, MPN, LCSC Part #)
  via_in_pad.csv      every via whose drill or annulus overlaps an SMD pad land (these must be POFV, IPC-4761 Type VII)
Rotations in the CPL are KiCad's; check them in the assembler's viewer before ordering."""
import os, subprocess, sys, csv, zipfile, shutil, json
HERE = os.path.dirname(os.path.abspath(__file__)); RC = os.path.normpath(os.path.join(HERE, ".."))
BIN = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "bin")
CLI = os.path.join(BIN, "kicad-cli.exe"); KPY = os.path.join(BIN, "python.exe")
PCB = os.path.join(RC, "kicad", "FC01-RevC.kicad_pcb"); SCH = os.path.join(RC, "kicad", "FC01-RevC.kicad_sch")
OUT = os.path.join(RC, "fab"); GB = os.path.join(OUT, "gerbers")
def run(*a): subprocess.run([CLI, *a], check=True, stdout=subprocess.DEVNULL)

shutil.rmtree(GB, ignore_errors=True); os.makedirs(GB)
LAYERS = "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
run("pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask", "--no-protel-ext", "-o", GB, PCB)
run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2",
    "--excellon-units", "mm", "-o", GB + os.sep, PCB)
with zipfile.ZipFile(os.path.join(OUT, "FC01-RevC-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(GB)): z.write(os.path.join(GB, f), f)

run("sch", "export", "bom", "--fields", "Value,Reference,Footprint,MPN", "--labels", "Comment,Designator,Footprint,MPN",
    "--group-by", "Value,Footprint,MPN", "--ref-range-delimiter", "", "--exclude-dnp", "-o", os.path.join(OUT, "FC01-RevC-bom-jlc.csv"), SCH)
# JLC matches parts by the "LCSC Part #" column; the MPN -> LCSC map is jlc_lcsc.json (empty = JLC Global Sourcing)
LCSC = json.load(open(os.path.join(HERE, "jlc_lcsc.json"), encoding="utf-8"))["lcsc"]
with open(os.path.join(OUT, "FC01-RevC-bom-jlc.csv"), newline="", encoding="utf-8") as f: bom = list(csv.reader(f))
missing = sorted({r[3] for r in bom[1:] if r[3] not in LCSC})
if missing: sys.exit("no LCSC entry in jlc_lcsc.json for: " + ", ".join(missing))
with open(os.path.join(OUT, "FC01-RevC-bom-jlc.csv"), "w", newline="", encoding="utf-8") as f:
    csv.writer(f, quoting=csv.QUOTE_ALL).writerows([bom[0] + ["LCSC Part #"]] + [r + [LCSC[r[3]]] for r in bom[1:]])
with open(os.path.join(OUT, "FC01-RevC-bom-jlc.csv"), newline="") as f:   # the CPL lists only parts the BOM places
    placed = {d.strip() for r in csv.DictReader(f) for d in r["Designator"].split(",")}
pos = os.path.join(OUT, "pos.csv")
run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "--exclude-dnp", "-o", pos, PCB)
with open(pos, newline="") as f, open(os.path.join(OUT, "FC01-RevC-cpl.csv"), "w", newline="") as g:
    w = csv.writer(g); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for r in csv.DictReader(f):
        if r["Ref"] not in placed: continue          # mounting holes, test points, bare wire/solder pads (J3, J5, J10, J15, J17)
        w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top" if r["Side"] == "top" else "Bottom", r["Rot"]])
os.remove(pos)

VIP = r'''
import pcbnew, sys, csv
b = pcbnew.LoadBoard(sys.argv[1]); mm = pcbnew.ToMM
rows = []
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
for p in b.GetPads():
    if p.GetDrillSize().x > 0: continue
    for v in vias:
        for L in (pcbnew.F_Cu, pcbnew.B_Cu):
            if not p.IsOnLayer(L): continue
            sh = p.GetEffectiveShape(L)
            if sh.Collide(pcbnew.VECTOR2I(v.GetPosition()), v.GetWidth(L) // 2):
                drill_in = sh.Collide(pcbnew.VECTOR2I(v.GetPosition()), v.GetDrillValue() // 2)
                rows.append([f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}", p.GetNetname(), b.GetLayerName(L),
                             f"{mm(v.GetPosition().x):.4f}", f"{mm(v.GetPosition().y):.4f}", f"{mm(v.GetDrillValue()):.3f}", "yes" if drill_in else "annulus only"])
rows.sort()
with open(sys.argv[2], "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Pad", "Net", "Layer", "Via X", "Via Y", "Drill", "Drill inside land"]); w.writerows(rows)
print(len(rows), "via/pad overlaps,", len({(r[3], r[4]) for r in rows}), "vias")
'''
tmp = os.path.join(OUT, "_vip.py"); open(tmp, "w").write(VIP)
r = subprocess.run([KPY, "-I", tmp, PCB, os.path.join(OUT, "via_in_pad.csv")], capture_output=True, text=True)
os.remove(tmp); print(r.stdout.strip() or r.stderr[-800:])
print("wrote", OUT)
