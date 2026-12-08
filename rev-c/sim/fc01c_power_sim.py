"""FC-01 Rev C power-path simulation in KiCad 10 (schematic -> kicad-cli SPICE netlist -> KiCad's ngspice.dll).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I fc01c_power_sim.py            # all scenarios, in parallel
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I fc01c_power_sim.py hotplug_2s  # just one

For each scenario this writes kicad/<scenario>.kicad_sch (open it in KiCad: Inspect > Simulator > Run), exports it with
kicad-cli, runs it, and writes out/<scenario>.svg, out/<scenario>.npz and out/results.md.

Circuit = Rev C on origin/main (918ca8b): battery + leads -> J3 -> VBAT_IN copper (shared with the J17 servo link) -> Q1 AO3401A
(R1 10k gate pull-down, D7 BZT52C10 gate-source clamp) -> VBAT (D1 SMF9.0CA, C1/R2 snubber, C4/C5) -> U10 TPS63061 (averaged)
-> +5V (3 x 22 uF) -> +5V copper -> U3 AP63203 (switching behavioural model) -> L2 3.9 uH -> +3V3 (2 x 22 uF) -> loads;
J17 linked -> SERVO_V (2 x 22 uF, D6) -> servo loads at the header bank.
Copper resistances come from copper.json (extract_copper.py on the routed board, 1 oz outer / 0.5 oz inner assumed)."""
import os, sys, re, json, uuid, hashlib, subprocess, ctypes, time, shutil
from pathlib import Path
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
# FC01_FAB=1: the rev-c-fab board (2026-12-06). J17 is a separate servo supply input (SERVO+/GND); VBAT_IN carries FC current only.
FAB = os.environ.get("FC01_FAB") == "1"
RUN_ROOT = os.environ.get("FC01_RUN_ROOT", os.path.join(HERE, "out_repro", "direct"))
KDIR = os.path.join(RUN_ROOT, "kicad_fab" if FAB else "kicad")
OUT = os.path.join(RUN_ROOT, "out_fab" if FAB else "out")
MODELS = Path(HERE) / "models"
KICAD = os.environ.get("FC01_KICAD_HOME", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0"))
BIN = os.path.join(KICAD, "bin"); CM = os.path.join(KICAD, "lib", "ngspice"); SYMDIR = os.path.join(KICAD, "share", "kicad", "symbols")

# ---------------------------------------------------------------------------------------------------- copper (from the board)
COPPER_OVERRIDE = os.environ.get("FC01_COPPER")
COPPER_FILE = COPPER_OVERRIDE or os.path.join(HERE, "copper_fab.json" if FAB else "copper.json")
with open(COPPER_FILE, encoding="utf-8") as copper_file:
    CU = json.load(copper_file)["nets"]
def cu(net, pair): return CU[net]["pairs_ohm"][pair]
if FAB:   # no shared VBAT_IN junction: J3 -> Q1 only; the servo rail is fed through J17 by its own leads
    _j3q1 = cu("VBAT_IN", "J3.1->Q1.3"); _j3j17 = _j3q1 + 1.0; _q1j17 = 1.0
else:
    _j3q1, _j3j17, _q1j17 = cu("VBAT_IN", "J3.1->Q1.3"), cu("VBAT_IN", "J3.1->J17.1"), cu("VBAT_IN", "Q1.3->J17.1")
SJ = "J17.1" if FAB else "J17.2"
LAYOUT = {
    "vbatin_shared": (_j3q1 + _j3j17 - _q1j17) / 2,          # J3 -> junction, carries FC + servo current
    "vbatin_q1": (_j3q1 - _j3j17 + _q1j17) / 2,              # junction -> Q1 drain
    "vbatin_j17": (_j3j17 - _j3q1 + _q1j17) / 2,             # junction -> J17.1
    "vbat_u10": cu("VBAT", "Q1.2->U10.2"),
    "p5v_u3": 0 if FAB else cu("+5V", "U10.9->U3.3"),
    "p5v_ports": 0 if FAB else (cu("+5V", "U10.9->J7.1") + cu("+5V", "U10.9->J8.1")) / 2,
    "servo_near": cu("SERVO_V", f"{SJ}->J11.2"), "servo_far": cu("SERVO_V", f"{SJ}->J14.2"),
    "p3v3": 0.010,   # +3V3 has an In2.Cu pour; the track-only extraction (96 mOhm) ignores it, so 10 mOhm is assumed
}
if FAB:   # U10 -> D8 -> REG3V3_IN -> U3, and U10 -> U13 (r_DS(on) 96 mOhm typical) -> +5V_PORTS -> J7/J8
    LAYOUT["p5v_u3"] = cu("+5V", "U10.9->D8.2") + cu("REG3V3_IN", "D8.1->U3.3")
    LAYOUT["p5v_ports"] = (cu("+5V", "U10.9->U13.5") + 0.096
                           + (cu("+5V_PORTS", "U13.1->J7.1") + cu("+5V_PORTS", "U13.1->J8.1")) / 2)
WIDE = dict(vbatin_shared=0.004, vbatin_q1=0.001, vbatin_j17=0.001, vbat_u10=0.002, p5v_u3=0.008, p5v_ports=0.010,
            servo_near=0.004, servo_far=0.006, p3v3=0.010)   # same circuit with poured / 2-3 mm power copper (for comparison)

# ---------------------------------------------------------------------------------------------------- scenarios
def servo_profile(t0, pulses, amps_stall, t_stall):
    pts = [(0, 0), (t0, 0)]; t = t0
    for a, on, off in pulses:
        pts += [(t + 50e-6, a), (t + on, a), (t + on + 50e-6, 0), (t + on + off, 0)]; t += on + off
    if amps_stall:
        pts += [(t + 50e-6, amps_stall), (t + t_stall, amps_stall), (t + t_stall + 50e-6, 0)]
    return pts

SCEN = {
    "hotplug_2s": dict(desc="2S full (8.4 V) plugged in through 0.3 uH leads, 50 ns edge", voc=8.4, rint=0.03, rlead=0.025, llead=0.3e-6,
                       edge=50e-9, cu=LAYOUT, link=False, servo=None, tran="2n 1.2m 0 5n", tend=1.2e-3, c_derate="2s"),
    "hotplug_2s_1uH": dict(desc="2S full (8.4 V) through 1 uH bench leads (long wires), 50 ns edge", voc=8.4, rint=0.03, rlead=0.05, llead=1e-6,
                           edge=50e-9, cu=LAYOUT, link=False, servo=None, tran="2n 1.2m 0 5n", tend=1.2e-3, c_derate="2s"),
    "coldstart_1s_min": dict(desc="Cold start on a 1S cell at the 2.8 V design floor, Rint 100 mOhm, full FC load", voc=2.8, rint=0.10,
                             rlead=0.025, llead=0.3e-6, edge=1e-6, cu=LAYOUT, link=False, servo=None, tran="10n 10m 0 20n", tend=10e-3, c_derate="1s"),
    "servo_1s": dict(desc="1S at 3.0 V (Rint 60 mOhm), J17 linked: 3 x 4 A servo steps then a 6 A stall; routed copper", voc=3.0, rint=0.06,
                     rlead=0.025, llead=0.3e-6, edge=1e-6, cu=LAYOUT, link=True,
                     servo=servo_profile(7e-3, [(4, 2e-3, 2e-3)] * 3, 6, 3e-3), tran="10n 23m 0 20n", tend=23e-3, c_derate="1s"),
    "servo_1s_wide": dict(desc="Same as servo_1s with poured power copper instead of the routed 0.4 mm tracks", voc=3.0, rint=0.06,
                          rlead=0.025, llead=0.3e-6, edge=1e-6, cu=WIDE, link=True,
                          servo=servo_profile(7e-3, [(4, 2e-3, 2e-3)] * 3, 6, 3e-3), tran="10n 23m 0 20n", tend=23e-3, c_derate="1s"),
    "servo_2s": dict(desc="2S at 7.0 V (Rint 80 mOhm), J17 linked: 3 x 4 A servo steps then a 6 A stall; routed copper", voc=7.0, rint=0.08,
                     rlead=0.025, llead=0.3e-6, edge=1e-6, cu=LAYOUT, link=True,
                     servo=servo_profile(7e-3, [(4, 2e-3, 2e-3)] * 3, 6, 3e-3), tran="10n 23m 0 20n", tend=23e-3, c_derate="2s"),
}
if FAB:
    SCEN = {k: v for k, v in SCEN.items() if k in ("hotplug_2s", "hotplug_2s_1uH", "coldstart_1s_min", "servo_1s", "servo_2s")}
    SCEN["servo_1s"] = dict(SCEN["servo_1s"], desc="1S at 3.0 V (Rint 60 mOhm). Servos (3 x 4 A steps, then a 6 A stall) on HV servos wired "
                            "from the same pack to J17 by their own leads; the FC feeds from J3")
    SCEN["servo_2s"] = dict(SCEN["servo_2s"], desc="2S at 7.0 V (Rint 80 mOhm). Same servo profile, servos on J17 from the same pack")
# ceramic DC-bias derating (effective uF) at the rail voltage for each battery case (Murata curves, approximate)
DERATE = {"1s": dict(c1=19, c45=9, c5v=9, c12=7, cservo=19), "2s": dict(c1=11, c45=6, c5v=9, c12=7, cservo=11)}

# ---------------------------------------------------------------------------------------------------- KiCad schematic writer
def U(*k): return str(uuid.UUID(hashlib.md5(("fc01c-sim/" + "/".join(map(str, k))).encode()).hexdigest()))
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
def box_symbol(name, left, right):
    """simple box symbol: left/right = [(number, pin name, electrical type)]"""
    h = max(len(left), len(right)) * 2.54 + 2.54; f = '(effects (font (size 1.27 1.27)))'
    pins = []
    for side, lst in ((0, left), (180, right)):
        for i, (num, nm, typ) in enumerate(lst):
            x = -10.16 if side == 0 else 10.16; y = h / 2 - 2.54 - i * 2.54
            pins.append(f'(pin {typ} line (at {x} {y:.2f} {side}) (length 2.54) (name "{nm}" {f}) (number "{num}" {f}))')
    return (f'(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes) '
            f'(property "Reference" "U" (at 0 {h / 2 + 1.5:.2f} 0) {f}) (property "Value" "{name}" (at 0 {-h / 2 - 1.5:.2f} 0) {f}) '
            f'(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
            f'(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes))) '
            f'(symbol "{name}_0_1" (rectangle (start -7.62 {h / 2:.2f}) (end 7.62 {-h / 2:.2f}) (stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol "{name}_1_1" {" ".join(pins)}))')
CUSTOM = {
    "FC01CSim:TPS63061_AVG": box_symbol("TPS63061_AVG", [("1", "VIN", "power_in"), ("2", "EN", "input")], [("3", "VOUT", "power_out"), ("4", "GND", "power_in")]),
    "FC01CSim:AP63203_SIM": box_symbol("AP63203_SIM", [("1", "VIN", "power_in"), ("2", "EN", "input"), ("4", "GND", "power_in")],
                                       [("3", "SW", "output"), ("5", "FB", "input"), ("6", "BST", "passive")]),
    "FC01CSim:AO3401A": box_symbol("AO3401A", [("2", "G", "input")], [("1", "D", "passive"), ("3", "S", "passive")]),
    "FC01CSim:SMF9V0CA": box_symbol("SMF9V0CA", [("1", "A1", "passive")], [("2", "A2", "passive")]),
}
def symbols():
    s = {"Device:R": stock("Device", "R"), "Device:C": stock("Device", "C"), "Device:L": stock("Device", "L"),
         "Simulation_SPICE:VPWL": stock("Simulation_SPICE", "VPWL"), "Simulation_SPICE:BSOURCE": stock("Simulation_SPICE", "BSOURCE"),
         "Simulation_SPICE:D": stock("Simulation_SPICE", "D"), "power:GND": stock("power", "GND"), "power:PWR_FLAG": stock("power", "PWR_FLAG")}
    s.update(CUSTOM); return s

LIB = (MODELS / "fc01c_power.lib").as_posix()
APLIB = (MODELS / "ap63203_behav.lib").as_posix()
def build(sc):
    P = []
    def R(ref, a, b, v, note=""): P.append((ref, "Device:R", f"{v:.6g}" if isinstance(v, float) else v, {"1": a, "2": b}, {}, note))
    def C(ref, a, b, v, note=""): P.append((ref, "Device:C", v, {"1": a, "2": b}, {}, note))
    def L(ref, a, b, v, note=""): P.append((ref, "Device:L", v, {"1": a, "2": b}, {}, note))
    def pwl(pts): return " ".join(f"{t:.9g} {v:.6g}" for t, v in pts)
    def VPWL(ref, p, n, pts, note=""):
        P.append((ref, "Simulation_SPICE:VPWL", "PWL", {"1": p, "2": n}, {"Sim.Device": "V", "Sim.Type": "PWL", "Sim.Pins": "1=+ 2=-", "Sim.Params": f'pwl="{pwl(pts)}"'}, note))
    def BI(ref, p, n, expr, note=""):
        P.append((ref, "Simulation_SPICE:BSOURCE", "load", {"1": p, "2": n}, {"Sim.Device": "SPICE", "Sim.Pins": "1=+ 2=-", "Sim.Params": f'type="B" model="i={expr}"'}, note))
    def SUB(ref, lib_id, val, conn, lib, name, pins, note=""):
        P.append((ref, lib_id, val, conn, {"Sim.Device": "SUBCKT", "Sim.Library": lib, "Sim.Name": name, "Sim.Pins": pins}, note))
    G = "GND"; cu = sc["cu"]; dr = DERATE[sc["c_derate"]]
    t_on = 10e-6
    VPWL("V1", "BATT_OC", G, [(0, 0), (t_on, 0), (t_on + sc["edge"], sc["voc"])], f"battery open-circuit {sc['voc']} V")
    R("R101", "BATT_OC", "BATT", sc["rint"], "battery internal resistance")
    L("L101", "BATT", "LEAD", f"{sc['llead'] * 1e6:g}u", "battery lead inductance")
    R("R102", "LEAD", "J3", sc["rlead"], "leads + connector")
    R("R103", "J3", "VIN_JCT", cu["vbatin_shared"], "VBAT_IN copper J3 -> junction (shared)")
    R("R104", "VIN_JCT", "Q1_D", cu["vbatin_q1"], "VBAT_IN copper -> Q1 drain")
    SUB("Q1", "FC01CSim:AO3401A", "AO3401A", {"1": "Q1_D", "2": "PFET_G", "3": "VBAT"}, LIB, "AO3401A", "1=D 2=G 3=S", "reverse-polarity P-FET")
    R("R1", "PFET_G", G, "10k", "gate pull-down")
    P.append(("D7", "Simulation_SPICE:D", "BZT52C10", {"1": "VBAT", "2": "PFET_G"},
              {"Sim.Device": "D", "Sim.Pins": "1=K 2=A", "Sim.Params": "is=1e-14 n=1 rs=15 bv=10 ibv=5m cjo=60p"}, "gate-source Zener"))
    R("R105", "VBAT", "VBAT_U10", cu["vbat_u10"], "VBAT copper Q1 -> U10")
    SUB("D1", "FC01CSim:SMF9V0CA", "SMF9.0CA", {"1": "VBAT_U10", "2": G}, LIB, "SMF9V0CA", "1=A1 2=A2", "TVS")
    C("C1", "VBAT_U10", "SNUB", f"{dr['c1']}u", "snubber 22 uF 16 V 1206 (derated)"); R("R2", "SNUB", G, "0.47", "snubber R")
    C("C4", "VBAT_U10", "C4_E", f"{2 * dr['c45']}u", "C4 + C5 10 uF 25 V 0805 (derated)"); R("R106", "C4_E", G, "2m", "ESR")
    SUB("U10", "FC01CSim:TPS63061_AVG", "TPS63061", {"1": "VBAT_U10", "2": "VBAT_U10", "3": "P5V", "4": G}, LIB, "TPS63061_AVG", "1=VIN 2=EN 3=VOUT 4=GND", "averaged")
    C("C6", "P5V", "C6_E", f"{3 * dr['c5v']}u", "3 x 22 uF 10 V 0805 (derated)"); R("R107", "C6_E", G, "1m", "ESR")
    R("R108", "P5V", "P5V_U3", cu["p5v_u3"], "+5V copper U10 -> U3")
    C("C12", "P5V_U3", "C12_E", f"{dr['c12']}u", "10 uF 25 V at U3 (derated)"); R("R109", "C12_E", G, "3m", "ESR")
    SUB("U3", "FC01CSim:AP63203_SIM", "AP63203", {"1": "P5V_U3", "2": "P5V_U3", "3": "SW", "4": G, "5": "P3V3", "6": "BST"},
        APLIB, "AP63203", "1=VIN 2=EN 3=SW 4=GND 5=VOUT 6=BST", "behavioural buck")
    C("C10", "BST", "SW", "100n", "bootstrap")
    L("L2", "SW", "L2_2", "3.9u", "XAL4020-392"); R("R110", "L2_2", "P3V3", "0.035", "L2 DCR")
    C("C13", "P3V3", "C13_E", "22u", "2 x 22 uF 10 V at 3.3 V (derated)"); R("R111", "C13_E", G, "2m", "ESR")
    R("R112", "P3V3", "MCU3V3", cu["p3v3"], "+3V3 to the MCU/sensor area")
    C("C16", "MCU3V3", G, "12u", "MCU/sensor/radio/SD decoupling (derated)")
    BI("B1", "MCU3V3", G, "0.42*min(1,max(V(MCU3V3),0)/2.8)", "3V3 load 420 mA: MCU 300, SD 100, radio + sensors 20")
    R("R113", "P5V", "P5V_PORTS", cu["p5v_ports"], "+5V copper -> JST ports")
    BI("B2", "P5V_PORTS", G, "0.30*min(1,max(V(P5V_PORTS),0)/4.0)", "receiver + GPS + UART8 300 mA")
    if FAB:   # servo leads straight from the battery terminals to J17 (shared battery Rint, separate copper)
        L("L102", "BATT", "SLEAD", f"{sc['llead'] * 1e6:g}u", "servo lead inductance")
        R("R114", "SLEAD", "J17_1", sc["rlead"], "servo leads + J17 pads")
        R("R115", "J17_1", "SERVO_V", 0.0005, "J17.1 pad")
    else:
        R("R114", "VIN_JCT", "J17_1", cu["vbatin_j17"], "VBAT_IN copper -> J17.1")
        R("R115", "J17_1", "SERVO_V", 0.002 if sc["link"] else "1G", "J17 BAT+ -> SERVO+ link wire" if sc["link"] else "J17 unlinked")
    C("C14", "SERVO_V", "C14_E", f"{2 * dr['cservo']}u", "C14 + C15 22 uF 16 V 1206 (derated)"); R("R116", "C14_E", G, "2m", "ESR")
    SUB("D6", "FC01CSim:SMF9V0CA", "SMF9.0CA", {"1": "SERVO_V", "2": G}, LIB, "SMF9V0CA", "1=A1 2=A2", "servo TVS")
    R("R117", "SERVO_V", "SERVO_NEAR", cu["servo_near"], "SERVO_V copper -> J11/J12")
    R("R118", "SERVO_V", "SERVO_FAR", cu["servo_far"], "SERVO_V copper -> J13/J14")
    prof = sc["servo"] or [(0, 0), (1, 0)]
    VPWL("V2", "PSERVO", G, prof, "servo current profile (A), split half/half")
    R("R119", "PSERVO", G, "1Meg", "keeps the profile net loaded (ERC)")
    BI("B3", "SERVO_NEAR", G, "0.5*V(PSERVO)*min(1,max(V(SERVO_NEAR),0)/2.0)", "servos on J11/J12")
    BI("B4", "SERVO_FAR", G, "0.5*V(PSERVO)*min(1,max(V(SERVO_FAR),0)/2.0)", "servos on J13/J14")
    return P

def fmt(v): return ("%.3f" % v).rstrip("0").rstrip(".")
def q(s): return s.replace("\\", "\\\\").replace('"', '\\"')
def write_schematic(name, sc, P):
    SYMS = symbols(); items = []; npwr = 0; root = U(name, "root")
    for i, (ref, lib, val, conn, sim, note) in enumerate(P):
        sym = SYMS[lib]; pins = pins_of(sym)
        sx, sy = 30.48 + (i % 7) * 50.8, 50.8 + (i // 7) * 45.72
        props = [("Reference", ref, sx + 6, sy - 6, ""), ("Value", val, sx + 6, sy - 3.5, ""), ("Footprint", "", sx, sy, "(hide yes)"),
                 ("Datasheet", "", sx, sy, "(hide yes)"), ("Description", note, sx - 10, sy + 10, "")]
        props += [(k, v, sx, sy, "(hide yes)") for k, v in sim.items()]
        ps = " ".join(f'(property "{k}" "{q(v)}" (at {fmt(px)} {fmt(py)} 0) (effects (font (size 1.27 1.27)) (justify left) {h}))' for k, v, px, py, h in props)
        pl = " ".join(f'(pin "{n}" (uuid {U(name, ref, n)}))' for n in pins)
        items.append(f'(symbol (lib_id "{lib}") (at {fmt(sx)} {fmt(sy)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
                     f'(uuid {U(name, ref)}) {ps} {pl} (instances (project "{name}" (path "/{root}" (reference "{ref}") (unit 1)))))')
        for n, net in conn.items():
            nm, px, py, ang = pins[n]; ax, ay = sx + px, sy - py
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(ang) % 360]
            lx, ly = ax + dx * 2.54, ay + dy * 2.54
            items.append(f'(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(lx)} {fmt(ly)})) (stroke (width 0) (type default)) (uuid {U(name, ref, n, "w")}))')
            if net == "GND":
                npwr += 1; pr = "#PWR%03d" % npwr
                items.append(f'(symbol (lib_id "power:GND") (at {fmt(lx)} {fmt(ly)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) '
                             f'(uuid {U(name, ref, n, "g")}) (property "Reference" "{pr}" (at {fmt(lx)} {fmt(ly + 6)} 0) (effects (font (size 1.27 1.27)) (hide yes))) '
                             f'(property "Value" "GND" (at {fmt(lx)} {fmt(ly + 3.8)} 0) (effects (font (size 1.27 1.27)))) (pin "1" (uuid {U(name, ref, n, "gp")})) '
                             f'(instances (project "{name}" (path "/{root}" (reference "{pr}") (unit 1)))))')
            else:
                a2 = {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)]
                items.append(f'(global_label "{net}" (shape passive) (at {fmt(lx)} {fmt(ly)} {a2}) (effects (font (size 1.27 1.27)) (justify {"right" if a2 in (180, 270) else "left"})) (uuid {U(name, ref, n, "l")}))')
    for i, net in enumerate(("GND", "VBAT_U10", "P5V_U3", "SERVO_V", "MCU3V3", "P5V_PORTS")):
        fx, fy = 30.48 + i * 25.4, 25.4
        items.append(f'(symbol (lib_id "power:PWR_FLAG") (at {fmt(fx)} {fmt(fy)} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {U(name, "flg", i)}) (property "Reference" "#FLG0{i + 1}" (at {fmt(fx)} {fmt(fy - 4)} 0) (effects (font (size 1.27 1.27)) (hide yes))) (property "Value" "PWR_FLAG" (at {fmt(fx)} {fmt(fy - 3)} 0) (effects (font (size 1.27 1.27)))) (pin "1" (uuid {U(name, "flg", i, "p")})) (instances (project "{name}" (path "/{root}" (reference "#FLG0{i + 1}") (unit 1)))))')
        items.append(f'(wire (pts (xy {fmt(fx)} {fmt(fy)}) (xy {fmt(fx)} {fmt(fy + 2.54)})) (stroke (width 0) (type default)) (uuid {U(name, "flg", i, "w")}))')
        items.append(f'(global_label "{net}" (shape passive) (at {fmt(fx)} {fmt(fy + 2.54)} 270) (effects (font (size 1.27 1.27)) (justify right)) (uuid {U(name, "flg", i, "l")}))')
    texts = [f".tran {sc['tran']}", ".options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear maxord=2 itl4=50"]
    y0 = 50.8 + ((len(P) + 6) // 7) * 45.72 + 10
    for i, t in enumerate(texts):
        items.append(f'(text "{t}" (exclude_from_sim no) (at 30 {fmt(y0 + i * 6)} 0) (effects (font (size 2 2)) (justify left)) (uuid {U(name, "txt", i)}))')
    items.append(f'(text "FC-01 Rev C power path: {q(sc["desc"])}. Generated by ../fc01c_power_sim.py. Inspect > Simulator > Run." (exclude_from_sim yes) (at 30 12 0) (effects (font (size 2 2)) (justify left)) (uuid {U(name, "title")}))')
    lib = "\n".join(re.sub(r'^\(symbol "([^"]+)"', lambda m: '(symbol "%s"' % k, v, count=1) for k, v in SYMS.items())
    body = (f'(kicad_sch (version 20250114) (generator "fc01c_sim_gen") (generator_version "10.0") (uuid {root}) (paper "A1")\n'
            f'(title_block (title "FC-01 Rev C power-path simulation: {name}") (rev "C") (date "2026-12-05"))\n'
            f'(lib_symbols\n{lib}\n)\n' + "\n".join(items) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n')
    os.makedirs(KDIR, exist_ok=True)
    open(os.path.join(KDIR, name + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write(body)
    json.dump({"meta": {"filename": name + ".kicad_pro", "version": 3}, "sheets": [[root, "Root"]]},
              open(os.path.join(KDIR, name + ".kicad_pro"), "w", encoding="utf-8", newline="\n"), indent=2)
    open(os.path.join(KDIR, "sym-lib-table"), "w", encoding="utf-8", newline="\n").write(
        '(sym_lib_table (version 7)\n  (lib (name "FC01CSim") (type "KiCad") (uri "${KIPRJMOD}/FC01CSim.kicad_sym") (options "") (descr "FC-01 Rev C simulation symbols"))\n)\n')
    open(os.path.join(KDIR, "FC01CSim.kicad_sym"), "w", encoding="utf-8", newline="\n").write(
        '(kicad_symbol_lib (version 20241209) (generator "fc01c_sim_gen")\n' + "\n".join(CUSTOM.values()).replace('(symbol "FC01CSim:', '(symbol "') + "\n)\n")

# ---------------------------------------------------------------------------------------------------- run in KiCad's ngspice
PROBES = {"t": "time", "batt": "batt", "j3": "j3", "q1d": "q1_d", "vbat": "vbat", "vbat_u10": "vbat_u10", "gate": "pfet_g",
          "p5v": "p5v", "p5v_u3": "p5v_u3", "p5v_ports": "p5v_ports", "p3v3": "p3v3", "mcu3v3": "mcu3v3", "servo": "servo_v",
          "servo_far": "servo_far", "pservo": "pservo", "snub": "snub"}


def load_code_models(ng, output_dir, name, log):
    # Load KiCad's XSPICE code models (needed by the AP63203 switching model) straight from KiCad's lib/ngspice folder.
    # WP08 (Claude fixer, tested with KiCad 10.0.8 / ngspice-46): an unquoted path containing spaces fails with
    # "codemodel: too many args", double quotes and bare relative names fail with "Error opening code model"; a
    # single-quoted absolute path loads. ngSpice_Command returns 0 even when loading fails, so the log is checked.
    # (The owner's original copied the .cm files to C:\ProgramData\fc01_ngspice_cm, outside the repository.)
    for model in ("digital.cm", "analog.cm"):
        path = (Path(CM) / model).as_posix()
        n = len(log)
        ng.ngSpice_Command(f"codemodel '{path}'".encode())
        bad = [line for line in log[n:] if "rror" in line or "too many args" in line or "couldn't" in line]
        if bad:
            raise SystemExit(f"{name}: ngspice could not load {path}\n" + "".join(bad))


def run_one(name):
    sc = SCEN[name]
    write_schematic(name, sc, build(sc))
    sch = os.path.join(KDIR, name + ".kicad_sch"); cir = os.path.join(OUT, name + ".cir")
    subprocess.run([os.path.join(BIN, "kicad-cli.exe"), "sch", "export", "netlist", "--format", "spice", "-o", cir, sch], check=True,
                   stdout=subprocess.DEVNULL)
    lines = open(cir, encoding="utf-8").read().splitlines()
    os.add_dll_directory(BIN); os.environ["PATH"] = BIN + os.pathsep + os.environ["PATH"]
    ng = ctypes.CDLL(os.path.join(BIN, "ngspice.dll")); log = []
    F = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    E = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    cb = (F(lambda s, i, u: log.append(s.decode(errors="replace")) or 0), F(lambda s, i, u: 0), E(lambda *a: 0))
    ng.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    load_code_models(ng, OUT, name, log)
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    t0 = time.time()
    if ng.ngSpice_Circ(arr) != 0: raise SystemExit(f"{name}: load failed\n" + "".join(log[-40:]))
    ng.ngSpice_Command(b"run")
    class VI(ctypes.Structure):
        _fields_ = [("n", ctypes.c_char_p), ("t", ctypes.c_int), ("f", ctypes.c_short), ("r", ctypes.POINTER(ctypes.c_double)),
                    ("c", ctypes.c_void_p), ("l", ctypes.c_int)]
    ng.ngGet_Vec_Info.restype = ctypes.POINTER(VI)
    def vec(n):
        p = ng.ngGet_Vec_Info(n.encode())
        return None if not p or not p.contents.r else np.ctypeslib.as_array(p.contents.r, shape=(p.contents.l,)).copy()
    d = {k: vec(v) for k, v in PROBES.items()}
    missing = [k for k, v in d.items() if v is None]
    if d["t"] is None or d["t"][-1] < sc["tend"] * 0.999:
        raise SystemExit(f"{name}: incomplete run (missing {missing})\n" + "".join(log[-40:]))
    d = {k: v for k, v in d.items() if v is not None}
    os.makedirs(OUT, exist_ok=True)
    np.savez_compressed(os.path.join(OUT, name + ".npz"), **d)
    open(os.path.join(OUT, name + ".log"), "w", encoding="utf-8").write("".join(log))
    print(f"{name}: {len(d['t'])} points in {time.time() - t0:.0f} s, missing probes {missing}", flush=True)

# ---------------------------------------------------------------------------------------------------- analysis
def analyse(name):
    sc = SCEN[name]; d = dict(np.load(os.path.join(OUT, name + ".npz"))); t = d["t"]
    r = {"scenario": name, "desc": sc["desc"]}
    cuv = sc["cu"]
    ibat = (d["j3"] - d["q1d"]) / 1.0   # placeholder, replaced below
    i_shared = None
    r["vgs_q1_min_V"] = float(np.min(d["gate"] - d["vbat"]))        # most negative gate-source
    r["vds_q1_max_V"] = float(np.max(np.abs(d["q1d"] - d["vbat"])))
    r["vbat_u10_peak_V"] = float(np.max(d["vbat_u10"]))
    r["p5v_peak_V"] = float(np.max(d["p5v"]))
    if name.startswith("hotplug"):
        r["vin_j3_peak_V"] = float(np.max(d["j3"]))
        checks = [("vbat_u10_peak_V", r["vbat_u10_peak_V"], "<", 17.0, "TPS63061 abs max VIN 17 V"),
                  ("vbat_u10_peak_V(12V)", r["vbat_u10_peak_V"], "<", 12.0, "TPS63061 recommended max VIN 12 V"),
                  ("vgs_q1_min_V", r["vgs_q1_min_V"], ">", -12.0, "AO3401A VGS abs max +-12 V"),
                  ("vds_q1_max_V", r["vds_q1_max_V"], "<", 30.0, "AO3401A VDS -30 V"),
                  ("p5v_peak_V", r["p5v_peak_V"], "<", 5.5, "+5V overshoot (5 V peripherals)")]
    else:
        settle = t > (6e-3 if sc["servo"] else 8e-3)
        win = t > 6.5e-3
        r["vbat_u10_min_V"] = float(np.min(d["vbat_u10"][win]))
        r["p5v_min_V"] = float(np.min(d["p5v"][win]))
        r["p5v_u3_min_V"] = float(np.min(d["p5v_u3"][win]))
        r["p3v3_min_V"] = float(np.min(d["mcu3v3"][win]))
        r["p3v3_settled_V"] = float(np.mean(d["mcu3v3"][(t > 6.0e-3) & (t < 6.9e-3)])) if t[-1] > 6.9e-3 else None
        r["servo_min_V"] = float(np.min(d["servo_far"][win])) if sc["link"] else None
        # current through the shared J3 copper (battery current) and dissipation in the 0.4 mm track
        ib = (d["j3"] - d["q1d"]) / max(cuv["vbatin_shared"] + cuv["vbatin_q1"], 1e-6)
        ib = (d["batt"] - d["j3"]) / sc["rlead"] if sc["rlead"] else ib   # leads carry the whole battery current
        r["ibat_peak_A"] = float(np.max(ib[win]))
        r["p_vbatin_copper_peak_W"] = float(np.max(ib[win]) ** 2 * cuv["vbatin_shared"])
        ok3 = d["mcu3v3"] > 3.0
        r["p3v3_up_ms"] = float(t[np.argmax(ok3)] * 1e3) if ok3.any() else None
        checks = [("p3v3_min_V", r["p3v3_min_V"], ">", 3.0, "+3V3 >= 3.0 V (SD card 2.7 V min, sensors; ~10 % rail)"),
                  ("p5v_min_V", r["p5v_min_V"], ">", 4.5, "+5V >= 4.5 V for receiver / GPS"),
                  ("p5v_u3_min_V", r["p5v_u3_min_V"], ">", 3.7, "AP63203 VIN above its UVLO (3.7 V max rising)"),
                  ("vbat_u10_min_V", r["vbat_u10_min_V"], ">", 2.5, "TPS63061 VIN >= 2.5 V (rated range)")]
        if sc["link"]:
            checks.append(("p_vbatin_copper_peak_W", r["p_vbatin_copper_peak_W"], "<", 0.5, "I^2R in the shared 0.4 mm VBAT_IN track"))
    r["checks"] = [dict(name=k, value=v, op=op, limit=lim, ok=(v < lim if op == "<" else v > lim), why=why) for k, v, op, lim, why in checks]
    return r, d

def svg(name, d, r):
    t = d["t"] * 1e3; W, H, L, T = 1100, 190, 70, 30
    rows = ([("Battery side", [("j3", "J3"), ("vbat_u10", "VBAT at U10"), ("gate", "Q1 gate")]),
             ("Q1 VGS", [("vgs", "VGS")]), ("Rails", [("p5v", "+5V"), ("mcu3v3", "+3V3")])] if name.startswith("hotplug") else
            [("Battery side", [("j3", "J3 (battery pad)"), ("vbat_u10", "VBAT at U10"), ("servo_far", "SERVO_V at J14")]),
             ("+5V", [("p5v", "+5V at U10"), ("p5v_u3", "+5V at U3")]), ("+3V3", [("mcu3v3", "+3V3 at MCU")]), ("Servo current (A)", [("pservo", "servo load")])])
    d = dict(d); d["vgs"] = d["gate"] - d["vbat"]
    cols = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{T + len(rows) * (H + 30) + 20}" font-family="sans-serif" font-size="12">',
           f'<rect width="100%" height="100%" fill="white"/><text x="{L}" y="18" font-size="14" font-weight="bold">{name}: {r["desc"]}</text>']
    step = max(1, len(t) // 4000)
    for k, (title, series) in enumerate(rows):
        y0 = T + k * (H + 30) + 10
        vals = np.concatenate([d[s][::step] for s, _ in series if s in d])
        lo, hi = float(np.min(vals)), float(np.max(vals)); pad = (hi - lo) * 0.08 + 1e-3; lo -= pad; hi += pad
        out.append(f'<rect x="{L}" y="{y0}" width="{W - L - 20}" height="{H}" fill="none" stroke="#999"/>')
        out.append(f'<text x="{L + 5}" y="{y0 + 14}" font-weight="bold">{title}</text>')
        for g in np.linspace(lo, hi, 5):
            yy = y0 + H - (g - lo) / (hi - lo) * H
            out.append(f'<line x1="{L}" x2="{W - 20}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#eee"/><text x="{L - 5}" y="{yy + 4:.1f}" text-anchor="end">{g:.2f}</text>')
        for j, (s, lab) in enumerate(series):
            if s not in d: continue
            xs = L + (t[::step] - t[0]) / (t[-1] - t[0]) * (W - L - 20); ys = y0 + H - (d[s][::step] - lo) / (hi - lo) * H
            out.append(f'<polyline fill="none" stroke="{cols[j]}" stroke-width="1.2" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in zip(xs, ys))}"/>')
            out.append(f'<text x="{W - 200}" y="{y0 + 16 + j * 14}" fill="{cols[j]}">{lab}</text>')
    yb = T + len(rows) * (H + 30) + 5
    out.append(f'<text x="{L}" y="{yb}">time (ms): 0 .. {t[-1]:.2f}</text></svg>')
    open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8").write("\n".join(out))

def report(names):
    res = []
    for n in names:
        r, d = analyse(n); svg(n, d, r); res.append(r)
    json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1)
    md = ["# FC-01 Rev C power-path simulation (KiCad 10 ngspice)", "",
          ("Design: branch rev-c-fab (40 x 40 mm, J17 = separate servo supply). Copper from the routed board (`copper_fab.json`, "
           "JLC stackup, tracks and vias only: the In4 VBAT_IN strip and the SERVO_V pours are not credited).") if FAB else
          "Design: origin/main 918ca8b. Copper from the routed board (`copper.json`, 1 oz outer / 0.5 oz inner assumed).", ""]
    for r in res:
        md += [f"## {r['scenario']}", "", r["desc"], "", "| Check | Value | Limit | Result |", "|---|---|---|---|"]
        for c in r["checks"]:
            md.append(f"| {c['why']} | {c['value']:.3f} | {c['op']} {c['limit']} | {'PASS' if c['ok'] else '**FAIL**'} |")
        extra = {k: v for k, v in r.items() if k not in ("scenario", "desc", "checks")}
        md += ["", "Measured: " + ", ".join(f"{k} = {v:.3f}" if isinstance(v, float) else f"{k} = {v}" for k, v in extra.items()), ""]
    open(os.path.join(OUT, "results.md"), "w", encoding="utf-8").write("\n".join(md))
    for r in res:
        print(f"\n{r['scenario']}: {r['desc']}")
        for c in r["checks"]:
            print(f"   {'PASS' if c['ok'] else 'FAIL'}  {c['name']:24} {c['value']:8.3f}  {c['op']} {c['limit']}   {c['why']}")

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--one":
        run_one(args[1]); sys.exit(0)
    if args and args[0] == "--report":
        report(args[1:] or list(SCEN)); sys.exit(0)
    names = args or list(SCEN)
    os.makedirs(OUT, exist_ok=True)
    procs = {n: subprocess.Popen([sys.executable, "-I", "-B", os.path.abspath(__file__), "--one", n]) for n in names}
    bad = [n for n, p in procs.items() if p.wait() != 0]
    ok = [n for n in names if n not in bad]
    if ok: report(ok)
    if bad: sys.exit(f"failed: {bad}")
