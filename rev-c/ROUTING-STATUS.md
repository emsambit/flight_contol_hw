# Rev C routing verification

**Fabrication hold.** KiCad 10 reports 0 DRC errors, 0 opens, 0 schematic parity issues, and 0 ERC violations. There are still **45 dangling-track warnings** and **33 unresolved SMD-pad/via intersection records** (27 with drill overlap). Counts refer to pad/via pairs. A single drill can intersect multiple lands. The zero-warning and zero-unintended-intersection gates remain open.

## Ground returns and controlled impedance

- **U10.11 and U11.21.** The main U10 exposed pad contains two unique 0.20 mm through drills. The extractor counts duplicate numbered copper lands separately. U11 contains four unique 0.20 mm through drills. These are GND vias spanning F.Cu to B.Cu. Verify the individual tied plane layers and paste apertures in CAM. KiCad reported no clearance or drill-spacing errors. With 20 um plating and 1.60 mm length, the calculated DC barrel resistance is about 2.44 milliohms per via at 20 C. This excludes spreading resistance and mutual inductance. RF grounding impedance and junction temperature still need validation.
- **STM32 HSE.** Added an approximately 2.51 mm, 0.12 mm F.Cu ground trace from C28.2 to the existing GND stitch at (9.7171, 11.3361) mm. The sampled extraction still has no complete C28.2-to-U1 VSS corridor witness. The HSE signal routes stayed on the same geometry.
- **USB.** The existing USB paths and U2 taps remain. The extracted ESD branch mismatch is 3.40 mm. The reference-plane gaps, route symmetry, and 90-ohm differential geometry still need redesign and stackup validation.
- **RF.** RF_ANT uses a 0.175 mm trace and has 100.0% full-width sampled In1.Cu GND coverage along its length. This checks the centerline and both edges. A continuous coplanar via fence and fabricator-confirmed 50-ohm CPWG geometry are still pending.

## Power integrity

Selected BB_L1, VBAT, +5V, BUCK_SW, and SERVO_V segments were widened where clearance allowed. Narrow sections remain. The C5/C6/C7, U3 loop, and C1/R2 layouts still need tighter placement, and SERVO_V needs a continuous wide trunk and suitable transitions for 4–6 A peaks. Prior SPICE reports use the previous layout and still require a rerun with the final geometry.

## Crystal BOM and via finish

Y1 is YXC X32258MOB4SI (8 MHz, 12 pF rated load, 150 ohms maximum ESR). Y2 is Epson TSX-3225 26.0000MF10Z-B6 (26 MHz, 16 pF rated load, 40 ohms maximum ESR). C28/C29 remain 12 pF and C49/C50 remain 27 pF. With the existing Y1 capacitors, a 12 pF crystal load requires approximately 6 pF effective stray capacitance. Validate frequency error, cold startup, and drive level with the selected parts before release.

Specify **IPC-4761 Type VII, epoxy filled and copper capped (POFV)** for the intentional via-in-pad coordinates in [Fab notes](FAB-NOTES.md). See the [rerun audit](sim/extract/baseline_audit.md), [DRC](sim/extract/drc.json), and [ERC](sim/extract/erc.json) for board-specific measurements and every remaining item.

[YXC datasheet](https://datasheet.lcsc.com/lcsc/2403291505_YXC-X32258MOB4SI_C2682775.pdf#page=3) · [Epson part listing](https://www.digikey.com/en/products/detail/epson/TSX-3225-26-0000MF10Z-B6/7430948) · [Fabricator via finish guidance](https://jlcpcb.com/help/article/pcb-via-covering)
