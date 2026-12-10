# FC-01 approved parts list (Rev D corrective action)

**Status: APPROVED (D-10, owner, 2026-12-08)** for §1-§2 as proposed in wave 0 (`records/WP04/DR-D-10.md`): BMP390, U3,
D11 and D12 come through JLC Global Sourcing or consignment; default build STD (U8/C33 DNP); stock re-check ≤ 7 days
before release. Conditions carried from the proposal: A-06 (BZX384 alternate) only after WP08 re-simulation; A-11
(C49/C50 22 pF) only after YXC confirms CL 16 pF; A-12 (C33) open until DC-bias data exists.
§3 (wave-1 additions for D-02/D-03/D-04: TPS630701, TPS2553DBVR, R_ILIM, D6 re-rating, J17 bulk, U10 passives) was
added 2026-12-08 at the coordinator's wave-1 request; those lines are **APPROVED-PENDING-OWNER-CONFIRMATION** until the
coordinator records the owner's acknowledgement of the additions.

Revision: r1 PROPOSED (wave 0, 2026-12-08 07:2x) → r2 APPROVED + wave-1 additions (2026-12-08, Claude fixer) → r3 wave-1
addenda §3b (2026-12-08 ~11:20 UTC, coordinator routing of WP02/WP03 needs) and D6 aligned to WP03's final CR-WP03-01 r2
(D6 **stays SMF9.0CA**; SMBJ9.0A/SMAJ9.0A withdrawn to not-used alternates). §3b lines are **added in wave 1, pending owner
confirmation of addenda**. r4 (2026-12-08 ~12:00 UTC, CR-WP05-01): owner approved §3b at the wave-1 exit
(records/STATUS.md) and ruled C_SB = 25SVPF100M on an 8 mm pad; A3-05 is decided (option 2) and W1-08 is the BOM line for **C63 (= C_SB)**.

**r5 (2026-12-10). Fixer: Codex (wave 3).** Under the owner's D-04 and D-10 amendments and WP03's
`CR-WP03-06` / `DR-D-10` option A, [W1-08 and A3-05](#a3-05-j17-mlcc-bank-r5) approve Samsung
CL31A226KAHNNNE (C12891) for C63 and C64, fitted in all build variants. The r4 Panasonic 25SVPF100M (C136279)
C_SB disposition is superseded. The §1 C1/C15/C16 line describes the frozen BOM. D-10 requires the release stock recheck.

| Field | Value |
|---|---|
| Owner WP / author | WP04 Components & Sourcing. Fixer: Claude subagent (wave-0 reassignment); partial prior work by Codex (stock script and 2026-12-07 snapshot, datasheet cache) |
| Base | `flight_contol_hw@35d6a54`, worktree branch `fix/WP04-sourcing` (uncommitted) |
| Decisions relied on | D-10 approved 2026-12-08; D-14 (a) BMP390; D-02 as amended 2026-12-08 (TPS630701); D-03 (a) (TPS2553DBVR + 56.2 kΩ); D-04 (c) |
| Stock evidence | `rev-c/review/jlc-stock-2026-12-08c.csv` (§3b addenda, 11:19:41-11:19:51 UTC, `records/WP04/Read-JlcStock_w1addendum.ps1`), `rev-c/review/jlc-stock-2026-12-08b.csv` (wave 1, 02:46-02:48 UTC, `records/WP04/Read-JlcStock_r3.ps1`) and `rev-c/review/jlc-stock-2026-12-08.csv` (JLC public parts search, read 2026-12-08 01:36-01:37 UTC; method and per-query SHA-256 in the CSV; script `records/WP04/Read-JlcStock_r2.ps1`). Earlier snapshots kept: `jlc-stock-2026-12-06.csv`, `jlc-stock-2026-12-07.csv` (Codex) |
| Path ownership | `rev-c/requirements/` is shared with WP01. This file is WP04's; WP01 owns the rest of the folder |

Rules for this list:
- Stock figures are distributor readings, not reservations. ENG-08: re-read within 7 days of release.
- "Manufacturer (JLC-reported)" is the brand JLC shows for that code. A line is controlled only when MPN **and**
  manufacturer are named (proposal CR-WP04-02 adds a Manufacturer field to the BOM).
- Datasheets: the manufacturer URL where WP04 could identify it; otherwise the LCSC-hosted copy, marked as such. Revisions
  read from the copy cached under `records/WP04/_cache/` (git-ignored, not redistributed).
- An alternate is usable only after D-10 approves it **and** the dependent check named in its table is done.

## 1. Every BOM line (35d6a54 BOM, 73 lines)

| BOM line (refs) | Value | MPN (as in BOM) | Manufacturer (JLC-reported) | JLC/LCSC code | Stock 2026-12-08 (UTC time) | Datasheet | WP04 disposition |
|---|---|---|---|---|---|---|---|
| C1,C15,C16 | 22 uF 25 V | CL31A226KAHNNNE | Samsung Electro-Mechanics | C12891 | 3114535 (01:36:25) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_Samsung-Electro-Mechanics-CL31A226KAHNNNE_C12891.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C2,C4,C10,C11,C17,C18,C19,C20,C21,C25,C27,C30,C35,C36,C37,C38,C39,C40,C41,C44,C45,C46,C47,C57 | 100 nF | GRM155R71C104KA88D | Murata Electronics | C71629 | 1119071 (01:36:26) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081616_Murata-Electronics-GRM155R71C104KA88D_C71629.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C3,C32 | 10 nF | GRM155R71H103KA88D | Murata Electronics | C77019 | 549478 (01:36:26) | https://www.lcsc.com/datasheet/lcsc_datasheet_1809251103_Murata-Electronics-GRM155R71H103KA88D_C77019.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C5,C6,C58 (+ new C_IN3, C_OUT4 per CR-WP02-01 r2) | 22 uF 25 V | GRM21BR61E226ME44L | Murata Electronics | C86816 | 50854 (01:36:27) | https://www.lcsc.com/datasheet/lcsc_datasheet_2410121552_Murata-Electronics-GRM21BR61E226ME44L_C86816.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C7,C8,C9,C13,C14,C33 | 22 uF 10 V | GRM21BR61A226ME44L | Murata Electronics | C441864 | 431 (01:36:28) | https://www.lcsc.com/datasheet/lcsc_datasheet_2410010301_Murata-Electronics-GRM21BR61A226ME44L_C441864.pdf (distributor-hosted copy) | APPROVED for C7,C8,C9,C13,C14 (C33 DNP in STD; part open, FIX-022 A-12); LOW-STOCK WATCH (431 at 02:46 UTC) |
| C12 | 10 uF 25 V | GRM21BR61E106KA73L | Murata Electronics | C84416 | 158116 (01:36:29) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_Murata-Electronics-GRM21BR61E106KA73L_C84416.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C22,C42 | 10 uF 10 V | GRM188R61A106KE69D | Murata Electronics | C77044 | 763508 (01:36:29) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_Murata-Electronics-GRM188R61A106KE69D_C77044.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C23,C24,C31 | 2.2 uF | GRM155R61A225KE95D | Murata Electronics | C77002 | 132464 (01:36:30) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081616_Murata-Electronics-GRM155R61A225KE95D_C77002.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C26,C34,C43 | 1 uF | GRM155R61A105KE15D | Murata Electronics | C76999 | 150827 (01:36:31) | https://www.lcsc.com/datasheet/lcsc_datasheet_1810201320_Murata-Electronics-GRM155R61A105KE15D_C76999.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C28,C29 | 15 pF | GRM1555C1H150JA01D | Murata Electronics | C76950 | 83846 (01:36:31) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081611_Murata-Electronics-GRM1555C1H150JA01D_C76950.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C48 | 100 nF | GRM155R61A104KA01D | Murata Electronics | C76997 | 5472 (01:36:32) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/1810241130_Murata-Electronics-GRM155R61A104KA01D_C76997.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C49,C50 | 27 pF | GRM1555C1H270JA01J | Murata Electronics | C3892269 | 13096 (01:36:33) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2308111506_Murata-Electronics-GRM1555C1H270JA01J_C3892269.pdf (distributor-hosted copy) | APPROVED CONDITIONAL (A-11): → 22 pF GRM1555C1H220JA01D C76960 after YXC confirms CL 16 pF; until then 27 pF stays |
| C51,C53 | 100 pF | GRM1555C1H101JA01D | Murata Electronics | C77177 | 647115 (01:36:33) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081617_Murata-Electronics-GRM1555C1H101JA01D_C77177.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C52,C54 | 1.0 pF | GRM1555C1H1R0CA01D | Murata Electronics | C76953 | 18281 (01:36:34) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/1811081611_Murata-Electronics-GRM1555C1H1R0CA01D_C76953.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C55 | 1.8 pF | GJM1555C1H1R8BB01D | Murata Electronics | C76902 | 20196 (01:36:34) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081611_Murata-Electronics-GJM1555C1H1R8BB01D_C76902.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C56 | 1.5 pF | GRM1555C1H1R5CA01D | Murata Electronics | C76958 | 21566 (01:36:35) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/1811081613_Murata-Electronics-GRM1555C1H1R5CA01D_C76958.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| C59 | 220 pF | GRM1555C1H221JA01D | Murata Electronics | C71693 | 1239105 (01:36:36) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081614_Murata-Electronics-GRM1555C1H221JA01D_C71693.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| D1,D6,D10 | SMF9.0CA | SMF9.0CA | hongjiacheng | C19077504 | 20804 (01:36:36) | generic hongjiacheng C19077504 rev 2.2 (see proposal: Littelfuse SMF series, revised 05/15/20) | APPROVED CHANGE (A-01): Littelfuse SMF9.0CA C1851351 for D1, D6, D10 (D6 stays SMF9.0CA per WP03 CR-WP03-01 r2; 1 392 at 11:19:51); route: JLC assembly stock |
| D2,D5,D8 | B5819WS | B5819WS | Jiangsu Changjing Electronics Technology Co., Ltd. | C22624 | 513957 (01:36:37) | CJ (Jiangsu Changjiang) B5817WS-B5819WS datasheet rev E Mar 2015, http://www.cj-elec.com (LCSC copy C22624) | APPROVED CHANGE (A-02): CJ B5819WS C22624; route: JLC assembly stock |
| D3 | Green | 150060GS75000 | Wurth Elektronik | C5252984 | 12056 (01:36:38) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2306061155_Wurth-Elektronik-150060GS75000_C5252984.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| D4 | Amber | 150060AS75000 | Wurth Elektronik | C6976659 | 5998 (01:36:39) | UNKNOWN | APPROVED as-is; route: JLC assembly stock |
| D7 | BZT52C10S | BZT52C10S | hongjiacheng | C19077446 | 243036 (01:36:40) | generic hongjiacheng listing C19077446 (see proposal: Diodes BZT52C10S-7-F, DS30093 Rev 20-2) | APPROVED CHANGE (A-03): Diodes BZT52C10S-7-F C260895; route: JLC assembly stock (738 on 12-08: ≥ 1 per board) |
| D9 | BAT54WS | BAT54WS | FUXINSEMI | C3040452 | 47861 (01:36:40) | generic FUXINSEMI listing C3040452 (see proposal: Diodes BAT54WS-7-F, DS30098 Rev 14-2) | APPROVED CHANGE (A-04): Diodes BAT54WS-7-F C124205; route: JLC assembly stock |
| D11 | SD09-7 | SD09-7 | n/a | none | UNKNOWN (01:36:41) | https://www.diodes.com/assets/Datasheets/SD09.pdf (Jan 2025) | APPROVED (A-05); route: JLC Global Sourcing or consignment (not in JLC library); stock UNKNOWN |
| D12 | BZX38450-B3V0 | BZX38450-B3V0X | n/a | none | UNKNOWN (01:36:42) | https://assets.nexperia.com/documents/data-sheet/BZX38450_SER.pdf (rev 3 per review/codex-I; fetch refused 2026-12-07) | APPROVED (A-06); route: JLC Global Sourcing or consignment; BZX384-B3V0,115 only after WP08 re-sim |
| J1 | USB4105-GF-A | USB4105-GF-A | Global Connector Technology | C3020560 | 1090 (01:36:43) | https://gct.co/connector/usb4105 | APPROVED as-is; route: JLC assembly stock |
| J2 | ESC (JST-SH 8) | SM08B-SRSS-TB | JST | C160407 | 91884 (01:36:43) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_JST-SM08B-SRSS-TB-LF-SN_C160407.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| J6 | microSD | DM3AT-SF-PEJM5 | HRS(Hirose) | C114218 | 6189 (01:36:44) | https://www.lcsc.com/datasheet/lcsc_datasheet_2410121938_HRS-Hirose-DM3AT-SF-PEJM5_C114218.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| J7 | RC RX (JST-SH 4) | SM04B-SRSS-TB | JST | C160404 | 16875 (01:36:44) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_JST-SM04B-SRSS-TB-LF-SN_C160404.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| J8 | GPS (JST-SH 6) | SM06B-SRSS-TB | JST | C160405 | 13254 (01:36:45) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_JST-SM06B-SRSS-TB-LF-SN_C160405.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| J9 | UART8 (JST-SH 4) | SM04B-SRSS-TB | JST | C160404 | 16875 (01:36:44) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_JST-SM04B-SRSS-TB-LF-SN_C160404.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| J11 | OUT 5 | TSW-103-07-L-S | Samtec | C3345516 | 191 (01:36:46) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2404071005_Samtec-TSW-103-07-L-S_C3345516.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| J12 | OUT 6 | TSW-103-07-L-S | Samtec | C3345516 | 191 (01:36:46) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2404071005_Samtec-TSW-103-07-L-S_C3345516.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| J13 | OUT 7 | TSW-103-07-L-S | Samtec | C3345516 | 191 (01:36:46) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2404071005_Samtec-TSW-103-07-L-S_C3345516.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| J14 | OUT 8 / TAIL | TSW-103-07-L-S | Samtec | C3345516 | 191 (01:36:46) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/2404071005_Samtec-TSW-103-07-L-S_C3345516.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| J16 | ANT u.FL | U.FL-R-SMT-1(10) | HRS(Hirose) | C88373 | 47903 (01:36:46) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_HRS-Hirose-U-FL-R-SMT-1-10_C88373.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| L1 | 1.0 uH | XFL4020-102MEC | Coilcraft | C5355380 | 5607 (01:36:47) | https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xfl/xfl4020/ | APPROVED as-is; route: JLC assembly stock |
| L2 | 3.3 uH | XAL4030-332MEC | Coilcraft | C2937437 | 379 (01:36:48) | https://www.coilcraft.com/en-us/products/power/shielded-inductors/molded-inductor/xal/xal4030/ | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| L3,L4,L5 | 1.2 nH | LQG15HS1N2S02D | Murata Electronics | C77105 | 24769 (01:36:48) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_Murata-Electronics-LQG15HS1N2S02D_C77105.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| Q1 | AO3401A | AO3401A | UMW(Youtai Semiconductor Co., Ltd.) | C347476 | 1283574 (01:36:49) | https://www.lcsc.com/datasheet/lcsc_datasheet_2411121106_UMW-Youtai-Semiconductor-Co---Ltd--AO3401A_C347476.pdf (distributor-hosted copy) | APPROVED (MPN); route: JLC assembly stock; source AOS C15127 (CR-WP04-02_r2; UMW C347476 no longer used, §3 Q1 table) |
| Q2 | AO3400A | AO3400A | Alpha & Omega Semicon | C20917 | 994135 (01:36:49) | https://www.lcsc.com/datasheet/lcsc_datasheet_1811081213_Alpha---Omega-Semicon-AO3400A_C20917.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R1,R9,R10,R17,R18,R21,R39,R40 | 10 k | RC0402FR-0710KL | YAGEO | C60490 | 6264287 (01:36:50) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-0710KL_C60490.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R2 | 0.47R | RL0603FR-070R47L | YAGEO | C326953 | 94697 (01:36:51) | https://wmsc.lcsc.com/wmsc/upload/file/pdf/v2/lcsc/1811141443_YAGEO-RL0603FR-070R47L_C326953.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R3 | 41.2 k 1% | RC0402FR-0741K2L | YAGEO | C185416 | 51305 (01:36:51) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-0741K2L_C185416.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R4,R6,R7 | 10 k 1% | RC0402FR-0710KL | YAGEO | C60490 | 6264287 (01:36:50) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-0710KL_C60490.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R5 | 4.7 k 1% | RC0402FR-074K7L | YAGEO | C105871 | 12644364 (01:36:52) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-074K7L_C105871.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R8,R37 | Ferrite 120R@100MHz | BLM15PX121SN1D | Murata Electronics | C88970 | 27001 (01:36:53) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_Murata-Electronics-BLM15PX121SN1D_C88970.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R11,R12 | 1 k | RC0402FR-071KL | YAGEO | C106235 | 6768459 (01:36:53) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-071KL_C106235.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R13,R14 | 5.1 k 1% | RC0402FR-075K1L | YAGEO | C105872 | 4241758 (01:36:54) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-075K1L_C105872.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R15 | 3.3 k 1% | RC0402FR-073K3L | YAGEO | C137992 | 1023357 (01:36:54) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-073K3L_C137992.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R16 | 5.6 k 1% | RC0402FR-075K6L | YAGEO | C163457 | 2261328 (01:36:55) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-075K6L_C163457.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R19,R20,R34 | 4.7 k | RC0402FR-074K7L | YAGEO | C105871 | 12644364 (01:36:52) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-074K7L_C105871.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R22 | 22 R | RC0402FR-0722RL | YAGEO | C114765 | 6768296 (01:36:56) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-0722RL_C114765.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R23,R24,R25,R26,R27,R28 | 47 k | RC0402FR-0747KL | YAGEO | C93943 | 4806719 (01:36:57) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-0747KL_C93943.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R29,R30 | 2.2 k | RC0402FR-072K2L | YAGEO | C114762 | 72892 (01:36:57) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-072K2L_C114762.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R31,R32,R33,R36 | 100 k | RC0402FR-07100KL | YAGEO | C60491 | 13014703 (01:36:58) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-07100KL_C60491.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R35 | 100 R | RC0402FR-07100RL | YAGEO | C106232 | 16135050 (01:36:59) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-07100RL_C106232.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| R38 | 56 k 1% | RC0402FR-0756KL | YAGEO | C114756 | 1072541 (01:36:59) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_YAGEO-RC0402FR-0756KL_C114756.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock |
| SW1 | BOOT | PTS810SJM250SMTRLFS | C&K | C116501 | 64 (01:37:00) | https://www.lcsc.com/datasheet/lcsc_datasheet_2304140030_C-K-PTS810SJM250SMTRLFS_C116501.pdf (distributor-hosted copy) | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| U1 | STM32H743VIT6 | STM32H743VIT6TR | STMicroelectronics | C5271084 | 1430 (01:37:01) | https://www.st.com/resource/en/datasheet/stm32h743vi.pdf | APPROVED as-is; route: JLC assembly stock |
| U2 | USBLC6-2SC6 | USBLC6-2SC6 | TECH PUBLIC | C2827654 | 184970 (01:37:02) | https://www.st.com/resource/en/datasheet/usblc6-2.pdf | APPROVED as-is; route: JLC assembly stock. r4 note: the cited datasheet is ST's but C2827654 is TECH PUBLIC's part; WP04 proposes ST C7519 (CR-WP04-09 item 2, pending owner); until approved the fitted source stays TECH PUBLIC (ANS-WP05-Q-01) |
| U3 | AP63203WU-7 | AP63203WU-7 | Diodes Incorporated | C780769 | 0 (01:37:03) | https://www.diodes.com/assets/Datasheets/AP63200-AP63201-AP63203-AP63205.pdf (DS41326 Rev 3-2) | APPROVED (A-07); route: JLC Global Sourcing or consignment (0 at JLC); stock UNKNOWN |
| U4 | TMP117AIDRVR | TMP117AIDRVR | Texas Instruments | C699536 | 6746 (01:37:04) | https://www.ti.com/lit/ds/symlink/tmp117.pdf | APPROVED as-is; route: JLC assembly stock |
| U6 | W25Q128JVSIQ | W25Q128JVSIQ | Winbond Elec | C97521 | 77502 (01:37:10) | https://www.winbond.com/hq/product/code-storage-flash/qspi-nor/w25q-jv/?__locale=en&partNo=W25Q128JVSIQ | APPROVED (A-10): keep under Winbond longevity (status N, longevity Y); re-check per release; route: JLC assembly stock |
| U7 | ICM-42688-P | ICM-42688-P | TDK InvenSense | C1850418 | 1755 (01:37:11) | https://invensense.tdk.com/download-pdf/icm-42688-p-datasheet/ | APPROVED as-is; route: JLC assembly stock |
| U8 | MMC5983MA | MMC5983MA | MEMSIC | C404329 | 2 (01:37:12) | https://www.memsic.com/Public/Uploads/uploadfile/files/20220119/MMC5983MADatasheetRevA.pdf (Rev A) | APPROVED (A-08): DNP in default build STD; MAG build: JLC Global Sourcing or consignment |
| U9 | BMP388 | BMP388 | Bosch Sensortec | C779278 | 8792 (01:37:13) | https://www.bosch-sensortec.com/media/boschsensortec/downloads/datasheets/bst-bmp388-ds001.pdf (BST-BMP388-DS001-07 rev 1.7) | APPROVED: replaced by BMP390 C5124834 (D-14); route: JLC Global Sourcing or consignment (0 at JLC) (A-09) |
| U10 | TPS63061DSCR | TPS63061DSCR | Texas Instruments | C2876326 | 4449 (01:37:14) | https://www.ti.com/lit/ds/symlink/tps63061.pdf | SUPERSEDED by TPS630701RNMR C2876599 (D-02 amended; §3 W1-01) |
| U11 | CC2500RGPR | CC2500RGPR | Texas Instruments | C57494 | 9212 (01:37:15) | https://www.ti.com/lit/ds/symlink/cc2500.pdf | APPROVED as-is; route: JLC assembly stock |
| U12 | TS5A3160DBVR | TS5A3160DBVR | Texas Instruments | C185770 | 386 (01:37:16) | https://www.ti.com/lit/ds/symlink/ts5a3160.pdf | APPROVED as-is; route: JLC assembly stock; LOW-STOCK WATCH (<500) |
| U13 | TPS2051CDBVR | TPS2051CDBVR | Texas Instruments | C129581 | 24621 (01:37:18) | https://www.ti.com/lit/ds/symlink/tps2051c.pdf (SLVSAU6) | SUPERSEDED by TPS2553DBVR C55266 + R_ILIM (D-03; §3 W1-05/06) |
| Y1 | 8 MHz | X32258MOB4SI | YXC Crystal Oscillators | C2682775 | 381467 (01:37:19) | YXC spec X32258MOB4SI rev A0.0 2020-11-11 (LCSC copy C2682775) | APPROVED; C28/C29 15 pF kept (FIX-024); route: JLC assembly stock |
| Y2 | 26 MHz | X322526MQB4SI | YXC Crystal Oscillators | C70573 | 17897 (01:37:21) | YXC YSX321SL family sheet only (LCSC copy C70573); part spec UNKNOWN | APPROVED part; route: JLC assembly stock; CL from YXC still UNKNOWN (A-11) |

Low-stock watch (< 500 at JLC on 2026-12-08): SW1 64, J11-J14 191 (4 per board, so 47 boards), U12 386, L2 379,
GRM21BR61A226ME44L 431 (6 per board, so 71 boards). Build quantity is UNKNOWN; WP09 must re-check against the order quantity.

## 2. Alternates and changes, with equivalence tables

Numbers are from the named document; `UNKNOWN` where the document does not state it or the cached text could not be read
unambiguously (the verifier should read those cells from the PDF).

### A-01 D1, D6, D10: SMF9.0CA, name Littelfuse (approved D-10 2026-12-08)
r3: D6 **stays on this line** (WP03 final CR-WP03-01 r2 keeps D6 SMF9.0CA bidirectional, Littelfuse C1851351). The r2 note
moving D6 to SMBJ9.0A is withdrawn; see §3 W1-07.
| Parameter | As built: hongjiacheng SMF9.0CA, C19077504 (datasheet Rev 2.2) | Proposed: Littelfuse SMF9.0CA, C1851351 (SMF series, revised 05/15/20) |
|---|---|---|
| Type | bidirectional (CA) | bidirectional (CA) |
| VRWM | 9 V | 9.0 V |
| VBR min / max @ IT | 10 / 11.1 V | 10.00 / 11.10 V @ 1 mA |
| VC @ IPP (10/1000 µs) | UNKNOWN (table text misaligned) | 15.4 V @ 13.0 A |
| IR @ VRWM | 2.5 µA | 2.5 µA |
| PPPM | 200 W (10/1000 µs) | 200 W (10/1000 µs), 1000 W (8/20 µs) |
| Package / pinout | SOD-123FL, band = cathode | SOD-123FL |
| Temperature | UNKNOWN | TJ -65 to 150 °C |
| Capacitance | UNKNOWN | UNKNOWN (not specified) |
| JLC stock 2026-12-08 | 20 804 | 1 392 (3 per board) |
Why: FAB-NOTES cites a 15.4 V clamp for SMF9.0CA; that value is Littelfuse's. Naming it makes the clamp used by WP02/WP03
source-controlled. Second named source (MDD C123799, 14 561) not reviewed: no datasheet read.

### A-02 D2, D5, D8: B5819WS, name CJ (approved D-10 2026-12-08)
| Parameter | As built (generic "B5819WS", JLC picks C22624 CJ) | Proposed: Jiangsu Changjiang (CJ) B5819WS, C22624 |
|---|---|---|
| VR / V(BR) | 40 V | 40 V min @ IR 1 mA (CJ datasheet rev E, Mar 2015) |
| VF max | — | 0.6 V @ 1 A, 0.9 V @ 3 A (25 °C) |
| IR max @ 40 V | — | 1 mA (unit as read; verifier to confirm) |
| TJ max | — | 125 °C |
| Package | SOD-323 | SOD-323, bar = cathode |
| JLC stock | 513 957 | same code |
No physical change; the change is that the manufacturer is fixed. **Open (V1-04-07, WP02):** CJ gives VF max only at 1 A
and 3 A; at the 0.35 A REG3V3_IN load the drop has typical data only, so the < 0.50 V budget stays a WP02 item.
Diodes B5819WS-7-F (DS41326 family) is not in JLC's library (2026-12-08). PMEG2010ER,115 (C82288) is SOD-123W: footprint change, not proposed.

### A-03 D7: BZT52C10S, name Diodes (approved D-10 2026-12-08; WP02 owns the D7 clamp analysis)
| Parameter | As built: hongjiacheng BZT52C10S, C19077446 | Proposed: Diodes BZT52C10S-7-F, C260895 (DS30093 Rev 20-2) |
|---|---|---|
| VZ / IZT / ZZT | UNKNOWN (generic) | VZ 10 V nominal at IZT 5 mA; min/max per DS30093 table p.2 (cached text misaligned, not restated) |
| PD | 200 mW (BZTx copy) | 200 mW |
| Package | SOD-323 | SOD-323, AEC-Q101 |
| Temperature | UNKNOWN | -65 to +150 °C |
| JLC stock | 243 036 | 738 (1 per board) |

### A-04 D9: BAT54WS, name Diodes (approved D-10 2026-12-08)
| Parameter | As built: FUXINSEMI BAT54WS, C3040452 | Proposed: Diodes BAT54WS-7-F, C124205 (DS30098 Rev 14-2) |
|---|---|---|
| VRRM | 30 V | 30 V |
| IF(AV) | 200 mA | 200 mA |
| VF max | 400 mV @ 10 mA | 400 mV @ 10 mA, 1000 mV @ 100 mA |
| IR max | UNKNOWN | 2.0 µA @ 25 V |
| CT | UNKNOWN | 10 pF @ 1 V |
| Package | SOD-323 | SOD-323 |
| JLC stock | 47 911 (12-07) | 54 945 |

### A-05 D11: SD09-7 (keep MPN)
Diodes SD09 datasheet (Jan 2025): unidirectional, VRWM 9.0 V, VBR min 10.0 V @ 1 mA, VCL 14.5 V @ 1 A / 17 V @ 10 A /
18 V @ 20 A (8/20 µs), IRM 1 µA @ 9 V, CT 141 pF typ, SOD-323. Not in JLC's library (queries `SD09-7`, `SD09` all 53
results, `SD09.TCT`, 2026-12-08). The only stocked SD09 is SD09C-7 (bidirectional, 83): **rejected**, the RPM network
was simulated with the unidirectional part (FAB-NOTES, review/codex-I_rpm_debate.md). Source: JLC Global Sourcing or
consigned parts; distributor stock UNKNOWN (not read). No alternate proposed: any TVS change needs a WP08 re-run of the
235-case RPM sweep.

### A-06 D12: BZX38450-B3V0X (keep MPN); BZX384-B3V0,115 only after re-simulation
| Parameter | As built: Nexperia BZX38450-B3V0X | Candidate: Nexperia BZX384-B3V0,115, C550556 (BZX384 series Rev 4, 1 Jan 2023) |
|---|---|---|
| Grade | B (±2 %) | B (±2 %) |
| VZ test current | 50 µA nominal (review/codex-I: "Table 8 B-grade 50 µA") | 5 mA: B grade VZ 2.94-3.06 V; rdif max 600 Ω @ 1 mA, 95 Ω @ 5 mA; IR max 10 µA @ 1 V (Rev 4 characteristics table) |
| Low-current knee | Fig. 5 curve used in the SPICE sweep | not characterised at 50 µA: UNKNOWN |
| Ptot | UNKNOWN (datasheet fetch refused 2026-12-07) | 300 mW |
| Package | SOD-323 | SOD-323 |
| JLC | not in library | 14 891 |
**Not equivalent for this circuit**: the PA1 clamp was tuned on the 50 µA knee. Use only if WP08 re-runs the RPM sweep
with a BZX384 model and the 4.0 V FC-off limit and the open-drain VIH case still pass (CR-WP04-07).

### A-07 U3: AP63203WU-7 (keep)
0 at JLC on 2026-12-06, -07 and -08. AP63200WU-7 (adjustable, 12 in stock) needs a divider (schematic change) and
AP63205WU-7 is 5 V: both rejected. No pin-compatible fixed-3.3 V part was identified. Source: JLC Global Sourcing,
pre-order or consigned; lead time and distributor stock UNKNOWN. Datasheet DS41326 Rev 3-2.

### A-08 U8: MMC5983MA, fitted/DNP variant (FIX-035, approved D-10: default STD)
2 at JLC (2026-12-08). Proposal: two assembly variants built from one schematic.
| Variant | U8 | C33 (MAG_CAP) | U8 local 1 µF/100 nF | Use |
|---|---|---|---|---|
| FC01-D-STD (default) | DNP | DNP | fitted (on +3V3) | external GPS/compass |
| FC01-D-MAG | fitted, Global Sourcing/consigned | fitted | fitted | on-board compass |
MMC5603NJ (13 267 in stock) is WLP-4, a land and firmware change: not proposed. Firmware must boot without U8 (WP07 check).

### A-09 U9: BMP388 to BMP390 (D-14 decided)
| Parameter | BMP388 (BST-BMP388-DS001-07, rev 1.7, Nov 2020) | BMP390 (BST-BMP390-DS002-07, rev 1.7, Mar 2021) |
|---|---|---|
| Package / land | LGA-10 2.0 x 2.0 mm | LGA-10 2.0 x 2.0 x 0.75 mm, same land (gen_revc.py footprint is already `BMP390_LGA-10_2x2mm`) |
| VDD / VDDIO | per DS001 | 1.65-3.6 V / 1.2-3.6 V (Bosch product page, 2026-12-08) |
| Absolute accuracy | per DS001 | ±0.50 hPa typ (300-1100 hPa, 0-65 °C) |
| Relative accuracy | per DS001 | ±0.03 hPa typ (700-1100 hPa, 25-40 °C) |
| Chip ID | 0x50 | 0x60 (FAB-NOTES; WP07 to confirm from DS002 register map) |
| Lifecycle | EOL (Bosch statement cited by VR-20261207-001 V1-14-T05) | current product on Bosch page; no lifecycle date stated |
| JLC stock 2026-12-08 | 8 792 | **0** (C5124834 and C9900016584) |
Firmware: Rotorflight 4.6 accepts only 0x50 (FAB-NOTES); WP07 must qualify BMP390 (CR-WP04-05). **Sourcing risk:**
BMP390 has no JLC stock: Global Sourcing or consigned, distributor stock UNKNOWN.

### A-10 U6: W25Q128JVSIQ (FIX-025)
Winbond product page (read 2026-12-08): Industrial Status **N** (Not Recommended for New Design), Longevity **Y**
("Winbond committed longevity support and, this part is listed in WPLP"), longevity start 2017/04, SOP-8 208 mil,
-40 to 85 °C. W25Q128JVSIM: also N, longevity Y. W25Q128RVSIQ: "This part no. is not available" on Winbond's site.
Proposal: keep W25Q128JVSIQ under Winbond's longevity programme, re-check status at each release, trigger last-time-buy
on an EOL notice. Second-source candidate (not approved, needs WP07 JEDEC-ID/driver check and datasheet comparison):
GigaDevice GD25Q128ESIGR, C2928891, 50 397 at JLC (2026-12-08 01:47 UTC, ad-hoc query recorded in FIX-025).

### A-11 Y2 load capacitors C49, C50: 27 pF to 22 pF (FIX-024, approved conditional on YXC CL)
See `records/WP04/FIX-024.md`. 22 pF: GRM1555C1H220JA01D, C76960, 223 190 in stock, C0G, 50 V, same 0402 land.

### A-12 C33 MMC5983 CAP (FIX-022, open)
MEMSIC MMC5983MA Rev A p.10: "minimum 10 uF low ESR" on CAP; VDD and CAP are shorted inside the device (p.10), so the
capacitor sees +3V3 (VDD max 3.6 V, p.2). Candidate GRM21BR61A476ME15L (47 µF ±20 %, X5R ±15 %, 10 V, 0805, C124129,
96 680). The required DC-bias retention at 3.6 V is ≥ 10 / (47 x 0.8 x 0.85) = 31.3 %. The part-specific DC-bias value
is UNKNOWN (not in Murata's reference sheet GRM21BR61A476ME15-01A). See FIX-022.

## 3. Wave-1 additions for D-02 / D-03 / D-04 (APPROVED-PENDING-OWNER-CONFIRMATION)
Stock: `rev-c/review/jlc-stock-2026-12-08b.csv` (JLC public search, 2026-12-08 02:46-02:48 UTC; per-row query, HTTP/API
code and SHA-256). Requirements come from WP02 `records/WP02/CR-WP02-01_r2_WP05_U10_U13_Q1_D7.md` and WP03
`records/WP03/CR-WP03-01_WP05_servo_bulk_tvs.md` / `FIX-002_analysis_r1.md` §2-3; WP04 selects the MPN and does not
change their design values. W1-08 has the owner-approved r5 disposition.

| ID | Ref (owner CR) | MPN, maker | JLC code | Stock (UTC) | Datasheet | Key data cited | Route |
|---|---|---|---|---|---|---|---|
| W1-01 | U10 (CR-WP02-01 r2) | TPS630701RNMR, Texas Instruments | C2876599 | 2 501 (02:48:00) | TI SLVSC58B, https://www.ti.com/lit/ds/symlink/tps63070.pdf (LCSC copy is Chinese ZHCSFB9B, Mar 2019) | fixed 5 V member of TPS63070; VIN 2-16 V, 3.6 A switch limit typ (TI product page, 2026-12-08); RNM0015A VQFN-HR 2.5 x 3 mm | JLC assembly stock. Small-reel twin TPS630701RNMT C181473 (130) |
| W1-02 | L1 (CR-WP02-01 r2) | XFL4020-102MEC, Coilcraft (keep) | C5355380 | 5 607 (02:47:14) | Coilcraft XFL4020 page (403 to automated fetch); WP02 cites SLVSC58B Table 5: 5.4 A / 10.8 mΩ | as built | JLC assembly stock |
| W1-02a | L1 conditional (only if WP08 RHPZ check fails, per CR-WP02-01 r2) | XFL4020-152MEC, Coilcraft | C3033018 | 29 808 (02:48:01) | Coilcraft XFL4020 (values UNKNOWN here; listed in SLVSC58B Table 5 per WP02) | 1.5 µH, same 4 x 4 mm land | JLC assembly stock |
| W1-03 | C5, C6, new C_IN3; new C_OUT4 (CR-WP02-01 r2) | GRM21BR61E226ME44L, Murata (already approved) | C86816 | 50 854 (01:36:27, 12-08 snapshot) | Murata (LCSC copy) | 22 µF 25 V X5R 0805 | JLC assembly stock |
| W1-04 | new C_INHF at U10 VIN (CR-WP02-01 r2) | GRM155R71H103KA88D, Murata (already approved, 10 nF 50 V) | C77019 | 549 478 (01:36:26) | Murata (LCSC copy) | 0402 | JLC assembly stock |
| W1-05 | U13 (CR-WP02-01 r2) | TPS2553DBVR, Texas Instruments | C55266 | **5 133** (02:48:03; was 29 460 at 01:37) | TI SLVS841 (cached rev E, Feb 2012; WP02 cites rev G) https://www.ti.com/lit/ds/symlink/tps2553.pdf | VIN 2.5-6.5 V, EN active high, constant-current, RILIM 15-232 kΩ, 1.5 A max continuous, SOT-23-6, -40 to 85 °C | JLC assembly stock; stock fell 82 % in 71 min: re-check before order |
| W1-06 | new R_ILIM 56.2 kΩ 1 % (CR-WP02-01 r2) | **AC0402FR-0756K2L, Yageo** (replaces WP02's RC0402FR-0756K2L) | C227142 | 6 156 (02:48:04) | Yageo AC series product specification V.11, 17 Nov 2023 (LCSC copy) | 0402, 1/16 W, ±1 %, AEC-Q200; TCR ±100 ppm/°C for 10 Ω-10 MΩ (spec table; verifier to confirm row) | JLC assembly stock |
| — | (rejected) | RC0402FR-0756K2L, Yageo | C183355 | **5** (02:48:05) | — | same value/tolerance | not orderable in volume |
| W1-06a | R_ILIM alternate | 0402WGF5622TCE, UNI-ROYAL | C54968 | 134 982 (02:48:04) | UNI-ROYAL (not reviewed) | 56.2 kΩ 1 % 0402 | approved alternate only after datasheet check of TCR |
| W1-06b | U10 fallback FB divider (only if TPS630701 unobtainable; CR-WP02-01 r2) | RC0402FR-07680KL / RC0402FR-07130KL, Yageo | C163456 / C93946 | 472 033 / 1 680 309 (11:12:16, ad-hoc) | Yageo RC series (LCSC copy) | 680 k / 130 k 1 % | JLC assembly stock; with TPS63070RNMR C109322 (23 187 at 01:37) |
| W1-07 (**WITHDRAWN r3**: WP03 keeps D6 SMF9.0CA; listed as data only, not for BOM) | D6 re-rate option (CR-WP03-01 r1) | SMBJ9.0A, Littelfuse (unidirectional) | C151271 | 3 001 (02:48:06) | Littelfuse SMBJ series, revised JC.07/04/25 v4 (LCSC copy) | VR 9.0 V; VBR 10.00-11.10 V @ 1 mA; VC 15.4 V @ IPP 39.0 A; IR 10 µA @ VR; TC 0.069 %/°C; PPPM 600 W (10/1000 µs); DO-214AA (SMB) | JLC assembly stock |
| W1-07a (**WITHDRAWN r3**) | D6 option (smaller SMA land) | SMAJ9.0A, Littelfuse | C151248 | 6 451 (02:48:06) | Littelfuse SMAJ series, revised 11/20/15 (LCSC copy) | PPPM 400 W (10/1000 µs); VR 9.0 V; VBR/VC/IPP row misaligned in text: read from PDF | JLC assembly stock |
| W1-08 (r5, D-04/D-10; CR-WP03-06) | **C63/C64** at J17 (spots A/B per WP03), one per spot, fitted in all variants | **CL31A226KAHNNNE, Samsung Electro-Mechanics** | **C12891** | **2,961,089** (2026-12-10 13:38:01 UTC, [snapshot](../review/jlc-stock-2026-12-10.csv)) | [Samsung reference sheet](https://static6.arrow.com/aropdfconversion/6afd5e987fcf71b73ec7f5dc08fb2f4945244454/specsheetcl31a226kahnnn20250210.pdf#page=1), issued 2024-05-09, p. 1 §§A–B | 22 µF ±10%, 25 V, X5R, 1206 each; `Capacitor_SMD:C_1206_3216Metric` per CR-WP03-06 | JLC Basic assembly stock |
| W1-08a (**superseded**, historical data) | J17 polymer option | 25SVPF47M, Panasonic | C136280 | 2 455 (02:48:08) | Panasonic SVPF series sheet, 01 Nov 2015 (LCSC copy) | 25 V, 47 µF ±20 %, ESR ≤ 30 mΩ, ripple 2 800 mA rms, ⌀6.3 x 5.9 mm | Historical candidate |

W1-08 follows the owner's 2026-12-10 D-10 amendment for C63/C64. See A3-05 for the application limits
and the historical polymer search.

Superseded wave-0 candidates (no longer proposed): TPS63070RNMR/RNMT as U10 (kept only as the fallback in W1-06b),
TPS2552DBVR, AP22653W6-7 (latch-off), TPS22945DCKR (100 mA minimum limit), TPS2551DBVR (0 stock), TPS25200DBVR (not listed).

### Q1 AO3401A as fitted (data for WP02, CR-WP02-01 r2 §3)
| Parameter | AOS AO3401A (WP02's basis) | UMW AO3401A, C347476 (fitted by JLC code) |
|---|---|---|
| RDS(on) @ VGS -2.5 V | 85 mΩ max (as cited by WP02) | 120 mΩ (UTD/UMW datasheet Nov 2024 p.1; max/typ column not unambiguous in text: verifier to read) |
| RθJA | 125 °C/W (as cited by WP02) | 90 °C/W (t ≤ 10 s); steady-state row 125 °C/W; RθJC 60 °C/W (same table, column alignment to be confirmed) |
| TJ max | 150 °C | 150 °C, -55 to 150 °C |
| JLC | AOS AO3401A **C15127**, 849 551 (11:12:15 ad-hoc), basic library | 1 173 891 |
The UMW part is worse on RDS(on) at -2.5 V. Q1 stays "AO3401A" and **WP04 names AOS (C15127, CR-WP04-02_r2, jlc_lcsc.json)** so that
WP02's 85 mΩ screen applies. That is a source change inside the approved MPN; no WP02 re-run needed unless WP02 disagrees.

## 3b. Wave-1 addenda (r3): added in wave 1, pending owner confirmation of addenda
Coordinator routing 2026-12-08 of WP02 `records/WP02/CR-WP02-01_r2_WP05_U10_U13_Q1_D7.md` and WP03
`records/WP03/CR-WP03-05_WP04_servo_bulk_part.md` / `CR-WP03-01_r2*`. Within D-10's approved-list scope. These entries were
**added in wave 1, pending owner confirmation of addenda** in r3. The owner-approved r5 disposition is in row A3-05. Historical stock: `rev-c/review/jlc-stock-2026-12-08c.csv`
(JLC public parts search by LCSC code, 2026-12-08 11:19:41-11:19:51 UTC, per-row HTTP/API code and SHA-256; file SHA-256
95bfdc76ec170944cff3ce1a79c36fcbb545814a02548ce257face16d43ff80d). Datasheet copies are in `records/WP04/_cache/` (not in repo).

| ID | Ref (owner CR) | MPN, maker | JLC code | Stock (UTC 11:19) | Datasheet cited | Key data | Status |
|---|---|---|---|---|---|---|---|
| A3-01 | U10 (CR-WP02-01 r2) | TPS630701RNMR, TI | C2876599 | 2 496 | TI SLVSC58B https://www.ti.com/lit/ds/symlink/tps63070.pdf | fixed 5 V; VIN 2-16 V; RNM0015A 2.5 x 3 mm (as W1-01) | added in wave 1, pending owner confirmation of addenda |
| A3-02 | U10 fallback, only if A3-01 unobtainable (CR-WP02-01 r2) | TPS63070RNMR, TI | C109322 | 23 095 | TI SLVSC58B (same sheet; adjustable member) | same package/pinout family as TPS630701; output set by FB divider A3-03 | added in wave 1, pending owner confirmation of addenda |
| A3-03 | U10 fallback FB divider (CR-WP02-01 r2) | RC0402FR-07680KL (680 kΩ) / RC0402FR-07130KL (130 kΩ), Yageo | C163456 / C93946 | 472 033 / 1 680 289 | Yageo RC_L series product specification (LCSC copy) | 0402, ±1 %; divider value is WP02's, not re-derived by WP04 | added in wave 1, pending owner confirmation of addenda |
| A3-04 | U13 R_ILIM 56.2 kΩ (CR-WP02-01 r2) | RC0402FR-0756K2L, Yageo (WP02's named part) | C183355 | **5** | Yageo RC_L series (LCSC copy) | 56.2 kΩ ±1 % 0402 | listed as named; **not orderable in volume (5 pcs)**. Orderable equivalent **AC0402FR-0756K2L C227142, 6 136** (Yageo AC series V.11, 17 Nov 2023; same value/tolerance/size, AEC-Q200; W1-06). WP04 recommends the AC part for the BOM |
| A3-04a | U13 EN series resistor 10 kΩ (CR-WP02-01 r2) | RC0402FR-0710KL, Yageo | C60490 | 6 088 650 | Yageo RC_L series (LCSC copy) | 10 kΩ ±1 % 0402 | added in wave 1, pending owner confirmation of addenda |
| A3-04b | U13 (CR-WP02-01 r2) | TPS2553DBVR, TI | C55266 | 29 186 (was 29 460 at 01:37, 5 133 at 02:48) | TI SLVS841 | as W1-05 | added in wave 1, pending owner confirmation of addenda; stock is volatile: re-read before order |
| A3-05 (r5) | J17 MLCC bank, C63/C64 (CR-WP03-06) | **CL31A226KAHNNNE, Samsung Electro-Mechanics** | **C12891** | **2,961,089** (2026-12-10 13:38:01 UTC, [snapshot](../review/jlc-stock-2026-12-10.csv)) | [Samsung reference sheet](https://static6.arrow.com/aropdfconversion/6afd5e987fcf71b73ec7f5dc08fb2f4945244454/specsheetcl31a226kahnnn20250210.pdf#page=1), issued 2024-05-09, p. 1 §§A–B | W1-08. 22 µF ±10%, 25 V, X5R, 1206 each. | **Approved** by owner, D-10 option A, 2026-12-10, fitted in all variants. |
| A3-06 | installer-supplied servo bulk cap (CR-WP03-05, not on the PCB BOM) | EEUFR1C102, Panasonic FR | C407878 | 160 | Panasonic FR series sheet dated 07 Mar 2016 (LCSC copy `_cache/FR.pdf`, SHA-256 17fb01f5…abc60) | 16 V, 1000 µF ±20 %, ⌀10 x 16 mm; ripple 1 790 mA rms (100 kHz, 105 °C); impedance 0.028 Ω max (100 kHz, 20 °C; the sheet gives impedance, which bounds ESR from above); endurance 8 000 h at 105 °C. **Confirms WP03's 1.79 A / 28 mΩ** | confirmed (data); added in wave 1, pending owner confirmation of addenda |
| A3-06a | installer cap alternate | EEUFR1E102L, Panasonic FR | C407889 | 906 | same sheet | 25 V, 1000 µF, ⌀10 x 25 mm (JLC listing); ripple 2 470 mA rms, impedance 0.018 Ω (100 kHz). Meets ≥ 1000 µF, ≥ 16 V, ≤ 30 mΩ, ≥ 1.8 A. Text rows for EEUFR1E102 / -1E102L are interleaved in the extracted text: verifier to read the row in the PDF | added in wave 1, pending owner confirmation of addenda |
| — | (rejected as installer alternate) | EEUFR1C102L, Panasonic FR | C178696 | 2 995 | same sheet | 16 V 1000 µF ⌀8 x 20 mm; ripple 1 560 mA (< 1.8 A), impedance 0.030 Ω | rejected: ripple below CR-WP03-05 alternate limit |

### A3-05 J17 MLCC bank (r5)

The owner’s 2026-12-10 D-04/D-10 decisions govern this application. The board bank adds C63/C64 on
SERVO_V–GND at J17 under WP03's CR-WP03-06. The 1000 µF installer capacitor remains mandatory under D-04
and is tracked separately at A3-06. Effective capacitance and stress on the populated board are **UNKNOWN**
at worst case. WP08 must rerun ENG-04 on the corrected design. Bench qualification follows the program's physical test gates.

#### Historical polymer search (superseded by r5)

D-04/D-10 retire the 25SVPF100M (C136279) C_SB disposition and its earlier sourcing options. The data below
document the prior search.
CR-WP03-05 requirement: 220 µF nominal (≥ 100 µF only for the CP_Elec_5x5.8 fallback), ≥ 25 V, ESR ≤ 30 mΩ (100 kHz,
20 °C), ripple ≥ 1.5 A rms (100 kHz, 105 °C), ⌀6.3 x ≤ 5.8 mm (Capacitor_SMD:CP_Elec_6.3x5.8), ≥ 105 °C rated, -40 °C operation.

| Candidate | JLC code, stock 11:19 UTC | Source | C / V | ESR / ripple | Size | Result |
|---|---|---|---|---|---|---|
| **Nichicon FP-025ME220M-SSR** (coordinator lead) | C2162839, **28** | Nichicon CAT.8100K, RSS/RSA/RSB series (`_cache/NICHICON_FP.pdf`); FP-025ME220M-SSR = RSS1E220MCN1GS | **22 µF** / 25 V (EIA code "220" = 22 x 10^0 µF), -55 to 105 °C | 25 V row misaligned in text: UNKNOWN | ⌀6.3 x 5.7 mm | **REJECTED**: 22 µF, not 220 µF (10x short); 28 pcs |
| Panasonic 25SVPF47M | C136280, 2 436 | Panasonic SVPF sheet 01 Nov 2015 | 47 µF / 25 V | ≤ 30 mΩ / 2 800 mA | ⌀6.3 x 5.9 mm | fails C (47 < 220) and height (+0.1 mm); closest reviewed |
| Panasonic 25SVPF56M | C178368, **97** | same sheet (row not re-read: UNKNOWN) | 56 µF / 25 V | UNKNOWN | ⌀6.3 x 5.9 mm | fails C, height, stock |
| Lelon OVZ101M1ETR-0606 | C164071, 8 823 | Lelon approval sheet v1, 26 Apr 2017 (`_cache/LELON_OVZ.pdf`) | 100 µF / 25 V, -55 to +105 °C | **ESR 40 mΩ** / 2 200 mA (100 kHz, 105 °C) | ⌀6.3 x 5.9 mm | fails C, ESR, height |
| DMBJ JBLM2101M025C058RTM | C19270705, 1 823 | datasheet link returned a non-PDF page: not reviewed | 100 µF / 25 V (JLC listing only) | UNKNOWN | ⌀6.3 x 5.8 mm (listing) | fails C; ESR UNKNOWN |
| Honor Elec RYM225V100UF6.3*5.8 | C55388446, 809 | no datasheet listed | 100 µF / 25 V (listing only) | UNKNOWN | ⌀6.3 x 5.8 mm (listing) | fails C; ESR UNKNOWN |
| Panasonic 25SVPF100M | C136279, 800 | Panasonic SVPF sheet 01 Nov 2015 | 100 µF / 25 V | ≤ 24 mΩ / 3 200 mA | ⌀8 x 6.9 mm | fails C and footprint (needs 8 mm land) |
| jieerrui MA25V220M6X8 | C46550464 (208 045 at 11:16, earlier reading) | no datasheet | 220 µF / 25 V (listing) | UNKNOWN | ⌀6.3 x 7.7 mm | fails height; unreviewed |

Finding: JLC searches "220uF 25V polymer" and "100uF 25V polymer SMD" (11:16-11:17 UTC) returned **no 220 µF / ≥ 25 V part
in ⌀6.3 x ≤ 5.8 mm**. WP04 did not search other distributors (UNKNOWN whether one exists). Before the r4 ruling, the polymer options were:
1. WP03 relaxes to the ≥ 100 µF / 6.3 x 5.8 land and accepts a reviewed 100 µF part; no reviewed 100 µF part in that height
   meets ESR ≤ 30 mΩ (Lelon 40 mΩ; DMBJ/Honor data missing). A human would need the DMBJ datasheet (LCSC C19270705).
2. WP06 confirms room for an ⌀8 mm can (height ≥ 6.9 mm) and WP03 changes the land; then 25SVPF100M C136279 (100 µF,
   24 mΩ, 3.2 A) is the reviewed candidate; 220 µF nominal is still not met.
3. Owner approves a consignment/other-distributor search for a 220 µF/25 V low-ESR polymer in ⌀6.3 x 5.8 (WP04 has
   no evidence such a part exists).
WP04 recommendation: option 2 if WP06 reports the space, else WP03 re-states the requirement. **r4: owner chose option 2
(25SVPF100M on an 8 mm pad, records/STATUS.md wave-1 exit); WP06 to confirm space.**

## 4. Lifecycle summary
| Part | Status found | Source (read 2026-12-08 unless stated) |
|---|---|---|
| U9 BMP388 | EOL | Bosch community statement cited in VR-20261207-001 V1-14-T05 |
| U6 W25Q128JVSIQ | N (NRND), longevity Y since 2017/04 | Winbond product page |
| U8 MMC5983MA | listed, no lifecycle state shown | MEMSIC magnetometer page |
| U10 candidate TPS63070 | Active | TI product page |
| D7 BZT52C10S-7-F, D9 BAT54WS-7-F | **Active**: Diodes PCN-2780 Rev 1 (26 Jan 2026, implementation 26 Jul 2026) ends only the `-7-F-79` variants and names BZT52C10S-7-F and BAT54WS-7-F as their recommended replacements (Table 2) | https://www.diodes.com/assets/PCN-Files/Diodes_PCN_2780_EOL.pdf (read 2026-12-08) |
| U10 TPS630701 | TPS63070 family Active | TI product page |
| Other lines | not checked: UNKNOWN | — |
