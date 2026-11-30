# Design decisions

## Measurement scope

- USB-C is a nominal 5 V USB 2.0 full-speed device and the sole intended power input. The design assumes a current-limited laboratory source during initial bring-up. USB PD negotiation is outside the scope. Current limits, attach transients, pre-enumeration consumption, suspend consumption, and LDO temperature must be verified.
- The INA226 measures the board's own input through R10, a nominal 0.10 ohm shunt between SHUNT_HI and VIN_5V, after F1. INA226 VBUS measures the load side. At 500 mA, the nominal shunt drop is 50 mV and dissipation is 25 mW. This operating point is an arithmetic check and does not establish a continuous board rating. Use Kelvin routing from each shunt terminal for accuracy and verify the layout before fabrication.
- TMP117 measures local board temperature. I2C addresses are 0x48 for TMP117 and 0x41 for INA226. Both devices use 3.3 V and common 4.7 kΩ pull-ups. Validate rise time with the populated board. For an uncalibrated rigid PCB, TI recommends leaving the exposed pad unsoldered. Update the paste pattern accordingly before releasing stencil data and validate offset against a reference thermometer after assembly.
- The flash is 128 Mbit (16 MiB). It uses single-bit SPI with WP and HOLD held high and CS pulled high. Firmware, logging format, and endurance tests are outside this hardware package.

## MCU and connectors

- STM32H743VIT6, LQFP100. Use the internal regulator with two local low-ESR 2.2 µF VCAP capacitors, one local 100 nF capacitor per VDD, 10 µF nominal bulk, and local 100 nF plus 1 µF on VDDA/VREF+. Select actual capacitor parts against voltage derating and ESR.
- The board boots using the internal clock. Firmware must select an appropriate PLL and voltage scale for higher CPU speeds and provide a compliant 48 MHz USB clock. 480 MHz depends on silicon revision and firmware configuration. Neither clock performance nor USB enumeration has been tested.
- Peripheral pin plan is I2C1 PB6/PB7, SPI1 PA4–PA7, USART2 PA2/PA3, USB FS PA11/PA12, SWD PA13/PA14 and status PA0. PA9 is reserved for divided VBUS detection. Confirm input thresholds across voltage, temperature and tolerances, and configure the selected detection mode in firmware.
- J2 is wired with Cortex ten-pin SWD signal numbering. Confirm cable polarization and the keyed-header mechanical fit. J3 is a 3.3 V UART with GND, MCU TX and MCU RX. Initial programming is via SWD.
- To request boot recovery, assert BOOT0 high before resetting. BOOT0 is pulled low, NRST is pulled high, and the named test pads provide access. Confirm the boot ROM entry behavior for the selected silicon and option bytes.
- Two independent 5.1 kΩ Rd resistors terminate CC1 and CC2. USBLC6-2SC6 protects the data pair. Confirm VBUS surge protection and short-circuit behavior against the selected source and use.

## Procurement and fabrication assumptions

The candidate process is 35 × 35 mm, six layers, 1.6 mm FR4, ENIG, black mask, white silk and double-sided SMD. USB connector shell retention uses plated slots. JLCPCB is a candidate fabricator. Obtain written acceptance of the exact stack-up, clearances, slots, mask webs and finish for the board before release.

Exact bench-source limits, USB routing and impedance, availability for the full BOM, production capacitor selection, optional signal access, and the enclosure/cable clearance envelope remain open. The standalone board does not include external motion, optical or distance instruments.
