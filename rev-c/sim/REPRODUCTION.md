# Reproduction of the published simulation results (WP08 / FIX-009 tasks 1–2)

Fixer: Claude subagent (wave-0 reassignment); partial prior work by Codex. Date 2026-12-08.
Design repo: worktree `fc01-work/WP08-sim`, branch `fix/WP08-sim`, base commit `35d6a54` (sources uncommitted at the time of the runs).
Tools: KiCad 10.0.8 `kicad-cli.exe`, ngspice-46 shared library from KiCad 10.0.8, KiCad Python 3.11.5 + numpy 2.4.6. Machine: 16 logical CPUs, 60 GB RAM.

**These are simulation results, not physical evidence (GOV-008).** They show that the archived numbers come out of the
archived models. They do not show that the models are right.

## 1. Runs

All runs used `run_repro.ps1`. Each wrote `run.json` (commands, exit codes, runtimes, SHA-256) next to its outputs under
`rev-c/sim/out_repro/<tag>/` (git-ignored, not committed). Several runs shared the CPU, so runtimes are wall-clock under load.

| Tag | Command | Exit | Runtime | Key result SHA-256 |
|---|---|---|---|---|
| `power_fab` | `run_repro.ps1 -Case power` | 0 | 2922 s (servo_2s alone 2910 s; hotplug_2s 328 s, hotplug_2s_1uH 363 s, coldstart_1s_min 536 s, servo_1s 913 s) | `out_fab/results.md` `71e01e74b14fc1657d9d8160819c9a6789cfae659fb5769dcba7710665bbfc73` |
| `heli_r3_20k` | `run_repro.ps1 -Case heli -R3 20k` | 0 | sim 228.7 s + analyse 10.8 s | `out_heli/checks_all.json` `a952acdb7849eabf3761e72d23d22402242c7268b89c2da0a683bd7a39c53778` |
| `heli_r3_41.2k` | `run_repro.ps1 -Case heli -R3 41.2k` | 0 | sim 224.8 s + analyse 11.2 s | `out_heli/checks_all.json` `eb6285d1cd29d9c74793b0314976771db1729f1518d1c68a90800721a97149df` |
| `heli_r3_41.2k_cu35d6a54` | `run_repro.ps1 -Case heli -R3 41.2k -Copper out_repro/copper_35d6a54/copper_fab_35d6a54.json -Tag heli_r3_41.2k_cu35d6a54` | 0 | sim 160.5 s + analyse 10.6 s | `out_heli/checks_all.json` `2915c7f79791509566d1f6ed269cb687032a36bf1f258165432dee55ffde1272` |
| `power_fab_cu35d6a54` | `run_repro.ps1 -Case power -Copper out_repro/copper_35d6a54/copper_fab_35d6a54.json -Tag power_fab_cu35d6a54` | 0 | 2314 s (servo_2s 2303 s) | `out_fab/results.md` `942b5e9844cc9c9b8cd7d42e0a3837eaae647b8909ca7ac4d1a3d7b0275086f2` |
| `copper_35d6a54` | `python.exe -I -B rev-c/sim/extract_copper.py --fab rev-c/kicad/FC01-RevC.kicad_pcb rev-c/design.json rev-c/sim/out_repro/copper_35d6a54/copper_fab_35d6a54.json` | 0 | 13 s | output `18c825011646fa5c9a97eb314ba210fa90f80cf40bfbf2f776e73fc15891ff8b`; board `fdc5a4243348b232d3b707e82bf3c6e5d9b46c197820f23baf4c308df2456998`; design.json `a109c775bc81746bf58ea674701aa14aa4a53e2f986466ce892225ab0e28145d` |

Comparison command: `python.exe -I -B rev-c/sim/compare_repro.py power|heli <new> <published> [--diff]`.
Tolerance: |Δ| ≤ max(0.5 % of the published value, one unit in the last published digit).

## 2. Power path (`rev-c/review/power-sim-results.md`, 5 scenarios)

**Reproduced exactly.** The regenerated `results.md` is byte-identical to the published `rev-c/review/power-sim-results.md`
(both SHA-256 `71e01e74…bbfc73`). `compare_repro.py power`: 71/71 published values within tolerance, max |Δ| 0.0005 V.
Both published FAILs come out again: coldstart_1s_min U10 VIN min **2.498 V** (2.4984) and servo_1s **2.375 V** (2.3747),
both under the TPS63061 2.5 V minimum.

The five regenerated scenario schematics match the owner's archived `kicad_fab/*.kicad_sch` line for line, except the
`Sim.Library` path (`../models/…` → absolute path into `rev-c/sim/models/`).

R3 does not appear in the power-path model, so the 41.2 kΩ change does not affect these five scenarios.

## 3. Heli system (`rev-c/review/heli-sim/`, 7 scenarios, R3 = 20 kΩ as archived)

`compare_repro.py heli out_repro/heli_r3_20k/out_heli/checks_all.json rev-c/review/heli-sim/checks_all.json`:
**514/518** published check values within tolerance (490 bit-identical). Pass/fail counts are identical in all 7 scenarios
(flight_2s 6 FAIL, j3 4, cap 2, lightservo 4, fixed 0, low_fixed 3, low 9; 74 checks each).
The servo-rail FAILs come out again: SERVO_V at J17 max 13.6125 V in flight_2s, against the 8.4 V servo rating.

The 4 values outside tolerance are all the informational check `U1.39 M1 edge current peak (info)` (limit 100 mA, always PASS):

| Scenario | Published (mA) | Reproduced (mA) |
|---|---|---|
| flight_2s | 16.554 | 35.2368 |
| flight_2s_cap | 34.4807 | 12.9386 |
| flight_2s_lightservo | 16.858 | 17.774 |
| flight_2s_low | 35.7159 | 34.8523 |

Analysis: these are exactly the four scenarios whose archived `.cir` has the same lines as the regenerated one but in a
different order (sorted-line diff = 0 lines; kicad-cli emitted the inline `.model` cards in another order). In the three
scenarios whose `.cir` is identical in order (j3, fixed, low_fixed), this value is bit-identical too. The quantity is the
peak of a step-edge charging current. The script itself calls it a model artefact ("model edge is a step, real edge is
ns-fast"), and it depends on the solver's time-step history. It ranges 13–37 mA between scenarios that are otherwise the
same. Treat it as not reproducible and with no engineering meaning. No limit check depends on it.

The regenerated heli scenario schematics match the owner's archived `kicad_heli/*.kicad_sch` except the `Sim.Library` path
and one description text on R252 ("ESC_TLM trace" vs "ESC_TLM trace (+ harness series R in *_fixed)"). The value (0.001 Ω)
is the same.

`u1_pins.csv` differs from the archived file by design: the abs-max columns are now filled from `task-k/limits_u1.csv`
(they were empty in the archive, see README). The numeric checks are unchanged.

## 4. R3 = 41.2 kΩ (value at 35d6a54: `rev-c/FC01-RevC-bom.csv` line 45 "41.2 k 1%", `RC0402FR-0741K2L`)

The netlist has `R3 VBAT U1_15 41.2k` (archived and 20k runs: `20k`). No check changes pass/fail. FAIL counts are identical in all 7 scenarios.
Only the VBAT_SENSE node moves:

| Scenario | PC0 max 20k → 41.2k (V) | PC0 min 20k → 41.2k (V) | ADC error 20k → 41.2k (V, limit < 0.15) |
|---|---|---|---|
| flight_2s | 2.5042 → 1.4672 | 1.9744 → 1.1675 | 0.0021 → 0.0019 |
| flight_2s_j3 | 2.5122 → 1.4719 | 2.0147 → 1.1905 | 0.0020 → 0.0018 |
| flight_2s_cap | 2.5042 → 1.4672 | 1.9751 → 1.1677 | 0.0021 → 0.0019 |
| flight_2s_lightservo | 2.5397 → 1.4759 | 2.0199 → 1.1841 | 0.0021 → 0.0019 |
| flight_2s_fixed | 2.5042 → 1.4672 | 1.9751 → 1.1677 | 0.0021 → 0.0019 |
| flight_2s_low_fixed | 2.2298 → 1.3064 | 1.4818 → 0.8837 | 0.0024 → 0.0022 |
| flight_2s_low | 2.2298 → 1.3064 | 1.5338 → 0.8995 | 0.0028 → 0.0025 |

The analyser now scales by (R3+R4)/R4 = 5.12 instead of 3 and filters with τ = R3‖R4·C2 = 0.80 ms instead of 0.67 ms. The
largest other change is 0.0015 A (FC input current peak through Q1, flight_2s_cap: 3.6197 → 3.6212 A, limit 4 A). All other
values change by at most 0.0012 (solver noise), apart from the informational edge-current peak (§3).
Not simulated: a D1 clamp event at the VBAT node. The gen_revc.py comment claims 15.4 V → 3.06 V at PC0. This is a hand
calculation, not part of these scenarios.

## 5. Copper from the 35d6a54 board (supplementary)

`extract_copper.py --fab` on `rev-c/kicad/FC01-RevC.kicad_pcb` at 35d6a54, compared with the archived `copper_fab.json`
(which records no source commit):

| Net / pair | archived (mΩ) | 35d6a54 (mΩ) |
|---|---|---|
| VBAT_IN J3.1→J2.1 | 20.518 | 11.917 |
| VBAT_IN J3.1→Q1.3 | 19.691 | 19.821 |
| SERVO_V J17.1→J11.2 | 3.306 | 3.267 |
| SERVO_V J17.1→J12.2 / J13.2 / J14.2 | 0.691 | 0.627 |
| all other 11 pairs (+3V3, +5V, +5V_PORTS, BB_L1/2, REG3V3_IN, VBAT) | identical | identical |

So the archived extraction came from an earlier board than 35d6a54 (consistent with V2-05-03); the 35d6a54 layout fixes
shortened the J3–J2 VBAT_IN path. Heli R3 = 41.2 kΩ with this copper (`heli_r3_41.2k_cu35d6a54`): FAIL counts identical in
all 7 scenarios, and no check moves by more than max(0.5 %, 0.002) against `heli_r3_41.2k`.
Power path with this copper (`power_fab_cu35d6a54`): same PASS/FAIL in all 5 scenarios. U10 VIN min is 2.4990 V in
coldstart_1s_min (was 2.4984) and 2.3752 V in servo_1s (was 2.3747), so both stay FAIL against the 2.5 V minimum.
66/71 published values are within tolerance. The 5 outside are ibat_peak_A (coldstart 1.401 → 1.390 A, servo_1s
1.759 → 1.776 A, servo_2s 0.986 → 0.994 A) and the servo_1s VBAT_IN I²R (0.061 → 0.0625 W, limit 0.5 W). The peak
battery current is sampled on a switching waveform, so it shifts by ~1 % with a 0.13 mΩ change in the J3→Q1 resistance.

Extraction assumptions are unchanged and still unvalidated: JLC stackup with 15.2 µm inner copper, tracks and vias only,
pours not credited. D-11 (stackup) is decided as the supplier's named stack, so WP06/WP09 must confirm the copper
thicknesses before these values count for the corrected board.

## 6. Bench tests that must confirm these results (to WP10)

| Simulated result | Bench confirmation needed |
|---|---|
| U10 VIN min 2.498 V at 2.8 V/100 mΩ cold start; 2.375 V in servo_1s | Cold start from a programmable supply with series R at the approved minimum VIN. Scope U10 VIN, +5V, +3V3, NRST |
| Hot-plug peaks (U10 VIN 8.78/8.85 V, Q1 VGS −8.38/−8.44 V, +5V 5.175 V) | 2S hot-plug with 0.3 µH and ~1 µH leads. Scope VIN_J3, VBAT, Q1 gate, +5V |
| SERVO_V 13.6 V overshoot (flight_2s), 2 FAIL with 1000 µF | Servo brake/regen on the bench BEC with and without the 1000 µF. Scope J17 |
| ESC telemetry −0.32 V at U1.37 | Telemetry low level at U1.37 with the real ESC and harness |
| VBAT_SENSE scaling with R3 = 41.2 kΩ | DC check of PC0 at 6.0/7.6/8.4 V; firmware scale 5.12 |
| Copper resistances | 4-wire measurement on a bare board of J3→Q1 and J3→J2 VBAT_IN |
