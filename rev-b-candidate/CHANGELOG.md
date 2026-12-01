# FC-01 Rev A -> Rev B candidate: change log

Edited directly in the KiCad text files; NOT opened in KiCad. Verified only by my own geometry checker
(tools/exact_check.py, tools/verify.py): no shorts, and no new/changed object closer than 0.195 mm to other-net copper.

## MUST DO before trusting this board
1. Open in KiCad 10, Edit > Fill All Zones (B). Zone fills were stripped on purpose.
2. Run ERC and DRC; Tools > Update PCB from Schematic should report no changes (R19, R20, C30, C31 are in both).
3. Re-run the package's simulations / reliability checks; none were re-run.

## Changes
- Ground: ~100 GND vias + short stubs added next to ground pads that were 2-25 mm of 0.2 mm trace from a plane (J5 return, buck, VCAP/VDD caps, ESD part, sensors). Buck/J5 pads get 2 vias.
- 5 V input: inner-layer 0.2 mm detour removed; new 0.6 mm outer-layer path (via to B.Cu and back) from shunt to C12/U3. J5->F1 and D3->shunt rerouted at 1.0 mm. Other 5 V / 3V3 traces widened where clearance allowed.
- INA226: IN- / VBUS now have their own 0.2 mm Kelvin trace to the shunt pad R10.2 (via + In2.Cu). IN+ unchanged (already at R10.1).
- ESP32-C3: GPIO2 and GPIO8 pulled up with new R19 / R20 (10 k to 3V3); new schematic nets ESP_GPIO2_STRAP / ESP_GPIO8_STRAP; no-connect flags removed.
- ESP32-C3: 3V3 feed trace moved to x=33 mm; added C30 (100 nF) and C31 (10 uF) beside the module 3V3 pin.

## NOT fixed (needs your decision or KiCad)
- C8 pad 2 (VCAP2 cap) ground still ~5.3 mm of trace; consider moving C8.
- U9 pin 5, U1 pin 49, U7 pin 9 ground pads: no clean via spot found (unchanged from Rev A).
- USB ESD part U2 still ~11 mm from J1 on the back side (only its ground path was shortened).
- D3 (SS34) headroom, capacitor voltage/dielectric/DC-bias ratings, 2.2 uH vs 3.9 uH inductor: part choices, untouched.
- Magnetometer CAP capacitor placement, J3 silkscreen labelling.
