"""Analyse heli_system_sim.py runs: every node, every wire/contact, all 100 U1 pins, every connector pin, checks, plots.

  python heli_analyse.py [scenario ...]        (plain Python 3 with numpy)

Writes out_heli/<scenario>/ : checks.csv, nodes.csv, wires.csv, u1_pins.csv, connectors.csv, waveforms.csv (10 us),
timeline.csv, plots.svg, and out_heli/checks_all.json. Pin metadata comes from task-k/limits_u1.csv.
The numeric checks use the built-in limits below."""
import os, sys, csv, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import heli_system_sim as hs

OUT = hs.OUT
DESIGN = os.path.join(HERE, "..", "design.json")
CODEX = os.path.join(HERE, "task-k")
FLY = float(os.environ.get("HELI_FLY_MS", "6")) * 1e-3   # flight window starts after the FC has booted

# built-in limits (DS12110 Rev 11 Table 21/22/58 for STM32H743; TPS63061 SLVSA92C; AP63203 DS41326; SMF9.0CA; JST SH spec)
LIM = dict(vdd_min=3.0, vdd_max=3.6, ft_abs_max_on=5.5, ft_abs_max_off=4.0, vin_min=-0.3, inj_ma=5.0, io_abs_ma=20.0, io_spec_ma=8.0,
           vih_ft=0.7 * 3.3, vil_ft=0.3 * 3.3, esc_vih=2.0, esc_vil=0.8, p5v=(4.5, 5.5), u10_vin=(2.5, 12.0), servo_max=8.4,
           servo_min=4.8, jst_sh_a=1.0, header_a=3.0)

def load(name):
    d = dict(np.load(os.path.join(OUT, name + ".npz"))); t = d.pop("t").astype(float)
    ext = json.load(open(os.path.join(OUT, name + "_extremes.json")))
    parts = json.load(open(os.path.join(OUT, name + "_parts.json")))
    return t, {k: v.astype(float) for k, v in d.items()}, ext, parts

def node_info(parts):
    info = {}
    for ref, lib, val, conn, note in parts["parts"]:
        for pin, net in conn.items():
            info.setdefault(net.lower(), []).append(f"{ref}{'(' + note + ')' if note else ''}")
    return info

def V(d, n): return d.get(n.lower(), d.get("gnd") * 0 if "gnd" in d else None) if n.upper() != "GND" else 0.0 * d["mcu3v3"]

def analyse(name):
    t, d, ext, parts = load(name)
    od = os.path.join(OUT, name); os.makedirs(od, exist_ok=True)
    fly = t >= FLY; info = node_info(parts)
    def v(n): return np.zeros_like(t) if n.upper() == "GND" else d[n.lower()]
    checks = []
    def chk(item, val, op, lim, why, where=""):
        ok = (val < lim) if op == "<" else (val > lim)
        checks.append(dict(item=item, value=round(float(val), 4), op=op, limit=lim, result="PASS" if ok else "FAIL", basis=why, where=where))

    def settled(src, hi_lvl):
        s = (src > 0.99) if hi_lvl else (src < 0.01)
        m = s.copy()
        for k in range(1, 4): m[k:] &= s[:-k]; m[:-k] &= s[k:]
        return m
    # ---- nodes
    rows = []
    for k in sorted(d):
        if "#" in k or "." in k: continue
        x = d[k]; e = ext.get(k)
        rows.append([k.upper(), f"{x[fly].min():.4f}", f"{t[fly][x[fly].argmin()] * 1e3:.3f}", f"{x[fly].max():.4f}", f"{t[fly][x[fly].argmax()] * 1e3:.3f}",
                     f"{x[fly].mean():.4f}", f"{e[0]:.4f}" if e else "", f"{e[2]:.4f}" if e else "", "; ".join(info.get(k, []))[:300]])
    with open(os.path.join(od, "nodes.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["node (V vs FC ground)", "min flight", "t_min ms", "max flight", "t_max ms", "mean flight",
                                       "min whole run (full res)", "max whole run (full res)", "connected parts"]); w.writerows(rows)

    # ---- wires / contacts / copper: I = (Va - Vb) / R on the 2 us grid
    wrows = []; I = {}
    for ref, a, b, r, label in parts["wires"]:
        i = (v(a) - v(b)) / r; I[ref] = i
        fi = i[fly]; rms = float(np.sqrt(np.mean(fi ** 2)))
        rating = LIM["jst_sh_a"] if label.startswith("J2.") else (LIM["header_a"] if ("lead (" in label and label.startswith("S")) or "J14.3" in label or "J14.1" in label else None)
        wrows.append([ref, label, f"{r * 1e3:.2f}", f"{fi.min():.4f}", f"{fi.max():.4f}", f"{rms:.4f}", f"{(np.abs(fi).max() ** 2) * r:.3f}",
                      f"{rms ** 2 * r:.4f}", f"{rating:g}" if rating else "", ("PASS" if rms <= rating else "FAIL") if rating else ""])
        if rating: chk(f"current RMS: {label}", rms, "<", rating, "JST-SH contact 1 A (JST SH spec)" if rating == 1 else "2.54 mm header contact 3 A", ref)
    with open(os.path.join(od, "wires.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["ref", "path", "R mOhm", "I min A", "I max A", "I rms A (flight)", "P peak W", "P avg W", "rating A (rms)", "rating check"])
        w.writerows(wrows)

    # ---- power checks (flight window)
    m3 = v("MCU3V3")[fly]; chk("+3V3 at MCU min", m3.min(), ">", LIM["vdd_min"], "STM32H743 VDD 3.0 V min for this design (SD card 2.7 V)", "MCU3V3")
    chk("+3V3 at MCU max", m3.max(), "<", LIM["vdd_max"], "STM32H743 VDD 3.6 V max (DS12110 Table 22)", "MCU3V3")
    p5 = v("P5V")[fly]; chk("+5V min", p5.min(), ">", LIM["p5v"][0], "receiver / GPS 4.5 V min", "P5V"); chk("+5V max", p5.max(), "<", LIM["p5v"][1], "5 V peripherals 5.5 V", "P5V")
    pp = v("P5V_PORTS")[fly]; chk("+5V_PORTS min", pp.min(), ">", LIM["p5v"][0], "receiver / GPS 4.5 V min", "P5V_PORTS")
    u3 = v("P5V_U3")[fly]; chk("U3 AP63203 VIN min (REG3V3_IN)", u3.min(), ">", 3.8, "AP63203 VIN 3.8 V operating min (DS41326 p. 4)", "P5V_U3")
    u10 = v("VBAT_U10")[fly]; chk("U10 VIN min", u10.min(), ">", LIM["u10_vin"][0], "TPS63061 VIN 2.5 V min (SLVSA92C)", "VBAT_U10")
    chk("U10 VIN max", u10.max(), "<", LIM["u10_vin"][1], "TPS63061 VIN 12 V recommended max", "VBAT_U10")
    sv = v("J17_1")[fly]; chk("SERVO_V at J17 max", sv.max(), "<", LIM["servo_max"], "HV servo 8.4 V max rating (KST A08 3.8-8.4 V); D6 only clamps from 10 V", "J17_1")
    for s, j in (("S1", "11"), ("S2", "12"), ("S3", "13")):
        st = (v(f"{s}_P") - v(f"{s}_N"))[fly]
        chk(f"{s} terminal voltage min", st.min(), ">", LIM["servo_min"], "servo brown-out guard 4.8 V (KST A08 3.8-8.4 V; typical receivers/servos 4.8 V min)", f"{s}_P-{s}_N")
        chk(f"{s} terminal voltage max", st.max(), "<", LIM["servo_max"], "HV servo 8.4 V max rating", f"{s}_P-{s}_N")

    # ---- signals seen by the receivers (in their own ground)
    for sig, ref, nm, pin in (("ESC_SIG", "ESC_N", "main ESC throttle (M1)", "39"), ("TAIL_SIG", "TAIL_N", "tail ESC (M8)", "77"),
                              ("S1_SIG", "S1_N", "servo 1 (M5)", "59"), ("S2_SIG", "S2_N", "servo 2 (M6)", "60"), ("S3_SIG", "S3_N", "servo 3 (M7)", "61")):
        x = (v(sig) - v(ref)); src = v(f"PWM{pin}")
        hi = x[settled(src, True) & fly]; lo = x[settled(src, False) & fly]
        if hi.size: chk(f"{nm}: high level min at receiver", hi.min(), ">", LIM["esc_vih"], "receiver VIH 2.0 V (TTL-compatible input, assumed)", f"{sig}-{ref}")
        if lo.size: chk(f"{nm}: low level max at receiver", lo.max(), "<", LIM["esc_vil"], "receiver VIL 0.8 V (assumed)", f"{sig}-{ref}")
    # ---- U1 output pin currents and input pin levels / injection
    for pin, nm in (("39", "M1"), ("59", "M5"), ("60", "M6"), ("61", "M7"), ("77", "M8")):
        io = ((v(f"DRV{pin}") - v(f"U1_{pin}")) / 40.0) * 1e3; src = v(f"PWM{pin}")
        st = (settled(src, True) | settled(src, False)) & fly   # sustained current; edge charging of the cable is not an IIO load
        chk(f"U1.{pin} {nm} output current (settled)", np.abs(io[st]).max(), "<", LIM["io_spec_ma"],
            "STM32H743 8 mA for guaranteed VOH/VOL; 20 mA abs max (DS12110 Tables 21, 58)", f"U1_{pin}")
        chk(f"U1.{pin} {nm} edge current peak (info)", np.abs(io[fly]).max(), "<", 100.0, "edge charging of cable + input C; model edge is a step, real edge is ns-fast with the same charge", f"U1_{pin}")
        chk(f"U1.{pin} {nm} pin min voltage", v(f"U1_{pin}")[fly].min(), ">", LIM["vin_min"], "VSS-0.3 V: below this the ESD diode injects", f"U1_{pin}")
    for pin, nm in (("37", "ESC_TLM USART7 RX"), ("23", "RPM PA1"), ("15", "VBAT_SENSE PC0"), ("16", "CUR_SENSE PC1")):
        x = v(f"U1_{pin}")
        chk(f"U1.{pin} {nm} max (flight)", x[fly].max(), "<", 4.0 if pin in ("15", "16", "37") else LIM["ft_abs_max_on"],
            "abs max: PE7 is TT_ha 4.0 V; ADC (FT_a/FT_ha analog) 4.0 V; PA1 FT_ha 5.5 V (Codex limits_u1.csv, DS12110 Tables 9-12)", f"U1_{pin}")
        chk(f"U1.{pin} {nm} min (flight)", x[fly].min(), ">", LIM["vin_min"], "VSS-0.3 V (DS12110 Table 21)", f"U1_{pin}")
    # whole-run (boot) back-feed check on inputs driven from the ESC side before the MCU is powered
    boot = t < 4e-3
    x37 = v("U1_37")[boot]; m3b = v("MCU3V3")[boot]
    chk("U1.37 ESC_TLM during FC boot (V above own VDD)", float((x37 - m3b).max()), "<", 4.0, "FT pin: VIN <= VDD + 4 V; 4 V with VDD off", "U1_37-MCU3V3")
    # UART level at U1.37 during telemetry bursts (in FC ground)
    tsrc = (v("TLM_SRC") - v("ESC_N")) / 3.3
    tl = v("U1_37")[fly]; g = (v("TLMG") > 0.5)[fly]
    if g.any():
        chk("ESC telemetry low level at U1.37", tl[g].min() if tl[g].min() > -1 else tl[g].min(), ">", LIM["vin_min"], "no injection on UART low bits", "U1_37")
        lowbits = v("U1_37")[settled(tsrc, False) & fly & (v("TLMG") > 0.5)]
        if lowbits.size: chk("ESC telemetry low level max at U1.37", lowbits.max(), "<", LIM["vil_ft"], "STM32 VIL 0.3 VDD (DS12110 Table 58)", "U1_37")
        hibits = v("U1_37")[settled(tsrc, True) & fly & (v("TLMG") > 0.5)]
        if hibits.size: chk("ESC telemetry high level min at U1.37", hibits.min(), ">", LIM["vih_ft"], "STM32 VIH 0.7 VDD", "U1_37")
    # RPM at PA1 while the sensor toggles
    rp = v("U1_23")[t >= max(FLY, 2e-3)]
    if rp.size: chk("RPM PA1 high level min (pulses)", np.percentile(rp, 99), ">", LIM["vih_ft"], "STM32 VIH 0.7 VDD = 2.31 V", "U1_23")
    if rp.size: chk("RPM PA1 low level max (pulses)", np.percentile(rp, 1), "<", LIM["vil_ft"], "STM32 VIL 0.3 VDD = 0.99 V", "U1_23")
    # ADC readings vs truth
    rsum = hs.R3_OHMS + hs.R4_OHMS
    scale = rsum / hs.R4_OHMS
    tau = hs.R3_OHMS * hs.R4_OHMS / rsum * hs.C2_FARADS
    dt = t[1] - t[0]; vf = np.empty_like(t); vf[0] = v("VBAT")[0]; a_ = dt / (tau + dt)
    vb = v("VBAT")
    for i in range(1, len(t)): vf[i] = vf[i - 1] + a_ * (vb[i] - vf[i - 1])
    vb_read = v("U1_15") * scale; err = (vb_read - vf)[t > 10e-3]
    if err.size: chk(f"VBAT ADC error (PC0 x {scale:g} vs VBAT)", np.abs(err).max(), "<", 0.15, f"divider reading within 0.15 V of VBAT filtered by the same {tau * 1000:.2f} ms RC (the flight is time-compressed)", "U1_15")
    i_read = v("U1_16") / 0.51546 / 0.060; i_true = np.maximum(v("IMAIN"), 0)
    win = (t > 17e-3) & (t < 21e-3)
    if win.any(): chk("ESC current ADC error during punch (A)", np.abs(i_read[win] - i_true[win]).max(), "<", 2.0, "current reading within 2 A at 35 A steady (scale 60 mV/A x 0.515)", "U1_16")
    # ground offsets (FC ground vs the aircraft-side grounds)
    for gname in ("ESC_N", "TAIL_N", "GJ2", "GJ14", "GJ17", "PACK_N"):
        x = v(gname)[fly]
        chk(f"ground offset {gname} vs FC ground (|max|)", np.abs(x).max(), "<", 0.4, "keeps signal noise margins (VIL 0.8 V) with 0.4 V left", gname)
    # Q1 dissipation
    if "R403" in I:
        iq = I["R403"][fly]; chk("Q1 AO3401A conduction loss, average (W)", float(np.mean(iq ** 2)) * 0.05, "<", 0.5, "AO3401A 1.4 W at 25 C, SOT-23 derated: keep < 0.5 W (RDS(on) 50 mOhm)", "Q1")
        chk("FC input current peak through Q1 (A)", np.abs(iq).max(), "<", 4.0, "AO3401A ID 4 A continuous at 25 C; peaks are the ESC's 24 kHz ripple shared through J2.1", "Q1")

    with open(os.path.join(od, "checks.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(checks[0])); w.writeheader(); w.writerows(checks)

    # ---- U1 pin-by-pin (all 100 pins)
    des = json.load(open(DESIGN, encoding="utf-8")); u1 = des["U1"]["pins"]
    lim_u1 = {}
    lp = os.path.join(CODEX, "limits_u1.csv")
    if os.path.exists(lp):
        for r in csv.DictReader(open(lp, encoding="utf-8-sig")): lim_u1[str(r.get("pin") or r.get("Pin") or "").strip()] = r
    sim_pins = {"39": "U1_39", "59": "U1_59", "60": "U1_60", "61": "U1_61", "77": "U1_77", "37": "U1_37", "23": "U1_23", "15": "U1_15", "16": "U1_16"}
    vmin3, vmax3 = v("MCU3V3")[fly].min(), v("MCU3V3")[fly].max()
    prow = []
    for pin in sorted(set(list(u1) + [str(i) for i in range(1, 101)]), key=lambda s: int(s) if s.isdigit() else 999):
        net = u1.get(pin)
        L = lim_u1.get(pin, {})
        if pin in sim_pins:
            x = v(sim_pins[pin]); src = "simulated node"; mn, mx = x[fly].min(), x[fly].max()
        elif net == "GND":
            src = "VSS (board ground = reference)"; mn = mx = 0.0
        elif net in ("+3V3", "VDDA", "VDD", "VBAT_MCU") or (net or "").startswith("+3V3"):
            src = "supply = +3V3 at MCU (VDDA via ferrite R8)"; mn, mx = vmin3, vmax3
        elif net is None:
            src = "not connected (firmware sets analog/pull-down)"; mn = mx = float("nan")
        else:
            src = "digital/on-board net, rail-referenced (0 .. +3V3)"; mn, mx = 0.0, vmax3
        prow.append([pin, net or "NC", src, "" if math.isnan(mn) else f"{mn:.3f}", "" if math.isnan(mx) else f"{mx:.3f}",
                     L.get("abs_max_V", ""), L.get("abs_min_V", ""),
                     L.get("io_type", L.get("I/O type", "")), L.get("role", "")])
    with open(os.path.join(od, "u1_pins.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["U1 pin", "net", "how obtained", "V min (flight)", "V max (flight)", "abs max V (Codex)", "abs min V (Codex)", "I/O type (Codex)", "role (Codex)"])
        w.writerows(prow)

    # ---- connectors pin-by-pin
    conn = [("J2.1", "J2_1", "R3"), ("J2.2", "GJ2", None), ("J2.3", "J2_3", None), ("J2.4", "J2_4", None), ("J2.5", "J2_5", None),
            ("J3.1", "J3_1", None), ("J3.2", "GJ3", None), ("J11.1", "J11_1", None), ("J11.2", "J11_2", None), ("J11.3", "GJ11", None),
            ("J12.1", "J12_1", None), ("J12.2", "J12_2", None), ("J12.3", "GJ12", None), ("J13.1", "J13_1", None), ("J13.2", "J13_2", None),
            ("J13.3", "GJ13", None), ("J14.1", "J14_1", None), ("J14.2", "J14_2", None), ("J14.3", "GJ14", None), ("J17.1", "J17_1", None),
            ("J17.2", "GJ17", None), ("J18.1", "J18_1", None), ("J18.2", "GJ18", None), ("J7.1/J8.1/J9.1 (+5V_PORTS)", "P5V_PORTS", None)]
    lab = {r[1]: r for r in wrows}
    def wire_for(cp):
        key = {"J2.1": "J2.1 VBAT_IN", "J2.2": "J2.2 GND", "J2.3": "J2.3 ESC current", "J2.4": "J2.4 ESC telemetry", "J2.5": "main ESC signal J2.5",
               "J3.1": "J3.1 battery lead (+)", "J3.2": "J3.2 battery lead (-)", "J11.2": "S1 lead (+)", "J11.3": "S1 lead (-)", "J12.2": "S2 lead (+)",
               "J12.3": "S2 lead (-)", "J13.2": "S3 lead (+)", "J13.3": "S3 lead (-)", "J14.1": "tail ESC signal J14.1", "J14.3": "tail ESC signal-lead GND",
               "J17.1": "BEC output wire (+)", "J17.2": "BEC output wire (-)", "J18.1": "J18.1 RPM signal", "J18.2": "J18.2 RPM ground",
               "J11.1": "S1 signal", "J12.1": "S2 signal", "J13.1": "S3 signal"}.get(cp)
        if not key: return None
        for r in wrows:
            if r[1].startswith(key): return r
    crow = []
    for cp, node, _ in conn:
        if node.lower() not in d and node.upper() != "GND": continue
        x = v(node)[fly]; wr = wire_for(cp)
        crow.append([cp, node, f"{x.min():.4f}", f"{x.max():.4f}", wr[3] if wr else "", wr[4] if wr else "", wr[5] if wr else "", wr[8] if wr else "", wr[9] if wr else ""])
    with open(os.path.join(od, "connectors.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["connector pin", "sim node", "V min (vs FC GND)", "V max", "I min A", "I max A", "I rms A", "rating A", "check"]); w.writerows(crow)

    # ---- waveforms (10 us) and timeline
    step = 5; keys = [k for k in sorted(d) if "#" not in k and "." not in k]
    with open(os.path.join(od, "waveforms.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t_ms"] + [k.upper() for k in keys] + [f"I({r})" for r in I])
        for i in range(0, len(t), step):
            w.writerow([f"{t[i] * 1e3:.3f}"] + [f"{d[k][i]:.4f}" for k in keys] + [f"{I[r][i]:.4f}" for r in I])
    with open(os.path.join(od, "timeline.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["t_ms", "event"]); w.writerows(hs.EVENTS)
    svg(name, od, t, v, I)
    return checks

def svg(name, od, t, v, I):
    tm = t * 1e3; W, H, L, T = 1300, 170, 70, 40
    def cur(ref): return I.get(ref, np.zeros_like(t))
    rows = [("Load currents (A)", [("main ESC avg", v("IMAIN")), ("tail ESC", v("ITAIL")), ("S1", v("IS1")), ("S2 (stall 33-37)", v("IS2"))]),
            ("Pack / FC input (V)", [("pack at distribution", v("DIST_P") - v("DIST_N")), ("ESC input", v("ESC_P") - v("ESC_N")), ("VBAT at U10", v("VBAT_U10"))]),
            ("FC rails (V)", [("+5V", v("P5V")), ("+5V_PORTS", v("P5V_PORTS")), ("+3V3 at MCU", v("MCU3V3"))]),
            ("Servo supply (V)", [("J17 SERVO_V", v("J17_1")), ("S1 terminals", v("S1_P") - v("S1_N")), ("S2 terminals", v("S2_P") - v("S2_N"))]),
            ("Ground offsets vs FC GND (V)", [("ESC_N", v("ESC_N")), ("TAIL_N", v("TAIL_N")), ("GJ17 (BEC GND pin)", v("GJ17")), ("PACK_N", v("PACK_N"))]),
            ("Harness contact currents (A)", [("J2.2 GND", cur("R" + "")), ]),
            ("Signals at receivers, own ground (V)", [("M1 at main ESC", v("ESC_SIG") - v("ESC_N")), ("M8 at tail ESC", v("TAIL_SIG") - v("TAIL_N")),
                                                      ("M5 at S1", v("S1_SIG") - v("S1_N"))]),
            ("U1 input pins (V)", [("U1.37 ESC_TLM", v("U1_37")), ("U1.23 RPM", v("U1_23")), ("U1.15 VBAT_SENSE", v("U1_15")), ("U1.16 CUR_SENSE", v("U1_16"))])]
    parts = json.load(open(os.path.join(OUT, name + "_parts.json")))
    j2 = [(lbl.split(" (")[0], I[ref]) for ref, a, b, r, lbl in parts["wires"] if lbl.startswith(("J2.1", "J2.2", "J3.1", "J3.2", "tail ESC signal-lead", "BEC output wire (-)"))]
    rows[5] = ("Harness contact currents (A)", j2[:4])
    cols = ["#1f77b4", "#d62728", "#2ca02c", "#9467bd"]
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{T + len(rows) * (H + 28) + 30}" font-family="sans-serif" font-size="12">',
           f'<rect width="100%" height="100%" fill="white"/><text x="{L}" y="22" font-size="15" font-weight="bold">FC01 Rev C in a 2S heli: {name}</text>']
    sel = slice(None, None, max(1, len(t) // 5000))
    import heli_system_sim as hs
    for k, (title, series) in enumerate(rows):
        y0 = T + k * (H + 28)
        vals = np.concatenate([s[sel] for _, s in series]) if series else np.zeros(2)
        lo, hi = float(vals.min()), float(vals.max()); pad = (hi - lo) * 0.08 + 1e-3; lo -= pad; hi += pad
        out.append(f'<rect x="{L}" y="{y0}" width="{W - L - 20}" height="{H}" fill="none" stroke="#999"/><text x="{L + 5}" y="{y0 + 14}" font-weight="bold">{title}</text>')
        for te, _ in hs.EVENTS:
            xx = L + te / tm[-1] * (W - L - 20); out.append(f'<line x1="{xx:.1f}" x2="{xx:.1f}" y1="{y0}" y2="{y0 + H}" stroke="#f0d0a0"/>')
        for gv in np.linspace(lo, hi, 5):
            yy = y0 + H - (gv - lo) / (hi - lo) * H
            out.append(f'<line x1="{L}" x2="{W - 20}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#eee"/><text x="{L - 5}" y="{yy + 4:.1f}" text-anchor="end">{gv:.2f}</text>')
        for j, (lbl, s) in enumerate(series):
            xs = L + tm[sel] / tm[-1] * (W - L - 20); ys = y0 + H - (s[sel] - lo) / (hi - lo) * H
            out.append(f'<polyline fill="none" stroke="{cols[j % 4]}" stroke-width="1" points="{" ".join(f"{a:.1f},{b:.1f}" for a, b in zip(xs, ys))}"/>')
            out.append(f'<text x="{W - 260}" y="{y0 + 16 + j * 14}" fill="{cols[j % 4]}">{lbl}</text>')
    yb = T + len(rows) * (H + 28) + 10
    out.append(f'<text x="{L}" y="{yb}">time (ms) 0 .. {tm[-1]:.0f}; orange lines = flight events (timeline.csv)</text></svg>')
    open(os.path.join(od, "plots.svg"), "w", encoding="utf-8").write("\n".join(out))

if __name__ == "__main__":
    names = sys.argv[1:] or [n for n in hs.SCEN if os.path.exists(os.path.join(OUT, n + ".npz"))]
    allc = {}
    for n in names:
        allc[n] = analyse(n)
        bad = [c for c in allc[n] if c["result"] == "FAIL"]
        print(f"\n{n}: {len(allc[n])} checks, {len(bad)} FAIL")
        for c in bad: print(f"   FAIL {c['item']}: {c['value']} (limit {c['op']} {c['limit']}) - {c['basis']}")
    json.dump(allc, open(os.path.join(OUT, "checks_all.json"), "w"), indent=1)
