# FC-01 Rev D corrective simulations: summary (WP08, wave 4)

Fixer: Claude subagent (wave 4). Candidate: rev-d 0b1b785. The runs used the WP05 r2 Rev D netlist
(sha256 531b5cbf...b2184) and copper extracted from the b2ed7c3 board. The copper extraction was then repeated on the 0b1b785
board (sha256 c20c5f3a...31b3, poured zones refilled). It gave identical pair resistances, because the extraction counts tracks
and vias only. Board final per WP00 (D-16 option B, C12 not re-routed).

**SIMULATION ONLY. THIS IS NOT PHYSICAL EVIDENCE (GOV-008).** "PASS" means the case conforms to the proposed criterion.
The D-12 limits are not final. Nothing here closes a defect. The bench tests listed below (WP10) are the evidence.

Reproduce from the commit alone (FIX-R08):

    pwsh -NoProfile -File rev-c/sim/run_repro.ps1 -Case revd -Jobs 8

The command writes rev-c/sim/out_repro/revd/ (RESULTS_revd.md, results_revd.json, checks_{power,heli,inrush}.csv,
out/dccheck.json, decks/*.cir). The tables at the end of this file are a copy of the generated RESULTS_revd.md from that run.

## Key results against the criteria

### ENG-01 (U10 input in range at minimum battery, including cold start and steps), CR-WP02-03 r2 P1-P3

- **P1 cold start at 3.3 V / 3.2 V EMF: does NOT conform.** Only 1 of 288 cases passes all checks
  (P1_cold_3.3V_60m_typ_MAX_iss1.0_boot_eta0.90). The cause is the TPS630701 soft-start input-current limit. It is typ 1 A
  until PG (SLVSC58B section 8.4.4). At VIN of about 3.0 V and eta 0.80, that allows about 2.4 W out, while the FC +5V load is
  about 3.4 W. +5V stalls near 3.4-3.9 V, PG (4.8 V) is never reached, and +3V3 dips or chatters on U3 UVLO.
  - PG is reached in 31 of 288 cases. All of them use the boot-sequenced load (MCU loads at 5 % until +3V3 >= 3.0 V). 29 use
    the iss 1.2 A corner and 2 use iss 1.0 A with eta 0.90. **None of the "full load from t = 0" cases reaches PG.**
  - Cases with a smaller iss keep U10 VIN >= 3.0 V but then never reach PG. Cases with a larger iss reach PG but pull VIN below
    3.0 V before VOUT reaches 3.0 V (worst 2.853 V). In 228 of 288 cases U10 VIN < 3.0 V before VOUT >= 3.0 V.
  - Worst values: +5V min 3.392 V in the 10-15 ms window; +3V3 min after first reaching 3.0 V = 2.036 V (an NRST dip).
  - The result depends on the start-up input-current curve (SLVSC58B Fig. 46, not readable from the cached text) and on
    efficiency (Figs. 38-40). Both are UNKNOWN here. This is the main open item for WP02 and the WP10 bench.
- **P2 slow ramp 3.6 -> 1.8 V: 7 of 18 cases conform.** They are the TYP-Q1 cases and the typ-load MAX cases. The battery
  EMF at which +5V < 4.5 V is 2.389-2.698 V in those cases, and up to 3.005 V in the worst case (100 mOhm, 105C load, Q1 HOT).
  In the HOT and some MAX cases U10 stops before the EMF reaches 2.7 V. D-02 "running at about 2.7 V" is met only with Q1
  typical or near-typical.
- **P3 step (ports toggling) at 2.7 / 3.3 V EMF: 14 of 24 cases conform.** All 3.3 V cases with a MAX or HOT Q1 pass. Most 2.7 V
  cases fail. Worst: U10 VIN min 1.926 V (2.7 V, 60 mOhm, typ, HOT), and +3V3 collapses in 9 cases.

### ENG-02 (port short does not reset the MCU), CR-WP02-03 r2 P4 / CR-WP02-05: TPS2553 with R_ILIM 56.2k

- IOS corners 417/468/526 mA. The model limits the port current to 0.416-0.524 A.
- **3.3 V EMF: conforms in all corners except 100 mOhm + 105C load + HOT** (U10 then stays in input limit, fraction 1.0).
  Example: 3.3 V, 60 mOhm, typ load, Q1 MAX, IOS max gives U10 VIN min 2.896 V, +5V 4.986 V, Q1 0.35 W, battery peak 1.96 A.
- **2.7 V EMF: does not conform in most corners.** Worst U10 VIN 1.876 V. +3V3 is lost in 35 of 76 cases, all at 2.7 V or at
  the 3.3 V / 100 mOhm / 105C / HOT corner. Overall 37 of 76 P4 cases pass all checks.
- TPS2051C baseline (P5, IOS 0.65-1.05 A): 0 of 6 pass. At 3.3 V the U10 input stays in limit and +5V drops to 3.76 V at IOS max.
  So the TPS2553 change improves the result, but it does not by itself meet ENG-02 at the 2.7 V running point.
- Not modelled: the tIOS 2 us short-circuit response (SLVS841G) and thermal cycling. Bound before the limit acts:
  dV(+5V) = Ipk * tIOS / C(+5V). Ipk is UNKNOWN in the data used here.

### ENG-03 (J2 contacts <= JST SH 1.00 A RMS), CR-WP03-03 r3 (2S, 76 % / 68 % profiles)

- H0 (archived J2.1 + J2.2): J2.1 1.067 A punch / 1.191 A bailout, J2.2 1.010 / 1.039 A. **FAIL.**
- H1 (J2.2 not connected, FC ground through J3.2, J2.1 still carries VBAT_IN): J2.1 1.002-1.014 A punch and 1.126-1.135 A
  bailout. **FAIL.** In H1 with the 25 cm lead, M1 low level 0.406 V (> 0.4 V) and U1.37 minimum -0.311 V (< -0.30 V) also fail.
- **H2 (D-05: J2.1/J2.2 not connected, 1S through J3 only): no current through J2. Conforms.** In H2 the J3 leads carry
  J3.1 0.90-1.21 A and J3.2 2.21-3.65 A RMS (punch / bailout / flight). The J3 lead and contact ratings are UNKNOWN (not cited in
  the records), so these values are information only. Signals (M1/M8 >= 2.4 V high, <= 0.4 V low), U1.37 (-0.30 to +4.00 V),
  +5V and +3V3 all conform in H2_76 and H2_68. (H2_68 fails ENG-04 on the SERVO_V minimum, 3.884 V: the same low-pack BEC
  dropout as below.)

### ENG-04 (SERVO_V within 4.8-8.4 V without relying on an undocumented installer part), CR-WP03-06 / D-04

The bank is C15/C16/C63/C64 CL31A226 with the DC-bias charge model (CR-WP03-06 curve). The MLCC corners are hi / typ / lo
(k 1.10 / 1.0 / 0.727). The C63/C64 loop uses the WP06 HANDOFF_r2 copper plus 1.5 to 5 nH. The installer EEUFR1C102 corners are
nom 1000 uF/28 mOhm, min 800 uF, aged 600 uF/84 mOhm, max 1200 uF. The topology is H1 with a 15 cm lead.

- **Installer cap fitted (2S flight profile):** J17 5.387-8.234 V across nom/min/aged. The worst maximum is 8.234 V (lo bank,
  aged cap). Servo terminal S2 5.245-8.279 V. **Conforms.** D6 does not conduct. Installer ripple 0.80-0.91 A RMS (rating
  1.79 A). Light-servo profile: 5.740-6.481 V.
- **Installer cap missing, light-servo profile:** J17 maximum 8.177 V (typ bank) and 8.336 V (lo bank), so these conform.
  With the bank uncredited (C63/C64 absent, C15/C16 lo) the maximum is 8.581 V, so that case does NOT conform.
- **Installer cap missing, full 2S flight profile:** **Does NOT conform.** At the punch start, 17.14-17.24 ms, J17 rises above 8.4 V. It reaches 12.85-12.87 V (typ / lo bank) or 13.58-13.69 V (uncredited bank), D6 conducts 2.16-3.38 A, and the solver then aborts ("Timestep too small") at 17.39-17.49 ms (23.67 ms for the uncredited bank). These values are lower bounds from missing_partial.py, and they cover the normal-pack and low-pack profiles. Servo regeneration has only the MLCC bank to charge. This matches the archived Rev C result (FIX-002: 13.6 V without the installer cap), so C63/C64 alone do not meet ENG-04 with the full profile. The installer capacitor (D-04, mandatory) remains necessary in this model.
- **Low-pack profile (flight_2s_low, wide-input BEC, and H2_68):** J17 minimum 3.856-3.884 V in every bank and installer corner
  (S2 3.714-3.740 V). **FAIL.** The BEC drops out on the low pack. This is a source limitation that the bank does not
  change.
- Plug-in (inrush, BEC 10 A limit or stiff 30 mOhm source, 0.65 x 13 mOhm wire): J17 peak equals the source voltage. There is no
  overshoot at 6.0, 8.4 or 9.0 V. The 9.0 V source exceeds the 8.4 V guard only because the source itself is 9.0 V. Peak
  plug-in current is 31 A (BEC) and 90-134 A (stiff). Source and connector ratings for that current are UNKNOWN.

### Other checks

- P6 2S hot-plug at 8.4 V (0.3 uH/25 mOhm and 1 uH/50 mOhm leads, Q1 CGD55/TYP): U10 VIN peak 8.930 V (recommended max 16 V,
  absolute max 20 V), Q1 VGS min -8.424 V (limit +-12 V), |VDS| max 1.484 V, +5V peak 5.426 V (limit 5.5 V). Conforms.
- P7 2S servo-from-same-pack (NOT SUPPORTED installation): U10 VIN min 6.386 V, rails in limit.
- P3b 1S servo-from-same-pack at 3.0 / 3.3 V (NOT SUPPORTED, CR-WP02-04 r2): rails held. Servo minimum 2.356 / 2.681 V.
- AO3401A model check against UMW (Nov 2024) and CR-WP02-05 (+-5 %), from out/dccheck.json:
  - TYP: 32.9 / 46.8 / 75.2 mOhm at VGS -10 / -4.5 / -2.5 V.
  - MAX: 44.3 / 66.4 / 124.7 mOhm (+2.1 % / +3.9 % against 65 / 120 mOhm max).
  - Ciss / Crss: CGD55 643.8 / 54.1 pF (targets 645 / 55 pF); MAX and HOT 950 / 74.3 pF (954 / 77 pF; Crss is -3.5 %).
  - HOT is the MAX model x 1.40 (ASSUMED factor, figure UNKNOWN).

### U3 (AP63203) input loop with C12 as built (WP00 request 2026-12-11, D-16 option B)

Script: `python.exe -I -B rev-c/sim/revd/c12_loop_estimate.py` (exit 0). It is an analytic bound, not a simulation.

The geometry comes from records/WP06/evidence/w4_c12/measure_base.txt. The C12.1 -> U3.3 leg is 1.788 mm on B.Cu. The
C12.2 -> U3.4 leg is 5.931 mm through a via and the GND planes; before the R-02 move it was about 1.83 mm, so the return path is
4.10 mm longer.

Method: partial inductance of the added return path over the plane, mu0 * l * h / w, plus the via term 0.2 h (1 + ln(4h/d)) nH.
The inputs h = 0.1-0.2 mm, w = 0.4-1.0 mm and d = 0.3 mm are ASSUMED. The stack dielectric under B.Cu is not in the records.

- **Added loop inductance: 0.54-2.66 nH.**
- At fSW 1.1 MHz typ (DS41326 Rev 3-2 electrical table) the added reactance is 3.7-18.4 mOhm, against 20.7 mOhm for C12
  (7 uF effective). The series resonance of C12 with the added L moves down to 1.2-2.6 MHz. That is still above fSW but
  within 2.4x of it, so the 2nd and higher harmonics of the input ripple current are filtered less by C12.
- Switching spike: 0.54-2.66 V per A/ns of switch-edge di/dt. DS41326 gives no di/dt, so **the spike amplitude is UNKNOWN.**
- Ripple at fSW itself is set mainly by C12's capacitance and is changed little. The harmonic ripple and the spike at REG3V3_IN
  and U3 VIN are UNKNOWN. They are deferred to the WP10 bench ripple test: probe U3.3-U3.4 with a short ground spring at
  1S 3.3 V and 2S 8.4 V and at full +3V3 load, and compare against the AP63203 VIN absolute max and U3 UVLO.

## Assumptions (all named in the decks and in revd_sim.py)

- U10 eta 0.80 (0.90 sensitivity). The input limit is 3.05 A (SLVSC58B IIN,max min). The soft-start limit iss sweeps
  0.8 / 1.0 / 1.2 A around the typ 1 A of section 8.4.4. Averaged model with no switching ripple.
- Q1 corners TYP / MAX / HOT (HOT is ASSUMED x 1.40). VBAT GRM21 22 uF derated (archived DERATE assumption). +5V loads are taken
  from the WP02 FIX-003 analysis (0.735 / 0.922 / 1.017 A). Ports 0.36 A.
- C63/C64 loop L 1.5 / 5 nH bounds. The poured copper is not credited, which is conservative for R.
- Heli harness, ESC and BEC models are reused from heli_system_sim.py (archived scenarios flight_2s_fixed and flight_2s_low_fixed).
- The six full-profile installer-missing cases abort at the punch step. A 10 nF numerical-aid capacitor was tried and did not
  help, so it was removed. Their results are the partial runs described above (lower bounds).

## Not covered or UNKNOWN

- HV-direct servo stop and stall data are UNKNOWN (ANS-WP06-Q-02).
- The J3 lead and contact ratings, the J17 rating and the D6 repetitive rating are UNKNOWN.
- No spectral or EMI result is computed.

## Bench tests requested from WP10 (the simulation does not replace them)

1. Cold start at 3.3 V and 3.2 V EMF (60 / 100 mOhm) with the full FC load. Record U10 VIN, U10 input current during soft start,
   +5V, PG and NRST.
2. Slow ramp to 2.7 V and below. Find the EMF at which +5V drops below 4.5 V and +3V3 below 3.0 V.
3. Port short on J7, J8 and J9 at 2.7 V and 3.3 V EMF. Record NRST, +3V3, U10 VIN and the TPS2553 fault response.
4. J2 and J3 contact and lead currents (RMS over the punch and bailout windows) in the D-05 wiring.
5. SERVO_V at J17 and at the servo terminals, with and without the installer capacitor. Record the D6 current waveform.
6. 2S hot-plug: Q1 VGS, U10 VIN, +5V.
7. U3 input ripple and spike across C12 / U3 pins (see the C12 item above).

## Generated tables (copy of out_repro/revd/RESULTS_revd.md)


### power: 420 of 420 cases with output

| group | item | n | fail | worst | worst_case | op | limit | basis |
|---|---|---|---|---|---|---|---|---|
| P1 | U10 VIN min from start until VOUT >= 3.0 V (V) | 288 | 228 | 2.853 | P1_cold_3.2V_100m_typ_HOT_iss1.2_boot_eta0.90 | >= | 3 | SLVSC58B 7.5 VIN for start-up (Vout < 3.0 V) 3.0 V min |
| P1 | VOUT reaches 3.0 V (1 = yes) | 288 | 0 | 1 | P1_cold_3.3V_60m_typ_TYP_iss0.8_boot_eta0.80 | >= | 1 | SLVSC58B 7.5 start-up |
| P1 | U10 PG level 4.8 V reached (1 = yes) | 288 | 257 | 0 | P1_cold_3.3V_60m_typ_TYP_iss0.8_boot_eta0.80 | >= | 1 | SLVSC58B 7.5 8.4.4: 1 A soft-start limit until PG |
| P1 | +5V min 10-15 ms (V) | 288 | 257 | 3.392 | P1_cold_3.2V_100m_105C_HOT_iss0.8_full_eta0.80 | >= | 4.5 | CR-WP02-03 r2 P1: +5V >= 4.5 V |
| P1 | +3V3 min 10-15 ms (V) | 288 | 257 | 0 | P1_cold_3.3V_60m_105C_TYP_iss0.8_full_eta0.80 | >= | 3 | CR-WP02-03 r2 P1: +3V3 3.0-3.6 V |
| P1 | +3V3 max (V) | 288 | 0 | 3.514 | P1_cold_3.3V_60m_typ_HOT_iss1.2_boot_eta0.80 | <= | 3.6 | CR-WP02-03 r2 P1: +3V3 3.0-3.6 V |
| P1 | +3V3 min after first reaching 3.0 V (V) [NRST high: no supply dip] | 288 | 149 | 2.036 | P1_cold_3.3V_100m_105C_HOT_iss0.8_boot_eta0.90 | >= | 3 | CR-WP02-03 r2 P1 'NRST high after reset release' (derived: +3V3 never re-enters the reset/brown-out range) |
| P2 | battery EMF where U10 VIN = 2.0 V (V) | 18 | 11 | 3.045 | P2_ramp_100m_105C_HOT | <= | 2.7 | CR-WP02-03 r2 P2 (D-02 running 2.7 V) |
| P2 | battery EMF where +5V < 4.5 V (V) | 18 | 8 | 3.005 | P2_ramp_100m_105C_HOT | <= | 2.7 | CR-WP02-03 r2 P2/ENG-01: regulation down to 2.7 V |
| P3 | U10 VIN min (V) | 24 | 1 | 1.926 | P3_step_2.7V_60m_typ_HOT | >= | 2 | SLVSC58B 7.5 VIN 2.0 V min once started (ENG-01) |
| P3 | +3V3 min (V) | 24 | 9 | 0 | P3_step_2.7V_60m_85C_MAX | >= | 3 | ENG-01: +3V3 >= 3.0 V (NRST high) |
| P3 | +3V3 max (V) | 24 | 0 | 3.284 | P3_step_2.7V_60m_typ_MAX | <= | 3.6 | +3V3 <= 3.6 V (DS12110) |
| P3 | +5V min (V) | 24 | 9 | 0 | P3_step_2.7V_60m_85C_MAX | >= | 4.5 | CR-WP02-03 r2 P3: +5V >= 4.5 V |
| P4 | U10 VIN min (V) | 76 | 7 | 1.876 | P4_short_J7_2.7V_60m_typ_HOT_iosmax | >= | 2 | SLVSC58B 7.5 VIN 2.0 V min once started (ENG-01) |
| P4 | +3V3 min (V) | 76 | 35 | 0 | P4_short_J7_2.7V_60m_typ_HOT_iosmin | >= | 3 | ENG-02: +3V3 >= 3.0 V (NRST high) |
| P4 | +3V3 max (V) | 76 | 0 | 3.284 | P4_short_J7_2.7V_60m_typ_MAX_iosmin | <= | 3.6 | +3V3 <= 3.6 V (DS12110) |
| P4 | +5V min (V) | 76 | 35 | 0 | P4_short_J7_2.7V_60m_typ_HOT_iosmin | >= | 4.5 | info for P4 (+5V >= 4.5 V) |
| P4 | fraction of 12.1-62 ms with U10 in input current limit | 76 | 3 | 1 | P4_short_J7_3.3V_100m_105C_HOT_iosmax | <= | 0 | CR-WP02-03 r2 P4: U10 not in input limit after U13 response |
| P5 | U10 VIN min (V) | 6 | 0 | 2.505 | P5_short2051_J7_3.3V_100m_85C_MAX_iosmax | >= | 2 | SLVSC58B 7.5 VIN 2.0 V min once started (ENG-01) |
| P5 | +3V3 min (V) | 6 | 4 | 0 | P5_short2051_J7_2.7V_100m_85C_MAX_iosmin | >= | 3 | ENG-02: +3V3 >= 3.0 V (NRST high) |
| P5 | +3V3 max (V) | 6 | 0 | 3.461 | P5_short2051_J7_3.3V_100m_85C_MAX_iosmax | <= | 3.6 | +3V3 <= 3.6 V (DS12110) |
| P5 | +5V min (V) | 6 | 5 | 0 | P5_short2051_J7_2.7V_100m_85C_MAX_iosmin | >= | 4.5 | CR-WP02-03 r2 P3: +5V >= 4.5 V |
| P5 | fraction of 12.1-62 ms with U10 in input current limit | 6 | 3 | 1 | P5_short2051_J7_3.3V_100m_85C_MAX_iosmin | <= | 0 | CR-WP02-03 r2 P4: U10 not in input limit after U13 response |
| P3b | U10 VIN min (V) | 2 | 0 | 2.067 | P3b_servo_same_1s_3.0V_60m_MAX_NOT_SUPPORTED | >= | 2 | SLVSC58B 7.5 VIN 2.0 V min once started (ENG-01) |
| P3b | +3V3 min (V) | 2 | 0 | 3.284 | P3b_servo_same_1s_3.0V_60m_MAX_NOT_SUPPORTED | >= | 3 | ENG-01: +3V3 >= 3.0 V (NRST high) |
| P3b | +3V3 max (V) | 2 | 0 | 3.284 | P3b_servo_same_1s_3.0V_60m_MAX_NOT_SUPPORTED | <= | 3.6 | +3V3 <= 3.6 V (DS12110) |
| P3b | +5V min (V) | 2 | 0 | 5 | P3b_servo_same_1s_3.0V_60m_MAX_NOT_SUPPORTED | >= | 4.5 | CR-WP02-03 r2 P3: +5V >= 4.5 V |
| P6 | U10 VIN peak (V) | 4 | 0 | 8.93 | P6_hotplug_2s_1uH_TYP | <= | 16 | SLVSC58B 7.3 recommended VIN 16 V max |
| P6 | U10 VIN peak vs abs max (V) | 4 | 0 | 8.93 | P6_hotplug_2s_1uH_TYP | <= | 20 | SLVSC58B 7.1 VIN abs max 20 V |
| P6 | Q1 VGS min (V) | 4 | 0 | -8.424 | P6_hotplug_2s_1uH_TYP | >= | -12 | AO3401A VGS +-12 V ([AOS]/[UMW] abs max) |
| P6 | Q1 |VDS| max (V) | 4 | 0 | 1.484 | P6_hotplug_2s_CGD55 | <= | 30 | AO3401A VDS -30 V |
| P6 | +5V peak (V) | 4 | 0 | 5.426 | P6_hotplug_2s_1uH_CGD55 | <= | 5.5 | +5V peripherals 5.5 V (archived check) |
| P7 | U10 VIN min (V) | 2 | 0 | 6.386 | P7_servo_2s_7.0V_80m_MAX | >= | 2 | SLVSC58B 7.5 VIN 2.0 V min once started (ENG-01) |
| P7 | +3V3 min (V) | 2 | 0 | 3.284 | P7_servo_2s_7.0V_80m_TYP | >= | 3 | ENG-01: +3V3 >= 3.0 V (NRST high) |
| P7 | +3V3 max (V) | 2 | 0 | 3.284 | P7_servo_2s_7.0V_80m_TYP | <= | 3.6 | +3V3 <= 3.6 V (DS12110) |
| P7 | +5V min (V) | 2 | 0 | 5 | P7_servo_2s_7.0V_80m_TYP | >= | 4.5 | CR-WP02-03 r2 P3: +5V >= 4.5 V |

### inrush: 6 of 6 cases with output

| group | item | n | fail | worst | worst_case | op | limit | basis |
|---|---|---|---|---|---|---|---|---|
| I | J17 peak (V) | 6 | 0 | 9 | I_stiff_9.0V | <= | 9 | 9.0 V board stress-screen ceiling ([BASE] SPEC 1, 3) |
| I | J17 peak vs servo guard (V) | 6 | 2 | 9 | I_stiff_9.0V | <= | 8.4 | proposed 8.4 V servo guard (applies to supported sources only) |
| I | plug-in peak current (A) | 6 | 0 | 133.9 | I_stiff_9.0V | < |  | info: source/connector ratings UNKNOWN |

### heli: 17 of 23 cases with output

| group | item | n | fail | worst | worst_case | op | limit | basis |
|---|---|---|---|---|---|---|---|---|
| H0 | J17.2 RMS punch 17-21 ms (A) | 1 | 0 | 1.736 | H0_76 | <= |  | J17 rating UNKNOWN -> info |
| H0 | J17.2 RMS bailout 27.5-31 ms (A) | 1 | 0 | 3.022 | H0_76 | <= |  | J17 rating UNKNOWN -> info |
| H0 | J17.2 RMS flight 6-45 ms (A) | 1 | 0 | 1.827 | H0_76 | <= |  | J17 rating UNKNOWN -> info |
| H0 | J2.1 RMS punch 17-21 ms (A) | 1 | 1 | 1.067 | H0_76 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H0 | J2.1 RMS bailout 27.5-31 ms (A) | 1 | 1 | 1.191 | H0_76 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H0 | J2.1 RMS flight 6-45 ms (A) | 1 | 0 | 0.9351 | H0_76 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H0 | J2.2 RMS punch 17-21 ms (A) | 1 | 1 | 1.01 | H0_76 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H0 | J2.2 RMS bailout 27.5-31 ms (A) | 1 | 1 | 1.039 | H0_76 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H0 | J2.2 RMS flight 6-45 ms (A) | 1 | 0 | 0.8053 | H0_76 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H0 | J14.3 RMS punch 17-21 ms (A) | 1 | 0 | 0.5032 | H0_76 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H0 | J14.3 RMS bailout 27.5-31 ms (A) | 1 | 0 | 1.404 | H0_76 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H0 | J14.3 RMS flight 6-45 ms (A) | 1 | 0 | 0.868 | H0_76 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H0 | J18.2 RMS punch 17-21 ms (A) | 1 | 0 | 0.6344 | H0_76 | <= |  | info |
| H0 | J18.2 RMS bailout 27.5-31 ms (A) | 1 | 0 | 0.6379 | H0_76 | <= |  | info |
| H0 | J18.2 RMS flight 6-45 ms (A) | 1 | 0 | 0.5075 | H0_76 | <= |  | info |
| H0 | main ESC throttle (M1): high level min at receiver (V) | 1 | 0 | 3.008 | H0_76 | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| H0 | main ESC throttle (M1): low level max at receiver (V) | 1 | 0 | 0.3244 | H0_76 | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| H0 | tail ESC (M8): high level min at receiver (V) | 1 | 0 | 3.168 | H0_76 | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| H0 | tail ESC (M8): low level max at receiver (V) | 1 | 0 | 0.151 | H0_76 | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| H0 | U1.37 ESC_TLM max (V) | 1 | 0 | 3.566 | H0_76 | <= | 4 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| H0 | U1.37 ESC_TLM min (V) | 1 | 0 | -0.23 | H0_76 | >= | -0.3 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| H0 | CUR_SENSE error during punch (A) | 1 | 0 | 0.9333 | H0_76 | < |  | reported (CR-WP03-03 r2) |
| H0 | U10 VIN min (V) | 1 | 0 | 5.698 | H0_76 | >= | 2 | SLVSC58B 7.5 |
| H0 | U10 VIN max (V) | 1 | 0 | 8.183 | H0_76 | <= | 16 | SLVSC58B 7.3 |
| H0 | +5V min (V) | 1 | 0 | 5 | H0_76 | >= | 4.5 | receiver/GPS 4.5 V |
| H0 | +3V3 min (V) | 1 | 0 | 3.284 | H0_76 | >= | 3 | +3V3 3.0 V |
| H0 | +3V3 max (V) | 1 | 0 | 3.284 | H0_76 | <= | 3.6 | DS12110 3.6 V |
| H0 | ENG-04 J17 SERVO_V max, flight (V) | 1 | 0 | 7.266 | H0_76 | <= | 8.4 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| H0 | ENG-04 J17 SERVO_V min, flight (V) | 1 | 0 | 5.354 | H0_76 | >= | 4.8 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| H0 | ENG-04 S1 servo terminal max (V) | 1 | 0 | 7.317 | H0_76 | <= | 8.4 | proposed 4.8-8.4 V |
| H0 | ENG-04 S1 servo terminal min (V) | 1 | 0 | 5.203 | H0_76 | >= | 4.8 | proposed 4.8-8.4 V |
| H0 | ENG-04 S2 servo terminal max (V) | 1 | 0 | 7.314 | H0_76 | <= | 8.4 | proposed 4.8-8.4 V |
| H0 | ENG-04 S2 servo terminal min (V) | 1 | 0 | 5.209 | H0_76 | >= | 4.8 | proposed 4.8-8.4 V |
| H0 | ENG-04 S3 servo terminal max (V) | 1 | 0 | 7.314 | H0_76 | <= | 8.4 | proposed 4.8-8.4 V |
| H0 | ENG-04 S3 servo terminal min (V) | 1 | 0 | 5.209 | H0_76 | >= | 4.8 | proposed 4.8-8.4 V |
| H0 | C15 peak voltage (V) | 1 | 0 | 7.268 | H0_76 | <= | 25 | C15 rated 25 V ([S] / [FR]) |
| H0 | C16 peak voltage (V) | 1 | 0 | 7.268 | H0_76 | <= | 25 | C16 rated 25 V ([S] / [FR]) |
| H0 | C63 peak voltage (V) | 1 | 0 | 7.267 | H0_76 | <= | 25 | C63 rated 25 V ([S] / [FR]) |
| H0 | C64 peak voltage (V) | 1 | 0 | 7.267 | H0_76 | <= | 25 | C64 rated 25 V ([S] / [FR]) |
| H0 | CI peak voltage (V) | 1 | 0 | 7.266 | H0_76 | <= | 16 | CI rated 16 V ([S] / [FR]) |
| H0 | installer cap RMS current, flight (A) | 1 | 0 | 0.9116 | H0_76 | <= | 1.79 | [FR] 1790 mA rms (100 kHz, 105 C) |
| H0 | D6 peak power (W) | 1 | 0 | 0 | H0_76 | <= | 200 | SMF9.0CA 200 W 10/1000 us single-pulse ([TVS] p. 1); repetitive rating UNKNOWN |
| H0 | D6 conduction events >10 mA in 45 ms (count) | 1 | 0 | 0 | H0_76 | < |  | info: repetition vs 0.01 % duty note ([TVS] p. 1) |
| H1 | J17.2 RMS punch 17-21 ms (A) | 2 | 0 | 0.6796 | H1_76_lead25 | <= |  | J17 rating UNKNOWN -> info |
| H1 | J17.2 RMS bailout 27.5-31 ms (A) | 2 | 0 | 1.516 | H1_76_lead25 | <= |  | J17 rating UNKNOWN -> info |
| H1 | J17.2 RMS flight 6-45 ms (A) | 2 | 0 | 0.9547 | H1_76_lead25 | <= |  | J17 rating UNKNOWN -> info |
| H1 | J2.1 RMS punch 17-21 ms (A) | 2 | 2 | 1.014 | H1_76_lead10 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H1 | J2.1 RMS bailout 27.5-31 ms (A) | 2 | 2 | 1.135 | H1_76_lead10 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H1 | J2.1 RMS flight 6-45 ms (A) | 2 | 0 | 0.9067 | H1_76_lead10 | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| H1 | J3.2 RMS punch 17-21 ms (A) | 2 | 0 | 1.684 | H1_76_lead10 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H1 | J3.2 RMS bailout 27.5-31 ms (A) | 2 | 0 | 4.036 | H1_76_lead10 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H1 | J3.2 RMS flight 6-45 ms (A) | 2 | 0 | 2.445 | H1_76_lead10 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H1 | J14.3 RMS punch 17-21 ms (A) | 2 | 0 | 0.4089 | H1_76_lead10 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H1 | J14.3 RMS bailout 27.5-31 ms (A) | 2 | 0 | 0.6469 | H1_76_lead25 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H1 | J14.3 RMS flight 6-45 ms (A) | 2 | 0 | 0.4479 | H1_76_lead25 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H1 | J18.2 RMS punch 17-21 ms (A) | 2 | 0 | 1.055 | H1_76_lead10 | <= |  | info |
| H1 | J18.2 RMS bailout 27.5-31 ms (A) | 2 | 0 | 0.9142 | H1_76_lead10 | <= |  | info |
| H1 | J18.2 RMS flight 6-45 ms (A) | 2 | 0 | 0.6582 | H1_76_lead10 | <= |  | info |
| H1 | main ESC throttle (M1): high level min at receiver (V) | 2 | 0 | 2.891 | H1_76_lead25 | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| H1 | main ESC throttle (M1): low level max at receiver (V) | 2 | 1 | 0.4064 | H1_76_lead25 | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| H1 | tail ESC (M8): high level min at receiver (V) | 2 | 0 | 3.165 | H1_76_lead25 | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| H1 | tail ESC (M8): low level max at receiver (V) | 2 | 0 | 0.1029 | H1_76_lead25 | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| H1 | U1.37 ESC_TLM max (V) | 2 | 0 | 3.68 | H1_76_lead25 | <= | 4 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| H1 | U1.37 ESC_TLM min (V) | 2 | 1 | -0.3114 | H1_76_lead25 | >= | -0.3 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| H1 | CUR_SENSE error during punch (A) | 2 | 0 | 0.654 | H1_76_lead10 | < |  | reported (CR-WP03-03 r2) |
| H1 | U10 VIN min (V) | 2 | 0 | 5.742 | H1_76_lead25 | >= | 2 | SLVSC58B 7.5 |
| H1 | U10 VIN max (V) | 2 | 0 | 8.178 | H1_76_lead10 | <= | 16 | SLVSC58B 7.3 |
| H1 | +5V min (V) | 2 | 0 | 5 | H1_76_lead10 | >= | 4.5 | receiver/GPS 4.5 V |
| H1 | +3V3 min (V) | 2 | 0 | 3.284 | H1_76_lead10 | >= | 3 | +3V3 3.0 V |
| H1 | +3V3 max (V) | 2 | 0 | 3.284 | H1_76_lead10 | <= | 3.6 | DS12110 3.6 V |
| H1 | ENG-04 J17 SERVO_V max, flight (V) | 2 | 0 | 7.304 | H1_76_lead10 | <= | 8.4 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| H1 | ENG-04 J17 SERVO_V min, flight (V) | 2 | 0 | 5.393 | H1_76_lead25 | >= | 4.8 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| H1 | ENG-04 S1 servo terminal max (V) | 2 | 0 | 7.358 | H1_76_lead10 | <= | 8.4 | proposed 4.8-8.4 V |
| H1 | ENG-04 S1 servo terminal min (V) | 2 | 0 | 5.246 | H1_76_lead25 | >= | 4.8 | proposed 4.8-8.4 V |
| H1 | ENG-04 S2 servo terminal max (V) | 2 | 0 | 7.355 | H1_76_lead10 | <= | 8.4 | proposed 4.8-8.4 V |
| H1 | ENG-04 S2 servo terminal min (V) | 2 | 0 | 5.252 | H1_76_lead25 | >= | 4.8 | proposed 4.8-8.4 V |
| H1 | ENG-04 S3 servo terminal max (V) | 2 | 0 | 7.355 | H1_76_lead10 | <= | 8.4 | proposed 4.8-8.4 V |
| H1 | ENG-04 S3 servo terminal min (V) | 2 | 0 | 5.252 | H1_76_lead25 | >= | 4.8 | proposed 4.8-8.4 V |
| H1 | C15 peak voltage (V) | 2 | 0 | 7.307 | H1_76_lead10 | <= | 25 | C15 rated 25 V ([S] / [FR]) |
| H1 | C16 peak voltage (V) | 2 | 0 | 7.307 | H1_76_lead10 | <= | 25 | C16 rated 25 V ([S] / [FR]) |
| H1 | C63 peak voltage (V) | 2 | 0 | 7.304 | H1_76_lead10 | <= | 25 | C63 rated 25 V ([S] / [FR]) |
| H1 | C64 peak voltage (V) | 2 | 0 | 7.304 | H1_76_lead10 | <= | 25 | C64 rated 25 V ([S] / [FR]) |
| H1 | CI peak voltage (V) | 2 | 0 | 7.304 | H1_76_lead10 | <= | 16 | CI rated 16 V ([S] / [FR]) |
| H1 | installer cap RMS current, flight (A) | 2 | 0 | 0.9104 | H1_76_lead25 | <= | 1.79 | [FR] 1790 mA rms (100 kHz, 105 C) |
| H1 | D6 peak power (W) | 2 | 0 | 0 | H1_76_lead10 | <= | 200 | SMF9.0CA 200 W 10/1000 us single-pulse ([TVS] p. 1); repetitive rating UNKNOWN |
| H1 | D6 conduction events >10 mA in 45 ms (count) | 2 | 0 | 0 | H1_76_lead10 | < |  | info: repetition vs 0.01 % duty note ([TVS] p. 1) |
| H2 | J17.2 RMS punch 17-21 ms (A) | 2 | 0 | 0.6148 | H2_68 | <= |  | J17 rating UNKNOWN -> info |
| H2 | J17.2 RMS bailout 27.5-31 ms (A) | 2 | 0 | 1.245 | H2_68 | <= |  | J17 rating UNKNOWN -> info |
| H2 | J17.2 RMS flight 6-45 ms (A) | 2 | 0 | 0.779 | H2_68 | <= |  | J17 rating UNKNOWN -> info |
| H2 | J3.1 RMS punch 17-21 ms (A) | 2 | 0 | 1.109 | H2_68 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H2 | J3.1 RMS bailout 27.5-31 ms (A) | 2 | 0 | 1.208 | H2_68 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H2 | J3.1 RMS flight 6-45 ms (A) | 2 | 0 | 0.9809 | H2_68 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H2 | J3.2 RMS punch 17-21 ms (A) | 2 | 0 | 1.648 | H2_68 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H2 | J3.2 RMS bailout 27.5-31 ms (A) | 2 | 0 | 3.65 | H2_76 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H2 | J3.2 RMS flight 6-45 ms (A) | 2 | 0 | 2.261 | H2_68 | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| H2 | J14.3 RMS punch 17-21 ms (A) | 2 | 0 | 0.3594 | H2_76 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H2 | J14.3 RMS bailout 27.5-31 ms (A) | 2 | 0 | 0.5281 | H2_68 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H2 | J14.3 RMS flight 6-45 ms (A) | 2 | 0 | 0.4291 | H2_68 | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| H2 | J18.2 RMS punch 17-21 ms (A) | 2 | 0 | 1.026 | H2_76 | <= |  | info |
| H2 | J18.2 RMS bailout 27.5-31 ms (A) | 2 | 0 | 0.892 | H2_76 | <= |  | info |
| H2 | J18.2 RMS flight 6-45 ms (A) | 2 | 0 | 0.6534 | H2_76 | <= |  | info |
| H2 | main ESC throttle (M1): high level min at receiver (V) | 2 | 0 | 2.954 | H2_68 | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| H2 | main ESC throttle (M1): low level max at receiver (V) | 2 | 0 | 0.3375 | H2_68 | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| H2 | tail ESC (M8): high level min at receiver (V) | 2 | 0 | 3.185 | H2_68 | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| H2 | tail ESC (M8): low level max at receiver (V) | 2 | 0 | 0.0853 | H2_68 | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| H2 | U1.37 ESC_TLM max (V) | 2 | 0 | 3.618 | H2_68 | <= | 4 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| H2 | U1.37 ESC_TLM min (V) | 2 | 0 | -0.2441 | H2_68 | >= | -0.3 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| H2 | CUR_SENSE error during punch (A) | 2 | 0 | 0.6352 | H2_76 | < |  | reported (CR-WP03-03 r2) |
| H2 | U10 VIN min (V) | 2 | 0 | 4.309 | H2_68 | >= | 2 | SLVSC58B 7.5 |
| H2 | U10 VIN max (V) | 2 | 0 | 8.18 | H2_76 | <= | 16 | SLVSC58B 7.3 |
| H2 | +5V min (V) | 2 | 0 | 5 | H2_76 | >= | 4.5 | receiver/GPS 4.5 V |
| H2 | +3V3 min (V) | 2 | 0 | 3.284 | H2_76 | >= | 3 | +3V3 3.0 V |
| H2 | +3V3 max (V) | 2 | 0 | 3.284 | H2_76 | <= | 3.6 | DS12110 3.6 V |
| H2 | ENG-04 J17 SERVO_V max, flight (V) | 2 | 0 | 7.303 | H2_76 | <= | 8.4 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| H2 | ENG-04 J17 SERVO_V min, flight (V) | 2 | 1 | 3.884 | H2_68 | >= | 4.8 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| H2 | ENG-04 S1 servo terminal max (V) | 2 | 0 | 7.356 | H2_76 | <= | 8.4 | proposed 4.8-8.4 V |
| H2 | ENG-04 S1 servo terminal min (V) | 2 | 1 | 3.737 | H2_68 | >= | 4.8 | proposed 4.8-8.4 V |
| H2 | ENG-04 S2 servo terminal max (V) | 2 | 0 | 7.353 | H2_76 | <= | 8.4 | proposed 4.8-8.4 V |
| H2 | ENG-04 S2 servo terminal min (V) | 2 | 1 | 3.742 | H2_68 | >= | 4.8 | proposed 4.8-8.4 V |
| H2 | ENG-04 S3 servo terminal max (V) | 2 | 0 | 7.353 | H2_76 | <= | 8.4 | proposed 4.8-8.4 V |
| H2 | ENG-04 S3 servo terminal min (V) | 2 | 1 | 3.742 | H2_68 | >= | 4.8 | proposed 4.8-8.4 V |
| H2 | C15 peak voltage (V) | 2 | 0 | 7.306 | H2_76 | <= | 25 | C15 rated 25 V ([S] / [FR]) |
| H2 | C16 peak voltage (V) | 2 | 0 | 7.306 | H2_76 | <= | 25 | C16 rated 25 V ([S] / [FR]) |
| H2 | C63 peak voltage (V) | 2 | 0 | 7.303 | H2_76 | <= | 25 | C63 rated 25 V ([S] / [FR]) |
| H2 | C64 peak voltage (V) | 2 | 0 | 7.303 | H2_76 | <= | 25 | C64 rated 25 V ([S] / [FR]) |
| H2 | CI peak voltage (V) | 2 | 0 | 7.303 | H2_76 | <= | 16 | CI rated 16 V ([S] / [FR]) |
| H2 | installer cap RMS current, flight (A) | 2 | 0 | 1.084 | H2_68 | <= | 1.79 | [FR] 1790 mA rms (100 kHz, 105 C) |
| H2 | D6 peak power (W) | 2 | 0 | 0 | H2_76 | <= | 200 | SMF9.0CA 200 W 10/1000 us single-pulse ([TVS] p. 1); repetitive rating UNKNOWN |
| H2 | D6 conduction events >10 mA in 45 ms (count) | 2 | 0 | 0 | H2_76 | < |  | info: repetition vs 0.01 % duty note ([TVS] p. 1) |
| S | J17.2 RMS punch 17-21 ms (A) | 12 | 0 | 0.6165 | S_flight_2s_low_typ_nom | <= |  | J17 rating UNKNOWN -> info |
| S | J17.2 RMS bailout 27.5-31 ms (A) | 12 | 0 | 1.262 | S_flight_2s_low_lo_min | <= |  | J17 rating UNKNOWN -> info |
| S | J17.2 RMS flight 6-45 ms (A) | 12 | 0 | 0.7837 | S_flight_2s_low_lo_min | <= |  | J17 rating UNKNOWN -> info |
| S | J2.1 RMS punch 17-21 ms (A) | 12 | 12 | 1.192 | S_flight_2s_low_lo_min | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| S | J2.1 RMS bailout 27.5-31 ms (A) | 12 | 12 | 1.282 | S_flight_2s_low_lo_min | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| S | J2.1 RMS flight 6-45 ms (A) | 12 | 3 | 1.018 | S_flight_2s_low_typ_nom | <= | 1 | ENG-03: JST SH contact 1.00 A RMS (JST SH p. 1, per CR-WP03-03 r2) |
| S | J3.2 RMS punch 17-21 ms (A) | 12 | 0 | 1.669 | S_flight_2s_low_typ_nom | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| S | J3.2 RMS bailout 27.5-31 ms (A) | 12 | 0 | 3.705 | S_flight_2s_low_lo_aged | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| S | J3.2 RMS flight 6-45 ms (A) | 12 | 0 | 2.284 | S_flight_2s_low_lo_aged | <= |  | J3 20 AWG lead: rating UNKNOWN (no cited wire rating in the records) |
| S | J14.3 RMS punch 17-21 ms (A) | 12 | 0 | 0.3739 | S_flight_2s_lo_aged | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| S | J14.3 RMS bailout 27.5-31 ms (A) | 12 | 0 | 0.5523 | S_flight_2s_low_lo_min | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| S | J14.3 RMS flight 6-45 ms (A) | 12 | 0 | 0.4366 | S_flight_2s_low_typ_nom | <= |  | 2.54 mm header: archived 3 A basis is uncited -> info |
| S | J18.2 RMS punch 17-21 ms (A) | 12 | 0 | 1.041 | S_flight_2s_lo_aged | <= |  | info |
| S | J18.2 RMS bailout 27.5-31 ms (A) | 12 | 0 | 0.973 | S_flight_2s_lightservo_uncredited_missing | <= |  | info |
| S | J18.2 RMS flight 6-45 ms (A) | 12 | 0 | 0.6726 | S_flight_2s_lightservo_uncredited_missing | <= |  | info |
| S | main ESC throttle (M1): high level min at receiver (V) | 12 | 0 | 2.897 | S_flight_2s_low_lo_aged | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| S | main ESC throttle (M1): low level max at receiver (V) | 12 | 0 | 0.391 | S_flight_2s_typ_nom | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| S | tail ESC (M8): high level min at receiver (V) | 12 | 0 | 3.166 | S_flight_2s_low_lo_aged | >= | 2.4 | CR-WP03-03 r2: 2.0 V VIH + 0.4 V margin, in the ESC's ground |
| S | tail ESC (M8): low level max at receiver (V) | 12 | 0 | 0.1034 | S_flight_2s_low_typ_nom | <= | 0.4 | CR-WP03-03 r2: 0.8 V VIL - 0.4 V margin, in the ESC's ground |
| S | U1.37 ESC_TLM max (V) | 12 | 0 | 3.674 | S_flight_2s_low_lo_aged | <= | 4 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| S | U1.37 ESC_TLM min (V) | 12 | 0 | -0.297 | S_flight_2s_lo_min | >= | -0.3 | DS12110 (CR-WP03-03 r2: -0.30..+4.00 V) |
| S | CUR_SENSE error during punch (A) | 12 | 0 | 0.6415 | S_flight_2s_lo_aged | < |  | reported (CR-WP03-03 r2) |
| S | U10 VIN min (V) | 12 | 0 | 4.166 | S_flight_2s_low_lo_aged | >= | 2 | SLVSC58B 7.5 |
| S | U10 VIN max (V) | 12 | 0 | 8.178 | S_flight_2s_typ_nom | <= | 16 | SLVSC58B 7.3 |
| S | +5V min (V) | 12 | 0 | 5 | S_flight_2s_typ_nom | >= | 4.5 | receiver/GPS 4.5 V |
| S | +3V3 min (V) | 12 | 0 | 3.284 | S_flight_2s_typ_nom | >= | 3 | +3V3 3.0 V |
| S | +3V3 max (V) | 12 | 0 | 3.284 | S_flight_2s_typ_nom | <= | 3.6 | DS12110 3.6 V |
| S | ENG-04 J17 SERVO_V max, flight (V) | 12 | 1 | 8.581 | S_flight_2s_lightservo_uncredited_missing | <= | 8.4 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| S | ENG-04 J17 SERVO_V min, flight (V) | 12 | 3 | 3.856 | S_flight_2s_low_lo_aged | >= | 4.8 | proposed 4.8-8.4 V (INSTALL-HELI; D-12 pending) |
| S | ENG-04 S1 servo terminal max (V) | 12 | 1 | 8.58 | S_flight_2s_lightservo_uncredited_missing | <= | 8.4 | proposed 4.8-8.4 V |
| S | ENG-04 S1 servo terminal min (V) | 12 | 3 | 3.708 | S_flight_2s_low_lo_aged | >= | 4.8 | proposed 4.8-8.4 V |
| S | ENG-04 S2 servo terminal max (V) | 12 | 1 | 8.58 | S_flight_2s_lightservo_uncredited_missing | <= | 8.4 | proposed 4.8-8.4 V |
| S | ENG-04 S2 servo terminal min (V) | 12 | 3 | 3.714 | S_flight_2s_low_lo_aged | >= | 4.8 | proposed 4.8-8.4 V |
| S | ENG-04 S3 servo terminal max (V) | 12 | 1 | 8.58 | S_flight_2s_lightservo_uncredited_missing | <= | 8.4 | proposed 4.8-8.4 V |
| S | ENG-04 S3 servo terminal min (V) | 12 | 3 | 3.714 | S_flight_2s_low_lo_aged | >= | 4.8 | proposed 4.8-8.4 V |
| S | C15 peak voltage (V) | 12 | 0 | 8.581 | S_flight_2s_lightservo_uncredited_missing | <= | 25 | C15 rated 25 V ([S] / [FR]) |
| S | C16 peak voltage (V) | 12 | 0 | 8.581 | S_flight_2s_lightservo_uncredited_missing | <= | 25 | C16 rated 25 V ([S] / [FR]) |
| S | C63 peak voltage (V) | 11 | 0 | 8.336 | S_flight_2s_lightservo_lo_missing | <= | 25 | C63 rated 25 V ([S] / [FR]) |
| S | C64 peak voltage (V) | 11 | 0 | 8.336 | S_flight_2s_lightservo_lo_missing | <= | 25 | C64 rated 25 V ([S] / [FR]) |
| S | CI peak voltage (V) | 9 | 0 | 8.234 | S_flight_2s_lo_aged | <= | 16 | CI rated 16 V ([S] / [FR]) |
| S | installer cap RMS current, flight (A) | 9 | 0 | 1.083 | S_flight_2s_low_typ_nom | <= | 1.79 | [FR] 1790 mA rms (100 kHz, 105 C) |
| S | D6 peak power (W) | 12 | 0 | 0 | S_flight_2s_typ_nom | <= | 200 | SMF9.0CA 200 W 10/1000 us single-pulse ([TVS] p. 1); repetitive rating UNKNOWN |
| S | D6 conduction events >10 mA in 45 ms (count) | 12 | 0 | 0 | S_flight_2s_typ_nom | < |  | info: repetition vs 0.01 % duty note ([TVS] p. 1) |

### Heli cases that aborted: partial results up to 20 us before the abort (missing_partial.py)

Lower bound on the J17 excursion: the solver did not converge past the abort. ENG-04 limit 8.4 V (proposed).

| case | abort_s | simulated_to_s | j17_max_V | j17_min_after_6ms_V | first_over_8V4_s | d6_ipk_A | eng04 |
|---|---|---|---|---|---|---|---|
| S_flight_2s_typ_missing | 0.01741 | 0.01739 | 12.87 | 5.244 | 0.01716 | 2.187 | FAIL |
| S_flight_2s_lo_missing | 0.01739 | 0.01737 | 12.85 | 5.195 | 0.01715 | 2.158 | FAIL |
| S_flight_2s_uncredited_missing | 0.02366 | 0.02364 | 13.69 | 5.065 | 0.01714 | 3.379 | FAIL |
| S_flight_2s_low_typ_missing | 0.01749 | 0.01747 | 12.86 | 3.817 | 0.01724 | 2.174 | FAIL |
| S_flight_2s_low_lo_missing | 0.01747 | 0.01744 | 12.87 | 3.814 | 0.01722 | 2.195 | FAIL |
| S_flight_2s_low_uncredited_missing | 0.02366 | 0.02364 | 13.58 | 3.811 | 0.0172 | 3.223 | FAIL |

### AO3401A model check (CR-WP02-05)

| model | vgs | id | rds_mohm | kind | pF |
|---|---|---|---|---|---|
| TYP | -10 | -4.2 | 32.86 |  |  |
| TYP | -4.5 | -4 | 46.79 |  |  |
| TYP | -2.5 | -1 | 75.18 |  |  |
| TYP |  |  |  | ciss | 600.6 |
| TYP |  |  |  | crss | 50.81 |
| CGD55 | -10 | -4.2 | 32.86 |  |  |
| CGD55 | -4.5 | -4 | 46.79 |  |  |
| CGD55 | -2.5 | -1 | 75.18 |  |  |
| CGD55 |  |  |  | ciss | 643.8 |
| CGD55 |  |  |  | crss | 54.12 |
| MAX | -10 | -4.2 | 44.26 |  |  |
| MAX | -4.5 | -4 | 66.38 |  |  |
| MAX | -2.5 | -1 | 124.7 |  |  |
| MAX |  |  |  | ciss | 950.2 |
| MAX |  |  |  | crss | 74.3 |
| HOT | -10 | -4.2 | 62.04 |  |  |
| HOT | -4.5 | -4 | 93.78 |  |  |
| HOT | -2.5 | -1 | 177.7 |  |  |
| HOT |  |  |  | ciss | 950.2 |
| HOT |  |  |  | crss | 74.3 |

