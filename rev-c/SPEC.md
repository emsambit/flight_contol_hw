# FC-01 Rev D flight controller specification

Fixer: Codex (wave 4)

FC-01 is a flight controller for sub-250 g helicopters and quad, hex and octo multirotors. This specification describes the integrated Rev D candidate at `201f06e` on `rev-d`. The source key identifies the earlier frozen design evidence used for layout and electrical facts. The owner approved the requirements baseline with amendments under D-12. The register identifies limits still open for closure. D-13 remains open for independent re-validation and formal closure. [Requirements and source key](requirements/REQUIREMENTS.md) · [D-12 approval and decision crosswalk](requirements/D12_APPROVAL_PACKAGE.md).

**Candidate inventory.** The schematic has **162 electrical reference designators**, excluding KiCad power symbols and flags. The PCB has **166 footprints**, including H1–H4. The STD engineering BOM has **149 unique assembly references**, including J11–J14 and excluding the U8/C33 MAG variant and bare pads, debug footprint and test points. The Rev D STD CPL at `201f06e` has **149 unique placement references** and matches the STD JLC BOM reference set. [CPL](fab/FC01-RevC-cpl.csv) · [Count basis](requirements/REQUIREMENTS.md#source-key).

## 1. Operating requirements

| Item | Requirement |
|---|---|
| Airframe | Sub-250 g helicopter. Verify quad, hex and octo independently. |
| Battery | 1S or 2S LiPo. On 1S, **≥3.3 V at the battery under load at power-up**, with **about 2.7 V under load once running** as the D-02 qualification target. Power 1S through J3 only. Supply servos separately from the 1S FC pack. 2S charges up to 8.4 V. The board design maximum remains 9.0 V, with the TVS margin open. |
| Mounting | 40 × 40 mm PCB, 30.5 × 30.5 mm hole centres, Ø3.2 mm holes for M3 hardware. Assembled mass and height limits and drawing tolerances are UNKNOWN. |
| Outputs | Eight timer outputs for DShot (including bidirectional RPM telemetry where supported) or PWM. Heli allocation includes main ESC, tail ESC/servo and three or four swash servos. Confirm the configuration and protocol in the respective firmware target. |
| Ports | RC receiver UART, GPS/compass, ESC telemetry and battery sensing, microSD, buzzer, USB and debug. |

Sources are the original owner SPEC and D-02/D-05 as amended on 2026-12-08. See RQ-SYS, RQ-MECH, RQ-PWR-001/002 and RQ-OUT in the [register](requirements/REQUIREMENTS.md).

## 2. MCU, USB and reset

The design uses STM32H743VIT6TR (LQFP-100), ICM-42688-P on dedicated SPI2 with INT1 on PC4 for operation at 8 kHz or higher, BMP390 and TMP117, and W25Q128JVSIQ flash. U8 MMC5983MA and C33 are DNP in STD and available only in the controlled MAG variant (D-10). U9 is BMP390 under D-14. Firmware qualification is required for the corrected targets. See §4 and RQ-SNS.

- SW1 is BOOT0 only. NRST is accessible on J4.3 (Tag-Connect) with R9 10 kΩ and C27 100 nF. Reset uses the debug probe or fixture at J4. Rev D omits a reset button (D-15, 2026-12-08).
- HSE uses Y1, an 8 MHz crystal on PH0/PH1. Rev D omits 32.768 kHz LSE. PC14/PC15 are NC, with no LSE crystal or load-capacitor footprints (D-09, 2026-12-08).
- USB-C J1 uses USBLC6-2SC6 at U2. D+/D− shall be a **90 Ω differential pair on one layer**, with U2 beside J1 (D-06). Placement distance and impedance tolerance remain UNKNOWN. Check the connector-to-MCU paths and correlate electrically during qualification. See RQ-USB-001/002 and LAYOUT in the [source key](requirements/REQUIREMENTS.md#source-key).

## 3. Power tree

```text
J3 VBAT_IN ── Q1 ── protected VBAT ── U10 TPS630701 ── +5V ─┬─ U13 TPS2553 ── +5V_PORTS
   │                         │                             ├─ buzzer
   └─ J2.1 (see §6b)         └─ VBAT sense to PC0           └─ D8 ─┐
USB VBUS ────────────────────────────────────────────────────── D2 ─┴─ U3 AP63203 ── +3V3

Servo supply ── J17.1/J17.2 ── SERVO_V/GND ── J11–J14
```

- **U10** is TI TPS630701RNMR, fixed 5 V. PS/SYNC is tied to GND for forced PWM and EN is fed through R41 (10 kΩ). TI SLVSC58B §§6, 7.3, 7.5 and 11.1 give local VIN **3.0–16 V at start-up** and **2.0–16 V once running**, with the output-state conditions in §7.5. These are converter-pin voltages. Apply the D-02 battery floors in §1 separately. Check buck and boost capacity against the full FC load at the respective corners. The approved boost-current and load-profile limits remain UNKNOWN. The previous approximately 0.5 A non-servo load budget is a sizing estimate only (original SPEC L57).
- **U10 application parts.** L1 XFL4020-102MEC is 1.0 µH. C5/C6/C60 are each 22 µF nominal on protected VBAT, with C61 10 nF at VIN. C7/C8/C9/C62 are each 22 µF nominal on +5V. C10 is 100 nF at VAUX. See §8 for effective capacitance.
- **U13** is TPS2553DBVR with R42 (R_ILIM) **56.2 kΩ ±1%** for a calculated **417–526 mA** constant-current limit (TI SLVS841G §8.5.1 Eq. 1–3, WP02). C57 is 100 nF at IN and C58 is 22 µF nominal at OUT. At full FC load, a hard short at any +5V_PORTS connector shall leave NRST high, +3V3 in range and +5V above its specified minimum. Evaluate both D-02 battery endpoints, 3.3 V power-up and about 2.7 V running. Thresholds and acceptance evidence are tracked separately in RQ-PWR-032/033/034 (D-03, ENG-02).
- **USB-only supply.** D2 (USB VBUS) and D8 (+5V), both B5819WS, diode-OR to U3 AP63203WU-7 at REG3V3_IN. USB supplies the +3V3 domain for setup, DFU and log download. +5V, +5V_PORTS and the buzzer require battery power. Retain the original USB-only input check of REG3V3_IN >3.9 V at USB VBUS 4.40 V and +3V3 load ≤0.42 A. C12 is the 10 µF nominal input capacitor on the diode-OR output at attach. Verify USB back-feed and the U3 input loop at the candidate placement. See RQ-PWR-020–024.
- **Battery protection.** Q1 is the AO3401A reverse-polarity stage, with D7 BZT52C10S-7-F gate clamp. D10 and D1 are SMF9.0CA on raw and protected VBAT respectively. Keep the input RC snubber and verify hot-plug and load release against the U10 VIN, clamp and Q1 gate limits. SMF9.0CA has 9.0 V stand-off and a maximum 15.4 V clamp at the datasheet pulse condition. U10's VIN absolute maximum is 20 V. Pulse definition and stand-off margin acceptance remain UNKNOWN. See RQ-PWR-010–016.
- **Servo power.** J17 is a separate SERVO_V/GND input, bypassing Q1 and U10. C15/C16 and C63/C64 sit on SERVO_V with D6 SMF9.0CA. D-04 requires a separate installer-fitted **1000 µF** capacitor across J17 and a documented pre-flight check. See §6b for permitted wiring and qualification.

Sources for as-built values, TI limits, the TVS and WP02 calculations are FROZEN, DS-TPS630701, DS-TPS2553, DS-SMF and POWER in the [source key](requirements/REQUIREMENTS.md#source-key).

## 4. STM32H743VIT6TR pin map (LQFP-100)

| Function | Pins | Peripheral / AF | Notes |
|---|---|---|---|
| Motor/servo M1–M4 | PE9, PE11, PE13, PE14 | TIM1 CH1–CH4 (AF1) | ESC outputs |
| Motor/servo M5–M7 | PD12, PD13, PD14 | TIM4 CH1–CH3 (AF2) | Shared cyclic rate |
| Motor/servo M8 | PA15 | TIM2 CH1 (AF1) | Independent tail rate |
| IMU | PB13 SCK, PB14 MISO, PB15 MOSI, PB12 CS, PC4 INT1 | SPI2 (AF5) | ICM-42688-P |
| RC receiver | PC6 TX, PC7 RX | USART6 (AF7) | CRSF/ELRS full duplex, SBUS via internal inversion |
| GPS | PD1 TX, PD0 RX | UART4 (AF8) | See §5 |
| GPS compass | PB10 SCL, PB11 SDA | I2C2 (AF4) | Separate from on-board sensors |
| ESC telemetry | PE7 RX, PE8 TX spare | UART7 (AF7) | Confirm electrical levels and firmware support |
| Spare UART | PE0 RX, PE1 TX | UART8 (AF8) | VTX / telemetry |
| Debug UART | PA2 TX, PA3 RX | USART2 | J5 |
| Spare USART3 | PD8 TX, PD9 RX | USART3 | ESP32-C3 omitted |
| On-board sensors | PB6 SCL, PB7 SDA | I2C1 | BMP390, TMP117 and MAG-variant MMC5983MA |
| Sensor interrupts | PE12 barometer, PE10 magnetometer | EXTI | Magnetometer only with MAG fitted |
| Governor RPM | PA1 (J18 via D11/R40/D12/C59) | TIM5_CH2 (AF2) | Rotorflight FREQ A01, ArduPilot RPM GPIO |
| Log flash | PA4 CS, PA5 SCK, PA6 MISO, PA7 MOSI | SPI1 | W25Q128JVSIQ, 16 MB |
| MicroSD | PC8–PC11 D0–D3, PC12 CK, PD2 CMD, PD3 detect | SDMMC1 (AF12) | 4-bit |
| Battery voltage | PC0 | ADC123_INP10 | 41.2 kΩ/10 kΩ divider, scale 5.12 |
| Battery current | PC1 | ADC123_INP11 | ESC current-sense output |
| Buzzer | PB0 | TIM3_CH3 | AO3400A low-side switch |
| USB | PA11 DM, PA12 DP, PA9 VBUS sense | OTG_FS | R15/R16 3.3 kΩ / 5.6 kΩ |
| SWD | PA13 SWDIO, PA14 SWCLK, PB3 SWO | SWD/SWO | J4 also provides NRST |
| Status LED | PA0 | GPIO | |
| On-board RC (CC2500) | PE2 SCK, PE5 MISO, PE6 MOSI, PE4 CS, PE3 GDO0, PE15 GDO2 | SPI4 (AF5), EXTI | Betaflight RX_SPI protocol targets in RQ-FW-003 |
| HSE / LSE pins | PH0/PH1, PC14/PC15 | Oscillator | HSE 8 MHz. PC14/PC15 NC under D-09. |

Pin functions are sourced to ST DS12110 Rev 11, Table 9 and its alternate-function tables. Assignments and divider values are from FROZEN. [Source key](requirements/REQUIREMENTS.md#source-key).

## 5. Connectors and harness naming

Signal names are from the FC viewpoint. RX goes into the FC and mates with peripheral TX. TX leaves the FC and mates with peripheral RX. The connector table lists pads in electrical numbering order. Check the actual ESC harness against the table before enabling power (RQ-CON-003). D-05 controls which pins the installation may populate.

| Ref / interface | Pin order and use |
|---|---|
| J1 USB-C | USB device, VBUS input, D+/D− and GND. See §2 and FROZEN for receptacle pin aliases. |
| J2 ESC, JST-SH | 1 VBAT_IN, 2 GND, 3 ESC_CUR input, 4 ESC_TLM input, 5–8 M1–M4 outputs. J2.2 remains GND on the PCB and is left unwired in the heli harness. |
| J3 battery pads | 1 VBAT_IN (+), 2 GND (−). Pads 2.2 × 3.0 mm on 3.0 mm pitch. See §6b. |
| J4 SWD, TC2030-NL | 1 +3V3, 2 SWDIO, 3 NRST, 4 SWCLK, 5 GND, 6 SWO. |
| J5 debug pads | 1 GND, 2 UART2_TX → adapter RX, 3 UART2_RX ← adapter TX. |
| J6 microSD | Push-push socket on SDMMC1. See §4 for signal assignment. |
| J7 RC, JST-SH | 1 +5V_PORTS, 2 GND, 3 RC_RX ← receiver TX, 4 RC_TX → receiver RX. |
| J8 GPS, JST-SH | 1 +5V_PORTS, 2 GND, 3 GPS_RX ← GPS TX, 4 GPS_TX → GPS RX, 5 I2C2_SCL, 6 I2C2_SDA. |
| J9 UART8, JST-SH | 1 +5V_PORTS, 2 GND, 3 UART8_RX ← device TX, 4 UART8_TX → device RX. |
| J10 motor pads | 1–4 M1–M4 outputs, 5 GND. M1–M4 also appear on J2. |
| J11–J14 servo headers | 1 SIG (M5, M6, M7, M8 respectively), 2 SERVO_V (+), 3 GND (−). Samtec TSW-103-07-L-S, 2.54 mm through-hole headers under D-08 (2026-12-08). |
| J15 buzzer pads | 1 +5V (BZ+), 2 BUZZ_N (BZ−, switched low side). |
| J16 antenna | 1 RF_ANT, 2 GND, u.FL for 2.4 GHz pigtail. |
| J17 servo supply pads | 1 SERVO_V (SERVO+), 2 GND. Pads 2.0 × 2.8 mm on 3.0 mm pitch. |
| J18 RPM input pads | 1 RPM_IN signal, 2 GND. Validate the signal range and its return path for the chosen installation. |

J2 and J7–J9 use JST-SH 1.0 mm connectors. J5, J10 and J15 are bottom-side solder pads with hidden reference text on the candidate. WP01 proposes identifying them with pin-one callouts on the Rev D bottom assembly drawing and the corresponding user-guide illustration (CR-WP01-01). Sources FROZEN and LAYOUT cover pin order, footprint dimensions and hidden designators. [Source key](requirements/REQUIREMENTS.md#source-key).

## 6. Connector and sensor dispositions

D-08 keeps the J11–J14 headers in the assembly definition and in any measured mass or height budget. J3/J5/J10/J15/J17/J18 are wire pads. Keep cable strain from loading the PCB next to the IMU at J11. The installation restraint remains to be documented and checked under FIX-017.

Telemetry uses the receiver or UART8. USART3 is free after removal of the ESP32-C3. The INA226 is omitted. PC0 senses protected VBAT through R3/R4 and PC1 reads the ESC current output. U12 isolates PC1 with FC power off and D9 clamps negative excursions. J2 CUR accepts 0–5 V. The 4.7 kΩ / 10 kΩ network loaded by the 10 kΩ ADC pull-down yields ×0.51546 nominal. Betaflight current scale is `10 × ESC mV/A × 0.51546`. U4 TMP117 is fitted on the candidate. The owner population policy across builds remains UNKNOWN (RQ-SNS-009). [Original SPEC L108, L123 and FROZEN](requirements/REQUIREMENTS.md#source-key).

## 6a. On-board 2.4 GHz receiver

U11 CC2500 uses the TI SWRS040C Figure 3/Table 15 reference for the balun and filter. J7 remains available for the external RC link. Board references and nominal values follow.

- C51/C53 100 pF DC blocks, C52/C54 1.0 pF, L3/L4 1.2 nH. Filter C55 1.8 pF, L5 1.2 nH, C56 1.5 pF.
- TI → board crosswalk. C51 → C48 (100 nF DCOUPL), C81/C101 → C49/C50 (crystal loads), C121/C131 → C51/C53, C122/C132 → C52/C54, C123/C124 → C55/C56, L121/L131/L122 → L3/L4/L5, R171 → R38 (56 kΩ ±1%). Board C51 is the RF_P DC block.
- Y2 X322526MQB4SI (26 MHz) uses C49/C50 at 27 pF each on the candidate. Verify the exact crystal load and frequency tolerance against the declared CL and the ±10 ppm design target. J16 feeds the 2.4 GHz antenna. The candidate omits a PA/LNA and the qualified range remains UNKNOWN.
- RF_3V3 is filtered by a ferrite, 1 µF and four 100 nF capacitors. CS has a 10 kΩ pull-up at boot.
- Stitch the exposed pad to GND with vias. Keep balun/filter placement compact and symmetric at RF_P/RF_N. Route a 50 Ω grounded coplanar waveguide to J16. Place the crystal next to U11 pins 8 and 10. Verify all of these rules separately.
- **RF_KO** spans the CC2500 projection plus **1 mm on every copper layer**. Keep all non-RF tracks outside it and surround the RF section with a GND via fence (D-07, ENG-06). The fence pitch remains UNKNOWN. WP06 records the SW1 inner pads in the projection for peer review of the rule scope.

Sources DS-CC2500, FROZEN, LAYOUT and WP04 FIX-024 r2. [Source key](requirements/REQUIREMENTS.md#source-key).

## 6b. Helicopter power and servo qualification

- **Harness.** Leave J2.2 unwired in the heli harness and use the dedicated FC ground on J3.2. For 2S, qualify either J2.1 positive feed (J3.1 unwired) or J3.1 positive feed (J2.1 unwired). Dual positive feed is outside the supported envelope. On 1S, use J3.1 and J3.2 for all FC power; servo power is supplied separately. Check shared returns including optional J18 and verify ENG-03 first by simulation and then by measurement. Every current-carrying JST-SH contact shall stay within **1.00 A RMS with 28 AWG** over the sustained-load window. [D-05, 2026-12-08 amendment, HARNESS and DS-JST](requirements/REQUIREMENTS.md#source-key).
- **Servo supply.** Use a BEC matched to the installed servos, or qualify direct battery feed only for servos rated for the full applied pack voltage. Standard servos require a BEC matched to their ratings. Retain the installation and silkscreen warning against applying 2S directly to standard servos. J17 feeds SERVO_V, with no BAT+ link, JP1 or +5V servo source. Servo load current shall bypass Q1, U10 and the J2 feed. J17.1 is positive and J17.2 is GND. [FROZEN, HARNESS and original SPEC L128](requirements/REQUIREMENTS.md#source-key).
- **On-board bank and installer capacitor.** C63/C64 are two **22 µF 25 V nominal** Samsung CL31A226KAHNNNE (C12891) MLCCs, in addition to C15/C16 and D6. For each added MLCC, the nearest same-net pad centre shall be **≤5 mm** from the corresponding J17 pad centre (D-04 amendments, 2026-12-09/10 and D-10 amendment, 2026-12-10). Fit the mandatory **1000 µF** installer capacitor in parallel at J17 (+ to J17.1, − to J17.2). The reference part is Panasonic EEUFR1C102 or an approved alternate. Document and perform the pre-flight presence, polarity and connection check. [SERVO and LAYOUT](requirements/REQUIREMENTS.md#source-key).
- **D-12 servo option A (2026-12-10).** Qualify a bounded FC-fed installation. Apply the **4.8–8.4 V outer screen**, tightened to the actual qualified servo/BEC limits, at J17 and loaded servo terminals for fitted-cap stop and stall cases. Identify the supported hardware and supply/load envelope. Evaluate the missing-cap fault over a defined exposure for board survivability and record servo functional excursions or damage for owner disposition. Limit concurrent stall demand to the lowest qualified continuous budget of the actual positive and return paths, including headers, harness, copper and BEC. Per-servo and aggregate stall current, allowed duration/repetition and the missing-cap exposure are **UNKNOWN**. Installations depending on those values remain pending qualification. [SERVO and D-12](requirements/REQUIREMENTS.md#source-key).

## 7. Design and qualification gates

| Target | Required check |
|---|---|
| ENG-01 | With the full FC load and approved battery and wiring, keep U10 VIN within its start/run datasheet limits at all modeled corners, including minimum-1S cold start and repeated J17 servo steps under the approved wiring. Capture VBAT, +5V, +3V3 and NRST. Repeat on hardware under the bring-up plan. |
| ENG-02 | Exercise a hard short at each switched port at minimum battery during power-up and running. Check NRST, +3V3 and +5V independently. |
| ENG-03 / ENG-04 | Verify J2 currents and servo transients as separate outcomes using §6b. Compare simulation to bench measurements. |
| ENG-05 / ENG-06 | Inspect USB and RF layout against §§2 and 6a and perform electrical/EMC correlation. |
| ENG-07 / ENG-08 | Reconcile CAD, job file and supplier-confirmed stackup. Use approved sources and dated stock evidence within seven days of release or an approved fitted/DNP disposition per D-10. Source BMP390, U3, D11 and D12 via JLC Global Sourcing or consignment. |
| ENG-09 | Require zero ERC violations, zero DRC errors, zero unconnected items and zero schematic-parity issues, with written rationale for any suppression. |

WP00's wave-3 exit record reports clean ERC/DRC/parity for the frozen board. Physical qualification of the as-installed power, load-step stability, hot-plug, Q1/U10 temperature, servo, USB and RF behavior remains pending. U10's RNM0015A package has no exposed pad. Apply its manufacturer layout guidance and keep the G3 thermal check. See RQ-LAY-001. [Program targets, coordinator checks and layout evidence](requirements/REQUIREMENTS.md#source-key).

## 8. Candidate component and fabrication details

| Item | Rev D specification |
|---|---|
| U13 switch and USB setup | TPS2553DBVR, R42 and C57/C58 as in §3. USB supplies only the +3V3 domain via the diode-OR. |
| Buzzer and raw VBAT TVS | Q2 AO3400A switches the 5 V buzzer from PB0/TIM3_CH3. D10 protects raw VBAT_IN at J3. |
| Servo reset idle | M5–M7 use R31–R33 at 100 kΩ. M8 uses R34 at **4.7 kΩ** against the PA15 JTDI pull-up. Original screen uses DS12110 Table 50, 30 kΩ minimum pull-up, 3.6 V and 4.780 kΩ worst-case R34 to obtain 0.495 V versus a modeled ESC low threshold of 0.8 V. Verify the actual ESC threshold. |
| Battery voltage scale | R3 41.2 kΩ, R4 10 kΩ, ratio 5.12. Betaflight 51, Rotorflight 512/100, INAV 512, ArduPilot 5.12. Retain the PC0 absolute-maximum checks for the D1 clamp and accidental 3S hookup, including the actual MCU rail state. |
| Crystal loading | HSE Y1 uses 15 pF load capacitors for 12 pF CL with assumed stray. RF Y2 uses 27 pF per side as fitted. WP04 FIX-024 r2 identifies the exact Y2 maker-data and load match as pending. |
| MMC5983MA MAG build | Local 1 µF VDD bypass. C33 is 22 µF nominal. Required CAP minimum is 10 µF effective at operating bias, temperature and tolerance. The guaranteed minimum is UNKNOWN. |
| SD clock | **R22, 22 Ω**, connects PC12 SD_CLK to SD_CLK_CARD. R21 is the FLASH_CS 10 kΩ pull-up. |
| PCB and stack | Board outline and holes per §1. D-11 uses **JLC06161H-3313**, six layers, nominal 1.6 mm, ENIG. Layer roles F/signals, In1/GND, In2/+3V3, In3/signals, In4/GND, B/signals. CAD central 2116 dielectric is 0.1088 mm. WP06 recalculated controlled impedance with USB 0.13 mm width / 0.10 mm gap and RF nominal 0.16 mm width / 0.20 mm clearance. Supplier correspondence and manufacturing confirmation belong to WP09. |
| Via process and traceability | Require epoxy-filled and capped vias for via-in-pad (IPC-4761 Type VII) and document process instructions in the fab package. Rev D title block, Gerber X2, job file and board marking shall identify the revision under D-01. The candidate board mark is `FC-01 D 2026-12`. |

Sources FROZEN, LAYOUT, DS-STM32, original SPEC L179–183 and D-01/D-08/D-10/D-11. [Source key](requirements/REQUIREMENTS.md#source-key).

### DC-bias basis for C5, C6 and C58

C5/C6/C60 and C58 use Murata GRM21BR61E226ME44L (0805 X5R, 22 µF nominal, 25 V). C5/C6 see local protected VBAT. Including C60, the U10 bulk input bank is **66 µF nominal**. The minimum effective input-bank criterion is **4.7 µF** (TI SLVSC58B §7.3). The WP02 screen uses an archived proxy of **2.45 µF per part at 8.4 V** derived from data for a different Murata MPN, GRM21BR61E106KA73, in the [Rev C buck-boost review](review/codex-B_5v_buckboost.md), giving **7.35 µF** for the bank before derating. Applying the M tolerance code (**±20%**, factor **0.80**) and the assumed temperature factor (**0.85**) gives **5.00 µF**, which is **0.30 µF** above the TI criterion in this screen. Exact-part manufacturer DC-bias data and the guaranteed minimum across bias, tolerance, temperature and ageing are **UNKNOWN**. [FROZEN, DS-TPS630701 and POWER](requirements/REQUIREMENTS.md#source-key).

C58 sees local +5V_PORTS (nominal **5 V**). Its **22 µF nominal** rating is recorded separately from the **UNKNOWN effective minimum and acceptance limit**. Obtain exact-part manufacturer bias data at both local voltages and apply the relevant tolerance, temperature and ageing basis. Confirm power-path transient behaviour on hardware. [FROZEN and RQ-PWR-008/031](requirements/REQUIREMENTS.md#source-key).
