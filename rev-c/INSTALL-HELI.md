# FC-01 Rev C · 2S helicopter installation

The voltages and currents below come from the Rev C heli simulation and Task K calculations. Use the bench checks to qualify the actual ESC, BEC, servos and pack. [Heli simulation, §§4–6](review/heli-sim/REPORT.md)

## Wiring

| Connection | Where to wire it |
| --- | --- |
| Pack negative | Run a short, thick main ESC negative lead directly to the pack distribution point. Return the tail ESC and BEC power leads to that same point. |
| FC power | Feed `VBAT_IN` through the main ESC harness at J2.1 and keep its signal ground at J2.2. Leave both J3 pads unwired. |
| BEC output | Solder BEC positive to J17.1 (`SERVO_V`, marked +) and negative to J17.2 (GND, marked −). Use 20 AWG copper or heavier for both leads, at most 15 cm each. |
| Optional external RPM sensor | For a main-ESC-referenced sensor, wire its signal to J18.1 and route the J18.2 reference lead back to sensor ground at the main ESC. Keep the ESC's direct power return in place. |

J2-only power gave **1.05 A RMS** through J2.2 during the simulated punch. Adding J3 raised it to **1.36 A RMS**. JST rates the SH contact at **1 A with 28 AWG**. Task K Table A estimated **0.91 A** through J2.2 at a 20 A punch with a 6 mΩ main return and **2.36 A** with a 12 mΩ return. Adding the RPM ground path reduced the 0.91 A case to **0.60 A** and put **1.00 A** through J18.2. Measure both paths if you install that lead. [Heli simulation, §§4.4 and 5.3](review/heli-sim/REPORT.md) · [JST SH datasheet, p. 1](https://www.jst.com/wp-content/uploads/2025/06/eSH.pdf)

The baseline servo minimum was **4.82 V** during collective and a servo stall, only 20 mV above the 4.8 V simulation limit. Short, heavy BEC output leads preserve that margin. [Heli simulation, §5.6](review/heli-sim/REPORT.md)

## Servo braking capacitor

Fit a **Panasonic EEUFR1C102** radial low-ESR electrolytic, **1000 µF, 16 V, ±20%**. With the battery disconnected, solder its positive lead to J17.1 and its negative stripe lead to J17.2, in parallel with the BEC wires. If the body will not fit at the pads, splice into the BEC output pair immediately next to J17. Keep the leads short, insulate both joints and secure the capacitor body against vibration. Panasonic specifies **1.79 A RMS ripple at 100 kHz and 105 °C** and **28 mΩ maximum impedance at 100 kHz and 20 °C**. The impedance is the published low-ESR figure at that test frequency. [Panasonic FR datasheet, Standard Products, p. 4](https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1259.pdf#page=4)

When all three servos stopped together, the modeled BEC could not absorb the returned current. The simulated J17 peak was **13.6 V** with the stock capacitance and **7.47 V** with the added 1000 µF. Confirm BEC startup with the capacitor installed and use the voltage limit of the fitted servos at the bench. [Heli simulation, §§4.5 and 5.1](review/heli-sim/REPORT.md)

## Battery, BEC and ESC cutoff

- Choose a healthy, low-resistance 2S pack. Measure pack DC resistance as `ΔV/ΔI` on a representative load step at low charge and at the coldest intended operating temperature. The simulation used **30 mΩ at 7.6 V** in the baseline. The tired **45 mΩ at 6.8 V** case sagged to **4.7 V** at the distribution point during the **35 A** main punch. The BEC dropped out and the servo supply fell to **1.50 V** at the servo. A larger or lower-resistance pack helps. As a first-pass resistance budget use `(open-circuit voltage − required loaded voltage) / total pack current`, including shared wiring drop and all loads. [Heli simulation, §§1, 4.5 and 5.2](review/heli-sim/REPORT.md)
- A wider-input BEC alone does not fix a tired pack. Re-simulated with all fixes and a BEC that runs down to 3.5 V input (`flight_2s_low_fixed`), the spike is gone but the servos still dip to **3.70 V** in the punch, because the pack itself collapses. With a healthy pack and all fixes (`flight_2s_fixed`) every check passes: servos stay at **5.21–7.31 V**. The pack is the fix. Choose a BEC whose datasheet supports regulation at the required servo current and setpoint down to about **4 V input**, or use a **5.0–5.5 V** setpoint if the servos meet their voltage and torque requirements there and the BEC has sufficient input headroom. The modeled **6 V** BEC had a **5 V** undervoltage shutdown. Check the real BEC's regulation and dropout at late-pack voltage under simultaneous servo load. [Heli simulation, §§1 and 5.2](review/heli-sim/REPORT.md)
- Set the ESC's 2S low-voltage cutoff to **at least 6.4 V** (**3.2 V/cell**) and confirm the ESC detects two cells. Verify the loaded pack voltage stays above the cutoff in the intended flight envelope. [Heli simulation, §5.2](review/heli-sim/REPORT.md)

## Optional ESC telemetry resistor

Insert **1 kΩ** in series with the telemetry conductor between the ESC and **J2.4**, close to the FC end of the harness. Cover the resistor and joints with heat-shrink and strain-relieve the splice. The telemetry net runs directly to **U1.37 (PE7)**. It reached **−0.318 V** in simulation, **18 mV** below the **−0.300 V** absolute input limit. An estimate assuming the pin clamps at −0.300 V gives `(0.318 − 0.300) V / 1 kΩ = 18 µA`, below 0.1 mA for that excursion. PE7 specifies **0 mA** functional negative injection. Correct the ground wiring and verify the pin voltage even if the resistor is fitted. [Heli simulation, §§4.3 and 5.4](review/heli-sim/REPORT.md) · [ST DS12110 Rev 11, Tables 11 and 49](https://www.st.com/resource/en/datasheet/stm32h743vi.pdf)

## First power and load checks

1. With drive power disconnected, check J17 polarity and continuity. Use a current-limited supply for the first power-up and confirm the BEC reaches its setpoint with the capacitor and servos connected.
2. Measure across J17.1–J17.2 with a scope and a short ground connection. Capture repeated fast collective stops and the minimum under combined servo load. Repeat at the farthest servo and at late-pack input voltage. Pass with **4.8 V minimum** and **8.4 V maximum**, tightened to the installed servos' datasheet limits where those are narrower. The model's **7.47 V** peak with the capacitor is the comparison point. [Heli simulation, §§4.5 and 5.1](review/heli-sim/REPORT.md)
3. With the helicopter secured on a guarded test fixture, use a true-RMS AC+DC clamp meter with sufficient bandwidth, or a current probe and scope, on the **J2.2 conductor alone** during a full-throttle run at representative load. Pass at **≤1.00 A RMS** over the sustained full-load interval. Rework the ESC power return and repeat if it exceeds 1 A. [Heli simulation, §§4.4, 5.3 and 6](review/heli-sim/REPORT.md) · [JST SH datasheet, p. 1](https://www.jst.com/wp-content/uploads/2025/06/eSH.pdf)
4. Scope J2.4 relative to FC ground during that run. At nominal 3.3 V MCU supply, keep PE7 inside **−0.30 to +4.00 V** and verify telemetry decodes through the load steps. Check the ESC's actual output level and power sequencing. [ST DS12110 Rev 11, absolute voltage ratings and Table 49](https://www.st.com/resource/en/datasheet/stm32h743vi.pdf)
