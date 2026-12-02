# FC-01 Rev B power-path simulation results

Engine: KiCad 10 ngspice (ngspice.dll + XSPICE digital.cm), driven by `run_power_sim.py`.
Model: `ap63203_behav.lib` is a behavioural model built from the AP63203 datasheet, not a vendor model. See the assumptions in its header.

## Input damping comparison (hot-plug)

| option | VIN_5V peak, 5.5 V / 2 uH | VIN_5V peak, 5.0 V / 1 uH | bench inrush peak, 5.5 V / 5.0 V |
|---|---|---|---|
| `none`: Rev B as drawn (C12 10 uF MLCC only) | 7.71 V | 6.26 V | 6.6 A / 7.5 A |
| `rc22`: RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603 | 5.44 V | 4.77 V | 7.8 A / 8.3 A |
| `el47`: 47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH) | 5.24 V | 4.73 V | 8.3 A / 8.6 A |
| `poly100`: 100 uF 16 V polymer on VIN_5V (ESR ~30 mOhm) | 5.23 V | 4.72 V | 14.1 A / 13.7 A |
| `tvs`: SMAJ5.0A-class TVS on VIN_5V (no extra capacitance) | 7.06 V | 6.26 V | 6.6 A / 7.5 A |
| `el47_bench`: 47 uF 16 V aluminium electrolytic at J5 on BENCH_5V (before F1/D3) | 6.05 V | 5.08 V | 12.2 A / 12.9 A |

## Regulation with and without damping

| scenario | buck_3v3_mean_V | buck_3v3_ripple_mVpp | mcu_3v3_min_burst_V | esp_3v3_min_burst_V | vin_5v_min_burst_V | vin_peak_V | ibench_peak_A | bench_V_at_3v3_minus3pct | bench_V_at_uvlo_off |
|---|---|---|---|---|---|---|---|---|---|
| nominal | 3.3 | 5.038 | 3.274 | 3.267 | 4.514 | 6.264 | 7.487 | - | - |
| worst | 3.3 | 6.428 | 3.269 | 3.266 | 4.05 | 5.442 | 4.768 | - | - |
| brownout | 3.3 | 5.038 | - | - | - | 6.264 | 7.487 | 4.033 | 3.473 |
| nominal_rc22 | 3.3 | 6.968 | 3.273 | 3.266 | 4.539 | 4.771 | 8.341 | - | - |
| nominal_el47 | 3.3 | 6.367 | 3.274 | 3.268 | 4.538 | 4.755 | 8.612 | - | - |
| worst_rc22 | 3.3 | 6.241 | 3.268 | 3.266 | 4.085 | 4.519 | 5.38 | - | - |
| worst_el47 | 3.3 | 6.981 | 3.27 | 3.267 | 4.085 | 4.502 | 5.589 | - | - |
| brownout_rc22 | 3.3 | 6.968 | - | - | - | 4.771 | 8.341 | 4.031 | 3.471 |
| brownout_el47 | 3.3 | 6.367 | - | - | - | 4.755 | 8.612 | 4.026 | 3.466 |

## nominal: 5.00 V bench hot-plugged, typical loads, two Wi-Fi TX bursts

| quantity | value |
|---|---|
| buck_enable_ms | 0.01507 |
| v33_reach_3.27_ms | 3.979 |
| vin_peak_V | 6.264 |
| ibench_peak_A | 7.487 |
| il_peak_A | 0.9371 |
| v33_overshoot_V | 3.303 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 5.038 |
| mcu_3v3_mean_V | 3.297 |
| mcu_3v3_ripple_mVpp | 4.423 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 4.168 |
| vin_5v_mean_V | 4.62 |
| ibench_mean_A | 0.1997 |
| d3_drop_V | 0.3379 |
| shunt_mV | 9.986 |
| il_ripple_mApp | 381.3 |
| esp_3v3_min_burst_V | 3.267 |
| mcu_3v3_min_burst_V | 3.274 |
| v33_max_burst_V | 3.322 |
| vin_5v_min_burst_V | 4.514 |
| ibench_burst_A | 0.4434 |
| shunt_mV_burst_peak | 22.17 |
| recovery_after_TX_edge_us | 0 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| mcu_3v3_min_burst_V | 3.274 | >= 3.2 | PASS | 3V3 -3 % during Wi-Fi TX (design target) |
| esp_3v3_min_burst_V | 3.267 | >= 3.0 | PASS | ESP32-C3 VDD min 3.0 V |
| v33_overshoot_V | 3.303 | <= 3.4 | PASS | start-up overshoot (design target) |
| v33_max_burst_V | 3.322 | <= 3.4 | PASS | load-release overshoot (design target) |
| vin_5v_min_burst_V | 4.514 | >= 3.8 | PASS | AP63203 recommended VIN min 3.8 V |
| il_peak_A | 0.9371 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.1997 | <= 1.1 | PASS | F1 hold current 1.1 A |
| ibench_burst_A | 0.4434 | <= 1.1 | PASS | F1 hold current 1.1 A |
| shunt_mV_burst_peak | 22.17 | <= 81.92 | PASS | INA226 shunt full scale 81.92 mV |
| vin_peak_V | 6.264 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![nominal](nominal.svg)

## worst: 4.75 V bench, hot MCU (85 C max), high-R fuse, worst UVLO/ilim, TX bursts

| quantity | value |
|---|---|
| buck_enable_ms | 0.01626 |
| v33_reach_3.27_ms | 3.98 |
| vin_peak_V | 5.442 |
| ibench_peak_A | 4.768 |
| il_peak_A | 0.9396 |
| v33_overshoot_V | 3.303 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.428 |
| mcu_3v3_mean_V | 3.294 |
| mcu_3v3_ripple_mVpp | 5.977 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 5.761 |
| vin_5v_mean_V | 4.216 |
| ibench_mean_A | 0.4233 |
| d3_drop_V | 0.3656 |
| shunt_mV | 21.16 |
| il_ripple_mApp | 307.2 |
| esp_3v3_min_burst_V | 3.266 |
| mcu_3v3_min_burst_V | 3.269 |
| v33_max_burst_V | 3.322 |
| vin_5v_min_burst_V | 4.05 |
| ibench_burst_A | 0.7109 |
| shunt_mV_burst_peak | 35.54 |
| recovery_after_TX_edge_us | 0 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| mcu_3v3_min_burst_V | 3.269 | >= 3.2 | PASS | 3V3 -3 % during Wi-Fi TX (design target) |
| esp_3v3_min_burst_V | 3.266 | >= 3.0 | PASS | ESP32-C3 VDD min 3.0 V |
| v33_overshoot_V | 3.303 | <= 3.4 | PASS | start-up overshoot (design target) |
| v33_max_burst_V | 3.322 | <= 3.4 | PASS | load-release overshoot (design target) |
| vin_5v_min_burst_V | 4.05 | >= 3.8 | PASS | AP63203 recommended VIN min 3.8 V |
| il_peak_A | 0.9396 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.4233 | <= 1.1 | PASS | F1 hold current 1.1 A |
| ibench_burst_A | 0.7109 | <= 1.1 | PASS | F1 hold current 1.1 A |
| shunt_mV_burst_peak | 35.54 | <= 81.92 | PASS | INA226 shunt full scale 81.92 mV |
| vin_peak_V | 5.442 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![worst](worst.svg)

## brownout: bench ramps 5.0 V -> 3.0 V after start-up (typical loads) to find dropout and UVLO

| quantity | value |
|---|---|
| buck_enable_ms | 0.01507 |
| v33_reach_3.27_ms | 3.979 |
| vin_peak_V | 6.264 |
| ibench_peak_A | 7.487 |
| il_peak_A | 0.9371 |
| v33_overshoot_V | 3.303 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 5.038 |
| mcu_3v3_mean_V | 3.297 |
| mcu_3v3_ripple_mVpp | 4.423 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 4.168 |
| vin_5v_mean_V | 4.62 |
| ibench_mean_A | 0.1997 |
| d3_drop_V | 0.3379 |
| shunt_mV | 9.986 |
| il_ripple_mApp | 381.3 |
| bench_V_at_3v3_minus3pct | 4.033 |
| vin_5v_at_3v3_minus3pct | 3.632 |
| bench_V_at_uvlo_off | 3.473 |
| vin_5v_at_uvlo_off | 3.086 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| v33_overshoot_V | 3.303 | <= 3.4 | PASS | start-up overshoot (design target) |
| il_peak_A | 0.9371 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.1997 | <= 1.1 | PASS | F1 hold current 1.1 A |
| vin_peak_V | 6.264 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![brownout](brownout.svg)

## hotplug: 5.5 V supply hot-plugged with 2 uH leads (input inrush / ringing)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01558 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 7.714 |
| ibench_peak_A | 6.629 |
| il_peak_A | 1.062 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 1.062 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 7.714 | <= 6.3 | **FAIL** | C12 rating if 6.3 V part (check BOM) |

![hotplug](hotplug.svg)

## hp55_none: hot-plug 5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads; Rev B as drawn (C12 10 uF MLCC only)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01558 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 7.714 |
| ibench_peak_A | 6.629 |
| il_peak_A | 1.062 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 1.062 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 7.714 | <= 6.3 | **FAIL** | C12 rating if 6.3 V part (check BOM) |

![hp55_none](hp55_none.svg)

## hp50_none: hot-plug 5.0 V step, 1 us edge, 30 mOhm + 1 uH leads; Rev B as drawn (C12 10 uF MLCC only)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01507 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 6.264 |
| ibench_peak_A | 7.487 |
| il_peak_A | 0.937 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.937 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 6.264 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp50_none](hp50_none.svg)

## hp55_rc22: hot-plug 5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads; RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603

| quantity | value |
|---|---|
| buck_enable_ms | 0.0177 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 5.437 |
| ibench_peak_A | 7.807 |
| il_peak_A | 0.8745 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.8745 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 5.437 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp55_rc22](hp55_rc22.svg)

## hp50_rc22: hot-plug 5.0 V step, 1 us edge, 30 mOhm + 1 uH leads; RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603

| quantity | value |
|---|---|
| buck_enable_ms | 0.0169 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 4.771 |
| ibench_peak_A | 8.341 |
| il_peak_A | 0.7757 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.7757 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 4.771 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp50_rc22](hp50_rc22.svg)

## hp55_el47: hot-plug 5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads; 47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01966 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 5.235 |
| ibench_peak_A | 8.318 |
| il_peak_A | 0.7236 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.7236 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 5.235 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp55_el47](hp55_el47.svg)

## hp50_el47: hot-plug 5.0 V step, 1 us edge, 30 mOhm + 1 uH leads; 47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH)

| quantity | value |
|---|---|
| buck_enable_ms | 0.02397 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 4.733 |
| ibench_peak_A | 8.612 |
| il_peak_A | 0.6589 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.6589 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 4.733 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp50_el47](hp50_el47.svg)

## hp55_poly100: hot-plug 5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads; 100 uF 16 V polymer on VIN_5V (ESR ~30 mOhm)

| quantity | value |
|---|---|
| buck_enable_ms | 0.04083 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 5.225 |
| ibench_peak_A | 14.12 |
| il_peak_A | 0.6814 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.6814 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 5.225 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp55_poly100](hp55_poly100.svg)

## hp50_poly100: hot-plug 5.0 V step, 1 us edge, 30 mOhm + 1 uH leads; 100 uF 16 V polymer on VIN_5V (ESR ~30 mOhm)

| quantity | value |
|---|---|
| buck_enable_ms | 0.04758 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 4.718 |
| ibench_peak_A | 13.74 |
| il_peak_A | 0.6714 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.6714 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 4.718 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp50_poly100](hp50_poly100.svg)

## hp55_tvs: hot-plug 5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads; SMAJ5.0A-class TVS on VIN_5V (no extra capacitance)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01558 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 7.063 |
| ibench_peak_A | 6.629 |
| il_peak_A | 1.037 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 1.037 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 7.063 | <= 6.3 | **FAIL** | C12 rating if 6.3 V part (check BOM) |

![hp55_tvs](hp55_tvs.svg)

## hp50_tvs: hot-plug 5.0 V step, 1 us edge, 30 mOhm + 1 uH leads; SMAJ5.0A-class TVS on VIN_5V (no extra capacitance)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01507 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 6.264 |
| ibench_peak_A | 7.487 |
| il_peak_A | 0.937 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.937 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 6.264 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp50_tvs](hp50_tvs.svg)

## hp55_el47_bench: hot-plug 5.5 V step, 0.2 us edge, 20 mOhm + 2 uH leads; 47 uF 16 V aluminium electrolytic at J5 on BENCH_5V (before F1/D3)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01891 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 6.048 |
| ibench_peak_A | 12.23 |
| il_peak_A | 0.7291 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.7291 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 6.048 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp55_el47_bench](hp55_el47_bench.svg)

## hp50_el47_bench: hot-plug 5.0 V step, 1 us edge, 30 mOhm + 1 uH leads; 47 uF 16 V aluminium electrolytic at J5 on BENCH_5V (before F1/D3)

| quantity | value |
|---|---|
| buck_enable_ms | 0.01742 |
| v33_reach_3.27_ms | None |
| vin_peak_V | 5.075 |
| ibench_peak_A | 12.91 |
| il_peak_A | 0.7382 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| il_peak_A | 0.7382 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| vin_peak_V | 5.075 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![hp50_el47_bench](hp50_el47_bench.svg)

## nominal_rc22: 5.00 V bench hot-plugged, typical loads, two Wi-Fi TX bursts; RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603

| quantity | value |
|---|---|
| buck_enable_ms | 0.0169 |
| v33_reach_3.27_ms | 3.982 |
| vin_peak_V | 4.771 |
| ibench_peak_A | 8.341 |
| il_peak_A | 0.6602 |
| v33_overshoot_V | 3.302 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.968 |
| mcu_3v3_mean_V | 3.298 |
| mcu_3v3_ripple_mVpp | 6.621 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 6.465 |
| vin_5v_mean_V | 4.62 |
| ibench_mean_A | 0.1995 |
| d3_drop_V | 0.3379 |
| shunt_mV | 9.977 |
| il_ripple_mApp | 259.1 |
| esp_3v3_min_burst_V | 3.266 |
| mcu_3v3_min_burst_V | 3.273 |
| v33_max_burst_V | 3.322 |
| vin_5v_min_burst_V | 4.539 |
| ibench_burst_A | 0.4107 |
| shunt_mV_burst_peak | 20.53 |
| recovery_after_TX_edge_us | 0 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| mcu_3v3_min_burst_V | 3.273 | >= 3.2 | PASS | 3V3 -3 % during Wi-Fi TX (design target) |
| esp_3v3_min_burst_V | 3.266 | >= 3.0 | PASS | ESP32-C3 VDD min 3.0 V |
| v33_overshoot_V | 3.302 | <= 3.4 | PASS | start-up overshoot (design target) |
| v33_max_burst_V | 3.322 | <= 3.4 | PASS | load-release overshoot (design target) |
| vin_5v_min_burst_V | 4.539 | >= 3.8 | PASS | AP63203 recommended VIN min 3.8 V |
| il_peak_A | 0.6602 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.1995 | <= 1.1 | PASS | F1 hold current 1.1 A |
| ibench_burst_A | 0.4107 | <= 1.1 | PASS | F1 hold current 1.1 A |
| shunt_mV_burst_peak | 20.53 | <= 81.92 | PASS | INA226 shunt full scale 81.92 mV |
| vin_peak_V | 4.771 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![nominal_rc22](nominal_rc22.svg)

## nominal_el47: 5.00 V bench hot-plugged, typical loads, two Wi-Fi TX bursts; 47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH)

| quantity | value |
|---|---|
| buck_enable_ms | 0.02397 |
| v33_reach_3.27_ms | 3.987 |
| vin_peak_V | 4.755 |
| ibench_peak_A | 8.612 |
| il_peak_A | 0.747 |
| v33_overshoot_V | 3.303 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.367 |
| mcu_3v3_mean_V | 3.297 |
| mcu_3v3_ripple_mVpp | 5.743 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 5.402 |
| vin_5v_mean_V | 4.62 |
| ibench_mean_A | 0.1998 |
| d3_drop_V | 0.3379 |
| shunt_mV | 9.991 |
| il_ripple_mApp | 414.8 |
| esp_3v3_min_burst_V | 3.268 |
| mcu_3v3_min_burst_V | 3.274 |
| v33_max_burst_V | 3.322 |
| vin_5v_min_burst_V | 4.538 |
| ibench_burst_A | 0.4099 |
| shunt_mV_burst_peak | 20.5 |
| recovery_after_TX_edge_us | 0 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| mcu_3v3_min_burst_V | 3.274 | >= 3.2 | PASS | 3V3 -3 % during Wi-Fi TX (design target) |
| esp_3v3_min_burst_V | 3.268 | >= 3.0 | PASS | ESP32-C3 VDD min 3.0 V |
| v33_overshoot_V | 3.303 | <= 3.4 | PASS | start-up overshoot (design target) |
| v33_max_burst_V | 3.322 | <= 3.4 | PASS | load-release overshoot (design target) |
| vin_5v_min_burst_V | 4.538 | >= 3.8 | PASS | AP63203 recommended VIN min 3.8 V |
| il_peak_A | 0.747 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.1998 | <= 1.1 | PASS | F1 hold current 1.1 A |
| ibench_burst_A | 0.4099 | <= 1.1 | PASS | F1 hold current 1.1 A |
| shunt_mV_burst_peak | 20.5 | <= 81.92 | PASS | INA226 shunt full scale 81.92 mV |
| vin_peak_V | 4.755 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![nominal_el47](nominal_el47.svg)

## worst_rc22: 4.75 V bench, hot MCU (85 C max), high-R fuse, worst UVLO/ilim, TX bursts; RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603

| quantity | value |
|---|---|
| buck_enable_ms | 0.02627 |
| v33_reach_3.27_ms | 3.991 |
| vin_peak_V | 4.519 |
| ibench_peak_A | 5.38 |
| il_peak_A | 0.88 |
| v33_overshoot_V | 3.302 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.241 |
| mcu_3v3_mean_V | 3.294 |
| mcu_3v3_ripple_mVpp | 5.984 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 5.847 |
| vin_5v_mean_V | 4.217 |
| ibench_mean_A | 0.4233 |
| d3_drop_V | 0.3656 |
| shunt_mV | 21.16 |
| il_ripple_mApp | 176.5 |
| esp_3v3_min_burst_V | 3.266 |
| mcu_3v3_min_burst_V | 3.268 |
| v33_max_burst_V | 3.323 |
| vin_5v_min_burst_V | 4.085 |
| ibench_burst_A | 0.6698 |
| shunt_mV_burst_peak | 33.49 |
| recovery_after_TX_edge_us | 0 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| mcu_3v3_min_burst_V | 3.268 | >= 3.2 | PASS | 3V3 -3 % during Wi-Fi TX (design target) |
| esp_3v3_min_burst_V | 3.266 | >= 3.0 | PASS | ESP32-C3 VDD min 3.0 V |
| v33_overshoot_V | 3.302 | <= 3.4 | PASS | start-up overshoot (design target) |
| v33_max_burst_V | 3.323 | <= 3.4 | PASS | load-release overshoot (design target) |
| vin_5v_min_burst_V | 4.085 | >= 3.8 | PASS | AP63203 recommended VIN min 3.8 V |
| il_peak_A | 0.88 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.4233 | <= 1.1 | PASS | F1 hold current 1.1 A |
| ibench_burst_A | 0.6698 | <= 1.1 | PASS | F1 hold current 1.1 A |
| shunt_mV_burst_peak | 33.49 | <= 81.92 | PASS | INA226 shunt full scale 81.92 mV |
| vin_peak_V | 4.519 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![worst_rc22](worst_rc22.svg)

## worst_el47: 4.75 V bench, hot MCU (85 C max), high-R fuse, worst UVLO/ilim, TX bursts; 47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH)

| quantity | value |
|---|---|
| buck_enable_ms | 0.05989 |
| v33_reach_3.27_ms | 4.023 |
| vin_peak_V | 4.502 |
| ibench_peak_A | 5.589 |
| il_peak_A | 0.9411 |
| v33_overshoot_V | 3.303 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.981 |
| mcu_3v3_mean_V | 3.294 |
| mcu_3v3_ripple_mVpp | 6.53 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 6.292 |
| vin_5v_mean_V | 4.217 |
| ibench_mean_A | 0.4229 |
| d3_drop_V | 0.3655 |
| shunt_mV | 21.14 |
| il_ripple_mApp | 310 |
| esp_3v3_min_burst_V | 3.267 |
| mcu_3v3_min_burst_V | 3.27 |
| v33_max_burst_V | 3.322 |
| vin_5v_min_burst_V | 4.085 |
| ibench_burst_A | 0.6657 |
| shunt_mV_burst_peak | 33.28 |
| recovery_after_TX_edge_us | 0 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| mcu_3v3_min_burst_V | 3.27 | >= 3.2 | PASS | 3V3 -3 % during Wi-Fi TX (design target) |
| esp_3v3_min_burst_V | 3.267 | >= 3.0 | PASS | ESP32-C3 VDD min 3.0 V |
| v33_overshoot_V | 3.303 | <= 3.4 | PASS | start-up overshoot (design target) |
| v33_max_burst_V | 3.322 | <= 3.4 | PASS | load-release overshoot (design target) |
| vin_5v_min_burst_V | 4.085 | >= 3.8 | PASS | AP63203 recommended VIN min 3.8 V |
| il_peak_A | 0.9411 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.4229 | <= 1.1 | PASS | F1 hold current 1.1 A |
| ibench_burst_A | 0.6657 | <= 1.1 | PASS | F1 hold current 1.1 A |
| shunt_mV_burst_peak | 33.28 | <= 81.92 | PASS | INA226 shunt full scale 81.92 mV |
| vin_peak_V | 4.502 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![worst_el47](worst_el47.svg)

## brownout_rc22: bench ramps 5.0 V -> 3.0 V after start-up (typical loads) to find dropout and UVLO; RC snubber on VIN_5V: 22 uF X5R 16 V 1206 (~14 uF at 5 V) + 0.47 ohm 0603

| quantity | value |
|---|---|
| buck_enable_ms | 0.0169 |
| v33_reach_3.27_ms | 3.982 |
| vin_peak_V | 4.771 |
| ibench_peak_A | 8.341 |
| il_peak_A | 0.6024 |
| v33_overshoot_V | 3.302 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.968 |
| mcu_3v3_mean_V | 3.298 |
| mcu_3v3_ripple_mVpp | 6.621 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 6.465 |
| vin_5v_mean_V | 4.62 |
| ibench_mean_A | 0.1995 |
| d3_drop_V | 0.3379 |
| shunt_mV | 9.977 |
| il_ripple_mApp | 259.1 |
| bench_V_at_3v3_minus3pct | 4.031 |
| vin_5v_at_3v3_minus3pct | 3.633 |
| bench_V_at_uvlo_off | 3.471 |
| vin_5v_at_uvlo_off | 3.086 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| v33_overshoot_V | 3.302 | <= 3.4 | PASS | start-up overshoot (design target) |
| il_peak_A | 0.6024 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.1995 | <= 1.1 | PASS | F1 hold current 1.1 A |
| vin_peak_V | 4.771 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![brownout_rc22](brownout_rc22.svg)

## brownout_el47: bench ramps 5.0 V -> 3.0 V after start-up (typical loads) to find dropout and UVLO; 47 uF 16 V aluminium electrolytic on VIN_5V (ESR ~0.4 ohm, ESL 5 nH)

| quantity | value |
|---|---|
| buck_enable_ms | 0.02397 |
| v33_reach_3.27_ms | 3.987 |
| vin_peak_V | 4.755 |
| ibench_peak_A | 8.612 |
| il_peak_A | 0.6589 |
| v33_overshoot_V | 3.303 |
| buck_3v3_mean_V | 3.3 |
| buck_3v3_ripple_mVpp | 6.367 |
| mcu_3v3_mean_V | 3.297 |
| mcu_3v3_ripple_mVpp | 5.743 |
| esp_3v3_mean_V | 3.298 |
| esp_3v3_ripple_mVpp | 5.402 |
| vin_5v_mean_V | 4.62 |
| ibench_mean_A | 0.1998 |
| d3_drop_V | 0.3379 |
| shunt_mV | 9.991 |
| il_ripple_mApp | 414.8 |
| bench_V_at_3v3_minus3pct | 4.026 |
| vin_5v_at_3v3_minus3pct | 3.632 |
| bench_V_at_uvlo_off | 3.466 |
| vin_5v_at_uvlo_off | 3.083 |

| check | value | limit | result | basis |
|---|---|---|---|---|
| buck_3v3_mean_V | 3.3 | 3.27..3.33 | PASS | AP63203 VOUT spec (CCM) |
| v33_overshoot_V | 3.303 | <= 3.4 | PASS | start-up overshoot (design target) |
| il_peak_A | 0.6589 | <= 2.5 | PASS | below AP63203 HS current limit min 2.5 A |
| ibench_mean_A | 0.1998 | <= 1.1 | PASS | F1 hold current 1.1 A |
| vin_peak_V | 4.755 | <= 6.3 | PASS | C12 rating if 6.3 V part (check BOM) |

![brownout_el47](brownout_el47.svg)
