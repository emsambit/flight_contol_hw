# FC-01 Rev C: flight controller specification (draft for review)

Rev C turns FC-01 from a 5 V bench sensor/logging board (Rev B) into a flight controller for a **sub-250 g helicopter** (also usable on multirotors).

**Status (2026-12-01):** the schematic is done and checked. ERC has 0 violations, and DRC with schematic parity has 0 violations and 0 parity issues. Every one of the 108 parts has a footprint with its nets assigned. **Not placed or routed yet:** the starter PCB has the outline, layers and holes, with all parts staged beside the board. See `README.md`.

- Items marked **DECIDE** need your answer before the schematic starts.
- Items marked **VERIFY** must be checked against the part's datasheet when the part is placed.

## 1. Requirements (from you, 2026-12-01)

| Item | Requirement |
|---|---|
| Airframe | Sub-250 g helicopter; multirotor (quad/hex/octo) support as well |
| Battery | 1S or 2S LiPo only: 3.0–8.4 V (design range **2.8–9.0 V**) |
| Mounting | 30.5 × 30.5 mm, M3 (Ø3.2 mm holes). Board 36 × 36 mm |
| Outputs | 8 timer channels: DShot (incl. bidirectional/RPM telemetry) or PWM. Heli: main ESC, tail ESC/servo, 3–4 swash servos |
| Ports | RC receiver UART; GPS + compass; ESC telemetry + battery current/voltage; MicroSD; buzzer |

## 2. What carries over from Rev B

STM32H743VIT6 (LQFP-100), ICM-42688-P, BMP390, MMC5983MA, W25Q128 (16 MB), USB-C (USBLC6-2SC6 ESD), SWD + SWO, debug UART, reset/BOOT buttons, status LEDs, the AP63203 3.3 V buck (now fed from 5 V).

### Changes forced by Rev B findings
- **IMU moves from I²C to its own SPI bus** (SPI2). It keeps INT1 on PC4, so the gyro can run at 8 kHz or more.
- **Crystal added:** 8 MHz HSE on PH0/PH1, plus optional 32.768 kHz LSE on PC14/PC15 for log timestamps.
- **Sensor interrupts wired:** MMC5983MA INT, BMP390 INT.
- **Standard 30.5 mm mounting**, replacing Rev B's ad-hoc holes.
- **USB D+/D− routed as a 90 Ω differential pair** on one layer, with U2 placed beside J1.

## 3. Power tree (1S–2S)

```
Battery 2.8-9.0 V ─► J3 pads (VBAT_IN) ─┬─► Q1 P-FET (+D7 10 V gate Zener) ─► VBAT ─► D1 TVS ─┬─► U10 TPS63061 ─► +5V: RC Rx, GPS, UART8, buzzer
                                        │                                                       │                   └─► D8 ─┐
                                        │                                                       └─► VBAT divider ─► PC0    ├─► REG3V3_IN ─► U3 AP63203 ─► +3V3
                                        │                                     USB VBUS ─► D2 ──────────────────────────────┘   (MCU, sensors, SD, flash, CC2500)
                                        └─► J17 BAT+ ═(link or external BEC)═► SERVO+ (own heavy path, 2 x 22 uF + D6 TVS) ─► servo pads J11-J14
```

- **Why buck-boost:** a 1S cell (3.0–4.2 V) sits below 5 V, and a 2S pack (up to 8.4 V) sits above it.
  - A buck alone (like Rev B) can't make 5 V on 1S.
  - A boost alone can't regulate on 2S.
  - **Chosen: TI TPS63061DSCR**, the fixed-5 V version of the TPS6306x. The TPS63070 has no KiCad library part; the TPS63061 does, and it needs no feedback divider.
  - Datasheet SLVSA92C: VIN 2.5–12 V, 2.4 MHz, 2.25 A average switch current limit, **2 A at 5 V in buck mode, 1.3 A at 5 V in boost mode (VIN > 4 V)**.
  - Application parts: 1.0 µH XFL4020-102, 2 × 10 µF input, 3 × 22 µF output, 100 nF on VAUX.
  - PS/SYNC is tied high (forced PWM) for low ripple on the GPS/receiver rail.
  - **VERIFY:** boost current below 4 V input (a 1S pack under load). USB no longer back-feeds +5V (see §6b).
- **3.3 V:** AP63203 fed from REG3V3_IN, a diode-OR of +5V (D8) and USB VBUS (D2). Its 3.8 V minimum input is met, and its behaviour is already characterised in `rev-b-candidate/sim/power_path`.
- **Input protection:** P-FET ideal-diode style reverse-polarity protection (a Schottky drop is too costly at 1S), plus a TVS sized for 9 V working voltage. Re-use the Rev B RC snubber idea on the input. **VERIFY** with the power-path simulation once parts are chosen.
- **Servo rail (revised 2026-12-03, see §6b):**
  - Servos have their **own heavy path from the battery pads (J17)**. Servo current never flows through Q1, the 5 V converter's input or the JST-SH ESC harness.
  - J17 ships **unlinked**: link BAT+ → SERVO+ for HV servos on the battery, or feed an external servo BEC into SERVO+.
  - The +5 V servo option is removed.
- **5 V load budget (estimate):** RC receiver 0.1 A + GPS 0.1 A + 3.3 V rail ~0.35 A (at 5 V: ~0.25 A) + buzzer 0.05 A = **~0.5 A**, excluding servos.

## 4. STM32H743VIT6 pin map (LQFP-100)

Every function below was checked against the STM32H743 datasheet (DS12110 Rev 11, Table 9 pin definitions and the alternate-function tables, local copy in `datasheets/`). None of them collide with the Rev B assignments that carry over.

| Function | Pins | Peripheral / AF | Notes |
|---|---|---|---|
| Motor/servo 1–4 | PE9, PE11, PE13, PE14 | TIM1 CH1–CH4 (AF1) | Group A: ESCs (DShot/bidir DShot) |
| Motor/servo 5–8 | PD12, PD13, PD14, PD15 | TIM4 CH1–CH4 (AF2) | Group B: servos (PWM 50–560 Hz). Separate timer, so its rate is independent of group A |
| IMU (ICM-42688-P) | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 CS, PC4 INT1 | SPI2 (AF5) | Dedicated bus |
| RC receiver | PC6 TX, PC7 RX | USART6 (AF7) | CRSF/ELRS full duplex; SBUS uses the H7's internal RX inversion (no inverter part) |
| GPS | PD1 TX, PD0 RX | UART4 (AF8) | |
| GPS compass | PB10 SCL, PB11 SDA | I2C2 (AF4) | External bus, separate from the on-board sensors |
| ESC telemetry | PE7 RX (PE8 TX spare) | UART7 (AF7) | KISS/BLHeli telemetry |
| Spare UART (VTX/telemetry) | PE0 RX, PE1 TX | UART8 | |
| Debug UART | PA2 TX, PA3 RX | USART2 | Unchanged from Rev B |
| ESP32-C3 link | PD8 TX, PD9 RX | USART3 | Only if the ESP32 stays (see §6) |
| On-board sensors | PB6 SCL, PB7 SDA | I2C1 | BMP390, MMC5983MA (TMP117 optional) |
| Baro / mag interrupts | PE12 (BMP390 INT), PE10 (MMC5983MA INT) | EXTI | |
| Log flash | PA4 CS, PA5, PA6, PA7 | SPI1 | Unchanged from Rev B |
| MicroSD | PC8 D0, PC9 D1, PC10 D2, PC11 D3, PC12 CK, PD2 CMD, PD3 card-detect | SDMMC1 (AF12) | 4-bit |
| Battery voltage | PC0 | ADC123_INP10 | Divider for 9 V full scale |
| Battery current | PC1 | ADC123_INP11 | From the ESC current-sense pin (scale set in firmware) |
| Buzzer | PD11 | GPIO → N-MOSFET low-side driver | 5 V passive or active buzzer |
| USB | PA11 DM, PA12 DP, PA9 VBUS sense | OTG_FS | Unchanged |
| SWD | PA13, PA14, PB3 SWO | | Unchanged |
| Status LED | PA0 | | Unchanged |
| **On-board RC receiver (CC2500)** | PE2 SCK, PE5 MISO, PE6 MOSI, PE4 CS, PE3 GDO0 (EXTI), PE15 GDO2 | SPI4 (AF5) | Betaflight `RX_SPI` (FrSky D8/D16, SFHSS, Redpine). PE2 = SPI4_SCK checked in DS12110 Table 9 |
| HSE / LSE | PH0/PH1, PC14/PC15 | | 8 MHz crystal; 32.768 kHz optional |

There are about 20 unused pins left for expansion (e.g. PA8, PA15, PB0, PB1, PB4, PB5, PE2–PE6).

## 5. Connectors (JST-SH 1.0 mm unless noted)

| Connector | Pins |
|---|---|
| ESC | 8-pin: VBAT, GND, CUR, TLM, M1, M2, M3, M4 (common 4-in-1 / heli ESC pinout) |
| Outputs 5–8 / servos | 3-pin 1.27 or 2.54 mm headers or pads: SIG, SERVO+, GND × 4. **DECIDE** header vs solder pads (weight) |
| RC receiver | 4-pin: 5V, GND, RX, TX |
| GPS | 6-pin: 5V, GND, TX, RX, SCL, SDA |
| Spare UART | 4-pin: 5V, GND, RX, TX |
| Buzzer | 2 pads: BZ+, BZ− |
| USB-C, SWD (Tag-Connect footprint instead of a header, to save space), MicroSD push-push socket | |

## 6. Decisions (answered 2026-12-01)

1. **ESP32-C3 module: dropped.** Telemetry comes from the receiver (ELRS) or UART8. USART3 (PD8/PD9) is free.
2. **Servo rail: battery or external BEC** (originally "selectable VBAT/5 V via JP1"; **superseded by the 2026-12-03 review, see §6b**). JP1 and the 5 V option are removed. Servo power now comes from J17 (BAT+ / SERVO+ / GND).
3. **INA226: dropped.** Battery voltage now comes from the VBAT divider on PC0 and current from the ESC on PC1. TMP117 kept.
4. **Servos and outputs: solder pads.**
   - J10: M1–M4 + GND (M1–M4 are also on the ESC connector J2).
   - J11–J14: M5–M8, each as SIG / SERVO_V / GND.
   - J3: battery leads. J5: debug UART. J15: buzzer.

## 6b. External design review (2026-12-03) and resolutions

The review covered `main` at `3933e5d`. I re-checked every finding against the netlist and datasheets (TPS63061 SLVSA92C, AO3401A, CC2500 SWRS040C, STM32H743 DS12110). All findings were confirmed and fixed as follows.

| # | Finding | Resolution in the schematic |
|---|---|---|
| P1 | Servo current shared Q1/JP1/VBAT with the 5 V converter input. TPS63061 has 300 mV headroom above its 2.5 V minimum at a 2.8 V floor, and 1.3 A boost only above 4 V input. Servo stalls could reset the FC. **Worse than stated:** about 3–4 A through the AO3401A (≤ 85 mΩ at VGS −2.5 V, 125 °C/W) would overheat it | **J17 BAT+ / SERVO+ / GND heavy pads: servo current goes from the battery pads straight to the servo bus.** It does not pass through Q1, U10's input or the JST-SH harness. The +5 V servo option and JP1 are removed. SERVO_V has 2 × 22 µF and its own TVS D6 |
| P1 | Q1 VGS exposed. The gate is held at GND, so VBAT spikes up to the SMF9.0CA clamp (~15.4 V) exceed the AO3401A's ±12 V. U10 operates to 12 V (17 V abs max) | **D7 BZT52C10S** from gate to source clamps \|VGS\| ≈ 10 V, with current limited by the existing 10 k. Hot-plug and load-release still need scoping |
| P1 | USB via D2 charged 76 µF on +5V, back-fed U10's output and powered the external ports | **USB now feeds only REG3V3_IN** (D2 from VBUS, D8 from +5V; diode-OR into U3). At attach USB sees only C11 (10 µF, the USB 2.0 limit). There is no path into +5V or U10. USB powers the MCU, sensors, logging and CC2500 only; J7/J8/J9 and the buzzer are unpowered on USB alone |
| P2 | ESC current sense had no attenuation or input protection | **R5 5.6 k / R6 10 k divider (× 0.641)**: a 0–5 V ESC output becomes ≤ 3.21 V. **D9 BAT54WS clamps to 3.3 V**, and the 5.6 k limits current when the FC is unpowered. Betaflight current scale = ESC mV/A × 0.641 |
| — | MMC5983MA: local 1 µF VDD and ≥ 10 µF *effective* on CAP | 1 µF added. CAP capacitor changed to **22 µF 0805** (≈ 11 µF after DC bias) |
| — | SD clock series resistor | **R21 22 Ω** between PC12 and the socket |
| — | Servo idle level during reset | **100 k pull-downs on M5–M8**, so servos see "no pulse" while the MCU is in reset |
| — | Heli firmware | Use **Rotorflight** (heli-specific Betaflight fork) for the helicopter; Betaflight config stays for multirotors |
| added | 2S on standard (4.8–6 V) servos would destroy them | J17 ships unlinked; the silkscreen and README must warn: never link BAT+ → SERVO+ on 2S unless the servos are HV-rated |
| added | J2 pin 1 (JST-SH, ~1 A per contact) must not carry servo current | **The battery must enter through J3**. J2's VBAT pin is then only a sense/feed for the FC (< 1 A) |

Open after this review: hot-plug/load-release scoping of VBAT and Q1 VGS; the servo load-step bench gate (cold start and repeated servo steps at minimum 1S, logging VBAT, +5V, +3V3 and NRST); and the crystal part numbers. These need hardware or layout.

## 6a. On-board 2.4 GHz receiver (added 2026-12-02)

**TI CC2500** (U11) on SPI4, replacing the need for a separate receiver. The RC UART (J7) stays as an alternative for ELRS/CRSF.

- **Circuit:** exactly the CC2500 datasheet (SWRS040C) Figure 3 / Table 15 reference.
  - **Balun:** C121/C131 100 pF DC blocks; C122/C132 1.0 pF; L121/L131 1.2 nH.
  - **LC filter:** C123 1.8 pF, L122 1.2 nH, C124 1.5 pF.
  - **Crystal and bias:** 26 MHz crystal with 27 pF load caps, R171 56 k, C51 100 nF on DCOUPL.
  - Netlist checked node by node against the figure.
- **Supply:** a ferrite plus 1 µF + 4 × 100 nF form an isolated RF_3V3 rail. CS has a 10 k pull-up so the radio stays deselected during MCU boot.
- **Antenna:** u.FL (J16), for a 2.4 GHz dipole/whip pigtail.
- **Range:** with no PA/LNA (CC2500 alone, about +1 dBm output) expect roughly park-flyer range, typically a few hundred metres line-of-sight. That suits a sub-250 g heli flown nearby.
- **PA/LNA (RFX2401C) not added:** its datasheet couldn't be retrieved, so no unverified pinout was put in the design. Adding it later means:
  - a TXEN/RXEN pair on two spare GPIOs (Betaflight `RX_SPI_CC2500_TX_EN` / `LNA_EN`);
  - the PA placed between the balun output (RF_ANT) and the u.FL.
- **Layout rules for this block (critical):**
  - CC2500 exposed pad stitched to ground with vias.
  - Balun and filter parts compact and symmetric, right at RF_P/RF_N.
  - 50 Ω coplanar-waveguide-with-ground feed to the u.FL.
  - No other traces under the RF section; ground-via fence around it.
  - Crystal next to pins 8/10.
- **VERIFY:** the crystal's load capacitance (CL) must suit the 27 pF caps (the TI reference used an NDK AT-41CD2); frequency tolerance should be ≤ ±10 ppm for FrSky protocols.

## 7. Next steps

1. ~~Decisions~~ Done.
2. ~~Schematic~~ Done. It's generated by `tools/gen_revc.py`; ERC 0, schematic parity 0.
3. **Layout in the KiCad GUI.** Place the staged parts inside the 36 × 36 mm outline (both sides), then route.
   - Use the interactive router for the USB pair (90 Ω differential) and the IMU/SPI area.
   - Add thermal vias under U10.
   - Run DRC until it reports 0 unconnected.
4. Re-run the power-path simulation with the TPS63061 and 1S/2S inputs. The key cases are cold start at minimum 1S and repeated servo load steps (servos on J17), capturing VBAT, +5V, +3V3 and NRST.
5. Confirm the **ESC connector pinout (J2: 1 VBAT, 2 GND, 3 CUR, 4 TLM, 5–8 M1–M4) against your ESC's harness.** There is no universal standard.
6. Confirm the crystal (8 MHz, CL 10 pF assumed, 12 pF load caps) and the TVS clamp level against the TPS63061 absolute maximum.
