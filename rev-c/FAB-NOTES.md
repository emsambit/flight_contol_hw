# Rev C fabrication notes (branch `rev-c-fab`)

Build files come from `python tools/fab_outputs.py` and are written to `fab/`:

| File | Use |
|---|---|
| `FC01-RevC-gerbers.zip` | Gerber X2 (6 copper layers, masks, paste, silk, outline) + Excellon drill (PTH and NPTH separate) + job file |
| `FC01-RevC-bom-jlc.csv` | Assembly BOM: Comment, Designator, Footprint, MPN, LCSC Part # (from `tools/jlc_lcsc.json`; empty = JLC Global Sourcing) |
| `FC01-RevC-cpl.csv` | Pick-and-place, both sides, only the 144 parts in the BOM (mm, KiCad rotations: check them in the assembler's viewer) |
| `via_in_pad.csv` | Every via that touches an SMD land: 15 in all (U11 and U10 exposed pads, J17 solder pads, RPM input; see "Vias" below) |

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

- All vias are through vias, filled and capped (POFV, free on JLC 6-layer). **This is required**: five GND vias sit inside U11's (CC2500) exposed pad, as TI's layout asks, and one of them also lands in C45's ground pad on the bottom. Filling and capping keeps the pads flat and stops solder wicking. Several other same-net vias stop within 0.03 mm of a land. The RPM routing adds four more in-pad vias (U1.23 PA1, C59.1, D11.2, J18.2): U1.23 has no room for a via beside its lead. The 2026-12-07 layout review added two GND thermal vias in U10's exposed pad (TI SLVSA92C §11), three GND vias in J17.2 and one SERVO_V via whose annulus touches J17.1. `fab/via_in_pad.csv` lists all fifteen.
- KiCad's board setup has "filling" and "capping" set, so the drill file and job file carry the via treatment.

## Assembly notes

- Parts on both sides. The bottom carries the TPS63061 buck-boost, its inductor, the flash and the microSD socket. Assemble the bottom first.
- J11–J14 (2.54 mm servo headers) are THT: either let the assembler fit them or untick them and hand-solder after reflow. J3 (battery) and J17 (servo supply) are bare wire pads, not in the BOM or CPL.
- J3 and J17 polarity is marked on the top silk (+ / −).
- J17 is the **servo supply input** (pad 1 SERVO+, pad 2 GND, marked on silk). Feed it from a servo BEC, or from the battery only with HV servos. Never put 2S on standard servos.
- J18 (RPM input, bottom-left corner, bottom side) is a bare wire pad pair: pad 1 signal, pad 2 GND, marked "G" on the bottom silk.
- 28 of 155 reference designators fit on the silkscreen; the rest are hidden (use the CPL or the KiCad board as the assembly drawing). Values and MPNs are not printed.

## Design review (2026-12-06)

Each circuit section was reviewed against manufacturer datasheets (battery input, 5 V buck-boost, 3.3 V and USB, ports /
servo / buzzer, STM32 core and pin map, CC2500 radio). Changes made from it:

| Change | Why |
|---|---|
| L2 → XAL4030-332MEC, 3.3 µH | XAL4020-392MEC does not exist (XAL4020 stops at 2.2 µH). Same land; part is 3.2 mm tall |
| R15/R16 → 3.3 k / 5.6 k | Betaflight enables PA9's 30–50 k pull-down: with 15k/22k a 4.4 V USB port read below V_IH |
| C5, C6, C58 → GRM21BR61E226ME44L (22 µF 25 V 0805) | 10 µF 0805 parts kept only ~5 µF at bias; same land |
| C1, C15, C16 → 22 µF 25 V 1206 (now CL31A226KAHNNNE) | 16 V parts had 0.6 V headroom over the SMF9.0CA 15.4 V clamp |
| 5 GND vias in U11 exposed pad | TI SWRS040C §28: low-inductance ground under the CC2500 |
| 2 GND stitching vias by U10 and C8, plus 2 GND vias in U10's exposed pad | Shorter PGND return and a thermal path to In1/In4. Only two fit in the pad: In3 signals and U1's pins on F.Cu take the rest |
| U9 BMP390 → BMP388 (same land) | Rotorflight 4.6 accepts only chip ID 0x50; Betaflight, INAV and ArduPilot accept both |
| RPM input J18 → D11 SD09-7 TVS → R40 10 k → PA1, D12 BZX38450-B3V0 + C59 220 pF | NEXUS-XR parity: governor RPM sensor (Rotorflight `FREQ`, ArduPilot RPM). Values from a 235-case SPICE sweep (`review/codex-I_rpm_debate.md`) |
| JLC stock swaps (2026-12-06, `review/jlc-stock-2026-12-06.csv`): U1 → STM32H743VIT6TR (C5271084), Y2 → YXC X322526MQB4SI (C70573, CL 16 pF, ±10 ppm), C49/C50 → GRM1555C1H270JA01J (C3892269), C55 → GJM1555C1H1R8BB01D (C76902), C1/C15/C16 → CL31A226KAHNNNE (C12891), R2 → RL0603FR-070R47L (C326953) | The previous part numbers were out of stock or not stocked at JLC. Same values, packages and pinouts; no copper change |
| Betaflight: DShot burst off, I²C 400 kHz, comments | Burst needs timer-update DMA the target does not map; TMP117/MMC5983 are 400 kHz parts |

Known limits, accepted for this spin (check at bring-up):

- **1S operation:** power a 1S build through the J3 pads. J2 (JST-SH, 1 A per contact with 28 AWG) is marginal at 3.0 V.
  The power simulation (`review/power-sim-results.md`) keeps +5V and +3V3 in regulation in every case, but at 1S the
  TPS63061 input dips below its 2.5 V rated minimum (2.50 V cold start on a 2.8 V cell; 2.38 V with servos stalling 6 A
  on the same 1S pack). Keep 1S cells above 3.0 V under load and power servos from a BEC, never from the 1S pack.
- **Port short at minimum 1S** can brown out the FC (TPS2051C limits at up to 1.05 A). Recovers when the short is removed.
- **U10 thermal pad** has two in-pad GND vias (TI asks for more; no room). Measure U10 temperature at full load on 1S at bring-up.
- **Servo outputs** are 3.3 V logic. Check the servos accept it; feed J17 from a BEC (≤ 8.4 V).
- **2S heli with ESC harness:** feed the FC through J2.1 only, leave J3 unwired, and verify ground return current and servo supply transients per [INSTALL-HELI.md](INSTALL-HELI.md).
- **Gyro alignment:** U7 is on the bottom; set the `*_FLIP` alignment in the configurator and check signs before arming.
- **RPM input:** push-pull 3.3/5 V sources to 10 kHz. Open-collector sensors use PA1's internal pull-up and need ≥ 40 µs
  high per pulse (≤ 6.25 kHz at 25 % duty). Survives 8.4 V on J18 powered or not. ESD: do a ±4 kV contact test at bring-up
  (the stacked worst case simulates 4.13 V transient at PA1). Rotorflight's frequency input accepts < 10 kHz.
- **Sourcing (JLC stock checked 2026-12-06):** U3 AP63203WU-7 (C780769) and U8 MMC5983MA (C404329) had 0 stock: pre-order
  them or use JLC Global Sourcing (U8 may be left unfitted if an external GPS compass is used). D11 SD09-7 and D12
  BZX38450-B3V0X are not in JLC's library: JLC Global Sourcing. Do not accept SD09C-7 for D11 (bidirectional; not
  simulated). U9 BMP388 is Bosch EOL (C779278, 8 837 in stock). Keep the ±2 % B-grade Zener: the C grade
  exceeds PA1's 4.0 V limit by 28 mV in the cold FC-off 8.4 V case. BMP390 fits U9's land if BMP388 is unavailable
  (then Rotorflight needs its BMP388 driver to accept chip ID 0x60).
- **B5819WS / SMF9.0CA** are generic part numbers: let JLC pick a stocked equivalent with the same SOD-323 / SOD-123F pinout.
