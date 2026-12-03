# Rev C STM32 HSE layout candidate

Engineering review only. This candidate has three open connections. Do not use it for fabrication.

Y1, C28 and C29 are now on F.Cu with U1. The copper paths are 5.64 mm (OSC_IN to Y1), 5.71 mm (OSC_OUT to Y1), 7.44 mm (OSC_IN to C28), and 7.51 mm (OSC_OUT to C29). All four paths contain zero vias. Previously OSC_OUT to C29 was 21.53 mm with three vias.

KiCad DRC found zero geometric errors, 65 warnings, zero schematic parity issues, and three opens. The opens are R20.1 (+3V3), J8.4 to U1.82 (GPS_TX), and J5.2 to U1.24 (UART2_TX). ERC found zero violations. Footprint identities and pad assignments were preserved. To create room, C7, C21, J5, J8, R3, R4, R6, R20, TP1 and TP2 moved in addition to the HSE parts. J5 moved to the back. Track and via geometry for USB D+/D-, RF_ANT, both RF crystal signals, BUCK_SW and BUCK_BST matched the starting PCB. USB and RF production impedance remain unverified.

## Crystal selection

The existing BOM does not specify the installed crystal. ECS-80-10-33-CHN-TR is a candidate with verified catalog specifications of 8 MHz, 10 pF load, 400 ohm maximum ESR and a 3.2 x 2.5 mm package. Its datasheet assigns pins 1 and 3 to the crystal and 2 and 4 to ground. Using 5 pF maximum shunt capacitance, the AN2867 critical-transconductance calculation gives approximately 0.91 mA/V at the rated load, below the H743 datasheet limit of 1.5 mA/V. This is a calculation at rated load. The 12 pF capacitors contribute 6 pF before stray capacitance, requiring approximately 4 pF of effective stray capacitance to achieve 10 pF. C28 and C29 values remain provisional pending measurement. Verify oscillator frequency, startup margin across voltage and temperature, and crystal drive level on hardware before approving the production BOM.

- [ECS exact part](https://ecsxtal.com/products/crystals/surface-mount-crystals/ecs-80-10-33-chn-tr/)
- [ECS package and drive specifications](https://ecsxtal.com/store/pdf/ecx-32.pdf)
- [STM32H743 datasheet](https://www.st.com/resource/en/datasheet/stm32h743ig.pdf#page=125)
- [ST AN2867 crystal selection and layout guidance](https://www.st.com/resource/en/application_note/an2867-guidelines-for-oscillator-design-on-stm8afals-and-stm32-mcusmpus-stmicroelectronics.pdf)
