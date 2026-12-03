# Rev C routing verification

KiCad 10.0.8 reported zero open connections, zero DRC errors, zero schematic parity issues, and zero ERC violations. DRC records 69 warnings. The previously open R20.1 (+3V3), J8.4 to U1.82 (GPS_TX), and J5.2 to U1.24 (UART2_TX) are connected. R20 moved to (1.50, 13.80) mm to reconnect its pull-up while maintaining the board outline and pad assignments.

The STM32 crystal and load capacitors remain on F.Cu. OSC_IN to Y1 is 5.64 mm, OSC_OUT to Y1 is 5.71 mm, OSC_IN to C28 is 7.44 mm, and OSC_OUT to C29 is 7.51 mm. These routes have zero vias. The USB pair, RF antenna and crystal routes, and buck switch and bootstrap routes retain their prior track and via geometry.

## Fabrication status

The UART2_TX through via at (8.625, 13.800) mm, in KiCad board coordinates, is inside the rear J5.2 solder pad. Specify epoxy fill and copper cap for this via and verify it in the fabricator's CAM review. An outside-pad routing trial did not close. USB and RF production impedance, oscillator hardware validation and buck bench validation remain open.

[Fabricator via-in-pad guidance](https://jlcpcb.com/help/article/pcb-via-covering)

## Crystal selection

The existing BOM does not specify the installed crystal. ECS-80-10-33-CHN-TR is a candidate with verified catalog specifications of 8 MHz, 10 pF load, 400 ohm maximum ESR and a 3.2 x 2.5 mm package. Its datasheet assigns pins 1 and 3 to the crystal and 2 and 4 to ground. Using 5 pF maximum shunt capacitance, the AN2867 critical-transconductance calculation gives approximately 0.91 mA/V at the rated load, below the H743 datasheet limit of 1.5 mA/V. This is a calculation at rated load. The 12 pF capacitors contribute 6 pF before stray capacitance, requiring approximately 4 pF of effective stray capacitance to achieve 10 pF. C28 and C29 values remain provisional pending measurement. Verify oscillator frequency, startup margin across voltage and temperature, and crystal drive level on hardware before approving the production BOM.

- [ECS exact part](https://ecsxtal.com/products/crystals/surface-mount-crystals/ecs-80-10-33-chn-tr/)
- [ECS package and drive specifications](https://ecsxtal.com/store/pdf/ecx-32.pdf)
- [STM32H743 datasheet](https://www.st.com/resource/en/datasheet/stm32h743ig.pdf#page=125)
- [ST AN2867 crystal selection and layout guidance](https://www.st.com/resource/en/application_note/an2867-guidelines-for-oscillator-design-on-stm8afals-and-stm32-mcusmpus-stmicroelectronics.pdf)
