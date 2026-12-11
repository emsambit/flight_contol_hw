# FC-01 Rev C: 1S–2S flight controller (sub-250 g heli / multirotor)

**Rev D candidate routed.** See [routing status](ROUTING-STATUS.md) for the routing history.

| | |
|---|---|
| Spec, pin map and decisions | [SPEC.md](SPEC.md) |
| 2S helicopter wiring and bench checks | [INSTALL-HELI.md](INSTALL-HELI.md) |
| Schematic (PDF) | [FC01-RevC-schematic.pdf](FC01-RevC-schematic.pdf) |
| BOM (purchased parts) | [FC01-RevC-bom.csv](FC01-RevC-bom.csv): 144 parts / 73 lines. Pads, test points and Tag-Connect are excluded |
| KiCad project | `kicad/FC01-RevC.kicad_pro` (KiCad 10.0.8) |
| Firmware targets | [firmware/](firmware/README.md): Betaflight, Rotorflight 4.6, ArduPilot, INAV 8 (pin and timer checks in `firmware/check/`) |
| Source of truth | `tools/gen_revc.py` holds the parts list and pin→net map. **Edit it, then regenerate.** `design.json` is its readable dump |

## Regenerate and check

```powershell
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" rev-c/tools/gen_revc.py --pcb
kicad-cli sch erc --exit-code-violations rev-c/kicad/FC01-RevC.kicad_sch
kicad-cli pcb drc --schematic-parity rev-c/kicad/FC01-RevC.kicad_pcb
```

- `--pcb` **rebuilds the board from scratch.** Use it only until layout starts.
- After that, change the schematic in KiCad, then run *Tools → Update PCB from Schematic*. (Or keep the generator as the source and stop using `--pcb`.)

KiCad 10.0.8 checks on Rev D candidate 31488ad reported **0 ERC violations** and
**0 DRC violations, 0 unconnected items, and 0 schematic-parity issues** with zone refill.
Both checks exited 0. The archived evidence includes the JSON reports, commands and checksums.
[Rev D candidate ERC and DRC reports](https://github.com/emsambit/fixer_hw_flc/blob/6373903b2db5348f58411a9fb4d9ac807d6aada2/records/WP00/evidence/rev-d-31488ad/README_r2.md)

## What's on it
- **MCU and sensors:** STM32H743VIT6 with an 8 MHz crystal; ICM-42688-P on its own SPI2 bus; BMP390, MMC5983MA and TMP117 on I2C1, with the barometer and magnetometer interrupts wired. See [SPEC §2](SPEC.md#2-mcu-usb-and-reset) and the [BOM](FC01-RevC-bom.csv). Governor RPM input on PA1 (J18).
- **Logging:** 16 MB W25Q128 flash plus a 4-bit microSD slot (Hirose DM3AT) with card detect.
- **Power:**
  - 1S–2S input through a P-FET reverse-polarity switch and a TVS, plus an RC snubber. A second TVS (D10) clamps the raw battery input at J3.
  - TPS630701 buck-boost to 5 V, then AP63203 to 3.3 V. See [SPEC §3](SPEC.md#3-power-tree) and the [BOM](FC01-RevC-bom.csv).
  - USB-C powers the 3.3 V domain on its own (MCU, sensors, flash, SD, receiver) for setup, DFU and log download. D2 (USB VBUS) and D8 (+5V) form a B5819WS diode-OR into the AP63203 input only. USB never feeds +5V, the 5 V ports or the motors.
  - **Battery wiring.** For a 2S heli, leave ESC harness J2.2 unwired and run a dedicated FC ground from the pack distribution point to J3.2. Qualify one positive feed, either J2.1 or J3.1, with the other unwired. For a 1S build, feed the FC only through J3.1 (+) and J3.2 (−). Use J3 for standalone battery wiring. The 2S heli wiring is pending qualification under amended D-05. See the [installation wiring and checks](INSTALL-HELI.md).
- **Outputs:** 8 DShot/PWM outputs.
  - M1–M4 on TIM1: ESC connector plus pads.
  - M5–M7 on TIM4: cyclic servo pads. M8 on TIM2: independent tail PWM. Pull-downs are 100 kΩ on M5–M7 and 4.7 kΩ (R34) on M8, since PA15 has a pull-up at reset. **Servo power has its own input** at the J17 pads (SERVO+, GND) next to the servo headers. Use an external BEC for the 2S heli installation.
- **On-board 2.4 GHz receiver:** TI CC2500 on SPI4 with the TI reference balun and filter and a u.FL antenna connector. Works with Betaflight's SPI receiver (FrSky D8/D16, SFHSS, Redpine). No PA/LNA yet; see SPEC §6a.
- **Ports:**
  - JST-SH connectors: RC receiver (USART6), GPS + compass (UART4 + I2C2), spare UART8. Their 5 V comes through U13, a 0.5 A current-limited switch, so a shorted cable cannot brown out the FC.
  - ESC 8-pin (VBAT, GND, current, telemetry on UART7, M1–M4).
  - Pads: buzzer driver (PB0, TIM3: passive or active buzzer), debug UART.
  - Tag-Connect TC2030 for SWD; one BOOT button; power and status LEDs.

## Board
40 × 40 mm, 6 layers (JLC 1.6 mm stackup, ENIG, filled and capped vias), 4× M3 holes on the 30.5 × 30.5 mm pattern. Top-side 2.54 mm servo header bank. See [the pin map](PLACEMENT.md), [routing status](ROUTING-STATUS.md) and [fab notes](FAB-NOTES.md).
