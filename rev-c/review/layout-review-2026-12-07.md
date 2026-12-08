> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** Applies to the pre-fix observations. The Applied section records the changes introduced at this commit.

# FC01 Rev C pre-Gerber layout review (2026-12-07, commit 8c0b465)

Two independent layout reviews of the routed board (`kicad/FC01-RevC.kicad_pcb`): Claude, and Codex Task O
(`codex-O_layout_review.md`, script `codex-O_calc_layout.py`). Both worked from the native PCB data: every track, via,
pad, zone fill and rule, plus per-layer plots. No screenshots were supplied, so nothing was read off images. Codex's
key new claims were re-measured before they were accepted.

Stackup (JLC 6-layer, 1.6 mm, ENIG): F 35 µm / 3313 0.099 / **In1 GND** / core 0.55 / **In2 +3V3** / 2116 0.170 /
**In3 signal** / core 0.55 / **In4 GND (VBAT_IN strip at the left edge)** / 3313 0.099 / B 35 µm.

**There is no 9 V VTX rail on this board.** The only power outputs are +5V_PORTS (J7–J9, 0.5 A switch) and the servo
rail passed through from J17. A VTX needs its own supply.

## Verdict per category

| # | Category | Result | Summary |
|---|---|---|---|
| 1 | IMU isolation and placement | **WARN** (L4 fixed; J11 proximity and buck distance remain, L10) | No switcher, inductor or high-current trace is under U7. But two 0.1 mm GND tracks run between U7's lands, the 3.3 V buck is 5.4 mm away, and servo header J11 is 1.3 mm from the IMU body (mechanical stress). |
| 2 | Grounding and return paths | **PASS with notes** | In1 and In4 are solid GND planes with no slots (single polygon each, ~98.7% under U7). In4's VBAT_IN strip is a deliberate edge cut-out and only slow UART lines cross it. Stitching is sparse at the corners, and In3 clocks are referenced to the +3V3 plane. |
| 3 | Current capacity and thermals | **FAIL → PASS with notes after L1–L3** | J2.1 battery feed: one Ø0.20 via plus 9.5 mm of 0.6 mm inner (15 µm) copper. U10 exposed pad: no thermal vias. SERVO_V: sized for about 3 A per side, not a 9 A three-servo stall. All pours connect solidly, with no thermal reliefs. |
| 4 | DFM (JLCPCB 6-layer) | **PASS** | 0.10/0.10 mm against JLC 0.09/0.09. Vias 0.40/0.20 with a 0.10 ring, all filled and capped (POFV). Copper-to-edge 0.50 mm. DRC at all severities: 0 errors, including silk over pads. Minor cleanup items below. |

## Findings and layout adjustments (prioritized)

### Fix before Gerbers (local edits, no re-route of large areas)

| # | Finding | Evidence | Adjustment |
|---|---|---|---|
| L1 | **J2.1 VBAT_IN feed is a single small via + thin inner trace** | J2.1 (F.Cu, 17.5, 34.63) → one Ø0.20 via (16.99, 34.63) → In3 0.60 mm × 15.2 µm for 9.47 mm to (8.10, 33.25). The heli sim gives 0.91 A RMS during a punch and 3.6 A peak. IPC-2152 at 10 °C rise needs 0.61 mm inner for 0.91 A; the drop is ≈ 75 mV at 3.6 A. One Ø0.20 via ≈ 1 A. | Add 3–4 vias (Ø0.25) at the J2.1 launch. Widen the In3 run to ≥ 1.0 mm, or parallel it on F.Cu along the south edge. Add a 3–4 via GND bank at J2.2. |
| L2 | **U10 (TPS63061) exposed pad has no thermal vias** | Zero vias inside the U10 PowerPAD. The nearest plane tie is 1.8 mm away. TI SLVSA92C §11 asks for thermal vias into the GND planes. Worst case is 1S input at full +5V load (≈ 2 A input). | Add 4–6 Ø0.20–0.25 filled and capped vias (POFV, already ordered) in the pad, clear of the opposite-side parts. |
| L3 | **SERVO_V copper and layer ties are undersized for a 9 A stall** | The pours are 1.64–1.75 mm per side at y = 20–28, about 3 A each at 10 °C rise. Only 2 × Ø0.30 F–B vias near J17.1. Servo branches are 0.6 mm. The sim gives 8.5 A peak and 2.8 A flight RMS, so normal flight passes; a sustained 3-servo stall does not. | Add 4 × Ø0.30 vias at the J17.1 launch and a GND via bank at J17.2. Widen the pour corridor at x ≈ 31–36 where free. Otherwise, document that stalls must be short (the servo fuse/BEC limit) or feed the servos from a BEC harness. |
| L4 | **GND tracks between the IMU lands** | Two 0.10 mm GND tracks on B.Cu join U7.7 to U7.9 inside the package outline. TDK AN-000393 §2.1 says to keep traces out of the area under the MEMS package on its mounting layer. | Delete the inner link. Take U7.6/.7/.9 outward and drop each to a GND via outside the body. |
| L5 | **Via too close to the J4 (Tag-Connect) NPTH for POFV** | GND via at (8.749, 25.540): 0.432 mm drill-edge gap to the J4 NPTH, against JLC's 0.45 mm POFV hole-to-hole minimum. | Move the via ≥ 0.05 mm away. |
| L6 | **Acid-trap wedges** | 17 acute track junctions (F/In3/B = 4/2/11). Worst: 25.1° and 39.4° VBAT_IN spokes at Q1.3 (9.36, 8.60) on B.Cu, and a 45° In3 join at (8.10, 33.25). | Re-enter these at ≥ 90°, or fillet them with a small pad or zone. |

### Applied 2026-12-07 (L1–L6)

Edited with a pcbnew script on the routed board; zones refilled. DRC at all severities with schematic parity: **0 violations, 0 unconnected, 0 parity**. Every new hole is ≥ 0.46 mm from the nearest other hole (POFV 0.45). Fab package regenerated: 2008 tracks, 304 vias, 15 via-in-pad locations in `fab/via_in_pad.csv`.

| # | What changed |
|---|---|
| L1 | The single Ø0.20 via at J2.1 is replaced by **3 × 0.50/0.25 VBAT_IN vias** at x = 16.85 (y 33.88 / 34.63 / 35.38), joined on F.Cu (0.6 mm) and on In3 by a 1.0 mm riser. The In3 run to the strip is **0.9 mm** for 4.3 mm and **1.0 mm** for 3.8 mm (was 0.6 mm; 0.9 mm is the limit set by the 0.15 mm battery-class clearance to I2C2_SDA). The GND via at (14.891, 34.244) moved to y = 34.45 to make room. **J2.2 GND bank: 3 × 0.50/0.25 vias** at (18.5, 35.85), (18.5, 36.6), (19.25, 36.6) on a 0.4 mm F.Cu stub. |
| L2 | **2 × 0.40/0.20 GND vias inside U10's exposed pad** at (12.4, 12.6) and (12.4, 13.95), tied to In1/In4 and the F.Cu pour. This is all that fits: In3 CUR_SENSE, UART2 and USB_DP run under the pad and U1's pins sit above it on F.Cu. Fewer than TI's recommendation, so first-article check 2 stays. |
| L3 | **2 more 0.60/0.30 SERVO_V vias** at the J17.1 launch, at (31.75, 33.65) and (30.9, 34.3), inside both SERVO_V pours. That makes 4. Header pin-2 PTHs (J11–J14) already tie F/B every 3.68 mm along the corridor, and vias there clash with In3 motor lines (M3–M7), so none were added there. **J17.2: 3 × 0.50/0.25 GND vias in the pad.** The corridor was not widened (no room against the motor lines). The servo-stall limit in INSTALL-HELI and first-article check 3 still apply. |
| L4 | The five 0.10 mm GND segments under U7's body and the U7.6–U7.7 pad link are deleted. U7.7 now escapes outward (0.15 mm, to y = 15.55, outside the body) onto U7.6's trace; U7.9 keeps its outward via. Nothing but U7's own lead stubs runs inside the package outline on B.Cu. |
| L5 | The GND via moved from (8.749, 25.540) to (8.74, 25.63). Its hole gap to the J4 NPTH is now **0.464 mm** (was 0.432). The F.Cu stub was re-squared. |
| L6 | Q1.3: the three fanned 0.6 mm spokes (25°/39°/64°) are replaced by a via chain (8.0, 7.7) → (8.75, 7.6) → (9.0, 7.6) → (9.5, 7.6), with two square drops into the pad. In3 (8.1, 33.25): the 45° join became a 90° T at (8.1, 33.53). Acute-junction count: 17 → 13. The rest are twelve ordinary 45° joins of 0.1–0.6 mm traces (no wedge below 45°) and one 89.1° join, so they are left as routed. |

### Should fix before Gerbers if time allows, otherwise next spin

| # | Finding | Adjustment |
|---|---|---|
| L7 | **Thermal reliefs are off everywhere.** All 8 zones connect pads FULL (solid). The through-hole GND pins of J11–J14 pin 3 and the J1 USB shell tie solidly into In1, In4 and the outer pours, so hand or selective soldering is hard (cold joints). Solid outer-pour GND on 0402 parts can also cause tombstoning. | Set the outer pours to **thermal relief** (0.3 mm spokes ×4, 0.25 mm gap) for SMD pads, and the inner planes to **thermal for through-hole only** (KiCad "THT thermal"). 4 × 0.3 mm spokes on In1/In4 plus outer still carry > 6 A per pin. |
| L8 | **USB D− ESD stub.** U2 (USBLC6) sits on a 11 mm branch off D− (D+ passes through U2). An ESD strike reaches U1 before the clamp. | Next spin: place U2 at J1 and route both rows through U2's pins before going to the MCU. |
| L9 | **Stitching and inner-layer references.** 65 GND vias (4.1/cm²); the largest gap is ≈ 11–12 mm, at the corners and edges. 48 of 68 SPI/SD/USB layer changes have a GND tie within 2.9 mm. In3 sits 0.17 mm from In2 (+3V3) and 0.55 mm from In4 (GND), so In3 clocks return through the +3V3 plane. FLASH_SCK (15.0, 26.2) and RF_SCK (17.2, 14.8) are 3–4 mm from a GND tie. | Add GND vias every ~3 mm around the board edge (a 2.4 GHz λ/20 ≈ 2.9 mm fence, at least near the CC2500 and antenna) and within 1 mm of each clock layer change. Put a 100 nF +3V3–GND bypass next to the FLASH_SCK and RF_SCK transitions. Move R22 (SD clock damping) next to U1.80. |
| L10 | **IMU mechanics.** J11 (servo 1 header) is 1.3 mm from the U7 body. Plugging in servo leads bends the board at the gyro. U7 is 8.2 mm from the board centre. | Next spin: move U7 toward the centre and away from the headers and the U3/L2 buck (≥ 10 mm). Now: soft-mount the board and strain-relieve the servo leads. Check gyro bias with leads plugged and unplugged. |
| L11 | **Silkscreen size.** 17 text objects are 0.8 mm high and 12 use 0.12 mm strokes, below JLC's 1.0 mm / 0.15 mm legibility guideline. They are not rejected, but may print blurred. | J3/J17 polarity marks and the J11–J14 labels: ≥ 1.0 mm high, 0.15 mm stroke. |
| L12 | **LGA stencil.** U7 apertures are 100% of the land (TDK recommends ~90%). U9 (BMP388) 0.275 × 0.25 mm has an aperture ratio ≈ 0.66 at 0.10 mm stencil. | U7 paste at about 0.59 × 0.33 mm. Ask JLC for a 0.10 mm stencil. Reflow the IMU side last (U7 is on the bottom, so assemble B second). |

## What passed (both reviewers)

- **IMU electrical isolation.** The buck-boost (U10/L1) is 14.5–15 mm away and its switch nodes are ≥ 11 mm from the U7 body. The buck switch node is 3.35 mm from the body edge and 5.3 mm from the centre (WARN, not fail). VBAT/VBAT_IN are ≥ 8.7 mm away, the CC2500 9.3 mm and the antenna 9.7 mm. The signals under U7 on F and In3 (USB, SWD, VCORE, crystal) are shielded by solid In4 GND directly above U7.
- **Planes.** In1 GND, In2 +3V3 and In4 GND are each one contiguous polygon. There are no split planes or slots under any SPI, SD or USB route. The only void chains are via antipads.
- **RF.** All six RF matching and feed nets are 1.7–5.1 mm long on F.Cu over unbroken In1 GND, with zero vias. The CC2500 has five filled GND vias in its exposed pad.
- **+3V3 distribution** (In2 plane plus 34 ties), +5V (0.40–0.60 mm, enough for 1.3 A on outer copper), and the VBAT_IN J3 path (1.5 mm F.Cu + 2.2 mm In3 strip + In4 zone + 3 × 0.6 mm B.Cu, 19.7 mΩ).
- **DFM.** Minimum track and space 0.100/0.1016 mm (JLC 0.09). Vias 283 × 0.40/0.20, 7 × 0.50/0.25, 2 × 0.60/0.30, rings ≥ 0.10. Via-to-track 0.20 mm, hole-to-hole 0.30 mm. Edge clearance 0.50 mm. Ten via-in-pad locations, all POFV, listed in `fab/via_in_pad.csv` and `FAB-NOTES.md`. No silk over exposed copper (the fab clips silk at mask openings). All outer GND islands are tied by vias. The minimum zone fill width is 0.20 mm, so there are no fill slivers.

## First-article checks added by this review

1. J2 connector and harness temperature, plus the VBAT_IN drop, at a full-throttle bench run.
2. U10 case temperature at 1S minimum input and full +5V load, at 60 °C ambient if possible.
3. SERVO_V copper temperature and drop during a 3-servo stall of the maximum allowed duration.
4. Gyro bias and noise with servo leads plugged and unplugged, and with the board torqued in its mount.
5. SPI and SD clock edge quality on the scope.
