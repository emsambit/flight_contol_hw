# FC-01 Rev D — fabrication release HOLD (2026-12-09)

**Branch audited:** rev-d at 97b0ffb517981c5882856f95e41adaa26cdafda9.
**Decision: DO NOT FABRICATE** using the checked-in rev-c/fab/ package.

The Rev D schematic and BOM are still in the historical rev-c/ directory. The routed PCB and fab files were not updated with the December 8 schematic integration.

## Confirmed source/PCB mismatches

Native-file comparison of rev-c/design.json to rev-c/kicad/FC01-RevC.kicad_pcb:

| Ref | Rev D source | Existing PCB | Required action |
|---|---|---|---|
| U10 | TPS630701RNMR, RNM0015A, 15 pins | TPS63061, PWSON N10 | Re-place and re-route VIN, VOUT, PGND, L1/L2 |
| U13 | TPS2553DBVR, SOT-23-6 | TPS2051C, SOT-23-5 | Re-place and re-route IN/OUT/EN/ILIM/GND |
| C60 | 22 µF, VBAT | Missing | Fit close to U10 input |
| C61 | 10 nF, VBAT | Missing | Fit close to U10 input |
| C62 | 22 µF, +5V | Missing | Fit close to U10 output |
| C63 | 100 µF 25 V polarized capacitor, 8 × 6.9 mm | Missing | Verify polarity, mechanical envelope, servo rail |
| R41 | 10 k, VBAT to BB_EN | Missing | Place and route |
| R42 | 56.2 k, BB_ILIM to GND | Missing | Place, route, verify ILIM limit |

**Audit totals:** 6 missing parts, 2 wrong footprint IDs, 14 existing pin-net mismatches and 5 missing pads, concentrated in U10/U13. The four mounting holes H1–H4 are PCB-only by design.

## Release procedure — all required

1. Edit the generated source of truth in rev-c/tools/gen_revc.py if needed. Regenerate the schematic WITHOUT --pcb. The generator's --pcb mode recreates the board and destroys the existing routing.
2. Open the updated schematic and existing board in KiCad 10; Update PCB from Schematic. Replace and move U10/U13; place C60–C63 and R41/R42. Preserve the 40 × 40 mm outline, connectors, mounting holes, and independent servo-power domain.
3. Re-route all changed nets and validate the TPS630701 input/output caps, switch-loop geometry, copper current/thermal limits, and new package's exact paste/mask pattern. The Rev C TPS63061 models are **not** verification of the substituted regulator.
4. Check TPS2553 current limit using R42 against the datasheet; confirm the actual port-load budget and behavior during port shorts.
5. Check C63 capacitor polarity, physical height, servo rail and external BEC under short/stall, J2 battery-feed rating, and mechanical access.
6. Revisit the approved USB differential pair decision: current historical routing is approximately DP 46 mm / DM 59 mm with 3/7 vias; inspect ESD return. Recheck the RF feed and reference-plane continuity after layout moves.
7. Run source-to-PCB parity: python rev-c/tools/verify_design_pcb.py --json rev-d-parity.json. Require exit code 0.
8. With KiCad 10, run schematic ERC; then PCB DRC with zone refill and schematic parity. Require zero violations, zero unconnected items, zero parity issues; review all ignored DRC checks.
9. Re-export fresh Gerbers, drills, BOM, CPL, and via-in-pad list from the synchronized board; review stackup, solder mask, paste, assembly and BOM with fabricator.
10. Re-run Rev D-valid power and load simulations (2.8 V 1S cold start, 8.4 V 2S, hot-plug, USB-only, servo/BEC and shorted-port behavior) and first-article bench testing before flight.

## Evidence limitation

The prior routing report documented zero DRC issues for Rev C on December 6, **before** the December 8 Rev D schematic changes. No current KiCad 10 ERC/DRC or Rev D fabrication run was performed by this audit. The parity guard detects source/PCB consistency only; it is not a substitute for an electrical, thermal, DFM, RF, or safety review. Leave the new PR CI check failing until the actual PCB is fixed.
