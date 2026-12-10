r"""Update the routed Rev C board from the schematic, like Tools > Update PCB from Schematic, without touching placement or copper
of parts that did not change.

  kicad-cli sch export netlist --format kicadsexpr -o fc.net rev-c/kicad/FC01-RevC.kicad_sch
  "%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" -I rev-c/tools/sync_pcb_from_netlist.py fc.net [--stage X Y]

- New parts are loaded from rev-c/libraries and staged in a row right of the board (default x = 50 mm) for placement.
- A part whose footprint changed is swapped in place (same position, side and rotation).
- Value, MPN and the other symbol fields (Manufacturer, Variant, ...) follow the schematic, and so do the DNP and
  exclude-from-BOM attributes (a DNP part is also excluded from the position files). Every pad gets its schematic net (unconnected pins get KiCad's
  "unconnected-(REF-PIN-PadN)" net, as the GUI does).
- Parts no longer in the schematic are removed (mounting holes, which have no symbol, are kept).
- Copper is not edited: re-route afterwards and check with `kicad-cli pcb drc --schematic-parity`."""
import os, sys, re
import pcbnew
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from gen_revc import U, ROOT, LIBDIR
BOARD = os.path.join(HERE, "..", "kicad", "FC01-RevC.kicad_pcb")

def sexp(t):
    tok = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', t); st = [[]]
    for x in tok:
        if x == "(": st.append([])
        elif x == ")": v = st.pop(); st[-1].append(v)
        else: st[-1].append(x[1:-1].replace('\\"', '"').replace("\\\\", "\\") if x.startswith('"') else x)
    return st[0][0]
def find(n, k): return [c for c in n[1:] if isinstance(c, list) and c and c[0] == k]
def val(n, k):
    f = find(n, k); return f[0][1] if f and len(f[0]) > 1 else None

net = sexp(open(sys.argv[1], encoding="utf-8").read())
comps = {}
for c in find(find(net, "components")[0], "comp"):
    ref = val(c, "ref"); mpn = ""; extra = {}
    for fl in find(c, "fields"):
        for f in find(fl, "field"):
            name, text = val(f, "name"), (f[2] if len(f) > 2 else "")
            if name == "MPN": mpn = text
            elif name not in ("Footprint", "Datasheet", "Description", "Value", "Reference"): extra[name] = text
    nobom = any(val(pr, "name") == "exclude_from_bom" for pr in find(c, "property"))
    dnp = any(val(pr, "name") == "dnp" for pr in find(c, "property"))
    comps[ref] = dict(value=val(c, "value"), fp=val(c, "footprint"), mpn=mpn, nobom=nobom, dnp=dnp, extra=extra, pins={})
for n in find(find(net, "nets")[0], "net"):
    name = val(n, "name")
    for nd in find(n, "node"): comps[val(nd, "ref")]["pins"][val(nd, "pin")] = name
comps = {r: c for r, c in comps.items() if not r.startswith("#")}

b = pcbnew.LoadBoard(BOARD); MM = pcbnew.FromMM
stage = [float(v) for v in sys.argv[sys.argv.index("--stage") + 1:][:2]] if "--stage" in sys.argv else [50.0, 0.0]
def netinfo(name):
    n = b.FindNet(name)
    if n is None: n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
def load(fpid):
    lib, name = fpid.split(":")
    fp = pcbnew.FootprintLoad(os.path.join(LIBDIR, lib + ".pretty"), name)
    if fp is None: raise SystemExit(f"footprint {fpid} not found in {LIBDIR}")
    fp.SetFPIDAsString(fpid); return fp

have = {f.GetReference(): f for f in b.GetFootprints()}
log = []
for ref, c in sorted(comps.items()):
    f = have.get(ref)
    if f is not None and f.GetFPIDAsString() != c["fp"]:
        pos, rot, flip = f.GetPosition(), f.GetOrientationDegrees(), f.IsFlipped()
        b.Remove(f); f = None; log.append(f"swapped footprint {ref} -> {c['fp']}")
        new = load(c["fp"]); b.Add(new)
        if flip: new.Flip(new.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
        new.SetPosition(pos); new.SetOrientationDegrees(rot); f = new
    elif f is None:
        f = load(c["fp"]); b.Add(f)
        f.SetPosition(pcbnew.VECTOR2I(MM(stage[0]), MM(stage[1]))); stage[1] += 5.0
        log.append(f"added {ref} ({c['fp']}) at staging")
    f.SetReference(ref)
    if f.GetValue() != c["value"]: log.append(f"value {ref}: {f.GetValue()} -> {c['value']}"); f.SetValue(c["value"])
    old_mpn = f.GetFieldText("MPN") if f.HasField("MPN") else ""
    if c["mpn"] and old_mpn != c["mpn"]: log.append(f"MPN {ref}: {old_mpn} -> {c['mpn']}")
    f.SetExcludedFromBOM(c["nobom"])                  # parity: follows the symbol's "exclude from BOM"
    if f.IsDNP() != c["dnp"]: log.append(f"DNP {ref}: {f.IsDNP()} -> {c['dnp']}")
    f.SetDNP(c["dnp"]); f.SetExcludedFromPosFiles(c["dnp"])
    for name, text in c["extra"].items():           # parity: every other symbol field exists on the footprint, hidden
        if (f.GetFieldText(name) if f.HasField(name) else None) != text: log.append(f"field {ref}.{name} -> {text}")
        f.SetField(name, text)
        for fld in f.GetFields():
            if fld.GetName() == name: fld.SetVisible(False)
    if c["mpn"] or not f.HasField("MPN"):            # parity: the symbol always carries an MPN field (may be empty)
        f.SetField("MPN", c["mpn"])
        for fld in f.GetFields():                    # KiCad 10 creates a new field visible on the silkscreen
            if fld.GetName() == "MPN": fld.SetVisible(False)
    f.SetPath(pcbnew.KIID_PATH(f"/{ROOT}/{U(ref, 'sym')}"))
    for p in f.Pads():
        n = c["pins"].get(p.GetNumber())
        if n is None: continue          # mechanical pads without a schematic pin keep their net
        if p.GetNetname() != n: log.append(f"net {ref}.{p.GetNumber()}: {p.GetNetname()} -> {n}")
        p.SetNet(netinfo(n))
for ref, f in list(have.items()):
    if ref not in comps and not ref.startswith("H"):
        b.Remove(f); log.append(f"removed {ref}")
b.Save(BOARD)
print("\n".join(log)); print("saved", os.path.normpath(BOARD))
