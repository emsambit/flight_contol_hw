# Preliminary electrical budget and bring-up

**Apply this procedure only to a cleared and assembled prototype.**

Budgeting assumptions are 500 mA available to the ESP32-C3, 300 mA reserved for the STM32 and its transients, and 50 mA reserved for sensors, memory, and indicators. Their sum is 0.85 A at 3.3 V, or 2.81 W. At an assumed 85% buck efficiency and 4.1 V on the buck input, the input estimate is approximately 0.81 A. These are reserve values and an efficiency assumption, rather than measured consumption or guaranteed worst-case design limits. At 0.81 A the nominal 50 mΩ shunt drops approximately 40.5 mV and dissipates about 33 mW. A 5 V bench source gives approximately 4 W of input budget. Reconcile the diode drop, PPTC temperature derating and maximum series resistance with the buck input requirement before release.

1. Inspect assembly and polarity. Verify continuity according to the released netlist, including VCORE isolation from 3.3 V, and check that USB VBUS stays separate from the bench power path.
2. Apply current-limited external 5 V through J5. Monitor input current, 3.3 V, VCAP, reset, and temperature. Confirm ripple and regulator recovery during ESP32 radio startup.
3. Attach SWD and exercise reset and STM32 boot recovery. Confirm the 3.3 V UART, SWO and USB in both connector orientations.
4. Confirm I2C addresses and identity registers. Record stationary accelerometer and gyro readings, reference magnetic and pressure readings, TMP117 error, and INA226 voltage and current against calibrated instruments.
5. Confirm flash identification, erase and readback. Program the ESP32 using its UART and boot strap, then validate authenticated local diagnostics and isolation from external networks on the assembled setup.

Physical tests are **NOT TESTED**.
