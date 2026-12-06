# FC-01 Rev C pin-header placement

The outline is 40 × 40 mm with the original 30.5 × 30.5 mm mounting-hole pattern centred on it (holes at 4.75 / 35.25 mm). Parts are placed by `tools/place_parts.py` from `tools/placement_plan.json`.

The top-side header bank has four rows, numbered 5 through 8. Each row uses a 2.54 mm, 1×3 vertical through-hole header. Viewed from the component side with the USB-C connector at the top, the columns are left to right.

| Row | Ref | S, pin 1 | +, pin 2 | G, pin 3 |
|---|---|---|---|---|
| 5 | J11 | M5 / TIM4 | SERVO_V | GND |
| 6 | J12 | M6 / TIM4 | SERVO_V | GND |
| 7 | J13 | M7 / TIM4 | SERVO_V | GND |
| 8 | J14 | M8 / TIM2 tail PWM | SERVO_V | GND |

The + column connects to the separate servo rail. J17 (top side, below J14, between J2 and the H4 hole) is the servo supply input: pad 1 SERVO+, pad 2 GND, for 20 AWG leads from an external BEC (or the battery, for HV servos only). J2 retains M1–M4 for the ESC.

| Port | Ref | Pins in numbered order |
|---|---|---|
| ESC | J2 | VBAT_IN, GND, ESC_CUR, ESC_TLM, M1, M2, M3, M4 |
| Battery | J3 | VBAT_IN, GND |
| Debug UART | J5 | GND, UART2_TX, UART2_RX |
| RC receiver | J7 | +5V_PORTS, GND, RC_RX, RC_TX |
| GPS | J8 | +5V_PORTS, GND, GPS_RX, GPS_TX, I2C2_SCL, I2C2_SDA |
| Spare UART | J9 | +5V_PORTS, GND, UART8_RX, UART8_TX |
| Motor breakout | J10 | M1, M2, M3, M4, GND |
| Buzzer | J15 | +5V, BUZZ_N |
| Servo supply | J17 | SERVO_V, GND |

Open `kicad/FC01-RevC.kicad_pro` in KiCad 10. The board is placed and routed (branch `rev-c-fab`). The schematic and BOM include the new headers. Preserve the placed PCB when editing the schematic. Running the generator with `--pcb` recreates the staged board. The generator's repository-relative Rev B libraries reside in the original repository.
