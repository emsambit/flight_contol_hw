# Component and interface verification

| Device | Implemented circuit and evidence | Open items |
|---|---|---|
| STM32H743VIT6 | LQFP100, 3.3 V, internal core regulator and dual VCAP, SWD plus PB3 SWO. ST DS12110 and AN4938. | Clock tree, external RTC crystal, alternate-function configuration and silicon errata review. |
| ESP32-C3-MINI-1-N4X | 3.3 V; documented 53-pin module mapping; ROM UART access, GPIO9 boot, EN RC, host UART on GPIO4/5. Espressif sheet and vendor land pattern. | Supply transient, strapping, RF/assembly and availability checks. Authentication, Wi-Fi, and BLE need firmware. |
| ICM-42688-P | I2C 0x68; 3.3 V on VDD and VDDIO; decoupling of 100 nF, 2.2 µF and 10 nF; IRQ to PC4. TDK DS-000347 sections 3.3 and 4. | Compare every generic LGA-14 land against TDK drawing, confirm axis orientation and characterize board stress/noise. |
| MMC5983MA | I2C 0x30; CS high and 10 µF at CAP; separate local supply bypass. MEMSIC Rev A pin table and single-supply circuit. | Land-by-land review, check magnetic distortion from buck inductor and bench fixtures. |
| BMP390 | I2C 0x76; two 100 nF bypass capacitors; CSB high via pull-up and controllable from PC5. Bosch sections 6 and 7. The custom land pattern is reflected from Bosch's package bottom view. | Independent land-pattern and reflow review, pressure-port clearance, exact 3D model. |
| TMP117AIDRVR | I2C 0x48; TI DRV pinout and package. | Center-pad paste treatment and physical calibration. |
| INA226AIDGSR | I2C 0x41; 50 mΩ shunt on the bench supply path. TI DGS pinout. | Kelvin implementation review, exact shunt qualification, offset and calibration. |
| W25Q128JVSIQ | 16 MiB baseline SPI NOR. W25Q512JVEIM is a 64 MiB candidate in 8 × 6 mm WSON. | Verify 512 Mbit package and pad details, command/address mode, and availability before substituting. |
| AP63203WU-7 | 3.3 V synchronous buck from regulated bench input. Bootstrap capacitor, shielded inductor candidate, bypass and feedback follow the fixed-output circuit. | Worst-case tolerances, ripple, supply sequencing, temperature and EMC. |
| USB4105-GF-A and USBLC6-2SC6 | USB 2.0 device, CC1/CC2 separate 5.1 kΩ pulldowns, VBUS detection, ESD data clamp. | Connector hole clearance and pair layout. Confirm VBUS GPIO thresholds and unpowered leakage. |
| Protection and indicators | PPTC and series Schottky reverse-polarity concept, dedicated power and activity LEDs, separate boot and reset switches. | Qualify exact diode and connectors, complete watchdog, dedicated supervisor, RGB and buzzer. |

References in the `datasheets` directory include the downloaded editions of the Espressif, TDK, MEMSIC, Bosch, Diodes, ST and TI documents and the Winbond component selection guide. Supplementary sources are the [Espressif PCB design guidance](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c3/pcb-layout-design.html) and [JLCPCB process capability](https://jlcpcb.com/capabilities/pcb-capabilities). The Espressif footprint and model are from [Espressif KiCad libraries](https://github.com/espressif/kicad-libraries/tree/d5b68fd9269c639b3a60681e00b91df33b4db4a3), with the model path adjusted for this project. Its license is included. Other stock footprints are snapshots of the KiCad libraries.

Lifecycle, exact passive MPNs, distribution availability, and the full errata review remain open. The BOM is preliminary.
