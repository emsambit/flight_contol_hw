# FC-01 Rev C pin-header placement

The outline is 38 × 36 mm with the original 30.5 × 30.5 mm mounting-hole pattern. The added 2 mm is on the header side.

The top-side header bank has four rows, numbered 5 through 8. Each row uses a 2.54 mm, 1×3 vertical through-hole header. Viewed from the component side with the USB-C connector at the top, the columns are left to right.

| Row | Ref | S, pin 1 | +, pin 2 | G, pin 3 |
|---|---|---|---|---|
| 5 | J11 | M5 / TIM4 | SERVO_V | GND |
| 6 | J12 | M6 / TIM4 | SERVO_V | GND |
| 7 | J13 | M7 / TIM4 | SERVO_V | GND |
| 8 | J14 | M8 / TIM2 tail PWM | SERVO_V | GND |

The + column connects to the separate servo rail. J17 pad 2 accepts external BEC positive and pad 3 is ground. Leave J17 pad 1 unlinked when using an external BEC. J2 retains M1–M4 for the ESC.

| Port | Ref | Pins in numbered order |
|---|---|---|
| ESC | J2 | VBAT_IN, GND, ESC_CUR, ESC_TLM, M1, M2, M3, M4 |
| Battery | J3 | VBAT_IN, GND |
| Debug UART | J5 | GND, UART2_TX, UART2_RX |
| RC receiver | J7 | 5V, GND, RC_RX, RC_TX |
| GPS | J8 | 5V, GND, GPS_RX, GPS_TX, I2C2_SCL, I2C2_SDA |
| Spare UART | J9 | 5V, GND, UART8_RX, UART8_TX |
| Motor breakout | J10 | M1, M2, M3, M4, GND |
| Buzzer | J15 | 5V, BUZZ_N |
| Servo supply | J17 | VBAT_IN, SERVO_V, GND |

Open `kicad/FC01-RevC.kicad_pro` in KiCad 10. The board remains a placement draft. The schematic and BOM include the new headers. Preserve the placed PCB when editing the schematic. Running the generator with `--pcb` recreates the staged board. The generator's repository-relative Rev B libraries reside in the original repository.
