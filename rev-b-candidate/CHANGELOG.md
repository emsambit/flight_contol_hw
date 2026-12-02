# FC-01 Rev A -> Rev B candidate: change log

Edited directly in the KiCad text files; NOT opened in KiCad. Verified only by my own geometry checker
(tools/exact_check.py, tools/verify.py): no shorts, and no new/changed object closer than 0.195 mm to other-net copper.

## MUST DO before trusting this board
1. ~~Open in KiCad 10, Edit > Fill All Zones (B). Zone fills were stripped on purpose.~~ Done 2026-12-01 (see below).
2. ~~Run ERC and DRC; Tools > Update PCB from Schematic should report no changes.~~ Done 2026-12-01: ERC 0, DRC 0, parity 0.
3. Re-run the package's simulations / reliability checks. Power path done (`sim/power_path`); thermal not re-run.

## KiCad 10.0.8 check and fixes (2026-12-01)
First kicad-cli run on Rev B, after the zone refill: 0 unconnected items and 0 parity issues, but **6 DRC errors and 4 ERC warnings, all new in Rev B**. The prototype-review Rev A board gives 0 violations with the same checks. Fixed as follows:
- `libraries/` added. The lib tables point to `../libraries`, which did not exist for Rev B; it is a copy of `prototype-review/hardware/libraries`.
- ERC `lib_symbol_issues` for R19, R20, C30, C31: their symbols were added to `libraries/FC01.kicad_sym` from the schematic cache (`tools/add_lib_symbols.py`).
- Courtyard overlaps with U10 (`tools/fix_drc_revb.py`):
  - **R20** moved 0.6 mm down to (43.4, 13.55), with its 3V3 and GPIO8 stubs re-routed.
  - **R19 moved to the bottom side (B.Cu)** at the same XY, connected through two new 0.6/0.3 mm vias: GPIO2 strap at (33.975, 5.35) and 3V3 at (33.975, 8.75). There was no free top-side spot next to the 3V3 trunk. **This adds one bottom-side 0603 to the assembly.**
- Four clearances of 0.196–0.199 mm (rule 0.200 mm):
  - The GND via at (26.0, 33.0) moved 15 µm.
  - VDD_3V3 segments narrowed: 0.25→0.23 mm at C21, 0.50→0.48 mm at U9, 0.30→0.28 mm at C29 (all short local feeds).
- Zones refilled and saved in the board.
- Result: `kicad-cli sch erc` 0 violations, and `kicad-cli pcb drc --schematic-parity --refill-zones` gives 0 violations, 0 unconnected, 0 parity issues.

## Design-review fixes (2026-12-02)
- **L1 2.2 µH → 3.9 µH (XAL4020-392MEC, same footprint).** The AP63203 datasheet (DS41326 Table 2) specifies 3.9 µH for 3.3 V out. Its slope compensation is internal, and with VIN_5V ≈ 4.1–4.6 V the buck runs at 72–80 % duty. Below the recommended inductance that risks subharmonic oscillation.
- **R1 0 Ω → ferrite BLM18PG121SN1D** (VDD_3V3 → VDDA): keeps switcher and radio noise out of the ADC reference.
- **U1 PC5 disconnected from BMP_CSB.** A low on CSB latches the BMP390 into SPI mode until power-cycle. The R16 pull-up still holds CSB high. The PC5 copper branch (9 track/via items) was removed.
- **STM32 control of the ESP32-C3:**
  - **PC8 → ESP_EN, PC7 → ESP_BOOT** (newly routed, 0.2 mm). PA8/PA10 were boxed in by a GND via and the USB pair.
  - ESP_EN/ESP_BOOT are now global labels.
  - **Firmware must drive both pins open-drain:** ESP_EN has the 10 k / 1 µF reset network, and GPIO9 has its 10 k pull-up.
- **D4 B5819WS (SOD-323, top side, (24.5, 41.0)): USB VBUS → VIN_5V.** USB alone now powers the board for bring-up and configuration. It is a diode-OR with the bench input after D3. **USB current bypasses the INA226 shunt.** The board's 0.3–0.6 A peaks are near the 0.5 A USB 2.0 limit, so use the bench input for Wi-Fi/full-load work.
- Re-checked: ERC 0; DRC 0 violations, 0 unconnected, 0 schematic-parity issues (zones refilled).
  - Scripts: `tools/fix_review_sch.py`, `tools/fix_review_pcb.py`, and `tools/route_lite.py` (a small grid router; KiCad DRC is the judge).
- **Not changed:** the IMU stays on I²C (moved to SPI in Rev C), there is still no crystal (added in Rev C), and the USB pair routing is unchanged.

## Rev B finish (2026-12-01, second pass)
- **VIN_5V RC snubber added**, from the `sim/power_path` damping study:
  - C32 is 22 µF 16 V X5R 1206 and R33 is 0.47 Ω 1206, both on the bottom side under C12.
  - C32 is fed from the existing VIN_5V via at (38.8, 29.1). R33 returns to the existing GND via at (34.8, 36.0).
  - Net SNUB_MID was added in `power.kicad_sch`.
  - Simulated hot-plug peak: 7.7 V → 5.4 V (5.5 V supply, 2 µH leads). Regulation is unchanged. Done by `tools/add_snubber.py`.
- **Mounting holes:** 4× M2 NPTH (KiCad `MountingHole_2.2mm_M2`, board-only) at H1 (3, 3), H2 (53, 3), H3 (53.6, 48.6) and H4 (30, 49.2).
  - The bottom-left corner has no free space (SW1, NRST routing), so this is **not a standard pattern. Confirm it against the enclosure.**
  - Done by `tools/add_mounting_holes.py`. The silkscreen title moved clear of H4 and now reads "FC-01 REV B".
- **Board outline:** confirmed at 56 × 52 mm, the same as prototype-review. The 35 × 35 mm in `documentation/design-notes.md` describes the original `hardware/` Rev A board, not this one.
- **BOM:** `bom/rev-b-bom.md` proposes part numbers for every passive, the LEDs and J2, rated for voltage and DC bias. Stock has not been checked, and they are not yet in the schematic MPN fields. It also lists the 22 bottom-side parts.
- Checks after this pass: ERC 0; DRC 0 violations, 0 unconnected, 0 schematic-parity issues (zones refilled and saved).
- **Deferred to Rev C** (layout work that needs the interactive router):
  - Sensor interrupt/alert lines. The MMC5983MA INT, BMP390 INT, INA226 ALERT and TMP117 ALERT are still unconnected. Firmware can poll them.
  - The USB D+/D− pair re-route.

## Changes
- Ground: ~100 GND vias + short stubs added next to ground pads that were 2-25 mm of 0.2 mm trace from a plane (J5 return, buck, VCAP/VDD caps, ESD part, sensors). Buck/J5 pads get 2 vias.
- 5 V input: inner-layer 0.2 mm detour removed; new 0.6 mm outer-layer path (via to B.Cu and back) from shunt to C12/U3. J5->F1 and D3->shunt rerouted at 1.0 mm. Other 5 V / 3V3 traces widened where clearance allowed.
- INA226: IN- / VBUS now have their own 0.2 mm Kelvin trace to the shunt pad R10.2 (via + In2.Cu). IN+ unchanged (already at R10.1).
- ESP32-C3: GPIO2 and GPIO8 pulled up with new R19 / R20 (10 k to 3V3); new schematic nets ESP_GPIO2_STRAP / ESP_GPIO8_STRAP; no-connect flags removed.
- ESP32-C3: 3V3 feed trace moved to x=33 mm; added C30 (100 nF) and C31 (10 uF) beside the module 3V3 pin.

## NOT fixed (needs your decision or KiCad)
- C8 pad 2 (VCAP2 cap) ground still ~5.3 mm of trace; consider moving C8.
- U9 pin 5, U1 pin 49, U7 pin 9 ground pads: no clean via spot found (unchanged from Rev A).
- USB ESD part U2 still ~11 mm from J1 on the back side (only its ground path was shortened). USB D+/D- pair still fails the release-review routing gate (deferred to Rev C).
- D3 (SS34) headroom and the 2.2 uH vs 3.9 uH inductor are still untouched. Capacitor voltage/dielectric choices are now proposed in bom/rev-b-bom.md.
- Magnetometer CAP capacitor placement, J3 silkscreen labelling.
