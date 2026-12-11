# FC-01 Rev C: Betaflight configuration

`config.h` is the Betaflight 4.5+ board configuration for FC-01 Rev C (STM32H743).

- **Generated:** `rev-c/tools/gen_betaflight.py` writes it from the KiCad netlist and refuses to write it if any of the 49 pin functions disagree with the schematic.
- **Don't edit pins by hand.** Change the schematic generator and re-run:

```powershell
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" -I rev-c/tools/gen_betaflight.py
```

> **Status:** the board has not been built. This config has not been compiled or flown. Treat the first build as bring-up, and confirm the items marked **VERIFY** in `config.h`.

## Build the firmware

1. Clone Betaflight (4.5 or newer) and its config repository:
   ```powershell
   git clone https://github.com/betaflight/betaflight
   ```
   ```powershell
   cd betaflight; git clone https://github.com/betaflight/config src/config
   ```
2. Copy this folder to `src/config/configs/FC01REVC/`.
3. Build:
   ```powershell
   make arm_sdk_install
   ```
   ```powershell
   make CONFIG=FC01REVC
   ```
   The result is `obj/betaflight_*_FC01REVC.hex`.
4. Flash it with Betaflight Configurator. Enter the ROM bootloader with the **BOOT** button: hold BOOT while applying power at J3 with the USB data cable connected, then release.

Some define names change between Betaflight releases. If the build reports an unknown define, compare with a current H743 config in the `betaflight/config` repository (for example `MATEKH743`).

## Pin summary

| Function | Pins | Notes |
|---|---|---|
| Motors 1–4 | PE9, PE11, PE13, PE14 (TIM1) | ESC connector J2 pins 5–8 + pads J10. DShot / bidirectional DShot |
| Motors / servos 5–8 | PD12–PD14 (TIM4), PA15 (TIM2) | Pads J11–J14 (SIG / SERVO_V / GND) |
| Gyro/accelerometer | SPI2: PB13/PB14/PB15, CS PB12, INT PC4 | ICM-42688-P |
| CC2500 receiver | SPI4: PE2/PE5/PE6, CS PE4, GDO0 PE3 | FrSky D8/D16, SFHSS, Redpine |
| Flash / microSD | SPI1 PA4–PA7 / SDIO PC8–PC12, PD2, detect PD3 | Blackbox defaults to microSD |
| UART2 | PA2/PA3 | Debug pads J5 |
| UART4 | PD1/PD0 | GPS (J8), compass on I2C2 PB10/PB11 |
| UART6 | PC6/PC7 | RC receiver port J7 (ELRS/CRSF, SBUS) |
| UART7 RX | PE7 | ESC telemetry |
| UART8 | PE1/PE0 | Spare J9: digital VTX (MSP DisplayPort) |
| VBAT / current | PC0 (`vbat_scale` 128, `vbat_divider` 25 = 5.12) / PC1 | 41.2k/10k divider (1/5.12); current from the ESC |
| Beeper / LED / USB detect | PB0 (TIM3_CH3) / PA0 / PA9 | Beeper moved from PD11 (no timer) so a passive buzzer can be driven. USB VBUS sense: R15 3.3k / R16 5.6k divider (FIX-028) |
| Interrupt lines | PC4 gyro EXTI assigned; PE10 MAG_INT, PE12 BARO_INT, PE15 CC2500 GDO2 not assigned | Reasons in `../../README.md`, FIX-011 |

## First setup in Betaflight Configurator

1. **Board orientation:** the IMU (U7) is on the bottom side, so the target uses `GYRO_1_ALIGN CW0_DEG_FLIP`. Tilt the board in the Setup tab and check roll, pitch and yaw signs; set `align_board_yaw` for your forward edge.
2. **Receiver:**
   - *On-board CC2500:* Receiver tab → **SPI Rx**, provider **FRSKY_X** (or D/SFHSS/Redpine to match your transmitter). Bind with `bind_rx` in the CLI, with the transmitter in bind mode. The 2.4 GHz antenna goes on u.FL J16.
   - *ELRS/CRSF receiver on J7:* Ports tab → UART6 **Serial Rx**; Receiver tab → **Serial**, **CRSF**.
3. **Motors (quad):** Motors tab → DShot300/600, and turn on **bidirectional DShot** for RPM filtering. The config uses
   timer DShot (`DEFAULT_DSHOT_BITBANG DSHOT_BITBANG_OFF`), which is the DMA path checked by `../../check/calc_timers.py`.
   Leave `dshot_bitbang` at `OFF` in the CLI; the bitbang DMA path is not checked. The 4-in-1 ESC connects to J2 (VBAT, GND, current, telemetry, M1–M4). **Check your ESC harness pinout against J2 before connecting.** Then use the Configurator's motor-reordering tool to match your frame.
4. **Battery:** VBAT scale 128 with divider 25 gives exactly 5.12 (Betaflight ratio = scale / divider). Calibrate it with a multimeter. Current scale = 10 × the ESC's current-sensor sensitivity in mV/A × 0.51546. For a 400 mV/A output, start at 2062 and calibrate.
5. **Props off** for all tests until the motor direction and order are confirmed.

## Helicopter use

Use [Rotorflight](https://doc.rotorflight.org/2.3/getting-started/flashing-the-firmware/) for helicopter setup. Apply the following output assignments to an H743 board configuration for FC-01 that already has the correct clocks, USB, gyro and selected receiver set up. The Betaflight header alone does not supply that Rotorflight configuration.

| Rotorflight resource | FC-01 output | GPIO and timer |
|---|---|---|
| MOTOR 1 | M1 (J2/J10) | PE9, TIM1 CH1 AF1 |
| SERVO 1 | M5 (J11) | PD12, TIM4 CH1 AF2 |
| SERVO 2 | M6 (J12) | PD13, TIM4 CH2 AF2 |
| SERVO 3 | M7 (J13) | PD14, TIM4 CH3 AF2 |
| SERVO 4 | M8 (J14) | PA15, TIM2 CH1 AF1 |

Reserve TIM2 for tail PWM and clear any existing resource assignments on these pins before remapping. With motor power disconnected and the servos unplugged, verify center pulse and update rate on J11–J14 before connecting the servos. Power the FC from J3 and the servos from the separate supply.
