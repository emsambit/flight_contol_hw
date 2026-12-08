# D-12 approval package: FC-01 requirement register draft r1 (wave 0)

Prepared by WP01. The fixer was a Claude subagent (wave-0 reassignment), building on partial prior work by Codex. Date: 2026-12-08. Base design: `35d6a54`, branch `fix/WP01-req`.
**This package is not an approval.** Only the owner fills in the decision at the end.

## 1. What the owner is asked to approve
The 129 rows in [REQUIREMENTS.md](REQUIREMENTS.md) (CSV: [REQUIREMENTS.csv](REQUIREMENTS.csv)) as the FC-01 requirements
baseline. Approval replaces PROD-TBD (FIX-008). Rows that depend on an open decision, or that carry a TBD limit, may be
approved only as "intent". Their limits then return for approval when filled. The owner may approve, amend or reject each row.

## 2. Coverage (FIX-018)
- All 34 rows of `candidate_register_r2.md` (REQ-*) and all 90 rows of Codex `independent_register.md` (IND-001–IND-090)
  are traced in the register's last column. The generator script checks this, and the hand-off records the command.
- Merged candidate rows are split. Each fault outcome now has its own row: port short → NRST (RQ-PWR-032), +3V3 (033) and +5V (034).
  Each RF placement rule also has its own row (RQ-RF-009 … RQ-RF-014). The USB-only operating conditions are atomic (RQ-PWR-020 … 024).
  This also covers audit V3-22-02.
- Operating conditions are kept: normal 3.0–8.4 V vs design 2.8–9.0 V (RQ-PWR-001/002); 4.40 V VBUS with ≤ 0.42 A (022);
  the M8 0.8 V level, marked as a modeled ESC threshold (RQ-OUT-008); the 1.3 A boost limit valid only above 4 V (RQ-PWR-005).
- The program engineering targets ENG-01 … ENG-09 (SPECIFICATION.md §3) are mapped to rows. Their final limits follow D-02 … D-07, D-11 and WP02/WP03 work.

## 3. TBD / UNKNOWN items for the owner (41 rows)
| Area | Rows | What is missing |
|---|---|---|
| Mass, height, outline tolerances | RQ-SYS-003, RQ-SYS-004, RQ-MECH-001, RQ-MECH-002 | No owner mass or height limit. No dimensional tolerance (mass/height also depend on D-08) |
| Load profiles and operating states | RQ-SYS-002, RQ-PWR-001, 002, 005, 006, RQ-OUT-004 | Full-FC-load profile; boost current below 4 V VIN; approved +5V budget; PWM rates |
| Capacitance | RQ-PWR-008, RQ-PWR-031 | Guaranteed effective C5/C6 and C58 (UNKNOWN) and an acceptance limit |
| Protection | RQ-PWR-010 … 014, 016 | Reverse-voltage, surge and pulse definitions; TVS VWM = 9.0 V design max (zero margin); snubber criterion; hot-plug protocol |
| Port short | RQ-PWR-032 … 034 | NRST threshold, +3V3 limit, +5V minimum (ENG-02 / D-03) |
| Leakage / isolation | RQ-PWR-024, RQ-MEAS-006 | USB back-feed leakage; PC1 isolation leakage |
| Servo rail | RQ-SRV-005 | Servo/BEC voltage limits (ENG-04 / D-04) |
| Harness | RQ-CON-003, RQ-CON-013 | Approved ESC list; RPM input level range |
| ADC limits | RQ-MEAS-002, 003 | MCU rail state for the PC0 abs-max check (DS12110 Table 12 dependency) |
| USB / RF geometry | RQ-USB-001, 002, RQ-RF-009 … 014 | U2 distance, impedance tolerance, EP via count, symmetry, keep-out margin and fence pitch (ENG-06), crystal distance |
| RF performance | RQ-RF-015 | Range acceptance (the SPEC has an estimate only) |
| Thermal / layout | RQ-LAY-001 | U10 thermal via count |
| Verification gates | RQ-VER-001, 002 | Source impedance, load profile and NRST criteria for cold start and servo steps |
| Sensors | RQ-SNS-009 | TMP117 population policy |

## 4. Conflicts found (owner text vs design or vs other owner text)
| # | Conflict | Disposition in this draft |
|---|---|---|
| 1 | SPEC §2 "reset/BOOT buttons" vs design (BOOT0 SW1 only, NRST on J4.3) | Open decision D-15. DR-D-15 filed. SPEC flagged, not changed (FIX-036 BLOCKED) |
| 2 | SPEC §2/§4 optional LSE vs design (PC14/PC15 not connected, no footprints) | Open decision D-09. DR-D-09 filed. SPEC flagged (FIX-045 BLOCKED) |
| 3 | SPEC §5 DECIDE / §6 item 4 "solder pads" vs THT headers J11–J14 in design, BOM and FAB-NOTES | Open decision D-08. DR-D-08 filed. SPEC flagged (FIX-027 BLOCKED; FIX-019/020 connector-type part BLOCKED) |
| 4 | SPEC §5 GPS "TX, RX" vs J8 pin 3 GPS_RX (PD0) / pin 4 GPS_TX (PD1); the RC/UART8 rows already used the FC view | Corrected to the FC-view convention and harness table added (FIX-020). The convention needs D-12 approval |
| 5 | SPEC L48/L175 "2 × 10 µF" / "10 µF" vs BOM 22 µF (C5, C6, C58) | Corrected, with a nominal/effective note (FIX-021). Effective minimum UNKNOWN |
| 6 | SPEC L125 "R21" SD clock vs design R22; L140 TI designators vs board | Corrected, with a crosswalk (FIX-044) |
| 7 | SPEC L5 "150 parts" vs 155 / 159 / 144 | Corrected, with stated denominators (FIX-049) |
| 8 | SPEC L55, L120, L128 BAT+ pad/link text vs two-pad J17; L126 blanket 100 kΩ vs R34 4.7 kΩ | Corrected (FIX-019) |
| 9 | SPEC §2 L29 USB single-layer 90 Ω with U2 beside J1 vs as-routed board | D-06 (a) decided: re-route. Requirement kept (RQ-USB-001/002). WP06 owns the fix |
| 10 | SPEC L129 J2 contact ≤ 1 A vs modeled 1.05 A (J2-only) / 1.36 A (dual feed) | D-05 decided. Requirement kept (RQ-CON-011). WP03 owns the fix |
| 11 | SPEC L15 2.8 V design minimum vs TPS63061 2.5 V VIN minimum under load (sim 2.498 V) | D-02 decided (TPS63070 first, raise minimum as fallback). RQ-PWR-002/RQ-ENG-01 marked D-02 dependent |
| 12 | TVS SMF9.0CA VWM 9.0 V = design maximum 9.0 V | Listed as TBD (RQ-PWR-013). The owner must accept the margin or change the range/part |

## 5. Decision dependencies of rows
| Decision | State | Rows |
|---|---|---|
| D-02 | decided (owner 2026-12-07) | RQ-PWR-001 … 005, 007 … 009, 012, RQ-LAY-001, RQ-ENG-01, RQ-VER-001 |
| D-03 | decided | RQ-PWR-030 … 034 |
| D-04 | decided | RQ-SRV-004, 005 |
| D-05 | decided | RQ-SRV-003, 007, RQ-CON-003, RQ-CON-011 |
| D-06 | decided | RQ-USB-001, 002 |
| D-07 | decided | RQ-RF-012, 013 |
| D-08 | **open** | RQ-SYS-003, 004, RQ-OUT-010 |
| D-09 | **open** | RQ-MCU-004 |
| D-10 | **open** (WP04) | RQ-SNS-010, RQ-RF-005, 006, RQ-FAB-008 |
| D-11 | decided | RQ-USB-002, RQ-RF-011, RQ-FAB-001 |
| D-12 | **open** (this package) | every row; rows naming D-12 have no limit until it is approved |
| D-14 | decided | RQ-SNS-003, 008 |
| D-15 | **open** | RQ-MCU-005 |

## 6. Owner decision (owner only)
| Field | Value |
|---|---|
| Decision (approve all / approve with amendments / reject) | |
| Rows amended or excluded | |
| Name, role, date, revision approved | |
