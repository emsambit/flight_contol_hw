> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** See the pinned Rev C validation run for current evidence.

> Copy of Codex Task J report (2026-12-07). Links to `.verify/`, `datasheets/` and `../H_rpm_baro` point into the reviewer workspace, not this repo. The targets are in `../firmware/`; re-run the checks with `python firmware/check/calc_pins.py` and `calc_timers.py`.

# FC01 Rev C firmware targets | Task J

## Scope

FC01REVC targets for Rotorflight 4.6.0 (RF 2.3), ArduPilot master `e4bb1f3f`, and INAV 8.0.1. Checked the working Rev C netlist with U1.23 on RPM and U9 populated as BMP388. Betaflight is a read-only comparison. The checks cover source, generated configuration and the builds listed below. Bench operation is UNVERIFIED.

Install the Rotorflight and INAV files in the corresponding upstream `src/main/target/FC01REVC/` directory. Install the ArduPilot files in `libraries/AP_HAL_ChibiOS/hwdef/FC01REVC/`.

## Checks

| Firmware | Build | Pins | Timer / DMA | Evidence |
|---|---|---|---|---|
| Rotorflight 4.6.0 | PASS | PASS, 51 mappings | PASS | ARM GCC 9.3.1 linked and generated [HEX](.verify/rotorflight/obj/rotorflight_4.6.0_FC01REVC.hex). [Matek H743 source](https://github.com/rotorflight/rotorflight-firmware/tree/118e9120260bb33f46df4f92052fb0e9fd4e9ebc/src/main/target/MATEKH743) |
| ArduPilot master | UNVERIFIED | PASS, 65 mappings | PASS for the reference heli | Both hwdefs generated headers and linker scripts. WSL access was denied in the sandbox, so application and bootloader binaries remain unverified. [Matek H743 source](https://github.com/ArduPilot/ardupilot/blob/e4bb1f3fbd0e2d3432ed254c6b89f1a72666f64d/libraries/AP_HAL_ChibiOS/hwdef/MatekH743/hwdef.dat) |
| INAV 8.0.1 | PASS | PASS, 43 mappings | PASS | ARM GCC 13.2.1 linked and generated [HEX](.verify/inav-build/inav_8.0.1_FC01REVC.hex). Windows path and build-tool fixes were confined to the verification checkout. GCC reported newlib syscall-stub and serial LTO warnings. [Matek H743 source](https://github.com/iNavFlight/inav/tree/ae47bcba018270eb5db6f04bef7dbde2b781d579/src/main/target/MATEKH743) |
| Betaflight comparison | UNVERIFIED | PASS, 58 mappings | PASS for timer-channel DShot | Checked existing config with burst off and the upstream H7 timer table. [H7 timer definitions](https://github.com/betaflight/betaflight/blob/master/src/platform/STM32/timer_stm32h7xx.c) |

- [Pin table](pins_check.txt) and [checker](calc_pins.py). A test copy with MOTOR1 assigned to PE11 exited 1 and identified U1.41 as M2. LQFP100 numbering from DS12110 Rev 11 Fig. 5 and Table 9. [ST DS12110](datasheets/ST_DS12110.pdf)
- [Timer table](timers_check.txt) and [checker](calc_timers.py). A test copy with the ArduPilot TIM2 stream set to TIM1's stream exited 1. TIM1 is the ESC bank, TIM4 is the 333 Hz swash bank, TIM2 is the tail timebase, TIM3 drives the beeper, and TIM5 is free of motor outputs. AFs are from DS12110 Table 10 and requests from RM0433 Rev 9 Table 124, pp. 697–698. [ST RM0433](datasheets/ST_RM0433.pdf)
- **ADC.** R3/R4 give `(20 + 10)/10 = 3.00`. U12 connects R6 and R7 in parallel when powered. Nominal current gain is `(10 || 10)/(4.7 + (10 || 10)) = 5/9.7 = 0.51546`, neglecting switch on-resistance. At an example ESC gain of 400 mV/A, PC1 sees 206.19 mV/A. Rotorflight uses 30/2062, INAV uses 300/2062, and ArduPilot uses 3.00 V/V and `1/0.20619 = 4.85 A/V`. Calibrate current gain and offset with the fitted ESC. [TI TS5A3160 electrical characteristics](datasheets/TI_TS5A3160.pdf)
- **Sensors and logging.** SPI2 carries U7 ICM-42688-P. U9.5 is grounded and R18 pulls U9.6 high for I²C1 at 0x76. U8 MMC5983MA uses I²C1 at 0x30 in ArduPilot. U4 TMP117 shares I²C1 at board level. SDMMC1 uses four data lines. SPI1 NOR is available as an alternative logging backend. [BMP388 DS001 §5.2, p. 40](datasheets/BST-BMP388-DS001.pdf) · [MMC5983MA I²C interface](datasheets/MEMSIC_MMC5983MA.pdf)
- **Rotorflight defaults.** M5/M6/M7 are S1/S2/S3 on the J11/J12/J13 servo rail and share TIM4 at 333 Hz. M8/S4 is the tail on J14 with its own TIM2 timebase. M1 on J2.5 is the main ESC at 250 Hz PWM by default. M2–M4 are spare. This follows the NEXUS-XR grouping and keeps the tail rate independent. UART6/J7 defaults to CRSF and UART7 RX/J2.4 to ESC telemetry. For FrSky on U11 SPI4, enable RX_SPI, disable RX_SERIAL and set `rx_spi_protocol` for the receiver. FREQ1 is PA1/TIM5_CH2 AF2, falling-edge with pull-up. Set the first motor_poles entry to twice the measured pulses per mechanical revolution. [NEXUS-XR defaults](https://github.com/rotorflight/rotorflight-targets/blob/bc4e74ee704b2affc06900f67fa93b4b3248a7be/configs/RDMS-NEXUS_XR.config)
- **ArduPilot defaults.** SERIAL0–5 are USB, USART6 RC, UART4 GPS, UART8, USART2 and UART7 ESC telemetry. SPI2 uses Invensensev3. I²C2 is external at J8.5/6. Private board ID 65000 matches both hwdefs. Flash the private bootloader through STM32 DFU/SWD. The application starts at 0x08020000 after the 128 KiB bootloader allocation. CH1 bidir capture reuses the TIM1 update stream after TX. Stock ChibiOS sends one DShot burst per timer bank, so M1–M4 cannot each have a dedicated TX stream. The checked heli allocation uses M1 only for DShot and assigns PWM to M5–M8.
- **INAV defaults.** UART6 is CRSF and UART7 is ESC telemetry. All eight outputs use the stock timer mapping. For mixed motor/servo use, put TIM1 in MOTORS mode and TIM4/TIM2 in SERVOS mode. INAV 8.0.1 uses one global `servo_pwm_rate`. TIM2 is electrically independent for the tail, and an independent tail rate would require firmware support.

## Findings

1. **MAJOR — RPM input envelope at J18.1/U1.23.** The current D11 SD09-7, R40 10 kΩ, D12 3.0 V Zener and C59 220 pF match the Task I H-alt simulation. The open-drain 10 kHz, 25%-high corner reached 1.945 V against a 2.31 V VIH requirement. Use a conditioned push-pull source at J18.1 with return at J18.2 and qualify its pulse widths on the board. Stock Rotorflight requires frequency below 10 kHz. ArduPilot's stock GPIO backend requires edges more than 100 µs apart and sets GPIO 58 floating on attach. For stock ArduPilot GPIO capture set `RPM1_TYPE=2`, `RPM1_PIN=58` and `RPM1_SCALING=1/pulses_per_mechanical_rev`. The full 10 kHz envelope needs the Rotorflight limit change and ArduPilot TIM5 capture work described in Task H. [Task H](../H_rpm_baro/REPORT.md) · [Task I sweep](../I_rpm_debate/results/debate.csv)
2. **MAJOR — INAV feature gaps.** INAV 8.0.1 has no CC2500 SPI RX, no MMC5983MA driver and no stock PA1 pulse RPM backend. Use external CRSF at J7, an INAV-supported compass on J8 I²C2 if required, and ESC telemetry on J2.4 for RPM. U11 remains available to Rotorflight and Betaflight. INAV 8.0.1 also lacks the native swash/governor path for a traditional helicopter. [INAV 8.0.1 mixer](https://github.com/iNavFlight/inav/blob/8.0.1/src/main/flight/mixer.c)
3. **MINOR — servo power is separate.** J11–J14 pin 2 connects to SERVO_V. Feed the selected servo voltage from the BEC at J17.1 with ground at J17.2. This applies even when the FC is powered from J2 or J3.

## Open questions

- **VERIFY orientation.** U7 is bottom-side. The target defaults are flip/roll-180 candidates. Verify forward direction and all three axes on the assembly, plus U8 compass rotation in ArduPilot.
- Verify U9 reads chip ID 0x50 on I²C1 at 0x76. Bench-check SD logging, buzzer/LED, CRSF, ESC telemetry, motor/servo timing and the calibrated VBAT/current readings.
- Confirm ESC pulses per mechanical revolution and the shortest high time, the selected tail center/rate, and the official ArduPilot board ID before distributing binaries.
