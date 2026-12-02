"""Add the VIN_5V RC snubber (C32 22 uF 16 V 1206 + R33 0.47 ohm 1206) found by sim/power_path.
Step 1 (schematic, text edit of power.kicad_sch) and step 2 (PCB, pcbnew API) - run with KiCad's python:
  python tools/add_snubber.py
Schematic: C32 pin1 -> VIN_5V, C32 pin2 -> SNUB_MID <- R33 pin1, R33 pin2 -> GND, drawn in the sheet's existing style.
PCB: both parts on B.Cu under C12; C32 pad1 fed from the existing VIN_5V via at (38.8, 29.1); R33 to a new GND via."""
import os, re, sys, uuid
HERE = os.path.dirname(os.path.abspath(__file__)); KI = os.path.join(HERE, "..", "kicad")
SHEET = os.path.join(KI, "power.kicad_sch"); ROOT = os.path.join(KI, "FC01-RevA.kicad_sch"); PCB = os.path.join(KI, "FC01-RevA.kicad_pcb")
U = lambda: str(uuid.uuid4())

def block(txt, start):
    depth = 0; instr = False; i = start
    while True:
        c = txt[i]
        if instr:
            if c == "\\": i += 1
            elif c == '"': instr = False
        elif c == '"': instr = True
        elif c == "(": depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0: return txt[start:i + 1]
        i += 1

def lib_copy(src_txt, src, new):
    b = block(src_txt, src_txt.index('(symbol "FC01:%s"' % src))
    return b.replace('"FC01:%s"' % src, '"FC01:%s"' % new).replace('"%s_0_1"' % src, '"%s_0_1"' % new).replace('"%s_1_1"' % src, '"%s_1_1"' % new)

PARTS = [  # ref, lib source (sheet, symbol), value, footprint, MPN, y on sheet, pin1 net, pin2 net
    ("C32", "C12", "22 uF 16 V X5R", "Capacitor_SMD:C_1206_3216Metric", "GRM31CR61C226ME15L", 101.6, ("global", "VIN_5V"), ("local", "SNUB_MID")),
    ("R33", "R13", "0.47R 1% 0.25 W", "Resistor_SMD:R_1206_3216Metric", "RC1206FR-070R47L", 116.84, ("local", "SNUB_MID"), ("global", "GND")),
]

def schematic():
    s = open(SHEET, encoding="utf-8", newline="").read(); nl = "\r\n" if "\r\n" in s else "\n"
    if '"FC01:C32"' in s: print("schematic: snubber already present"); return read_uuids(s)
    root = open(ROOT, encoding="utf-8").read()
    libs = [lib_copy(s, "C12", "C32"), lib_copy(root, "R13", "R33")]
    ins = s.index('(symbol "FC01:C12"')
    s = s[:ins] + nl.join(libs) + nl + "    " + s[ins:]
    tmpl = block(s, s.index('(symbol (lib_id "FC01:C12")'))
    path = re.search(r'\(path "([^"]+)"', tmpl).group(1)
    out = []; ids = {}
    for ref, src, val, fp, mpn, y, n1, n2 in PARTS:
        b = tmpl.replace('"FC01:C12"', '"FC01:%s"' % ref).replace('(reference "C12")', '(reference "%s")' % ref)
        b = re.sub(r'\(uuid [0-9a-f-]+\)', lambda m: "(uuid %s)" % U(), b)   # fresh uuids for symbol and pins
        b = re.sub(r'(\(symbol \(lib_id "FC01:%s"\) \(at 132\.08 )40\.64' % ref, r"\g<1>%g" % y, b)
        sid = re.search(r'\(dnp no\) \(uuid ([0-9a-f-]+)\)', b).group(1); ids[ref] = (sid, path)
        b = b.replace('"Reference" "C12" (at 127 36.83', '"Reference" "%s" (at 127 %g' % (ref, y - 3.81))
        b = b.replace('"Value" "10 uF" (at 127 39.37', '"Value" "%s" (at 127 %g' % (val, y - 1.27))
        b = b.replace('"Capacitor_SMD:C_0805_2012Metric" (at 132.08 40.64', '"%s" (at 132.08 %g' % (fp, y))
        b = b.replace('(at 132.08 40.64 0) (effects (font (size 1 1)) (hide yes)))', '(at 132.08 %g 0) (effects (font (size 1 1)) (hide yes)))' % y)
        b = b.replace('(property "MPN" ""', '(property "MPN" "%s"' % mpn)
        bad = [k for k in ("40.64", '"C12"') if k in b]
        assert not bad, (bad, [b[max(0, b.find(k) - 60):b.find(k) + 20] for k in bad])
        out.append(b)
        for dy, (kind, name) in ((2.54, n1), (5.08, n2)):
            out.append('(wire (pts (xy 124.46 %g) (xy 114.3 %g)) (stroke (width 0) (type default)) (uuid %s))' % (y + dy, y + dy, U()))
            if kind == "global":
                out.append('    (global_label "%s" (shape passive) (at 114.3 %g 0) (effects (font (size .8 .8)) (justify right)) (uuid %s))' % (name, y + dy, U()))
            else:
                out.append('    (label "%s" (at 114.3 %g 0) (effects (font (size .8 .8)) (justify left bottom)) (uuid %s))' % (name, y + dy, U()))
    anchor = s.index('(symbol (lib_id "FC01:C12")')
    s = s[:anchor] + nl.join(out) + nl + s[anchor:]
    open(SHEET, "w", encoding="utf-8", newline="").write(s)
    print("schematic: added C32, R33 to power.kicad_sch")
    return ids

def read_uuids(s):
    ids = {}
    for ref in ("C32", "R33"):
        b = block(s, s.index('(symbol (lib_id "FC01:%s")' % ref))
        ids[ref] = (re.search(r'\(dnp no\) \(uuid ([0-9a-f-]+)\)', b).group(1), re.search(r'\(path "([^"]+)"', b).group(1))
    return ids

def pcb(ids):
    import pcbnew
    MM = pcbnew.FromMM; mm = pcbnew.ToMM; P = lambda x, y: pcbnew.VECTOR2I(MM(x), MM(y))
    b = pcbnew.LoadBoard(PCB)
    if b.FindFootprintByReference("C32"): print("pcb: snubber already present"); return
    libdir = os.path.join(HERE, "..", "libraries")
    V = b.FindNet("VIN_5V"); G = b.FindNet("GND")
    mid = pcbnew.NETINFO_ITEM(b, "/Bench power and regulation/SNUB_MID"); b.Add(mid)
    nets = {"C32": (V, mid), "R33": (mid, G)}
    place = {"C32": (36.0, 29.6, 0), "R33": (34.525, 33.12, 90)}   # R33 vertical under C32's mid pad (B.Cu)
    for ref, src, val, fp, mpn, y, n1, n2 in PARTS:
        lib, name = fp.split(":")
        f = pcbnew.FootprintLoad(os.path.join(libdir, lib + ".pretty"), name)
        f.SetReference(ref); f.SetValue(val); f.SetFPIDAsString(fp)
        sid, path = ids[ref]
        f.SetPath(pcbnew.KIID_PATH(path + "/" + sid))
        x, y0, rot = place[ref]
        f.SetPosition(P(x, y0)); f.SetOrientationDegrees(rot); b.Add(f)
        f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
        pp = {p.GetNumber(): p.GetPosition() for p in f.Pads()}
        if rot == 90 and pp["1"].y > pp["2"].y:            # want pad 1 (SNUB_MID) on top, next to C32
            f.SetOrientationDegrees(f.GetOrientationDegrees() + 180)
        for p in f.Pads(): p.SetNet(nets[ref][0] if p.GetNumber() == "1" else nets[ref][1])
        f.SetField("MPN", mpn)                             # matches the schematic symbol field (parity)
        print(ref, "on", f.GetLayerName(), {p.GetNumber(): (round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)) for p in f.Pads()})
    pad = lambda r, n: [p for p in b.FindFootprintByReference(r).Pads() if p.GetNumber() == n][0].GetPosition()
    def trk(a, c, w, n):
        t = pcbnew.PCB_TRACK(b); t.SetStart(a); t.SetEnd(c); t.SetWidth(MM(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(n); b.Add(t)
    trk(P(38.8, 29.1), pad("C32", "1"), 0.6, V)            # existing VIN_5V via -> C32 pad 1
    # silkscreen: references beside the parts (clear of pads and C6), MPN field hidden on B.Fab, back-side text mirrored
    for ref, (rx, ry) in {"C32": (38.9, 31.4), "R33": (37.3, 33.12)}.items():
        f = b.FindFootprintByReference(ref)
        f.Reference().SetPosition(P(rx, ry)); f.Reference().SetTextAngleDegrees(0)
        for fld in f.GetFields():
            if fld.GetName() == "MPN":
                fld.SetLayer(pcbnew.B_Fab); fld.SetVisible(False)
            if b.GetLayerName(fld.GetLayer()).startswith("B."): fld.SetMirrored(True)
    trk(pad("C32", "2"), pad("R33", "1"), 0.5, mid)        # C32 -> R33 (straight down)
    trk(pad("R33", "2"), P(34.8, 36.0), 0.5, G)            # R33 -> existing GND via (In1/In4 planes)
    b.Save(PCB); print("pcb: placed C32/R33 on B.Cu, saved")

if __name__ == "__main__":
    ids = schematic()
    pcb(ids)
