# FC-01 Rev C power and stackup screening

## AP63203 buck

Extracted from Git commit 4430915 using KiCad's PCB data. The U3 SW pad to L2 switch pad path measures 10.58 mm and has a 0.16 mm minimum width and zero vias. The path estimate uses nominal 35 µm outer copper, bulk copper resistivity 1.724 × 10⁻⁸ Ω·m at 20 °C, and a 0.00393/°C temperature coefficient.

| Screening item | Result |
|---|---:|
| Copper DC series resistance at 20 °C | 22.0 mΩ |
| Copper DC series resistance at 85 °C | 27.6 mΩ |
| Trace drop and dissipation at 0.4 A, 85 °C | 11.0 mV, 4.4 mW |
| Trace drop and dissipation at 1.0 A, 85 °C | 27.6 mV, 27.6 mW |
| Ideal inductor ripple at 5 V in, 3.3 V out, 3.9 µH, 1.1 MHz | 0.262 A peak-to-peak |
| VIN-to-C12 and GND-to-C12 pad separations | 3.60 mm, 3.50 mm |

The DC estimate treats segments as rectangular and ignores spreading resistance, thickness tolerance, AC effects, inductance and thermal coupling. It does not validate the switching waveform or the 3.3 V rail. C12 is several millimetres from U3's VIN/GND pins, so examine whether a local input bypass can be placed across those pins. On an assembled prototype measure cold start, regulator input sag, switch-node overshoot/ringing, rail ripple, expected load steps and temperature. Use the actual battery and separate servo supply arrangement.

[AP63203 datasheet](https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf)

## Impedance

The KiCad board specifies 1.6 mm overall thickness and six signal layers, without a detailed material stackup. JLCPCB JLC06161H-3313 is one candidate to evaluate. Its listed outer copper is 35 µm and outer prepreg is 99.4 µm. No fabrication order or coupon was used. RF_ANT trace widths on the baseline are 0.125 mm. Width alone does not establish 50 Ω because the coplanar gap, solder mask and reference-plane geometry matter. Specify 90 Ω differential for the paired USB route and 50 Ω single-ended for the antenna feed, then have the selected vendor calculate width and gap for its actual construction. The current USB geometry cannot be evaluated as one uniform differential pair.

[JLCPCB published stackups](https://jlcpcb.com/impedance) · [ST USB PCB guidelines](https://www.st.com/content/st_com/en/technical-documents/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.html)

## Reference-plane check

KiCad's filled In1.Cu GND polygon covers all 91 centerline samples along the 4.53 mm RF_ANT feed at about 0.05 mm intervals on commit 4430915. That checks the plane immediately beneath the trace. It cannot validate slot-edge proximity, connector launch, component parasitics, impedance tolerance, or the matching network.

## USB routing and final KiCad checks

The revised board pairs USB D+ and D− from the receptacle to the MCU on F.Cu / In2.Cu / F.Cu, with matching layer transitions. The 0.15 mm traces have 0.35 mm edge spacing along the straight parallel runs. The two paths are approximately 14.68 mm and 15.68 mm. The D+ ESD branch still has an extra via and a different layer path. The In1 ground sampling found interruptions beneath USB geometry. The JLC06161H-3313 candidate puts In1 approximately 0.55 mm from the In2 trunk and places mixed-routing In3 substantially closer. Obtain a vendor-solved cross section and verify the reference-plane and ESD geometry before treating the route as controlled impedance.

KiCad 10 DRC found zero errors, zero opens, zero schematic parity issues, and 27 warnings (24 track ends, one dangling via and two off-center track/via joins). ERC found zero violations. All 148 footprint placements and their pad-net assignments, the outline and the copper layer count match 4430915.

## STM32 HSE

Relocation was evaluated with the crystal beside U1. The local trials did not produce a clearance-clean placement and routing for both load capacitors, so the delivered board retains the existing oscillator. The HSE_IN and HSE_OUT nets contain 10.41 mm and 22.61 mm of aggregate track, with one and four vias respectively. Crystal relocation and oscillator startup margin remain open.

[ST oscillator layout and margin guidance](https://www.st.com/resource/en/application_note/cd00221665.pdf)

## Buck simulation results

The ngspice fixed-duty model used the extracted 27.6 mΩ switch-trace resistance at 85 °C, a 3.9 µH inductor, 20 µF effective output capacitance and 5 mΩ capacitor ESR. Over the last five switching cycles the model produced about 3.2992–3.3010 V at 0.4 A and 1.0 A, with 0.260 A and 0.259 A peak-to-peak inductor ripple respectively. The model starts near steady state and uses an ideal switch waveform. Hardware measurements are still needed for actual regulator startup, loop response, switch-node ringing, and ripple.
