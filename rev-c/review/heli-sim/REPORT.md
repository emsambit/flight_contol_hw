# FC01 Rev C: helicopter system simulation, final test report

Board: `rev-c-fab` @ f2bf28b (fab copper extracted, `FC01_FAB=1`).
Testers: Claude (simulation and analysis) and Codex Task K (independent limits and hand calculations, `codex-junior/K_system_sim/`).
Tools: KiCad 10 schematic → SPICE netlist → ngspice 45 (transient, 0.5 µs output grid, 100 ns max step).

**Verdict: no mandatory board change before fabrication.** Every remaining FAIL comes from the installation: the BEC, the servo bus capacitance, the pack and the wiring. None comes from the FC circuit. These issues are listed in §5 with what to do about each.

## 1. What was attached

| Item | Model | Source of values |
|---|---|---|
| Battery | 2S Li-Po, 7.6 V / 30 mΩ (low case 6.8 V / 45 mΩ), 0.5 ms connect ramp | Typical 2S 1300–1800 mAh pack |
| Pack lead / distribution | 1.5 mΩ + 20 nH to star; separate + and − branches to each load | XT30 + 14 AWG |
| Main ESC | Switching load at 24 kHz: I_in = I_motor/duty × PWM; 470 µF/30 mΩ + 10 µF input caps; own ground node | Hobbywing-class 40 A ESC |
| Main motor current profile | 0.2 A idle → 10 A spool-up → **35 A punch** → −8 A regen (chop) → 30 A bailout → 12 A hover | Compressed flight, see §2 |
| Tail motor ESC | 2.5 A → yaw steps 6↔4 A → −1.5 A brake → 5 A; 100 µF input cap | Small tail ESC |
| BEC | 6.0 V buck, 10 A limit, η 0.85, 0.3 V dropout, UVLO 5 V, 100 µF/25 mΩ output | Generic 6 V/10 A BEC |
| 3 servos (J11–J13) | 15 mA idle; moves 1.2 A; collective 2.2 A; **brake −1.2 A × 0.5 ms** (regen); S2 stall 3 A; jitter ±1.5 A | Worst-case HV micro servo; Codex light case 0.65 A / −0.25 A |
| ESC signal inputs | 47 kΩ ‖ 30 pF, referenced to the ESC's *own* ground | Typical ESC input |
| ESC telemetry | 57.6 kbaud bursts into U1.37 from the ESC's ground | KISS/BLHeli telemetry |
| ESC current sensor | 60 mV/A into J2.3 → R5/R6/D9/U12/R7/C3 → U1.16 | |
| RPM sensor | 1 kHz square into J18 → D11/R40/D12/C59 → U1.23 | |
| FC itself | Full schematic power path: Q1, D7, D1, D8, D10, U10 TPS63061 (averaged), U3 AP63203 (averaged), all decoupling. MCU 420 mA, peripherals 250 mA | |
| Harness | J2 wires 41 mΩ/100 nH each, servo leads 30 mΩ/150 nH, BEC lead 13 mΩ, RPM lead 61 mΩ, J3 lead 6 mΩ | 28 AWG JST SH, 26 AWG servo |
| Board ground | Each connector's GND pin is its own node, 1.5 mΩ of plane to the centre | Extracted copper |

The full load list with references is in `codex-junior/K_system_sim/loads.md`.

## 2. Flight timeline (45 ms compressed)

Real flight phases are compressed into ms so that one run still resolves the 24 kHz ESC ripple. `*/timeline.csv` lists every event.

| ms | Event |
|---|---|
| 0–0.5 | Battery connected (ramp) |
| 1–1.5 | FC boots; BEC soft start; ESCs armed at 1.5 ms |
| 8–12 | Main spool-up to 10 A |
| 16–21 | **Punch: 35 A main, collective 2.2 A per servo** |
| 17–17.5 | Collective stop: all 3 servos brake (regen into SERVO_V) |
| 21.3–22.8 | Chop: main −8 A regen |
| 27.5–31 | Bailout: 30 A |
| 33–37 | S2 stalled 3 A |
| 38–42 | Servo jitter ±1.5 A |
| 42–45 | Hover 12 A |

## 3. Scenarios

| Scenario | Difference from baseline | Checks | FAIL |
|---|---|---:|---:|
| `flight_2s` | Baseline: 7.6 V/30 mΩ pack, FC powered from **J2 only** | 74 | 6 |
| `flight_2s_j3` | Battery lead also wired to J3 (dual feed) | 74 | 4 |
| `flight_2s_cap` | Baseline + **1000 µF/16 V low-ESR across J17** | 74 | **2** |
| `flight_2s_lightservo` | Baseline with Codex's lighter servo model | 74 | 4 |
| `flight_2s_low` | Tired pack: 6.8 V / 45 mΩ | 74 | 9 |
| `flight_2s_fixed` | Baseline + all fixes: 1000 µF across J17, R34 4.7 kΩ, 1 kΩ in the J2.4 telemetry wire | 74 | **0** |
| `flight_2s_low_fixed` | Tired pack + all fixes + wide-input BEC (UVLO 3.5 V) | 74 | 3 |

## 4. Results

### 4.1 FC rails: all PASS in every scenario

| Rail | flight_2s | j3 | cap | low | Limit |
|---|---|---|---|---|---|
| +3V3 at MCU | 3.281 V | 3.281 | 3.281 | 3.281 | 3.0–3.6 |
| +5V | 5.00 V | 5.00 | 5.00 | 5.00 | 4.5–5.5 |
| +5V_PORTS min | 4.96 V | 4.96 | 4.96 | 4.96 | > 4.5 |
| U10 VIN | 5.68–8.14 V | | | ≥ 4.6 | 2.5–12 |
| U3 VIN min | 4.60 V | | | | > 3.8 |
| Q1 average loss | 0.028 W | | | | < 0.5 |
| FC input peak through Q1 | 3.6 A (ESC ripple) | | | | < 4 A |

The FC keeps regulation even in `flight_2s_low`, where the pack sags to 4.7 V at the distribution point.

### 4.2 Signals at the receivers (PWM measured in the ESC's/servo's own ground)

| Output | High min | Low max | Settled pin current | Pin min |
|---|---|---|---|---|
| M1 main ESC (U1.39) | 2.99 V | 0.32 V | 0.09 mA | −0.001 V |
| M8 tail ESC (U1.77) | 3.17 V | 0.17 V | 0.40 mA | 0.000 V |
| M5–M7 servos | 3.16 V | 0.05 V | 0.10 mA | 0.000 V |

All levels have > 0.48 V margin to the assumed 2.0/0.8 V thresholds. The 15–35 mA "edge current" values in the checks are the charge into the cable capacitance at each edge, which lasts nanoseconds. This is the same charge a real pin delivers, and it is not a DC load. Sustained pin current is < 0.5 mA against the 8 mA specification.

### 4.3 MCU analog and input pins

| Pin | Range in flight | Limit | Result |
|---|---|---|---|
| U1.15 VBAT_SENSE | 1.97–2.50 V; ×3 error 2 mV | −0.3 … 4.0 | PASS |
| U1.16 CUR_SENSE | −0.04–1.10 V; punch error 0.79 A | −0.3 … 4.0 | PASS (unipolar: regen reads 0) |
| U1.23 RPM | 0.53–2.65 V; high ≥ 2.63, low ≤ 0.59 | VIH 2.31 / VIL 0.99 | PASS |
| U1.37 ESC_TLM | **−0.318** … 3.59 V | −0.3 … 4.0 | **FAIL by 18 mV**, see §5.4 |

`*/u1_pins.csv` lists all 100 pins with net, role, min/max/RMS and Codex's datasheet limits for each pin.

### 4.4 Harness and connector currents

Flight RMS is taken over the whole 45 ms. Punch RMS is the 17–21 ms window, which stands for a sustained punch. Codex's numbers are DC hand calculations at a 20 A punch.

| Wire | flight_2s RMS (whole / punch) | Punch mean | Codex J2-only | j3 punch mean | Codex dual | Rating |
|---|---|---|---|---|---|---|
| J2.1 VBAT_IN | 0.75 / 0.91 A | +0.57 A | +0.58 | −0.63 | −1.35 | 1 A (JST SH) |
| J2.2 GND | 0.80 / **1.05 A** | +0.82 A | +0.91 (+0.60 with RPM gnd) | +1.21 (**1.36 RMS**) | +1.08–1.46 | 1 A |
| J14.3 tail GND | 0.88 / 0.48 A | −0.32 | −0.68 | +0.17 | 0.00 | 3 A |
| J17.2 BEC GND | 1.83 / 1.62 A | −1.55 | −1.94 | −0.69 | −1.02 | lead |
| J18.2 RPM GND | 0.51 / 0.66 A | +0.56 | +1.00 | +0.82 | +1.79 | 1 A |
| J3.2 battery − | n/a | n/a | n/a | −2.00 | −2.49 … −3.22 | XT30 |

The simulation and Codex agree on the direction of every current and on its magnitude to within the difference in assumed lead resistances. These are **ground-loop currents**: the main ESC's motor-current return shares several paths with the FC ground. `*/wires.csv` lists the current in every wire and copper branch.

### 4.5 Servo bus

| | flight_2s | cap (+1000 µF) | lightservo | low |
|---|---|---|---|---|
| SERVO_V max at J17 | **13.6 V** | 7.47 V | **8.46 V** | **13.4 V** |
| Servo terminal min | 4.82 V | ≥ 4.8 | > 4.8 | **1.50 V** (BEC dropped out) |

## 5. Findings and actions

| # | Finding | Severity | Board change? | Action |
|---|---|---|---|---|
| 1 | **Servo regen overshoot.** When three servos brake at the same moment, current is pushed back into SERVO_V. A buck BEC cannot sink current, and the bus holds only ~22 µF on the board plus the BEC's cap, so SERVO_V reaches 13.6 V. D6 (SMF) does not clamp below ~11 V. | High (servo damage) | No | **Fit 1000 µF/16 V low-ESR across J17 (or on the servo bus).** With it SERVO_V peaks at 7.47 V (scenario `cap`). Codex computes a minimum of ≈ 80–630 µF depending on the braking energy. Alternatively use a BEC that can sink current. |
| 2 | **BEC dropout on a tired 2S pack.** At 6.8 V / 45 mΩ under a 35 A punch, the pack sags to 4.7 V. The 6 V BEC falls out of regulation and its UVLO shuts it down, so the servos brown out to 1.5 V. The FC's own rails stay up. | High (loss of control) | No | Use a pack with lower internal resistance or of higher capacity, a 5.0–5.5 V servo setpoint, or a BEC that works down to 4 V input. Set the ESC low-voltage cutoff ≥ 6.4 V for 2S. |
| 3 | **J2.2 ground-loop current** 1.05 A RMS in a sustained punch with J2 only, and 1.36 A with J3 also wired, against the 1 A JST SH rating. | Medium (connector heating, ~0.3 V ground offset) | No | Feed the FC from **J2.1 only** and do not also wire J3. Keep the main ESC's negative lead short and thick to the pack star: the loop share rises as that lead gets worse (Codex: 12 mΩ → 2.4 A). Optionally run the RPM sensor ground (J18.2) back to the ESC; this halves J2.2 (Codex table A). |
| 4 | **U1.37 ESC_TLM at −0.318 V** during the punch, 18 mV past VSS−0.3 V. This is the ESC ground bouncing ±0.3 V relative to FC ground. PE7 is TT_ha with 0 mA allowed negative injection. | Low | Optional | It goes away with the wiring fixes in #3. Optional series 1 kΩ in the telemetry line (no PCB change: fit it in the harness) limits any injection to < 0.1 mA. |
| 5 | Current sensor is unipolar, so regen (chop) reads 0 A, and the punch reading error is 0.79 A (ground offset + filtering). | Info | No | Calibrate the scale in firmware; don't rely on the sensor during regen. |
| 6 | Servo minimum is 4.82 V in the baseline during collective + S2 stall. This is 20 mV above the 4.8 V guard and is set by the BEC lead plus servo leads. | Info | No | Keep the BEC lead to J17 short (≤ 15 cm, 20 AWG). |
| 7 | R34 (M8 pull-down) 10 kΩ against PA15's reset pull-up can sit at 0.83 V at boot (Codex). | Low | Optional | 4.7 kΩ in the R34 position. The footprint is unchanged, so this is a BOM edit only. |

## 6. Limitations

- U10 (TPS63061) and U3 (AP63203) are averaged models. Their switching ripple is not in the results, but their regulation, current limits and UVLO are. ESC and BEC are behavioural models.
- The flight is compressed (45 ms). Thermal checks therefore use RMS over the window and assume a sustained punch.
- Output is stored on a 0.5 µs grid, with full-resolution minimum and maximum values in `*_extremes.json`. ns-scale ringing on long leads is not resolved.
- Loads are typical worst-case parts, not the exact ESC, BEC and servos you will fly. Swap in their datasheet values in `heli_system_sim.py` → `LOADS`/`FLIGHT` and rerun.
- No hardware measurements. Bench-verify #1 and #3 on the first built board: scope SERVO_V during fast collective stops and measure J2.2 current with a clamp meter during a full-throttle bench run.

## 7. Files (per scenario folder `<scenario>/`)

| File | Content |
|---|---|
| `checks.csv` | Every check: value, limit, PASS/FAIL, datasheet basis, location |
| `u1_pins.csv` | All 100 STM32 pins: net, role, min/max/RMS V, datasheet abs/functional limits (Codex) |
| `connectors.csv` | Every connector pin: net, min/max V, current |
| `nodes.csv` | Every circuit node: min/max/mean/RMS voltage |
| `wires.csv` | Every wire and copper branch: R, I min/max/RMS, power, rating |
| `waveforms.csv` | All nodes and wire currents at 10 µs resolution, ready to open in Excel or a scope viewer |
| `timeline.csv` | Flight events |
| `plots.svg` | Overview plots |
| `<scenario>.cir`, `.log`, `_extremes.json`, `_parts.json` | Raw netlist, ngspice log, full-resolution extremes, part/wire list (the 2 µs `.npz` raw data stays in `fc01-revc-sim/out_heli`) |
| `../checks_all.json` | All scenarios' checks in one file |

To rerun (scripts in `fc01-revc-sim/`, outside this repo): `python heli_system_sim.py <scenario>`, then `python heli_analyse.py`, both with KiCad 10's Python. Each run takes ~90 s.

## 8. Re-test with the fixes applied (2026-12-07)

The board fix (R34 4.7 kΩ, Codex Task L) and the installation fixes from `../../INSTALL-HELI.md` were put into the model and re-run.

| Check | flight_2s (before) | flight_2s_fixed | flight_2s_low (before) | flight_2s_low_fixed |
|---|---|---|---|---|
| SERVO_V max at J17 | 13.6 V | **7.31 V** | 13.4 V | **7.29 V** |
| Servo terminal min | 4.82 V | **5.21 V** | 1.50 V | 3.70 V (pack collapse) |
| U1.37 ESC_TLM min | −0.318 V | **−0.223 V** | −0.313 V | **−0.224 V** |
| M8 (tail) low / high at ESC | 0.17 / 3.17 V | 0.16 / 3.15 V | | 0.15 / 3.15 V |
| M8 settled pin current | 0.40 mA | 0.77 mA (< 8 mA) | | 0.77 mA |
| +3V3 at MCU | 3.281 V | 3.281 V | 3.281 V | 3.281 V |
| FAIL count | 6 | **0** | 9 | 3 |

With a healthy pack the system passes all 74 checks. With a worn pack (6.8 V / 45 mΩ) the servo bus still dips to 3.7 V in a 35 A punch however good the BEC is, so the pack and the ESC cutoff are the fix. J2.2 stays at ≈1.05 A RMS in a sustained punch with J2-only feed; check it on the bench (INSTALL-HELI.md, step 3).
