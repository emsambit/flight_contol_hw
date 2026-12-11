"""Partial results for heli cases that abort ("Timestep too small") - WP08 wave 4, Claude subagent. SIMULATION ONLY.
For each case whose full 45 ms run is incomplete, read the abort time from out/<case>.stdout and re-run the same deck up to
20 us before it. Then report the SERVO_V (J17) excursion and the D6 current up to that point. Such a result is a lower
bound on the excursion: the run did not converge past the abort.
    FC01_RUN_ROOT=<run root> python.exe -I -B missing_partial.py   ->  <run root>/out/missing_partial.json"""
import json, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np
import revd_sim as rs

res = {}
for name, c in rs.heli_cases().items():
    if (rs.OUT / f"{name}.npz").exists(): continue
    so = rs.OUT / f"{name}.stdout"
    m = re.search(r"Timestep too small; time = ([0-9.eE+-]+)", so.read_text(errors="replace")) if so.exists() else None
    if not m: continue
    tab = float(m.group(1)); tend = tab - 20e-6
    deck, _, _, p, hs = rs.heli_build(c)
    deck = re.sub(r"^\.tran .*$", f".tran 0.5u {tend:.6g} 0 100n", deck, flags=re.M)
    rs.ngspice_run(f"{name}_partial", deck, tend, 2e-6)
    d = np.load(rs.OUT / f"{name}_partial.npz"); t = d["t"]; v = d["j17_1"] - d["gj17"]
    over = np.nonzero(v > 8.4)[0]
    res[name] = dict(abort_s=tab, simulated_to_s=tend, j17_max_V=float(v.max()), j17_min_after_6ms_V=float(v[t >= 6e-3].min()),
                     first_over_8V4_s=float(t[over[0]]) if len(over) else None,
                     d6_ipk_A=float(d["vi_d6#branch"].max()) if "vi_d6#branch" in d else None)
    print(name, res[name], flush=True)
(rs.OUT / "missing_partial.json").write_text(json.dumps(res, indent=1))
