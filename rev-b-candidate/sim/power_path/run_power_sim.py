"""FC-01 Rev B end-to-end power-path simulation using KiCad 10's bundled ngspice (ngspice.dll + XSPICE code models).

Usage (from this folder, with KiCad's python):
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" run_power_sim.py            # all scenarios in parallel
  ... run_power_sim.py nominal worst                                                   # selected scenarios
Outputs go to ./out : <scenario>.cir (stand-alone netlist), <scenario>.npz (waveforms), <scenario>.svg, results.md
"""
import ctypes, os, sys, json, subprocess, time
from string import Template
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
KICAD = os.environ.get("KICAD_DIR", os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0"))
BIN = os.path.join(KICAD, "bin")
CM = os.path.join(KICAD, "lib", "ngspice")

# ------------------------------------------------------------------ scenarios
NOM = dict(rsrc="30m", lcable="1u", rfuse="0.09", c12="6u", c22="11u", c10="5u", ilim="2.8", uvlo_r="3.5", rdcr="35m")
WORST = dict(rsrc="100m", lcable="1.5u", rfuse="0.21", c12="5u", c22="9u", c10="4u", ilim="2.5", uvlo_r="3.7", rdcr="40m")

def pwl(pts): return " ".join(f"{t:g} {v:g}" for t, v in pts)
def plug(v, trise=1e-6): return [(0, 0), (10e-6, 0), (10e-6 + trise, v)]
def tx_bursts(base, peak, starts, width=400e-6, edge=1e-6):
    p = [(0, base)]
    for s in starts: p += [(s, base), (s + edge, peak), (s + width, peak), (s + width + edge, base)]
    return p
def step(i0, i1, t, edge=1e-6): return [(0, i0), (t, i0), (t + edge, i1)]

SCEN = {
    "nominal": dict(NOM, desc="5.00 V bench hot-plugged, typical loads, two Wi-Fi TX bursts",
        vbench=plug(5.0), vsrc_desc="5.00 V, 30 mOhm + 1 uH leads",
        mcu=step(0.0, 0.16, 4.6e-3, 20e-6), mcu_desc="0 until 4.6 ms (held in reset), then 160 mA (H743 400 MHz all periph. typ)",
        esp=tx_bursts(0.082, 0.35, [5.0e-3, 5.7e-3]), esp_desc="RX 82 mA, TX 802.11b 20.5 dBm 350 mA peak bursts",
        misc=0.03, tstop=6.4e-3),
    "worst": dict(WORST, desc="4.75 V bench, hot MCU (85 C max), high-R fuse, worst UVLO/ilim, TX bursts",
        vbench=plug(4.75), vsrc_desc="4.75 V, 100 mOhm + 1.5 uH leads",
        mcu=step(0.0, 0.40, 4.6e-3, 20e-6), mcu_desc="0 until 4.6 ms, then 400 mA (H743 max @ TJ 85 C)",
        esp=tx_bursts(0.084, 0.35, [5.0e-3, 5.7e-3]), esp_desc="RX 84 mA, TX 350 mA bursts",
        misc=0.04, tstop=6.4e-3),
    "brownout": dict(NOM, desc="bench ramps 5.0 V -> 3.0 V after start-up (typical loads) to find dropout and UVLO",
        vbench=plug(5.0) + [(5.0e-3, 5.0), (10.0e-3, 3.0)], vsrc_desc="5.0 V, then ramp to 3.0 V from 5 to 10 ms",
        mcu=step(0.0, 0.16, 4.6e-3, 20e-6), mcu_desc="160 mA after 4.6 ms",
        esp=[(0, 0.082)], esp_desc="RX 82 mA",
        misc=0.03, tstop=10.0e-3),
    "hotplug": dict(NOM, rsrc="20m", lcable="2u", desc="5.5 V supply hot-plugged with 2 uH leads (input inrush / ringing)",
        vbench=plug(5.5, 0.2e-6), vsrc_desc="5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads",
        mcu=[(0, 0.0)], mcu_desc="0 (start-up)", esp=[(0, 0.0)], esp_desc="0 (start-up)",
        misc=0.03, tstop=0.3e-3),
}

# ------------------------------------------------------------------ input damping options (proposed parts)
DAMP = {
    "none": ("Rev B as drawn (C12 10 uF MLCC only)", "* no damping network"),
    "rc22": ("RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603",
             "C_dmp vin_5v dmp1 14u\nR_dmp dmp1 gnd_j5 0.47"),
    "el47": ("47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH)",
             "C_dmp vin_5v dmp1 47u\nR_dmp dmp1 dmp2 0.4\nL_dmp dmp2 gnd_j5 5n"),
    "poly100": ("100 uF 16 V polymer on VIN_5V (ESR ~30 mOhm)",
                "C_dmp vin_5v dmp1 100u\nR_dmp dmp1 dmp2 30m\nL_dmp dmp2 gnd_j5 3n"),
    "tvs": ("SMAJ5.0A-class TVS on VIN_5V (no extra capacitance)",
            "D_tvs gnd_j5 vin_5v TVS5V0"),
    "el47_bench": ("47 uF 16 V aluminium electrolytic at J5 on BENCH_5V (before F1/D3)",
                   "C_dmp bench_5v dmp1 47u\nR_dmp dmp1 dmp2 0.4\nL_dmp dmp2 gnd_j5 5n"),
}
HP = {"hp55": dict(vbench=plug(5.5, 0.2e-6), rsrc="20m", lcable="2u", vsrc_desc="5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads"),
      "hp50": dict(vbench=plug(5.0, 1e-6), rsrc="30m", lcable="1u", vsrc_desc="5.0 V step, 1 us edge, 30 mOhm + 1 uH leads")}
for dk, (ddesc, _) in DAMP.items():
    for hk, hv in HP.items():
        SCEN[f"{hk}_{dk}"] = dict(SCEN["hotplug"], **hv, damp=dk, desc=f"hot-plug {hv['vsrc_desc']}; {ddesc}")
for base in ("nominal", "worst", "brownout"):
    for dk in ("rc22", "el47"):
        SCEN[f"{base}_{dk}"] = dict(SCEN[base], damp=dk, desc=SCEN[base]["desc"] + f"; {DAMP[dk][0]}")

def netlist(name):
    s = SCEN[name]
    tpl = Template(open(os.path.join(HERE, "fc01_power_path.cir.tpl"), encoding="utf-8").read())
    txt = tpl.substitute(name=name, vbench_pwl=pwl(s["vbench"]), vsrc_desc=s["vsrc_desc"], rsrc=s["rsrc"], lcable=s["lcable"],
        rfuse=s["rfuse"], c12=s["c12"], c22=s["c22"], c10=s["c10"], ilim=s["ilim"], uvlo_r=s["uvlo_r"], rdcr=s["rdcr"],
        mcu_pwl=pwl(s["mcu"]), mcu_desc=s["mcu_desc"], esp_pwl=pwl(s["esp"]), esp_desc=s["esp_desc"],
        misc_a=s["misc"], misc_ma=round(s["misc"] * 1e3), tstop=f'{s["tstop"]:g}',
        damp=DAMP[s.get("damp", "none")][1])
    lib = open(os.path.join(HERE, "ap63203_behav.lib"), encoding="utf-8").read()
    return txt.replace(".include ap63203_behav.lib", lib)

# ------------------------------------------------------------------ ngspice (shared library) driver
def run_one(name):
    os.makedirs(OUT, exist_ok=True)
    cir = netlist(name)
    open(os.path.join(OUT, name + ".cir"), "w", encoding="utf-8").write(cir)
    os.add_dll_directory(BIN)
    os.environ["PATH"] = BIN + os.pathsep + os.environ.get("PATH", "")  # code models (.cm) resolve their DLLs via PATH
    ng = ctypes.CDLL(os.path.join(BIN, "ngspice.dll"))
    log = []
    SendChar = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    SendStat = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    Exit = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    cb = (SendChar(lambda s, i, u: log.append(s.decode(errors="replace")) or 0),
          SendStat(lambda s, i, u: 0), Exit(lambda *a: 0))
    ng.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    # ngspice's codemodel command splits its argument on spaces and only loads absolute paths reliably,
    # so copy the code models to a folder whose path has no spaces (override with NGSPICE_CM_CACHE).
    import shutil, tempfile
    cache = os.environ.get("NGSPICE_CM_CACHE", os.path.join(tempfile.gettempdir(), "fc01_ngspice_cm"))
    if " " in cache:
        cache = os.path.join(os.environ.get("SystemDrive", "C:") + os.sep, "ProgramData", "fc01_ngspice_cm")
    os.makedirs(cache, exist_ok=True)
    for m in ("digital.cm", "analog.cm"):
        src, dst = os.path.join(CM, m), os.path.join(cache, m)
        if not os.path.exists(dst) or os.path.getmtime(dst) < os.path.getmtime(src): shutil.copy2(src, dst)
        ng.ngSpice_Command(f"codemodel {dst}".replace("\\", "/").encode())
    if any("codemodel" in l and "rror" in l or "too many" in l for l in log):
        raise RuntimeError("code models failed to load:\n" + "".join(log))
    lines = cir.splitlines()
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    t0 = time.time()
    if ng.ngSpice_Circ(arr) != 0: raise RuntimeError("netlist load failed:\n" + "".join(log[-30:]))
    ng.ngSpice_Command(b"run")
    class VI(ctypes.Structure):
        _fields_ = [("n", ctypes.c_char_p), ("t", ctypes.c_int), ("f", ctypes.c_short),
                    ("r", ctypes.POINTER(ctypes.c_double)), ("c", ctypes.c_void_p), ("l", ctypes.c_int)]
    ng.ngGet_Vec_Info.restype = ctypes.POINTER(VI)
    def vec(n):
        p = ng.ngGet_Vec_Info(n.encode())
        if not p or not p.contents.r: return None
        return np.ctypeslib.as_array(p.contents.r, shape=(p.contents.l,)).copy()
    names = {"t": "time", "src": "src", "bench": "bench_5v", "fused": "fused_5v", "shunt_hi": "shunt_hi", "r10a": "r10a",
             "r10b": "r10b", "vin": "vin_5v", "v33": "vdd_3v3", "mcu": "mcu_3v3", "esp": "esp_3v3", "sw": "sw",
             "il": "v_il#branch", "ibench": "v_bench#branch", "pmcu": "pmcu", "pesp": "pesp",
             "comp": "x_u3.comp", "vref": "x_u3.vref", "ok": "x_u3.ok"}
    d = {k: vec(v) for k, v in names.items()}
    missing = [k for k, v in d.items() if v is None]
    errs = [l for l in log if "rror" in l or "abort" in l.lower() or "singular" in l.lower()]
    if d["t"] is None or d["t"][-1] < SCEN[name]["tstop"] * 0.999:
        raise RuntimeError(f"{name}: run incomplete. missing={missing}\n" + "".join(log[-40:]))
    d = {k: v for k, v in d.items() if v is not None}
    d["ibench"] = -d["ibench"]  # current delivered by the bench source
    np.savez_compressed(os.path.join(OUT, name + ".npz"), **d)
    print(f"{name}: {len(d['t'])} points, {time.time() - t0:.0f} s, missing={missing}, errors={errs[:3]}")

# ------------------------------------------------------------------ analysis
def is_hp(n): return n == "hotplug" or n.startswith("hp")
def window(d, a, b): m = (d["t"] >= a) & (d["t"] <= b); return {k: v[m] for k, v in d.items()}
def analyse(name, d):
    s = SCEN[name]; t = d["t"]; r = {"scenario": name, "desc": s["desc"]}
    v33 = d["v33"]
    on = np.where(d["ok"] > 0.5)[0]
    r["buck_enable_ms"] = float(t[on[0]] * 1e3) if len(on) else None
    reach = np.where(v33 >= 3.27)[0]
    r["v33_reach_3.27_ms"] = float(t[reach[0]] * 1e3) if len(reach) else None
    r["vin_peak_V"] = float(d["vin"].max())
    r["ibench_peak_A"] = float(d["ibench"].max())
    r["il_peak_A"] = float(d["il"].max())
    if is_hp(name):
        return r
    r["v33_overshoot_V"] = float(v33[t < 4.6e-3].max())
    w = window(d, 4.8e-3, 4.99e-3)   # steady state before the first TX burst
    for k, lab in (("v33", "buck"), ("mcu", "mcu"), ("esp", "esp")):
        r[f"{lab}_3v3_mean_V"] = float(w[k].mean()); r[f"{lab}_3v3_ripple_mVpp"] = float((w[k].max() - w[k].min()) * 1e3)
    r["vin_5v_mean_V"] = float(w["vin"].mean())
    r["ibench_mean_A"] = float(w["ibench"].mean())
    r["d3_drop_V"] = float((w["fused"] - w["shunt_hi"]).mean())
    r["shunt_mV"] = float(((w["r10a"] - w["r10b"])).mean() * 1e3)
    r["il_ripple_mApp"] = float((w["il"].max() - w["il"].min()) * 1e3)
    pin = float((w["src"] * w["ibench"]).mean()); pout = float((w["v33"] * 0).mean())
    if not name.startswith("brownout"):
        b = window(d, 4.99e-3, s["tstop"])
        r["esp_3v3_min_burst_V"] = float(b["esp"].min()); r["mcu_3v3_min_burst_V"] = float(b["mcu"].min())
        r["v33_max_burst_V"] = float(b["v33"].max())
        r["vin_5v_min_burst_V"] = float(b["vin"].min()); r["ibench_burst_A"] = float(b["ibench"].max())
        r["shunt_mV_burst_peak"] = float(((b["r10a"] - b["r10b"])).max() * 1e3)
        # recovery: time after burst-1 rising edge until ESP rail back within 1 % of its pre-burst mean and stays
        tgt = r["esp_3v3_mean_V"]; bb = window(d, 5.0e-3, 5.39e-3)
        bad = np.where(np.abs(bb["esp"] - tgt) > 0.01 * tgt)[0]
        r["recovery_after_TX_edge_us"] = float((bb["t"][bad[-1]] - 5.0e-3) * 1e6) if len(bad) else 0.0
    else:
        # brownout: bench voltage at which 3V3 leaves -3 % and where the converter shuts off
        bo = window(d, 5.0e-3, s["tstop"])
        low = np.where(bo["v33"] < 3.30 * 0.97)[0]
        r["bench_V_at_3v3_minus3pct"] = float(bo["src"][low[0]]) if len(low) else None
        r["vin_5v_at_3v3_minus3pct"] = float(bo["vin"][low[0]]) if len(low) else None
        off = np.where(bo["ok"] < 0.5)[0]
        r["bench_V_at_uvlo_off"] = float(bo["src"][off[0]]) if len(off) else None
        r["vin_5v_at_uvlo_off"] = float(bo["vin"][off[0]]) if len(off) else None
    return r

LIMITS = [  # (key, test, limit, why)
    ("buck_3v3_mean_V", "range", (3.27, 3.33), "AP63203 VOUT spec (CCM)"),
    ("mcu_3v3_min_burst_V", ">=", 3.20, "3V3 -3 % during Wi-Fi TX (design target)"),
    ("esp_3v3_min_burst_V", ">=", 3.00, "ESP32-C3 VDD min 3.0 V"),
    ("v33_overshoot_V", "<=", 3.40, "start-up overshoot (design target)"),
    ("v33_max_burst_V", "<=", 3.40, "load-release overshoot (design target)"),
    ("vin_5v_min_burst_V", ">=", 3.80, "AP63203 recommended VIN min 3.8 V"),
    ("il_peak_A", "<=", 2.5, "below AP63203 HS current limit min 2.5 A"),
    ("ibench_mean_A", "<=", 1.1, "F1 hold current 1.1 A"),
    ("ibench_burst_A", "<=", 1.1, "F1 hold current 1.1 A"),
    ("shunt_mV_burst_peak", "<=", 81.92, "INA226 shunt full scale 81.92 mV"),
    ("vin_peak_V", "<=", 6.3, "C12 rating if 6.3 V part (check BOM)"),
]
def verdicts(r):
    out = []
    for k, op, lim, why in LIMITS:
        if k not in r or r[k] is None: continue
        v = r[k]
        ok = lim[0] <= v <= lim[1] if op == "range" else (v >= lim if op == ">=" else v <= lim)
        out.append((k, v, op, lim, ok, why))
    return out

# ------------------------------------------------------------------ plotting (plain SVG, no matplotlib needed)
def svg_plot(name, d, path):
    W, PH, ML, MR = 1100, 170, 80, 30
    t = d["t"] * 1e3
    panels = [("Bench / VIN_5V (buck input)", [("src", "#888", "bench setpoint"), ("bench", "#7a3fb0", "BENCH_5V"), ("vin", "#2a6fdb", "VIN_5V")], "V"),
              ("Input current from bench", [("ibench", "#c0392b", "I bench")], "A"),
              ("Inductor current I(L1)", [("il", "#e0662b", "I(L1)")], "A"),
              ("VDD_3V3 rails", [("v33", "#1e8449", "at buck"), ("mcu", "#2a6fdb", "MCU"), ("esp", "#e0662b", "ESP32-C3")], "V"),
              ("Load profile", [("pmcu", "#2a6fdb", "MCU A"), ("pesp", "#e0662b", "ESP A")], "A")]
    if not is_hp(name) and not name.startswith("brownout"):
        panels.insert(4, ("VDD_3V3 zoom: TX burst 1 (4.9 - 5.5 ms)", [("v33", "#1e8449", "at buck"), ("mcu", "#2a6fdb", "MCU"), ("esp", "#e0662b", "ESP32-C3")], "V", (4.9, 5.5)))
    H = 50 + len(panels) * (PH + 60)
    g = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="Segoe UI, Arial" font-size="11">',
         '<rect width="100%" height="100%" fill="white"/>',
         f'<text x="{ML}" y="26" font-size="17" font-weight="700">FC-01 Rev B power path - {name}: {SCEN[name]["desc"]}</text>']
    for pi, p in enumerate(panels):
        title, series, unit = p[:3]; xr = p[3] if len(p) > 3 else (t[0], t[-1])
        y0 = 60 + pi * (PH + 60); x0, x1 = ML, W - MR
        m = (t >= xr[0]) & (t <= xr[1]); tt = t[m]
        ys = [(d[k][m], c, l) for k, c, l in series if k in d]
        lo = min(y.min() for y, _, _ in ys); hi = max(y.max() for y, _, _ in ys); pad = (hi - lo) * 0.06 or 0.01
        lo -= pad; hi += pad
        X = lambda v: x0 + (v - xr[0]) / (xr[1] - xr[0]) * (x1 - x0); Y = lambda v: y0 + PH - (v - lo) / (hi - lo) * PH
        g.append(f'<text x="{x0}" y="{y0 - 8}" font-size="13" font-weight="600">{title}</text>')
        g.append(f'<rect x="{x0}" y="{y0}" width="{x1 - x0}" height="{PH}" fill="#fafafa" stroke="#aaa"/>')
        for k in range(6):
            v = lo + (hi - lo) * k / 5; yy = Y(v); tv = xr[0] + (xr[1] - xr[0]) * k / 5
            g.append(f'<line x1="{x0}" x2="{x1}" y1="{yy:.1f}" y2="{yy:.1f}" stroke="#e5e5e5"/><text x="{x0 - 5}" y="{yy + 4:.1f}" text-anchor="end">{v:.4g}</text>')
            g.append(f'<text x="{X(tv):.1f}" y="{y0 + PH + 14}" text-anchor="middle">{tv:.4g} ms</text>')
        g.append(f'<text x="18" y="{y0 + PH / 2}" transform="rotate(-90 18 {y0 + PH / 2})" text-anchor="middle">{unit}</text>')
        for i, (y, c, l) in enumerate(ys):
            # min/max decimation into ~2000 columns keeps ripple envelopes visible
            nb = 2000; idx = np.linspace(0, len(tt), nb + 1).astype(int); pts = []
            for a, b in zip(idx[:-1], idx[1:]):
                if b <= a: continue
                seg = y[a:b]; xa = X(tt[a])
                pts += [f"{xa:.1f},{Y(seg.min()):.2f}", f"{xa:.1f},{Y(seg.max()):.2f}"]
            g.append(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{c}" stroke-width="1.1"/>')
            g.append(f'<text x="{x1 - 8}" y="{y0 + 16 + 14 * i}" text-anchor="end" fill="{c}" font-weight="600">{l}</text>')
    g.append("</svg>")
    open(path, "w", encoding="utf-8").write("\n".join(g))

def report(results):
    L = ["# FC-01 Rev B power-path simulation results", "",
         "Engine: KiCad 10 ngspice (ngspice.dll + XSPICE digital.cm), driven by `run_power_sim.py`.",
         "Model: `ap63203_behav.lib` is a behavioural model built from the AP63203 datasheet, not a vendor model. See the assumptions in its header.", ""]
    byname = {r["scenario"]: r for r in results}
    if any(n.startswith("hp") for n in byname):
        L += ["## Input damping comparison (hot-plug)", "",
              "| option | VIN_5V peak, 5.5 V / 2 uH | VIN_5V peak, 5.0 V / 1 uH | bench inrush peak, 5.5 V / 5.0 V |", "|---|---|---|---|"]
        for dk, (ddesc, _) in DAMP.items():
            a, b = byname.get(f"hp55_{dk}"), byname.get(f"hp50_{dk}")
            if a and b:
                L.append(f"| `{dk}`: {ddesc} | {a['vin_peak_V']:.2f} V | {b['vin_peak_V']:.2f} V | {a['ibench_peak_A']:.1f} A / {b['ibench_peak_A']:.1f} A |")
        L.append("")
    keys = ["buck_3v3_mean_V", "buck_3v3_ripple_mVpp", "mcu_3v3_min_burst_V", "esp_3v3_min_burst_V", "vin_5v_min_burst_V",
            "vin_peak_V", "ibench_peak_A", "bench_V_at_3v3_minus3pct", "bench_V_at_uvlo_off"]
    rows = [n for n in byname if not n.startswith("hp") and n != "hotplug"]
    if len(rows) > 1:
        L += ["## Regulation with and without damping", "", "| scenario | " + " | ".join(keys) + " |", "|---" * (len(keys) + 1) + "|"]
        for n in rows:
            L.append(f"| {n} | " + " | ".join(f"{byname[n][k]:.4g}" if isinstance(byname[n].get(k), float) else "-" for k in keys) + " |")
        L.append("")
    for r in results:
        L += [f"## {r['scenario']}: {r['desc']}", "", "| quantity | value |", "|---|---|"]
        for k, v in r.items():
            if k in ("scenario", "desc"): continue
            L.append(f"| {k} | {v:.4g} |" if isinstance(v, float) else f"| {k} | {v} |")
        vs = verdicts(r)
        if vs:
            L += ["", "| check | value | limit | result | basis |", "|---|---|---|---|---|"]
            for k, v, op, lim, ok, why in vs:
                ls = f"{lim[0]}..{lim[1]}" if op == "range" else f"{op} {lim}"
                L.append(f"| {k} | {v:.4g} | {ls} | {'PASS' if ok else '**FAIL**'} | {why} |")
        L += ["", f"![{r['scenario']}]({r['scenario']}.svg)", ""]
    open(os.path.join(OUT, "results.md"), "w", encoding="utf-8").write("\n".join(L))

if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--one":
        run_one(args[1]); sys.exit(0)
    if args and args[0] == "--report":  # rebuild results.md / plots from every saved run
        names = [n for n in (args[1:] or list(SCEN)) if os.path.exists(os.path.join(OUT, n + ".npz"))]
    else:
        names = args or list(SCEN)
        procs = {n: subprocess.Popen([sys.executable, "-I", os.path.abspath(__file__), "--one", n]) for n in names}
        failed = [n for n, p in procs.items() if p.wait() != 0]
        if failed: print("FAILED:", failed)
        names = [n for n in names if n not in failed]
    results = []
    for n in names:
        d = dict(np.load(os.path.join(OUT, n + ".npz")))
        r = analyse(n, d); results.append(r)
        svg_plot(n, d, os.path.join(OUT, n + ".svg"))
        print(json.dumps(r, indent=1))
        for k, v, op, lim, ok, why in verdicts(r): print(f"  {'PASS' if ok else 'FAIL'}  {k} = {v:.4g}  ({why})")
    report(results)
    json.dump(results, open(os.path.join(OUT, "results.json"), "w"), indent=1)
