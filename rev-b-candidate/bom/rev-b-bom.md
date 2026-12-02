# FC-01 Rev B: bill of materials (proposed part numbers)

This was generated from `kicad/FC01-RevA.kicad_sch` (KiCad 10.0.8 `sch export bom`) on 2026-12-01.

- **Bold MPNs are proposals added here.** They are not yet in the schematic's MPN fields.
- Proposals were chosen for voltage rating and DC-bias margin. **Stock, lead time and lifecycle have not been checked.** Confirm each one with the assembler, then copy it into the schematic MPN field.
- Plain MPNs came from the schematic.

## Passives

| Refs | Qty | Value | Footprint | MPN | Notes |
|---|---|---|---|---|---|
| C1–C5, C9, C11, C14–C17, C21–C24, C26, C29, C30 | 18 | 100 nF | 0603 | **Murata GRM188R71H104KA93D** | 50 V X7R. C29 is the buck BST capacitor, which needs at least 10 V |
| C6, C12, C20, C27, C31 | 5 | 10 µF | 0805 | **Murata GRM21BR61E106KA73L** | 25 V X5R. **C12 sees VIN_5V hot-plug transients, so it must be ≥ 10 V.** 25 V also keeps more capacitance under DC bias |
| C7, C8, C18 | 3 | 2.2 µF | 0603 | **Murata GRM188R61A225KE34D** | 10 V X5R. C7/C8 are the STM32 VCAP capacitors (low ESR required, see AN4938) |
| C10, C25 | 2 | 1 µF | 0603 | **Murata GRM188R61C105KA93D** | 16 V X5R |
| C13, C28 | 2 | 22 µF | 0805 | **Murata GRM21BR61A226ME44L** | 10 V X5R, buck output on the 3.3 V rail. About 50 % capacitance remains at 3.3 V; the simulation assumed 11 µF each |
| C19 | 1 | 10 nF | 0603 | **Murata GRM188R71H103KA01D** | 50 V X7R |
| C32 | 1 | 22 µF 16 V | 1206 | GRM31CR61C226ME15L | **New:** VIN_5V RC snubber (bottom side) |
| R1 | 1 | Ferrite 120 Ω @ 100 MHz | 0603 | BLM18PG121SN1D | VDD_3V3 → VDDA filter (design review 2026-12-02) |
| R4, R5 | 2 | 0 Ω | 0603 | **Yageo RC0603JR-070RL** | |
| R2, R3, R13, R16–R20 | 8 | 10 k | 0603 | **Yageo RC0603FR-0710KL** | 1 % |
| R6, R7 | 2 | 5.1 k 1 % | 0603 | **Yageo RC0603FR-075K1L** | USB-C CC Rd resistors (1 % is required) |
| R8 | 1 | 15 k 1 % | 0603 | **Yageo RC0603FR-0715KL** | VBUS sense divider |
| R9 | 1 | 22 k 1 % | 0603 | **Yageo RC0603FR-0722KL** | VBUS sense divider |
| R10 | 1 | 0.05 Ω 1 % | 1206 | WSL1206R0500FEA | INA226 shunt |
| R11, R12 | 2 | 4.7 k | 0603 | **Yageo RC0603FR-074K7L** | I²C pull-ups |
| R14, R15 | 2 | 1 k | 0603 | **Yageo RC0603FR-071KL** | LED resistors |
| R33 | 1 | 0.47 Ω 1 % | 1206 | RC1206FR-070R47L | **New:** VIN_5V RC snubber (bottom side). About 0.2 mJ per plug-in; 1206 for pulse margin |
| L1 | 1 | 3.9 µH | XAL4020 | XAL4020-392MEC | AP63203 datasheet Table 2 value for 3.3 V out (was 2.2 µH) |
| F1 | 1 | 1.1 A PPTC | 1812 | MF-MSMF110/16X-2 | |

## Semiconductors, switches, connectors

| Refs | Qty | Value | MPN | Notes |
|---|---|---|---|---|
| D1 | 1 | Green LED 0603 | **Würth 150060GS75000** | |
| D2 | 1 | Amber LED 0603 | **Würth 150060AS75000** | |
| D3 | 1 | SS34 | SS34 (e.g. **Vishay SS34-E3/57T**) | 40 V 3 A Schottky, SMA |
| D4 | 1 | B5819WS | B5819WS | 40 V 1 A Schottky, SOD-323: USB VBUS → VIN_5V (design review 2026-12-02) |
| U1 | 1 | | STM32H743VIT6 | |
| U2 | 1 | | USBLC6-2SC6 | Bottom side |
| U3 | 1 | | AP63203WU-7 | |
| U4 | 1 | | TMP117AIDRVR | Exposed pad not pasted (per TI) |
| U5 | 1 | | INA226AIDGSR | |
| U6 | 1 | | W25Q128JVSIQ | Bottom side |
| U7 | 1 | | ICM-42688-P | |
| U8 | 1 | | MMC5983MA | Confirm pin-1 orientation at assembly |
| U9 | 1 | | BMP390 | |
| U10 | 1 | | ESP32-C3-MINI-1-N4X | |
| SW1, SW2 | 2 | | PTS645SL43SMTR92 LFS | |
| J1 | 1 | USB-C | USB4105-GF-A | |
| J2 | 1 | SWD 2×5 1.27 mm SMD | **Samtec FTSH-105-01-L-DV-K** (proposed) | Check the land pattern against the generic `PinHeader_2x05_P1.27mm_Vertical_SMD` footprint |
| J3, J4, J5 | 3 | 1×3 / 1×5 / 1×2 2.54 mm SMD | **TBD** | Needs an SMD single-row header with alternating pads that matches the `…_Vertical_SMD_Pin1Left` footprints. Choose with the assembler |
| TP1–TP9 | 9 | Test pads | — | Bare copper pads, not placed |
| H1–H4 | 4 | M2 NPTH | — | Board-only footprints, not in the BOM |

## Assembly notes

- **22 parts on the bottom side:** C1–C11, C16, C19, C32, R2, R4, R5, R13, R19, R33, U2, U6.
  - R19 moved to the bottom in the Rev B DRC fix.
  - C32 and R33 are the new snubber.
- LGA parts (U7, U8, U9) need the stencil review called out in `prototype-review/validation/release-review.md`.
