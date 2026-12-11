"""FC-01 Rev D corrective simulations (WP08 wave 4, Claude subagent). SIMULATION ONLY, NOT PHYSICAL EVIDENCE (GOV-008).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I -B revd_sim.py <group> [--jobs N]
  groups: dccheck | power | heli | inrush | report | all          (normally run through ../run_repro.ps1 -Case revd)

Candidate: flight_contol_hw rev-d @ b2ed7c3 (board LF SHA-256 95de4dc0...e76c4, netlist WP05 r2 531b5cbf...). Copper from
copper_revd_b2ed7c3.json (extract_copper_revd.py on that board, tracks + vias only). Models: ../models/revd.lib (new Rev D
parts), ../models/fc01c_power.lib (SMF9.0CA), ../models/heli_extra.lib (AP63203 averaged). The heli system (pack, ESC,
BEC, servos, harness, signal side) is ../heli_system_sim.py build() unchanged; its Rev C board section is replaced by the
Rev D board below and the J2/J3 harness is rewired per case. Decks are plain ngspice netlists written to
<run root>/decks/ and run in KiCad's ngspice.dll; no XSPICE code models are needed.

Inputs and limits are cited where they are defined (CR-WP02-03 r2, CR-WP02-05, CR-WP03-03 r2/r3, CR-WP03-06, WP06
HANDOFF_r2). Proposed criteria are reported as "conforms to proposed criterion" until the D-12 limits are final."""
import os, sys, json, time, ctypes, subprocess, math, re, hashlib
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
SIM = HERE.parent
RUN_ROOT = Path(os.environ.get("FC01_RUN_ROOT", SIM / "out_repro" / "revd"))
DECKS = RUN_ROOT / "decks"; OUT = RUN_ROOT / "out"
KICAD = os.environ.get("FC01_KICAD_HOME", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0"))
BIN = os.path.join(KICAD, "bin")
LIB_REVD = (SIM / "models" / "revd.lib").as_posix()
LIB_BASE = (SIM / "models" / "fc01c_power.lib").as_posix()
LIB_HELI = (SIM / "models" / "heli_extra.lib").as_posix()
COPPER_FILE = Path(os.environ.get("FC01_REVD_COPPER", HERE / "copper_revd_b2ed7c3.json"))
CU = json.load(open(COPPER_FILE, encoding="utf-8"))["nets"]
def cu(net, pair):
    v = CU[net]["pairs_ohm"][pair]
    if v is None: raise SystemExit(f"copper pair {net} {pair} is open in {COPPER_FILE}")
    return v

# ======================================================================================== parameters (each with its basis)
# +5V load totals (A): typ / U1 85 C / U1 105 C, WP02 FIX-003 analysis [CB] load table (CR-WP02-03 r2 "Cases")
LOAD5 = {"typ": 0.735, "85C": 0.922, "105C": 1.017}
PORTS = {"J7": 0.10, "J8": 0.15, "J9": 0.11}   # 0.360 A nominal port load (FIX-001 analysis [CB]); split per port ASSUMED
I3V3 = 0.42                                     # +3V3 load 420 mA (archived fc01c_power_sim B1)
ETA_U3, VD8 = 0.85, 0.35                       # heli_extra.lib AP63203 eta; B5819WS drop ~0.35 V at 0.35 A (archived D8 fit)
def extra5(load):   # rest of the +5V load, drawn directly from +5V (buzzer, LEDs, misc): total - ports - U3 input
    return max(LOAD5[load] - sum(PORTS.values()) - I3V3 * 3.3 / (ETA_U3 * (5.0 - VD8)), 0.0)
U13_IOS = {"min": 0.417, "typ": 0.468, "max": 0.526}   # TPS2553 RILIM 56.2 k, CR-WP02-03 r2 (SLVS841G Eq. 1-3)
U13_RON = {"typ": 0.085, "max": 0.150}                  # SLVS841G 6.5 DBV: 85 mOhm 25 C typ, 150 mOhm max -40..125 C
TPS2051C_IOS = {"min": 0.65, "typ": 0.85, "max": 1.05}  # ZHCS443G/SLVSAU6 IOS, 0.5 A-rated TPS20xxC
U10_ILIM = {"min": 3.05, "typ": 3.6, "max": 4.15}       # SLVSC58B 7.5 IIN,max (VIN 5 V, VOUT 6.5 V; ASSUMED at low VIN)
U10_ISS = (0.8, 1.0, 1.2)                               # SLVSC58B 8.4.4 "typically 1 A"; max not specified -> swept
ETA_U10 = 0.80                                          # ASSUMED conservative corner (WP02 FIX-003); SLVSC58B Fig. 39 typ is 0.89-0.93 at 0.1-0.7 A, VIN 3 V
TJ = {"m40C": 0, "25C": 1, "85C": 2, "125C": 3}         # SLVSC58B Fig. 42 / 43 curve used by TPS630701_FIG (revd.lib)
TJ_FOR_LOAD = {"typ": "25C", "85C": "85C", "105C": "125C"}   # running cases: U10 curve paired with the U1 temperature (ASSUMED)
# P1 cold-start boot sequence (wave-5 fix of WP08-VF-01). +5V load = external ports (behind U13, on from power-up) + board side
# (U3 input for the +3V3 load, and the other +5V loads; 375 mA of the 735 mA typical total). Both have their own pre-boot level.
# The board side and the ports rise to the full load (LOAD5 with 360 mA ports) in 0.1 ms, `delay` ms after +3V3 has been above
# 3.0 V without a break. The timer restarts if +3V3 falls below 2.7 V (ASSUMED).
PRE_BOARD = {"b05": 0.05, "b25": 0.25, "b50": 0.50}     # share of the board-side load; WP02 PREBOOT-LOAD_r1: actual value UNKNOWN
PRE_PORT = {"p0": 0.0, "p200": 0.200, "p360": 0.360}    # A, all ports together: none / SPEC RX + GPS / WP08 aggregate
CMOD_B = 100e-6                                         # option B study: module input capacitance on +5V_PORTS, ASSUMED (UNKNOWN)
# derated values (uF) of the Murata GRM21 0805 parts, whose DC-bias curves are UNKNOWN in the records: the archived owner
# derating table (fc01c_power_sim DERATE, "Murata curves, approximate") is reused, per part
GRM21_25V = {"1s": 9.0, "2s": 6.0}    # C5/C6/C60/C58/C62 22 uF 25 V (archived c45 value of a 10 uF 25 V 0805: conservative)
GRM21_10V_5V = 9.0                     # C7/C8/C9 22 uF 10 V at 5 V (archived c5v)
GRM21_C12 = 7.0                        # C12 10 uF 25 V at 4.6 V (archived c12)
# CL31A226KAHNNNE corners (revd.lib MLCC_CL31A226 k): tolerance +-10 % [S]; X5R +-15 % over temperature (EIA X5R
# definition); aging -5 % ASSUMED (UNKNOWN). esr/esl ASSUMED bounds (maker data UNKNOWN)
MLCC = {"hi": dict(k=1.10, esr=0.002, esl=0.5e-9), "typ": dict(k=1.0, esr=0.003, esl=1.0e-9),
        "lo": dict(k=0.90 * 0.85 * 0.95, esr=0.010, esl=1.5e-9)}
# C63/C64 loop parasitics from WP06 HANDOFF_r2 "C63/C64 ... loop data" (geometry) + extraction (track R):
#   C63: SERVO_V 0.8 mm x 2.74 mm + 1.0 mm x ~2.9 mm B.Cu + 1 via to J17.1; GND via-in-pad straight to J17.2.
#   C64: via-in-pad + F.Cu 1.5 mm x ~2.55 mm + 1 via to J17.1; GND 0.5 mm x 1.10 mm stub + via + ~7 mm in In1/In4 planes.
#   R: SERVO_V track from copper_revd (J17.1->C63.1 / C64.1) + GND via/plane 0.5 mOhm (C63) / 1.0 mOhm (C64) ASSUMED.
#   L: track over plane 0.15-0.35 nH/mm (parallel-plate mu0*h/w for h 0.1-0.2 mm, w 0.8-1.5 mm) + via 0.3-1.0 nH
#      (0.2 h (1 + ln(4h/d)) nH, h 1.6 mm, d 0.3 mm, partial barrel) -> loop 1.5 nH (lo) .. 5 nH (hi), ASSUMED bounds.
def c6x_loop(par):
    lo = par == "lo"
    return {"C63": (cu("SERVO_V", "J17.1->C63.1") + 0.0005, 5e-9 if lo else 1.5e-9),
            "C64": (cu("SERVO_V", "J17.1->C64.1") + 0.0010, 5e-9 if lo else 1.5e-9)}
# installer EEUFR1C102 across J17 [FR]: nominal 1000 uF / 28 mOhm (max Z 100 kHz 20 C); initial min 800 uF (-20 %);
# aged-cold 600 uF (-20 % tol and -25 % endurance) with 3 x ESR (84 mOhm: tan d may double after life [FR]; cold factor
# UNKNOWN, ASSUMED 3x); max 1200 uF for inrush. Leads: 15 nH, 4 mOhm ASSUMED (short leads soldered at J17).
INSTALLER = {"nom": dict(c=1000e-6, esr=0.028), "min": dict(c=800e-6, esr=0.028), "aged": dict(c=600e-6, esr=0.084),
             "max": dict(c=1200e-6, esr=0.028)}
J3_LEAD = {10: (0.0043, 67e-9), 15: (0.006, 100e-9), 25: (0.0093, 167e-9)}   # 20 AWG 33 mOhm/m + 1 mOhm contact; the
# archived 15 cm value (0.006 ohm, 100 nH; heli_system_sim LOADS j3_lead) scaled with length
SPICE_OPTS = ".options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear maxord=2 itl4=50"
# "interp" (output on the TSTEP grid) is used only for the 45 ms heli decks, as in heli_system_sim.py (memory). In the
# fast power decks it corrupted the first microseconds of the output in ngspice-46 shared mode (P6 test: batt -1007 V at
# 4 us before the plug-in at 10 us), so those decks store the raw time points.

# ======================================================================================== part list helpers (P format of
# heli_system_sim: (ref, lib, value, {pin: net}, sim, note); "RAW" entries carry a SPICE line in `value`)
class Parts:
    def __init__(self): self.P = []; self.W = []
    def R(self, ref, a, b, v, note=""): self.P.append((ref, "Device:R", f"{v:.6g}" if isinstance(v, float) else v, {"1": a, "2": b}, {}, note))
    def RW(self, ref, a, b, v, label): self.R(ref, a, b, float(v), label); self.W.append((ref, a, b, float(v), label))
    def C(self, ref, a, b, v, note=""): self.P.append((ref, "Device:C", v, {"1": a, "2": b}, {}, note))
    def L(self, ref, a, b, v, note=""): self.P.append((ref, "Device:L", v, {"1": a, "2": b}, {}, note))
    def V(self, ref, p, n, pts, note=""):
        self.P.append((ref, "Simulation_SPICE:VPWL", "PWL", {"1": p, "2": n}, {"Sim.Params": 'pwl="%s"' % " ".join(f"{t:.9g} {v:.6g}" for t, v in pts)}, note))
    def B(self, ref, p, n, kind, expr, note=""):
        self.P.append((ref, "Simulation_SPICE:BSOURCE", "B", {"1": p, "2": n}, {"Sim.Params": f'type="B" model="{kind}={expr}"'}, note))
    def D(self, ref, k, a, params, note=""):
        self.P.append((ref, "Simulation_SPICE:D", "D", {"1": k, "2": a}, {"Sim.Params": params}, note))
    def X(self, ref, lib, name, nodes, params="", note=""):
        self.P.append((ref, "SUBCKT", name, {str(i + 1): n for i, n in enumerate(nodes)}, {"Sim.Library": lib, "Sim.Name": name, "params": params,
                                                                                         "order": "positional"}, note))
    def raw(self, ref, line, nodes, note=""): self.P.append((ref, "RAW", line, {str(i + 1): n for i, n in enumerate(nodes)}, {}, note))
    def meas(self, ref, a, b, note=""): self.raw(ref, f"VI_{ref} {a} {b} 0", [a, b], note or "0 V current probe")

_ports = {}
def subckt_ports(lib, name):
    key = (lib, name)
    if key not in _ports:
        txt = open(lib, encoding="utf-8").read()
        m = re.search(r"^\.subckt\s+%s\s+([^\n]*)" % re.escape(name), txt, re.M | re.I)
        _ports[key] = [p for p in m.group(1).split() if "=" not in p and p.lower() != "params:"]
    return _ports[key]

def to_spice(P, title, tran, interp=False):
    nd = lambda n: "0" if n.upper() == "GND" else n
    out = [f"* {title}"]; libs = []; models = []
    for ref, lib, val, conn, sim, note in P:
        cmt = f" ; {note}" if note else ""
        if lib == "Device:R": out.append(f"R{ref} {nd(conn['1'])} {nd(conn['2'])} {val}{cmt}")
        elif lib == "Device:C": out.append(f"C{ref} {nd(conn['1'])} {nd(conn['2'])} {val}{cmt}")
        elif lib == "Device:L": out.append(f"L{ref} {nd(conn['1'])} {nd(conn['2'])} {val}{cmt}")
        elif lib == "Simulation_SPICE:VPWL":
            pts = re.search(r'pwl="([^"]*)"', sim["Sim.Params"]).group(1)
            out.append(f"V{ref} {nd(conn['1'])} {nd(conn['2'])} PWL({pts}){cmt}")
        elif lib == "Simulation_SPICE:BSOURCE":
            m = re.search(r'model="(\w)=(.*)"', sim["Sim.Params"])
            out.append(f"B{ref} {nd(conn['1'])} {nd(conn['2'])} {m.group(1).upper()}={m.group(2)}{cmt}")
        elif lib == "Simulation_SPICE:D":
            # SPICE diode: anode first (conn 1 = K, 2 = A)
            out.append(f"D{ref} {nd(conn['2'])} {nd(conn['1'])} DM_{ref}{cmt}"); models.append(f".model DM_{ref} D({sim['Sim.Params']})")
        elif lib == "RAW":
            out.append(" ".join(nd(t) for t in val.split()) + ("" if val.startswith(".") else cmt))
        else:   # subcircuit (heli_system_sim P entries use KiCad pin maps; Parts.X is positional)
            libp = sim["Sim.Library"]; name = sim["Sim.Name"]
            if libp not in libs: libs.append(libp)
            ports = subckt_ports(libp, name)
            if sim.get("order") == "positional": nodes = [conn[str(i + 1)] for i in range(len(ports))]
            else:
                pm = {pn.split("=")[1]: pn.split("=")[0] for pn in sim["Sim.Pins"].split()}
                nodes = [conn[pm[p]] for p in ports]
            prm = sim.get("params", "")
            out.append(f"X{ref} {' '.join(nd(n) for n in nodes)} {name}{(' ' + prm) if prm else ''}{cmt}")
    return "\n".join([out[0]] + [f'.include "{l}"' for l in libs] + out[1:] + models + [SPICE_OPTS + (" interp" if interp else ""), f".tran {tran}", ".end"]) + "\n"

# ======================================================================================== ngspice runner
P1_W5 = ("P1d_", "P1e_", "P1f_", "P1n_", "P1b_", "P1g_")
COLD_KEEP = ("vbat_u10", "p5v", "mcu3v3", "ll101#branch", "vi_u10i#branch", "q1_d", "vbat", "bt", "btm", "j3_1", "reg3v3_in", "p5v_ports", "pgs")
def ngspice_run(name, deck, tend, grid_dt, keep=None):
    DECKS.mkdir(parents=True, exist_ok=True); OUT.mkdir(parents=True, exist_ok=True)
    (DECKS / f"{name}.cir").write_text(deck, encoding="utf-8", newline="\n")
    os.add_dll_directory(BIN); os.environ["PATH"] = BIN + os.pathsep + os.environ["PATH"]
    ng = ctypes.CDLL(os.path.join(BIN, "ngspice.dll")); log = []
    F = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    E = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    cb = (F(lambda s, i, u: log.append(s.decode(errors="replace")) or 0), F(lambda s, i, u: 0), E(lambda *a: 0))
    ng.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    lines = deck.splitlines()
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    t0 = time.time()
    if ng.ngSpice_Circ(arr) != 0: raise SystemExit(f"{name}: load failed\n" + "".join(log[-60:]))
    ng.ngSpice_Command(b"run")
    class VI(ctypes.Structure):
        _fields_ = [("n", ctypes.c_char_p), ("t", ctypes.c_int), ("f", ctypes.c_short), ("r", ctypes.POINTER(ctypes.c_double)),
                    ("c", ctypes.c_void_p), ("l", ctypes.c_int)]
    ng.ngGet_Vec_Info.restype = ctypes.POINTER(VI); ng.ngSpice_CurPlot.restype = ctypes.c_char_p
    ng.ngSpice_AllVecs.restype = ctypes.POINTER(ctypes.c_char_p)
    pv = ng.ngSpice_AllVecs(ng.ngSpice_CurPlot()); names = []; i = 0
    while pv[i]: names.append(pv[i].decode()); i += 1
    d = {}
    for nm in names:
        p = ng.ngGet_Vec_Info(nm.encode())
        if p and p.contents.r: d[nm.lower()] = np.ctypeslib.as_array(p.contents.r, shape=(p.contents.l,)).copy()
    (OUT / f"{name}.log").write_text("".join(log), encoding="utf-8")
    t = d.pop("time", None)
    if t is None or t[-1] < tend * 0.999: raise SystemExit(f"{name}: incomplete run\n" + "".join(log[-60:]))
    ext = {k: (float(v.min()), float(t[v.argmin()]), float(v.max()), float(t[v.argmax()])) for k, v in d.items()}
    tg = np.arange(0, tend, grid_dt)
    grid = {k: np.interp(tg, t, v).astype(np.float32) for k, v in d.items() if keep is None or k in keep or k.startswith("xu10.")}
    np.savez_compressed(OUT / f"{name}.npz", t=tg, **grid)
    json.dump(ext, open(OUT / f"{name}_extremes.json", "w"))
    print(f"{name}: {len(t)} points, {len(d)} vectors, {time.time() - t0:.0f} s", flush=True)

# ======================================================================================== Rev D board
def vbatin_t(p, j3, j2, q1d, jct="VIN_JCT"):
    """VBAT_IN copper as a T between J3.1, J2.1 and Q1.3 from the three extracted pair resistances; D10 at the junction."""
    a, b, c = cu("VBAT_IN", "J3.1->Q1.3"), cu("VBAT_IN", "J3.1->J2.1"), cu("VBAT_IN", "J2.1->Q1.3")
    p.RW("RVJ3", j3, jct, (a + b - c) / 2, "VBAT_IN copper J3.1 -> junction")
    p.RW("RVJ2", j2, jct, (b + c - a) / 2, "VBAT_IN copper J2.1 -> junction")
    p.RW("RVQ1", jct, q1d, (a + c - b) / 2, "VBAT_IN copper junction -> Q1.3")
    p.X("D10", LIB_BASE, "SMF9V0CA", [jct, "GND"], note="D10 SMF9.0CA on VBAT_IN")

def board(p, cfg, cell="1s"):
    """Rev D FC power path from Q1_D. cfg: q1 (TYP/MAX/HOT/CGD55), eta, ilim, iss, load, ios, ron, sw (TPS2553/TPS2051C),
    ports_on (PWL or None), bank (MLCC corner name) ; node names follow heli_system_sim so heli_analyse.py can read them."""
    p.X("Q1", LIB_REVD, f"AO3401A_{cfg['q1']}", ["Q1_D", "PFET_G", "VBAT"], note="Q1 AO3401A (revd.lib)")
    p.R("R1", "PFET_G", "GND", "10k", "gate pull-down")
    p.D("D7", "VBAT", "PFET_G", "is=1e-14 n=1 rs=15 bv=10 ibv=5m cjo=60p", "D7 BZT52C10S (archived fit)")
    p.X("D1", LIB_BASE, "SMF9V0CA", ["VBAT", "GND"], note="D1 SMF9.0CA")
    p.RW("R105", "VBAT", "VBAT_U10", cu("VBAT", "Q1.2->U10.12"), "VBAT copper Q1.2 -> U10.12/13")
    m = MLCC["typ"]
    p.X("C1", LIB_REVD, "MLCC_CL31A226", ["VBAT_U10", "SNUB"], f"k={m['k']} esr={m['esr']} esl={m['esl']}", "C1 CL31A226 snubber")
    p.R("R2", "SNUB", "GND", "0.47", "R2 snubber")
    p.C("C5", "VBAT_U10", "C5_E", f"{3 * GRM21_25V[cell]:g}u", "C5 + C6 + C60 GRM21 22 uF 25 V (derated)"); p.R("R106", "C5_E", "GND", "2m")
    p.C("C61", "VBAT_U10", "GND", "10n", "C61")
    p.meas("U10I", "VBAT_U10", "U10_VIN", "U10 input current probe")
    if "tj" in cfg:
        p.X("U10", LIB_REVD, "TPS630701_FIG", ["U10_VIN", "U10_VIN", "P5V", "GND"], f"tj={TJ[cfg['tj']]} uvlo_f={cfg.get('uvlo_f', 1.85)}",
            f"U10 TPS630701, SLVSC58B Fig. 39/42/43 typical curves, TJ {cfg['tj']}")
    else: p.X("U10", LIB_REVD, "TPS630701_AVG", ["U10_VIN", "U10_VIN", "P5V", "GND"],
        f"eta={cfg['eta']} ilim={cfg['ilim']} iss={cfg['iss']} uvlo_f={cfg.get('uvlo_f', 1.85)}", "U10 TPS630701 averaged (EN via R41 10k)")
    p.C("C7", "P5V", "C7_E", f"{3 * GRM21_10V_5V + GRM21_25V['1s']:g}u", "C7-C9 22 uF 10 V + C62 22 uF 25 V (derated)"); p.R("R107", "C7_E", "GND", "1m")
    # load sequencing (cfg seq): the MCU-side loads (+3V3 load, rest of +5V) draw 5 % (ASSUMED reset/idle level) until
    # +3V3 has been above 3.0 V for ~1 ms (RC 1 ms, ASSUMED boot delay), then full; port loads draw from power-up
    # seq = "boot": as above, kept as run in wave 4. It is NOT a delay (WP08-VF-01): the load starts to rise as soon as +3V3
    # reaches 3.0 V. "delay": real delay after +3V3 >= 3.0 V and explicit pre-boot levels (see PRE_BOARD, PRE_PORT); "time": MCU-side and port loads at 5 % until 5 ms, full from 5.5 ms (pre-conditioning of
    # the P3/P4/P5 decks, whose start-up is not under test); "full": everything from power-up
    seq = cfg.get("seq", "full"); gx = gp = None
    if seq == "boot":
        p.B("BBT", "BT0", "GND", "v", "V(MCU3V3)>3.0 ? 1 : 0", "boot comparator"); p.R("RBT", "BT0", "BT", "1k"); p.C("CBT", "BT", "GND", "1u")
        g = "(0.05+0.95*min(1,max(V(BT),0)/0.63))*"
    elif seq == "delay":
        fb, td = PRE_BOARD[cfg["brd"]], cfg["delay"]; fp = PRE_PORT[cfg["port"]] / sum(PORTS.values())   # V(BTM) = time above threshold / td
        p.B("BCS", "BCR", "GND", "v", "V(MCU3V3)>(V(BCF)>0.5 ? 2.7 : 3.0) ? 1 : 0", "+3V3 comparator: 3.0 V rising, 2.7 V falling")
        p.R("RCS", "BCR", "BCF", "1k"); p.C("CCS", "BCF", "GND", "1n")
        p.B("BTI", "GND", "BTM", "i", f"V(BCF)>0.5 ? (V(BTM)<{1 + 0.2 / td:g} ? {1e-3 / td:g} : 0) : -V(BTM)*0.1", "boot delay timer")
        p.C("CTI", "BTM", "GND", "1u"); p.R("RTI", "BTM", "GND", "1G")
        p.B("BBG", "BT", "GND", "v", f"min(1,max(0,(V(BTM)-1)*{td / 0.1:g}))", "load gate (0..1)"); p.R("RBG", "BT", "GND", "1Meg")
        g, gx, gp = (f"({f:g}+{1 - f:g}*V(BT))*" for f in (fb, fb, fp))
    elif seq == "time":
        p.V("VBT", "BT", "GND", [(0, 0), (5e-3, 0), (5.5e-3, 1)], "load gate"); p.R("RBT", "BT", "GND", "1Meg")
        g = "(0.05+0.95*V(BT))*"
    else: g = ""
    p.B("B5X", "P5V", "GND", "i", f"{gx if gx is not None else g}{extra5(cfg['load']):.4f}*min(1,max(V(P5V),0)/4.0)", "rest of the +5V load")
    p.RW("R108", "P5V", "D8_A", cu("+5V", "U10.7->D8.2"), "+5V copper U10 -> D8")
    p.D("D8", "REG3V3_IN", "D8_A", "is=2e-6 n=1.05 rs=0.15 cjo=60p bv=40", "D8 B5819WS (archived fit)")
    p.RW("R108B", "REG3V3_IN", "P5V_U3", cu("REG3V3_IN", "D8.1->U3.3"), "REG3V3_IN copper D8 -> U3")
    p.C("C12", "P5V_U3", "C12_E", f"{GRM21_C12:g}u", "C12 10 uF 25 V (derated)"); p.R("R109", "C12_E", "GND", "3m")
    if cfg.get("u3ss"): p.X("U3", LIB_REVD, "AP63203_SS", ["P5V_U3", "P5V_U3", "L2_2", "GND"], note="U3 AP63203 averaged with 4 ms soft start")
    else: p.X("U3", LIB_HELI, "AP63203_AVG", ["P5V_U3", "P5V_U3", "L2_2", "GND"], note="U3 AP63203 averaged (heli_extra.lib)")
    p.R("R110", "L2_2", "P3V3", "0.035", "L2 DCR")
    p.C("C13", "P3V3", "C13_E", "22u", "C13 + C14 22 uF 10 V at 3.3 V (derated, archived)"); p.R("R111", "C13_E", "GND", "2m")
    p.RW("R112", "P3V3", "MCU3V3", cu("+3V3", "L2.2->U1.50"), "+3V3 copper L2 -> U1 (In2 pour not credited)")
    p.C("C16", "MCU3V3", "GND", "12u", "MCU/sensor/radio/SD decoupling (derated, archived)")
    p.B("B1", "MCU3V3", "GND", "i", f"{g}{I3V3}*min(1,max(V(MCU3V3),0)/2.8)", "+3V3 load 420 mA (archived)")
    p.RW("R113", "P5V", "U13_IN", cu("+5V", "U10.7->U13.1"), "+5V copper U10 -> U13")
    if cfg.get("optb"):   # OPTION STUDY, not the design: EN from U10 PG (96 % rising, 92 % falling, SLVSC58B 7.5), plus module capacitance
        p.B("BPG", "PGR", "GND", "v", "V(P5V)>(V(PGS)>0.5 ? 4.6 : 4.8) ? 1 : 0", "option B: U10 PG"); p.R("RPG", "PGR", "PGS", "1k"); p.C("CPG", "PGS", "GND", "10n")
        p.X("U13", LIB_REVD, "ISW_EN", ["U13_IN", "P5V_PORTS", "GND", "PGS"], f"ron={cfg['ron']} ios={U13_IOS['max']}", "U13 TPS2553, EN from PG (option B), IOS max")
        p.C("CMOD", "P5V_PORTS", "GND", f"{CMOD_B * 1e6:g}u", "module input capacitance (ASSUMED)")
    elif cfg.get("sw", "TPS2553") == "TPS2553":
        p.X("U13", LIB_REVD, "ISW_CL", ["U13_IN", "P5V_PORTS", "GND"], f"ron={cfg['ron']} ios={cfg['ios']}", "U13 TPS2553 RILIM 56.2k")
    else:
        p.X("U13", LIB_REVD, "ISW_CL", ["U13_IN", "P5V_PORTS", "GND"], f"ron=0.096 ios={cfg['ios']}", "U13 as-built TPS2051C (baseline)")
    p.C("C58", "P5V_PORTS", "C58_E", f"{GRM21_25V['1s']:g}u", "C58 22 uF 25 V (derated)"); p.R("R114", "C58_E", "GND", "2m")
    for j, i in PORTS.items():
        p.RW(f"RP{j}", "P5V_PORTS", f"{j}_1", cu("+5V_PORTS", f"U13.6->{j}.1"), f"+5V_PORTS copper U13 -> {j}.1")
        gate = ("V(PON)*" if cfg.get("ports_on") else "") + (g[:-1] if seq == "time" else gp[:-1] if gp and fp != 1 else "1")
        p.B(f"BP{j}", f"{j}_1", "GND", "i", f"{gate}*{i}*min(1,max(V({j}_1),0)/4.0)", f"{j} port load {i} A")
    if cfg.get("ports_on"):
        p.V("VPON", "PON", "GND", cfg["ports_on"], "port load gate (0..1)"); p.R("RPON", "PON", "GND", "1Meg")

def servo_bank(p, corner, installer, gj17="GND"):
    """J17 SERVO_V bank: C15/C16/C63/C64 (CL31A226, DC-bias model, corner), D6, optional installer EEUFR1C102.
    installer = None (missing) or a key of INSTALLER. corner: hi / typ / lo / uncredited (C63/C64 omitted, C15/C16 lo)."""
    m = MLCC["lo" if corner == "uncredited" else corner]
    par = "lo" if corner in ("lo", "uncredited") else "hi"
    prm = f"k={m['k']:.4f} esr={m['esr']} esl={m['esl']}"
    for ref in ("C15", "C16"):
        p.meas(ref, "J17_1", f"{ref}_A"); p.R(f"R{ref}", f"{ref}_A", f"{ref}_B", cu("SERVO_V", f"J17.1->{ref}.1"), f"{ref} track (extracted)")
        p.X(ref, LIB_REVD, "MLCC_CL31A226", [f"{ref}_B", "GND"], prm, f"{ref} CL31A226 22 uF 25 V")
    if corner != "uncredited":
        for ref, (r, l) in c6x_loop(par).items():
            p.meas(ref, "J17_1", f"{ref}_A"); p.R(f"R{ref}", f"{ref}_A", f"{ref}_L", f"{r:.6g}", f"{ref} loop R (WP06 HANDOFF_r2 + extraction)")
            p.L(f"L{ref}", f"{ref}_L", f"{ref}_B", f"{l * 1e9:g}n", f"{ref} loop L (bound)")
            p.X(ref, LIB_REVD, "MLCC_CL31A226", [f"{ref}_B", gj17], prm, f"{ref} CL31A226 22 uF 25 V")
    p.meas("D6", "J17_1", "D6_A"); p.R("RD6", "D6_A", "D6_B", cu("SERVO_V", "J17.1->D6.1"), "D6 track (extracted)")
    p.X("D6", LIB_BASE, "SMF9V0CA", ["D6_B", "GND"], note="D6 SMF9.0CA (fc01c_power.lib)")
    if installer:
        c = INSTALLER[installer]
        p.meas("CI", "J17_1", "CI_A")
        p.X("CINST", LIB_REVD, "EEUFR1C102", ["CI_A", gj17], f"c={c['c']:g} esr={c['esr']:g} esl=15n rlead=4m", f"installer EEUFR1C102 ({installer})")

# ======================================================================================== power cases (CR-WP02-03 r2 P1-P7)
def batt(p, voc_pts, rint, rlead=0.025, llead="0.3u"):
    p.V("V1", "BATT_OC", "GND", voc_pts, "battery EMF"); p.R("R101", "BATT_OC", "BATT", float(rint), "battery Rint")
    p.L("L101", "BATT", "LEAD", llead, "battery lead L"); p.R("R102", "LEAD", "J3_1", float(rlead), "leads + J3 contact")

def power_case(c):
    p = Parts(); k = c["kind"]; vb = c["vb"]
    if k == "cold":   voc = [(0, 0), (10e-6, 0), (11e-6, vb)]; tend = c.get("tend", 15e-3)
    elif k == "ramp": voc = [(0, 0), (10e-6, 0), (11e-6, 3.6), (8e-3, 3.6), (48e-3, 1.8)]; tend = 48e-3
    elif k in ("step", "short", "short2051"):
        v0 = max(vb, 3.6); voc = [(0, 0), (10e-6, 0), (11e-6, v0), (6e-3, v0), (8e-3, vb)]
        tend = 25e-3 if k == "step" else 64e-3
    elif k == "servo_same":   # running FC (started at >= 3.6 V, then the pack at vb), servo profile from 12 ms
        v0 = max(vb, 3.6); voc = [(0, 0), (10e-6, 0), (11e-6, v0), (6e-3, v0), (8e-3, vb)]; tend = 28e-3
    elif k == "hotplug": voc = [(0, 0), (10e-6, 0), (10e-6 + 50e-9, vb)]; tend = 1.2e-3
    batt(p, voc, c["rint"], c.get("rlead", 0.025), c.get("llead", "0.3u"))
    vbatin_t(p, "J3_1", "J2_1", "Q1_D")
    cfg = dict(q1=c["q1"], eta=c.get("eta", ETA_U10), ilim=U10_ILIM[c.get("ilim", "min")], iss=c.get("iss", 1.0), load=c["load"],
               ios=c.get("ios", U13_IOS["typ"]), ron=U13_RON["typ"], sw="TPS2051C" if k == "short2051" else "TPS2553",
               uvlo_f=c.get("uvlo_f", 1.85), seq=c.get("seq", "time"))
    for x in ("tj", "port", "brd", "delay", "u3ss", "optb"):
        if x in c: cfg[x] = c[x]
    if k == "step":
        pts = [(0, 1), (12e-3, 1)]; t = 12e-3
        while t < 22e-3: pts += [(t + 1e-6, 0), (t + 1e-3, 0), (t + 1e-3 + 1e-6, 1), (t + 2e-3, 1)]; t += 2e-3
        cfg["ports_on"] = pts
    board(p, cfg, "2s" if vb > 5 else "1s")
    if k in ("short", "short2051"):
        p.V("VSH", "SHC", "GND", [(0, 0), (12e-3, 0), (12e-3 + 50e-9, 1), (62e-3, 1), (62e-3 + 50e-9, 0)], "short control")
        p.R("RSH", "SHC", "GND", "1Meg")
        p.raw("SSH", f"SSH {c['port']}_1 0 SHC 0 SWSH", [f"{c['port']}_1"], "hard short 10 mOhm at the port pin 1")
        p.raw("MSW", ".model SWSH SW(ron=0.01 roff=1e6 vt=0.5 vh=0.1)", [])
    if k == "servo_same":   # servos on J17 from the same pack, their own leads (archived servo_1s/servo_2s profile)
        p.L("L102", "BATT", "SLEAD", "0.3u", "servo lead L"); p.R("R115", "SLEAD", "J17_1", 0.025, "servo leads + J17")
        servo_bank(p, "typ", None)
        for j in ("11", "12", "13"): p.RW(f"RS{j}", "J17_1", f"J{j}_2", cu("SERVO_V", f"J17.1->J{j}.2"), f"SERVO_V copper -> J{j}.2")
        pts = [(0, 0), (12e-3, 0)]; t = 12e-3
        for _ in range(3): pts += [(t + 50e-6, 4), (t + 2e-3, 4), (t + 2e-3 + 50e-6, 0), (t + 4e-3, 0)]; t += 4e-3
        pts += [(t + 50e-6, 6), (t + 3e-3, 6), (t + 3e-3 + 50e-6, 0)]
        p.V("V2", "PSERVO", "GND", pts, "servo current (A)"); p.R("R119", "PSERVO", "GND", "1Meg")
        for j in ("11", "12", "13"): p.B(f"BS{j}", f"J{j}_2", "GND", "i", f"V(PSERVO)/3*min(1,max(V(J{j}_2),0)/2.0)", f"servos on J{j}")
    tran = "2n 1.2m 0 5n" if k == "hotplug" else f"1u {tend * 1e3:g}m 0 0.5u"
    return to_spice(p.P, f"FC-01 Rev D power case {c['name']}", tran), tend, (2e-8 if k == "hotplug" else 1e-6), p

# U10 settings of the wave-5 cold starts: three typical datasheet temperatures, and one ASSUMED conservative corner (flat eta
# 0.80 and 0.8 A soft-start limit: 0.39 A out at 3.05 V, about the -40 C typical curve, so it is not a guaranteed minimum)
U10_SRC = {"F25C": dict(tj="25C"), "Fm40C": dict(tj="m40C"), "F125C": dict(tj="125C"), "ASSUMED": dict(eta=0.80, iss=0.8)}
P1_CORNERS = (("typ", "TYP"), ("typ", "MAX"), ("105C", "HOT"))   # (full-load level, Q1 model)
def p1_w5_cases():
    """Wave-5 cold starts. P1d: as designed, real delay, 1 ms; P1e: as P1d with 10 ms (worst source only); P1f: full load from
    t = 0 (bounding); P1n: as P1d without the U3 soft start (shows its effect); P1b / P1g: OPTION STUDY, NOT THE DESIGN: as
    P1d / P1f with U13 held off until U10 PG (option B of WP02 DR-ENG01_start_r1), then switched on."""
    C = []
    for src, u10 in U10_SRC.items():
        for vb in (3.3, 3.2):
            for rint in (0.06, 0.10):
                for load, q1 in P1_CORNERS:
                    b = dict(kind="cold", vb=vb, rint=rint, load=load, q1=q1, tend=25e-3, src=src, **u10)
                    tag = f"{vb}V_{int(rint*1e3)}m_{load}_{q1}_{src}"
                    def add(g, port, brd, td, u3ss=True, **kw):
                        name = f"{g}_{tag}_{port}_{brd}" if brd != "full" else f"{g}_{tag}_full"
                        C.append(dict(b, name=name, seq="full" if brd == "full" else "delay", port=port, brd=brd, delay=td, u3ss=u3ss, **kw))
                    add("P1f", "p360", "full", 0); add("P1g", "p360", "full", 0, optb=True)
                    for port in PRE_PORT:
                        for brd in PRE_BOARD:
                            add("P1d", port, brd, 1)
                            if vb == 3.3 and rint == 0.10 and q1 != "TYP": add("P1e", port, brd, 10)
                            if port != "p0": add("P1b", port, brd, 1, optb=True)
                            if vb == 3.3 and port == "p360": add("P1n", port, brd, 1, u3ss=False)
    return C
def power_cases():
    C = []
    for vb in (3.3, 3.2):
        for rint in (0.06, 0.10):
            for load in LOAD5:
                for q1 in ("TYP", "MAX", "HOT"):
                    for iss in U10_ISS:
                        for seq in ("boot", "full"):
                            for eta in (0.80, 0.90):
                                if eta == 0.90 and (seq == "full" or q1 == "TYP"): continue   # eta sensitivity on the boot-sequenced set
                                C.append(dict(name=f"P1_cold_{vb}V_{int(rint*1e3)}m_{load}_{q1}_iss{iss}_{seq}_eta{eta:.2f}", kind="cold",
                                              vb=vb, rint=rint, load=load, q1=q1, iss=iss, seq=seq, eta=eta))
    for rint in (0.06, 0.10):
        for load in LOAD5:
            for q1 in ("TYP", "MAX", "HOT"):
                C.append(dict(name=f"P2_ramp_{int(rint*1e3)}m_{load}_{q1}", kind="ramp", vb=3.6, rint=rint, load=load, q1=q1))
    for vb in (2.7, 3.3):
        for rint in (0.06, 0.10):
            for load in LOAD5:
                for q1 in ("MAX", "HOT"):
                    C.append(dict(name=f"P3_step_{vb}V_{int(rint*1e3)}m_{load}_{q1}", kind="step", vb=vb, rint=rint, load=load, q1=q1))
                    for ios in U13_IOS:
                        C.append(dict(name=f"P4_short_J7_{vb}V_{int(rint*1e3)}m_{load}_{q1}_ios{ios}", kind="short", vb=vb, rint=rint,
                                      load=load, q1=q1, ios=U13_IOS[ios], port="J7"))
        for port in ("J8", "J9"):
            C.append(dict(name=f"P4_short_{port}_{vb}V_100m_105C_HOT_iosmax", kind="short", vb=vb, rint=0.10, load="105C", q1="HOT",
                          ios=U13_IOS["max"], port=port))
        for ios in TPS2051C_IOS:
            C.append(dict(name=f"P5_short2051_J7_{vb}V_100m_85C_MAX_ios{ios}", kind="short2051", vb=vb, rint=0.10, load="85C", q1="MAX",
                          ios=TPS2051C_IOS[ios], port="J7"))
    for vb in (3.0, 3.3):
        C.append(dict(name=f"P3b_servo_same_1s_{vb}V_60m_MAX_NOT_SUPPORTED", kind="servo_same", vb=vb, rint=0.06, load="typ", q1="MAX"))
    for q1 in ("CGD55", "TYP"):
        C.append(dict(name=f"P6_hotplug_2s_{q1}", kind="hotplug", vb=8.4, rint=0.03, load="typ", q1=q1))
        C.append(dict(name=f"P6_hotplug_2s_1uH_{q1}", kind="hotplug", vb=8.4, rint=0.03, load="typ", q1=q1, rlead=0.05, llead="1u"))
    for q1 in ("TYP", "MAX"):
        C.append(dict(name=f"P7_servo_2s_7.0V_80m_{q1}", kind="servo_same", vb=7.0, rint=0.08, load="typ", q1=q1))
    # wave 5 (WP08-VF-01 / VF-02): the cases above are unchanged. Running cases again with the SLVSC58B typical curves
    # (group suffix "c"); P6 is not repeated (it ends 1.2 ms after plug-in and checks VIN, VGS and VDS peaks only)
    for c in list(C):
        g = c["name"].split("_")[0]
        if g in ("P2", "P3", "P3b", "P4", "P5", "P7"):
            C.append(dict(c, name=c["name"].replace(g, g + "c", 1), tj=TJ_FOR_LOAD[c["load"]]))
    C += p1_w5_cases()
    return {c["name"]: c for c in C}

# ======================================================================================== heli cases (CR-WP03-03 r2/r3)
def heli_cases():
    C = {}
    def add(name, **kw): C[name] = dict(name=name, **kw)
    # ENG-03 wiring matrix: H0 archived J2.1+J2.2; H1 J2.2 open + J3.2 FC ground lead; H2 J3.1 + J3.2, J2.1/J2.2 open
    add("H0_76", topo="H0", prof="flight_2s", lead=15, bank="typ", inst="nom")
    for lead in (10, 25): add(f"H1_76_lead{lead}", topo="H1", prof="flight_2s", lead=lead, bank="typ", inst="nom")
    add("H2_76", topo="H2", prof="flight_2s", lead=15, bank="typ", inst="nom")
    add("H2_68", topo="H2", prof="flight_2s_low", lead=15, bank="typ", inst="nom")
    for n in list(C): add(n.replace("_", "c_", 1), **{k: v for k, v in C[n].items() if k != "name"}, tj="25C")   # wave 5: SLVSC58B curves
    # ENG-04 matrix on H1 (15 cm lead): fitted (installer nominal / initial min / aged-cold) and installer missing
    for prof in ("flight_2s", "flight_2s_low", "flight_2s_lightservo"):
        for bank, inst in (("typ", "nom"), ("lo", "min"), ("lo", "aged"), ("typ", None), ("lo", None), ("uncredited", None)):
            add(f"S_{prof}_{bank}_{inst or 'missing'}", topo="H1", prof=prof, lead=15, bank=bank, inst=inst)
    return C

def heli_build(c):
    os.environ["FC01_FAB"] = "1"; os.environ["FC01_R3"] = "41.2k"
    sys.path.insert(0, str(SIM))
    import heli_system_sim as hs
    base_sc = dict(hs.SCEN["flight_2s_low_fixed" if c["prof"] == "flight_2s_low" else "flight_2s_fixed"])
    if c["prof"] == "flight_2s_lightservo": base_sc["servo"] = "light"
    base_sc.pop("servo_cap", None)   # replaced by servo_bank(); flight_2s_low keeps the archived wide-input BEC (UVLO 3.5 V)
    base_sc["j3"] = c["topo"] in ("H1", "H2")
    hs.LOADS["j3_lead"] = J3_LEAD[c["lead"]]
    P, W = hs.build(base_sc)
    drop = {"Q1", "R1", "D7", "R105", "D1", "C1", "R2", "C4", "R106", "U10", "C6", "R107", "R108", "D8", "R108B", "C12", "R109", "U3",
            "R110", "C13", "R111", "R112", "C16", "B1", "R113", "B2", "C14", "R116", "C220", "R260", "D6", "RS11", "RS12", "RS13",
            "RS14", "RS14L", "D10", "R401", "R402", "R403"}
    def drop_wire(label):
        refs = [w[0] for w in W if w[4] == label]
        assert len(refs) == 1, (label, refs)
        drop.update({refs[0], "L" + refs[0][1:], "RD" + refs[0][1:]})
    if c["topo"] in ("H1", "H2"): drop_wire("J2.2 GND wire (ESC -> FC)")
    if c["topo"] == "H1": drop_wire("J3.1 battery lead (+)")
    if c["topo"] == "H2": drop_wire("J2.1 VBAT_IN wire (ESC -> FC)")
    p = Parts()
    p.P = [x for x in P if x[0] not in drop]; p.W = [w for w in W if w[0] not in drop]
    vbatin_t(p, "J3_1", "J2_1", "Q1_D")
    p.R("RJ3OPEN", "J3_1", "GND", "1G", "keeps J3.1 defined when unwired")
    board(p, dict(**({"tj": c["tj"]} if "tj" in c else {}), q1="TYP", eta=ETA_U10, ilim=U10_ILIM["min"], iss=1.0, load="typ", ios=U13_IOS["typ"], ron=U13_RON["typ"]), "2s")
    servo_bank(p, c["bank"], c["inst"], "GJ17")
    for j in ("11", "12", "13"): p.RW(f"RS{j}", "J17_1", f"J{j}_2", cu("SERVO_V", f"J17.1->J{j}.2"), f"SERVO_V copper J17.1 -> J{j}.2")
    p.R("RS14", "J17_1", "J14_2", float(cu("SERVO_V", "J17.1->J14.2")), "SERVO_V copper -> J14.2 (tail ESC red wire not connected)")
    p.R("RS14L", "J14_2", "GND", "1Meg", "J14.2 open")
    return to_spice(p.P, f"FC-01 Rev D heli case {c['name']}", hs.TRAN, interp=True), hs.TEND, 2e-6, p, hs

def inrush_cases():
    """BEC / HV-direct plug-in into the fully fitted J17 bank (CR-WP03-03 r3 'Source connection'): max C (installer 1200 uF,
    MLCC hi), minimum path impedance (BEC output wire 13 mOhm -> 0.65x ASSUMED min, 150 nH). Sources: the heli BEC model
    (10 A limit, 100 uF / 25 mOhm output cap) pre-charged at the set-point, and a stiff source (30 mOhm)."""
    C = {}
    for v in (6.0, 8.4, 9.0):
        for src in ("bec", "stiff"):
            C[f"I_{src}_{v}V"] = dict(name=f"I_{src}_{v}V", v=v, src=src)
    return C

def inrush_build(c):
    p = Parts(); v = c["v"]
    p.V("VSW", "SWC", "GND", [(0, 0), (20e-6, 0), (20e-6 + 50e-9, 1)], "plug-in at 20 us"); p.R("RSWC", "SWC", "GND", "1Meg")
    if c["src"] == "bec":
        # pre-charged BEC output: gm stage (source only, 10 A limit) + 100 uF / 25 mOhm output cap
        p.V("VSET", "VSET", "GND", [(0, v), (1, v)], "BEC set-point"); p.R("RSET", "VSET", "GND", "1Meg")
        p.B("BCTL", "BCTL0", "GND", "v", f"60*(V(VSET)-V(BEC_O))", "BEC loop"); p.R("RBL", "BCTL0", "BCTL", "1k"); p.C("CBL", "BCTL", "GND", "20n")
        p.B("BOUT", "GND", "BEC_O", "i", "min(max(V(BCTL),0),10)", "BEC output (10 A limit)")
        p.C("CBO", "BEC_O", "CBO_E", "100u", "BEC output cap"); p.R("RBO", "CBO_E", "GND", "0.025")
        p.R("RBMIN", "BEC_O", "GND", "2k")
        src = "BEC_O"
    else:
        p.V("VS", "VS", "GND", [(0, v), (1, v)], "stiff source"); p.R("RS0", "VS", "VS_R", 0.03, "source R"); src = "VS_R"
    p.raw("SPL", f"SPL {src} PLUG SWC 0 SWPL", [src, "PLUG"], "connector make"); p.raw("MPL", ".model SWPL SW(ron=1m roff=1e9 vt=0.5 vh=0.1)", [])
    p.L("LW", "PLUG", "WIRE_R", "150n", "wire L"); p.meas("J17", "WIRE_R", "WIRE_M"); p.R("RW", "WIRE_M", "J17_1", f"{0.013 * 0.65:.5f}", "wire R (min)")
    servo_bank(p, "hi", "max", "GND")
    for k in ("C15_B", "C16_B", "C63_B", "C64_B"): pass
    # initial conditions: bank discharged, BEC output cap charged
    ic = [".ic V(BEC_O)=%g V(CBO_E)=%g" % (v, v)] if c["src"] == "bec" else []
    deck = to_spice(p.P, f"FC-01 Rev D J17 plug-in {c['name']}", "10n 3m 0 20n").replace(".end\n", "\n".join(ic) + ("\n" if ic else "") + ".end\n")
    return deck, 3e-3, 1e-7, p

# ======================================================================================== AO3401A model check (CR-WP02-05)
def dccheck():
    """DC points at the [UMW]/[AOS] test conditions and AC Ciss/Crss at VDS -15 V, f 1 MHz, for every AO3401A model."""
    rows = []
    for mdl in ("TYP", "CGD55", "MAX", "HOT"):
        for vgs, idr in ((-10, -4.2), (-4.5, -4.0), (-2.5, -1.0)):
            deck = "\n".join([f"* AO3401A_{mdl} RDS(on) at VGS {vgs} V, ID {idr} A", f'.include "{LIB_REVD}"',
                              f"X1 d g 0 AO3401A_{mdl}", f"VG g 0 {vgs}", f"ID d 0 {-idr}", ".op", ".end"])
            d = op_run(deck); rows.append(dict(model=mdl, vgs=vgs, id=idr, rds_mohm=abs(d["d"] / idr) * 1e3))
        for kind in ("ciss", "crss"):
            if kind == "ciss": src = ["VD d 0 DC -15", "VG g 0 DC 0 AC 1"]; probe = "vg#branch"
            else: src = ["VD d 0 DC -15 AC 1", "VG g 0 DC 0"]; probe = "vg#branch"
            deck = "\n".join([f"* AO3401A_{mdl} {kind}", f'.include "{LIB_REVD}"', f"X1 d g 0 AO3401A_{mdl}"] + src + [".ac lin 1 1meg 1meg", ".end"])
            d = op_run(deck, ac=True); rows.append(dict(model=mdl, kind=kind, pF=abs(d[probe].imag) / (2 * math.pi * 1e6) * 1e12))
    return rows

def op_run(deck, ac=False):
    os.add_dll_directory(BIN); os.environ["PATH"] = BIN + os.pathsep + os.environ["PATH"]
    ng = ctypes.CDLL(os.path.join(BIN, "ngspice.dll")); log = []
    F = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    E = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    cb = (F(lambda s, i, u: log.append(s.decode(errors="replace")) or 0), F(lambda s, i, u: 0), E(lambda *a: 0))
    ng.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    lines = deck.splitlines(); arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    if ng.ngSpice_Circ(arr) != 0: raise SystemExit("load failed\n" + "".join(log[-30:]))
    ng.ngSpice_Command(b"run")
    class VI(ctypes.Structure):
        _fields_ = [("n", ctypes.c_char_p), ("t", ctypes.c_int), ("f", ctypes.c_short), ("r", ctypes.POINTER(ctypes.c_double)),
                    ("c", ctypes.POINTER(ctypes.c_double)), ("l", ctypes.c_int)]
    ng.ngGet_Vec_Info.restype = ctypes.POINTER(VI); ng.ngSpice_CurPlot.restype = ctypes.c_char_p
    ng.ngSpice_AllVecs.restype = ctypes.POINTER(ctypes.c_char_p)
    pv = ng.ngSpice_AllVecs(ng.ngSpice_CurPlot()); out = {}; i = 0
    while pv[i]:
        nm = pv[i].decode(); i += 1; p = ng.ngGet_Vec_Info(nm.encode())
        if p and p.contents.r: out[nm.lower()] = p.contents.r[0]
        elif p and p.contents.c: out[nm.lower()] = complex(p.contents.c[0], p.contents.c[1])
    ng.ngSpice_Command(b"remcirc")
    return out

# ======================================================================================== driver
GROUPS = {"power": power_cases, "heli": heli_cases, "inrush": inrush_cases}
def run_case(group, name):
    c = GROUPS[group]()[name]
    if group == "power": deck, tend, dt, p = power_case(c)
    elif group == "heli":
        deck, tend, dt, p, hs = heli_build(c)
        json.dump({"parts": [[x[0], x[1], x[2], x[3], x[5]] for x in p.P], "wires": p.W}, open(OUT / f"{name}_parts.json", "w"), indent=0)
    else: deck, tend, dt, p = inrush_build(c)
    OUT.mkdir(parents=True, exist_ok=True)
    if group != "heli": json.dump({"parts": [[x[0], x[1], x[2], x[3], x[5]] for x in p.P], "wires": p.W}, open(OUT / f"{name}_parts.json", "w"), indent=0)
    ngspice_run(name, deck, tend, dt, COLD_KEEP if name.startswith(P1_W5) else None)   # many cases: save disk

def run_group(group, jobs, only=None):
    names = [n for n in GROUPS[group]() if not only or any(o in n for o in only)]
    OUT.mkdir(parents=True, exist_ok=True); DECKS.mkdir(parents=True, exist_ok=True)
    # FC01_REVD_RESUME=1: skip cases whose output already exists (resuming an interrupted run; the decks are deterministic)
    skip = [n for n in names if os.environ.get("FC01_REVD_RESUME") == "1" and (OUT / f"{n}.npz").exists()]
    if skip: print(f"{group}: resuming, {len(skip)} cases already done", flush=True)
    pending = [n for n in names if n not in skip]; running = {}; bad = []; t0 = time.time()
    while pending or running:
        while pending and len(running) < jobs:
            n = pending.pop(0)
            running[n] = subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--one", group, n],
                                          stdout=open(OUT / f"{n}.stdout", "w"), stderr=subprocess.STDOUT)
        for n, pr in list(running.items()):
            if pr.poll() is not None:
                if pr.returncode != 0: bad.append(n)
                del running[n]
        time.sleep(0.2)
    print(f"{group}: {len(names)} cases, {len(bad)} failed, {time.time() - t0:.0f} s", flush=True)
    if bad: print("failed:", bad, flush=True)
    return names, bad

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "--one": run_case(a[1], a[2]); sys.exit(0)
    jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else max(1, (os.cpu_count() or 4) - 2)
    only = a[a.index("--only") + 1].split(",") if "--only" in a else None
    group = a[0] if a else "all"
    fails = []
    if group in ("dccheck", "all"):
        OUT.mkdir(parents=True, exist_ok=True)
        rows = dccheck(); json.dump(rows, open(OUT / "dccheck.json", "w"), indent=1)
        for r in rows: print(r)
    for g in ("power", "inrush", "heli"):
        if group in (g, "all"): fails += run_group(g, jobs, only)[1]
    if group in ("heli", "all"):   # cases that abort ("Timestep too small"): partial results up to the abort
        subprocess.run([sys.executable, "-I", "-B", str(HERE / "missing_partial.py")], check=False)
    if group in ("report", "all") or group in GROUPS:
        sys.path.insert(0, str(HERE)); import revd_report
        revd_report.main(group)
    sys.exit(1 if fails else 0)
