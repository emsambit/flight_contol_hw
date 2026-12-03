# FC-01 Rev C routing status

This editable KiCad 10.0.8 draft preserves the 38 × 36 mm outline, six copper layers, STM32H743, and all 148 footprint positions and pin assignments. The source draft had 390 open connections. This revision has 26. It uses 0.16 mm default signal width and clearance, 0.50 mm vias with 0.25 mm drills, dedicated wider classes for power and servo nets, and ground pours on F.Cu, In1.Cu, In4.Cu and B.Cu. Some power connections narrow below their class's preferred width. Confirm process capability with the chosen fabrication vendor.

## KiCad verification

- Electrical rules check showed zero violations.
- Board design rule check showed zero geometric rule violations and 26 open connections after zone refill.
- PCB-to-schematic parity showed zero differences.
- The verification folder contains the exact open endpoints and coordinates, full reports, and a net geometry audit.

## Release blockers

- Close the 26 connections. They include the buck switching node, USB VBUS, the I2C sensor bus, and the RF antenna feed.
- Re-route USB D+ and D− as a coupled pair with matched layer transitions. The current lines use different inner layers. Validate USB and the antenna feed against the fabricator's actual stackup and confirm reference-plane continuity.
- Review the switch loop and power copper for voltage drop, heating, and return current. Check assembly requirements for the vias whose centers overlap two SMD pads. No assembled-board or flight test was run on this layout.

Keep this package for routing review. Hold fabrication, power-up, and flight testing until the release blockers are resolved.
