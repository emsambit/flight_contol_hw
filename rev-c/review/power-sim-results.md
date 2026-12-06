# FC-01 Rev C power-path simulation (KiCad 10 ngspice)

Design: branch rev-c-fab (40 x 40 mm, J17 = separate servo supply). Copper from the routed board (`copper_fab.json`, JLC stackup, tracks and vias only: the In4 VBAT_IN strip and the SERVO_V pours are not credited).

## hotplug_2s

2S full (8.4 V) plugged in through 0.3 uH leads, 50 ns edge

| Check | Value | Limit | Result |
|---|---|---|---|
| TPS63061 abs max VIN 17 V | 8.778 | < 17.0 | PASS |
| TPS63061 recommended max VIN 12 V | 8.778 | < 12.0 | PASS |
| AO3401A VGS abs max +-12 V | -8.383 | > -12.0 | PASS |
| AO3401A VDS -30 V | 1.349 | < 30.0 | PASS |
| +5V overshoot (5 V peripherals) | 5.175 | < 5.5 | PASS |

Measured: vgs_q1_min_V = -8.383, vds_q1_max_V = 1.349, vbat_u10_peak_V = 8.778, p5v_peak_V = 5.175, vin_j3_peak_V = 9.023

## hotplug_2s_1uH

2S full (8.4 V) through 1 uH bench leads (long wires), 50 ns edge

| Check | Value | Limit | Result |
|---|---|---|---|
| TPS63061 abs max VIN 17 V | 8.846 | < 17.0 | PASS |
| TPS63061 recommended max VIN 12 V | 8.846 | < 12.0 | PASS |
| AO3401A VGS abs max +-12 V | -8.438 | > -12.0 | PASS |
| AO3401A VDS -30 V | 1.131 | < 30.0 | PASS |
| +5V overshoot (5 V peripherals) | 5.175 | < 5.5 | PASS |

Measured: vgs_q1_min_V = -8.438, vds_q1_max_V = 1.131, vbat_u10_peak_V = 8.846, p5v_peak_V = 5.175, vin_j3_peak_V = 9.173

## coldstart_1s_min

Cold start on a 1S cell at the 2.8 V design floor, Rint 100 mOhm, full FC load

| Check | Value | Limit | Result |
|---|---|---|---|
| +3V3 >= 3.0 V (SD card 2.7 V min, sensors; ~10 % rail) | 3.294 | > 3.0 | PASS |
| +5V >= 4.5 V for receiver / GPS | 4.999 | > 4.5 | PASS |
| AP63203 VIN above its UVLO (3.7 V max rising) | 4.977 | > 3.7 | PASS |
| TPS63061 VIN >= 2.5 V (rated range) | 2.498 | > 2.5 | **FAIL** |

Measured: vgs_q1_min_V = -2.677, vds_q1_max_V = 0.849, vbat_u10_peak_V = 2.676, p5v_peak_V = 5.165, vbat_u10_min_V = 2.498, p5v_min_V = 4.999, p5v_u3_min_V = 4.977, p3v3_min_V = 3.294, p3v3_settled_V = 3.296, servo_min_V = None, ibat_peak_A = 1.401, p_vbatin_copper_peak_W = 0.039, p3v3_up_ms = 3.766

## servo_1s

1S at 3.0 V (Rint 60 mOhm). Servos (3 x 4 A steps, then a 6 A stall) on HV servos wired from the same pack to J17 by their own leads; the FC feeds from J3

| Check | Value | Limit | Result |
|---|---|---|---|
| +3V3 >= 3.0 V (SD card 2.7 V min, sensors; ~10 % rail) | 3.294 | > 3.0 | PASS |
| +5V >= 4.5 V for receiver / GPS | 4.999 | > 4.5 | PASS |
| AP63203 VIN above its UVLO (3.7 V max rising) | 4.977 | > 3.7 | PASS |
| TPS63061 VIN >= 2.5 V (rated range) | 2.375 | > 2.5 | **FAIL** |
| I^2R in the shared 0.4 mm VBAT_IN track | 0.061 | < 0.5 | PASS |

Measured: vgs_q1_min_V = -2.915, vds_q1_max_V = 0.905, vbat_u10_peak_V = 2.918, p5v_peak_V = 5.167, vbat_u10_min_V = 2.375, p5v_min_V = 4.999, p5v_u3_min_V = 4.977, p3v3_min_V = 3.294, p3v3_settled_V = 3.296, servo_min_V = 2.399, ibat_peak_A = 1.759, p_vbatin_copper_peak_W = 0.061, p3v3_up_ms = 3.755

## servo_2s

2S at 7.0 V (Rint 80 mOhm). Same servo profile, servos on J17 from the same pack

| Check | Value | Limit | Result |
|---|---|---|---|
| +3V3 >= 3.0 V (SD card 2.7 V min, sensors; ~10 % rail) | 3.294 | > 3.0 | PASS |
| +5V >= 4.5 V for receiver / GPS | 4.999 | > 4.5 | PASS |
| AP63203 VIN above its UVLO (3.7 V max rising) | 4.977 | > 3.7 | PASS |
| TPS63061 VIN >= 2.5 V (rated range) | 6.431 | > 2.5 | PASS |
| I^2R in the shared 0.4 mm VBAT_IN track | 0.019 | < 0.5 | PASS |

Measured: vgs_q1_min_V = -6.967, vds_q1_max_V = 1.118, vbat_u10_peak_V = 6.987, p5v_peak_V = 5.175, vbat_u10_min_V = 6.431, p5v_min_V = 4.999, p5v_u3_min_V = 4.977, p3v3_min_V = 3.294, p3v3_settled_V = 3.296, servo_min_V = 6.320, ibat_peak_A = 0.986, p_vbatin_copper_peak_W = 0.019, p3v3_up_ms = 3.737
