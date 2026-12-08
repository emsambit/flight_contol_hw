> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** Applies to the layout observations. See the pinned run for the schematic evidence.

# FC01 Rev C pre-fab peer review (2026-12-07, commit 15053fc)

Two independent reviews of the same design: Claude (senior HW) and Codex (Task N, `codex-junior/N_peer_review/REPORT.md`,
with datasheet citations and `calc_review.py`). Both checked `design.json`, both BOMs, the routed PCB and the datasheets.
Where the two disagreed, the disputed point was measured on the routed board or re-derived, and the agreed severity is given below.

**Verdict: no error that stops the board working or damages it inside its 1S–2S specification. Fabrication can proceed.**
There is one recommended BOM-only value change (R3) and one firmware default fix (Betaflight gyro alignment). Everything
else is a noise or margin item that needs either a bench check on the first article or a layout change in the next spin.

## 1. Critical errors

None agreed. Codex raised three items as CRITICAL; after reconciliation they are downgraded for the reasons below.

| Codex # | Claim | Reconciled | Why |
|---|---|---|---|
| 1 | VBAT_SENSE (U1.15, PC0) can exceed its 4.0 V abs max | **MAJOR, BOM-only fix recommended** | Divider 20k/10k: 8.4 V → 2.80 V. Only a *sustained* VBAT > 11.8 V (e.g. a 3S pack plugged in by mistake: 12.6 V → 4.2 V) exceeds the limit. ESC/TVS spikes last µs and C2 (τ = 0.667 ms) filters them. The heli sim measured PC0 at 2.50 V max. Cheap insurance: R3 20k → 41.2k (see §4). |
| 2 | 5 V ESC telemetry can damage U1.37 (PE7, TT, 4.0 V abs) | **MAJOR, spec restriction** | BLHeli_32/AM32/KISS telemetry is 3.3 V. State "3.3 V telemetry only" in the guide (already in INSTALL-HELI.md and the user guide). A buffer is a next-spin option. |
| 3 | TS5A3160 (U12) analog pin above V+ when the FC is off and the ESC is on | **MINOR** | The FC and ESC share one pack (J2.1), so "FC off, ESC on" does not occur in normal use. Current is limited by R5 (4.7 k) to < 1 mA. |
| 4 | Gyro alignment wrong for the bottom-side U7 | **MAJOR, firmware only** | Rotorflight and INAV targets already use `CW0_DEG_FLIP`. Only `betaflight/FC01REVC/config.h` still has the `CW0_DEG` placeholder. Change it to `CW0_DEG_FLIP`. On every firmware, verify all three axes in the configurator before arming. |

## 2. Potential noise and margin risks (prioritized)

| # | Area | Finding (refs, evidence) | Risk | Action |
|---|---|---|---|---|
| N1 | **IMU supply** | U7 VDD (pin 8) and VDDIO (pin 5) are on the raw +3V3 buck rail. There is no ferrite or RC filter. U7 is 5.4 mm from U3 (AP63203, 1.1 MHz) and 9 mm from its inductor L2. Local caps C30 100 nF, C31 2.2 µF, C32 10 nF sit 1.4–3.4 mm away. TDK DS-000347 Table 4 asks for < 10 mVpp supply noise and shows X7R parts; C31 is X5R. *Both reviewers flagged this.* | Gyro noise floor | **First article:** log gyro with motors off, USB vs battery, and scope VDD at U7 (< 10 mVpp). **Next spin:** feed U7 through 4.7 Ω or a BLM15PX121SN1D ferrite with local 2.2 µF X7R (GRM188R71A225KE15D) + 100 nF + 10 nF, and keep it away from L2/U3. |
| N2 | U10 TPS63061 capacitance | Input C5/C6 2 × 22 µF 25 V **0805**: ≈ 11 µF effective at 8.4 V (Murata DC-bias curve). Output C7–C9 3 × 22 µF 10 V 0805: ≈ 28.6 µF effective at 5 V. Both are at the low end of TI SLVSA92C §9.2.2. | Ripple and loop stability under load steps | **First article:** load-step +5V 0 → 1 A at 3.0 V and 8.4 V in; ring-down must settle without oscillation. **Next spin:** 1210 parts (GRM32ER71E226KE15L input, GRM32ER61C476KE15L output). |
| N3 | TVS sizing | D1/D10/D6 SMF9.0CA (200 W, SOD-123F): VRWM 9 V vs 8.4 V max (0.6 V margin). Clamp 15.4 V at 13 A vs U10 VIN abs max 17 V and 12 V recommended. The heli sim with harness inductance gave U10 VIN 8.85 V peak on hot-plug. | Strong regen spikes from long ESC leads | **First article:** scope J2.1 and U10.2 during hot-plug and full-throttle chop. **Next spin, if > 12 V seen:** SMBJ8.5CA (600 W) at the entry. |
| N4 | USB-only power | VBUS 4.40 V min − B5819WS ≈ 0.4 V = 4.0 V vs AP63203 3.8 V min VIN. C12 10 µF 0805 ≈ 4.5 µF effective at 4.5 V. | DFU/setup on a weak USB port or long cable | **First article:** boot and DFU on a 2 m cable and a hub port. **Next spin:** TPS2116 power mux + 22 µF 1210 at U3. |
| N5 | ESC telemetry and ground bounce | PE7 TT pin. The heli sim showed −0.318 V during a 35 A punch (ground offset). | Injection on UART low bits | 1 kΩ in the J2.4 harness wire (INSTALL-HELI.md) and 3.3 V telemetry only. |
| N6 | U13 TPS2051C output cap | C58 (22 µF) is 10 mm of copper from U13 OUT. | +5V dip on a port short or hot-plug | **First article:** short each J7–J9 at 1S while watching NRST. **Next spin:** move C58 to U13.1. |
| N7 | CC2500 supply | Codex: R37 ferrite is 54 mm of trace from U11, and some pins share caps. **Measured:** every supply pin has a 100 nF within 0.8–1.5 mm directly underneath (bottom side), and C48 is 0.4 mm from DCOUPL. | Low; range slightly below the TI reference | **First article:** range test. **Next spin:** move R37 near U11. |
| N8 | Sensor bypass | BMP388 has 1 local 100 nF (Bosch shows 2). TMP117 shares C37 at 4.9 mm. MAG_CAP C33 ≈ 12.7 µF typical at 3.3 V vs 10 µF needed (thin after tolerance). | Baro/mag noise, low | **Next spin:** add a 100 nF at U9.10 and U4.5; use 1210 for C33. |
| N9 | USB ESD placement | U2 USBLC6-2SC6 (3.5 pF, fine for full speed) is 7.6 mm from J1, with 15–20 mm of copper from the connector pins. D+/D− 46/59 mm, 3/7 vias. | ESD return path | **Next spin:** U2 directly at J1. Acceptable for full speed now. |
| N10 | SPI edges | SCK lengths: IMU 10.3 mm, flash 22.3 mm, CC2500 22.3 mm, each with 2 vias, no series resistors. SD_CLK has 22 Ω (R22), though not at the source. | Ringing at high GPIO speed | Use medium GPIO speed in firmware, IMU ≤ 24 MHz, CC2500 ≤ 6.5 MHz burst. **Next spin:** 0 Ω/22 Ω DNP lands at U1 on each SCK. |

## 3. Checks that passed (both reviewers)

- **Power tree topology.** Reverse polarity: Q1 AO3401A is oriented correctly (S = VBAT, D = VBAT_IN, body diode for start-up), R1 10k gate pull-down, D7 BZT52C10S holds VGS ≤ 10 V against the ±12 V rating. The TVS diodes are bidirectional (CA), so a reversed pack does not short through them. TPS63061 is fixed 5 V with FB to VOUT, PS/SYNC high (forced PWM, low noise), and VAUX 100 nF. AP63203 has BST 100 nF, L2 3.3 µH and 2 × 22 µF out. L1/L2 saturation currents clear the switch limits. USB VBUS feeds only the 3V3 regulator through D2 and cannot backfeed +5V.
- **MCU power.** 6 × VDD with 5 × 100 nF + 10 µF, VCAP1/2 2.2 µF each (AN4938), VDDA/VREF+ through ferrite R8 with 100 nF + 1 µF, NRST 10k + 100 nF.
- **Voltage ratings.** Every capacitor on VBAT/SERVO_V/+5V_PORTS is 25 V; +5V/+3V3 bulk is 10 V; RF/crystal caps are 50 V. Resistor dissipation is < 13 mW in 0402 (62.5 mW rating).
- **Footprints.** All 144 placed refs match their BOM MPN/footprint and pad counts, and the package pinouts check against the datasheets (LQFP-100, LGA-14, LGA-16, LGA-10, DRV, DSC, RGP, SOT, SOIC-8 208 mil).
- **Logic levels.** All on-board ICs run 3.3 V I/O. The 5 V ports (J7/J8/J9) power modules at 5 V while signals stay on FT-class pins. External modules must use 3.3 V UART/I²C levels.
- **I²C.** I2C1 (BMP388 0x76, MMC5983MA 0x30, TMP117 0x48, no conflicts): 4.7 kΩ to 3.3 V allows 74 pF at 400 kHz (tr = 0.8473·R·C ≤ 300 ns). The estimated bus with 66 mm of trace and 3 devices is about 45 pF, giving ≈ 180 ns. I2C2 (GPS port): 2.2 kΩ to 3.3 V, 1.3 mA sink. With a GPS module's own pull-ups in parallel it stays under 3 mA. BMP388 CSB is pulled high for I²C mode.
- **SPI.** Each device has its own bus: flash on SPI1, IMU on SPI2, CC2500 on SPI4. All CS lines are pulled up (R17, R21, R39), so nothing floats during reset. Flash /WP and /HOLD are tied high. SD card: 4-bit SDMMC with 47k pull-ups on CMD/D0–D3 and card detect, and 22 Ω on CLK.
- **OSD.** There is no OSD chip (no AT7456E) on this board. OSD is through MSP/DisplayPort on a UART.
- **USB-C.** CC1 and CC2 each have their own 5.1 kΩ 1% (R13, R14). D+ and D− are joined across both connector rows. USBLC6-2SC6 is on D+/D−/VBUS. VBUS sense uses 3.3k/5.6k: 2.75–3.49 V at PA9.
- **DFU / boot.** BOOT0 has a 10 kΩ pull-down (R10) and SW1 to +3V3: hold BOOT while plugging in USB to enter the ROM DFU. SWD is on Tag-Connect with SWO.
- **Crystals.** Y1 8 MHz with 15 pF: CL 12 pF at ≈ 4.5 pF stray. Y2 26 MHz with 27 pF: CL 16 pF at ≈ 2.5 pF stray. Confirm the exact supplier CL when ordering.

## 4. Recommended component value changes

| Ref | Now | Change to | Layout | When |
|---|---|---|---|---|
| **R3** (VBAT divider top) | 20 kΩ 1% | **41.2 kΩ 1% RC0402FR-0741K2L (LCSC C185416)**. 3S mistake 12.6 V → 2.48 V, TVS clamp 15.4 V → 3.06 V. Firmware VBAT scale 30 → 51 on all targets. | No | **Applied 2026-12-07** |
| Betaflight `GYRO_1_ALIGN` | CW0_DEG | CW0_DEG_FLIP (verify in configurator) | No | **Applied 2026-12-07** |
| C31 (IMU 2.2 µF) | X5R GRM155R61A225KE95D | X7R GRM188R71A225KE15D (0603) | Yes | Next spin |
| IMU feed | +3V3 direct | 4.7 Ω or BLM15PX121SN1D + local caps | Yes | Next spin |
| C5/C6, C7–C9 | 0805 22 µF | 1210 22 µF 25 V / 47 µF 16 V | Yes | Next spin |
| D1/D10 | SMF9.0CA | SMBJ8.5CA if the scope shows > 12 V | Yes | If needed |
| D2/D8 + C12 | Schottky OR + 0805 10 µF | TPS2116 + 22 µF 1210 | Yes | Next spin |
| R19/R20 | 4.7 kΩ | 2.2 kΩ only if the 400 kHz rise time is > 300 ns on the scope | No | If needed |

## 5. First-article bench checklist (added by this review)

1. Gyro noise floor with motors off, USB-powered vs battery-powered, plus a scope on U7 VDD (< 10 mVpp).
2. +5V load step 0 → 1 A at 3.0 V and 8.4 V input.
3. Scope J2.1/U10.2 on hot-plug and full-throttle chop (keep ≤ 12 V).
4. Boot and DFU on a 2 m USB cable.
5. Short each JST port at 1S while watching NRST.
6. I²C1 rise time at 400 kHz.
7. CC2500 range test.
8. Gyro and accelerometer axis signs in the configurator (the bottom-side IMU).

## 6. Applied

R3 41.2 kΩ (C185416, in stock): schematic, PCB value field, both BOMs, design.json. ERC 0, DRC 0/0/0 with schematic parity, Gerbers unchanged. Firmware VBAT scale updated on all four targets (Betaflight 51, Rotorflight 512/100, INAV 512, ArduPilot 5.12); Betaflight `GYRO_1_ALIGN CW0_DEG_FLIP`. Rotorflight rebuilt; pin and timer checks pass.
