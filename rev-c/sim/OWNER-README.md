# FC-01 Rev C power-path simulation (KiCad 10 / ngspice)

Simulates the Rev C board on `origin/main` (918ca8b), using copper resistance taken from the routed PCB.

## Run

```powershell
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" -I extract_copper.py <FC01-RevC.kicad_pcb> <design.json> copper.json
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" -I fc01c_power_sim.py
```

The first command extracts copper resistance from the board. The second runs all six scenarios in parallel (about 10 minutes). To run one, name it, e.g. `fc01c_power_sim.py servo_1s`.

Each scenario is a KiCad schematic in `kicad/`. Open it in KiCad and use *Inspect → Simulator → Run*.

| Output | Contents |
|---|---|
| `out/results.md` | Pass/fail checks for each scenario |
| `out/<scenario>.svg` | Waveform plots |
| `out/<scenario>.cir` | ngspice netlist exported by kicad-cli |

## Models and assumptions

- **TPS63061:** averaged (no switching ripple). Uses SLVSA92C values: 2.25 A average inductor-current limit, 1.9 V falling UVLO with 0.3 V hysteresis, and soft-start fold-back.
- **AP63203:** the switching behavioural model from Rev B.
- **AO3401A, SMF9.0CA, BZT52C10:** fitted to their datasheets. None of these are vendor models.
- **Copper:**
  - The board file has no stackup, so 1 oz outer / 0.5 oz inner copper is assumed.
  - +3V3 has a pour, so its resistance is set to 10 mΩ instead of the track-only value.
  - The `*_wide` scenario replaces the routed copper with poured-copper values, for comparison.
- **Ceramic capacitors:** DC-bias derated by battery case.
- **Battery:** 1S at 3.0 V with 60 mΩ internal resistance, or at 2.8 V with 100 mΩ; 2S at 7.0 V or 8.4 V. Leads and connector add 25 mΩ and 0.3 µH (1 µH in the long-lead hot-plug case).
- **Loads:** 420 mA on +3V3 and 300 mA on the 5 V ports. Servos: three 4 A steps, then a 6 A stall, with J17 linked.
