"""Analysis and report for revd_sim.py runs (WP08 wave 4, Claude subagent). SIMULATION ONLY (GOV-008).
Writes <run root>/RESULTS_revd.md, results_revd.json and per-group CSV files. Criteria are the proposed ones named in
CR-WP02-03 r2 / CR-WP03-03 r2-r3; a PASS here means "conforms to proposed criterion" until the D-12 limits are final."""
import os, sys, json, csv, math, re
from pathlib import Path
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import revd_sim as rs

OUT, ROOT = rs.OUT, rs.RUN_ROOT
def load(n):
    d = dict(np.load(OUT / f"{n}.npz")); t = d.pop("t").astype(float)
    return t, {k: v.astype(float) for k, v in d.items()}
def first(mask, t, default=None):
    return float(t[np.argmax(mask)]) if mask.any() else default
def chk(rows, case, item, val, op, lim, basis):
    ok = None if val is None or lim is None else ((val < lim) if op == "<" else (val > lim) if op == ">" else (val <= lim) if op == "<=" else (val >= lim))
    rows.append(dict(case=case, item=item, value=None if val is None else round(float(val), 4), op=op, limit=lim,
                     result="INFO" if ok is None else ("PASS" if ok else "FAIL"), basis=basis))

# ------------------------------------------------------------------------------------------------ wave-5 cold starts
def cold5(rows, n, c, t, d):
    """Wave-5 cold starts (rs.p1_w5_cases). Run 25 ms; end window = last 5 ms."""
    vin, p5, m3, ok, pgf = d["vbat_u10"], d["p5v"], d["mcu3v3"], d["xu10.ok"] > 0.5, d["xu10.pgf"]
    end = t >= 20e-3; ts = first(ok, t)
    m = dict(started=ts is not None)
    vmin = battery_min = None
    if ts is not None:
        t3 = first((t > ts) & (p5 >= 3.0), t, t[-1])
        startup = (t >= ts) & (t <= t3)
        vmin = float(vin[startup].min())
        # In the cold deck, R101 is the only element between the ideal source and the battery terminal.
        # Current continuing through L101 is therefore the same branch current.
        emf = np.interp(t[startup], [0.0, 10e-6, 11e-6], [0.0, 0.0, c["vb"]])
        battery_min = float((emf - c["rint"] * d["ll101#branch"][startup]).min())
    pg = bool((pgf > 0.5).any()); up = first(m3 >= 3.0, t)
    # Loads reach their requested current once the voltage at each load reaches its model clamp.
    # At 4 V on a port pin, that port's drop through its trace is Iport * Rtrace.
    full_port_voltage = max(4.0 + current * rs.cu("+5V_PORTS", f"U13.6->{port}.1")
                            for port, current in rs.PORTS.items())
    full = (d["p5v_ports"] >= full_port_voltage) & (p5 >= 4.0) & (m3 >= 2.8)
    if "bt" in d:
        full &= d["bt"] >= 0.99
    tfull = first(full, t)
    full_at_end = bool(full[end].all())
    chk(rows, n, "U10 VIN min from start until VOUT >= 3.0 V (V)", vmin, ">=", 3.0, f"{S70} VIN for start-up (Vout < 3.0 V) 3.0 V min")
    chk(rows, n, "U10 PG level 4.8 V reached (1 = yes)", float(pg), ">=", 1, f"{S70} 8.4.4: soft-start limit until PG")
    chk(rows, n, "full load held at 20–25 ms (1 = yes)", float(full_at_end), ">=", 1,
        "modeled board and port voltage clamps reached and boot gate at least 99% throughout the window")
    chk(rows, n, "+5V min 20-25 ms (V)", p5[end].min(), ">=", 4.5, "CR-WP02-03 r2 P1: +5V >= 4.5 V")
    chk(rows, n, "+3V3 min 20-25 ms (V)", m3[end].min(), ">=", 3.0, "CR-WP02-03 r2 P1: +3V3 3.0-3.6 V")
    chk(rows, n, "+3V3 max (V)", m3.max(), "<=", 3.6, "CR-WP02-03 r2 P1: +3V3 3.0-3.6 V")
    chk(rows, n, "+3V3 min after first reaching 3.0 V (V) [NRST high: no supply dip]", m3[t >= up].min() if up is not None else 0.0, ">=", 3.0,
        "CR-WP02-03 r2 P1 'NRST high after reset release' (derived); 0 = never reached 3.0 V")
    r = rows[-7:]
    m.update(pg=pg, vin_start_ok=r[0]["result"] == "PASS", starts=all(x["result"] == "PASS" for x in r[1:]),
             t_pg_ms=None if not pg else round(first(pgf > 0.5, t) * 1e3, 3), t_3v3_ms=None if up is None else round(up * 1e3, 3),
             t_full_ms=None if tfull is None else round(tfull * 1e3, 3), vin_min_start=vmin, battery_min_start=battery_min, full_at_end=full_at_end, p5v_min_end=float(p5[end].min()))
    return m

SRC_NAME = {"F25C": "25 C curve", "Fm40C": "-40 C curve", "F125C": "125 C curve", "ASSUMED": "0.8 A x 0.80 (ASSUMED)"}
SETS = {"P1d": "as designed, delay 1 ms", "P1e": "as designed, delay 10 ms", "P1f": "as designed, full load from t = 0 (bounding)",
        "P1n": "as P1d, 360 mA ports, no U3 soft start (model check)", "P1b": "OPTION B STUDY, not the design, delay 1 ms",
        "P1g": "OPTION B STUDY, not the design, full load from t = 0"}
v5 = lambda a: "" if not a else f"{'PASS' if sum(a) == len(a) else 'FAIL' if not sum(a) else 'MIXED'} {sum(a)}/{len(a)}"
def w5(meas):
    cs = rs.power_cases(); return [(n.split("_")[0], cs[n], m) for n, m in meas.items() if n.startswith(rs.P1_W5)]
def vin_shortfall(cases):
    measured = [m["vin_min_start"] for m in cases if m["vin_min_start"] is not None]
    return f"{sum(v < 3.0 for v in measured)}/{len(measured)} ({min(measured):.6f} V)" if measured else "UNKNOWN"

def cold_sets(meas):
    """One row per set and U10 source. start = every P1 check except the VIN one; VIN >= 3.0 V is counted separately."""
    out = []
    for g, name in SETS.items():
        for src in rs.U10_SRC:
            s = [m for x, c, m in w5(meas) if x == g and c["src"] == src]
            if s: out.append(dict(set=f"{g}: {name}", u10=SRC_NAME[src], cases=len(s), start=v5([m["starts"] for m in s]),
                                  vin_below_3V0=vin_shortfall(s)))
    return out
def cold_vin(meas):
    """U10 VIN < 3.0 V before VOUT reaches 3.0 V: cases short / cases run, and worst value, per source condition."""
    out = []
    for vb in (3.3, 3.2):
        for rint in (0.06, 0.10):
            for load, q1 in rs.P1_CORNERS:
                for src in rs.U10_SRC:
                    row = dict(emf=f"{vb} V", rint_mOhm=round(rint * 1e3), q1=q1, full_load=load, u10=SRC_NAME[src])
                    for g in SETS:
                        s = [m for x, c, m in w5(meas) if x == g and (c["vb"], c["rint"], c["load"], c["q1"], c["src"]) == (vb, rint, load, q1, src)]
                        row[g] = "" if not s else vin_shortfall(s)
                    out.append(row)
    return out
def cold_matrix(meas, g):
    """Start result per condition for one set. Columns: pre-boot ports / board side. Rows: EMF, U10 source, Q1 + load corner; two Rint each."""
    out = []
    for vb in (3.3, 3.2):
        for src in rs.U10_SRC:
            for load, q1 in rs.P1_CORNERS:
                s = [(c, m) for x, c, m in w5(meas) if x == g and (c["vb"], c["src"], c["load"], c["q1"]) == (vb, src, load, q1)]
                if not s: continue
                row = dict(emf=f"{vb} V", u10=SRC_NAME[src], q1=q1, full_load=load)
                for c, m in s:
                    k = "full from t=0" if c["brd"] == "full" else f"{rs.PRE_PORT[c['port']] * 1e3:.0f} mA / {rs.PRE_BOARD[c['brd']] * 100:.0f} %"
                    row.setdefault(k, []).append(m["starts"])
                out.append({k: v5(x) if isinstance(x, list) else x for k, x in row.items()})
    return out
def solver_abort_ms(name):
    log = OUT / f"{name}.log"
    if not log.is_file():
        return None
    match = re.search(r"Timestep too small; time = ([0-9.eE+-]+)", log.read_text(encoding="utf-8", errors="replace"))
    return None if match is None else float(match.group(1)) * 1e3


def cold_cases(meas):
    """Report every planned cold-start case, including cases without complete output."""
    rows = []
    for name, case in rs.power_cases().items():
        if not name.startswith(rs.P1_W5):
            continue
        m = meas.get(name)
        abort = solver_abort_ms(name) if m is None else None
        if m is None:
            status = "NO OUTPUT" if abort is None else "SOLVER ABORT"
        else:
            status = "PASS" if m["starts"] else "FAIL"
        vin = None if m is None else m["vin_min_start"]
        vin_result = "UNKNOWN" if vin is None else ("YES" if vin < 3.0 else "NO")
        battery = None if m is None else m["battery_min_start"]
        board_amps = rs.LOAD5[case["load"]] - sum(rs.PORTS.values())
        board_share = rs.PRE_BOARD.get(case["brd"], 1.0)
        rows.append(dict(case=name, preboot_board_nominal_mA=f"{1000 * board_amps * board_share:.2f}",
                         preboot_port_request_mA=f"{1000 * rs.PRE_PORT[case['port']]:.0f}",
                         start=status, solver_abort_ms=None if abort is None else f"{abort:.5f}",
                         vin_below_3V0=vin_result, vin_min_V=None if vin is None else f"{vin:.6f}",
                         battery_terminal_min_V=None if battery is None else f"{battery:.6f}",
                         pg_ms=None if m is None else m["t_pg_ms"],
                         full_load_ms=None if m is None else m["t_full_ms"],
                         full_load_at_end=None if m is None else ("YES" if m["full_at_end"] else "NO")))
    return rows

def running_table(rows):
    """P2-P5 per condition, flat-eta cases next to the SLVSC58B-curve cases: worst value and PASS/FAIL of each case."""
    cs = rs.power_cases(); by = {}
    for r in rows: by.setdefault(r["case"], []).append(r)
    out = {}
    for n, rr in by.items():
        g = n.split("_")[0]
        if g not in ("P2", "P3", "P4", "P5", "P2c", "P3c", "P4c", "P5c"): continue
        c = cs[n]; kind = g.rstrip("c"); k = (kind, "ramp" if kind == "P2" else c["vb"], c["rint"], c["load"], c["q1"])
        x = out.setdefault(k, dict(test=k[0], emf=k[1], rint_mOhm=round(k[2] * 1e3), load=k[3], q1=k[4]))
        a = x.setdefault("typ curves" if g.endswith("c") else "eta 0.80 flat", [0, 0]); a[0] += all(r["result"] != "FAIL" for r in rr); a[1] += 1
    return [{k: (f"{'PASS' if v[0] == v[1] else 'FAIL' if not v[0] else 'MIXED'} {v[0]}/{v[1]}" if isinstance(v, list) else v) for k, v in x.items()} for x in out.values()]

# ------------------------------------------------------------------------------------------------ power (CR-WP02-03 r2)
S70 = "SLVSC58B 7.5"; ENG1 = "ENG-01"; ENG2 = "ENG-02"
def power(names):
    cases = rs.power_cases(); rows = []; meas = {}
    for n in names:
        c = cases[n]; k = c["kind"]; w5 = n.startswith(rs.P1_W5)
        try: t, d = load(n)
        except FileNotFoundError: chk(rows, n, "run", None, "", None, "NO OUTPUT (run failed)"); continue
        vin, p5, m3 = d["vbat_u10"], d["p5v"], d["mcu3v3"]; m = {}
        ib = np.abs(d["ll101#branch"]); pq1 = np.abs(d["q1_d"] - d["vbat"]) * ib
        if w5:
            rs5 = cold5(rows, n, c, t, d); meas[n] = rs5
            continue
        if k == "cold":
            ok = d["xu10.ok"] > 0.5; ts = first(ok, t)
            if ts is None:
                chk(rows, n, "U10 starts", 0, ">", 0.5, f"{S70}: VIN >= 3.0 V needed for start-up"); meas[n] = m; continue
            t3 = first((t > ts) & (p5 >= 3.0), t, t[-1]); w = (t >= ts) & (t <= t3)
            m.update(t_start_ms=ts * 1e3, t_vout3_ms=t3 * 1e3, pg_reached=bool((p5 >= 4.8).any()), vbat_emf=c["vb"])
            chk(rows, n, "U10 VIN min from start until VOUT >= 3.0 V (V)", vin[w].min(), ">=", 3.0, f"{S70} VIN for start-up (Vout < 3.0 V) 3.0 V min")
            chk(rows, n, "VOUT reaches 3.0 V (1 = yes)", float(t3 < t[-1]), ">=", 1, f"{S70} start-up")
            chk(rows, n, "U10 PG level 4.8 V reached (1 = yes)", float(m["pg_reached"]), ">=", 1, f"{S70} 8.4.4: 1 A soft-start limit until PG")
            win = t >= 10e-3
            chk(rows, n, "+5V min 10-15 ms (V)", p5[win].min(), ">=", 4.5, "CR-WP02-03 r2 P1: +5V >= 4.5 V")
            chk(rows, n, "+3V3 min 10-15 ms (V)", m3[win].min(), ">=", 3.0, "CR-WP02-03 r2 P1: +3V3 3.0-3.6 V")
            chk(rows, n, "+3V3 max (V)", m3.max(), "<=", 3.6, "CR-WP02-03 r2 P1: +3V3 3.0-3.6 V")
            up = first(m3 >= 3.0, t)
            chk(rows, n, "+3V3 min after first reaching 3.0 V (V) [NRST high: no supply dip]", m3[t >= up].min() if up else None, ">=", 3.0,
                "CR-WP02-03 r2 P1 'NRST high after reset release' (derived: +3V3 never re-enters the reset/brown-out range)")
        elif k == "ramp":
            r = t >= 8e-3; emf = lambda tt: 3.6 - (tt - 8e-3) * 1.8 / 40e-3
            t2 = first(r & (vin < 2.0), t); t45 = first(r & (p5 < 4.5), t); t30 = first(r & (m3 < 3.0), t)
            e2 = emf(t2) if t2 else None; e45 = emf(t45) if t45 else None
            m.update(emf_at_vin_2V0=e2, emf_at_p5v_4V5=e45, emf_at_3v3_3V0=emf(t30) if t30 else None)
            chk(rows, n, "battery EMF where U10 VIN = 2.0 V (V)", e2, "<=", 2.7, "CR-WP02-03 r2 P2 (D-02 running 2.7 V)")
            chk(rows, n, "battery EMF where +5V < 4.5 V (V)", e45, "<=", 2.7, "CR-WP02-03 r2 P2/ENG-01: regulation down to 2.7 V")
            i27 = (t >= 8e-3) & (np.abs(emf(t) - 2.7) < 0.01)
            if i27.any(): m.update(q1_w_at_2V7=float(pq1[i27].mean()), iin_at_2V7=float(ib[i27].mean()))
        elif k in ("step", "short", "short2051", "servo_same"):
            w = t >= 10.5e-3
            chk(rows, n, "U10 VIN min (V)", vin[w].min(), ">=", 2.0, f"{S70} VIN 2.0 V min once started ({ENG1})")
            chk(rows, n, "+3V3 min (V)", m3[w].min(), ">=", 3.0, f"{ENG2 if 'short' in k else ENG1}: +3V3 >= 3.0 V (NRST high)")
            chk(rows, n, "+3V3 max (V)", m3[w].max(), "<=", 3.6, "+3V3 <= 3.6 V (DS12110)")
            chk(rows, n, "+5V min (V)", p5[w].min(), ">=", 4.5, "CR-WP02-03 r2 P3: +5V >= 4.5 V" if k != "short" else "info for P4 (+5V >= 4.5 V)")
            if k in ("short", "short2051"):
                ws = (t >= 12.1e-3) & (t <= 62e-3); iin = np.abs(d["vi_u10i#branch"])
                il = c.get("ilim_val", rs.U10_ILIM["min"]); pg = d["xu10.pgf"]
                ilim_eff = 1.0 + (il - 1.0) * pg
                frac = float(np.mean(iin[ws] >= 0.98 * ilim_eff[ws]))
                if "tj" in c: frac = float(np.mean(d["xu10.io"][ws] >= 0.98 * d["xu10.imax"][ws]))   # output capability = Fig. 43 curve
                chk(rows, n, "fraction of 12.1-62 ms with U10 in input current limit", frac, "<=", 0.0, "CR-WP02-03 r2 P4: U10 not in input limit after U13 response")
                m.update(i_port_short_A=float(np.abs((d["p5v_ports"] - d[c["port"].lower() + "_1"]) / rs.cu("+5V_PORTS", f"U13.6->{c['port']}.1"))[ws].mean()))
            if k == "servo_same": m.update(servo_min_V=float(d["j17_1"][w].min()), note="NOT SUPPORTED installation (CR-WP02-04 r2)")
            m.update(q1_w_avg=float(pq1[w].mean()), q1_w_peak=float(pq1[w].max()), ibatt_peak=float(ib[w].max()))
        elif k == "hotplug":
            vgs = d["pfet_g"] - d["vbat"]
            chk(rows, n, "U10 VIN peak (V)", vin.max(), "<=", 16.0, "SLVSC58B 7.3 recommended VIN 16 V max")
            chk(rows, n, "U10 VIN peak vs abs max (V)", vin.max(), "<=", 20.0, "SLVSC58B 7.1 VIN abs max 20 V")
            chk(rows, n, "Q1 VGS min (V)", vgs.min(), ">=", -12.0, "AO3401A VGS +-12 V ([AOS]/[UMW] abs max)")
            chk(rows, n, "Q1 |VDS| max (V)", np.abs(d["q1_d"] - d["vbat"]).max(), "<=", 30.0, "AO3401A VDS -30 V")
            chk(rows, n, "+5V peak (V)", p5.max(), "<=", 5.5, "+5V peripherals 5.5 V (archived check)")
            m.update(vgs_min=float(vgs.min()))
        m.update(vin_min=float(vin[t > 1e-3].min()), p5v_min_after_10ms=float(p5[t >= 10.5e-3].min()) if t[-1] > 11e-3 else None)
        meas[n] = m
    return rows, meas

# ------------------------------------------------------------------------------------------------ heli (CR-WP03-03 r2/r3)
WIN = {"punch 17-21 ms": (17e-3, 21e-3), "bailout 27.5-31 ms": (27.5e-3, 31e-3), "flight 6-45 ms": (6e-3, 45e-3)}
def events(t, i, v, thr=0.01):
    on = np.abs(i) > thr; out = []
    if not on.any(): return out
    edges = np.flatnonzero(np.diff(np.concatenate([[0], on.astype(int), [0]])))
    dt = t[1] - t[0]
    for a, b in zip(edges[::2], edges[1::2]):
        p = np.abs(v[a:b] * i[a:b]); e = float(p.sum() * dt); pk = float(p.max())
        out.append(dict(t_ms=round(t[a] * 1e3, 3), width_ms=round((b - a) * dt * 1e3, 3), ipk_A=round(float(np.abs(i[a:b]).max()), 3),
                        ppk_W=round(pk, 2), energy_mJ=round(e * 1e3, 3), w50_us=round(float((p > 0.5 * pk).sum() * dt * 1e6), 1)))
    return out

def heli(names):
    cases = rs.heli_cases(); rows = []; meas = {}
    try:
        sys.path.insert(0, str(rs.SIM)); import heli_analyse as ha
        ha.OUT = str(OUT)
    except Exception as e:
        ha = None; print("heli_analyse not usable:", e)
    for n in names:
        c = cases[n]
        try: t, d = load(n)
        except FileNotFoundError: chk(rows, n, "run", None, "", None, "NO OUTPUT (run failed)"); continue
        parts = json.load(open(OUT / f"{n}_parts.json")); v = lambda x: np.zeros_like(t) if x.upper() == "GND" else d[x.lower()]
        fl = t >= 6e-3; m = dict(topology=c["topo"], profile=c["prof"], j3_lead_cm=c["lead"], bank=c["bank"], installer=c["inst"] or "missing")
        # ---- ENG-03 contacts (RMS per window)
        for ref, a, b, r, label in parts["wires"]:
            tag = None
            if label.startswith("J2.1") or label.startswith("J2.2"): tag, lim, basis = label.split()[0], 1.0, "ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2)"
            elif label.startswith("J3.1 battery lead") or label.startswith("J3.2 battery lead"): tag, lim, basis = label.split()[0], None, "J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records)"
            elif "J14.3" in label: tag, lim, basis = "J14.3", None, "2.54 mm header: archived 3 A basis is uncited -> info"
            elif label.startswith("BEC output wire (-)"): tag, lim, basis = "J17.2", None, "J17 rating UNKNOWN -> info"
            elif label.startswith("J18.2"): tag, lim, basis = "J18.2", None, "info"
            if not tag: continue
            i = (v(a) - v(b)) / r
            for wn, (t0, t1) in WIN.items():
                w = (t >= t0) & (t <= t1); rms = float(np.sqrt(np.mean(i[w] ** 2)))
                chk(rows, n, f"{tag} RMS {wn} (A)", rms, "<=", lim, basis)
        # ---- signals and FC rails (selected heli_analyse checks + Rev D limits)
        if ha is not None:
            try:
                for x in ha.analyse(n):
                    it = x["item"]
                    if "high level min at receiver" in it and ("M1" in it or "M8" in it):
                        chk(rows, n, it + " (V)", x["value"], ">=", 2.4, "CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground")
                    elif "low level max at receiver" in it and ("M1" in it or "M8" in it):
                        chk(rows, n, it + " (V)", x["value"], "<=", 0.4, "CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground")
                    elif it.startswith("U1.37 ESC_TLM USART7 RX max"): chk(rows, n, "U1.37 ESC_TLM max (V)", x["value"], "<=", 4.0, "DS12110 (CR-WP03-03 r2: -0.30..+4.00 V)")
                    elif it.startswith("U1.37 ESC_TLM USART7 RX min"): chk(rows, n, "U1.37 ESC_TLM min (V)", x["value"], ">=", -0.3, "DS12110 (CR-WP03-03 r2: -0.30..+4.00 V)")
                    elif it.startswith("ESC current ADC error"): chk(rows, n, "CUR_SENSE error during punch (A)", x["value"], "<", None, "reported (CR-WP03-03 r2)")
            except Exception as e:
                chk(rows, n, f"heli_analyse failed: {e}", None, "", None, "")
        gnd_off = np.abs(v("ESC_N"))[fl]; m.update(fc_gnd_vs_esc_neg_max_V=float(gnd_off.max()))
        chk(rows, n, "U10 VIN min (V)", v("VBAT_U10")[fl].min(), ">=", 2.0, "SLVSC58B 7.5")
        chk(rows, n, "U10 VIN max (V)", v("VBAT_U10")[fl].max(), "<=", 16.0, "SLVSC58B 7.3")
        chk(rows, n, "+5V min (V)", v("P5V")[fl].min(), ">=", 4.5, "receiver/GPS 4.5 V")
        chk(rows, n, "+3V3 min (V)", v("MCU3V3")[fl].min(), ">=", 3.0, "+3V3 3.0 V"); chk(rows, n, "+3V3 max (V)", v("MCU3V3")[fl].max(), "<=", 3.6, "DS12110 3.6 V")
        # ---- ENG-04 SERVO_V
        j17 = v("J17_1") - v("GJ17")
        chk(rows, n, "ENG-04 J17 SERVO_V max, flight (V)", j17[fl].max(), "<=", 8.4, "proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending)")
        chk(rows, n, "ENG-04 J17 SERVO_V min, flight (V)", j17[fl].min(), ">=", 4.8, "proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending)")
        for s in ("S1", "S2", "S3"):
            st = (v(f"{s}_P") - v(f"{s}_N"))[fl]
            chk(rows, n, f"ENG-04 {s} servo terminal max (V)", st.max(), "<=", 8.4, "proposed 4.8-8.4 V")
            chk(rows, n, f"ENG-04 {s} servo terminal min (V)", st.min(), ">=", 4.8, "proposed 4.8-8.4 V")
        st0 = t < 6e-3
        bec = [w for w in parts["wires"] if w[4].startswith("BEC output wire (+)")][0]
        ibec = (v(bec[1]) - v(bec[2])) / bec[3]
        m.update(startup_j17_max_V=float(j17[st0].max()), startup_bec_ipk_A=float(ibec[st0].max()), j17_flight_max_V=float(j17[fl].max()),
                 j17_flight_min_V=float(j17[fl].min()))
        # ---- part stress
        for ref, node, rating in (("C15", "C15_B", 25), ("C16", "C16_B", 25), ("C63", "C63_B", 25), ("C64", "C64_B", 25), ("CI", "CI_A", 16)):
            if node.lower() not in d: continue
            gnd = "GJ17" if ref in ("C63", "C64", "CI") else "GND"
            vp = (v(node) - v(gnd)); ip = d.get(f"vi_{ref.lower()}#branch")
            chk(rows, n, f"{ref} peak voltage (V)", np.abs(vp).max(), "<=", rating, f"{ref} rated {rating} V ([S] / [FR])")
            if ip is not None:
                rms = float(np.sqrt(np.mean(ip[fl] ** 2)))
                m[f"{ref}_ipk_A"] = float(np.abs(ip).max()); m[f"{ref}_irms_flight_A"] = rms
                if ref == "CI": chk(rows, n, "installer cap RMS current, flight (A)", rms, "<=", 1.79, "[FR] 1790 mA rms (100 kHz, 105 C)")
        i6 = d["vi_d6#branch"]; v6 = v("D6_B"); ev = events(t, i6, v6)
        m["d6_events"] = ev
        m["d6_ppk_W"] = max([e["ppk_W"] for e in ev], default=0.0); m["d6_energy_max_mJ"] = max([e["energy_mJ"] for e in ev], default=0.0)
        chk(rows, n, "D6 peak power (W)", m["d6_ppk_W"], "<=", 200.0, "SMF9.0CA 200 W 10/1000 us single-pulse ([TVS] p. 1); repetitive rating UNKNOWN")
        chk(rows, n, "D6 conduction events >10 mA in 45 ms (count)", len(ev), "<", None, "info: repetition vs 0.01 % duty note ([TVS] p. 1)")
        meas[n] = m
    return rows, meas

def inrush(names):
    rows = []; meas = {}
    for n in names:
        try: t, d = load(n)
        except FileNotFoundError: chk(rows, n, "run", None, "", None, "NO OUTPUT"); continue
        c = rs.inrush_cases()[n]; i = d["vi_j17#branch"]; vj = d["j17_1"]
        on = np.abs(i) > 1.0
        m = dict(ipk_A=float(np.abs(i).max()), t_over_1A_us=float(on.sum() * (t[1] - t[0]) * 1e6), j17_peak_V=float(vj.max()),
                 j17_final_V=float(vj[-1]), d6_ipk_A=float(np.abs(d["vi_d6#branch"]).max()))
        chk(rows, n, "J17 peak (V)", vj.max(), "<=", 9.0, "9.0 V board stress-screen ceiling ([BASE] SPEC 1, 3)")
        chk(rows, n, "J17 peak vs servo guard (V)", vj.max(), "<=", 8.4, "proposed 8.4 V servo guard (applies to supported sources only)")
        chk(rows, n, "plug-in peak current (A)", m["ipk_A"], "<", None, "info: source/connector ratings UNKNOWN")
        meas[n] = m
    return rows, meas

# ------------------------------------------------------------------------------------------------ report
def table(rows, cols):
    out = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for r in rows: out.append("| " + " | ".join("" if r.get(c) is None else (f"{r[c]:.4g}" if isinstance(r[c], float) else str(r[c])) for c in cols) + " |")
    return out

def summarize(rows, key=lambda r: r["item"]):
    g = {}
    for r in rows:
        k = (r["case"].split("_")[0], key(r)); x = g.setdefault(k, dict(group=k[0], item=k[1], n=0, fail=0, worst=None, worst_case=None, limit=r["limit"], op=r["op"], basis=r["basis"]))
        x["n"] += 1; x["fail"] += r["result"] == "FAIL"
        if r["value"] is not None:
            worse = x["worst"] is None or ((r["value"] < x["worst"]) if r["op"] in (">", ">=") else (r["value"] > x["worst"]))
            if worse: x["worst"], x["worst_case"] = r["value"], r["case"]
    return list(g.values())

def main(group="all"):
    res = {}
    if (ROOT / "results_revd.json").exists(): res = json.load(open(ROOT / "results_revd.json"))
    for g, fn in (("power", power), ("heli", heli), ("inrush", inrush)):
        if group not in (g, "all", "report"): continue
        names = [n for n in getattr(rs, f"{g}_cases")() if (OUT / f"{n}.npz").exists()]
        rows, meas = fn(names); res[g] = dict(rows=rows, meas=meas, cases=len(getattr(rs, f"{g}_cases")()), ran=len(names))
        with open(ROOT / f"checks_{g}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=["case", "item", "value", "op", "limit", "result", "basis"]); w.writeheader(); w.writerows(rows)
    if (OUT / "dccheck.json").exists(): res["dccheck"] = json.load(open(OUT / "dccheck.json"))
    json.dump(res, open(ROOT / "results_revd.json", "w"), indent=1, default=str)
    md = ["# FC-01 Rev D corrective simulations (WP08 waves 4 and 5) - generated by revd_report.py", "",
          "**SIMULATION ONLY, NOT PHYSICAL EVIDENCE (GOV-008).** PASS = conforms to the proposed criterion (D-12 limits not final).", ""]
    for g in ("power", "inrush", "heli"):
        if g not in res: continue
        md += [f"## {g}: {res[g]['ran']} of {res[g]['cases']} cases with output", ""]
        md += table(summarize(res[g]["rows"]), ["group", "item", "n", "fail", "worst", "worst_case", "op", "limit", "basis"]) + [""]
        if g == "power":
            pm = res[g]["meas"]
            md += [
                "Wave-5 P1 start results cover PG, modeled full load sustained over 20–25 ms and rail checks. U10 VIN compliance is reported separately. Solver aborts have no modeled electrical verdict.",
                "Legacy P1 results retain the immediate load ramp for comparison and do not establish the Rev D cold-start outcome.",
                "Case voltages are source EMF ahead of Rint, so these are sensitivity runs. Rev D SPEC defines the 3.3 V floor at the battery under load at power-up. The case table gives the minimum loaded battery-terminal voltage over the same startup window as U10 VIN.",
                "The wave-5 verifier's gated runs included 360 mA of port load. The 5/25/50% settings applied to the board-side load.",
                "The primary 375 mA board-side grid uses the typical full-load level with TYP and MAX Q1. The 105 °C/HOT overload sensitivity uses 657 mA board-side at full load, so its nominal pre-boot currents are higher.",
                "Port current is the requested load level before the boot transition, subject to the voltage-dependent load model. In option B, the modeled switch isolates the load until U10 reaches PG.",
                "Option B also adds an assumed 100 µF of module capacitance and uses the 526 mA maximum U13 limit (468 mA typical in the as-wired cases). Its results combine these settings with PG gating.",
                "",
            ]
            cols = lambda q: list(dict.fromkeys(k for r in q for k in r))
            for title, q in [("Wave-5 cold starts by set", cold_sets(pm)), ("Individual wave-5 cold-start cases", cold_cases(pm)), ("U10 VIN below 3.0 V before VOUT reaches 3.0 V: cases short / run (worst V)", cold_vin(pm))] + \
                            [(f"Start result per condition, {g}: {name}", cold_matrix(pm, g)) for g, name in SETS.items()] + \
                            [("ENG-01 / ENG-02 running cases per condition (P2-P5)", running_table(res[g]["rows"]))]:
                if q: md += [f"## {title}", ""] + table(q, cols(q)) + [""]
    if any(n.startswith(("H0c_", "H1c_", "H2c_")) for n in res.get("heli", {}).get("meas", {})):
        md += ["Curve-based 2S heli cases use extrapolation beyond the tabulated converter model knots. "
               "These cases compare modeled behavior and do not establish converter current margin.", ""]
    mp = OUT / "missing_partial.json"
    if mp.exists():
        md += ["## Heli cases that aborted: partial results up to 20 us before the abort (missing_partial.py)", "",
               "Lower bound on the J17 excursion: the solver did not converge past the abort. ENG-04 limit 8.4 V (proposed).", ""]
        rowsp = [dict(case=k, **{kk: (round(vv, 6) if isinstance(vv, float) else vv) for kk, vv in v.items()},
                      eng04=("FAIL" if v["j17_max_V"] > 8.4 else "INCOMPLETE")) for k, v in json.loads(mp.read_text()).items()]
        md += table(rowsp, ["case", "abort_s", "simulated_to_s", "j17_max_V", "j17_min_after_6ms_V", "first_over_8V4_s", "d6_ipk_A", "eng04"]) + [""]
    if "dccheck" in res:
        md += ["## AO3401A model check (CR-WP02-05)", ""] + table(res["dccheck"], ["model", "vgs", "id", "rds_mohm", "kind", "pF"]) + [""]
    (ROOT / "RESULTS_revd.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")   # LF: same hash as the git blob (WP08-VF-05)
    print(f"report: {ROOT / 'RESULTS_revd.md'}")

if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "all")
