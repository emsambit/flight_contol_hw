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
4. Flash it with Betaflight Configurator. Enter the ROM bootloader with the **BOOT** button: hold it, plug in USB, release.

Some define names change between Betaflight releases. If the build reports an unknown define, compare with a current H743 config in the `betaflight/config` repository (for example `MATEKH743`).

## Pin summary

| Function | Pins | Notes |
|---|---|---|
| Motors 1–4 | PE9, PE11, PE13, PE14 (TIM1) | ESC connector J2 pins 5–8 + pads J10. DShot / bidirectional DShot |
| Motors / servos 5–8 | PD12–PD15 (TIM4) | Pads J11–J14 (SIG / SERVO_V / GND) |
| Gyro/accelerometer | SPI2: PB13/PB14/PB15, CS PB12, INT PC4 | ICM-42688-P |
| CC2500 receiver | SPI4: PE2/PE5/PE6, CS PE4, GDO0 PE3 | FrSky D8/D16, SFHSS, Redpine |
| Flash / microSD | SPI1 PA4–PA7 / SDIO PC8–PC12, PD2, detect PD3 | Blackbox defaults to microSD |
| UART2 | PA2/PA3 | Debug pads J5 |
| UART4 | PD1/PD0 | GPS (J8), compass on I2C2 PB10/PB11 |
| UART6 | PC6/PC7 | RC receiver port J7 (ELRS/CRSF, SBUS) |
| UART7 RX | PE7 | ESC telemetry |
| UART8 | PE1/PE0 | Spare J9: digital VTX (MSP DisplayPort) |
| VBAT / current | PC0 (scale 30) / PC1 | 20k/10k divider; current from the ESC |
| Beeper / LED / USB detect | PD11 / PA0 / PA9 | |

## First setup in Betaflight Configurator

1. **Board orientation:** set `align_board_*` once the IMU's position on the PCB is fixed. The layout isn't done yet, so `GYRO_1_ALIGN` is a placeholder.
2. **Receiver:**
   - *On-board CC2500:* Receiver tab → **SPI Rx**, provider **FRSKY_X** (or D/SFHSS/Redpine to match your transmitter). Bind with `bind_rx` in the CLI, with the transmitter in bind mode. The 2.4 GHz antenna goes on u.FL J16.
   - *ELRS/CRSF receiver on J7:* Ports tab → UART6 **Serial Rx**; Receiver tab → **Serial**, **CRSF**.
3. **Motors (quad):** Motors tab → DShot300/600, and turn on **bidirectional DShot** for RPM filtering. The 4-in-1 ESC connects to J2 (VBAT, GND, current, telemetry, M1–M4). **Check your ESC harness pinout against J2 before connecting.** Then use the Configurator's motor-reordering tool to match your frame.
4. **Battery:** VBAT scale 30 should read correctly. Calibrate it with a multimeter. Current scale = your ESC's current-sensor mV/A × 0.641 (the on-board 5.6 k / 10 k divider).
5. **Props off** for all tests until the motor direction and order are confirmed.

## Helicopter use

Betaflight is a multirotor firmware; it has no helicopter swashplate mixer. For the sub-250 g helicopter use **Rotorflight** (a helicopter-specific Betaflight fork; the same pin map applies) or ArduPilot TradHeli. Use M5–M8 (TIM4) for the swashplate servos and M1 for the main ESC, so the servo timer can run at servo frame rates independently of the ESC timer.
