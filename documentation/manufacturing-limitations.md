# Manufacturing limitations

**Release status: hold.**

1. Resolve all items in validation/drc/drc.json. Confirm the USB receptacle locating-hole clearance and drill tolerances against the fabricator and current GCT drawing.
2. Review the USB differential pair and ESD placement. The routing was generated with a general-purpose autorouter. Confirm symmetry, stubs, return paths and impedance with the approved stack-up. Verify VBUS protection and source power limits.
3. Review INA226 Kelvin pickup at the shunt, STM32 supply and VCAP loops, and power-distribution capacity.
4. Specify the TMP117 center-pad stencil treatment for a rigid PCB. Verify heat-source separation, sensor offset and repeatability against a reference thermometer.
5. Review land patterns, height, polarity, cable insertion, debugger access, and test-point probe clearance. Confirm plated slots and double-sided assembly. Approve exact passive and connector order codes and check availability.
6. Approve the exact six-layer stack-up with the factory. The nominal 1.6 mm FR4 thickness, ENIG, black mask, and white silk are design and process targets.
7. Run final ERC, DRC with schematic parity, and independent release review before generating production Gerbers, drills, BOM, pick-and-place, assembly drawings, and STEP.

The first assembled-board test should record current-limited power-up, rail voltages, SWD attach and reset, current monitor versus ammeter, temperature versus a reference thermometer, flash read/write, and USB enumeration in both connector orientations.
