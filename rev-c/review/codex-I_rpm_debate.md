> **Historical — superseded at 35d6a54a03b19836329c42958164a5c9b76cc564.** See the pinned Rev C validation run for current evidence.

# RPM input: debate round 2 (2026-12-06)

Codex (Task H, `codex-H_rpm_baro.md`) proposed the PA1 RPM stage. Claude disputed four points, and Codex answered with an
ngspice 46 sweep: 28 candidates/controls, 235 cases, in `sim-rpm/debate.csv` (runner: `sim-rpm/calc_debate.py`, `calc_rpm.py`).
Zener curves come from Nexperia BZX38450 Fig. 5 (rev. 3 p. 6), aligned to the Table 8 B-grade 50 µA nominal. Codex hit
its usage limit before writing its report, so Claude graded the CSV. Pass criteria: PA1 ≤ 4.0 V with VDD = 0 (DS12110
Table 11 FT), VIH 2.31 V / VIL 0.99 V with the open-drain sink, and part ratings.

| Claude's point | Verdict from the sweep |
|---|---|
| 1. The open-drain failure is the 3.0 V Zener conducting near VIH | **Wrong.** With Zener conduction removed, open-drain 25 % at the sensitivity corner still fails (2.170 V peak). It passes only with both Zener and pad capacitance removed: the 30–50 k internal pull-up cannot charge the diode capacitance in 25 µs |
| 2. B3V6 is safe because PA1 is FT | **Wrong for FC-off.** As routed with B3V6, 8.4 V on the pad with the FC off and cold gives 4.52 V at PA1, over the 4.0 V limit at VDD = 0. B3V0 keeps it below |
| 3. Reuse SMF9.0CA at the pad | **Wrong.** Its capacitance pushes open drain to fail at 50 % duty too (C1/C2 fail 15 of 22 cases) |
| 4. Add an external 10 k pull-up | **Wrong** (expected): the low level becomes 1.65–1.97 V, above VIL |

Summary per candidate (22 standard cases):

| Candidate | D11 / R / D12 / C | Fails |
|---|---|---|
| H-orig | SD09 / 8.2 k / B3V0 / 100 p | 6: FC-off cold 8.4 V = 4.008 V; stacked ESD 4.235 V; open drain 25 % |
| **H-alt (chosen)** | **SD09 / 10 k / B3V0 / 220 p** | **5: see limits below; no DC case over 4.0 V** |
| C1 / C2 | SMF9.0CA / 10 k / B3V3 or B3V6 / 100 p | 15 |
| C3 | C2 + 10 k pull-up | 16 (logic low) |

H-alt remaining fails (accepted as limits, in FAB-NOTES):
- Open drain at the sensitivity corner needs ≥ 40 µs released-high (≤ 6.25 kHz at 25 % high). Push-pull 3.3/5 V passes at 10 kHz.
- 8.4 V fault while powered: PA1 at 3.77 V (3.94 V cold), above VDD + 0.3 V with the pull-up on (≈ 10 µA back into VDD,
  under the FT 4.0 V-over-VDD rating). Fault-only condition.
- +4 kV ESD powered: 3.886 V peak. Stacked worst case (cold Zener + 5 V prebias + FC off + 4 kV): 4.131 V transient,
  0.13 V over the DC limit. Board-level IEC contact test at bring-up.
- C-grade Zener (BZX38450-C3V0) adds the FC-off cold 8.4 V case at 4.028 V: fit the ±2 % B grade.
