# Rev C fabrication notes (branch `rev-c-fab`)

Build files come from `python tools/fab_outputs.py` and are written to `fab/`:

| File | Use |
|---|---|
| `FC01-RevC-gerbers.zip` | Gerber X2 (6 copper layers, masks, paste, silk, outline) + Excellon drill (PTH and NPTH separate) + job file |
| `FC01-RevC-bom-jlc.csv` | Assembly BOM: Comment, Designator, Footprint, MPN |
| `FC01-RevC-cpl.csv` | Pick-and-place, both sides, only the 140 parts in the BOM (mm, KiCad rotations: check them in the assembler's viewer) |
| `via_in_pad.csv` | Every via that touches an SMD land (empty on this layout; see "Vias" below) |

## Board order (JLCPCB)

| Setting | Value |
|---|---|
| Layers | 6 |
| Size | 40 × 40 mm |
| Thickness | 1.6 mm |
| Stackup | JLC06161H-3313 (or the 6-layer 1.6 mm stackup JLC offers with 3313 outer prepreg). Order **impedance control** |
| Outer / inner copper | 1 oz / 0.5 oz |
| Surface finish | ENIG (flat lands for the LQFP-100, LGA sensors and the VQFN radio) |
| Via covering | **Epoxy filled and capped** (IPC-4761 Type VII, JLC "POFV"), all vias |
| Min track / space | 0.10 / 0.10 mm (JLC 6-layer limit 0.09 / 0.09) |
| Min via | 0.40 mm pad / 0.20 mm drill (power vias 0.50/0.25 and 0.60/0.30) |
| Edge clearance | ≥ 0.50 mm copper to edge |
| Mounting holes | 4 × Ø3.2 mm NPTH on the 30.5 mm pattern |

## Stackup (in the board file)

| Layer | Use | Thickness |
|---|---|---|
| F.Cu | signals, top parts, servo power | 35 µm |
| prepreg 3313 | εr 4.1 | 0.0994 mm |
| In1.Cu | **GND plane** (reference for F.Cu) | 15.2 µm |
| core | εr 4.6 | 0.55 mm |
| In2.Cu | **+3V3 plane** | 15.2 µm |
| prepreg 2116 | εr 4.1 | 0.1704 mm (stated so the total is 1.6 mm; take JLC's value) |
| In3.Cu | signals, VBAT_IN 2.2 mm strip | 15.2 µm |
| core | εr 4.6 | 0.55 mm |
| In4.Cu | **GND plane** (reference for B.Cu), VBAT_IN strip along the left edge | 15.2 µm |
| prepreg 3313 | εr 4.1 | 0.0994 mm |
| B.Cu | signals, bottom parts, GND pour | 35 µm |

## Controlled impedance

Widths are from the closed-form microstrip equations for F.Cu over In1.Cu (h = 0.0994 mm, εr 4.1). **Before ordering, enter the stackup in JLC's impedance calculator and adjust the net-class widths if it disagrees.**

| Net class | Nets | Width / gap | Target |
|---|---|---|---|
| RF 50R | RF_ANT, RF_J, RF_P1, RF_N1, RF_P, RF_N | 0.15 mm, ≥ 0.20 mm to other copper | 50 Ω single-ended. All on F.Cu, no vias, 1.7–5.1 mm long |
| USB 90R | USB_DP, USB_DM | 0.14 mm, 0.15 mm gap | 90 Ω differential |

USB is full speed (12 Mbit/s). The routed pair is 46 mm (D+) and 60 mm (D−) long with 3 and 7 vias and is not coupled the whole way. At full speed the 13 mm skew is about 90 ps against an 83 ns bit, so this is within spec, but it is not a 90 Ω pair on one layer.

## Vias

- All vias are through vias, filled and capped (POFV, free on JLC 6-layer). No via sits in an SMD land (`fab/via_in_pad.csv` is empty), but several same-net vias stop within 0.03 mm of a land: filling and capping keeps solder from wicking down them.
- KiCad's board setup has "filling" and "capping" set, so the drill file and job file carry the via treatment.

## Assembly notes

- Parts on both sides. The bottom carries the TPS63061 buck-boost, its inductor, the flash and the microSD socket. Assemble the bottom first.
- J11–J14 (2.54 mm servo headers) are THT: either let the assembler fit them or untick them and hand-solder after reflow. J3 (battery) and J17 (servo supply) are bare wire pads, not in the BOM or CPL.
- J3 and J17 polarity is marked on the top silk (+ / −).
- J17 is the **servo supply input** (pad 1 SERVO+, pad 2 GND, marked on silk). Feed it from a servo BEC, or from the battery only with HV servos. Never put 2S on standard servos.
- 29 of 150 reference designators fit on the silkscreen; the rest are hidden (use the CPL or the KiCad board as the assembly drawing). Values and MPNs are not printed.
