"""Run fc01_power_path.kicad_sch the way KiCad's Simulator does, without the GUI:
kicad-cli exports the simulator netlist from the schematic, then KiCad's own ngspice.dll (with XSPICE code models) runs it.
Results are checked with the same analysis/limits as ../run_power_sim.py ("nominal" scenario) and plotted to ../out/kicad_sch_nominal.svg.
  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" run_kicad_sch.py"""
import os, sys, subprocess, json, ctypes, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); PP = os.path.dirname(HERE)
sys.path.insert(0, PP)
import run_power_sim as rps   # reuse engine paths, analysis, limits and plotting

def main():
    sch = os.path.join(HERE, "fc01_power_path.kicad_sch"); cir = os.path.join(HERE, "fc01_power_path.cir")
    subprocess.run([os.path.join(rps.BIN, "kicad-cli.exe"), "sch", "export", "netlist", "--format", "spice", "-o", cir, sch], check=True)
    lines = open(cir, encoding="utf-8").read().splitlines()
    os.add_dll_directory(rps.BIN); os.environ["PATH"] = rps.BIN + os.pathsep + os.environ["PATH"]
    ng = ctypes.CDLL(os.path.join(rps.BIN, "ngspice.dll")); log = []
    F = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)
    E = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_int, ctypes.c_bool, ctypes.c_bool, ctypes.c_int, ctypes.c_void_p)
    cb = (F(lambda s, i, u: log.append(s.decode(errors="replace")) or 0), F(lambda s, i, u: 0), E(lambda *a: 0))
    ng.ngSpice_Init(cb[0], cb[1], cb[2], None, None, None, None)
    import shutil, tempfile
    cache = os.path.join(tempfile.gettempdir(), "fc01_ngspice_cm")
    if " " in cache: cache = os.path.join(os.environ.get("SystemDrive", "C:") + os.sep, "ProgramData", "fc01_ngspice_cm")
    os.makedirs(cache, exist_ok=True)
    for m in ("digital.cm", "analog.cm"):
        dst = os.path.join(cache, m)
        if not os.path.exists(dst): shutil.copyfile(os.path.join(rps.CM, m), dst)
        ng.ngSpice_Command(f"codemodel {dst}".replace("\\", "/").encode())
    arr = (ctypes.c_char_p * (len(lines) + 1))(*[l.encode() for l in lines], None)
    t0 = time.time()
    if ng.ngSpice_Circ(arr) != 0: raise SystemExit("load failed:\n" + "".join(log[-30:]))
    ng.ngSpice_Command(b"run")
    class VI(ctypes.Structure):
        _fields_ = [("n", ctypes.c_char_p), ("t", ctypes.c_int), ("f", ctypes.c_short), ("r", ctypes.POINTER(ctypes.c_double)),
                    ("c", ctypes.c_void_p), ("l", ctypes.c_int)]
    ng.ngGet_Vec_Info.restype = ctypes.POINTER(VI)
    def vec(n):
        p = ng.ngGet_Vec_Info(n.encode())
        return None if not p or not p.contents.r else np.ctypeslib.as_array(p.contents.r, shape=(p.contents.l,)).copy()
    names = {"t": "time", "src": "src", "bench": "bench_5v", "fused": "fused_5v", "shunt_hi": "shunt_hi", "r10a": "r10_1", "r10b": "r10_2",
             "vin": "vin_5v", "v33": "vdd_3v3", "mcu": "mcu_3v3", "esp": "esp_3v3", "sw": "sw", "il": "l2#branch", "ibench": "v1#branch",
             "pmcu": "pmcu", "pesp": "pesp", "comp": "xu3.comp", "vref": "xu3.vref", "ok": "xu3.ok"}
    d = {k: vec(v) for k, v in names.items()}
    miss = [k for k, v in d.items() if v is None]
    errs = [l for l in log if "rror" in l or "abort" in l.lower()]
    if d["t"] is None or d["t"][-1] < 6.39e-3: raise SystemExit(f"incomplete run, missing={miss}\n" + "".join(log[-30:]))
    d = {k: v for k, v in d.items() if v is not None}; d["ibench"] = -d["ibench"]
    print(f"KiCad schematic run: {len(d['t'])} points, {time.time() - t0:.0f} s, missing={miss}, errors={errs[:3]}")
    np.savez_compressed(os.path.join(rps.OUT, "kicad_sch_nominal.npz"), **d)
    r = rps.analyse("nominal", d)
    rps.SCEN["kicad_sch_nominal"] = dict(rps.SCEN["nominal"], desc="KiCad schematic (fc01_power_path.kicad_sch), nominal + snubber")
    rps.svg_plot("kicad_sch_nominal", d, os.path.join(rps.OUT, "kicad_sch_nominal.svg"))
    ref_path = os.path.join(rps.OUT, "results.json")
    ref = {x["scenario"]: x for x in json.load(open(ref_path))} if os.path.exists(ref_path) else {}
    base = ref.get("nominal_rc22", {})
    print(f"\n{'quantity':30} {'KiCad schematic':>16} {'netlist run':>12}")
    for k in ("buck_3v3_mean_V", "buck_3v3_ripple_mVpp", "mcu_3v3_min_burst_V", "esp_3v3_min_burst_V", "v33_overshoot_V",
              "v33_reach_3.27_ms", "vin_peak_V", "vin_5v_min_burst_V", "ibench_peak_A", "ibench_burst_A", "shunt_mV_burst_peak", "il_peak_A"):
        a, b = r.get(k), base.get(k)
        print(f"{k:30} {a:16.4g} {b:12.4g}" if isinstance(b, float) else f"{k:30} {a:16.4g} {'-':>12}")
    print()
    for k, v, op, lim, ok, why in rps.verdicts(r): print(f"  {'PASS' if ok else 'FAIL'}  {k} = {v:.4g}  ({why})")
    json.dump(r, open(os.path.join(rps.OUT, "kicad_sch_nominal.json"), "w"), indent=1)

if __name__ == "__main__":
    main()
