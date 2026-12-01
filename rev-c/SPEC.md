# FC-01 Rev C: flight controller specification (draft for review)

Rev C turns FC-01 from a 5 V bench sensor/logging board (Rev B) into a flight controller for a **sub-250 g helicopter** (also usable on multirotors).

**Status:** specification and pin map only. No schematic or layout exists yet.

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
VBAT 2.8-9.0 V ─► reverse-polarity P-FET ─► TVS ─┬─► 5V buck-boost (TPS63070 class, ~2 A) ─┬─► 5V rail: RC Rx, GPS, buzzer, (servos*)
 (ESC connector)                                  │                                           └─► AP63203 buck ─► 3V3: MCU, sensors, SD, flash
                                                  ├─► VBAT divider ─► ADC (PC0)
                                                  └─► SERVO rail* (VBAT direct, default)
```

- **Why buck-boost:** a 1S cell (3.0–4.2 V) sits below 5 V, and a 2S pack (up to 8.4 V) sits above it.
  - A buck alone (like Rev B) can't make 5 V on 1S.
  - A boost alone can't regulate on 2S.
  - Candidate: **TI TPS63070** (VIN 2–16 V, adjustable output). **VERIFY** output current in boost mode at 3.0 V input against the 5 V load budget below.
- **3.3 V:** AP63203 fed from the 5 V rail. Its 3.8 V minimum input is met, and its behaviour is already characterised in `rev-b-candidate/sim/power_path`.
- **Input protection:** P-FET ideal-diode style reverse-polarity protection (a Schottky drop is too costly at 1S), plus a TVS sized for 9 V working voltage. Re-use the Rev B RC snubber idea on the input. **VERIFY** with the power-path simulation once parts are chosen.
- **\*Servo rail — DECIDE:**
  - Micro-heli servos are usually rated for 1S or 2S HV, so the default is **servos powered straight from VBAT**, through a solder-jumper selector.
  - The alternative is the 5 V rail. Servo stall currents (3–4 × ~0.8–1.5 A) would exceed what the buck-boost can supply on 1S.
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
| Status LED | PA0 | | Unchanged; add a second LED on PE3 if space allows |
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

## 6. Open decisions before the schematic

1. **ESP32-C3-MINI-1 module (13.2 × 16.6 mm): drop it?** It probably won't fit on 36 × 36 mm next to the LQFP-100, MicroSD and connectors. Wireless telemetry can come from the receiver (ELRS telemetry, backpack) or the spare UART. **Recommendation: drop it.**
2. **Servo rail source:** VBAT direct (recommended for 1S/2S HV micro servos) or 5 V.
3. **Bench parts:** drop the INA226 (bench input monitor, replaced by the battery ADC + ESC current) and TMP117? **Recommendation: drop the INA226 and keep the TMP117** (it's small, and IMU temperature logging is useful).
4. **Servo connection:** headers or solder pads.

## 7. Next steps

1. Get your answers to §6.
2. Rev C schematic in KiCad, built from the Rev B schematic (shared parts reused) plus the power tree and connectors above. Check it with ERC, then commit.
3. Re-run the power-path simulation with the buck-boost and 1S/2S inputs (brown-out at 1S under servo load is the key case).
4. **Layout:** 36 × 36 mm, 6 layers, placement and routing in the KiCad GUI (interactive router for the USB pair and the IMU area). DRC with schematic parity.
