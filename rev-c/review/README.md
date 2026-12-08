> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** See the pinned Rev C validation run for current evidence.

# Rev C fab design review (2026-12-06)

Section-by-section circuit review against manufacturer datasheets. Each `codex-*.md` is the reviewer's raw report. Every
finding was then checked against the datasheet before acting on it; the accepted changes and the known limits are in
`../FAB-NOTES.md` ("Design review").

Disposition of the findings marked BLOCKER or MAJOR:

| Section | Finding | Disposition |
|---|---|---|
| A | Q1 at 6 A / 15 A | Rejected: motor current goes battery → ESC; Q1 carries only the FC (≈1 A worst case, ≈85 mW) |
| A | J2.1 is ahead of Q1 | Accepted as a limit: the ESC supplies the FC; power 1S builds through J3 |
| A | TVS clamp 15.4 V > TPS63061 12 V operating | Accepted: below the 17 V absolute maximum, transient only |
| A | VBAT_SENSE overvoltage at 15.4 V | Rejected: needs 0.48 ms of sustained clamp; the 0.67 ms RC filters hot-plug spikes |
| B | C5/C6 effective capacitance | Fixed: 22 µF 25 V 0805 |
| B | No vias in U10's thermal pad | Partly fixed: U1's pins sit above the pad; 2 stitching vias added, thermal check at bring-up |
| B | Port short at 1S, C7–C9 derating | Accepted limit / rejected (28 µF effective ≥ TI's 22 µF) |
| C | L2 part number does not exist | Fixed: XAL4030-332MEC |
| C | PA9 VBUS sense with Betaflight's pull-down | Fixed: R15/R16 3.3 k / 5.6 k |
| C | Schottky OR margin, TPS2116 swap | Rejected for this spin: ≥ 4.75 V ports leave margin over U3's 3.8 V minimum |
| D | C58 effective capacitance | Fixed: 22 µF 25 V 0805 |
| D | C15/C16 16 V headroom (also C1, section A) | Fixed: 22 µF 25 V 1206 |
| D | Port short, J2 at 1S, servo logic level | Accepted limits, documented |
| E | DShot burst DMA, I²C 800 kHz default | Fixed in the Betaflight target |
| E | Gyro alignment | Documented: set the *_FLIP alignment at bring-up |
| E | Y1 load, VCAP, SD clock skew, BMP390 ramp | Rejected after calculation (see FAB-NOTES) |
| F | No vias in U11's exposed pad | Fixed: 5 GND vias in the pad |
| F | Decoupling on the bottom side | Rejected: C44–C48 sit directly under U11, one via away |
| G | NEXUS-XR port parity: no RPM input | Fixed: J18 RPM pad on PA1 (TIM5_CH2), protected input stage (H, I) |
| H | BMP390 chip ID 0x60 rejected by Rotorflight 4.6 | Fixed: U9 → BMP388 (same land and wiring). BMP388 is EOL at Bosch: LCSC C779278, check stock |
| H | RPM ESD margin at PA1 | Debated in round 2 (`codex-I_rpm_debate.md`): 10 k / 220 pF / BZX38450-B3V0 chosen, limits documented |
| H | Open-drain sensors with short highs | Accepted limit: ≥ 40 µs released-high; push-pull to 10 kHz |
| J | Firmware targets (Rotorflight 4.6, ArduPilot, INAV 8) | Done: `../firmware/`. Rotorflight and INAV built to HEX; ArduPilot hwdef generated, binary build unverified. Pin and timer/DMA checks PASS (`../firmware/check/`) |
| J | INAV has no CC2500 SPI RX, MMC5983 driver or PA1 RPM input | Accepted: INAV builds use CRSF on J7, a GPS-module compass and ESC-telemetry RPM |
