"""FC-01 Rev C full-system test: the board in a flying 2S helicopter (KiCad 10 schematic -> ngspice).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I heli_system_sim.py            # all scenarios, in parallel
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I heli_system_sim.py flight_2s   # one

System (each scenario):  2S pack -> XT30 -> distribution
    -> main ESC (24 kHz chopped input current, input caps, regen on throttle chop) -> J2 harness (JST-SH 28 AWG):
       J2.1 VBAT_IN powers the FC, J2.2 GND, J2.3 ESC current-sensor output, J2.4 ESC telemetry TX, J2.5 M1 throttle in
    -> tail ESC (motor-driven tail) power leads; its signal lead on J14 (M8 + GND)
    -> BEC (6.0 V, 10 A limit, 0.3 V dropout, cannot sink) -> J17 -> SERVO_V -> 3 swash servos on J11/J12/J13 (M5-M7, 333 Hz)
    -> RPM sensor (3.3 V push-pull, ground at the ESC) on J18
    optional: J3 also wired to the pack (scenario *_j3): a second FC power/ground path in parallel with J2.
Every load ground returns to the pack by its own lead AND is tied to the FC ground through its signal lead: the FC ground
is node 0 and each connector GND pin is a separate node joined to it through the ground-plane resistance.

Board side (from fc01c_power_sim.py, FC01_FAB=1): Q1 AO3401A, D1/D10 SMF9.0CA, C1 snubber, U10 TPS63061 (averaged),
U3 AP63203 (averaged), copper resistances extracted from the routed board, +3V3 / +5V_PORTS loads, SERVO_V caps + D6.
Signal side: MCU push-pull outputs (40 ohm, from +3V3 at the MCU), the ESC/servo input loads, the U1 input pins
(pull-ups, ESD diode to VSS), the RPM protection chain (D11, R40, D12, C59), the VBAT and ESC-current dividers.

Outputs in out_heli/<scenario>/: nodes.csv (every node min/max/mean), wires.csv (current in every modelled wire,
contact and copper path), waveforms.csv (every node, 10 us steps), timeline.csv, plots.svg; plus out_heli/<scenario>.npz.
Assumed load and wiring values are in LOADS below, each with its basis; Codex's independent set is
codex-junior/K_system_sim/loads.md."""
import os, sys, json, time, ctypes, subprocess
os.environ["FC01_FAB"] = "1"
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import fc01c_power_sim as base   # board models, copper, KiCad schematic writer

base.KDIR = os.path.join(base.RUN_ROOT, "kicad_heli")
OUT = os.path.join(base.RUN_ROOT, "out_heli")
BIN = base.BIN
LAY = base.LAYOUT
R3_SPICE = {"20k": "20k", "41.2k": "41.2k"}[os.environ.get("FC01_R3", "20k")]
R3_OHMS = float(R3_SPICE[:-1]) * 1000
R4_OHMS, C2_FARADS = 10e3, 100e-9
J2_TO_J3_OHMS = base.cu("VBAT_IN", "J3.1->J2.1") if base.COPPER_OVERRIDE else 0.0205

# ---------------------------------------------------------------------------------------------------- assumptions
LOADS = dict(
    # wiring: copper 28 AWG 0.213 ohm/m, 26 AWG 0.134, 22 AWG 0.053, 20 AWG 0.033, 14 AWG 0.0083; ~1 uH/m for a lead pair
    pack_lead=(0.0015, 20e-9),        # pack -> XT30 -> distribution, each conductor (14 AWG 5 cm + XT30 contact)
    esc_lead=(0.002, 40e-9),          # distribution -> main ESC, each conductor
    tail_lead=(0.004, 60e-9),         # 20 AWG 10 cm + joint, each conductor
    bec_lead=(0.006, 60e-9),          # 22 AWG 10 cm + joint, each conductor
    j2_wire=(0.041, 100e-9),          # JST-SH 28 AWG 10 cm (21 mOhm) + 2 crimp contacts (2 x 10 mOhm), each wire
    servo_wire=(0.030, 150e-9),       # 26 AWG 15 cm (20 mOhm) + 2.54 mm header contact (10 mOhm), each wire
    bec_out_wire=(0.013, 150e-9),     # 22 AWG 15 cm + J17 pad, each conductor
    rpm_wire=(0.061, 200e-9),         # 30 AWG 15 cm + contacts
    j3_lead=(0.006, 100e-9),          # *_j3 scenarios: 20 AWG 15 cm to J3, each conductor
    gnd_plane=0.0015,                 # FC ground plane between a connector GND pin and the board centre (In1+In4, 0.5 oz)
    vbatin_j2_q1=LAY["vbatin_shared"] + LAY["vbatin_q1"] + J2_TO_J3_OHMS,   # J2.1 -> Q1.3 via the J3 end of the VBAT_IN strip
    esc_cin=("470u", 0.03, "10u"),    # main ESC input: 470 uF low-ESR electrolytic (ESR 30 mOhm) + 10 uF MLCC
    tail_cin=("100u", 0.05),
    bec_cout=("100u", 0.025), bec_set=6.0, bec_gm=60.0, bec_ilim=10.0, bec_tau=20e-6, bec_eta=0.85, bec_drop=0.3,   # Castle CC BEC class (Codex loads.md): 7 A cont / 10 A peak
    servo_cin=("10u", 0.1), servo_idle=0.015,
    esc_in=(47e3, "30p"),             # receiver input (Codex loads.md: servo 47 k || 30 pF, ESC 47 k)
    mcu_rout=40.0, mcu_pin_c="5p", mcu_pullup=40e3,
    esc_cur_mv_per_a=60.0,            # ESC current-sensor output (V/A x 1000), referenced to the ESC ground
    chop_hz=24e3,
)

# compressed flight (ms). main = average ESC input current (A, negative = regen into the pack), duty = ESC PWM duty
def pw(*pts): return [(t * 1e-3, v) for t, v in pts]
FLIGHT = dict(
    main=pw((0, 0), (1, 0.2), (8, 0.2), (12, 10), (15, 10), (16, 35), (21, 35), (21.3, -8), (22.8, -8), (23.1, 0.3), (27, 0.3),
            (27.5, 30), (31, 30), (31.5, 12), (45, 12)),
    duty=pw((0, 0.05), (8, 0.05), (12, 0.6), (15, 0.6), (16, 0.95), (21, 0.95), (21.3, 0.25), (22.8, 0.25), (23.1, 0.05),
            (27, 0.05), (27.5, 0.9), (31, 0.9), (31.5, 0.6), (45, 0.6)),
    tail=pw((0, 0), (1, 0.1), (8, 0.1), (12, 2.5), (15, 2.5), (15.2, 6), (16.2, 6), (16.3, 4), (17.3, 4), (17.4, 6), (18.4, 6),
            (18.5, 4), (19.5, 4), (19.6, 6), (21, 6), (21.3, -1.5), (22.0, -1.5), (22.2, 0.3), (27, 0.3), (27.5, 5), (31, 5),
            (31.5, 3), (45, 3)),
)
def servo_prof(k):
    """k = 0,1,2 for S1-S3: idle, staggered cyclic moves, collective punch + brake, chop collective + brake, bailout,
    S2 stall (binding) 33-37 ms, fast cyclic jitter 38-42 ms. Negative = braking current pushed back into SERVO_V."""
    p = [(0, 0), (12 + 0.5 * k, 0), (12.05 + 0.5 * k, 1.2), (12.8 + 0.5 * k, 1.2), (12.85 + 0.5 * k, -0.6), (13.15 + 0.5 * k, -0.6),
         (13.2 + 0.5 * k, 0), (15, 0), (15.05, 2.2), (17, 2.2), (17.05, -1.2), (17.55, -1.2), (17.6, 0), (21.2, 0), (21.25, 2.0),
         (23.2, 2.0), (23.25, -1.0), (23.75, -1.0), (23.8, 0), (27, 0), (27.05, 2.2), (29, 2.2), (29.05, -1.2), (29.5, -1.2),
         (29.55, 0)]
    if k == 1: p += [(33, 0), (33.05, 3.0), (37, 3.0), (37.05, 0)]
    t = 38.0 + 0.33 * k
    while t < 42:
        p += [(t, 0), (t + 0.05, 1.5), (t + 0.5, 1.5), (t + 0.55, -0.7), (t + 0.75, -0.7), (t + 0.8, 0)]; t += 1.0
    p += [(45, 0)]
    return pw(*p)
def servo_prof_light(k):
    """Codex loads.md servo values: 50 mA idle, 0.65 A moving, 2.0 A stall, -0.25 A for 250 us when braking; same timing."""
    def sc(pts):
        out = []
        for t, v in pts:
            out.append((t, 0.65 * v / 2.2 if v > 0 and v < 2.9 else (2.0 if v >= 2.9 else (-0.25 if v < 0 else 0))))
        return out
    raw = [(t * 1e3, v) for t, v in servo_prof(k)]
    return pw(*sc(raw))
EVENTS = [(0, "pack connected, FC boots"), (8, "main motor spool-up starts"), (12, "hover; staggered cyclic servo moves"),
          (15, "collective punch: main 35 A, tail 6 A with yaw corrections, 3 servos 2.2 A each"),
          (17, "3 servos brake together (back-EMF into SERVO_V)"), (21, "throttle chop (autorotation): main ESC regen -8 A, tail brake"),
          (21.2, "collective full down, then brake at 23.2"), (27, "bailout: main 30 A in 0.5 ms"), (31.5, "back to hover"),
          (33, "S2 stalls (3 A, binding) for 4 ms"), (38, "fast cyclic jitter on all 3 servos"), (45, "end")]

SCEN = {
    "flight_2s": dict(desc="2S at 7.6 V (3.8 V/cell, Rint 30 mOhm). FC powered from J2.1 only", voc=7.6, rint=0.030, j3=False),
    "flight_2s_j3": dict(desc="Same flight, J3 ALSO wired to the pack (second power/ground path)", voc=7.6, rint=0.030, j3=True),
    "flight_2s_cap": dict(desc="As flight_2s plus a 1000 uF 16 V low-ESR capacitor across J17.1/J17.2 (servo-bus spike fix)", voc=7.6, rint=0.030,
                          j3=False, servo_cap=("1000u", 0.03)),
    "flight_2s_lightservo": dict(desc="As flight_2s with Codex's servo currents (0.65 A moving, 2.0 A stall, -0.25 A x 250 us braking)",
                                 voc=7.6, rint=0.030, j3=False, servo="light"),
    "flight_2s_fixed": dict(desc="All fixes: J2 only, 1000 uF across J17, R34 4.7 k, 1 k in the J2.4 telemetry wire", voc=7.6, rint=0.030,
                            j3=False, servo_cap=("1000u", 0.03), r34="4.7k", tlm_r=1000.0),
    "flight_2s_low_fixed": dict(desc="Tired 6.8 V/45 mOhm pack with all fixes and a wide-input BEC (UVLO 3.5 V)", voc=6.8, rint=0.045,
                                j3=False, servo_cap=("1000u", 0.03), r34="4.7k", tlm_r=1000.0, bec_uvlo=3.5),
    "flight_2s_low": dict(desc="End of flight: 2S at 6.8 V (3.4 V/cell, Rint 45 mOhm). FC powered from J2.1 only", voc=6.8, rint=0.045, j3=False),
}
TEND = 45e-3; TRAN = "0.5u 45m 0 100n"   # output interpolated to 0.5 us (.options interp); internal step <= 50 ns
if os.environ.get("HELI_QUICK"): TEND = float(os.environ["HELI_QUICK"]) * 1e-3; TRAN = f"0.5u {TEND * 1e3:g}m 0 50n"   # smoke test

# ---------------------------------------------------------------------------------------------------- circuit
def build(sc):
    P = []; W = []   # W: (ref, node_a, node_b, ohms, label) for every modelled wire / contact / copper path
    def R(ref, a, b, v, note=""): P.append((ref, "Device:R", f"{v:.6g}" if isinstance(v, float) else v, {"1": a, "2": b}, {}, note))
    def RW(ref, a, b, v, label): R(ref, a, b, float(v), label); W.append((ref, a, b, float(v), label))
    def C(ref, a, b, v, note=""): P.append((ref, "Device:C", v, {"1": a, "2": b}, {}, note))
    def L(ref, a, b, v, note=""):
        P.append((ref, "Device:L", f"{v * 1e9:g}n" if isinstance(v, float) else v, {"1": a, "2": b}, {}, note))
        if isinstance(v, float): P.append(("RD" + ref[1:], "Device:R", "5", {"1": a, "2": b}, {}, "wiring loss damping"))
    def VPWL(ref, p, n, pts, note=""):
        P.append((ref, "Simulation_SPICE:VPWL", "PWL", {"1": p, "2": n}, {"Sim.Device": "V", "Sim.Type": "PWL", "Sim.Pins": "1=+ 2=-",
                  "Sim.Params": 'pwl="%s"' % " ".join(f"{t:.9g} {v:.6g}" for t, v in pts)}, note))
    def B(ref, p, n, kind, expr, note=""):
        P.append((ref, "Simulation_SPICE:BSOURCE", "B", {"1": p, "2": n}, {"Sim.Device": "SPICE", "Sim.Pins": "1=+ 2=-",
                  "Sim.Params": f'type="B" model="{kind}={expr}"'}, note))
    def D(ref, k, a, params, note=""):
        P.append((ref, "Simulation_SPICE:D", "D", {"1": k, "2": a}, {"Sim.Device": "D", "Sim.Pins": "1=K 2=A", "Sim.Params": params}, note))
    def SUB(ref, lib_id, val, conn, lib, name, pins, note=""):
        P.append((ref, lib_id, val, conn, {"Sim.Device": "SUBCKT", "Sim.Library": lib, "Sim.Name": name, "Sim.Pins": pins}, note))
    EG = "0.5*(1+tanh((time-1.5e-3)/1e-4))"   # ESC-side logic is powered from 1.5 ms (ESC boot)
    G = "GND"; Ld = LOADS; dr = base.DERATE["2s"]; n = [0]
    def nid(): n[0] += 1; return n[0]

    # ---- pack and distribution (pack negative is its own node: nothing is ideal ground on the aircraft side)
    VPWL("V1", "BAT_OC", "PACK_N", [(0, 0), (10e-6, 0), (0.5e-3, sc["voc"])], f"pack open-circuit {sc['voc']} V, connected over 0.5 ms (hot-plug: see fc01c_power_sim)")
    RW("R201", "BAT_OC", "PACK_PI", sc["rint"], "pack internal resistance")
    for pol, a, b in (("P", "PACK_PI", "DIST_P"), ("N", "PACK_N", "DIST_N")):
        RW(f"R21{pol == 'N' and 1 or 0}", a, f"PL_{pol}", Ld["pack_lead"][0], f"pack lead + XT30 ({pol})")
        L(f"L21{pol == 'N' and 1 or 0}", f"PL_{pol}", b, Ld["pack_lead"][1], "pack lead inductance")
    def lead(tag, a_p, a_n, b_p, b_n, rl, label):
        k = nid()
        RW(f"R3{k:02d}", a_p, f"{tag}_LP", rl[0], f"{label} (+)"); L(f"L3{k:02d}", f"{tag}_LP", b_p, rl[1], f"{label} (+) inductance")
        k = nid()
        RW(f"R3{k:02d}", a_n, f"{tag}_LN", rl[0], f"{label} (-)"); L(f"L3{k:02d}", f"{tag}_LN", b_n, rl[1], f"{label} (-) inductance")
    lead("ESCL", "DIST_P", "DIST_N", "ESC_P", "ESC_N", Ld["esc_lead"], "main ESC power lead")
    lead("TAILL", "DIST_P", "DIST_N", "TAIL_P", "TAIL_N", Ld["tail_lead"], "tail ESC power lead")
    lead("BECL", "DIST_P", "DIST_N", "BEC_P", "BEC_N", Ld["bec_lead"], "BEC input lead")

    # ---- main ESC: input caps, PWM-chopped input current (triangle carrier vs duty), regen when negative
    C("C201", "ESC_P", "C201_E", Ld["esc_cin"][0], "ESC bulk cap"); R("R220", "C201_E", "ESC_N", Ld["esc_cin"][1], "ESR")
    C("C202", "ESC_P", "ESC_N", Ld["esc_cin"][2], "ESC MLCC")
    VPWL("V2", "IMAIN", G, FLIGHT["main"], "main ESC average input current (A)"); R("R221", "IMAIN", G, "1Meg")
    VPWL("V3", "DUTY", G, FLIGHT["duty"], "main ESC PWM duty"); R("R222", "DUTY", G, "1Meg")
    f = Ld["chop_hz"]
    B("B201", "TRI", G, "v", f"2*abs(time*{f:g}-floor(time*{f:g}+0.5))", "24 kHz carrier 0..1"); R("R223", "TRI", G, "1Meg")
    B("B202", "ESC_P", "ESC_N", "i", "V(IMAIN)/max(V(DUTY),0.05)*0.5*(1+tanh((V(DUTY)-V(TRI))/0.01))", "ESC input current, chopped")
    # ---- tail ESC: averaged input current + input cap
    C("C203", "TAIL_P", "C203_E", Ld["tail_cin"][0], "tail ESC cap"); R("R224", "C203_E", "TAIL_N", Ld["tail_cin"][1], "ESR")
    VPWL("V4", "ITAIL", G, FLIGHT["tail"], "tail ESC input current (A)"); R("R225", "ITAIL", G, "1Meg")
    B("B203", "TAIL_P", "TAIL_N", "i", "V(ITAIL)", "tail ESC load")

    # ---- BEC: 8.0 V, gm loop with 20 us lag, 10 A limit, cannot sink; input power = output power / eta
    gm, vs, il = Ld["bec_gm"], Ld["bec_set"], Ld["bec_ilim"]
    # enable above 5 V input (UVLO), 1 ms soft start of the set-point
    B("B204", "BCTL0", G, "v", f"0.5*(1+tanh((V(BEC_P,BEC_N)-{sc.get('bec_uvlo', 5)})/0.1))*{gm:g}*(min({vs:g}*min(1,time/1e-3),V(BEC_P,BEC_N)-{Ld['bec_drop']:g})-V(BEC_O,BEC_N))")
    R("R226", "BCTL0", "BCTL", "1k"); C("C204", "BCTL", G, "20n", "loop lag")
    B("B205", "BEC_N", "BEC_O", "i", f"min(max(V(BCTL),0),{il:g})", "BEC output (source only)")
    B("B206", "BEC_P", "BEC_N", "i", f"V(BEC_O,BEC_N)*min(max(V(BCTL),0),{il:g})/({Ld['bec_eta']:g}*max(V(BEC_P,BEC_N),3))+0.01", "BEC input")
    C("C206", "BEC_P", "C206_E", "10u", "BEC input cap"); R("R229", "C206_E", "BEC_N", "0.05", "ESR")
    C("C205", "BEC_O", "C205_E", Ld["bec_cout"][0], "BEC output cap"); R("R227", "C205_E", "BEC_N", Ld["bec_cout"][1], "ESR")
    R("R228", "BEC_O", "BEC_N", "2k", "BEC minimum load")
    # BEC output -> J17
    k = nid(); RW(f"R3{k:02d}", "BEC_O", "BO_LP", Ld["bec_out_wire"][0], "BEC output wire (+) -> J17.1"); L(f"L3{k:02d}", "BO_LP", "J17_1", Ld["bec_out_wire"][1])
    k = nid(); RW(f"R3{k:02d}", "BEC_N", "BO_LN", Ld["bec_out_wire"][0], "BEC output wire (-) -> J17.2"); L(f"L3{k:02d}", "BO_LN", "GJ17", Ld["bec_out_wire"][1])

    # ---- FC ground: each connector GND pin is a node joined to the board ground (node 0) by the plane resistance
    for gj in ("GJ2", "GJ3", "GJ11", "GJ12", "GJ13", "GJ14", "GJ17", "GJ18"):
        RW(f"RG{gj[2:]}", gj, G, Ld["gnd_plane"], f"FC ground plane {gj[1:]}.GND -> centre")

    # ---- J2 harness (main ESC)
    def wire(tag, a, b, rl, label):
        k = nid(); RW(f"R3{k:02d}", a, f"{tag}_W", rl[0], label); L(f"L3{k:02d}", f"{tag}_W", b, rl[1], label + " inductance")
    wire("J2P1", "ESC_P", "J2_1", Ld["j2_wire"], "J2.1 VBAT_IN wire (ESC -> FC)")
    wire("J2P2", "ESC_N", "GJ2", Ld["j2_wire"], "J2.2 GND wire (ESC -> FC)")
    # ---- optional J3 battery leads
    if sc["j3"]:
        wire("J3P1", "DIST_P", "J3_1", Ld["j3_lead"], "J3.1 battery lead (+)")
        wire("J3P2", "DIST_N", "GJ3", Ld["j3_lead"], "J3.2 battery lead (-)")
        RW("R401", "J3_1", "VIN_JCT", LAY["vbatin_shared"], "VBAT_IN copper J3.1 -> Q1 side")
        RW("R402", "J2_1", "VIN_JCT", 0.0205, "VBAT_IN copper J2.1 -> J3.1 end")
    else:
        R("R401", "J3_1", "GJ3", "1G", "J3 not wired"); RW("R402", "J2_1", "VIN_JCT", 0.0205, "VBAT_IN copper J2.1 -> J3.1 end")
    RW("R403", "VIN_JCT", "Q1_D", LAY["vbatin_shared"] + LAY["vbatin_q1"], "VBAT_IN copper -> Q1 drain")
    SUB("D10", "FC01CSim:SMF9V0CA", "SMF9.0CA", {"1": "VIN_JCT", "2": G}, base.LIB, "SMF9V0CA", "1=A1 2=A2", "VBAT_IN TVS")

    # ---- FC power path (same as fc01c_power_sim.py)
    SUB("Q1", "FC01CSim:AO3401A", "AO3401A", {"1": "Q1_D", "2": "PFET_G", "3": "VBAT"}, base.LIB, "AO3401A", "1=D 2=G 3=S", "reverse-polarity P-FET")
    R("R1", "PFET_G", G, "10k", "gate pull-down")
    D("D7", "VBAT", "PFET_G", "is=1e-14 n=1 rs=15 bv=10 ibv=5m cjo=60p", "gate-source Zener")
    RW("R105", "VBAT", "VBAT_U10", LAY["vbat_u10"], "VBAT copper Q1 -> U10")
    SUB("D1", "FC01CSim:SMF9V0CA", "SMF9.0CA", {"1": "VBAT_U10", "2": G}, base.LIB, "SMF9V0CA", "1=A1 2=A2", "TVS")
    C("C1", "VBAT_U10", "SNUB", f"{dr['c1']}u", "snubber 22 uF 25 V 1206 (derated)"); R("R2", "SNUB", G, "0.47", "snubber R")
    C("C4", "VBAT_U10", "C4_E", f"{2 * dr['c45']}u", "C5 + C6 22 uF 25 V 0805 (derated)"); R("R106", "C4_E", G, "2m", "ESR")
    SUB("U10", "FC01CSim:TPS63061_AVG", "TPS63061", {"1": "VBAT_U10", "2": "VBAT_U10", "3": "P5V", "4": G}, base.LIB, "TPS63061_AVG", "1=VIN 2=EN 3=VOUT 4=GND", "averaged")
    C("C6", "P5V", "C6_E", f"{3 * dr['c5v']}u", "3 x 22 uF 10 V 0805 (derated)"); R("R107", "C6_E", G, "1m", "ESR")
    RW("R108", "P5V", "D8_A", base.cu("+5V", "U10.9->D8.2"), "+5V copper U10 -> D8 anode")
    D("D8", "REG3V3_IN", "D8_A", "is=2e-6 n=1.05 rs=0.15 cjo=60p bv=40", "B5819WS (0.33 V at 0.15 A, 0.5 V at 1 A)")
    RW("R108B", "REG3V3_IN", "P5V_U3", base.cu("REG3V3_IN", "D8.1->U3.3"), "REG3V3_IN copper D8 -> U3 VIN")
    C("C12", "P5V_U3", "C12_E", f"{dr['c12']}u", "10 uF 25 V at U3 (derated)"); R("R109", "C12_E", G, "3m", "ESR")
    # U3 averaged (the switching model stalls the 45 ms runs; ripple was checked in fc01c_power_sim). L2 DCR kept.
    SUB("U3", "FC01CSim:TPS63061_AVG", "AP63203", {"1": "P5V_U3", "2": "P5V_U3", "3": "L2_2", "4": G}, (base.MODELS / "heli_extra.lib").as_posix(),
        "AP63203_AVG", "1=VIN 2=EN 3=VOUT 4=GND", "averaged buck (models/heli_extra.lib)")
    R("R110", "L2_2", "P3V3", "0.035", "L2 XAL4030-332 DCR")
    C("C13", "P3V3", "C13_E", "22u", "2 x 22 uF 10 V at 3.3 V (derated)"); R("R111", "C13_E", G, "2m", "ESR")
    RW("R112", "P3V3", "MCU3V3", LAY["p3v3"], "+3V3 to the MCU/sensor area")
    C("C16", "MCU3V3", G, "12u", "MCU/sensor/radio/SD decoupling (derated)")
    B("B1", "MCU3V3", G, "i", "0.42*min(1,max(V(MCU3V3),0)/2.8)", "3V3 load 420 mA: MCU 300, SD 100, radio + sensors 20")
    RW("R113", "P5V", "P5V_PORTS", LAY["p5v_ports"], "+5V -> U13 -> +5V_PORTS")
    B("B2", "P5V_PORTS", G, "i", "0.25*min(1,max(V(P5V_PORTS),0)/4.0)", "receiver 100 mA + GPS 150 mA")

    # ---- SERVO_V on the FC and the 3 servos
    C("C14", "J17_1", "C14_E", f"{2 * dr['cservo']}u", "C15 + C16 22 uF 25 V 1206 (derated at 8 V)"); R("R116", "C14_E", G, "2m", "ESR")
    if sc.get("servo_cap"):
        C("C220", "J17_1", "C220_E", sc["servo_cap"][0], "external 1000 uF across J17"); R("R260", "C220_E", "GJ17", sc["servo_cap"][1], "ESR")
    SUB("D6", "FC01CSim:SMF9V0CA", "SMF9.0CA", {"1": "J17_1", "2": G}, base.LIB, "SMF9V0CA", "1=A1 2=A2", "servo TVS")
    cu_s = {"11": base.cu("SERVO_V", "J17.1->J11.2"), "12": base.cu("SERVO_V", "J17.1->J12.2"), "13": base.cu("SERVO_V", "J17.1->J13.2"),
            "14": base.cu("SERVO_V", "J17.1->J14.2")}
    for j in ("11", "12", "13"):
        RW(f"RS{j}", "J17_1", f"J{j}_2", cu_s[j], f"SERVO_V copper J17.1 -> J{j}.2")
    R("RS14", "J17_1", "J14_2", float(cu_s["14"]), "SERVO_V copper J17.1 -> J14.2 (tail ESC red wire not connected)")
    R("RS14L", "J14_2", G, "1Meg", "J14.2 open")
    for k, (j, m, pin) in enumerate((("11", "M5", "59"), ("12", "M6", "60"), ("13", "M7", "61"))):
        s = f"S{k + 1}"
        wire(f"{s}P", f"J{j}_2", f"{s}_P", Ld["servo_wire"], f"{s} lead (+) J{j}.2")
        wire(f"{s}N", f"{s}_N", f"GJ{j}", Ld["servo_wire"], f"{s} lead (-) J{j}.3")
        C(f"C2{10 + k}", f"{s}_P", f"C2{10 + k}_E", Ld["servo_cin"][0], f"{s} input cap"); R(f"R2{30 + k}", f"C2{10 + k}_E", f"{s}_N", Ld["servo_cin"][1])
        VPWL(f"V1{k}", f"I{s}", G, servo_prof_light(k) if sc.get("servo") == "light" else servo_prof(k), f"{s} motor current (A)"); R(f"R2{40 + k}", f"I{s}", G, "1Meg")
        B(f"B21{k}", f"{s}_P", f"{s}_N", "i", f"(V(I{s})+{Ld['servo_idle']:g})*min(1,max(V({s}_P,{s}_N),0)/3)", f"{s} motor + electronics")
        # MCU output -> board -> signal wire -> servo input (10 k to servo ground)
        mcu_out(P, B, R, C, D, wire, m, pin, 333.0, 0.45 + 0.05 * k, f"{s}_SIG", f"{s}_N", f"J{j}_1", Ld, f"{s} signal J{j}.1")
    # pull-downs on the board
    for r, m in (("R31", "M5"), ("R32", "M6"), ("R33", "M7")): R(r, f"U1_{dict(M5='59', M6='60', M7='61')[m]}", G, "100k", f"{m} pull-down")
    # tail ESC signal on J14 (M8, U1.77; R34 10 k pull-down) and ground J14.3
    wire("TAILG", "TAIL_N", "GJ14", Ld["servo_wire"], "tail ESC signal-lead GND J14.3")
    mcu_out(P, B, R, C, D, wire, "M8", "77", 400.0, 0.6, "TAIL_SIG", "TAIL_N", "J14_1", Ld, "tail ESC signal J14.1")
    R("R34", "U1_77", G, sc.get("r34", "10k"), "M8 pull-down")
    # main ESC throttle M1 (U1.39) on J2.5
    mcu_out(P, B, R, C, D, wire, "M1", "39", 250.0, 0.375, "ESC_SIG", "ESC_N", "J2_5", Ld, "main ESC signal J2.5", jwire=Ld["j2_wire"])

    # ---- ESC telemetry: ESC TX (3.3 V push-pull, ESC ground) bursts at 115200 baud -> J2.4 -> U1.37 (USART7 RX, pull-up)
    VPWL("V20", "TLMG", G, pw((0, 0), *[p for t0 in (10, 15.5, 21.5, 28, 34, 40) for p in ((t0, 0), (t0 + 0.01, 1), (t0 + 0.7, 1), (t0 + 0.71, 0))]),
         "telemetry burst gate"); R("R250", "TLMG", G, "1Meg")
    B("B220", "TLM_SRC", "ESC_N", "v", f"{EG}*3.3*(1-V(TLMG)*0.5*(1+tanh(sin(6.2832*57600*time)/0.05)))", "ESC TX (idle high), after ESC boot")
    R("R251", "TLM_SRC", "TLM_TX", "50", "ESC TX driver")
    wire("J2P4", "TLM_TX", "J2_4", Ld["j2_wire"], "J2.4 ESC telemetry wire")
    RW("R252", "J2_4", "U1_37", sc.get("tlm_r", 0.001), "ESC_TLM trace (+ harness series R in *_fixed)")
    mcu_in(P, R, C, D, "37", pull="up")

    # ---- ESC current sensor -> J2.3 -> R5 4.7k -> CUR_DIV (R6 10k, D9) -> U12 (on) -> CUR_SENSE (R7 10k, C3 10 nF) -> U1.16
    B("B221", "CUR_SRC", "ESC_N", "v", f"{EG}*{Ld['esc_cur_mv_per_a'] / 1000:g}*max(V(IMAIN),0)", "ESC current-sensor output")
    R("R253", "CUR_SRC", "CUR_TX", "100", "sensor output R")
    wire("J2P3", "CUR_TX", "J2_3", Ld["j2_wire"], "J2.3 ESC current wire")
    R("R5", "J2_3", "CUR_DIV", "4.7k"); R("R6", "CUR_DIV", G, "10k")
    D("D9", "CUR_DIV", G, "is=1e-7 n=1.05 rs=2 cjo=10p bv=30", "BAT54WS clamp")
    R("RU12", "CUR_DIV", "U1_16", "10", "U12 TS5A3160 on-resistance (~1 ohm) + trace")
    R("R7", "U1_16", G, "10k"); C("C3", "U1_16", G, "10n")
    mcu_in(P, R, C, D, "16")

    # ---- VBAT sense: VBAT -> R3 -> VBAT_SENSE (R4 and C2 to GND) -> U1.15
    R("R3", "VBAT", "U1_15", R3_SPICE); R("R4", "U1_15", G, "10k"); C("C2", "U1_15", G, "100n")
    mcu_in(P, R, C, D, "15")

    # ---- RPM sensor (3.3 V push-pull, 1 kHz, ground at the main ESC) -> J18 -> D11/R40/D12/C59 -> U1.23
    B("B222", "RPM_SRC", "ESC_N", "v", f"{EG}*3.3*0.5*(1+tanh(sin(6.2832*1000*time)/0.05))", "RPM sensor output, after ESC boot")
    R("R254", "RPM_SRC", "RPM_TX", "100", "sensor driver")
    wire("J18P1", "RPM_TX", "J18_1", Ld["rpm_wire"], "J18.1 RPM signal wire")
    wire("J18P2", "ESC_N", "GJ18", Ld["rpm_wire"], "J18.2 RPM ground wire")
    D("D11", "J18_1", "GJ18", "is=1e-12 n=1.5 rs=0.5 bv=10.5 ibv=1m cjo=60p", "SD09-7 TVS (approx.)")
    R("R40", "J18_1", "U1_23", "10k")
    D("D12", "U1_23", G, "is=1e-12 n=1.2 rs=30 bv=3.0 ibv=1m nbv=6 cjo=60p", "BZX38450-B3V0 (approx.)")
    C("C59", "U1_23", G, "220p")
    mcu_in(P, R, C, D, "23", pull="up")
    return P, W

def mcu_out(P, B, R, C, D, wire, mname, pin, hz, duty, sig, ref, jnode, Ld, label, jwire=None):
    """U1 push-pull output from +3V3 at the MCU (40 ohm), pin node U1_<pin> -> connector pin -> wire -> receiver input
    (10 k + 20 pF to the receiver's own ground)."""
    B(f"BP{pin}", f"PWM{pin}", "GND", "v", f"0.5*(1+tanh(({duty:g}-(time*{hz:g}-floor(time*{hz:g})))/2e-4))", f"{mname} {hz:g} Hz timing")
    R(f"RPW{pin}", f"PWM{pin}", "GND", "1Meg")
    B(f"BO{pin}", f"DRV{pin}", "GND", "v", f"V(MCU3V3)*V(PWM{pin})", f"U1.{pin} driver")
    R(f"RO{pin}", f"DRV{pin}", f"U1_{pin}", f"{Ld['mcu_rout']:g}", f"U1.{pin} output resistance")
    D(f"DE{pin}", f"U1_{pin}", "GND", "is=1e-14 n=1 rs=10 cjo=2p", f"U1.{pin} ESD diode to VSS")
    R(f"RT{pin}", f"U1_{pin}", jnode, "0.02", f"{mname} trace to the connector")
    wire(f"W{pin}", jnode, sig, jwire or Ld["servo_wire"], label)
    R(f"RI{pin}", sig, ref, f"{Ld['esc_in'][0]:g}", f"{mname} receiver input"); C(f"CI{pin}", sig, ref, Ld["esc_in"][1])

def mcu_in(P, R, C, D, pin, pull=None):
    C(f"CU{pin}", f"U1_{pin}", "GND", LOADS["mcu_pin_c"], f"U1.{pin} pin capacitance")
    D(f"DE{pin}", f"U1_{pin}", "GND", "is=1e-14 n=1 rs=10 cjo=2p", f"U1.{pin} ESD diode to VSS")
    if pull == "up": R(f"RPU{pin}", "MCU3V3", f"U1_{pin}", f"{LOADS['mcu_pullup']:g}", f"U1.{pin} internal pull-up")

# ---------------------------------------------------------------------------------------------------- run
def run_one(name):
    sc = dict(SCEN[name]); sc["tran"] = TRAN
    P, W = build(sc)
    base.write_schematic(name, sc, P)
    os.makedirs(OUT, exist_ok=True)
    json.dump({"parts": [[p[0], p[1], p[2], p[3], p[5]] for p in P], "wires": W}, open(os.path.join(OUT, name + "_parts.json"), "w"), indent=0)
    sch = os.path.join(base.KDIR, name + ".kicad_sch"); cir = os.path.join(OUT, name + ".cir")
    subprocess.run([os.path.join(BIN, "kicad-cli.exe"), "sch", "export", "netlist", "--format", "spice", "-o", cir, sch], check=True,
                   stdout=subprocess.DEVNULL)
    lines = [l + " interp" if l.lower().startswith(".options") else l for l in open(cir, encoding="utf-8").read().splitlines()]
    open(cir, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    os.add_dll_directory(BIN); os.environ["PATH"] = BIN + os.pathsep + os.environ["PATH"]
    ng = ctypes.CDLL(os.path.join(BIN, "ngspice.dll")); log = []
    F = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    E = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    cb = (F(lambda s, i, u: log.append(s.decode(errors="replace")) or 0), F(lambda s, i, u: 0), E(lambda *a: 0))
    ng.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    base.load_code_models(ng, OUT, name, log)
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    t0 = time.time()
    if ng.ngSpice_Circ(arr) != 0: raise SystemExit(f"{name}: load failed\n" + "".join(log[-60:]))
    ng.ngSpice_Command(b"run")
    class VI(ctypes.Structure):
        _fields_ = [("n", ctypes.c_char_p), ("t", ctypes.c_int), ("f", ctypes.c_short), ("r", ctypes.POINTER(ctypes.c_double)),
                    ("c", ctypes.c_void_p), ("l", ctypes.c_int)]
    ng.ngGet_Vec_Info.restype = ctypes.POINTER(VI)
    ng.ngSpice_CurPlot.restype = ctypes.c_char_p
    ng.ngSpice_AllVecs.restype = ctypes.POINTER(ctypes.c_char_p)
    plot = ng.ngSpice_CurPlot(); pv = ng.ngSpice_AllVecs(plot); names = []
    i = 0
    while pv[i]: names.append(pv[i].decode()); i += 1
    d = {}
    for nm in names:
        p = ng.ngGet_Vec_Info(nm.encode())
        if p and p.contents.r: d[nm.lower()] = np.ctypeslib.as_array(p.contents.r, shape=(p.contents.l,)).copy()
    t = d.pop("time")
    if t[-1] < TEND * 0.999: raise SystemExit(f"{name}: incomplete run, t_end = {t[-1]}\n" + "".join(log[-60:]))
    # raw extremes (full resolution) for every vector, then a 2 us uniform grid for storage
    ext = {k: (float(v.min()), float(t[v.argmin()]), float(v.max()), float(t[v.argmax()])) for k, v in d.items()}
    tg = np.arange(0, TEND, 2e-6)
    grid = {k: np.interp(tg, t, v).astype(np.float32) for k, v in d.items()}
    np.savez_compressed(os.path.join(OUT, name + ".npz"), t=tg, **grid)
    json.dump(ext, open(os.path.join(OUT, name + "_extremes.json"), "w"))
    open(os.path.join(OUT, name + ".log"), "w", encoding="utf-8").write("".join(log))
    print(f"{name}: {len(t)} points, {len(d)} vectors in {time.time() - t0:.0f} s", flush=True)

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--one": run_one(args[1]); sys.exit(0)
    names = args or list(SCEN)
    os.makedirs(OUT, exist_ok=True)
    procs = {n: subprocess.Popen([sys.executable, "-I", "-B", os.path.abspath(__file__), "--one", n]) for n in names}
    bad = [n for n, p in procs.items() if p.wait() != 0]
    if bad: sys.exit(f"failed: {bad}")
    print("all runs done; now run heli_analyse.py")
