# FC-01 Rev D requirements approval record

Fixer: Codex (wave 4)

The human owner approved the WP01 register **with amendments** on 2026-12-08 under **D-12**, with the original **41 TBD/UNKNOWN items to be filled before closure**. On 2026-12-10 the owner added **servo option A** for RQ-SRV-005/FIX-031. The approval source is the dated D-12 row in `fixer_hw_flc/DECISIONS.md` and the option details in `records/WP03/DR-D-12.md`. This document transcribes the decisions into the frozen Rev D design baseline. Approval and test evidence remain distinct.

- Candidate `flight_contol_hw` Rev D at `b2ed7c3fd156b3ebded783e3a9ea077dc4304452`.
- Controlled baseline [REQUIREMENTS.md](REQUIREMENTS.md), [REQUIREMENTS.csv](REQUIREMENTS.csv) and [SPEC.md](../SPEC.md).
- Owner limit queue `fixer_hw_flc/records/WP01/TBD_LIMITS_w4.md`, keyed to the original 41 row IDs. It contains the per-row disposition and the newly explicit missing-cap, stall and installed thermal criteria. No pass may be inferred where a required acceptance limit is UNKNOWN.
- Governance D-13 remains open. WP12 and formal closure require the named independent reviewer. Physical tests remain pending.

## Owner decision crosswalk

All dates and dispositions below are from the corresponding `fixer_hw_flc/DECISIONS.md` row. The register's source key links the implementation of each engineering value to the candidate or the relevant maker and WP records.

| Decision | Recorded disposition | Applied in |
|---|---|---|
| D-01 | 2026-12-07, Rev D on `rev-d`, title block and `FC-01 D YYYY-MM` silk | SPEC introduction and §8, RQ-FAB-007 |
| D-02 | Amended 2026-12-08, TPS630701, ≥3.3 V at 1S power-up, about 2.7 V running | SPEC §§1, 3, 7, 8, RQ-PWR-001–009, 012, 032–034, RQ-ENG-01 and RQ-VER-001 |
| D-03 | 2026-12-07, lower/adjustable port current limit and re-simulated hard short. Implemented with TPS2553DBVR and R42 from WP02/WP04. | SPEC §§3, 7, 8, RQ-PWR-030–034 |
| D-04 | 2026-12-07, on-board bulk and TVS review plus mandatory installer capacitor and pre-flight check. Amended 2026-12-09 to use small MLCCs within 5 mm of J17 and 2026-12-10 to define nearest same-net pad-centre datum. | SPEC §§3, 6b, RQ-SRV-004/005/008/009/010 |
| D-05 | Amended 2026-12-08, J2.2 unwired in heli harness and dedicated FC ground through J3, 1S FC power via J3 only, simulated then measured | SPEC §§1, 5, 6b, RQ-SRV-003/007, RQ-CON-002/003/011/017–019 |
| D-06 | 2026-12-07, U2 beside J1, USB pair on one layer at 90 Ω | SPEC §§2, 7, RQ-USB-001/002 |
| D-07 | 2026-12-07, RF keep-out and GND fence. Frozen RF_KO applies projection plus 1 mm on all copper layers. | SPEC §6a, RQ-RF-012/013 |
| D-08 | 2026-12-08, retain the J11–J14 THT headers | SPEC §§5, 6, RQ-OUT-009/010, RQ-SYS-003/004 |
| D-09 | 2026-12-08, defer LSE | SPEC §§2, 4, RQ-MCU-004 |
| D-10 | 2026-12-08, approve sourced parts, release stock recheck and STD U8/C33 DNP. 2026-12-10 amendment approves C63/C64 CL31A226KAHNNNE (C12891). | SPEC §§2, 6b, 7, 8, RQ-SNS-013, RQ-SRV-004/008, RQ-FAB-008, [approved parts](APPROVED_PARTS.md) |
| D-11 | 2026-12-07, match the supplier's named six-layer stack and recalculate widths | SPEC §§7, 8, RQ-FAB-001, RQ-USB-002, RQ-RF-011 |
| D-12 | 2026-12-08, baseline approved with amendments. 2026-12-10, servo option A and pending stall limits. | All baseline rows, specifically RQ-SRV-005/010/011 and the WP01 limits queue |
| D-13 | Open, independent reviewer to be named by owner | Formal closure and WP12 remain blocked |
| D-14 | 2026-12-07, move to BMP390 and qualify firmware. 2026-12-08 sourcing note routes to D-10. | SPEC §§2, 4, 7, RQ-SNS-003/004/008, RQ-FW-001, RQ-FAB-008 |
| D-15 | 2026-12-08, BOOT0 button only and NRST on J4 | SPEC §§2, 5, RQ-MCU-005/006, RQ-CON-015 |

## Trace and remaining evidence

WP01 preserved the two VR-20261207-001 stage-01 sources (34 candidate REQ IDs and 90 IND IDs) and every original RQ ID. Port-short outcomes, USB attach and USB-only operation, and the RF placement rules remain independently checkable. The wave-4 evidence script checks trace coverage and Markdown/CSV agreement. The archived draft and its wave-0 evidence are available at `b2ed7c3` and in `records/WP01`.

Approved topology and design bounds still require evidence against the specified conditions. WP08 supplies candidate simulation results. WP09 supplies supplier confirmation and regenerated fab/assembly outputs. WP10 coordinates physical acceptance. The WP01 handoff lists what the reviewer must check and the open cross-work-package items.
