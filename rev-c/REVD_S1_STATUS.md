# Rev D after the Sprint 1 datasheet review: clean branch `rev-d-s1-clean`

Date: 2026-12-12. Base: `rev-d` at ae68193. Added: Fix A (82865f4). Nothing else.
Full records (findings, checks, decisions): private repo emsambit/fixer_hw_flc, `records/SPRINT1/FINDINGS.md` and `DECISIONS.md`.

**Not a fabrication release.** Fix A is FIXED_PENDING_VERIFY (Codex check pending). D-13 (independent reviewer) is open, so
nothing is CLOSED. Simulation is not physical evidence.

## What this branch contains

| Item | Decision | Change | Status |
|---|---|---|---|
| Fix A: 16 schematic pin electrical types corrected to the manufacturer pin tables (U1.13/14/17/18, U6.3/7, U7.1, U8.5/10/15, U9.7, U11.2/3, U13.5); D11 drawn as the unidirectional SD09-7 (pin 1 cathode on RPM_IN); PWR_FLAG on MAG_CAP | D-18 | rev-c/tools/gen_revc.py, schematic, symbol library. No net, part, value, footprint or board change (netlist connectivity identical, 145 nets, 162 parts) | Peer check by Codex pending |

ERC on this branch: 0 errors, 2 warnings (U6 WP/HOLD bidirectional on +3V3). The warnings are the real finding F-3V3-2,
handled by D-19 below, and are left visible on purpose.

## Sprint 1 findings decided without a design change

| Finding | Decision |
|---|---|
| U6 WP/HOLD tied to +3V3: Quad-SPI reads could drive them against the rail (F-3V3-2) | D-19: firmware rule, never enable Quad mode on U6. Both rev-c firmwares use U6 on SPI1 only |
| Stock KiCad footprint pad margins on U1 (LQFP-100), U2 and U3 (SOT-23-6) differ slightly from the datasheet layouts | D-20: accepted |
| 247 Sprint 1 results UNKNOWN (power-state behaviour, transients, effective capacitance, firmware setup, missing per-part data) | D-22: routed to WP08 simulation, D-12 limits and the bench plan |

## Claims rejected on checking (no change)
- U7 ICM-42688-P footprint "X/Y swapped" (P1): the footprint matches the package drawing. D-21: owner to glance at PDF page 56 to close.
- +3V3 ramp-time conflict between BMP390 and ICM-42688-P (P2): not proven.

## Not in this branch (on purpose)
- ENG-01 option B (U13 enable from U10 power-good): unfinished work, parked on `fix/WP05-ENG01-pggate` (board not routed, not verified, do not merge).
- WP08 cold-start simulation: 261 cases still running.

## Open before fabrication
ENG-01, WP08, D-13 reviewer, D-12 limits (41 TBD), Fix A verification, WP12 re-validation on the final commit, JLC
questions (owner OK), stock re-check within 7 days, J17 type, U2-beside-J1 limit, build timestamps, FC01-RevC file renaming,
missing datasheets (J16, Y2 exact, Murata per-part), owner release.
