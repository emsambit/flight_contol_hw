"""U3 (AP63203) input loop with C12 as placed on the final board (WP00 request 2026-12-11, D-16 option B: not re-routed).
Analytical ESTIMATE (WP08 wave 4, corrected in wave 5 for WP08-VF-04, Claude subagent). It is NOT a bound: the split of the
return current between the pour, the tracks and the planes is UNKNOWN. ESTIMATE, NOT PHYSICAL EVIDENCE.

Known inputs (final board, LF SHA-256 c20c5f3a...31b3):
  B.Cu-to-In4 dielectric 0.0994 mm (board stackup block; WP06/FIX-007_layout_r1.md); GND via drill 0.2 mm.
  C12.2 (26.22,12.25) -> U3.4 (32.1375,11.85): 5.931 mm straight pad-centre distance, not a routed length
  (WP06/evidence/w4_c12/measure_base.txt); it was 1.83 mm before the R-02 move (WP06 HANDOFF_r2).
  Tracked GND path on B.Cu, 0.1 mm wide: C12.2 -> via (26.25,11.1) 1.16 mm; U3.4 -> via (31.18,10.044) 2.68 mm.
  The vias are 5.04 mm apart in the planes. The B.Cu GND pour covers both pads and runs in parallel with that path.
ASSUMED: effective current width 0.4..1.0 mm in pour or plane; C12 7 uF effective at ~4.6 V (archived derating); ESR 3 mOhm.
Formulas: wide conductor over a plane mu0*l*h/w; 0.1 mm track over a plane (Hammerstad, t = 0) Z_air/c with
  Z_air = 60 ln(8 h/w + w/(4 h)); via 0.2 h (1 + ln(4 h/d)) nH with h in mm.
fSW 1100 kHz typ (DS41326 Rev 3-2). Switch-edge di/dt is not specified there -> UNKNOWN, so the spike is given per A/ns.
  python.exe -I -B c12_loop_estimate.py"""
import math
MU0 = 1.2566; H = 0.0994; D = 0.2        # nH/mm, mm, mm
W2PI = 2 * math.pi * 1.1e6; C = 7e-6; ESR = 0.003
wide = lambda l, w: MU0 * l * H / w
via = 0.2 * H * (1 + math.log(4 * H / D))
track = 60 * math.log(8 * H / 0.1 + 0.1 / (4 * H)) / 299.792458   # nH/mm (ohm / (mm/ns))
xc = 1 / (W2PI * C)
print(f"via {via:.3f} nH; 0.1 mm track over In4 {track:.3f} nH/mm; C12 reactance at 1.1 MHz {xc * 1e3:.1f} mOhm")
def show(name, L):
    print(f"{name}: {L:.2f} nH; X_L(1.1 MHz) {W2PI * L * 1e-9 * 1e3:.1f} mOhm; resonance with C12 "
          f"{1 / (2 * math.pi * math.sqrt(L * 1e-9 * C)) / 1e6:.2f} MHz; {L:.2f} V per A/ns of switch di/dt")
dl = 5.931 - 1.83
for w in (1.0, 0.4): show(f"A. added by the move, straight distance +{dl:.2f} mm, w {w} mm", wide(dl, w) + via)
for w in (1.0, 0.4): show(f"B. whole GND leg if it all flows in the pour, 5.931 mm, w {w} mm", wide(5.931, w))
for w in (1.0, 0.4): show(f"C. whole GND leg if it all flows in the tracks, vias and plane, w {w} mm", track * (1.16 + 2.68) + 2 * via + wide(5.04, w))
print("The pour and the tracks conduct in parallel, so the real value is UNKNOWN; B and C show the spread of the estimate, not limits.")
