> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** See the pinned Rev C validation run for current evidence.

# FC01 Rev C fab | Task H

## Scope

U9 BMP390 → BMP388 and one RPM input on U1.23/PA1. Checked `rev-c-fab` at `1bdb3a0` against `design.json`, the placed PCB footprint, and the FC01REVC Betaflight target.

## Checks

| Check | Result | Evidence |
|---|---|---|
| BMP388 on existing U9 lands and wiring | PASS | Both Bosch Fig. 26 and §7.2, p. 49. Both Fig. 23, plus BMP388 Table 50 and BMP390 Table 52, p. 46. |
| U9 supply, address and chip ID | PASS | Both Bosch Table 2, p. 7, and §5.2, p. 40. Register 0x00 is in BMP388 Table 25 and BMP390 Table 26, p. 31. |
| BMP388 production and supply | WARN | Bosch ended production. LCSC had 8,874 listed on 2026-12-06. JLC lists C779278 as Extended. |
| PA1 allocation and TIM5 | PASS | U1.23 absent from fab `pins`. DS12110 Rev. 11 Tables 8–10 and §3.28.3. |
| Both push-pull levels and open drain, 10 kHz/50% | PASS | SPICE detected all six reference edges in each 300 µs measurement window, including the open-drain sensitivity case. |
| Open drain, 10 kHz/25% released-high at sensitivity corner | FAIL | `RPM` peaked at 2.093 V vs. required 2.31 V. |
| 8.4 V DC fault and 5 V drive with FC off | PASS | Nominal model and stated DC voltage-shift sensitivity. Production I–V and power transitions remain unverified. |
| ±4 kV ESD at pad, IEC goal | UNVERIFIED | Standalone RC-discharge cases stayed within the voltage limits used. Cold-shifted, 5 V prebiased case exceeded ST’s 3.6 V off-state design limit. Board compliance requires contact testing. |

### U9 mechanical and electrical drop-in

**PASS. Order Bosch BMP388**, Bosch sales P/N `0 273 300 511`, LCSC/JLC `C779278`. Bosch lists last order 2022-06-01 and last factory shipment 2022-12-01. JLC assembly stock quantity was unavailable. [Bosch EOL confirmation](https://community.bosch-sensortec.com/mems-sensors-forum-jrmujtaw/post/bosch-application-board-2-0-b5050wCob5uOrRx), [Bosch notice](https://cdn.soselectronic.com/productdata/d4/0f/6cc7fc6c/bmp388.pdf), [LCSC](https://www.lcsc.com/product-detail/pressure-sensors_bosch-bmp388_C779278.html), [JLCPCB](https://jlcpcb.com/partdetail/BMP388/C779278).

| U9 pin | BMP388 and BMP390 | Fab net |
|---|---|---|
| 1 | VDDIO | +3V3 |
| 2 | SCK / SCL | I2C1_SCL |
| 3 | VSS | GND |
| 4 | SDI / SDA | I2C1_SDA |
| 5 | SDO / SA0 | GND |
| 6 | CSB | BARO_CSB, R18 10 kΩ to +3V3 |
| 7 | INT | BARO_INT to U1.42 |
| 8, 9 | VSS | GND on both |
| 10 | VDD | +3V3 |

Both are LGA-10, 2.00 × 2.00 × 0.75 mm nominal. Fig. 26 specifies 0.50 mm pitch and 1.525 mm between opposing rows. The placed U9 has centers at ±0.7625 mm and six 0.275 × 0.250 mm side lands plus four 0.250 × 0.275 mm end lands. Pin 1 and rotation agree with the top view. Both permit VDD 1.65–3.60 V and VDDIO 1.20–3.60 V. Both operate at −40 to +85 °C. The specified full-accuracy temperature range starts at 0 °C. CSB high selects I²C. SDO low selects 7-bit 0x76. Register 0x00 reads 0x50 on BMP388 and 0x60 on BMP390. [BMP388 DS001, pp. 7, 31, 40, 46, 49](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp388-ds001.pdf), [BMP390 DS002, same pages](https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp390-ds002.pdf).

### Proposed RPM input

| Part | Value, package, MPN | Pin → net |
|---|---|---|
| J_RPM | Two exposed lands, FC01C `SolderPads_1x02_P1.5mm_1.0x1.8mm` | 1 → RPM_IN, 2 → GND |
| D_RPM1 | 9 V standoff TVS, SOD-323, Diodes `SD09-7` | 1 K → RPM_IN, 2 A → GND |
| R_RPM | 8.2 kΩ ±1%, 0402, Vishay `CRCW04028K20FKED` | 1 → RPM_IN, 2 → RPM |
| D_RPM2 | 3.0 V low-current Zener, SOD-323, Nexperia `BZX38450-B3V0` | 1 K → RPM, 2 A → GND |
| C_RPM | 100 pF ±5%, 50 V C0G, 0402, Murata `GRM1555C1H101JA01D` (C51/C53 BOM) | 1 → RPM, 2 → GND |
| U1 | PA1 internal pull-up enabled in digital input capture | 23 → RPM, pull-up to U1 VDD |

Put D_RPM1 at J_RPM.1 with a short return to J_RPM.2 and the ground plane. Place D_RPM2 and C_RPM near U1.23. Pair the signal lead with its ground return. [SD09 pp. 1–3](https://www.diodes.com/datasheet/download/SD09.pdf), [Vishay CRCW pp. 1–3](https://www.vishay.com/docs/20035/dcrcwe3.pdf), [BZX38450 Tables 2, 5, 8 and Fig. 5](https://assets.nexperia.com/documents/data-sheet/BZX38450_SER.pdf), [Murata specifications p. 2](https://www.murata.com/en-us/api/pdfdownloadapi?cate=luCeramicCapacitorsSMD&partno=GRM1555C1H101JA01%23), [Murata component list p. 167](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2608.ashx?cvid=20261106010000000000&la=ja-jp#page=167).

PA1 is **FT_ha** (5 V-tolerant with high-speed and analog options), TIM5_CH2 AF2, 32-bit TIM5. DS12110 gives −5/+0 mA injection per pin, ±25 mA total, 5 pF typical, 30–50 kΩ pull-up and 250 mV typical hysteresis. Model thresholds are 0.3 × 3.3 = 0.99 V and 0.7 × 3.3 = 2.31 V. With the pull-up enabled, use VDD/VDDA + 0.3 V for the relevant lower supply. At VDD = 0, use −0.3 to +3.6 V as the design window (Table 11 absolute upper bound is +4.0 V with those supplies at zero). Keep PA1 in digital input capture. [ST DS12110 pp. 44, 63, 68, 89, 103–105, 136–138](https://www.st.com/resource/en/datasheet/stm32h743vi.pdf), [ST AN4899 pp. 26–27](https://www.st.com/resource/en/application_note/an4899-stm32-microcontroller-gpio-configuration-for-hardware-settings-and-lowpower-consumption-stmicroelectronics.pdf).

50,000 / 60 = 833.3 Hz at 1 pulse per mechanical revolution. A 12-pole motor has 6 pole pairs, so 833.3 × 6 = 5,000 Hz at 1 pulse per electrical revolution. The **10 kHz design test** covers two pulses per electrical revolution in that example. Period = 100 µs. For a 0.20 V source low and 30 kΩ pull-up, `RPM ≈ (3.3 × 8.2 + 0.20 × 30)/(8.2 + 30) = 0.865 V`. At the powered fault, `I_R = (8.385 − 3.335)/8.2k = 0.616 mA`, `P_R = I_R² × 8.2k = 3.11 mW`, `P_Z ≈ 3.335 × 0.615 mA = 2.05 mW`. With the full 8.4 V across a 1%-low resistor, `P_R ≤ 8.4²/8118 = 8.69 mW` versus 63 mW standard at 70 °C.

### ngspice results

25 Ω source and lumped 400 nH/40 pF lead. Noise adds 2 pF coupling from an assumed 8.4 V aggressor with 20 ns edges, or `2 pF × 8.4 V / 20 ns = 0.84 mA` during each edge. Open-drain sensitivity uses 50 kΩ pull-up, 100 Ω sink, 180 pF assumed TVS capacitance, 170 pF Zener, 105 pF filter and a −0.18 V shift of the Zener curve. The opposite shift represents cold/high Zener sensitivity. Both shifts are approximate `0.06 + 35 × 0.0035 ≈ 0.18 V`.

ESD uses a charged 150 pF directly at the pad through 330 Ω. `I_SC = 4000/330 = 12.12 A`, `τ = 49.5 ns`, `E = 0.5 × 150 pF × 4000² = 1.20 mJ`. The model uses datasheet-anchored approximate diode curves, lumped capacitance and a negative-only MCU clamp surrogate. It excludes package/return inductance and the calibrated IEC gun waveform. The cold prebias case disconnects the 5 V driver just before the strike to preserve the initial bias while removing its shunt.

| Case | PA1 min…max V | Peak pin injection µA | Rise/fall delay µs | Duty error, pp | R/D1/D2/internal pull-up mW |
|---|---:|---:|---:|---:|---:|
| 3.3 V push-pull | 0.560…2.975 | 0 | 1.80/2.96 | +1.16 | .0445/.00148/.0665/.0923 |
| 5 V push-pull | 0.560…3.207 | 0 | 0.96/3.08 | +2.12 | .239/.00317/.341/.0902 |
| Open drain | 0.560…2.609 | 0 | 20.97/2.70 | −18.28 | .0290/.00115/.0111/.111 |
| Open drain, sensitivity | 0.467…2.415 | 0 | 34.28/2.61 | −31.67 | .0224/.000197/.00811/.101 |
| Open drain, sensitivity, 25% high | 0.467…2.093 | 0 | missed highs | — | .0269/.000052/.000935/.137 |
| 3.3 V push-pull with coupling | 0.560…2.975 | 0 | 1.80/2.96 | +1.16 | .0445/.00150/.0665/.0923 |
| Open drain with coupling | 0.560…2.629 | 0 | 21.01/2.71 | −18.26 | .0291/.00117/.0111/.111 |
| 8.4 V fault, powered | 3.335 | 0 | — | — | 3.11/.00781/2.05/.00003 |
| 5 V DC, FC off | 3.206 | 0 | — | — | .390/.00277/.699/≈0 |
| 8.4 V DC, FC off, nominal / cold shift | 3.335 / 3.508 | 0 | — | — | 3.11/.00781/2.05/≈0 and 2.90/.00781/2.09/≈0 |
| +4 kV, FC on / off | 2.576…3.465 / 0…3.400 | 0 | — | — | 26.2/213000/3.69/.0131 and 36.2/212000/2.78/≈0 |
| −4 kV, FC on idle / off | 1.667…2.576 / −0.133…0 | 0 | — | — | 1.81/15500/.0387/.0667 and .200/15500/0/≈0 |
| +4 kV, FC off, cold, 5 V prebias | 3.377…3.662 | 0 model, physical unverified | — | — | 23.5/215000/4.76/≈0 |

Power is cycle mean or DC, with instantaneous peaks for ESD. C_RPM has zero modeled dissipation, and peak absolute V × I is 1.98 mW in the prebiased case. The simulated MCU clamp current was zero in every case. The powered 8.4 V run returned 0.87 µA through the modeled pull-up. The off-state model opens that pull-up. `results/summary.csv` includes pad voltage, peak power, energy, leakage and edge counts. `results/*.csv.gz` contains waveforms and `cir/*.cir` the decks.

The sandbox denied access to KiCad’s installed Python and DLL, and the automatic approval request failed. I ran with upstream ngspice 46 and portable CPython 3.13.9. The runner defaults to the requested KiCad DLL. [Upstream ngspice 46 DLL](https://sourceforge.net/projects/ngspice/files/ng-spice-rework/old-releases/46/).

```powershell
& ./runtime/python/python.exe -I calc_rpm.py --dll runtime/ngspice/Spice64_dll/dll-vs/ngspice.dll
```

### Firmware configuration

- **Rotorflight** uses `resource FREQ 1 A01`, `timer A01 AF2`, `set freq_input_pull = PULLUP`, `set freq_input_edge = FALLING`, `feature FREQ_SENSOR` and `save`. Reserve TIM5. The driver uses capture interrupts. Set the first `motor_poles` entry to 12 for 6 pulses/mechanical revolution or 2 for 1 pulse/revolution. The current driver accepts `f < 10000` Hz, so raise its `FREQ_INPUT_MAXHZ_DEFAULT` to 12000 in `pg/freq.h` for the full 10 kHz electrical envelope. [Rotorflight capture](https://github.com/rotorflight/rotorflight-firmware/blob/master/src/main/drivers/freq.c), [frequency limit](https://github.com/rotorflight/rotorflight-firmware/blob/master/src/main/pg/freq.h), [RPM scaling](https://github.com/rotorflight/rotorflight-firmware/blob/master/src/main/flight/motors.c).
- **ArduPilot** GPIO backend uses `PA1 RPM_IN INPUT PULLUP GPIO(58)` with a free GPIO ID, `RPM1_TYPE=2`, `RPM1_PIN=58`, `RPM1_SCALING=1/pulses_per_mechanical_rev` (0.166667 for 6, 1 for 1) and `RPM1_MAX` for the mechanical limit. The driver configures a floating input at attach. For open drain, re-enable the pull-up with `hal.gpio->write(last_pin, 1)` after `pinMode` in this board’s RPM backend. Stock IRQ capture requires `dt > 100 µs`. For 10 kHz use a custom TIM5 capture backend with `PA1 TIM5_CH2 TIM5 GPIO(58) PULLUP` and reserve TIM5. [RPM backend](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_RPM/RPM_Pin.cpp), [RPM parameters](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_RPM/AP_RPM_Params.cpp), [ChibiOS GPIO](https://github.com/ArduPilot/ardupilot/blob/master/libraries/AP_HAL_ChibiOS/GPIO.cpp).
- **Betaflight and INAV** document ESC telemetry as their RPM source. I found no stock PA1 RPM-pulse assignment. For U9, FC01REVC already has `USE_BARO_BMP388` on `I2CDEV_1`. Its driver probes 0x76 and accepts both chip IDs. [Betaflight RPM](https://github.com/betaflight/betaflight.com/blob/master/docs/wiki/guides/current/DSHOT-RPM-Filtering.md), [INAV RPM](https://github.com/iNavFlight/inav/blob/maintenance-10.x/docs/Spektrum%20Smart%20ESC.md), [Betaflight BMP388 driver](https://github.com/betaflight/betaflight/blob/master/src/main/drivers/barometer/barometer_bmp388.c).

## Findings

1. **MAJOR — ESD margin at U1.23/RPM.** Cold-shifted +4 kV with 5 V prebias and FC off reached 3.662 V, 62 mV above ST AN4899’s 3.6 V design limit. A trial with 10 kΩ at R_RPM (Vishay `CRCW040210K0FKED`) and 220 pF at C_RPM (Murata `GRM1555C1H221JA01D`), on the same nets, reduced it to 3.598 V and increased corner open-drain rise delay to 41.67 µs. That margin is too small for release. Qualify the final population on the routed board with both discharge polarities and biased/unbiased power states. [Murata 220 pF part list](https://www.murata.com/-/media/webrenewal/tool/library/common-pdf/static-model/component-list-s-mlcc-2506.ashx?cvid=20250805040438000000&la=ja-jp#page=158).
2. **MAJOR — narrow open-drain pulses at J_RPM.1.** The 25 µs released interval misses VIH in the sensitivity case. The 40 µs run detected all six edges and reached 2.369 V. Specify at least 40 µs released-high for the proposed population and verify with the actual ESC. For a 25%-high source this implies `f ≤ 0.25/40 µs = 6.25 kHz`. Use a push-pull source for 10 kHz with narrow highs.
3. **MAJOR — 10 kHz firmware acceptance.** Rotorflight’s strict upper comparison and ArduPilot’s GPIO interval gate exclude the exact design ceiling. Apply the firmware changes above before qualifying capture at 10 kHz.
4. **MAJOR — U9 lifecycle.** BMP388 is electrically and mechanically compatible, but manufacturer production has ended. For the approved swap, allocate and qualify a C779278 lot before releasing assembly. At bring-up read 0x50 from register 0x00 on I2C1 at 0x76.

## Open questions

- What are the selected ESC’s pulse count, shortest released-high interval, output levels and sink impedance at maximum speed? Bench-check the modeled sensitivity and motor-wire coupling, then measure pausing/ramping the FC supply with the ESC still driving.
- Verify ±4 kV contact on the routed unit and sample D_RPM2 I–V over −10 to +60 °C. The Nexperia PDF and Murata individual-part PDF were consulted on the manufacturers’ sites. Local retrieval failed. The Murata component-list PDF is in `datasheets/`.
