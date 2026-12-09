> **HISTORICAL REV C RESULT — NOT REV D FABRICATION CLEARANCE.** On the rev-d branch, the December 8 schematic and design.json changed U10/U13 and added six parts without an updated routed PCB. See [REV-D-RELEASE-GATE.md](REV-D-RELEASE-GATE.md). Do not use the old fab outputs for Rev D.

# Rev C routing status (branch `rev-c-fab`)

**Routed and DRC-clean.** `kicad-cli pcb drc --refill-zones --schematic-parity` on `kicad/FC01-RevC.kicad_pcb`:
0 errors, 0 warnings, 0 unconnected items, 0 schematic-parity issues (2026-12-06).

## How the board was routed

All steps are scripts in `tools/`; run them with KiCad's Python (`"%LOCALAPPDATA%\Programs\KiCad\10.0\bin\python.exe" -I`).

| Step | Script | What it does |
|---|---|---|
| 1 | `place_parts.py` + `placement_plan.json` | Places all parts on the 40 × 40 mm outline (fixed parts from the plan, the rest auto-placed clear of pads and THT holes) |
| 2 | `preroute_power.py` | Lays the high-current copper as locked tracks and via clusters (below) |
| 3 | `export_dsn.py` | DSN for Freerouting without the outer pours; In1/In2/In4 typed "power" (planes only); outline inset 0.5 mm |
| 4 | Freerouting 2.6.0 (Java 25) | `-mp 60 -mt 4`, headless |
| 5 | `import_route.py route.ses` | Imports the session, re-lays the locked power copper (the .ses drops fixed wires), adds the SERVO_V and VBAT_IN In4 zones, widens router neck-downs to 0.10 mm, refills |
| 6 | `tidy_silk.py` | Polarity marks for J3 and J17, designators placed clear of pads or hidden, value/MPN fields off the silk |
| 6b | Freerouting, incremental | RPM input (J18, D11, R40, D12, C59): all other copper exported as fixed, only the new nets routed and copied in (2026-12-06) |
| 7 | `fab_outputs.py` | Gerbers, drill, BOM, CPL, via-in-pad list into `fab/` |

## Result

| Item | Value |
|---|---|
| Tracks / vias | 2008 / 304 (284 × 0.40/0.20, 16 × 0.50/0.25, 4 × 0.60/0.30), all through, POFV. Includes the 2026-12-07 layout-review fixes L1–L6 |
| Signal layers | F.Cu 788 mm, In3.Cu 1081 mm (incl. VBAT_IN strip), B.Cu 720 mm. In1 GND, In2 +3V3, In4 GND are planes |
| Minimum track / clearance | 0.10 / 0.10 mm |
| Vias in SMD lands | 15, by design: 5 GND in U11's exposed pad (one also in C45.2), 2 GND thermal vias in U10's exposed pad, 3 GND in J17.2 and 1 SERVO_V touching J17.1 (annulus only), 4 on the RPM input (U1.23, C59.1, D11.2, J18.2). All in `fab/via_in_pad.csv` |

## Power copper (locked, from `preroute_power.py` / `import_route.py`)

| Net | Copper | Extracted R (tracks + vias only) |
|---|---|---|
| VBAT_IN (J2.1 → In3 strip) | F.Cu 0.6 mm to 3 × 0.50/0.25 vias, In3.Cu 1.0 mm riser + 0.9–1.0 mm run to the strip at (8.1, 33.5); J2.2 has a 3 × 0.50/0.25 GND via bank | — |
| VBAT_IN (J3 → Q1) | F.Cu 1.5 mm, 4-via cluster, In3.Cu 2.2 mm strip + In4.Cu 2.2 mm zone along the left edge, 3-via cluster, B.Cu 0.6 mm via chain with two square drops into Q1.3 | 19.7 mΩ |
| VBAT (Q1 → U10) | B.Cu 0.3–0.8 mm | 5.1 mΩ |
| BB_L1 / BB_L2 (U10 ↔ L1) | B.Cu 0.7 mm | 2.3 / 0.25 mΩ |
| +5V (U10 → D8, U10 → U13) | 0.4–0.6 mm | 46 / 40 mΩ |
| +5V_PORTS (U13 → J7/J8/J9) | 0.4 mm (0.15 mm last stub to J9) | 16 / 13 / 77 mΩ |
| SERVO_V (J17 → J11–J14 pin 2) | 1.5 mm F.Cu + 1.5 mm B.Cu + F/B pours, 4 × 0.6 mm vias at the J17.1 launch, header pin 2 PTHs tie F/B every 3.68 mm; J17.2 has 3 × 0.5 mm GND vias in the pad | 0.7–3.3 mΩ |

## Timing-critical nets

| Net | Length | Layers / vias | Note |
|---|---|---|---|
| RF_ANT, RF_J, RF_P/N, RF_P1/N1 | 1.7–5.1 mm | F.Cu only, 0 vias, 0.15 mm | 50 Ω microstrip over In1 GND |
| USB_DP / USB_DM | 46 / 59 mm | F, In3, B; 3 / 7 vias, 0.14 mm | Full speed only: 13 mm skew ≈ 90 ps vs 83 ns bit. Not a coupled 90 Ω pair end to end |
| HSE_IN / HSE_OUT (Y1) | 9.1 / 8.7 mm | HSE_OUT drops to In3 (2 vias) | Est. 1–1.5 pF stray, inside the STM32 HSE margin |
| RF_XQ1 / RF_XQ2 (Y2) | 7.0 / 8.0 mm | RF_XQ2 drops to B (2 vias) | ≈3 ppm pull; the CC2500 bind (Betaflight FrSky) trims the offset |

A hand route of both crystals on F.Cu was tried and dropped: it blocked U1's pin fan-out and the router did not complete.

## Power simulation on this layout

`../fc01-revc-sim` with `FC01_FAB=1` (copper extracted from this board into `copper_fab.json`); full results in
`review/power-sim-results.md`.

| Scenario | Result |
|---|---|
| 2S hot-plug, 0.3 µH / 1 µH leads | PASS: U10 VIN peak 8.78 / 8.85 V (< 12 V), Q1 VGS −8.4 V (> −12 V), +5V peak 5.18 V |
| 2S at 7.0 V, servo steps + 6 A stall | PASS: +5V ≥ 4.999 V, +3V3 ≥ 3.294 V, U10 VIN ≥ 6.43 V |
| 1S cold start at 2.8 V, full load | Rails PASS; U10 VIN 2.498 V, 2 mV under its 2.5 V rating |
| 1S at 3.0 V with servos on the same pack | Rails PASS; U10 VIN 2.375 V under the 6 A servo stall (servos must use a BEC) |
