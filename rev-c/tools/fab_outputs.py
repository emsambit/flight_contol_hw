"""Build the FC-01 manufacturing release package into rev-c/fab/ and check it (WP09, Rev D).

  python rev-c/tools/fab_outputs.py [--expect-board-sha <LF sha256>]
  (any Python 3; it calls kicad-cli and KiCad's own python -I, KiCad 10.0.8)

The board and schematic are read only. Every output is made from a temporary copy of the board with all zones refilled
(the fills stored in the board file can be stale); DRC on that copy as plotted must be 0/0/0. Any failed check stops the script with a non-zero exit code.

Outputs (rev-c/fab/). File names keep the KiCad project name FC01-RevC; the revision is carried in the data (title block,
Gerber X2 TF.ProjectId, job file Revision, ORDER-NOTES.txt):
  gerbers/                  Gerber X2: 6 copper, masks, paste, silk, Edge.Cuts; Excellon drill (PTH/NPTH) + drill maps;
                            via filling and capping layers (IPC-4761 Type VII, all vias); job file; ORDER-NOTES.txt
  FC01-RevC-gerbers.zip     everything in gerbers/
  FC01-RevC-bom-jlc.csv     JLC BOM, default build STD (U8, C33 not fitted; D-10)
  FC01-RevC-cpl.csv         JLC CPL, STD build, both sides (Designator, Mid X, Mid Y, Layer, Rotation); KiCad rotations, no offsets
  FC01-RevC-MAG-bom-jlc.csv / FC01-RevC-MAG-cpl.csv   MAG build (STD + U8, C33, from design.json "variant")
  FC01-RevC-cpl-rotation-check.csv   per placed part: footprint, side, rotation, pin-1 pad position (for the assembler's viewer check)
  FC01-RevC-stackup.csv     stackup read from the board, compared with JLC06161H-3313
  via_in_pad.csv            one row per physical via that touches an SMD land, with every land it touches
  render/                   3D renders made from this board by kicad-cli pcb render, with PROVENANCE.txt
  MANIFEST.txt              SHA-256 of every output (raw, and with date/time lines removed), board/schematic hashes
"""
import os, re, subprocess, sys, csv, zipfile, shutil, json, hashlib, tempfile

REV = "D"                     # D-01: Rev D. The package fails if any revision field differs or reads "rev?"
BUILD = "STD"                 # D-10: default build STD (U8, C33 not fitted)
# JLC06161H-3313 as cited by WP06 (records/WP06/scripts/impedance.py: https://jlcpcb.com/impedance, accessed 2026-12-08)
JLC_STACK = [("copper", 0.035, None, None), ("prepreg", 0.0994, "3313", 4.1), ("copper", 0.0152, None, None),
             ("core", 0.55, None, 4.6), ("copper", 0.0152, None, None), ("prepreg", 0.1088, "2116", 4.16),
             ("copper", 0.0152, None, None), ("core", 0.55, None, 4.6), ("copper", 0.0152, None, None),
             ("prepreg", 0.0994, "3313", 4.1), ("copper", 0.035, None, None)]

HERE = os.path.dirname(os.path.abspath(__file__)); RC = os.path.normpath(os.path.join(HERE, ".."))
BIN = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "bin")
CLI = os.path.join(BIN, "kicad-cli.exe"); KPY = os.path.join(BIN, "python.exe")
NAME = "FC01-RevC"
PCB = os.path.join(RC, "kicad", NAME + ".kicad_pcb"); SCH = os.path.join(RC, "kicad", NAME + ".kicad_sch")
OUT = os.path.join(RC, "fab"); GB = os.path.join(OUT, "gerbers"); RD = os.path.join(OUT, "render")
P = lambda f: os.path.join(OUT, f)

def fail(msg): sys.exit("FAB CHECK FAILED: " + msg)
def run(*a, cwd=None): subprocess.run([CLI, *a], check=True, stdout=subprocess.DEVNULL, cwd=cwd)
def sha(path, lf=False):
    b = open(path, "rb").read()
    return hashlib.sha256(b.replace(b"\r\n", b"\n") if lf else b).hexdigest()
DATE_RE = re.compile(rb"CreationDate|^G04 Created by|^; DRILL file|^; #@! TF.CreationDate|\"CreationDate\"|^Date:|date \d{4}-", re.M)
def sha_nodate(path):           # same content hash for a re-run on another day: drop lines that carry the export date/time
    lines = open(path, "rb").read().replace(b"\r\n", b"\n").split(b"\n")
    return hashlib.sha256(b"\n".join(l for l in lines if not DATE_RE.search(l))).hexdigest()

BOARD_PY = r'''
import pcbnew, sys, csv, json
mode, src = sys.argv[1], sys.argv[2]
b = pcbnew.LoadBoard(src); mm = pcbnew.ToMM
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
if mode == "vip":
    smd = [p for p in b.GetPads() if p.GetDrillSize().x == 0]
    rows, bbox_rows, bbox_vias = [], 0, set()
    for v in vias:
        c = pcbnew.VECTOR2I(v.GetPosition()); hits = []; drill_in = False
        for p in smd:
            for L in (pcbnew.F_Cu, pcbnew.B_Cu):
                if not p.IsOnLayer(L): continue
                r = v.GetWidth(L) // 2; bb = p.GetBoundingBox()
                if bb.GetLeft() - r <= c.x <= bb.GetRight() + r and bb.GetTop() - r <= c.y <= bb.GetBottom() + r:
                    bbox_rows += 1; bbox_vias.add(v.m_Uuid.AsString())
                sh = p.GetEffectiveShape(L)
                if sh.Collide(c, r):
                    d = sh.Collide(c, v.GetDrillValue() // 2); drill_in |= d
                    hits.append(f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}@{b.GetLayerName(L)}{'' if d else '(annulus)'}")
        if hits:
            rows.append([f"{mm(c.x):.4f}", f"{mm(c.y):.4f}", f"{mm(v.GetWidth(pcbnew.F_Cu)):.2f}", f"{mm(v.GetDrillValue()):.2f}",
                         v.GetNetname(), "yes" if drill_in else "annulus only", len(hits), " ".join(sorted(hits))])
    rows.sort(key=lambda r: (r[7], float(r[0]), float(r[1])))
    with open(sys.argv[3], "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Via", "Via X (mm)", "Via Y (mm)", "Land (mm)", "Drill (mm)", "Net", "Drill inside a land", "Lands touched", "Pad@layer list"])
        for i, r in enumerate(rows, 1): w.writerow([f"V{i:03d}"] + r)
    sizes = {}
    for v in vias:
        k = f"{mm(v.GetWidth(pcbnew.F_Cu)):.2f}/{mm(v.GetDrillValue()):.2f}"; sizes[k] = sizes.get(k, 0) + 1
    through = all(v.GetViaType() == pcbnew.VIATYPE_THROUGH for v in vias)
    print(json.dumps({"vias": len(vias), "through_only": through, "sizes": sizes, "vip_holes": len(rows),
                      "vip_pad_contacts": sum(r[6] for r in rows), "bbox_method_rows": bbox_rows, "bbox_method_vias": len(bbox_vias),
                      "positions": sorted([round(mm(v.GetPosition().x), 4), round(mm(v.GetPosition().y), 4)] for v in vias)}))
elif mode == "refill":          # refill every zone, save to argv[3], report the change against the stored fills
    old = {}
    for i, z in enumerate(b.Zones()):
        for L in z.GetLayerSet().Seq():
            if z.HasFilledPolysForLayer(L): old[(i, L)] = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L))
    pcbnew.ZONE_FILLER(b).Fill(b.Zones()); xor = 0.0; changed = []
    for i, z in enumerate(b.Zones()):
        for L in z.GetLayerSet().Seq():
            n = pcbnew.SHAPE_POLY_SET(z.GetFilledPolysList(L)) if z.HasFilledPolysForLayer(L) else pcbnew.SHAPE_POLY_SET()
            o = old.get((i, L), pcbnew.SHAPE_POLY_SET()); a = pcbnew.SHAPE_POLY_SET(o); a.BooleanSubtract(n)
            c = pcbnew.SHAPE_POLY_SET(n); c.BooleanSubtract(o); d = (a.Area() + c.Area()) / 1e12; xor += d
            if d > 1e-6: changed.append(f"{z.GetNetname()}@{b.GetLayerName(L)}:{d:.4f}")
    pcbnew.SaveBoard(sys.argv[3], b); print(json.dumps({"xor_mm2": round(xor, 4), "changed": changed}))
elif mode == "pofv":           # resolve "from board" via protection into explicit per-via values on a temporary copy
    for v in vias:
        v.SetCappingMode(pcbnew.CAPPING_MODE_CAPPED); v.SetFillingMode(pcbnew.FILLING_MODE_FILLED)
    pcbnew.SaveBoard(sys.argv[3], b); print(len(vias))
elif mode == "parts":
    out = []
    for fp in b.GetFootprints():
        pads = list(fp.Pads()); p1 = [p for p in pads if p.GetNumber() in ("1", "A1")]
        rel = p1[0].GetFPRelativePosition() if p1 else None
        lands = [[p.GetNumber(), round(mm(p.GetSize(pcbnew.F_Cu).x), 4), round(mm(p.GetSize(pcbnew.F_Cu).y), 4),
                  round(mm(p.GetFPRelativePosition().x), 4), round(mm(p.GetFPRelativePosition().y), 4)] for p in pads]
        out.append({"ref": fp.GetReference(), "fpid": fp.GetFPIDAsString(), "side": "Bottom" if fp.IsFlipped() else "Top",
                    "rot": round(fp.GetOrientationDegrees(), 3), "x": round(mm(fp.GetPosition().x), 4), "y": round(mm(fp.GetPosition().y), 4),
                    "pads": len(pads), "pin1": None if rel is None else [round(mm(rel.x), 4), round(mm(rel.y), 4)],
                    "dnp": fp.IsDNP(), "smd_lands": lands if len(pads) <= 4 else None,
                    "ref_visible": fp.Reference().IsVisible()})
    json.dump(out, open(sys.argv[3], "w"), indent=0)
'''

def kpy(*args):
    r = subprocess.run([KPY, "-I", HELPER, *args], capture_output=True, text=True)
    if r.returncode: fail("KiCad python step %s: %s" % (args[0], r.stderr[-1500:]))
    return r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ""

expect = sys.argv[sys.argv.index("--expect-board-sha") + 1] if "--expect-board-sha" in sys.argv else None
board_lf, sch_lf = sha(PCB, True), sha(SCH, True)
if expect and board_lf != expect: fail(f"board LF sha256 {board_lf} != expected {expect}")
pcb_txt = open(PCB, encoding="utf-8").read(); sch_txt = open(SCH, encoding="utf-8").read()

# 1. revision fields in the design (FIX-015)
for what, txt in (("board", pcb_txt), ("schematic", sch_txt)):
    m = re.search(r'\(title_block.*?\(rev "([^"]*)"\)', txt, re.S)
    if not m or m.group(1) != REV: fail(f"{what} title block rev = {m.group(1) if m else None!r}, expected {REV!r}")
if f"FC-01 {REV} " not in pcb_txt: fail("board marking 'FC-01 %s YYYY-MM' not found in the board file" % REV)

# 2. stackup (FIX-007): board stack must equal JLC06161H-3313
stk = re.search(r"\(stackup(.*?)\(copper_finish", pcb_txt, re.S).group(1)
layers = []
for blk in re.findall(r'\(layer "([^"]+)"(.*?)\n\t\t\t\)', stk, re.S):
    t = re.search(r'\(type "([^"]+)"\)', blk[1]).group(1)
    if t not in ("copper", "prepreg", "core"): continue
    g = lambda k: (re.search(r"\(%s ([^)]+)\)" % k, blk[1]) or [None, None])[1]
    layers.append((blk[0], t, float(g("thickness")), (g("material") or "").strip('"') or None, float(g("epsilon_r")) if g("epsilon_r") else None))
if len(layers) != len(JLC_STACK): fail(f"stackup has {len(layers)} copper/dielectric layers, JLC06161H-3313 has {len(JLC_STACK)}")
with open(P(NAME + "-stackup.csv"), "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Layer", "Type", "Board thickness (mm)", "Board material", "Board er", "JLC06161H-3313 thickness (mm)", "JLC er", "Match"])
    for (n, t, th, mat, er), (jt, jth, jmat, jer) in zip(layers, JLC_STACK):
        ok = t == jt and abs(th - jth) < 1e-6 and (jer is None or er == jer) and (jmat is None or mat == jmat)
        w.writerow([n, t, th, mat or "", er or "", jth, jer or "", "yes" if ok else "NO"])
        if not ok: fail(f"stackup layer {n}: board {t} {th} {mat} {er} vs JLC06161H-3313 {jt} {jth} {jmat} {jer}")
    w.writerow(["total (copper + dielectric)", "", round(sum(l[2] for l in layers), 4), "", "", round(sum(s[1] for s in JLC_STACK), 4), "", ""])
for k in ("capping", "filling"):
    if f"({k} yes)" not in pcb_txt: fail(f"board setup ({k} yes) missing: POFV not set in the board")

# 2a. zone refill (WP09 w4 finding): the fills stored in the board file are not the fills DRC checks with --refill-zones.
#     Plot from a temporary copy with every zone refilled, and require DRC 0/0/0 on that copy as plotted (no refill).
HELPER = os.path.join(tempfile.mkdtemp(prefix="fc01fab_"), "board_helper.py"); open(HELPER, "w").write(BOARD_PY)
TMP = os.path.dirname(HELPER); os.makedirs(os.path.join(TMP, "f"))
for ext in (".kicad_pro", ".kicad_dru", ".kicad_sch"):
    if os.path.exists(os.path.join(RC, "kicad", NAME + ext)): shutil.copy(os.path.join(RC, "kicad", NAME + ext), os.path.join(TMP, "f"))
for t in ("fp-lib-table", "sym-lib-table"):    # same project libraries as the board (DRC library checks)
    open(os.path.join(TMP, "f", t), "w", encoding="utf-8").write(open(os.path.join(RC, "kicad", t), encoding="utf-8").read()
                                                                  .replace("${KIPRJMOD}/..", RC.replace(os.sep, "/")))
SRC = os.path.join(TMP, "f", NAME + ".kicad_pcb")
refill = json.loads(kpy("refill", PCB, SRC))
drc_json = os.path.join(TMP, "drc.json")
subprocess.run([CLI, "pcb", "drc", "--schematic-parity", "--severity-all", "--format", "json", "-o", drc_json, SRC], check=True, stdout=subprocess.DEVNULL)
drc = json.load(open(drc_json, encoding="utf-8"))
drc_counts = (len(drc["violations"]), len(drc["unconnected_items"]), len(drc["schematic_parity"]))
if drc_counts != (0, 0, 0): fail(f"DRC on the refilled board as plotted: violations/unconnected/parity = {drc_counts}")
src_lf = sha(SRC, True)

# 3. Gerbers, drill, job file
shutil.rmtree(GB, ignore_errors=True); os.makedirs(GB)
for f in os.listdir(OUT):
    if f.endswith(".csv") and f != NAME + "-stackup.csv" or f in ("MANIFEST.txt", NAME + "-gerbers.zip"): os.remove(P(f))
LAYERS = "F.Cu,In1.Cu,In2.Cu,In3.Cu,In4.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"
run("pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask", "--no-protel-ext", "-o", GB, SRC)
run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--generate-map", "--map-format", "gerberx2",
    "--excellon-units", "mm", "-o", GB + os.sep, SRC)
gbrs = sorted(f for f in os.listdir(GB) if f.endswith(".gbr"))
for f in gbrs:
    t = open(os.path.join(GB, f), encoding="ascii", errors="replace").read()
    m = re.search(r"%TF\.ProjectId,([^,]+),([^,]+),([^*]*)\*%", t)
    if "rev?" in t or not m or m.group(3) != REV: fail(f"{f}: TF.ProjectId revision {m.group(3) if m else None!r}, expected {REV!r}")
job = os.path.join(GB, NAME + "-job.gbrjob"); J = json.load(open(job, encoding="utf-8"))
if J["GeneralSpecs"]["ProjectId"].get("Revision") != REV: fail("job file Revision != " + REV)

# 3a. POFV layers: KiCad 10.0.8 writes the filling/capping drill layers only for vias with explicit per-via settings; the
#     board sets (capping yes) (filling yes) for the board and leaves each via "from board". A temporary copy with the
#     board value written into every via gives the same drill data plus the two layers; the board file is not changed.
os.makedirs(os.path.join(TMP, "k")); tpcb = os.path.join(TMP, "k", NAME + ".kicad_pcb")
nvia = int(kpy("pofv", SRC, tpcb))
run("pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm", "-o", os.path.join(TMP, "d") + os.sep, tpcb)
run("pcb", "export", "drill", "--format", "gerber", "--excellon-separate-th", "-o", os.path.join(TMP, "g") + os.sep, tpcb)
for f in (NAME + "-PTH.drl", NAME + "-NPTH.drl"):       # the copy must give identical drill data
    if sha_nodate(os.path.join(TMP, "d", f)) != sha_nodate(os.path.join(GB, f)): fail(f"{f} differs between the board and the POFV copy")
vip = json.loads(kpy("vip", SRC, P("via_in_pad.csv")))
if vip["vias"] != nvia or not vip["through_only"]: fail("via count / via type check")
board_xy = {(round(x, 3), round(-y, 3)) for x, y in vip["positions"]}
for kind in ("filling", "capping"):
    src = [f for f in os.listdir(os.path.join(TMP, "g")) if f"-{kind}-" in f]
    if len(src) != 1: fail(f"no {kind} layer from KiCad")
    t = open(os.path.join(TMP, "g", src[0]), encoding="ascii").read()
    xy = {(round(int(a) / 1e6, 3), round(int(b) / 1e6, 3)) for a, b in re.findall(r"^X(-?\d+)Y(-?\d+)D03\*", t, re.M)}
    n = len(re.findall(r"^X-?\d+Y-?\d+D03\*", t, re.M))
    if n != vip["vias"] or xy != board_xy: fail(f"{kind} layer has {n} flashes, board has {vip['vias']} vias, or positions differ")
    shutil.copy(os.path.join(TMP, "g", src[0]), os.path.join(GB, src[0]))
# 3b. job file: list the drill and via-protection files with the FileFunction their own headers carry
for f in sorted(os.listdir(GB)):
    if f.endswith(".drl") or "-filling-" in f or "-capping-" in f:
        t = open(os.path.join(GB, f), encoding="ascii").read()
        m = re.search(r"TF[.,]FileFunction,([^*\n]+)", t)
        J["FilesAttributes"].append({"Path": f, "FileFunction": m.group(1).strip(), "FilePolarity": "Positive"})
json.dump(J, open(job, "w", encoding="utf-8"), indent=2)
sizes = ", ".join(f"{n} x {k}" for k, n in sorted(vip["sizes"].items()))
open(os.path.join(GB, "ORDER-NOTES.txt"), "w", newline="\r\n").write(f"""FC-01 flight controller, revision {REV} (board marking "FC-01 {REV} 2026-12"). Board file {NAME}.kicad_pcb, LF SHA-256 {board_lf}
Plotted with all zones refilled (KiCad 10.0.8 zone filler); DRC on the plotted copy: 0 violations, 0 unconnected, 0 parity.
Layers 6, 40 x 40 mm, 1.6 mm, ENIG, outer 1 oz / inner 0.5 oz, impedance control ON.
Stackup: JLC06161H-3313 exactly (see {NAME}-stackup.csv and the job file MaterialStackup). Centre prepreg 2116 0.1088 mm.
VIAS: ALL {vip['vias']} vias are through vias ({sizes} mm land/drill) and ALL must be epoxy filled and capped
(IPC-4761 Type VII, JLC "Epoxy Filled & Capped" / POFV). {vip['vip_holes']} of them touch SMD lands (via_in_pad.csv).
Via filling and capping layers: {NAME}-filling-front-back.gbr and {NAME}-capping-front-back.gbr list every via.
Mounting holes: 4 x 3.2 mm NPTH. Do not add a panel, rails or fiducials without written agreement (FIX-034 open).
""")
with zipfile.ZipFile(P(NAME + "-gerbers.zip"), "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(os.listdir(GB)): z.write(os.path.join(GB, f), f)

# 4. BOM / CPL (STD), then MAG
run("sch", "export", "bom", "--fields", "Value,Reference,Footprint,MPN", "--labels", "Comment,Designator,Footprint,MPN",
    "--group-by", "Value,Footprint,MPN", "--ref-range-delimiter", "", "--exclude-dnp", "-o", P(NAME + "-bom-jlc.csv"), SCH)
LCSC = json.load(open(os.path.join(HERE, "jlc_lcsc.json"), encoding="utf-8"))["lcsc"]   # "" = JLC Global Sourcing / consignment
with open(P(NAME + "-bom-jlc.csv"), newline="", encoding="utf-8") as f: bom = list(csv.reader(f))
missing = sorted({r[3] for r in bom[1:] if r[3] not in LCSC})
if missing: fail("no LCSC entry in jlc_lcsc.json for: " + ", ".join(missing))
bom = [bom[0] + ["LCSC Part #"]] + [r + [LCSC[r[3]]] for r in bom[1:]]
refs = lambda rows: {d.strip() for r in rows[1:] for d in r[1].split(",") if d.strip()}
std_refs = refs(bom)
design = json.load(open(os.path.join(RC, "design.json"), encoding="utf-8"))
mag = {k: v for k, v in design.items() if v.get("variant") == "MAG"}
if std_refs & set(mag): fail("STD BOM contains MAG-only parts " + ", ".join(sorted(std_refs & set(mag))))
for r in ("C63", "C64"):
    row = [x for x in bom[1:] if r in x[1].split(",")]
    if not row or row[0][3] != "CL31A226KAHNNNE" or row[0][4] != "C12891": fail(f"{r} not CL31A226KAHNNNE / C12891 in the BOM")
with open(P(NAME + "-bom-jlc.csv"), "w", newline="", encoding="utf-8") as f: csv.writer(f, quoting=csv.QUOTE_ALL).writerows(bom)
magbom = [list(r) for r in bom]
for ref, v in sorted(mag.items()):
    if v["mpn"] not in LCSC: fail("no LCSC entry for MAG part " + v["mpn"])
    row = [r for r in magbom[1:] if (r[0], r[2], r[3]) == (v["value"], v["fp"], v["mpn"])]
    if row: row[0][1] += "," + ref
    else: magbom.append([v["value"], ref, v["fp"], v["mpn"], LCSC[v["mpn"]]])
with open(P(NAME + "-MAG-bom-jlc.csv"), "w", newline="", encoding="utf-8") as f: csv.writer(f, quoting=csv.QUOTE_ALL).writerows(magbom)

pos = os.path.join(TMP, "pos.csv")
run("pcb", "export", "pos", "--format", "csv", "--units", "mm", "--side", "both", "-o", pos, SRC)   # all parts; filtered by BOM below
with open(pos, newline="") as f: posrows = list(csv.DictReader(f))
parts = os.path.join(TMP, "parts.json"); kpy("parts", SRC, parts); parts = {p["ref"]: p for p in json.load(open(parts))}
for r in posrows:     # kicad-cli pos = board X, -board Y (no aux origin), footprint rotation, side: check every row
    p = parts[r["Ref"]]
    if abs(float(r["PosX"]) - p["x"]) > 1e-3 or abs(float(r["PosY"]) + p["y"]) > 1e-3 or (r["Side"] == "bottom") != (p["side"] == "Bottom") \
       or abs((float(r["Rot"]) - p["rot"] + 180) % 360 - 180) > 1e-3: fail(f"pos/board mismatch for {r['Ref']}")
for ref in sorted(set(mag) - {r["Ref"] for r in posrows}):   # MAG parts are DNP + excluded from the STD pos file: add from the board
    p = parts[ref]; posrows.append({"Ref": ref, "PosX": f"{p['x']:.6f}", "PosY": f"{-p['y']:.6f}",
                                    "Side": p["side"].lower(), "Rot": f"{p['rot'] % 360:.6f}"})
def cpl(name, placed):
    got = set()
    with open(P(name), "w", newline="") as g:
        w = csv.writer(g); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        for r in posrows:
            if r["Ref"] not in placed: continue        # mounting holes, test points, wire pads (J3, J5, J10, J15, J17, J18), DNP
            w.writerow([r["Ref"], r["PosX"] + "mm", r["PosY"] + "mm", "Top" if r["Side"] == "top" else "Bottom", r["Rot"]]); got.add(r["Ref"])
    if got != placed: fail(f"{name}: BOM parts without a placement: {sorted(placed - got)}")
    return got
cpl(NAME + "-cpl.csv", std_refs); cpl(NAME + "-MAG-cpl.csv", refs(magbom))
for r in ("C63", "C64"):
    if parts[r]["side"] != "Bottom": fail(f"{r} is not on B.Cu")
for r in mag:
    if not parts[r]["dnp"]: fail(f"{r} (MAG only) is not marked DNP on the board")
with open(P(NAME + "-cpl-rotation-check.csv"), "w", newline="") as g:
    w = csv.writer(g)
    w.writerow(["Designator", "Footprint", "Layer", "KiCad rotation (CPL)", "Pads", "Pin-1 pad offset X,Y in footprint (mm)",
                "Offset applied", "Assembler viewer check"])
    for ref in sorted(refs(magbom), key=lambda s: (re.sub(r"\d", "", s), int(re.sub(r"\D", "", s) or 0))):
        p = parts[ref]
        polar = p["pads"] > 2 or ref[0] in "DQUY" or ref.startswith(("LED", "BZ"))
        w.writerow([ref, p["fpid"], p["side"], round(p["rot"] % 360, 3), p["pads"], "" if p["pin1"] is None else f"{p['pin1'][0]},{p['pin1'][1]}",
                    0, "REQUIRED: pin 1 / polarity" if polar else "body outline"])
json.dump({r: parts[r] for r in ("C1", "C15", "C16", "C63", "C64", "J5", "J10", "J15", "J17", "U10")},
          open(P("_lands.json"), "w"), indent=1)          # read by the WP09 record, removed below after copying

# 5. renders from this board (FIX-015)
shutil.rmtree(RD, ignore_errors=True); os.makedirs(RD)
for name, extra in (("assembled-top.png", ["--side", "top"]), ("assembled-bottom.png", ["--side", "bottom"]),
                    ("assembled-iso.png", ["--side", "top", "--rotate", "-45,0,45", "--perspective"])):
    run("pcb", "render", "--width", "1600", "--height", "1600", "--quality", "basic", *extra, "-o", os.path.join(RD, name), SRC)
open(os.path.join(RD, "PROVENANCE.txt"), "w").write(
    f"Rendered by rev-c/tools/fab_outputs.py with kicad-cli 10.0.8 `pcb render --quality basic` from {NAME}.kicad_pcb, "
    f"LF SHA-256 {board_lf}, zones refilled (copy LF {src_lf}). STD build: DNP parts (U8, C33) are not drawn.\n")

# 6. manifest
shutil.rmtree(TMP, ignore_errors=True)
lands = P("_lands.json"); lands_copy = os.environ.get("FC01_LANDS_OUT")
if lands_copy: shutil.copy(lands, lands_copy)
os.remove(lands)
files = sorted(os.path.relpath(os.path.join(d, f), OUT).replace(os.sep, "/") for d, _, fs in os.walk(OUT) for f in fs)
with open(P("MANIFEST.txt"), "w", newline="\n") as m:
    m.write(f"FC-01 release package, revision {REV}, build {BUILD} (+ MAG files)\nkicad-cli {subprocess.run([CLI, 'version'], capture_output=True, text=True).stdout.strip()}\n"
            f"board {NAME}.kicad_pcb LF {board_lf} raw {sha(PCB)}\n"
            f"plotted copy (zones refilled) LF {src_lf}; refill change vs stored fills {refill['xor_mm2']} mm2 {refill['changed']}; "
            f"DRC on plotted copy (no refill) violations/unconnected/parity = {drc_counts}\nschematic {NAME}.kicad_sch LF {sch_lf}\n"
            f"vias {vip['vias']} ({sizes}); via-in-pad holes {vip['vip_holes']} touching {vip['vip_pad_contacts']} lands; "
            f"bounding-box method (WP06 S09): {vip['bbox_method_rows']} pad/via rows, {vip['bbox_method_vias']} vias\n"
            f"BOM lines STD {len(bom) - 1} ({len(std_refs)} parts), MAG {len(magbom) - 1} ({len(refs(magbom))} parts)\n\n"
            "sha256 raw | sha256 without date/time lines | file\n")
    for f in files: m.write(f"{sha(P(f))} {sha_nodate(P(f))} {f}\n")
print(json.dumps({k: vip[k] for k in vip if k != "positions"}))
print("STD parts", len(std_refs), "MAG parts", len(refs(magbom)), "board LF", board_lf, "plotted copy LF", src_lf, "refill", refill, "DRC", drc_counts)
print("wrote", OUT)
