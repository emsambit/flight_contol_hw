# FC-01 assembly release review

## Automated checks

| Check | Result |
|---|---|
| Schematic ERC | PASS, 0 violations |
| PCB DRC | PASS, 0 violations |
| PCB-to-schematic parity | PASS, 0 discrepancies |
| Required route connectivity | PASS, 0 unconnected items |
| Selected netlist checks | PASS, 20 checks |

Repeat with KiCad 10.0.8 from the package root.

```powershell
kicad-cli sch erc --exit-code-violations hardware/kicad/FC01-RevA.kicad_sch
kicad-cli pcb drc --schematic-parity --exit-code-violations hardware/kicad/FC01-RevA.kicad_pcb
```

## Revisions made

- Connected the magnetometer SDA and the two ground groups. Cleaned up VCORE routing and moved the VIN test point away from 3.3 V copper. Selected main input and buck routes were widened where there was room.
- Replaced the incompatible five/three-sided-pad generic magnetometer footprint with a four-per-side land pattern based on MEMSIC's drawing. The new pads are 0.45 × 0.30 mm on 0.50 mm pitch with opposing rows 2.55 mm apart. The fitted model is a generic envelope. Confirm the orientation at assembly against the pin-one drawing. [MEMSIC drawing, page 20](https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf)
- Checked that the IMU footprint pad arrangement and 0.5 mm pitch agree with the TDK package drawing. The same-footprint LGA pad-to-pad rule is 0.15 mm for U7 and U8 only. The rest of the board maintains the 0.20 mm default copper clearance. The 0.15 mm rule is an active check derived from the candidate fabricator's published SMD pad spacing. [TDK package drawing](https://invensense.tdk.com/wp-content/uploads/2020/04/ds-000347_icm-42688-p-datasheet.pdf), [JLCPCB capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)
- Shortened the four outer USB-C ground lands by 0.08 mm at the locating-hole end. The edited footprint passes the 0.25 mm hole clearance rule. Connector retention and solder overlap on those lands still need assembler review. Moved clipping antenna silkscreen geometry to the fabrication drawing layer.
- Removed the two center-pad stencil apertures from TMP117 while keeping the copper land. TI recommends an unsoldered thermal pad for high-precision measurement on rigid boards. [TI TMP117 datasheet, section 10](https://www.ti.com/lit/ds/symlink/tmp117.pdf)

## Release gates still open

1. **USB signal integrity — FAIL review.** The raw D+ and D− networks use different layer paths and via counts. Their summed copper lengths also differ (23.68 and 19.65 mm including branches). This inventory is not a point-to-point skew or impedance calculation. Plan a coupled route with consistent reference planes, review connector branches and ESD stubs, and calculate the pair geometry against the chosen factory stack-up. [ST AN4879](https://www.st.com/content/st_com/en/technical-documents/an4879-introduction-to-usb-hardware-and-pcb-guidelines-using-stm32-mcus-stmicroelectronics.html)
2. **Power and measurement layout — WARNING.** The VIN route still has 0.20 mm sections and three layer transitions. Confirm regulator hot loop, actual copper weight and current margin, VCAP loop inductance, and separate Kelvin pickup at the shunt. Verify actual source limits and voltage drop before raising input current.
3. **Assembly DFM — NOT TESTED.** Obtain fab and assembler review of the exact six-layer stack, material and finish, via/drill and mask tolerances, modified connector lands, LGA stencil, and double-sided placement sequence. Complete all passive and connector order codes and confirm availability. Confirm the radio antenna overhang, metallic clearances, and enclosure fit.
4. **Physical validation — NOT TESTED.** No assembled board or verified firmware exists. Prior thermal screening flagged a load- and enclosure-dependent hotspot. After design release, use a small prototype batch and current-limited 5 V bench input. Start without USB attached, check power and reset rails, attach SWD, and increase workload in stages while logging rail voltage, current and temperatures near U1, U3, U10 and U4. Verify USB operation after the route is reviewed.

The deterministic checks establish connectivity and rule compliance under the documented constraints. Assembly release requires the open engineering and DFM checks. Production Gerbers, stencil, drill and placement exports were withheld.
