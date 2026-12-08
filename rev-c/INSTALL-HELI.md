# FC-01 Rev D · 2S helicopter installation (and 1S power rules)

> **DRAFT: PENDING WP08 SIMULATION PROOF.** The wiring rules marked ⚠ implement owner decisions D-02, D-04 and D-05 as amended on 2026-12-08. They are not yet proven: D-05 requires the WP08 Rev D heli simulation (change request CR-WP03-03 r2, topologies H1/H2) and then a bench measurement before this text is released. Until then, do not fly a Rev D board on the strength of this page. Numbers marked "Rev C model" come from the archived Rev C simulation at `35d6a54` and are re-run for Rev D by WP08. Corrective-action records: `fixer_hw_flc/records/WP03/FIX-004_analysis_r1.md`, `FIX-002_analysis_r1.md`; `records/WP02/FIX-003_analysis_r1.md`.

The voltages and currents below come from the heli simulation and Task K calculations. Use the bench checks to qualify the actual ESC, BEC, servos and pack. [Heli simulation, §§4–6](review/heli-sim/REPORT.md)

## Supported installations

Only the wiring below is supported (D-05 (c)). Any other topology is **not supported**, including: dual feed through J2.1 and J3.1, J2.2 used as the FC ground, powering a 1S build through J2, or servos powered from a 1S FC pack.

## Wiring ⚠

| Connection | Where to wire it |
| --- | --- |
| Pack distribution point | Run both pack conductors to the main ESC, tail ESC and BEC inputs. Return all power negatives to the same pack point. Keep the main ESC negative short and thick. |
| **FC ground** ⚠ | Run a **dedicated FC ground lead, 20 AWG copper, at most 15 cm**, from the pack distribution point negative to **J3.2** (marked −). This is the only ground connection between the FC and the pack. |
| **J2.2 (ESC harness GND)** ⚠ | **Do not connect.** Remove or cut the J2.2 conductor in the ESC harness and insulate both ends, or use a harness without that wire. The ESC signals (J2.3 current, J2.4 telemetry, J2.5 main signal) then reference the FC through the pack distribution point. |
| FC power, 2S ⚠ | One of the two WP08-proven options (the final text keeps only the option that passes): **H1** pack + through the ESC harness at **J2.1**, with J3.1 unwired; or **H2** pack + by a dedicated lead to **J3.1**, with J2.1 unwired. Never wire both J2.1 and J3.1. |
| BEC output | Solder BEC positive to J17.1 (`SERVO_V`, marked +) and negative to J17.2 (GND, marked −). Use 20 AWG copper or heavier for both leads, at most 15 cm each. |
| Servo braking capacitor | **Mandatory**, see the next section. |
| Optional external RPM sensor ⚠ | Wire its signal to J18.1. Whether J18.2 may return to the main ESC with J2.2 open is part of the WP08 run. Until then, take J18.2 to FC ground only and measure its current (bench check 3). |

Why J2.2 is left open: with J2.2 connected, the FC ground lead and J2.2 form a loop with the main ESC negative lead, and part of the motor return current flows through the JST-SH contact. In the Rev C model every archived wiring put more than 1.00 A RMS through J2.2 during the sustained punch: **1.05 A** with J2 only and **1.36 A** with J3 also wired, against JST's **1 A per contact with 28 AWG**. Re-analysis of the archived waveforms gave 1.007–1.358 A in all seven scenarios, including the "all fixes" case (records `FIX-004_analysis_r1.md` §1). Moving FC power to J3 while J2.2 stays tied does not help (Task K: 1.46 A). With J2.2 open, no current can flow through that contact. [Heli simulation, §§4.4 and 5.3](review/heli-sim/REPORT.md) · [JST SH datasheet, p. 1](https://www.jst.com/wp-content/uploads/2025/06/eSH.pdf)

The baseline servo minimum was **4.82 V** (Rev C model) during collective and a servo stall, only 20 mV above the 4.8 V simulation limit. Short, heavy BEC output leads preserve that margin. [Heli simulation, §5.6](review/heli-sim/REPORT.md)

## 1S builds ⚠

- Power a 1S build **through J3 only** (J3.1 +, J3.2 −). Do not use J2.1/J2.2 for 1S power. At 1S the FC draws about 2–3 A, above the JST-SH 1 A contact rating (records `WP02/FIX-003_analysis_r1.md` §1). (D-05 as amended)
- **Power-up minimum: 3.3 V per cell under load.** The 5 V converter (TI TPS630701) needs at least 3.0 V at its input to start. Once running, the FC continues down to about **2.7 V** under load; WP08 confirms the final value. (D-02 as amended; [TI SLVSC58B §7.5](https://www.ti.com/lit/ds/symlink/tps63070.pdf))
- Never power servos from the 1S FC pack. Use a separate BEC or pack on J17.

## Servo braking capacitor (mandatory) ⚠

**This part is required for every installation that powers servos through J17 (D-04).** Fit a **Panasonic EEUFR1C102** radial low-ESR electrolytic, **1000 µF, 16 V, ±20%**, or an alternate approved by the program (WP04). With the battery disconnected, solder its positive lead to J17.1 and its negative stripe lead to J17.2, in parallel with the BEC wires. If the body will not fit at the pads, splice it into the BEC output pair immediately next to J17. Keep the leads short, insulate both joints and secure the body against vibration. Panasonic specifies **1.79 A RMS ripple at 100 kHz and 105 °C** and **28 mΩ maximum impedance at 100 kHz and 20 °C**. [Panasonic FR datasheet, Standard Products, p. 4](https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1259.pdf#page=4)

The Rev D board adds its own bulk capacitor at J17 (220 µF polymer, part pending WP04) and a source-controlled TVS (Littelfuse SMF9.0CA). These cover light servo braking and protect the board if the installer capacitor is missing. They do **not** replace the 1000 µF: worst-case three-servo braking needs about 0.75–0.8 mF in total (records `FIX-002_analysis_r1.md` §1). In the Rev C model the J17 peak was **13.6 V** with stock capacitance and **7.47 V** with the 1000 µF. [Heli simulation, §§4.5 and 5.1](review/heli-sim/REPORT.md)

**Pre-flight capacitor check** ⚠ (before first flight and after any work on the servo supply): disconnect the BEC and the pack, and measure the capacitance across J17.1–J17.2 with a component tester. **Pass at ≥ 976 µF**: the 1000 µF capacitor and the 220 µF on-board part, each at −20 % tolerance. A lower reading means the installer capacitor is missing, open or wired wrongly. Do not fly. The threshold is final once WP04 fixes the on-board part and WP08 confirms it.

## Battery, BEC and ESC cutoff

- Choose a healthy, low-resistance 2S pack. Measure pack DC resistance as `ΔV/ΔI` on a representative load step at low charge and at the coldest intended operating temperature. The simulation used **30 mΩ at 7.6 V** in the baseline. The tired **45 mΩ at 6.8 V** case sagged to **4.7 V** at the distribution point during the **35 A** main punch. The BEC dropped out and the servo supply fell to **1.50 V** at the servo. A larger or lower-resistance pack helps. As a first-pass resistance budget use `(open-circuit voltage − required loaded voltage) / total pack current`, including shared wiring drop and all loads. [Heli simulation, §§1, 4.5 and 5.2](review/heli-sim/REPORT.md)
- A wider-input BEC alone does not fix a tired pack. Re-simulated with all fixes and a BEC that runs down to 3.5 V input (`flight_2s_low_fixed`), the spike is gone but the servos still dip to **3.70 V** in the punch, because the pack itself collapses. With a healthy pack and all fixes (`flight_2s_fixed`) the servos stay at **5.21–7.31 V**. The pack is the fix. Choose a BEC whose datasheet supports regulation at the required servo current and setpoint down to about **4 V input**, or use a **5.0–5.5 V** setpoint if the servos meet their voltage and torque requirements there and the BEC has sufficient input headroom. The modeled **6 V** BEC had a **5 V** undervoltage shutdown. Check the real BEC's regulation and dropout at late-pack voltage under simultaneous servo load. [Heli simulation, §§1 and 5.2](review/heli-sim/REPORT.md)
- Set the ESC's 2S low-voltage cutoff to **at least 6.4 V** (**3.2 V/cell**) and confirm the ESC detects two cells. Verify the loaded pack voltage stays above the cutoff in the intended flight envelope. [Heli simulation, §5.2](review/heli-sim/REPORT.md)

## Optional ESC telemetry resistor

Insert **1 kΩ** in series with the telemetry conductor between the ESC and **J2.4**, close to the FC end of the harness. Cover the resistor and joints with heat-shrink and strain-relieve the splice. The telemetry net runs directly to **U1.37 (PE7)**. It reached **−0.318 V** in the Rev C simulation, **18 mV** below the **−0.300 V** absolute input limit. An estimate assuming the pin clamps at −0.300 V gives `(0.318 − 0.300) V / 1 kΩ = 18 µA`, below 0.1 mA for that excursion. PE7 specifies **0 mA** functional negative injection. With J2.2 open, the telemetry reference runs through the pack distribution point; WP08 re-checks this pin. Verify the pin voltage on the bench even if the resistor is fitted. [Heli simulation, §§4.3 and 5.4](review/heli-sim/REPORT.md) · [ST DS12110 Rev 11, Tables 11 and 49](https://www.st.com/resource/en/datasheet/stm32h743vi.pdf)

## First power and load checks

1. With drive power disconnected, check the harness: the J2.2 conductor is absent or cut and insulated; the dedicated ground lead runs from J3.2 to the pack point; J2.1 and J3.1 are not both wired. Check J17 polarity and continuity, and do the pre-flight capacitor check. Use a current-limited supply for the first power-up and confirm the BEC reaches its setpoint with the capacitor and servos connected. For 1S, confirm power-up at 3.3 V through J3.
2. Measure across J17.1–J17.2 with a scope and a short ground connection. Capture repeated fast collective stops and the minimum under combined servo load. Repeat at the farthest servo and at late-pack input voltage. Pass with **4.8 V minimum** and **8.4 V maximum**, tightened to the installed servos' datasheet limits where those are narrower. Compare with the WP08 Rev D prediction (the Rev C model gave **7.47 V** with the capacitor). [Heli simulation, §§4.5 and 5.1](review/heli-sim/REPORT.md)
3. ⚠ With the helicopter secured on a guarded test fixture, use a true-RMS AC+DC clamp meter with sufficient bandwidth (at least 10× the ESC PWM frequency), or a current probe and scope, on **each JST-SH conductor that carries current (J2.1 in option H1)** and on the **J3.2 ground lead**, during a full-throttle run at representative load. Pass at **≤ 1.00 A RMS per JST-SH contact** over the sustained full-load interval. If an RPM ground lead is fitted, measure J18.2 too. [JST SH datasheet, p. 1](https://www.jst.com/wp-content/uploads/2025/06/eSH.pdf)
4. Scope J2.4 and J2.5 relative to FC ground during that run. At nominal 3.3 V MCU supply, keep PE7 inside **−0.30 to +4.00 V** and verify telemetry decodes through the load steps. Check the ESC's actual output level and power sequencing. [ST DS12110 Rev 11, absolute voltage ratings and Table 49](https://www.st.com/resource/en/datasheet/stm32h743vi.pdf)
