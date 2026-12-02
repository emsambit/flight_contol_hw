FC-01 Rev B power path: bench 5 V -> F1 -> D3 -> R10 -> AP63203 -> VDD_3V3 loads  [scenario: $name]
* Template filled in by run_power_sim.py ($$name fields). Generated netlists are written to out/<scenario>.cir
* Net names follow rev-b-candidate/kicad (BENCH_5V, FUSED_5V, SHUNT_HI, VIN_5V, VDD_3V3).
* Copper resistances are Rev B values from ../geometry_results.json (inner layers 0.5 oz).
.include ap63203_behav.lib

* ---------------- bench supply and leads ----------------
* $vsrc_desc
V_bench src 0 PWL($vbench_pwl)
R_src src lead $rsrc
L_lead lead j5p $lcable
R_gret 0 gnd_j5 1.2m           ; J5.2 to GND plane (geometry)

* ---------------- J5 -> F1 -> D3 -> R10 -> U3 ----------------
R_cu_bench j5p bench_5v 8.1m    ; BENCH_5V copper J5.1 -> F1.1
R_f1 bench_5v fused_5v $rfuse   ; F1 MF-MSMF110 (Rmin 0.04-0.06, R1max 0.21 ohm). Thermal trip not modelled
R_cu_fused fused_5v d3a 2.4m    ; FUSED_5V copper F1.2 -> D3.2
D_3 d3a shunt_hi SS34           ; D3 SS34 series Schottky (A=FUSED_5V, K=SHUNT_HI)
R_cu_shi shunt_hi r10a 4.8m     ; SHUNT_HI copper D3.1 -> R10.1
R_10 r10a r10b 0.05             ; R10 0.05R 1% INA226 shunt (INA226 Kelvin senses R10 pads)
R_cu_vin r10b vin_5v 24.7m      ; VIN_5V copper R10.2 -> C12/U3
C_12 vin_5v c12e $c12           ; C12 10 uF 0805, DC-bias derated
R_c12 c12e gnd_j5 3m

* ---------------- optional input damping / clamp (proposed, not on the Rev B board) ----------------
$damp
* TVS model for SMAJ5.0A-class clamp option (VBR 6.4..7.07 V, VC 9.2 V @ 43.5 A): breakdown fitted at ~6.7 V
.model TVS5V0 D(Is=1e-12 N=1.5 Rs=0.02 BV=6.7 Ibv=1m Cjo=1.5n)

* SS34: fitted to VF ~0.37 V @ 0.5 A and ~0.5 V @ 3 A (datasheet max 0.5 V @ 3 A); replace with vendor model if available
.model SS34 D(Is=1u N=1.05 Rs=0.03 Cjo=220p M=0.45 Vj=0.35 BV=40 Ibv=1m)

* ---------------- U3 AP63203 buck ----------------
X_U3 vin_5v vin_5v sw gnd_u3 vdd_3v3 bst AP63203 params: ilim=$ilim uvlo_r=$uvlo_r
R_u3g gnd_u3 gnd_j5 1.0m        ; U3.4 GND to plane (geometry)
C_29 bst sw 100n                ; C29 bootstrap cap (gate drive itself is ideal in the model)
V_il sw l1a DC 0                ; inductor current probe
L_1 l1a l1b 3.9u                ; L1 Coilcraft XAL4020-392 (AP63203 datasheet Table 2)
R_l1 l1b vdd_3v3 $rdcr          ; L1 DCR

* ---------------- VDD_3V3 distribution ----------------
* Output caps C13, C28 22 uF 0805 at the buck (DC-bias derated)
C_13 vdd_3v3 c13e $c22
R_c13 c13e gnd_j5 3m
C_28 vdd_3v3 c28e $c22
R_c28 c28e gnd_j5 3m
* STM32H743 branch: C6 10 uF + 8x 100 nF local (C1-C5,C9,C14-C16), assumed 15 mOhm plane/trace
R_mcu vdd_3v3 mcu_3v3 15m
C_6 mcu_3v3 c6e $c10
R_c6 c6e gnd_j5 5m
C_mcu100n mcu_3v3 gnd_j5 0.8u
* ESP32-C3 branch: C27 10 uF, C31 10 uF, C26/C30 100 nF; assumed 25 mOhm 3V3 feed trace
R_esp vdd_3v3 esp_3v3 25m
C_27 esp_3v3 c27e $c10
R_c27 c27e gnd_j5 5m
C_31 esp_3v3 c31e $c10
R_c31 c31e gnd_j5 5m
C_esp100n esp_3v3 gnd_j5 0.2u
* Sensors, flash, INA226, TMP117, LEDs, pull-ups: C17-C24 etc lumped
C_misc vdd_3v3 gnd_j5 2u

* ---------------- loads (constant current above 2.8 V, ohmic below) ----------------
* MCU: $mcu_desc
V_pmcu pmcu 0 PWL($mcu_pwl)
B_mcu mcu_3v3 gnd_j5 I = V(pmcu)*min(1, max(V(mcu_3v3,gnd_j5),0)/2.8)
* ESP32-C3-MINI-1: $esp_desc
V_pesp pesp 0 PWL($esp_pwl)
B_esp esp_3v3 gnd_j5 I = V(pesp)*min(1, max(V(esp_3v3,gnd_j5),0)/2.8)
* Other 3V3 loads (sensors, W25Q128 flash active, INA226, TMP117, LEDs): $misc_ma mA estimate
B_misc vdd_3v3 gnd_j5 I = $misc_a*min(1, max(V(vdd_3v3,gnd_j5),0)/2.8)

.options reltol=1e-3 abstol=1e-9 vntol=1e-5 method=gear maxord=2 itl4=50
.tran 5n $tstop 0 20n
.save v(src) v(bench_5v) v(fused_5v) v(shunt_hi) v(r10a) v(r10b) v(vin_5v) v(vdd_3v3) v(mcu_3v3) v(esp_3v3) v(sw) i(v_il) i(v_bench) v(pmcu) v(pesp) v(x_u3.comp) v(x_u3.vref) v(x_u3.ok)
.end
