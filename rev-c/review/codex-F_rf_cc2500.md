> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** See the pinned Rev C validation run for current evidence.

# FC01 Rev C fab — Section F radio verification

[REPORT.md](<C:/Personal/New folder/codex-junior/F_rf_cc2500/REPORT.md>)

## Scope

U11 CC2500RGPR, Y2 and C49/C50, R37–R39, C43–C48, C51–C56, L3–L5, J16, and their U1 interfaces. Reviewed the supplied `rev-c-fab` netlist, routed PCB, fab BOM and Betaflight target. Both calculation scripts ran with Python 3.12.10. The PCB review found three **MAJOR** layout issues involving the exposed pad, regulator bypass, and supply decoupling.

TI SWRS040C §35 ref. [4] identifies **SWRR016** as the CC2500EM archive. SWRR045 contains the CC1101EM 868/915 MHz design. [TI CC2500 datasheet](https://www.ti.com/lit/ds/symlink/cc2500.pdf) · [TI CC2500EM schematic and BOM](https://www.ti.com/lit/zip/swrr016) · [Epson Y2 datasheet](https://download.epsondevice.com/td/pdf/td_xtal_mhz/TSX-3225_X1E0000210666_en.pdf) · [ST DS12110](https://www.st.com/resource/en/datasheet/stm32h743vi.pdf) · [ST RM0433](https://www.st.com/resource/en/reference_manual/rm0433-stm32h742-stm32h743753-and-stm32h750-value-line-advanced-armbased-32bit-mcus-stmicroelectronics.pdf)

## Checks

| Check | Result | Evidence |
|---|---|---|
| U11 pins 1–7 | PASS | 1 SCLK → `RF_SCK`, 2 SO/GDO1 → `RF_MISO`, 3 GDO2 → `RF_GDO2`, 4 DVDD → `RF_3V3`, 5 DCOUPL → `RF_DCOUPL`, 6 GDO0/ATEST → `RF_GDO0`, 7 CSn → `RF_CS`. TI p. 16 Table 13. |
| U11 pins 8–15 | PASS | 8 XOSC_Q1 → `RF_XQ1`, 9 AVDD → `RF_3V3`, 10 XOSC_Q2 → `RF_XQ2`, 11 AVDD → `RF_3V3`, 12 RF_P → `RF_P`, 13 RF_N → `RF_N`, 14/15 AVDD → `RF_3V3`. TI p. 16 Table 13. |
| U11 pins 16–21 | PASS | 16 analog GND → `GND`, 17 RBIAS → `RF_RBIAS`, 18 DGUARD → `RF_3V3`, 19 digital GND → `GND`, 20 SI → `RF_MOSI`, 21 exposed pad → `GND`. TI pp. 16, 18 Table 13 and Fig. 3, plus the EM schematic. |
| U11.21 PCB grounding | FAIL | Zero GND vias inside the exposed land. Nearest discrete GND via is 3.20 mm from pad center. TI §28 p. 51 calls for several vias and describes the five-via EM pattern. |
| U11.17 RBIAS | PASS | R38.1 → `RF_RBIAS`, R38.2 → `GND`, 56 kΩ ±1% per design/BOM. Matches TI R171, pp. 18–19 Fig. 3 and Table 15. |
| U11.5 DCOUPL net and C48 value | PASS | The 1.6–2.0 V regulator output connects only to C48.1. C48.2 is on `GND`. The BOM’s 100 nF X5R matches TI C51, pp. 16, 18–19. |
| C48 placement | FAIL | C48 is on B.Cu. `RF_DCOUPL` uses 0.64 + 4.93 = **5.57 mm** of planar copper and one through via. C48.2 is 3.77 mm in projection from the nearest discrete GND via. TI §28 p. 51. |
| RF_3V3 decoupling | FAIL | C43–C47 give 1 × 1 µF + 4 × 100 nF. The EM gives 1 × 1 µF + six local parts, 3 × 100 nF and 3 × 220 pF. Both counts exclude DCOUPL. All five board supply capacitors are on B.Cu. TI §7 p. 18, §28 p. 51 and EM schematic/BOM. |
| R37 RF_3V3 feed | WARN | BLM15PX121SN1D connects `+3V3` to `RF_3V3`. Murata lists 120 Ω at 100 MHz, 55 mΩ max DC resistance and 2 A rated. At an assumed 30 mA, the drop is `0.030 × 0.055 = 1.65 mV`. TI lists 21.5 mA typical TX at +1 dBm in Table 4, p. 8. The EM BOM uses BLM15HG102SN1D. [Murata ferrite list, p. 4](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-fb-s-2602.ashx?cvid=20260515010000000000&la=en-sg#page=4) |
| Y2 pinout and ratings | PASS | Y2.1/3 → `RF_XQ1`/`RF_XQ2`, case pads Y2.2/4 → `GND`. Epson p. 1 §§2–3 gives 26 MHz, 16 pF CL, 40 Ω max ESR, ±10 ppm initial tolerance at 25 °C, ±10 ppm over −30 to +85 °C and ±1 ppm first-year aging at 25 °C. TI p. 12 Table 7 allows up to 100 Ω ESR. |
| Y2 fitted load and frequency budget | PASS | With 2–3 pF total parasitic, equal caps need `2 × (16 − 2…3)` = **28…26 pF**. The fitted **27 pF** lands at 16.0 pF effective load with TI’s typical 2.5 pF parasitic. TI §26 p. 50 Table 32 specifies 27 pF for 16 pF CL. The modeled first-year error is **33.81 ppm** against TI’s typical ±40 ppm total figure. |
| FrSky D8/D16 offset margin | UNVERIFIED | Betaflight 4.5.2 decodes to D8 **31.04 kBd GFSK**, 135.42 kHz RX BW, ±31.74 kHz deviation, and default D16 FCC **70.02 kBd GFSK**, 232.14 kHz BW, ±57.13 kHz deviation. D16 LBT is **99.98 kBd 2-FSK**, 232.14 kHz BW, ±69.82 kHz deviation. DN021’s ±10–20 ppm examples apply to its measured 2-FSK/MSK settings. Betaflight scans `FSCTRL0` to `±126 × 26 MHz / 2¹⁴ ≈ ±200 kHz` before storing a bind offset. TI pp. 12, 26–27, 33, 65–68. [TI DN021, pp. 3–5](https://www.ti.com/lit/an/swra181/swra181.pdf) · [Betaflight register tables and bind code](https://github.com/betaflight/betaflight/blob/4.5.2/src/main/rx/cc2500_frsky_shared.c) |
| SPI4 and CS pull-up | PASS | U11.1/2/20 → U1.1/4/5, PE2 SCK, PE5 MISO and PE6 MOSI at AF5. U11.7 → U1.3 PE4 GPIO. R39.1 `+3V3` → R39.2 `RF_CS`, 10 kΩ per BOM. Matches the target. TI Table 13 and Fig. 3, ST DS12110 Fig. 5 and Tables 9–10. |
| GDO0 and GDO2 EXTI | PASS | U11.6 → U1.2 PE3/EXTI3, configured as `RX_SPI_EXTI_PIN`. U11.3 → U1.45 PE15/EXTI15, available in hardware. ST DS12110 Fig. 5 and Table 9, RM0433 pp. 552, 555. |
| J16 feed | PASS | J16.1 center → `RF_ANT`, both J16.2 shell pads → `GND`. Hirose specifies 50 Ω over 0–8 GHz for the fitted U.FL-R-SMT-1(10). The EM uses 50 Ω SMA. [Hirose specification, p. 1](https://www.hirose.com/product/document?clcode=CL0331-0472-2-10&documentid=0000266652&documenttype=SpecSheet&lang=en&productname=U.FL-R-SMT-1%2810%29&series=U.FL) |

**Balun and filter** — All nine nominal values and connections agree with TI SWRS040C pp. 18–19 Fig. 3 and Table 15, and with the SWRR016 EM schematic.

| Check | Result | Evidence |
|---|---|---|
| C51 | PASS | `RF_P`–`RF_P1`, series 100 pF → TI C121, 100 pF. |
| C52 | PASS | `RF_P1`–`GND`, shunt 1.0 pF → TI C122, 1.0 pF. |
| C53 | PASS | `RF_N`–`RF_N1`, series 100 pF → TI C131, 100 pF. |
| C54 | PASS | `RF_N1`–`RF_J`, series 1.0 pF → TI C132, 1.0 pF. |
| C55 | PASS | `RF_J`–`GND`, shunt 1.8 pF → TI C123, 1.8 pF. |
| C56 | PASS | `RF_ANT`–`GND`, shunt 1.5 pF → TI C124, 1.5 pF. |
| L3 | PASS | `RF_P1`–`RF_J`, series 1.2 nH → TI L121, 1.2 nH. |
| L4 | PASS | `RF_N1`–`GND`, shunt 1.2 nH → TI L131, 1.2 nH. |
| L5 | PASS | `RF_J`–`RF_ANT`, series 1.2 nH → TI L122, 1.2 nH. |

**Crystal arithmetic** — `CL = (C49 × C50)/(C49 + C50) + Cstray`. Epson p. 1 §2 gives typical `Cm = 0.00637 pF` and `C0 = 1.69 pF`. Signed pull is `10⁶ × (Cm/2) × [1/(C0 + CL_actual) − 1/(C0 + 16)]` ppm. Nominal caps give 15.5–16.5 pF and +5.24 to −4.95 ppm pull. With 27 pF ±5% and 2–3 pF parasitic, the corners are `25.65/2 + 2 = 14.825 pF` and `28.35/2 + 3 = 17.175 pF`, giving +12.81 to −11.21 ppm. The first-year budget is `10 + 10 + 1 + 12.81 = 33.81 ppm`, or `2440 MHz × 33.81 × 10⁻⁶ = 82.5 kHz` per endpoint. TI’s 40 ppm corresponds to 97.6 kHz. This estimate uses typical motional parameters and Epson’s stated aging condition. [TI SWRA495K, p. 4 Eq. 6](https://www.ti.com/lit/an/swra495/swra495.pdf) · [Murata MLCC list, C49/C50 row](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2608.ashx?cvid=20260827010000000000&la=ja-jp#page=161)

**Modem arithmetic** — For D8, `26 MHz × (256 + 0x39) × 2¹⁰ / 2²⁸ = 31.04 kBd`, `26 MHz / [8 × (4 + 2) × 2²] = 135.42 kHz`, and `26 MHz × (8 + 2) × 2⁴ / 2¹⁷ = 31.74 kHz`. `calc_rf.py` applies the same equations to D16. DN021’s 250 kBd MSK entry gives `140 kHz / (4 × 2440 MHz) ≈ 14.3 ppm` per endpoint for an equal-error pair. Two endpoints at opposite extremes of the modeled 33.81 ppm budget could differ by `2 × 82.5 ≈ 165 kHz` before trim.

## Findings

1. **MAJOR — U11.21 exposed-pad ground.** The pad is on `GND` with zero in-pad vias. The nearest discrete via is 3.20 mm from pad center. TI §28 p. 51 calls for a low-inductance connection under the chip and describes five vias. Add five GND vias inside U11.21 into the ground planes. Coordinate filled/capped or tented construction and paste openings with the fab.
2. **MAJOR — C48 regulator bypass loop.** `U11.5 → RF_DCOUPL → C48.1` has 5.57 mm of planar copper plus a through via. The nearest discrete GND via to C48.2 is 3.77 mm away in projection. Move the existing 100 nF X5R C48 to F.Cu beside U11.5, connect pad 1 directly, and add an adjacent GND via at C48.2 to the same local plane as U11.21. TI Table 15 and §28.
3. **MAJOR — C43–C47 supply bypass count and placement.** U11.4/.9/.11/.14/.15/.18 share `RF_3V3`. C43–C47 are on B.Cu and their ground pads are 2.34–3.08 mm in projection from the nearest discrete GND via. Place 100 nF at pins 4, 11 and 14 and 220 pF X7R at pins 9, 15 and 18 on F.Cu. Feed each supply pin through its local bypass node and use a separate nearby GND via at each return. Put the 1 µF bulk at the local bead feed. The EM uses 0805 X7R for bulk. FC01 uses 0402 X5R. EM schematic/BOM and TI §28.
4. **MINOR — R37 filter substitution and placement.** The fitted bead has ample DC current margin. R37.2 and C43.1 are 24.78 mm apart in projection. Move R37 beside the RF bulk bypass, with R37.1 on `+3V3` and R37.2 on `RF_3V3`. Fit BLM15HG102SN1D for the EM bead choice or qualify the fitted BLM15PX121SN1D with rail-noise and receiver-sensitivity measurements while the converters operate.
5. **MINOR — Y2 load-cap routing.** U11.8→Y2.1 and U11.10→Y2.3 are 4.32 and 2.75 mm on F.Cu. The paths to C49.1 and C50.1 are 6.96 and 7.02 mm of planar copper, with two layer changes to C50.1. Keep 27 pF as the starting value. Move C49/C50 beside Y2.1/.3, route both oscillator loads on F.Cu with short returns, and select the final capacitance from measured carrier pull. TI §§26 and 28.

## Open questions

- Measure Y2 parasitics, startup margin and untrimmed carrier error across −10 to +60 °C. Check D8 and D16 bind offset and packet-error sensitivity at hot and cold with a representative transmitter.
- Measure assembled J16 return loss, conducted receiver sensitivity and RF_3V3 noise on USB and battery power. These measurements cover the fab stackup, ground returns and antenna launch.
- Local manufacturer copies of the TI, Epson and ST references and the Murata MLCC list are in `datasheets/`. The Murata bead list and Hirose specification were verified on their manufacturer sites. Direct local downloads of those two PDFs failed.