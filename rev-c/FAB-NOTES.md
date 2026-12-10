# FC-01 fabrication and assembly notes, revision D (D-01)

Rev D source commit `0b1b7853d068ab31468afebe5f0945839550f749` on `rev-d`.
The board `kicad/FC01-RevC.kicad_pcb` has LF SHA-256
`c20c5f3af8aec687d485dded4123fe4b86fbd8dab6c33db5f6b8bf5349a631b3`.
See [MANIFEST.txt](fab/MANIFEST.txt) for the raw checkout hash and output checksums. Board marking on the
bottom silk: **FC-01 D 2026-12**. File names keep the KiCad project name `FC01-RevC`; the revision is in the title block, in
every Gerber `TF.ProjectId` (…,D), in the job file (`"Revision": "D"`) and in `gerbers/ORDER-NOTES.txt`.

**Not released.** Supplier confirmations (stackup, POFV via sizes, assembly sequence, stencil, X-ray, panel) and the D-10 stock
re-check are still open. The package is on fabrication hold pending those checks and release-owner approval.
Status is tracked in `records/WP09/` in the corrective-program repo.

## Package (`python tools/fab_outputs.py`, writes `fab/`)

| File | Use |
|---|---|
| `FC01-RevC-gerbers.zip` | everything in `gerbers/`: Gerber X2 (6 copper, masks, paste, silk, Edge.Cuts), Excellon drill PTH/NPTH + drill maps, via filling and capping layers, job file, ORDER-NOTES.txt |
| `FC01-RevC-bom-jlc.csv`, `FC01-RevC-cpl.csv` | default build **STD** (U8, C33 not fitted, D-10): 73 BOM lines, 149 placed parts (67 top, 82 bottom) |
| `FC01-RevC-MAG-bom-jlc.csv`, `FC01-RevC-MAG-cpl.csv` | MAG build = STD + U8 MMC5983MA + C33 (from `design.json` `variant`) |
| `FC01-RevC-cpl-rotation-check.csv` | every placed part: footprint, side, rotation, pin-1 pad position; 40 polarised / multi-pin parts marked for the viewer check |
| `FC01-RevC-stackup.csv` | stackup read from the board, compared layer by layer with JLC06161H-3313 |
| `via_in_pad.csv` | one row per physical via that touches an SMD land, all lands it touches (pad@layer) |
| `render/` | 3D renders made by `kicad-cli pcb render` from this board in the same run; `PROVENANCE.txt` has the board hash |
| `MANIFEST.txt` | SHA-256 of every output (raw and with date/time lines removed), board, plotted copy and schematic hashes, DRC result |

What the script checks (it stops with an error otherwise): board and schematic title-block revision = D and the board marking
present; every Gerber `TF.ProjectId` revision = D (never `rev?`) and job file `Revision` = D; board stackup = JLC06161H-3313;
board setup `(filling yes)` and `(capping yes)`; the filling and capping layers hold exactly the board's via positions; BOM has
no MAG-only part, C63/C64 = CL31A226KAHNNNE / C12891, every BOM part has a placement and C63/C64 are on the bottom.

**Zone fills.** Commit `e00987f21fac362bdef2f89c12a788f2a0071a34` saved the corrected fills for CR-WP09-01.
KiCad 10.0.8 reported zero DRC violations, zero unconnected items and zero schematic parity issues on the saved board
both with and without refilling. During export, the temporary refilled copy had the same LF SHA-256 as the saved board
and zero copper fill area change. The exporter also ran DRC with schematic parity on the plotted copy and reported
zero in all three categories.

## Board order (JLCPCB)

| Setting | Value |
|---|---|
| Layers / size / thickness | 6 / 40 × 40 mm / 1.6 mm |
| Stackup | **JLC06161H-3313**, impedance control on |
| Copper outer / inner | 1 oz (0.035 mm) / 0.5 oz (0.0152 mm) |
| Finish | ENIG |
| Via covering | **Epoxy filled and capped (POFV, IPC-4761 Type VII), all 358 vias** |
| Vias | all through; 335 × 0.40/0.20, 19 × 0.50/0.25, 4 × 0.60/0.30 mm (land/drill) |
| Min track / space | 0.10 / 0.10 mm (job file DesignRules) |
| Mounting holes | 4 × Ø3.2 mm NPTH |
| Panel | none designed: single boards (FIX-034 open, see below) |

## Stackup (board file = JLC06161H-3313)

Values as cited by WP06 from https://jlcpcb.com/impedance (accessed 2026-12-08); `fab/FC01-RevC-stackup.csv` is the check.

| Layer | Use | Thickness | εr |
|---|---|---|---|
| F.Cu | signals, top parts, servo power | 0.035 mm | |
| prepreg 3313 | | 0.0994 mm | 4.1 |
| In1.Cu | GND plane | 0.0152 mm | |
| core | | 0.55 mm | 4.6 |
| In2.Cu | +3V3 plane | 0.0152 mm | |
| prepreg 2116 | | 0.1088 mm | 4.16 |
| In3.Cu | signals, VBAT_IN | 0.0152 mm | |
| core | | 0.55 mm | 4.6 |
| In4.Cu | GND plane | 0.0152 mm | |
| prepreg 3313 | | 0.0994 mm | 4.1 |
| B.Cu | signals, bottom parts, GND pour | 0.035 mm | |

Copper + dielectric add up to 1.5384 mm (+ 2 × 0.010 mm mask in the board file, mask thickness not published); the finished
thickness the supplier delivers for the 1.6 mm order is UNKNOWN until the supplier confirms the stack in writing (FIX-007).

Controlled impedance (WP06 FIX-007 layout r1, 2-D field solver): USB 90R 0.13 mm / 0.10 mm gap → 90.25 Ω differential;
RF 50R coplanar 0.16 mm / 0.20 mm gap → 50.37 Ω. Check both in JLC's impedance calculator for JLC06161H-3313 before ordering.

## Vias and via-in-pad (FIX-032)

- KiCad's board setup sets filling and capping for the board (every via "from board"). KiCad 10.0.8 writes no via-protection
  data for that case, so the script writes `FC01-RevC-filling-front-back.gbr` and `FC01-RevC-capping-front-back.gbr` from a copy
  with the board value written into each via (drill data identical, checked), lists them in the job file and states POFV in
  ORDER-NOTES.txt. Select "Epoxy Filled & Capped" on the order form as well.
- `via_in_pad.csv`: 125 vias touch SMD lands (135 pad contacts; drill inside a land for 115, annulus only for 10). Exact pad
  shapes are used. WP06's S09 list (148) counts pad/via pairs with pad bounding boxes; the script reproduces it (148 rows, 137 vias).
  Examples: 5 GND vias in U11's exposed pad, U10.12/U10.13, C63.2, C64.1, J17.1/J17.2.
- Supplier acceptance of POFV for the 0.60/0.30 and 0.40/0.20 sizes: UNKNOWN (to confirm in writing).

## Assembly (FIX-012, not agreed with the assembler)

- Parts on both sides (STD: 67 top, 82 bottom). Heavy / tall parts: top U1 LQFP-100, J1 USB-C, J11–J14 THT headers; bottom
  J6 microSD, L2 inductor, U6 SOIC-8. Side order and reflow profile: **to be set by the assembler** (part masses UNKNOWN).
- Stencil thickness and apertures for U7 (LGA-14), U9 (BMP390 LGA-10), U10 (VQFN-HR-15) and U11 (VQFN-20 EP): UNKNOWN,
  assembler to propose. Inspection: X-ray of U7, U9, U10, U11 (and U8 in MAG builds) requested; availability UNKNOWN.
- J11–J14 (THT servo headers): assembler fits them or they are hand-soldered after reflow.
- Wire pads, not in BOM/CPL: J3, J5, J10, J15, J17, J18. TP1–TP4 are bare test pads.
- **CPL rotations** are KiCad's, no offsets applied. Check pin 1 / polarity of the 40 parts marked in
  `FC01-RevC-cpl-rotation-check.csv` in the assembler's placement viewer (top and bottom) before confirming the order.
- **C63/C64 1206 land** (`C_1206_3216Metric`, pads 1.15 × 1.80 mm at ±1.475 mm, paste = pad): gap 1.80 mm vs Samsung 3216
  reflow guidance 1.64–1.76 mm, pad length 1.15 mm vs 1.19–1.31 mm; width 1.80 mm and span 4.10 mm within range (Samsung
  values as cited in WP04 ANS-CR-WP03-06). Same land as C1/C15/C16. Assembler acceptance: UNKNOWN.

## Sourcing (D-10)

- U9 BMP390, U3 AP63203WU-7, D11 SD09-7, D12 BZX38450-B3V0X: JLC Global Sourcing or consignment (D11/D12 have no LCSC code).
- C1/C15/C16/C63/C64: CL31A226KAHNNNE (C12891), all builds.
- Stock re-check of every BOM line **≤ 7 days before release** (D-10). Latest evidence: C12891 only (WP04, 2026-12-10); all other
  lines UNKNOWN for this package.

## Connector map (designators hidden on the silk for J5, J10, J15, J18)

| Ref | Function | Side | Centre (mm, board coords) | Pins |
|---|---|---|---|---|
| J3 | battery 1S–2S | top | 11.55, 35.40 | 1 VBAT_IN (+), 2 GND (−) |
| J17 | servo supply | top | 29.30, 35.00 | 1 SERVO_V (+), 2 GND (−) |
| J5 | debug UART | bottom | 19.27, 5.72 | 1 GND, 2 UART2_TX, 3 UART2_RX |
| J10 | motor outputs | bottom | 38.45, 26.50 | 1 M1, 2 M2, 3 M3, 4 M4, 5 GND |
| J15 | buzzer | bottom | 18.15, 18.60 | 1 +5V, 2 BUZZ_N |
| J18 | RPM input | bottom | 1.60, 35.45 | 1 RPM_IN, 2 GND ("G" on silk) |
| J4 | SWD, Tag-Connect TC2030-NL | bottom | 9.75, 27.85 | 1 +3V3, 2 SWDIO, 3 NRST, 4 SWCLK, 5 GND, 6 SWO |

## Programming and test access (FIX-034, open)

Programming: J4 Tag-Connect TC2030-NL (no-legs) on the bottom; USB DFU through J1 (BOOT0 button SW1). Test pads: TP1 GND (top
5.5, 29.5), TP2 VBAT, TP3 +5V, TP4 +3V3 (bottom). No panel, rails or fixture are designed; panel and fixture to be agreed with
the assembler and WP10.
