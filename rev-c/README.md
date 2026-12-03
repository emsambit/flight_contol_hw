# FC-01 Rev C: 1S–2S flight controller (sub-250 g heli / multirotor)

**Schematic complete and checked. Layout not started. Not for fabrication.**

| | |
|---|---|
| Spec, pin map and decisions | [SPEC.md](SPEC.md) |
| Schematic (PDF) | [FC01-RevC-schematic.pdf](FC01-RevC-schematic.pdf) |
| BOM (purchased parts) | [FC01-RevC-bom.csv](FC01-RevC-bom.csv): 129 parts / 63 lines. Pads, test points, the jumper and Tag-Connect are excluded |
| KiCad project | `kicad/FC01-RevC.kicad_pro` (KiCad 10.0.8) |
| Source of truth | `tools/gen_revc.py` holds the parts list and pin→net map. **Edit it, then regenerate.** `design.json` is its readable dump |

## Regenerate and check

```powershell
& "$env:LOCALAPPDATA\Programs\KiCad\10.0\bin\python.exe" rev-c/tools/gen_revc.py --pcb
kicad-cli sch erc --exit-code-violations rev-c/kicad/FC01-RevC.kicad_sch
kicad-cli pcb drc --schematic-parity rev-c/kicad/FC01-RevC.kicad_pcb
```

- `--pcb` **rebuilds the board from scratch.** Use it only until layout starts.
- After that, change the schematic in KiCad, then run *Tools → Update PCB from Schematic*. (Or keep the generator as the source and stop using `--pcb`.)

Current results: ERC **0**. DRC **0 violations, 0 schematic-parity issues**, 394 unconnected (unrouted ratsnest, expected).

## What's on it
- **MCU and sensors:** STM32H743VIT6 with an 8 MHz crystal; ICM-42688-P on its own SPI2 bus; BMP390, MMC5983MA and TMP117 on I2C1, with the barometer and magnetometer interrupts wired.
- **Logging:** 16 MB W25Q128 flash plus a 4-bit microSD slot (Hirose DM3AT) with card detect.
- **Power:**
  - 1S–2S input through a P-FET reverse-polarity switch and a TVS, plus an RC snubber.
  - TPS63061 buck-boost to 5 V, then AP63203 to 3.3 V.
  - USB-C powers only the 3.3 V domain (MCU, sensors, logging, radio) through a diode-OR into the AP63203 input. It never back-feeds +5V.
- **Outputs:** 8 DShot/PWM outputs.
  - M1–M4 on TIM1: ESC connector plus pads.
  - M5–M8 on TIM4: servo pads with 100 k pull-downs. **Servo power has its own path:** J17 heavy pads (BAT+ / SERVO+ / GND), unlinked by default. Link it for HV servos on the battery, or feed an external BEC. Battery must enter via J3.
- **On-board 2.4 GHz receiver:** TI CC2500 on SPI4 with the TI reference balun and filter and a u.FL antenna connector. Works with Betaflight's SPI receiver (FrSky D8/D16, SFHSS, Redpine). No PA/LNA yet; see SPEC §6a.
- **Ports:**
  - JST-SH connectors: RC receiver (USART6), GPS + compass (UART4 + I2C2), spare UART8.
  - ESC 8-pin (VBAT, GND, current, telemetry on UART7, M1–M4).
  - Pads: buzzer driver, debug UART.
  - Tag-Connect TC2030 for SWD; one BOOT button; power and status LEDs.

## Board
36 × 36 mm, 6 layers, 4× M3 holes on the 30.5 × 30.5 mm pattern. In the starter `.kicad_pcb`, all footprints are staged in columns to the right of the outline, grouped by function, ready to place.
