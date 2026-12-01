# FC-01 Rev B: end-to-end power-path simulation

This is a transient SPICE simulation of the complete Rev B power path. It runs in **KiCad 10's own ngspice engine** (`ngspice.dll` and its XSPICE code models).

```
bench 5 V + leads -> J5 -> F1 (PPTC) -> D3 (SS34) -> R10 (0.05 ohm, INA226 shunt) -> C12 / U3 AP63203 buck
   -> L1 2.2 uH -> C13 + C28 -> VDD_3V3 -> STM32H743 branch, ESP32-C3 branch, sensors/flash
```

Net names match `rev-b-candidate/kicad`. Copper resistances are the Rev B values in `../geometry_results.json`.

## Run

```powershell
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" -I run_power_sim.py
```

This runs all four scenarios in parallel and takes about 2 minutes. To run only some of them, name them, for example `run_power_sim.py nominal worst`.

Outputs go to `out/`:

| File | Contents |
|---|---|
| `<scenario>.cir` | Stand-alone ngspice netlist. Load it in ngspice to probe further |
| `<scenario>.svg` | Waveform plots |
| `results.md` / `results.json` | Measured values and pass/fail checks against the limits |
| `<scenario>.npz` | Raw waveforms (git-ignored) |

## Scenarios

| Name | What it exercises |
|---|---|
| `nominal` | 5.00 V hot-plug, 4 ms soft-start, then MCU 160 mA + ESP32-C3 RX 82 mA + 30 mA other loads, two 350 mA Wi-Fi TX bursts |
| `worst` | 4.75 V bench with 100 mΩ leads, F1 at 0.21 Ω (R1max), MCU 400 mA (max at 85 °C), UVLO at its 3.7 V max, current limit at its 2.5 A min, more DC-bias derating |
| `brownout` | After start-up the bench ramps from 5.0 V to 3.0 V, to find where 3V3 leaves regulation and where UVLO shuts the buck off |
| `hotplug` | A 5.5 V supply plugged in through 2 µH leads with a 0.2 µs edge (input ringing and inrush) |

## Input damping study (hot-plug overshoot)

Rev B as drawn has only C12 (10 µF MLCC) on VIN_5V. Plugging in a live supply makes the lead inductance ring against C12, and D3 then holds the peak:

- VIN_5V peaks at **6.26 V** with a 5.0 V supply and 1 µH leads.
- It peaks at **7.71 V** with a 5.5 V supply and 2 µH leads.

The `hp55_*` / `hp50_*` scenarios compare fixes (full table in `out/results.md`):

| Option on VIN_5V | Peak, 5.5 V / 2 µH | Peak, 5.0 V / 1 µH |
|---|---|---|
| none (as drawn) | 7.71 V | 6.26 V |
| **22 µF X5R 16 V 1206 + 0.47 Ω (RC snubber)** | **5.44 V** | **4.77 V** |
| 47 µF 16 V aluminium electrolytic | 5.24 V | 4.73 V |
| 100 µF polymer, low ESR | 5.23 V | 4.72 V (inrush doubles to ~14 A) |
| SMAJ5.0A TVS | 7.06 V | 6.26 V (does not clamp low enough) |
| 47 µF electrolytic at J5 instead | 6.05 V | 5.08 V (worse: D3 holds the peak downstream) |

**Recommended: the RC snubber**, placed next to C12/U3. **It is now on the board as C32/R33.** The `none` scenarios still model the board without it, for comparison. Its resistor dissipates about 0.2 mJ per plug-in, so use 0805 for pulse margin.

- With the snubber, nominal, worst-case and brown-out regulation are unchanged (`*_rc22` scenarios).
- It also gives about 30 mV more VIN headroom during bursts.
- C12 still needs a rating of 10 V or more.

## Where the numbers come from

- **AP63203** (`ap63203_behav.lib`): Diodes DS41326 Rev 3-2.
  - 1.1 MHz, peak-current-mode control
  - High-side / low-side switches 125 / 68 mΩ
  - Peak current limit 2.8 A typ (2.5 A min)
  - UVLO 3.5 V rising, 440 mV hysteresis
  - 4 ms soft-start, 80 ns minimum on-time, 3.30 V output
- **F1** MF-MSMF110: 1.1 A hold current, 0.06–0.21 Ω (local Bourns datasheet).
- **STM32H743** run current at 400 MHz, all peripherals on, cache on: 160 mA typ, 220 mA max at 25 °C, 400 mA max at 85 °C (DS12110, Table 21).
- **ESP32-C3-MINI-1**: Wi-Fi TX 350 mA peak (802.11b at 20.5 dBm), RX 82–84 mA (datasheet v2.2, Table 6-4).

## Assumptions (change them in the files)

- **The buck model is behavioural, not a vendor model.** Its compensation, current-sense gain, slope ramp and a 100 ns minimum off-time are chosen by me.
  - It runs forced-PWM, but the real AP63203 switches to PFM at light load. Results below about 0.2 A load are not representative.
  - Frequency spread spectrum is not modelled.
- **SS34 diode**: a fitted diode model, about 0.37 V at 0.5 A and 0.5 V at 3 A.
- **Capacitors**: MLCC values are derated for DC bias. 22 µF becomes 11 µF and 10 µF becomes 5 µF (6 µF for C12 at 5 V). The BOM gives no exact part numbers or voltage ratings for C12, C13 or C28.
- **3V3 distribution resistance**: 15 mΩ to the MCU and 25 mΩ to the ESP32-C3 are estimates, not extracted from the layout.
- **"Other" 3V3 loads**: 30 mA (40 mA in `worst`) is an estimate.
- **Loads**: each draws constant current above 2.8 V and acts as a resistor below it. The MCU is held at 0 mA until 4.6 ms, standing in for reset/BOR.
- **Not modelled**: F1 thermal trip, cable inductance beyond the stated value, temperature effects except through the chosen worst-case values.
