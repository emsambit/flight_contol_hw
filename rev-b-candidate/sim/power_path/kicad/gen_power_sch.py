"""Generate the Rev B power path as a KiCad 10 simulation schematic (open it, Inspect > Simulator > Run).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" gen_power_sch.py

Circuit = the "nominal" scenario of ../run_power_sim.py, with the C32/R33 snubber that is now on the board:
5.00 V bench hot-plugged through 30 mOhm + 1 uH leads -> J5 -> F1 -> D3 SS34 -> R10 -> C12 (+ C32/R33) -> U3 AP63203
-> L1 -> C13/C28 -> VDD_3V3 -> MCU branch (160 mA from 4.6 ms) / ESP32-C3 branch (82 mA RX, 350 mA TX bursts) / 30 mA other.
Models: KiCad stock symbols with Sim.* fields; U3 is the behavioural sub-circuit ../ap63203_behav.lib (needs XSPICE digital.cm,
which KiCad loads itself). Copper resistances are the Rev B values from ../../geometry_results.json."""
import os, re, uuid, hashlib, json

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0")
SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")
NAME = "fc01_power_path"
def U(*k): return str(uuid.UUID(hashlib.md5(("fc01pp/" + "/".join(map(str, k))).encode()).hexdigest()))
ROOT = U("root")

def block(t, s):
    d = 0; ins = False; i = s
    while True:
        c = t[i]
        if ins:
            if c == "\\": i += 1
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: return t[s:i + 1]
        i += 1
_cache = {}
def stock(lib, name):
    if lib not in _cache: _cache[lib] = open(os.path.join(SYMDIR, lib + ".kicad_sym"), encoding="utf-8").read()
    t = _cache[lib]; m = re.search(r'\n\s*\(symbol "%s"' % re.escape(name), t)
    return block(t, m.start() + m.group(0).index("("))
def pins_of(b):
    return {m.group(8): (m.group(6), float(m.group(2)), float(m.group(3)), float(m.group(4) or 0))
            for m in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) ?([-\d.]*)\)(.*?)\(name "([^"]*)"(.*?)\(number "([^"]*)"', b, re.S)}

AP_SYM = '''(symbol "AP63203_SIM" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)
  (property "Reference" "U" (at 0 8.89 0) (effects (font (size 1.27 1.27))))
  (property "Value" "AP63203 (behavioural)" (at 0 -8.89 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))
  (symbol "AP63203_SIM_0_1" (rectangle (start -7.62 7.62) (end 7.62 -7.62) (stroke (width 0.254) (type default)) (fill (type background))))
  (symbol "AP63203_SIM_1_1"
    (pin power_in line (at -10.16 5.08 0) (length 2.54) (name "VIN" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
    (pin input line (at -10.16 0 0) (length 2.54) (name "EN" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at -10.16 -5.08 0) (length 2.54) (name "GND" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
    (pin output line (at 10.16 5.08 180) (length 2.54) (name "SW" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
    (pin input line (at 10.16 0 180) (length 2.54) (name "FB" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
    (pin passive line (at 10.16 -5.08 180) (length 2.54) (name "BST" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
  )
)'''

SYMS = {"Device:R": stock("Device", "R"), "Device:C": stock("Device", "C"), "Device:L": stock("Device", "L"),
        "Simulation_SPICE:VPWL": stock("Simulation_SPICE", "VPWL"), "Simulation_SPICE:BSOURCE": stock("Simulation_SPICE", "BSOURCE"),
        "Simulation_SPICE:D": stock("Simulation_SPICE", "D"), "FC01Sim:AP63203_SIM": AP_SYM,
        "power:GND": stock("power", "GND"), "power:PWR_FLAG": stock("power", "PWR_FLAG")}

def q(s): return s.replace("\\", "\\\\").replace('"', '\\"')
P = []   # (ref, lib_id, value, {pin: net}, {sim fields}, note)
def R(ref, a, b, v, note=""): P.append((ref, "Device:R", v, {"1": a, "2": b}, {}, note))
def C(ref, a, b, v, note=""): P.append((ref, "Device:C", v, {"1": a, "2": b}, {}, note))
def L(ref, a, b, v, note=""): P.append((ref, "Device:L", v, {"1": a, "2": b}, {}, note))
def VPWL(ref, p, n, pwl, note=""):
    P.append((ref, "Simulation_SPICE:VPWL", "PWL", {"1": p, "2": n},
              {"Sim.Device": "V", "Sim.Type": "PWL", "Sim.Pins": "1=+ 2=-", "Sim.Params": f'pwl="{pwl}"'}, note))
def BI(ref, p, n, expr, note=""):
    P.append((ref, "Simulation_SPICE:BSOURCE", "load", {"1": p, "2": n},
              {"Sim.Device": "SPICE", "Sim.Pins": "1=+ 2=-", "Sim.Params": f'type="B" model="i={expr}"'}, note))
def pwl(pts): return " ".join(f"{t:g} {v:g}" for t, v in pts)

def design():
    G = "GND"
    VPWL("V1", "SRC", G, pwl([(0, 0), (10e-6, 0), (11e-6, 5.0)]), "Bench 5.00 V, hot-plugged at 10 us")
    R("R1", "SRC", "LEAD", "30m", "lead resistance"); L("L1", "LEAD", "J5_1", "1u", "lead inductance")
    R("R2", "J5_1", "BENCH_5V", "8.1m", "BENCH_5V copper")
    R("R3", "BENCH_5V", "FUSED_5V", "0.09", "F1 MF-MSMF110 (typ.)")
    R("R4", "FUSED_5V", "D3_A", "2.4m", "FUSED_5V copper")
    P.append(("D3", "Simulation_SPICE:D", "SS34", {"1": "SHUNT_HI", "2": "D3_A"},
              {"Sim.Device": "D", "Sim.Pins": "1=K 2=A", "Sim.Params": "is=1u n=1.05 rs=0.03 cjo=220p mj=0.45 vj=0.35 bv=40 ibv=1m"}, "SS34 fit"))
    R("R5", "SHUNT_HI", "R10_1", "4.8m", "SHUNT_HI copper"); R("R10", "R10_1", "R10_2", "0.05", "INA226 shunt")
    R("R6", "R10_2", "VIN_5V", "24.7m", "VIN_5V copper")
    C("C12", "VIN_5V", "C12_E", "6u", "10 uF 0805 derated"); R("R7", "C12_E", G, "3m", "C12 ESR")
    C("C32", "VIN_5V", "SNUB_MID", "14u", "snubber 22 uF 1206 derated"); R("R33", "SNUB_MID", G, "0.47", "snubber R")
    P.append(("U3", "FC01Sim:AP63203_SIM", "AP63203", {"1": "VIN_5V", "2": "VIN_5V", "3": "SW", "4": G, "5": "VDD_3V3", "6": "BST"},
              {"Sim.Device": "SUBCKT", "Sim.Library": "../ap63203_behav.lib", "Sim.Name": "AP63203",
               "Sim.Pins": "1=VIN 2=EN 3=SW 4=GND 5=VOUT 6=BST"}, "behavioural buck"))
    C("C29", "BST", "SW", "100n", "bootstrap")
    L("L2", "SW", "L1_2", "3.9u", "L1 XAL4020-392"); R("R8", "L1_2", "VDD_3V3", "35m", "L1 DCR")
    C("C13", "VDD_3V3", "C13_E", "11u", "22 uF derated"); R("R9", "C13_E", G, "3m", "ESR")
    C("C28", "VDD_3V3", "C28_E", "11u", "22 uF derated"); R("R11", "C28_E", G, "3m", "ESR")
    R("R12", "VDD_3V3", "MCU_3V3", "15m", "3V3 to MCU (est.)")
    C("C6", "MCU_3V3", "C6_E", "5u", "10 uF derated"); R("R13", "C6_E", G, "5m", "ESR"); C("C1", "MCU_3V3", G, "0.8u", "8x 100 nF")
    R("R14", "VDD_3V3", "ESP_3V3", "25m", "3V3 to ESP32 (est.)")
    C("C27", "ESP_3V3", "C27_E", "5u", "10 uF derated"); R("R15", "C27_E", G, "5m", "ESR")
    C("C31", "ESP_3V3", "C31_E", "5u", "10 uF derated"); R("R16", "C31_E", G, "5m", "ESR"); C("C2", "ESP_3V3", G, "0.2u", "2x 100 nF")
    C("C3", "VDD_3V3", G, "2u", "sensor/flash caps")
    VPWL("V2", "PMCU", G, pwl([(0, 0), (4.6e-3, 0), (4.62e-3, 0.16)]), "MCU current profile (A): 160 mA after reset")
    esp = [(0, 0.082)]
    for s in (5.0e-3, 5.7e-3): esp += [(s, 0.082), (s + 1e-6, 0.35), (s + 400e-6, 0.35), (s + 401e-6, 0.082)]
    VPWL("V3", "PESP", G, pwl(esp), "ESP32-C3 current profile (A): RX 82 mA, TX 350 mA bursts")
    BI("B1", "MCU_3V3", G, "V(PMCU)*min(1,max(V(MCU_3V3),0)/2.8)", "MCU load")
    BI("B2", "ESP_3V3", G, "V(PESP)*min(1,max(V(ESP_3V3),0)/2.8)", "ESP32-C3 load")
    R("R17", "PMCU", G, "1Meg", "keeps the profile net loaded (ERC)"); R("R18", "PESP", G, "1Meg", "keeps the profile net loaded (ERC)")
    BI("B3", "VDD_3V3", G, "0.03*min(1,max(V(VDD_3V3),0)/2.8)", "sensors/flash/LEDs 30 mA")

def fmt(v): return ("%.3f" % v).rstrip("0").rstrip(".")
def schematic():
    items = []; npwr = [0]
    for i, (ref, lib, val, conn, sim, note) in enumerate(P):
        sym = SYMS[lib]; pins = pins_of(sym)
        sx, sy = 30.48 + (i % 8) * 45.72, 40.64 + (i // 8) * 40.64
        props = [("Reference", ref, sx + 6, sy - 6, ""), ("Value", val, sx + 6, sy - 3.5, ""), ("Footprint", "", sx, sy, "(hide yes)"),
                 ("Datasheet", "", sx, sy, "(hide yes)"), ("Description", note, sx + 6, sy + 8, "")]
        props += [(k, v, sx, sy, "(hide yes)") for k, v in sim.items()]
        ps = " ".join(f'(property "{k}" "{q(v)}" (at {fmt(px)} {fmt(py)} 0) (effects (font (size 1.27 1.27)) (justify left) {h}))' for k, v, px, py, h in props)
        pl = " ".join(f'(pin "{n}" (uuid {U(ref, n)}))' for n in pins)
        items.append(f'(symbol (lib_id "{lib}") (at {fmt(sx)} {fmt(sy)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
                     f'(uuid {U(ref)}) {ps} {pl} (instances (project "{NAME}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')
        for n, net in conn.items():
            nm, px, py, ang = pins[n]; ax, ay = sx + px, sy - py
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(ang) % 360]
            lx, ly = ax + dx * 2.54, ay + dy * 2.54
            items.append(f'(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(lx)} {fmt(ly)})) (stroke (width 0) (type default)) (uuid {U(ref, n, "w")}))')
            if net == "GND":
                npwr[0] += 1; pr = "#PWR%03d" % npwr[0]
                items.append(f'(symbol (lib_id "power:GND") (at {fmt(lx)} {fmt(ly)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
                             f'(uuid {U(ref, n, "gnd")}) (property "Reference" "{pr}" (at {fmt(lx)} {fmt(ly + 6)} 0) (effects (font (size 1.27 1.27)) (hide yes))) '
                             f'(property "Value" "GND" (at {fmt(lx)} {fmt(ly + 3.8)} 0) (effects (font (size 1.27 1.27)))) (pin "1" (uuid {U(ref, n, "gp")})) '
                             f'(instances (project "{NAME}" (path "/{ROOT}" (reference "{pr}") (unit 1)))))')
            else:
                ang2 = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
                just = "right" if ang2 in (180, 270) else "left"
                items.append(f'(global_label "{net}" (shape passive) (at {fmt(lx)} {fmt(ly)} {ang2}) (effects (font (size 1.27 1.27)) (justify {just})) (uuid {U(ref, n, "l")}))')
    for i, net in enumerate(("GND", "VIN_5V")):   # power flags: GND and the buck input are fed only by passives
        fx, fy = 30.48 + i * 25.4, 20.32
        items.append(f'(symbol (lib_id "power:PWR_FLAG") (at {fmt(fx)} {fmt(fy)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {U("flg", i)}) (property "Reference" "#FLG0{i + 1}" (at {fmt(fx)} {fmt(fy - 4)} 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Value" "PWR_FLAG" (at {fmt(fx)} {fmt(fy - 3)} 0) (effects (font (size 1.27 1.27)))) (pin "1" (uuid {U("flg", i, "p")})) (instances (project "{NAME}" (path "/{ROOT}" (reference "#FLG0{i + 1}") (unit 1)))))')
        items.append(f'(wire (pts (xy {fmt(fx)} {fmt(fy)}) (xy {fmt(fx)} {fmt(fy + 2.54)})) (stroke (width 0) (type default)) (uuid {U("flg", i, "w")}))')
        items.append(f'(global_label "{net}" (shape passive) (at {fmt(fx)} {fmt(fy + 2.54)} 270) (effects (font (size 1.27 1.27)) (justify right)) (uuid {U("flg", i, "l")}))')
    texts = [".tran 5n 6.4m 0 20n",
             ".options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear maxord=2 itl4=50"]
    y0 = 40 + ((len(P) + 7) // 8) * 40.64 + 10
    for i, t in enumerate(texts):
        items.append(f'(text "{t}" (exclude_from_sim no) (at 30 {fmt(y0 + i * 6)} 0) (effects (font (size 2 2)) (justify left)) (uuid {U("txt", i)}))')
    items.append(f'(text "FC-01 Rev B power path, nominal scenario + C32/R33 snubber. Inspect > Simulator > Run, then plot V(VIN_5V), V(VDD_3V3), V(ESP_3V3), I(L2). '
                 f'Generated by gen_power_sch.py; results compared in ../out/results.md." (exclude_from_sim yes) (at 30 25 0) (effects (font (size 2 2)) (justify left)) (uuid {U("title")}))')
    lib = "\n".join(re.sub(r'^\(symbol "([^"]+)"', lambda m: '(symbol "%s"' % k, v, count=1) for k, v in SYMS.items())
    body = (f'(kicad_sch (version 20250114) (generator "fc01pp_gen") (generator_version "10.0") (uuid {ROOT}) (paper "A2")\n'
            f'(title_block (title "FC-01 Rev B power-path simulation") (rev "B") (date "2026-12-02"))\n'
            f'(lib_symbols\n{lib}\n)\n' + "\n".join(items) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
    open(os.path.join(HERE, NAME + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write(body)
    json.dump({"meta": {"filename": NAME + ".kicad_pro", "version": 3}, "sheets": [[ROOT, "Root"]]},
              open(os.path.join(HERE, NAME + ".kicad_pro"), "w", encoding="utf-8", newline="\n"), indent=2)
    open(os.path.join(HERE, "sym-lib-table"), "w", encoding="utf-8", newline="\n").write(
        '(sym_lib_table (version 7)\n  (lib (name "FC01Sim") (type "KiCad") (uri "${KIPRJMOD}/FC01Sim.kicad_sym") (options "") (descr "AP63203 simulation symbol"))\n)\n')
    open(os.path.join(HERE, "FC01Sim.kicad_sym"), "w", encoding="utf-8", newline="\n").write(
        '(kicad_symbol_lib (version 20241209) (generator "fc01pp_gen")\n' + AP_SYM + "\n)\n")
    print("wrote", NAME + ".kicad_sch", len(P), "parts")

if __name__ == "__main__":
    design(); schematic()
