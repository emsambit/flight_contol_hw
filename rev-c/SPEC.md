# FC-01 Rev C: flight controller specification (draft for review)

Rev C turns FC-01 from a 5 V bench sensor/logging board (Rev B) into a flight controller for a **sub-250 g helicopter** (also usable on multirotors).

**Status (2026-12-06, branch `rev-c-fab`):** fabrication pass. The frozen Rev C schematic has **155 electrical reference designators** (excluding KiCad power symbols and flags). The PCB has **159 footprints** (including H1–H4 mounting holes), and the BOM and CPL each cover **144 unique assembly references**. The 11 schematic references outside the BOM/CPL are wire pads, the Tag-Connect footprint and test points (J3, J4, J5, J10, J15, J17, J18, TP1–TP4). Counts describe the fabrication snapshot. [Count basis](requirements/REQUIREMENTS.md#source-key). ERC 0 was reported for that snapshot. The board grew to 40 × 40 mm on the same 30.5 mm hole pattern, was re-placed and re-routed on 6 layers, and has a defined JLC stackup. See §8 for the changes and `ROUTING-STATUS.md` for the checks.

- Items marked **DECIDE** need your answer before the schematic starts.
- Items marked **VERIFY** must be checked against the part's datasheet when the part is placed.

## 1. Requirements (from you, 2026-12-01)

| Item | Requirement |
|---|---|
| Airframe | Sub-250 g helicopter; multirotor (quad/hex/octo) support as well |
| Battery | 1S or 2S LiPo only: 3.0–8.4 V (design range **2.8–9.0 V**) |
| Mounting | 30.5 × 30.5 mm, M3 (Ø3.2 mm holes). Board 40 × 40 mm (was 36 × 36; grown 2026-12-06 to fit the parts) |
| Outputs | 8 timer channels: DShot (incl. bidirectional/RPM telemetry) or PWM. Heli: main ESC, tail ESC/servo, 3–4 swash servos |
| Ports | RC receiver UART; GPS + compass; ESC telemetry + battery current/voltage; MicroSD; buzzer |

## 2. What carries over from Rev B

STM32H743VIT6 (LQFP-100), ICM-42688-P, BMP388, MMC5983MA, W25Q128 (16 MB), USB-C (USBLC6-2SC6 ESD), SWD + SWO, debug UART, reset/BOOT buttons, status LEDs, the AP63203 3.3 V buck (fed from a USB VBUS / +5V diode-OR).

> **Open owner decision D-15 (reset control):** the 35d6a54 design has a BOOT0 button only (SW1). NRST has R9 10 kΩ / C27 100 nF and is reachable on J4 pin 3 (Tag-Connect). There is no reset button. This sentence stays as written until the owner decides between adding a reset button and amending this text.

### Changes forced by Rev B findings
- **IMU moves from I²C to its own SPI bus** (SPI2). It keeps INT1 on PC4, so the gyro can run at 8 kHz or more.
- **Crystal added:** 8 MHz HSE on PH0/PH1, plus optional 32.768 kHz LSE on PC14/PC15 for log timestamps. *(Open owner decision D-09: in the 35d6a54 design PC14/PC15 are unconnected, and there are no LSE crystal or load-capacitor footprints.)*
- **Sensor interrupts wired:** MMC5983MA INT, BMP388 INT.
- **Standard 30.5 mm mounting**, replacing Rev B's ad-hoc holes.
- **USB D+/D− routed as a 90 Ω differential pair** on one layer, with U2 placed beside J1.

## 3. Power tree (1S–2S)

```
Battery 2.8-9.0 V ─► J3 (VBAT_IN) ─┬─► Q1 ─► protected VBAT ─┬─► U10 ─► +5V ─┬─► U3 ─► +3V3
   D10 TVS (SMF9.0CA) ◄─────────────┤                        │                ├─► U13 TPS2051C 0.5 A switch ─► +5V_PORTS ─► RC Rx, GPS, UART8
                                    │                        │                └─► buzzer
                                    │                        ├─► D1 TVS to GND
                                    │                        └─► VBAT divider ─► PC0
                                    └─► J2 pin 1 (ESC VBAT sense/feed)
Servo BEC or battery lead ─► J17 (SERVO+, GND) ─► SERVO_V ─► J11–J14 pin 2, C15/C16, D6 TVS
```

- **Why buck-boost:** a 1S cell (3.0–4.2 V) sits below 5 V, and a 2S pack (up to 8.4 V) sits above it.
  - A buck alone (like Rev B) can't make 5 V on 1S.
  - A boost alone can't regulate on 2S.
  - **Chosen: TI TPS63061DSCR**, the fixed-5 V version of the TPS6306x. The TPS63070 has no KiCad library part; the TPS63061 does, and it needs no feedback divider.
  - Datasheet SLVSA92C: VIN 2.5–12 V, 2.4 MHz, 2.25 A average switch current limit, **2 A at 5 V in buck mode, 1.3 A at 5 V in boost mode (VIN > 4 V)**.
  - Application parts: 1.0 µH XFL4020-102, C5/C6 at 22 µF nominal each on protected VBAT, 3 × 22 µF nominal at the output, and 100 nF on VAUX. See the capacitance note below §8.
  - PS/SYNC is tied high (forced PWM) for low ripple on the GPS/receiver rail.
  - **VERIFY:** boost current below 4 V input under load.
- **3.3 V:** AP63203 input REG3V3_IN is a diode-OR (D2, D8: B5819WS) of USB VBUS and the battery-powered +5 V. USB alone runs the 3.3 V domain; the 5 V rail, 5 V ports and buzzer need the battery. USB sees only C12 (10 µF) at attach. 3.3 V load ≤ 0.42 A draws about 0.35 A from VBUS; at 4.40 V minimum VBUS the AP63203 input stays above 3.9 V.
- **Input protection:** P-FET ideal-diode style reverse-polarity protection (a Schottky drop is too costly at 1S), plus a TVS sized for 9 V working voltage. Re-use the Rev B RC snubber idea on the input. **VERIFY** with the power-path simulation once parts are chosen.
- **Servo rail (revised 2026-12-03, see §6b):**
  - Servos have their **own supply input, J17 (SERVO+, GND)**, wired by the builder: an external servo BEC, or a battery lead for HV servos. J17 feeds the servo positive rail directly, bypassing Q1 and U10. Servo and FC grounds are common, so the installation still has to meet the J2 return-current limit (§6b).
  - J17 sits beside the servo outputs. The 2026-12-06 fabrication snapshot uses two wire pads: SERVO+ (SERVO_V) and GND. Use a BEC matched to the installed servos, or a battery within their ratings.
  - The +5 V servo option is removed.
- **5 V load budget (estimate):** RC receiver 0.1 A + GPS 0.1 A + 3.3 V rail ~0.35 A (at 5 V: ~0.25 A) + buzzer 0.05 A = **~0.5 A**, excluding servos.

## 4. STM32H743VIT6 pin map (LQFP-100)

Every function below was checked against the STM32H743 datasheet (DS12110 Rev 11, Table 9 pin definitions and the alternate-function tables, local copy in `datasheets/`). None of them collide with the Rev B assignments that carry over.

| Function | Pins | Peripheral / AF | Notes |
|---|---|---|---|
| Motor/servo 1–4 | PE9, PE11, PE13, PE14 | TIM1 CH1–CH4 (AF1) | Group A: ESCs (DShot/bidir DShot) |
| Motor/servo 5–7 | PD12, PD13, PD14 | TIM4 CH1–CH3 (AF2) | Shared cyclic servo rate |
| Motor/servo 8 | PA15 | TIM2 CH1 (AF1) | Independent tail servo PWM rate |
| IMU (ICM-42688-P) | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 CS, PC4 INT1 | SPI2 (AF5) | Dedicated bus |
| RC receiver | PC6 TX, PC7 RX | USART6 (AF7) | CRSF/ELRS full duplex; SBUS uses the H7's internal RX inversion (no inverter part) |
| GPS | PD1 TX, PD0 RX | UART4 (AF8) | |
| GPS compass | PB10 SCL, PB11 SDA | I2C2 (AF4) | External bus, separate from the on-board sensors |
| ESC telemetry | PE7 RX (PE8 TX spare) | UART7 (AF7) | KISS/BLHeli telemetry |
| Spare UART (VTX/telemetry) | PE0 RX, PE1 TX | UART8 | |
| Debug UART | PA2 TX, PA3 RX | USART2 | Unchanged from Rev B |
| ESP32-C3 link | PD8 TX, PD9 RX | USART3 | Only if the ESP32 stays (see §6) |
| On-board sensors | PB6 SCL, PB7 SDA | I2C1 | BMP388, MMC5983MA (TMP117 optional) |
| Baro / mag interrupts | PE12 (BMP388 INT), PE10 (MMC5983MA INT) | EXTI | |
| Governor RPM input | PA1 (J18, via D11/R40/D12/C59) | TIM5_CH2 input capture (AF2) | Rotorflight `resource FREQ 1 A01`; ArduPilot RPM GPIO |
| Log flash | PA4 CS, PA5, PA6, PA7 | SPI1 | Unchanged from Rev B |
| MicroSD | PC8 D0, PC9 D1, PC10 D2, PC11 D3, PC12 CK, PD2 CMD, PD3 card-detect | SDMMC1 (AF12) | 4-bit |
| Battery voltage | PC0 | ADC123_INP10 | 41.2 kΩ/10 kΩ divider (1/5.12), 16.9 V full scale |
| Battery current | PC1 | ADC123_INP11 | From the ESC current-sense pin (scale set in firmware) |
| Buzzer | PB0 | TIM3_CH3 → AO3400A low-side driver | 5 V passive (PWM tone) or active buzzer. Moved from PD11, which has no timer output |
| USB | PA11 DM, PA12 DP, PA9 VBUS sense | OTG_FS | Unchanged |
| SWD | PA13, PA14, PB3 SWO | | Unchanged |
| Status LED | PA0 | | Unchanged |
| **On-board RC receiver (CC2500)** | PE2 SCK, PE5 MISO, PE6 MOSI, PE4 CS, PE3 GDO0 (EXTI), PE15 GDO2 | SPI4 (AF5) | Betaflight `RX_SPI` (FrSky D8/D16, SFHSS, Redpine). PE2 = SPI4_SCK checked in DS12110 Table 9 |
| HSE / LSE | PH0/PH1, PC14/PC15 | | 8 MHz crystal; 32.768 kHz optional (D-09 open, see §2) |

There are about 20 unused pins left for expansion (e.g. PA8, PB1, PB4, PB5, PD11).

## 5. Connectors (JST-SH 1.0 mm unless noted)

**Direction convention:** signal names are given from the **FC's point of view**. RX is an input to the FC and connects to the peripheral's TX. TX is an FC output and connects to the peripheral's RX. Pins are listed in order from pin 1.

| Connector | Pins |
|---|---|
| ESC | 8-pin: VBAT, GND, CUR, TLM, M1, M2, M3, M4 (common 4-in-1 / heli ESC pinout) |
| Outputs 5–8 / servos | 3-pin 1.27 or 2.54 mm headers or pads: SIG, SERVO+, GND × 4. **DECIDE** header vs solder pads (weight). *Open owner decision D-08. The 35d6a54 design fits 2.54 mm THT headers (TSW-103-07-L-S) at J11–J14, which conflicts with §6 item 4.* |
| RC receiver | 4-pin: 5V, GND, RX, TX |
| GPS | 6-pin: 5V, GND, RX, TX, SCL, SDA (corrected 2026-12-08 to the FC-view convention. J8 pin 3 is GPS_RX on PD0 and pin 4 is GPS_TX on PD1) |
| Spare UART | 4-pin: 5V, GND, RX, TX |
| Buzzer | 2 pads: BZ+, BZ− |
| USB-C, SWD (Tag-Connect footprint instead of a header, to save space), MicroSD push-push socket | |

### Harness naming table (proposed, part of the D-12 approval package)

The pin nets come from the 35d6a54 design (`design.json`). Direction is from the FC's point of view: in = into the FC, out = from the FC, pwr = power.

| Ref | Pin | FC net | Dir | Mates with (peripheral side) |
|---|---|---|---|---|
| J2 ESC | 1 / 2 | VBAT_IN / GND | pwr | ESC battery sense or FC feed / ESC GND (contact limit §6b) |
| J2 ESC | 3 / 4 | ESC_CUR / ESC_TLM | in / in | ESC current-sense output (0–5 V) / ESC telemetry TX (UART7 RX, PE7) |
| J2 ESC | 5–8 | M1–M4 | out | ESC signal inputs 1–4 |
| J3 BAT | 1 / 2 | VBAT_IN / GND | pwr | Battery + / − |
| J7 RC | 1 / 2 / 3 / 4 | +5V_PORTS / GND / RC_RX / RC_TX | pwr / pwr / in / out | Receiver 5V / GND / receiver TX / receiver RX |
| J8 GPS | 1 / 2 / 3 / 4 | +5V_PORTS / GND / GPS_RX / GPS_TX | pwr / pwr / in / out | GPS 5V / GND / GPS TX / GPS RX |
| J8 GPS | 5 / 6 | I2C2_SCL / I2C2_SDA | out / bidir | Compass SCL / SDA |
| J9 UART8 | 1 / 2 / 3 / 4 | +5V_PORTS / GND / UART8_RX / UART8_TX | pwr / pwr / in / out | Device 5V / GND / device TX / device RX |
| J5 debug | 1 / 2 / 3 | GND / UART2_TX / UART2_RX | pwr / out / in | Adapter GND / adapter RX / adapter TX |
| J10 | 1–4 / 5 | M1–M4 / GND | out / pwr | ESC signals (pads) |
| J11–J14 | 1 / 2 / 3 | M5–M8 / SERVO_V / GND | out / pwr out / pwr | Servo signal / servo + / servo − |
| J17 | 1 / 2 | SERVO_V / GND | pwr in | Servo BEC + or battery lead (HV servos only) / − |
| J15 | 1 / 2 | +5V / BUZZ_N | pwr / out (low-side switch) | Buzzer + / buzzer − |
| J18 | 1 / 2 | RPM_IN / GND | in / pwr | RPM sensor signal / GND |
| J4 SWD | 1–6 | +3V3, SWDIO, NRST, SWCLK, GND, SWO | — | Tag-Connect TC2030-NL probe |
| J16 | 1 / 2 | RF_ANT / GND | RF | 2.4 GHz antenna pigtail (u.FL) |

## 6. Decisions (answered 2026-12-01)

1. **ESP32-C3 module: dropped.** Telemetry comes from the receiver (ELRS) or UART8. USART3 (PD8/PD9) is free.
2. **Servo rail: battery or external BEC** (originally "selectable VBAT/5 V via JP1"; **superseded by the 2026-12-03 review, see §6b**). JP1 and the 5 V option are removed. Servo power now comes from J17 (SERVO+ / GND, 2026-12-06).
3. **INA226: dropped.** Battery voltage now comes from the VBAT divider on PC0 and current from the ESC on PC1. TMP117 kept.
4. **Servos and outputs: solder pads.** *(For J11–J14 this is reopened as owner decision D-08. The 35d6a54 design fits 2.54 mm THT headers. See §5.)*
   - J10: M1–M4 + GND (M1–M4 are also on the ESC connector J2).
   - J11–J14: M5–M8, each as SIG / SERVO_V / GND.
   - J3: battery leads. J5: debug UART. J15: buzzer.

## 6b. External design review (2026-12-03) and resolutions

The review covered `main` at `3933e5d`. I re-checked every finding against the netlist and datasheets (TPS63061 SLVSA92C, AO3401A, CC2500 SWRS040C, STM32H743 DS12110). The table includes the follow-up schematic changes.

| # | Finding | Resolution in the schematic |
|---|---|---|
| P1 | Servo current shared Q1/JP1/VBAT with the 5 V converter input. TPS63061 has 300 mV headroom above its 2.5 V minimum at a 2.8 V floor, and 1.3 A boost only above 4 V input. Servo stalls could reset the FC. **Worse than stated:** about 3–4 A through the AO3401A (≤ 85 mΩ at VGS −2.5 V, 125 °C/W) would overheat it | **J17 SERVO+ / GND wire pads** feed SERVO_V independently of the FC regulator path. Connect an external BEC, or a battery matched to the installed servos, at J17. The +5 V servo option and JP1 were removed. SERVO_V has C15/C16 (22 µF nominal each) and its own TVS D6. Check shared-ground current against the J2 contact limit |
| P1 | Q1 VGS exposed. The gate is held at GND, so VBAT spikes up to the SMF9.0CA clamp (~15.4 V) exceed the AO3401A's ±12 V. U10 operates to 12 V (17 V abs max) | **D7 BZT52C10S** from gate to source clamps \|VGS\| ≈ 10 V, with current limited by the existing 10 k. Hot-plug and load-release still need scoping |
| P1 | USB supplied the regulator through a diode-OR | Removed in `68853ea`, then **restored 2026-12-05** for battery-free setup and DFU. D2/D8 now feed only the AP63203 input (REG3V3_IN), not +5V, so USB never back-feeds the 5 V converter or the 5 V ports. |
| P2 | The original clamp could feed an unpowered 3.3 V rail | A 4.7 kΩ / 10 kΩ divider, loaded by the 10 kΩ ADC pull-down through U12, yields ×0.51546 nominal. U12 isolates PC1 when the FC is off. D9 clamps negative excursions to ground. J2 CUR is specified for 0–5 V. Betaflight scale = 10 × ESC mV/A × 0.51546. |
| — | MMC5983MA: local 1 µF VDD and ≥ 10 µF *effective* on CAP | 1 µF added. CAP capacitor changed to **22 µF 0805** (≈ 11 µF after DC bias) |
| — | SD clock series resistor | **R22, 22 Ω**, between PC12 (SD_CLK) and the socket (SD_CLK_CARD). R21 is the 10 kΩ FLASH_CS pull-up |
| — | Servo idle level during reset | **M5–M7 use 100 kΩ pull-downs (R31–R33). M8 uses R34, 4.7 kΩ** because PA15 has a reset pull-up. See §8 for the modeled M8 reset-low check |
| P1 | Tail and cyclic outputs shared TIM4 | M5–M7 use TIM4 for cyclic servos. J14/M8 uses PA15/TIM2 for an independent tail rate. Use a Rotorflight H743 configuration with this mapping. |
| added | 2S on standard (4.8–6 V) servos would destroy them | Installation documentation and silkscreen must warn against feeding standard servos directly from a 2S pack at J17. Use a BEC matched to the servo ratings. Direct battery feed requires servos rated for the applied pack voltage |
| added | J2 pin 1 (JST-SH, 1 A per contact with 28 AWG) must not carry servo current | Feed servos separately at J17. For a standalone battery feed use J3. With a 2S heli ESC harness, feed the FC at J2.1 only and check the return current per [INSTALL-HELI.md](INSTALL-HELI.md). |

Open after this review: hot-plug/load-release scoping of VBAT and Q1 VGS; the servo load-step bench gate (cold start and repeated servo steps at minimum 1S, logging VBAT, +5V, +3V3 and NRST); and the crystal part numbers. These need hardware or layout.

## 6a. On-board 2.4 GHz receiver (added 2026-12-02)

**TI CC2500** (U11) on SPI4, replacing the need for a separate receiver. The RC UART (J7) stays as an alternative for ELRS/CRSF.

- **Circuit:** exactly the CC2500 datasheet (SWRS040C) Figure 3 / Table 15 reference.
  - **Balun:** C121/C131 100 pF DC blocks; C122/C132 1.0 pF; L121/L131 1.2 nH.
  - **LC filter:** C123 1.8 pF, L122 1.2 nH, C124 1.5 pF.
  - **Crystal and bias:** 26 MHz crystal (CL 16 pF part, see §8) with 27 pF load caps, board R38 (TI R171), 56 kΩ, and board C48 (TI C51), 100 nF on DCOUPL.
  - TI → board reference crosswalk: C51 → C48 (DCOUPL), C81/C101 → C49/C50, C121/C131 → C51/C53, C122/C132 → C52/C54, C123/C124 → C55/C56, L121/L131/L122 → L3/L4/L5, R171 → R38. Board C51 is the RF_P DC block. [TI CC2500 SWRS040C, 2008-05-04, Figure 3 and Tables 14–15](https://www.ti.com/lit/ds/symlink/cc2500.pdf). [Frozen reference mapping and evidence](requirements/REQUIREMENTS.md#source-key).
  - Netlist checked node by node against the figure (owner check; correspondence confirmed statically in VR-20261207-001 stage 03).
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
3. ~~Layout~~ Done on `rev-c-fab` (40 × 40 mm), see `ROUTING-STATUS.md`.
   - Use the interactive router for the USB pair (90 Ω differential) and the IMU/SPI area.
   - Add thermal vias under U10.
   - Run DRC until it reports 0 unconnected.
4. Re-run the power-path simulation with the TPS63061 and 1S/2S inputs. The key cases are cold start at minimum 1S and repeated servo load steps (servos on J17), capturing VBAT, +5V, +3V3 and NRST.
5. Confirm the **ESC connector pinout (J2: 1 VBAT, 2 GND, 3 CUR, 4 TLM, 5–8 M1–M4) against your ESC's harness.** There is no universal standard.
6. ~~Crystal loads~~ HSE caps are 15 pF for the 12 pF-CL crystal (§8). Still confirm the TVS clamp level against the TPS63061 absolute maximum on the bench.

## 8. Fabrication pass (2026-12-06, branch `rev-c-fab`)

Changes made after the full review of `main` and the KiCad power-path simulation:

| Change | Why |
|---|---|
| **USB powers the 3.3 V domain again:** D2 (VBUS) and D8 (+5V) B5819WS diode-OR into REG3V3_IN, the AP63203 input | Setup, DFU and log download without a battery. USB never back-feeds +5V or the ports |
| **U13 TPS2051CDBVR** (0.5 A current-limited switch) between +5V and the RC, GPS and UART8 ports (+5V_PORTS), with 100 nF nominal at IN and C58 (22 µF nominal) on +5V_PORTS at OUT. See the capacitance note below | A shorted GPS or receiver cable no longer pulls down +5V and resets the MCU |
| **Buzzer on PB0 (TIM3_CH3)**, Q2 now **AO3400A** (R<sub>DS(on)</sub> specified at 2.5 V gate) | PD11 has no timer, so a passive buzzer could not sound; the 2N7002 was only specified at ≥ 4.5 V gate |
| **D10 SMF9.0CA** TVS on raw VBAT_IN at J3 | J2 pin 1 and the battery pads were unclamped ahead of Q1/D1 |
| **J17 = SERVO+ / GND** pads (2.0 × 2.8 mm, 3.0 mm pitch) beside the servo outputs. The former BAT+ pad was removed | Servo current now has its own feed. Simulation showed servo steps on the shared path reset the FC at 1S |
| **R34 M8 pull-down 4.7 kΩ** | PA15 has a JTDI pull-up at reset. With the DS12110 Table 50 minimum 30 kΩ pull-up, 3.6 V and a 4.780 kΩ R34 bound (+1% tolerance, +0.7% from ±200 ppm/°C over 35 °C), the divider gives `3.6 × 4.780 / (30 + 4.780) = 0.495 V`, below the modeled ESC's 0.8 V low limit. |
| **R3 VBAT divider 41.2 kΩ** (was 20 kΩ) | Peer review 2026-12-07: keeps PC0 (4.0 V abs max) safe at the D1 TVS clamp (15.4 V → 3.06 V worst case) and with a 3S pack connected by mistake (12.6 V → 2.48 V). Firmware scale 5.12: Betaflight 51, Rotorflight 512/100, INAV 512, ArduPilot 5.12. |
| **HSE load caps 15 pF** (was 12 pF) for the 12 pF-CL 8 MHz crystal; **Y2 = 26 MHz, CL 16 pF (YXC X322526MQB4SI; was Epson X1E0000210666)** to suit the CC2500 reference's 27 pF caps | Load capacitance matched to CL with about 5 pF stray |
| **Board 40 × 40 mm**, same 30.5 mm M3 pattern; all parts re-placed and the board re-routed | The parts did not fit 36 × 36 (or 38 × 36) with routing room |
| **JLC 6-layer stackup** in the board file (F / GND / 3V3 / signal / GND / B, 1.6 mm, ENIG), filled and capped vias (IPC-4761 Type VII) | Defines the 50 Ω RF and 90 Ω USB widths and allows via-in-pad |

### DC-bias basis for C5, C6 and C58

The frozen BOM and schematic specify Murata GRM21BR61E226ME44L (0805, X5R, 22 µF nominal, 25 V) for all three references. C5 and C6 see the **local protected VBAT** at the U10 input. C58 sees the **local +5V_PORTS** voltage at the U13 output. Read the exact part's DC-bias characteristic at those local voltages and combine it with applicable tolerance, temperature and ageing data when determining minimum effective capacitance. [Frozen BOM, schematic and peer evidence](requirements/REQUIREMENTS.md#source-key). The manufacturer DC-bias document for GRM21BR61E226ME44L has not been cited yet (**UNKNOWN**). WP04 must supply it with its revision and date.

- **C5 + C6:** 44 µF nominal total (2 × 22 µF). The frozen peer review estimates about 11 µF effective total at 8.4 V DC bias, using the Murata typical curve. The guaranteed minimum over the approved operating envelope is **UNKNOWN**. Evaluate the bank against the TPS63061 input-capacitor guidance with DC-bias derating, and validate transient behaviour. The peer review places both banks "at the low end of TI SLVSA92C §9.2.2". [Peer review N2 and BOM](requirements/REQUIREMENTS.md#source-key). [TI TPS63061, SLVSA92C](https://www.ti.com/lit/ds/symlink/tps63061.pdf).
- **C58:** 22 µF nominal. Effective capacitance at the nominal 5 V DC bias, including its minimum over the approved operating envelope, is **UNKNOWN**. The output-capacitance acceptance limit and load-step conditions are TBD for the selected port protection. [Frozen design, BOM and peer review N6](requirements/REQUIREMENTS.md#source-key).
