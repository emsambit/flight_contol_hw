# FC-01 Rev D first-article bench plan

**Fixer: Codex (wave 4)**  
**Disposition:** Prepared for D-12 owner approval. All physical tests are NOT_RUN. Authorized humans conduct approved bench work with a supervisor present.  
**Design basis:** Rev D frozen at `b2ed7c3fd156b3ebded783e3a9ea077dc4304452` [CAD]. Use the signed assembly BOM, fabrication and via-fill records, and WP07 bench binary tied to the tested article. Apply GOV-006 to design changes before authorizing bench work.

## Before energizing

- WP00 review r3 and CR-WP09-01 identify stale stored fill on the frozen board. Before authorizing first power, match the article to the corrected candidate and regenerated fabrication files and obtain WP00's zero-error, zero-unconnected and zero-parity checks with and without refilling. In BP-A confirm isolation between SERVO_V and GND at J17/C63/C64, VBAT and GND, and +3V3 and GND on the corrected article. [CAD]

- Record owner signature, role, date and plan revision, authorized operator and supervisor, article serial/lot, hardware commit/board hash, build variant and as-built deviations, firmware source and binary hashes, fixture revision and connected harness, loads, servo/BEC/ESC, pack, cable and antenna identities. Fill each applicable D-12 entry with a signed limit, source and conditions before running. Attach WP08's corrected-candidate cases to select corners and bound fixture stress. Keep simulated comparisons separate from physical evidence.
- Secure the board and leads. Use a stationary guarded fixture or a non-motion electrical emulator. Remove all propellers and main/tail rotor blades. Disable arming and isolate drive outputs except on a separately authorized guarded absorbed-load fixture. Use a reachable cutoff, eye/ESD protection, insulated probes, source fusing, current limiting and independent fault energy/time limits. Start on a programmable current-limited supply. For any approved actual LiPo case, verify pack condition and per-cell voltage against the maker, use a fire-resistant work surface and approved LiPo handling/containment, and stop on heating, swelling or damage.
- Verify fixture wiring, isolation and full ground diagram in advance, including scope earth, SWD, USB, BEC and RPM/telemetry leads. Prevent fixture/host grounds from bypassing harness returns or bonding isolated sources. Verify discharge before rewiring. Use differential probes for off-ground nodes.
- Use calibrated instruments in date for the relevant range and bandwidth. Record model/serial, certificate and due date, range, probe attenuation/burden, bandwidth, sample rate, resolution and uncertainty. Zero and deskew the probes, verify trigger/reference channels and use reference standards for temperature and capacitance. Record measured fixture impedance, slew, dwell and repetition. Use fast pre-trigger captures for transients and synchronized long captures for recovery/heartbeat/heat.
- In every case cut power at the prescribed guard or unexpected current limiting, back-feed, reset, unintended output, heating, smoke, loss of isolation, unstable fixture or instrument saturation. Set abort thresholds inside stress ratings with allowance for uncertainty and cutoff latency. Preserve pre-trigger data when safe, isolate and inspect the article, and get supervisor disposition before retry.

## Measurement points and decision rule

Measure J3.1 against J3.2 and log emulator setpoint and voltage at the defined pack terminals separately. Probe local U10 VIN at U10.12/.13 or C61.1 against U10.10 PGND. Use TP2 to corroborate VBAT. Use TP3 for +5V, TP4 for +3V3, local rails where appropriate, and J4.3 against J4.5 for low-loading NRST. TP1 is GND. Measure differential Q1 VGS as Q1.1 minus Q1.2. Use each tested J7/J8/J9 supply and return for +5V_PORTS. Probe U3.3 against U3.4, plus C12 pad-to-pad, local +3V3 and MCU +3V3. Measure SERVO_V across J17.1–J17.2 and at the loaded terminals. [CAD] [TI-U10] [DI-U3]

Pass only when the full matrix and all applicable criteria and approved guards hold with measurement uncertainty. A demonstrated violation fails. An unresolved limit, missing case or inconclusive measurement blocks acceptance. Save the bounds, raw measurements and deviations by case.

**Shared power/reset screen.** WP02 P1–P4 uses +5V ≥ **4.5 V**, +3V3 **3.0–3.6 V**, and NRST high after its initial release. Retain those screens. D-12 RQ-PWR-033/-034 and RQ-VER-002 must confirm product bands, ripple, settling and fault duration. Configure NRST high-state assessment at **≥0.7 × VDD**, using synchronous local +3V3, and capture sub-threshold pulses. ST DS12110 Rev 11 Tables 50/55 specify **50 ns** filtered and **300 ns** unfiltered pulse limits in the stated supply range. Resolve pulses around those boundaries. Require zero unexpected NRST assertions and firmware restarts. Record heartbeat, boot counter and reset cause as well as the pin voltage. [PWR] [MCU]

## Bench cases

### BP-A · Unpowered article and harness (B2)

**Requirements** RQ-FAB-001/-003/-007, RQ-MECH-001/-002/-003, RQ-CON-002/-003/-004, RQ-OUT-009/-010, RQ-SRV-001/-003/-004 and ENG-03.  
**Setup** With all sources unplugged and rails discharged, use magnification, calibrated DMM and gauges. Compare revision, populated parts, polarity, critical joints, via-fill records, connector keying, clearance, strain relief and probe access with signed assembly package. Record resistance/diode measurements across supplies and to ground in both polarities after capacitance settles. Map the disconnected harness pin by pin. J2.2 must have no conductor or must be cut and insulated at both ends. Verify the dedicated J3.2 lead to pack star and that only one of J2.1 or J3.1 is fed. In 1S, power the FC through J3 only. Verify J17 and servo header polarity and all auxiliary returns.

**Acceptance, stops and records** Exact drawing and harness match. J2.2 isolation applies to the harness. Its mating board pad is GND. Numeric continuity/isolation and fit tolerances are TBD with D-12 RQ-CON-003, RQ-MECH-001/-002 and V2-16-01. Stop before power at any discrepancy. Keep photos, pin-by-pin continuity, resistance, reference article/fixture ID and fit measurements. [CAD] [REQ] [WIRE] [STAGE]

### BP-B · Current-limited first power, sequencing and reset

**Requirements** ENG-01, RQ-PWR-001/-002/-003/-006/-020/-021/-022/-024, RQ-MCU-005/-006 and RQ-OUT-007/-008.  
**Setup** Use the approved benign setpoint through fused, current-limited J3 with J2/J17/USB and peripherals unplugged. On calibrated scope, DMM and current probe record J3, local VIN, +5V, REG3V3_IN, +3V3, +5V_PORTS, NRST, current and rail order. Repeat USB-only from a protected isolated host/source and measure leakage into VBAT, +5V and +5V_PORTS. Test dual-source transfer only on a signed individually limited fixture. With outputs unloaded into receiver equivalents, identify/program the approved SWD image, check J4 reset and SW1 BOOT separately, and validate reset capture against a deliberate reset.

**Acceptance, stops and records** Correct sequencing and boot, no unintended output, +5V/+3V3 shared screens where energized, and M8 **≤0.8 V** modeled ESC low screen tightened to fitted receiver thresholds and pulse immunity. For USB-only, U3 VIN **>3.9 V** at **4.40 V** VBUS and +3V3 load **≤0.42 A** per RQ-PWR-022. D-12 V2-16-01, RQ-PWR-006/-024 and RQ-OUT-008 must set numeric inrush, idle current, sequence timings, leakage and pulse bounds. Stop at reversed polarity, abnormal rails, heating, back-feed, limiting or unexpected reset/output. Save currents, timings, rail and output traces, reset/boot logs and back-feed measurement. [CAD] [REQ] [STAGE]

### BP-C · ENG-01 minimum-1S start and run (B7)

**Requirements** ENG-01, FIX-003, RQ-PWR-001/-002/-003/-005/-006 and RQ-VER-002.  
**Setup** Use J3 only with current-limited supply, Kelvin DMM, scope and current probe. Use the B7 **100 mΩ** series setup and final approved pack/load/thermal corners. Record source setting, loaded pack-terminal/J3 voltage, sense point, resistance location and actual local U10 VIN. Establish the voltage datum with D-02 and WP08 before running. Discharge between starts. Cold-start at the **3.3 V** approved minimum at the battery under load. In a qualified low-drop fixture characterize **3.0 V at U10 VIN** while VOUT is below **3.0 V**, with measurement guard. Record lowest successful pack-emulator startup and approved battery-side margin trials at **3.2 V** and **3.0 V** separately. Start above the minimum running point and ramp to **2.7 V** battery under full load. Log the battery point where local VIN approaches **2.0 V** under the approved guard.

**Acceptance, stops and records** At qualifying cold start, enabled U10 VIN stays **3.0–16 V** until VOUT reaches **3.0 V**. At **2.7 V** battery running, local VIN stays **2.0–16 V** with shared power/reset screen. Apply the local maker criterion to the boundary characterization. Treat battery-side trials below **3.3 V** as margin characterization under D-02. D-12 RQ-PWR-006/RQ-VER-002 must set approved source/load/temperature, discharge/dwell/repeats and timing. Abort on loss of regulation, unexpected reset or uncontrolled limiting. Save actual source, J3, VIN/VOUT, +3V3, NRST and current traces and record the lowest successful start condition. [DEC] [PWR] [TI-U10] [WIRE]

### BP-D · Minimum-1S servo steps and +5V stability

**Requirements** ENG-01/04, RQ-VER-001/-002, RQ-PWR-003/-005/-006 and RQ-SRV-003/-005.  
**Setup** Feed FC via J3 and servos via a separate BEC/emulator at J17 with the mandatory cap. At **3.3 V** and already running at **2.7 V**, use a calibrated scope/current probe and electronic load to apply repeated servo steps and simultaneous FC load transients. Correlate VBAT_IN, local U10 VIN, +5V, +3V3, NRST, servo V/I and heartbeat. Separately apply the CR-WP02-04 r2 **0.2→1.0 A**, **1 A/µs class** step and release to total +5V load at **2.7 V**, **3.3 V** and **8.4 V**. Account for live board draw. Use an approved breakout on the U10 +5V domain to avoid running the full step through U13.

**Acceptance, stops and records** Running VIN and shared power/reset screen, BP-I servo bounds, and stable recovery without sustained ringing. D-12 RQ-PWR-005/-006/RQ-VER-002 must set waveform tolerance, ringing/overshoot/ripple and settling limits, dwell and repeats. Abort on excursions, overshoot, oscillation, source saturation or reset. Record actual slew/current, rail extrema, ripple/ring frequency and decay, settling, J17 and reset traces. [DEC] [PWR] [TI-U10]

### BP-E · ENG-02 port short at minimum 1S

**Requirements** ENG-02, FIX-001, RQ-PWR-030/-032/-033/-034.  
**Setup** Prove the fused, timed fault fixture against a rated load and run a bounded overload before applying a hard short. At full FC load, J3-only at **3.3 V** and already running at **2.7 V**, short each J7.1, J8.1 and J9.1 separately to its own return. WP02 P4 has **50 ms** model dwell. Use the approved physical counterpart with measured impedance/edge and timed cutoff. Eliminate USB/SWD back-power. Calibrated low-loading scope/current probes capture NRST, +3V3, +5V, REG3V3_IN, local U10 VIN, U13 IN/OUT and branch current, and Q1 input current through assertion, hold, release and recovery. Verify TPS2553/R42 fit. Compare settled current limiting to TI SLVS841G Eq. 1–3 and WP02's **417–526 mA** screen at **56.2 kΩ**.

**Acceptance, stops and records** NRST stays high and the firmware continues running. Enforce shared rails and U10 VIN **2.0–16 V**. U10 recovers from any initial current limiting after U13 responds. D-12 RQ-PWR-032/-033/-034 sets fault edge, loop impedance/dwell and quantitative rail/recovery criteria. Abort on reset, rail loss, excess current, heating or loss of cutoff. Record all synchronized waveforms, selected port, actual fault profile, limiting/recovery, thermal rise/cycling if observable and reset logs. BP-N governs longer exposure. [CAD] [PWR] [TI-U10] [TI-U13]

### BP-F · Hot-plug and electronic load release

**Requirements** RQ-PWR-011/-012/-013/-014/-015/-016 and V2-16-01.  
**Setup** Use a repeatable isolated switching fixture of measured source/lead R/L, bounded contact bounce and current/energy. Start at approved low energy, then test **8.4 V** 2S with qualified lead/load corners and a separate controlled load-release profile. Run the **9.0 V** design stress case only if separately approved. With calibrated short/differential probes and current channel capture J3 VBAT_IN, local U10 VIN, direct Q1 VGS, PC0/U1, +5V, +3V3 and NRST through each event/recovery.

**Acceptance, stops and records** U10 VIN **≤16 V** operating maximum (**20 V** positive abs max), Q1 VGS inside **±12 V** with approved guards, PC0 below the Stage 16 **4.0 V** screen and within device/board limits including negative swing, and shared power/reset screens after initial startup. Compare D1/D10 exposure to fitted TVS waveform/duty ratings. D-12 RQ-PWR-011/-012/-013/-014/-016 and V2-16-01 sets fixture and load profile, PC0 and dynamic guards, recovery and repeats. Stop on an excursion, instrument clipping or limiting before increasing energy. Record fixture R/L, profiles, VGS polarity/extrema, TVS exposure and recovery. [CAD] [STAGE] [TI-U10] [AOS] [TVS] [MCU] [PWR]

### BP-G · Installer-cap presence and source startup (B5)

**Requirements** ENG-04, RQ-SRV-001/-004/-005 and D-04/D-12 option A.  
**Setup** With BEC, pack and external sources unplugged and J17 discharged, inspect the off-board cap, polarity, solder/strain relief and parallel attachment at J17. Check with a calibrated LCR/component tester before fitting or with a lead isolated on a discharged fixture, then reinspect and verify both installed connections. For Panasonic EEUFR1C102, apply its initial **1000 µF ±20%** specification, **800–1200 µF**, at specified test conditions. An in-circuit threshold needs a BEC-disconnected J17 method qualified to discriminate fitted, open and absent cases with instrument excitation, uncertainty and final MLCC network included. B5's **976 µF** threshold was based on a superseded **220 µF** polymer assumption. Rev D uses C15/C16 and C63/C64. Capture bounded BEC startup/inrush and recovery at approved source/temperature/load corners with scope and current probe.

**Acceptance, stops and records** Correct part, polarity, continuity and capacitance under the approved method, and startup inside source, connector and BP-I limits. D-12 RQ-SRV-005 sets inrush/restart guards and any in-circuit diagnostic threshold. Block energization of the fitted configuration if fit or detection is ambiguous. Stop at an inrush guard or unstable BEC and record method, part, tester settings, capacitance uncertainty, images, inrush and recovery. [DEC] [WIRE] [FR] [BANK] [CAD]

### BP-H · ENG-03 J2 currents and signals (B1, B2, B6)

**Requirements** ENG-03, FIX-004, RQ-CON-002/-003/-009/-011/-013 and RQ-SRV-003/-007.  
**Setup** Complete BP-A. Test every retained topology in the signed WP08 matrix. H1 uses J2.1 with J3.1 open. H2 uses J3.1 with J2.1 open. Both have an unwired J2.2 and dedicated **20 AWG** J3.2 lead to pack star, at most **15 cm** per the installation draft [WIRE]. Use J3-only for 1S FC power. Reproduce representative full-throttle electrical load on a guarded emulator or separately authorized absorbed-load fixture. Include late-pack, simultaneous servo demand and the approved punch/bailout windows. B1 uses **≥10 s** representative full load and calibrated true-RMS AC+DC instrumentation or current probe/scope at **≥10×** actual PWM frequency (**≥240 kHz** for the cited **24 kHz** ESC). Log all populated J2 conductors, J3.2 and any approved J18.2 return individually. Scope J2.4/PE7 and J2.5/M1 relative to FC GND, including receiver-end M1 reference and decoded telemetry. Record CUR_SENSE and RPM reference where applicable.

**Acceptance, stops and records** **≤1.00 A RMS** per JST SH contact with qualified **28 AWG** leads, or the actual qualified contact/wire rating. J2.2 must have no conductive harness path. J3.2 and any J18.2 return meet wire, connector and thermal limits. PE7 stays inside the CR screen **−0.30 to +4.00 V** at nominal +3V3 and applicable functional injection limits. M1 meets the WP08 and fitted ESC threshold/timing limits. D-12 RQ-CON-003/-011/-013 and RQ-SRV-007 govern TBD load/ESC bounds and allowed harness combinations. Stop on heating, current limit, signal loss or unintended return. Save harness photos/map, RMS windows, average/peak/drop/temperature, offsets, signal traces/decodes and actual load. [DEC] [WIRE] [JST] [MCU]

### BP-I · ENG-04 fitted installer capacitor (B3)

**Requirements** ENG-04, FIX-002, RQ-SRV-003/-004/-005 and D-12 option A.  
**Setup** Use the BP-G fitted cap and actual qualified servo/BEC combinations. Use a guarded actuator fixture or calibrated load capable of reproducing measured brake energy. Run nominal and late-pack inputs, load/thermal corners, simultaneous loads, repeated fast collective stops, approved stall profiles from BP-K and source-start cases. Include direct battery at J17 only where owner-retained and qualified. Use calibrated scope **≥20 MHz** per B3 and suitable faster capture for any unresolved ringing. Use a short ground spring at J17.2 or an isolated low-inductance differential tip. Synchronize J17, each relevant servo terminal including the farthest, BEC V/I, branch current and NRST.

**Acceptance, stops and records** J17 and loaded terminals stay inside **4.8–8.4 V** narrowed to actual servo/BEC operating and transient limits, with correct function/recovery and BP-D reset behavior when applicable. D-12 RQ-SRV-005 sets supported components, pack/source corners, dwell, load/repeat envelope and guards. Abort at voltage, current, temperature or actuator/fixture guard. Preserve V/I extrema, event durations/spacing, reset and functional logs, branch and aggregate traces. [DEC] [WIRE] [SRV]

### BP-J · ENG-04 installer capacitor missing (B4)

**Requirements** ENG-04, FIX-002, RQ-SRV-004/-005 and D-12 option A.  
**Setup** With sources disconnected and discharged, omit only the installer cap. Retain C15/C16/C63/C64, D6 and the BEC output network. Use a rated dummy/regen fixture qualified against the corrected WP08 predicted peak first. A live servo requires its own rated and bounded approval. Replay the approved BP-I stimuli including repeated stops and bounded stall over the declared fault exposure. Use BP-I instrumentation plus calibrated/validated D6 V/I, local MLCC voltage, branch ripple current and temperature measurements, and pre/post board checks.

**Acceptance, stops and records** Report functional excursions versus BP-I separately from board survivability. Require board function after the declared exposure, each part within voltage/ripple/thermal limits including derating of **25 V** MLCCs, and D6 within its waveform, pulse and duty limits, including initial temperature. Determine D6 peak V/I/power, integrated energy, pulse shape and recurrence. Obtain owner disposition of any servo malfunction or damage risk. The absence of the cap fails BP-G installation acceptance. D-12 RQ-SRV-005 requires the approved exposure, derating, guards, repetition and recovery. Abort at first approached limit or loss of control. Save matched fitted/missing waveforms, comparison to WP08, fault stress and functional records and post-fault disposition. [DEC] [WIRE] [SRV] [BANK] [TVS]

### BP-K · Measure servo stall current and duration

**Requirements** FIX-031, ENG-04, RQ-SRV-003/-005/-007 and D-12 option A.  
**Setup** Obtain exact servo/BEC identities and maker operating, protection and stall limits. Characterize each servo off-board on a fused externally powered guarded torque/restrained-load fixture with calibrated V/I probes, motion/load marker, temperature logging, independent current limit and elapsed-time cutoff. Increase load within approved trial bounds. Intentional stall needs owner-approved restraint, current/time/thermal cutoff and cooldown. Use approved voltage, source and temperature corners. After off-board characterization, use a calibrated emulator and fitted cap to replay per-servo and worst coincident profiles on every qualified shared path, including concurrent unstalled loads. Capture each branch, aggregate J17 supply/return, rail droop and temperatures of path bottlenecks and connectors. Advance to a live combination only when approved bounds hold.

**Acceptance, stops and records** Keep summed demand on each shared segment and branch within the lowest approved continuous path, connector, wiring and BEC budget, BP-I rail limits and signed thermal guards. A proposed above-continuous pulse requires separate qualification. If safe trial limits are UNKNOWN, block that trial and collect maker data and bounded lower-load traces. Stop on cutoff, protection trip, current, elapsed time, rail, thermal or mechanical guard. Record per-servo peak, settled and RMS I with windows and synchronized V/I from onset through stall and recovery, actual stall duration, thermal start/rise, BEC protection trip/restart, allowed and tested recurrence/cooldown, and simultaneous sum/profile. Per-servo/aggregate limits, permissible time, recurrence, cooldown and protection remain **UNKNOWN** under D-12 RQ-SRV-005. Return data to WP06, WP08 and WP01 through WP00. Archived model pulses and layout current screens remain analysis inputs. [SRV] [LAY]

### BP-L · USB enumeration and full-speed eye

**Requirements** ENG-05, FIX-005, RQ-USB-001/-002/-003, RQ-PWR-021/-022/-024 and V2-11-03.  
**Setup** Use approved host/cable and protected, calibrated USB electrical fixture. Exercise both cable orientations, attach/reattach, boot/DFU, configuration and verified log transfer in USB-only and approved battery-plus-USB conditions. With calibrated differential scope/probes, generate the full-speed transmit pattern and apply the USB-IF full-speed device eye mask at the specified fixture reference plane. Record cable/termination, direction, mask ID/revision, de-embedding and modes. Confirm fixture isolation before the approved supply/servo-noise case.

**Acceptance, stops and records** Enumerate at full speed as the expected image, complete transfers without link/reset errors, and meet the applicable USB-IF full-speed mask under the pinned procedure. D-12 RQ-USB-001/-002 and V2-11-03 set TBD test matrix/repeats and CAD tolerances. Retain ENG-05 **90 Ω** single-layer routing and U2 placement acceptance via layout/stackup evidence. Stop on reset, back-feed, overcurrent or invalid capture. Save host logs, scope raw eye/mask report and supply conditions. [DEC] [REQ] [USB] [LAY]

### BP-M · C12/U3 ripple after the move

**Requirements** RQ-PWR-020/-021/-022/-024/-033, ENG-02 and V2-16-01.  
**Setup** Use calibrated low-inductance differential measurements of U3.3–U3.4 and C12.1–C12.2 with synchronized local and MCU +3V3 and NRST. Capture steady ripple in a defined bandwidth and separate full-bandwidth spikes/recovery. Measure probe noise first. Test J3 power at minimum running and normal/full input, USB-only including **4.40 V** VBUS at approved loads, idle/light/high loads, approved source transfer, servo/+5V steps and port-short corners. Correlate local ground difference, input dips, output ripple/buck behavior and dropout/reset. WP06 and WP02 report C12.2–U3.4 pad-centre spacing of **5.93 mm**, formerly **1.83 mm**. The return now uses vias and planes. Its routed length is UNKNOWN. Diodes p. 15 calls for close VIN bypass and good GND via connection.

**Acceptance, stops and records** Established U3 VIN stays **3.8–32 V** per maker and **>3.9 V** at the RQ-PWR-022 USB corner. Use shared +3V3/reset screen. D-12 RQ-PWR-022/-033 and V2-16-01 set peak-to-peak VIN and output ripple, spike/settling, bandwidth/window and load limits. Stop on excursions, reset, unexplained ringing or probe/fixture artifacts. Save paired local and remote waveforms, bandwidth, exact probe positions, extrema, ripple and settling. WP02 has routed CR-WP02-06 for layout correction. Use the board hash for every run and repeat applicable BP-B/D/E/F/L/M and any affected thermal/RF checks on the changed candidate under GOV-006. Layout disposition remains with WP06/WP00. [CAD] [REQ] [DI-U3] [LAY]

### BP-N · G3 thermal envelope

**Requirements** FIX-026 (V2-09-01), historical REQ-THM-001, RQ-PWR-001/-003/-006/-032, RQ-CON-011 and RQ-SRV-005.  
**Setup** Use the approved mounting, enclosure, clearances, harness and orientation in a calibrated ambient/airflow setup. Cover approved ambient/minimum airflow, highest sustained FC load at minimum 1S startup and running, **8.4 V** 2S, applicable heli load and bounded hot-board U13 short. Start with BP-E exposure, extending only with signed thermal/current/energy guards. WP02 proposed **30 min** soak and **60 s** short, subject to exposure/steady-state approval. Use calibrated fine-wire thermocouples or an emissivity-referenced IR camera. Capture ambient and case tops of U10, Q1, L1 and U13, Q1 lead if applicable, J2 contact vicinity, J17/shared copper and harness. Synchronize temperature, loss, power rails and reset evidence.

**Acceptance, stops and records** U10 junction estimate including uncertainty stays **−40 to +125 °C** with approved method and calculated loss. Q1 stays within the approved derated junction and SOA limits inside AOS **150 °C** abs max. Apply exact part and conductor limits to monitored nodes. D-12 FIX-026/REQ-THM-001 sets usable ambient/airflow, duty, thermal stabilization, fault exposure, uncertainty and operating margins. Abort on approach to approved temperature/current/rail guard, continued rise or reset. Save measurements, loss/temperature histories, fixture/mount photos and junction-estimation basis and uncertainty. [DEC] [PWR] [TI-U10] [AOS] [THERM]

### BP-O · RF bind and bench range

**Requirements** ENG-06 correlation, FIX-006, RQ-RF-001/-005/-006/-008/-011/-012/-013/-015, RQ-FW-003 and V2-11-03.  
**Setup** Bind stationary board using approved transmitter, protocol, WP07 bench build and J16 antenna with drive outputs isolated. Exercise command and telemetry to a logger. Step calibrated attenuation in an RF shielded setup or use fixed approved line-of-sight bench positions with documented orientation, path and interference. Use a calibrated attenuator/power meter or spectrum analyzer to characterize the setup. Repeat selected polarizations, battery/load noise conditions and link-loss/recovery, with reference-fixture repeatability check. Check Y2 function with buffered or low-loading method as approved.

**Acceptance, stops and records** Correct bind and data, and approved packet-loss/link-margin or bench-distance limits. D-12 RQ-RF-015 sets distance/attenuation, observation time, orientation, protocol/power, packet-loss and recovery limits. Retain separate ENG-06 CAD keep-out and fence acceptance. Stop on fixture/antenna damage, invalid RF conditions or unintended output. Record protocol, firmware, path loss/distance, orientation, frame loss/RSSI/recovery and RF logs. [REQ] [LAY] [RF]

### BP-P · Gyro bias with leads plugged and unplugged

**Requirements** FIX-017, V2-12-01/V2-09-03, RQ-SNS-001/-002 and D-12 V2-16-01 lead disposition.  
**Setup** Hold the unarmed article level and stationary with controlled mount and approved lead strain relief. Use raw gyro logging with pinned firmware, calibrated temperature logger and a calibrated force gauge when evaluating harness force. Disable re-zero and automatic bias correction. Compare stabilized raw gyro data unplugged, plugged/routed as installed, then unplugged again. Move cables only unpowered, return to the same thermal state and keep mounting and orientation fixed. Repeat at approved harness and thermal corners and exercise **≥8 kHz** operation where applicable. If included in the oscillator matrix check HSE with an approved buffered/low-loading method.

**Acceptance, stops and records** Meet approved per-axis bias shift, drift/noise and sample-loss limits, and specified sample rate. D-12 FIX-017/RQ-SNS-001/-002 and V2-16-01 sets bias, matched temperature, window, repetitions and harness force/displacement. Exact HSE/Y2 acceptance follows RQ-MCU-003/RQ-RF-006 and approved maker data. Stop on mount movement, excessive lead/connector strain, unmatched temperatures or invalid samples. Save raw data, axis means/deltas, rate/noise and thermal history, routing photos and fixture settings. [REQ] [LAY] [STAGE]

### BP-Q · Firmware input correlation on first article

**Requirements** FIX-011, RQ-FW-001, RQ-SNS-001/-004/-005/-008 and RQ-RF-001.  
**Setup** With outputs isolated, use the identified WP07 builds and fitted variants. Probe PC4, PE12, PE10 and CC2500 GDO2 with a calibrated high-impedance scope or logic analyzer while exercising the corresponding gyro, BMP390, fitted magnetometer and RF functions. Correlate pin events with the firmware log. For each target, follow the documented polling or interrupt mode and applicable fitted/DNP behavior from WP07.

**Acceptance, stops and records** Events and functional responses match the approved WP07 per-target map. Any unsupported interrupt features and their rationale must match the verified capability matrix. Apply the D-12 RQ-FW-001/FIX-011 functional test profile, including any TBD stimulus and timing bounds. Stop on unexpected output, loading of signal pins or reset. Preserve configuration/binary hash, pin traces and logs of interrupt/data behavior. [CAD] [REQ] [RF]

## Evidence and sign-off

Retain an individual record per case for approval and source revisions, operators, article and configuration, fixture/calibration, environmental and load conditions, raw streams and screenshots, per-criterion value with uncertainty, disposition, missed corners and retest conditions. Hash raw data and binaries and record command/exit code. Send FIX-031 data through WP00 to WP06/WP08/WP01. Keep owner approval, peer check and formal D-13 review distinct.

| Candidate simulation input | Matching bench cases |
|---|---|
| WP02 P1 cold start and P2 running ramp | BP-C |
| WP02 P3 minimum-1S servo steps, plus mandatory physical +5V load-step stability | BP-D, BP-I |
| WP02 P4 per-port fault at 1S | BP-E, BP-N |
| WP02 P6 2S hot-plug, including the increased-inductance corner | BP-F. Bound and measure physical fixture R/L before declaring coverage of the modeled lead case. |
| WP02 P7 2S servo regression and WP03 fitted/missing and source-start matrix | BP-G, BP-I, BP-J and BP-K |
| WP03 H1/H2 current and signal cases | BP-A and BP-H for each owner-retained topology |
| WP02 P5 historical TPS2051C comparison and WP03 H0/archived same-pack 1S cases | Archived comparison inputs. Candidate hardware uses TPS2553, approved J2.2-open harnesses and an independent 1S servo source. |

Matrix sources are [PWR], [WIRE], [SRV] and [DEC]. Compare the actual corrected WP08 case list with this map before approval and add physical conditions for any additional mandatory candidate corners.

## Source key

- **[DEC]** Program `DECISIONS.md` through the wave-4 freeze and `records/WP03/DR-D-12.md`, owner option A.
- **[CAD]** Frozen KiCad board, BOM and WP05 netlist pinned in `records/WP10/SOURCES_w4.md`, WP00 `REVIEW_board_w3_r2.md` and its r3 correction, and WP09 `CR-WP09-01_zone_refill_pofv.md`.
- **[REQ]** Frozen [requirements register](../requirements/REQUIREMENTS.md) identifiers read with the owner amendments. Use the WP01 final signed revision at execution. Program `SPECIFICATION.md` §3 defines ENG targets.
- **[STAGE]** VR-20261207-001 `stages/16_Bringup_Test_Plan/codex/result.md` and stage 09 Codex thermal/strain findings.
- **[PWR]** WP02 `CR-WP02-01_r2_WP05_U10_U13_Q1_D7.md`, `CR-WP02-03_r2_WP08_power_sims.md` P1–P7, and `CR-WP02-04_r2_docs_min_battery.md` item 8.
- **[WIRE]** WP03 `CR-WP03-04_r2_WP10_bench_checks.md` B1–B7 and `CR-WP03-03_r3_WP08_heli_cases.md`. Harness details are in the frozen [installation draft](../INSTALL-HELI.md), with [DEC] and [BANK] controlling the superseded capacitor detail.
- **[SRV]** WP03 `DR-D-12.md`, `ANS-WP06-Q-02.md` and `CR-WP03-03_r3_WP08_heli_cases.md`. **[BANK]** WP03 `CR-WP03-06_MLCC_servo_bulk.md` and Samsung CL31A226KAHNNNE exact-part sheet, issued 2024-05-09, p. 1 §§A–B.
- **[LAY]** WP06 `HANDOFF_r2.md`, `FIX-031_r1.md` and `evidence/S09/S09_measure.txt`, plus WP02 `FIX-006_WP02_layout_assessment_w4.md` and `CR-WP02-06.md`. **[THERM]** WP10 `FIX-026_w4.md` and WP02 `FIX-026_thermal_inputs_r1.md`.
- **[TI-U10]** TI TPS63070x SLVSC58B, March 2019, §§6, 7.1, 7.3–7.5, 8.5 and RNM0015A drawing. [TI datasheet](https://www.ti.com/lit/ds/symlink/tps63070.pdf)
- **[TI-U13]** TI TPS2552/TPS2553 SLVS841G, October 2026, §§6.3, 6.5, 8.5.1 Eq. 1–3. [TI datasheet](https://www.ti.com/lit/ds/symlink/tps2553.pdf)
- **[DI-U3]** Diodes AP63200/AP63201/AP63203/AP63205 DS41326 Rev. 3-2, pp. 4–5, 15. [Diodes datasheet](https://www.diodes.com/datasheet/download/AP63200-AP63201-AP63203-AP63205.pdf)
- **[MCU]** ST STM32H743 DS12110 Rev 11, Tables 11, 49, 50 and 55. [ST datasheet](../../datasheets/ST-STM32H743VI.pdf)
- **[AOS]** AOS AO3401A Rev 3.1, Dec 2023, pp. 1–2 and SOA curves/notes. [AOS datasheet](https://www.aosmd.com/res/datasheets/AO3401A.pdf)
- **[TVS]** Littelfuse SMF Series rev. JC, 2023-11-02, pp. 1–4. [Littelfuse datasheet](https://www.littelfuse.com/assetdocs/tvs-diodes-smf-datasheet?assetguid=7eb8a5b6-bdd0-4561-8f19-0c3cc6f9b2af)
- **[JST]** JST SH eSH catalogue, printed revision UNKNOWN, June 2025 manufacturer upload, p. 1. [JST catalogue](https://www.jst.com/wp-content/uploads/2025/06/eSH.pdf)
- **[FR]** Panasonic FR-A Series, 2025-09-01, performance specification and Standard Products p. 4. [Panasonic datasheet](https://industrial.panasonic.com/cdbs/www-data/pdf/RDF0000/ABA0000C1259.pdf)
- **[USB]** USB 2.0 Specification rev. 2.0 §§7.1.2 and 9, and USB-IF Full and Low Speed Electrical and Interoperability Compliance Test Procedure. Pin the applicable procedure revision/mask in the approved fixture worksheet.
- **[RF]** Frozen [SPEC](../SPEC.md) RF section, TI CC2500 SWRS040C physical-layer specifications and approved WP07 protocol capability. [TI datasheet](https://www.ti.com/lit/ds/symlink/cc2500.pdf)
