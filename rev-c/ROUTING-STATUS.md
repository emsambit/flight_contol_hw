# FC-01 Rev C routing closure draft

This editable KiCad 10.0.8 draft starts from commit 68853ea. KiCad reports 6 open connections, down from 26. It reports 0 geometric DRC errors, 5 DRC warnings, zero ERC violations, and zero schematic parity differences after zone refill. The warnings concern dangling routing. The verification reports and the endpoint CSV are in the package.

The STM32H743, all 148 components, pin assignments, board outline, and six copper layers are preserved. C40 moved 3.5 mm along the rear edge to reach the 3.3 V copper without crossing the connector breakout. The candidate uses 0.125 mm minimum track width and default copper clearance, 0.425 mm minimum via diameter, and 0.225 mm minimum drill. Obtain fabricator approval for these limits and review vias near or in SMD pads.

Hold fabrication. Close the remaining nets and review the buck switch-node loop. USB D+/D- pair geometry, RF impedance and return paths require verification with the selected stackup. No assembled-board tests were performed.
