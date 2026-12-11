"""U3 (AP63203) input loop with C12 as placed on the final board (WP00 request 2026-12-11, D-16 option B: not re-routed).
Analytical bound only (WP08 wave 4, Claude subagent). SIMULATION/ESTIMATE, NOT PHYSICAL EVIDENCE.

Geometry (records/WP06/evidence/w4_c12/measure_base.txt): C12.1 REG3V3_IN -> U3.3 1.788 mm on B.Cu; C12.2 GND -> U3.4
5.931 mm, through a via and the GND planes (was 1.83 mm before the R-02 move, WP06 HANDOFF_r2).
Method (bounds, all ASSUMED where marked):
  added return length dl = 5.931 - 1.83 mm, carried in the GND plane under B.Cu (In4, then In1);
  parallel-plate partial inductance of the added loop: dL = mu0 * dl * h / w  (mu0 = 1.2566 nH/mm),
  h = B.Cu-to-plane dielectric 0.1..0.2 mm (ASSUMED: JLC stack value not in the records), w = current width 0.4..1.0 mm
  (ASSUMED: track/pad width); plus the C12.2 via to the plane, 0.2 h (1 + ln(4 h / d)) nH, d 0.3 mm (ASSUMED).
  Fundamental fSW = 1100 kHz typ (DS41326 Rev 3-2, electrical table: AP63203/AP63205); C12 GRM21BR61E106KA73L effective
  7 uF at ~4.6 V (archived derating, fc01c_power_sim), ESR 3 mOhm (ASSUMED). Switch-edge di/dt is not specified in DS41326
  -> UNKNOWN; the spike is given per A/ns.
  python.exe -I -B c12_loop_estimate.py"""
import math
MU0 = 1.2566  # nH/mm
dl = 5.931 - 1.83
w2pi = 2 * math.pi * 1.1e6; C = 7e-6; ESR = 0.003
xc = 1 / (w2pi * C)
print(f"added return length {dl:.2f} mm; C12 reactance at 1.1 MHz {xc * 1e3:.1f} mOhm")
for h, w in ((0.1, 1.0), (0.2, 0.4)):
    lvia = 0.2 * h * (1 + math.log(4 * h / 0.3))
    dL = MU0 * dl * h / w + lvia   # nH
    xl = w2pi * dL * 1e-9
    z_before = math.hypot(ESR, xc); z_after = math.hypot(ESR, xl - xc)
    srf = 1 / (2 * math.pi * math.sqrt(dL * 1e-9 * C)) / 1e6
    print(f"h {h} mm, w {w} mm: added L {dL:.2f} nH (via {lvia:.3f}); X_L(1.1 MHz) {xl * 1e3:.1f} mOhm; "
          f"|Z| C12 branch at fSW {z_before * 1e3:.1f} -> {z_after * 1e3:.1f} mOhm (added L only); "
          f"series resonance of the added L with C12 {srf:.2f} MHz; spike {dL:.2f} V per A/ns of switch di/dt")
