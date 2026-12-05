# FC01 Rev C baseline audit

Source commit `355e277`. PCB SHA-256 `12ca0835bac7912dde7df0d42e32dae1b9d8a935194cb907ef61b7dd0a8caf18`. Project SHA-256 `bfa481df684cf024a639a3144530edfa3b77e5c0740e7acb08b019166037dde4`.

KiCad 10.0.8 reported **0 opens, 0 DRC errors, 45 DRC warnings, 0 schematic parity issues and 0 ERC violations**. See [DRC](drc.json), [ERC](erc.json) and [per-segment data](parasitics.json). DRC used an in-memory zone refill. The geometry extraction reads the saved filled copper and treats In2.Cu as +3V3 where a zone exists. In1.Cu and In4.Cu contain GND zones.

## Power and switching loops

**PCB pin mapping.** Q1.3 is VBAT_IN and Q1.2 is VBAT. The two crossed requests are flagged as different nets. U10.2 is VIN, .3 EN, .4 PS/SYNC, .8 FB/SENSE and .9 VOUT. U3.3 is VIN. C11.1 is BST and C11.2 is SW. C1 and R2 share VBAT_SNUB. C1.1 connects to Q1.2 and D1.1 on VBAT, and R2.2 and D1.2 return on GND.

Layer depths are assumptions within the six-layer 1.60 mm board. The assumed copper-layer depths from the top are 0, 0.10, 0.65, 0.95, 1.50 and 1.60 mm. No production dielectric stackup was supplied.

- Copper thickness is 35 um outer and 17.5 um inner. Each trace piece uses R20 = rho*l/(w*t), with rho = 1.724e-8 ohm m and inputs converted to SI units. R85 = R20*(1+0.00393*(85-20)). The effective width is the length-weighted harmonic mean of trace widths, independent of layer thickness.
- Via resistance uses the traversed span between the two connected layers and an annular barrel area A = pi*(d^2-(d-2*p)^2)/4 with d the nominal drill and radial plating p = 0.020 mm. Drill diameters are read individually. These are series copper estimates and exclude plane spreading, constriction and alternate paths.
- Conditional external trace inductance uses u = (w+t)/h and L/l = 0.2 ln(8/u+u/4) nH/mm for u <= 1, or 0.2*pi/(u+1.393+0.667 ln(u+1.444)) nH/mm for u > 1, from quasi-static microstrip expressions. h is the assumed distance to the nearest distinct In1/In4 reference plane. Via proxy L ~= 0.2*h*(1+ln(max(1,4*h/d))) nH with h and d in mm. The sums are screening values even when both legs are discrete. Coupling, plane voids, transitions, ESR/ESL and internal device or winding parasitics require a separate model. Plane-return loops with unresolved distributed copper retain a null total.

[TI TPS63061 pin definitions](https://www.ti.com/lit/ds/symlink/tps63061.pdf) · [Copper resistivity and temperature coefficient](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular31e2.pdf) · [PCB inductance and reference planes](https://www.analog.com/en/resources/technical-articles/avoid-pclayout-gotchas-in-ismrf-products.html)

| Net | From | To | Copper mm | Min / eff. width mm | Vias | R20 / R85 mΩ | Conditional L nH / status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| VBAT_IN (requested Q1.2) | J3.1 | Q1.2 | — | — / — | — | — | different_nets |
| VBAT_IN | J3.1 | Q1.3 | 32.131 | 0.400 / 0.400 | 2 | 74.785 / 93.889 | 14.440 |
| VBAT_IN | J3.1 | J17.1 | 32.937 | 0.400 / 0.400 | 2 | 76.136 / 95.585 | 14.786 |
| VBAT (requested Q1.3) | Q1.3 | U10.2 | — | — / — | — | — | different_nets |
| VBAT | Q1.2 | U10.2 | 4.688 | 0.300 / 0.336 | 0 | 6.865 / 8.618 | 0.474 |
| VBAT | Q1.2 | U10.3 | 4.188 | 0.300 / 0.330 | 0 | 6.249 / 7.845 | 0.428 |
| VBAT | Q1.2 | U10.4 | 3.688 | 0.300 / 0.322 | 0 | 5.633 / 7.072 | 0.383 |
| VBAT | U10.2 | C5.1 | 25.479 | 0.160 / 0.177 | 2 | 117.017 / 146.909 | 11.606 |
| VBAT | U10.2 | C6.1 | 57.573 | 0.100 / 0.154 | 3 | 343.348 / 431.056 | 33.032 |
| BB_L1 | U10.1 | L1.1 | 5.546 | 0.200 / 0.258 | 2 | 17.391 / 21.833 | 2.748 |
| BB_L2 | U10.10 | L1.2 | 5.971 | 0.320 / 0.320 | 0 | 9.191 / 11.539 | 0.624 |
| +5V | U10.9 | C7.1 | 21.882 | 0.100 / 0.298 | 3 | 68.992 / 86.616 | 12.839 |
| +5V | U10.9 | C8.1 | 36.704 | 0.100 / 0.248 | 3 | 127.148 / 159.628 | 17.628 |
| +5V | U10.9 | C9.1 | 55.725 | 0.100 / 0.252 | 7 | 199.182 / 250.063 | 29.107 |
| +5V | U10.9 | U3.2 | 71.951 | 0.100 / 0.252 | 8 | 264.334 / 331.858 | 40.043 |
| +5V | U10.9 | U3.3 | 72.747 | 0.100 / 0.253 | 8 | 265.560 / 333.397 | 40.126 |
| +5V | U10.9 | J7.1 | 22.905 | 0.100 / 0.174 | 3 | 86.841 / 109.024 | 11.014 |
| +5V | U10.9 | J8.1 | 24.280 | 0.100 / 0.228 | 3 | 104.637 / 131.366 | 15.746 |
| +5V | U10.9 | J9.1 | 13.135 | 0.300 / 0.320 | 2 | 35.777 / 44.916 | 7.361 |
| +5V | U10.9 | J15.1 | 61.180 | 0.100 / 0.255 | 7 | 219.463 / 275.525 | 32.279 |
| +5V | U10.9 | U10.8 | 1.423 | 0.320 / 0.320 | 0 | 2.191 / 2.751 | 0.149 |
| +5V | U10.9 | U10.9 | 0.000 | — / — | 0 | 0.000 / 0.000 | 0.000 |
| +5V | U3.3 | C12.1 | 31.813 | 0.100 / 0.251 | 4 | 122.497 / 153.789 | 19.484 |
| BUCK_SW | U3.5 | L2.1 | 10.582 | 0.160 / 0.243 | 0 | 21.418 / 26.889 | 1.286 |
| BUCK_SW | U3.5 | C11.2 | 3.933 | 0.200 / 0.200 | 0 | 9.686 / 12.161 | 0.533 |
| BUCK_BST | U3.6 | C11.1 | 7.657 | 0.125 / 0.125 | 0 | 30.175 / 37.883 | 1.288 |
| +3V3 | L2.2 | C13.1 | 31.720 | 0.160 / 0.165 | 0 | 94.965 / 119.224 | 4.712 |
| +3V3 | L2.2 | C14.1 | 41.491 | 0.160 / 0.165 | 2 | 157.452 / 197.673 | 12.264 |
| +3V3 | L2.2 | U1.100 | 56.124 | 0.100 / 0.142 | 5 | 294.747 / 370.040 | 23.402 |
| +3V3 | L2.2 | U1.11 | 64.238 | 0.100 / 0.134 | 5 | 377.362 / 473.759 | 29.493 |
| +3V3 | L2.2 | U1.27 | 52.372 | 0.100 / 0.135 | 2 | 284.037 / 356.594 | 22.812 |
| +3V3 | L2.2 | U1.50 | 33.952 | 0.160 / 0.175 | 1 | 97.346 / 122.213 | 6.213 |
| +3V3 | L2.2 | U1.6 | 59.904 | 0.100 / 0.139 | 5 | 336.068 / 421.916 | 26.740 |
| +3V3 | L2.2 | U1.75 | 17.886 | 0.100 / 0.153 | 1 | 59.886 / 75.183 | 3.870 |
| +3V3 | L2.2 | U7.5 | 29.316 | 0.100 / 0.151 | 2 | 120.375 / 151.125 | 8.142 |
| +3V3 | L2.2 | U7.8 | 24.440 | 0.100 / 0.145 | 2 | 107.858 / 135.410 | 7.481 |
| +3V3 | L2.2 | U8.13 | 55.757 | 0.100 / 0.133 | 3 | 323.441 / 406.064 | 26.503 |
| +3V3 | L2.2 | U8.2 | 58.350 | 0.100 / 0.136 | 3 | 327.861 / 411.613 | 26.788 |
| +3V3 | L2.2 | U8.4 | 59.200 | 0.100 / 0.137 | 3 | 329.344 / 413.475 | 26.884 |
| +3V3 | L2.2 | U9.1 | 57.001 | 0.100 / 0.155 | 4 | 240.514 / 301.953 | 18.501 |
| +3V3 | L2.2 | U9.10 | 57.323 | 0.100 / 0.155 | 4 | 241.508 / 303.201 | 18.550 |
| +3V3 | L2.2 | R37.1 | 57.961 | 0.100 / 0.138 | 2 | 299.240 / 375.681 | 23.596 |
| +3V3 | C13.1 | U1.100 | 65.016 | 0.100 / 0.144 | 5 | 322.046 / 404.313 | 24.798 |
| +3V3 | C13.1 | U1.11 | 73.131 | 0.100 / 0.137 | 5 | 404.661 / 508.032 | 30.834 |
| +3V3 | C13.1 | U1.27 | 46.021 | 0.100 / 0.130 | 2 | 267.170 / 335.419 | 21.933 |
| +3V3 | C13.1 | U1.50 | 27.601 | 0.160 / 0.173 | 1 | 80.479 / 101.037 | 5.118 |
| +3V3 | C13.1 | U1.6 | 68.796 | 0.100 / 0.141 | 5 | 363.367 / 456.189 | 28.136 |
| +3V3 | C13.1 | U1.75 | 26.779 | 0.100 / 0.155 | 1 | 87.185 / 109.456 | 5.211 |
| +3V3 | C13.1 | U7.5 | 38.209 | 0.100 / 0.153 | 2 | 147.674 / 185.398 | 9.483 |
| +3V3 | C13.1 | U7.8 | 33.333 | 0.100 / 0.149 | 2 | 135.157 / 169.683 | 8.822 |
| +3V3 | C13.1 | U8.13 | 49.406 | 0.100 / 0.128 | 3 | 306.574 / 384.889 | 25.625 |
| +3V3 | C13.1 | U8.2 | 51.998 | 0.100 / 0.132 | 3 | 310.994 / 390.437 | 25.910 |
| +3V3 | C13.1 | U8.4 | 52.848 | 0.100 / 0.133 | 3 | 312.478 / 392.300 | 26.005 |
| +3V3 | C13.1 | U9.1 | 65.893 | 0.100 / 0.155 | 4 | 267.813 / 336.226 | 19.842 |
| +3V3 | C13.1 | U9.10 | 66.216 | 0.100 / 0.156 | 4 | 268.807 / 337.474 | 19.891 |
| +3V3 | C13.1 | R37.1 | 51.610 | 0.100 / 0.134 | 2 | 282.373 / 354.506 | 22.717 |
| +3V3 | C14.1 | U1.100 | 74.787 | 0.100 / 0.147 | 7 | 384.533 / 482.762 | 32.350 |
| +3V3 | C14.1 | U1.11 | 82.901 | 0.100 / 0.140 | 7 | 467.148 / 586.481 | 38.387 |
| +3V3 | C14.1 | U1.27 | 32.440 | 0.100 / 0.119 | 3 | 260.354 / 326.861 | 26.244 |
| +3V3 | C14.1 | U1.50 | 14.020 | 0.160 / 0.181 | 2 | 72.350 / 90.832 | 8.359 |
| +3V3 | C14.1 | U1.6 | 78.567 | 0.100 / 0.144 | 7 | 425.854 / 534.639 | 35.688 |
| +3V3 | C14.1 | U1.75 | 36.549 | 0.100 / 0.158 | 3 | 149.672 / 187.906 | 12.645 |
| +3V3 | C14.1 | U7.5 | 47.980 | 0.100 / 0.156 | 4 | 210.162 / 263.847 | 17.036 |
| +3V3 | C14.1 | U7.8 | 43.104 | 0.100 / 0.153 | 4 | 197.645 / 248.133 | 16.375 |
| +3V3 | C14.1 | U8.13 | 35.825 | 0.100 / 0.118 | 4 | 299.758 / 376.331 | 29.620 |
| +3V3 | C14.1 | U8.2 | 38.417 | 0.100 / 0.123 | 4 | 304.178 / 381.880 | 29.905 |
| +3V3 | C14.1 | U8.4 | 39.267 | 0.100 / 0.124 | 4 | 305.661 / 383.743 | 30.000 |
| +3V3 | C14.1 | U9.1 | 75.664 | 0.100 / 0.157 | 6 | 330.301 / 414.676 | 27.339 |
| +3V3 | C14.1 | U9.10 | 75.987 | 0.100 / 0.157 | 6 | 331.294 / 415.923 | 27.388 |
| +3V3 | C14.1 | R37.1 | 38.029 | 0.100 / 0.126 | 3 | 275.557 / 345.948 | 27.028 |
| SERVO_V | J17.2 | C15.1 | 80.346 | 0.400 / 0.436 | 4 | 180.689 / 226.846 | 43.252 |
| SERVO_V | J17.2 | C16.1 | 11.081 | 0.400 / 0.536 | 2 | 18.931 / 23.768 | 5.713 |
| SERVO_V | J17.2 | D6.1 | 13.532 | 0.400 / 0.505 | 2 | 21.950 / 27.557 | 5.936 |
| SERVO_V | J17.2 | J11.2 | 39.955 | 0.400 / 0.464 | 3 | 85.457 / 107.287 | 19.005 |
| SERVO_V | J17.2 | J12.2 | 43.635 | 0.400 / 0.458 | 3 | 94.520 / 118.665 | 20.752 |
| SERVO_V | J17.2 | J13.2 | 47.315 | 0.400 / 0.453 | 3 | 103.583 / 130.044 | 22.498 |
| SERVO_V | J17.2 | J14.2 | 50.995 | 0.400 / 0.468 | 3 | 108.115 / 135.733 | 24.432 |
| VBAT_SNUB | C1.2 | R2.1 | 15.066 | 0.160 / 0.160 | 2 | 86.330 / 108.383 | 9.493 |
| VBAT | C1.1 | D1.1 | 34.048 | 0.100 / 0.141 | 3 | 236.020 / 296.311 | 23.048 |
| VBAT | C1.1 | Q1.2 | 38.966 | 0.100 / 0.143 | 3 | 251.161 / 315.320 | 23.791 |
| GND | R2.2 | D1.2 | — | — / — | — | — | no_discrete_path |

| Loop | Discrete legs subtotal nH | Conditional total nH |
| --- | --- | --- |
| TPS63061 input bypass C5 | 11.606 | — |
| TPS63061 input bypass C6 | 33.032 | — |
| TPS63061 output bypass C7 | 12.839 | — |
| TPS63061 output bypass C8 | 17.628 | — |
| TPS63061 output bypass C9 | 29.107 | — |
| TPS63061 inductor copper legs | 3.371 | 3.371 |
| AP63203 input bypass | 20.033 | 20.033 |
| AP63203 bootstrap | 1.821 | 1.821 |
| Battery snubber versus TVS | 32.422 | — |
| AP63203 output copper C13 | 5.998 | — |
| AP63203 output copper C14 | 13.550 | — |
| Servo path C15 | 43.252 | — |
| Servo path C16 | 17.654 | 17.654 |
| Servo path D6 | 18.142 | 18.142 |
| Servo path J11 | 19.005 | — |
| Servo path J12 | 20.752 | — |
| Servo path J13 | 22.498 | — |
| Servo path J14 | 24.432 | — |

- **U10.11** has 3 GND via centers inside its exposed pad. The closest GND via center is 1.346 mm away. Filled GND under the pad center is present on F.Cu, In1.Cu, In4.Cu, B.Cu.
- **U11.21** has 4 GND via centers inside its exposed pad. The closest GND via center is 0.420 mm away. Filled GND under the pad center is present on F.Cu, In1.Cu, In4.Cu.

## Signal integrity and RF

Layer lengths below sum all routed copper for each net, including branches. Coverage is length-weighted over samples spaced at most 0.05 mm along each segment. Center coverage samples along the trace axis. Width coverage requires ground beneath the center and both edges at each station. Coverage on nonadjacent layers is geometric and does not establish return continuity through a layer transition or controlled impedance.

| Net | Layer | mm | Width mm | Net vias | In1 GND center / width | In2 GND center / width | In2 +3V3 center / width |
| --- | --- | --- | --- | --- | --- | --- | --- |
| USB_DP | F.Cu | 9.353 | 0.1, 0.15 | 3 | 66.3% / 61.2% | 0.0% / 0.0% | 44.2% / 35.4% |
| USB_DP | In2.Cu | 13.031 | 0.15 | 3 | 92.0% / 88.5% | — | — |
| USB_DP | In3.Cu | 7.974 | 0.1 | 3 | 70.9% / 64.7% | 0.0% / 0.0% | 52.8% / 47.8% |
| USB_DM | F.Cu | 13.472 | 0.1, 0.15 | 2 | 91.5% / 90.4% | 0.0% / 0.0% | 70.1% / 67.9% |
| USB_DM | In2.Cu | 14.031 | 0.15 | 2 | 94.3% / 94.3% | — | — |
| RF_ANT | F.Cu | 4.672 | 0.175 | 0 | 100.0% / 100.0% | — | — |
| RF_P | F.Cu | 2.833 | 0.2 | 0 | 100.0% / 100.0% | — | — |
| RF_N | F.Cu | 1.985 | 0.2 | 0 | 100.0% / 100.0% | — | — |
| RF_XQ1 | F.Cu | 10.764 | 0.1, 0.15 | 0 | 98.1% / 95.4% | — | — |
| RF_XQ2 | F.Cu | 5.862 | 0.15 | 0 | 100.0% / 100.0% | — | — |
| HSE_IN | F.Cu | 7.438 | 0.15 | 0 | 100.0% / 100.0% | — | — |
| HSE_OUT | F.Cu | 7.512 | 0.15 | 0 | 100.0% / 100.0% | — | — |

- USB_DP J1.A6 to U1.71: 14.681 mm copper, 2 transitions.
- USB_DP J1.B6 to U1.71: 15.988 mm copper, 2 transitions.
- USB_DP exclusive ESD branch from U2.6: 10.932 mm, 1 via(s), measured to first shared A-side path item. The JSON includes both physical U2 landings.
- USB_DM J1.A7 to U1.70: 15.681 mm copper, 2 transitions.
- USB_DM J1.B7 to U1.70: 17.598 mm copper, 2 transitions.
- USB_DM exclusive ESD branch from U2.4: 7.532 mm, 0 via(s), measured to first shared A-side path item. The JSON includes both physical U2 landings.

Absolute difference between the shortest exclusive U2 branches is **3.400 mm**.

| USB parallel overlap layer | Overlap mm | Center spacing mm | Edge gap mm |
| --- | --- | --- | --- |
| F.Cu | 0.700 | 0.500 | 0.350 |
| F.Cu | 0.130 | 1.854 | 1.754 |
| F.Cu | 0.131 | 1.854 | 1.754 |
| F.Cu | 1.829 | 1.677 | 1.577 |
| F.Cu | 0.238 | 1.884 | 1.784 |
| F.Cu | 0.405 | 0.365 | 0.265 |
| F.Cu | 0.058 | 1.540 | 1.440 |
| F.Cu | 0.298 | 1.477 | 1.377 |
| F.Cu | 0.950 | 0.500 | 0.350 |
| F.Cu | 0.700 | 0.500 | 0.375 |
| In2.Cu | 4.970 | 0.500 | 0.350 |
| In2.Cu | 0.636 | 0.707 | 0.557 |
| In2.Cu | 7.425 | 0.500 | 0.350 |

U11.21 nearest GND via is 0.420 mm away center-to-center. The RF-prefixed nets have 3 DRC-reported dangling items, identified in the table below. No impedance measurement was attempted.

## STM32 HSE and ground return

| Source | Destination | Copper mm | Vias |
| --- | --- | --- | --- |
| U1.12 | Y1.1 | 4.926 | 0 |
| U1.12 | C28.1 | 6.725 | 0 |
| U1.13 | Y1.3 | 5.047 | 0 |
| U1.13 | C29.1 | 6.567 | 0 |

No discrete centerline return was extracted where the ground uses copper fills. The table lists the best sampled plane candidates and pad-to-via distances. These distances are geometric where there's no explicit connected trace, and are unsuitable as exact lumped inductances.

| Ground pad | Nearest GND via mm | U1 VSS | Plane | Pad-via / plane / via-VSS mm |
| --- | --- | --- | --- | --- |
| C28.2 | 1.875 | U1.99 | In1.Cu | 1.875 / 0.000 / 2.311 |
| C29.2 | 1.443 | U1.10 | In1.Cu | 4.672 / 0.000 / 3.059 |
| Y1.2 | 0.412 | U1.10 | In1.Cu | 2.461 / 0.000 / 3.059 |
| Y1.4 | 0.322 | U1.10 | In1.Cu | 0.322 / 0.000 / 3.059 |

| Ground pad | Sampled return to | Sampled copper path mm | Stitching via locations |
| --- | --- | --- | --- |
| C28.2 | — | — | [] |
| C29.2 | U1.10 | 13.900 | [[3.6135, 14.6165], [12.3857, 18.3307]] |
| Y1.2 | U1.10 | 14.401 | [[3.6135, 14.6165], [12.3857, 18.3307]] |
| Y1.4 | U1.10 | 9.074 | [[7.3722, 15.3222], [12.3857, 18.3307]] |

The sampled copper corridors are witnesses through filled copper, not simulated return-current trajectories. If a corridor is absent, the bounded raster and geometric probes did not establish one. The JSON includes sampled return candidates for plane-fed power loops.

Copper intersecting each F.Fab body projection is reported in the JSON, including the oscillator nets. Bounding boxes are conservative at corners. Via intersections are tabulated separately.

| Body | Crossing net | Layer | Track length mm | Track UUID |
| --- | --- | --- | --- | --- |
| Y1 | +3V3 | F.Cu | 4.582 | 1c318942-9914-4535-95ff-1d267452e86e |
| Y1 | +3V3 | F.Cu | 0.267 | 3866fa41-d582-4232-8ef1-bb448aee8201 |
| Y1 | +3V3 | F.Cu | 1.976 | 67b67724-0375-473f-a408-007ac0492b67 |
| Y1 | +3V3 | F.Cu | 0.405 | 84d45928-6081-41b4-a94a-20f52358a568 |
| Y1 | +3V3 | F.Cu | 3.020 | 8b5f9268-8089-4db4-b272-2ad57f41a8d5 |
| Y1 | +3V3 | F.Cu | 0.581 | a1e484e8-02f1-4248-a067-81d8bebfc7a6 |
| Y1 | +3V3 | F.Cu | 0.229 | cb40add1-e488-4451-938b-8579c0a61c31 |
| Y1 | I2C1_SDA | In3.Cu | 1.277 | a55f01c4-699a-4c60-ba24-a11ee163e208 |
| Y1 | I2C1_SDA | In3.Cu | 6.242 | fa23f549-353f-41ec-bbc3-5c81494068bc |
| Y1 | I2C1_SCL | F.Cu | 0.144 | 681d2125-ced8-444b-9bde-a71bbb9e1ff8 |
| Y1 | I2C1_SCL | In2.Cu | 0.471 | 00f5e69e-cc16-45e9-8f27-2edd97d1ac5c |
| Y1 | I2C1_SCL | In2.Cu | 0.260 | 40da4ab4-0606-48bd-b5f3-bc5b403bfc76 |
| Y1 | I2C1_SCL | In2.Cu | 4.790 | 6cece992-4a83-47d8-b55d-df81f84bd838 |
| Y1 | I2C1_SCL | In2.Cu | 1.528 | 6da2034c-5cc8-400c-b6c7-9dcc4ce095f8 |
| Y1 | I2C1_SCL | In2.Cu | 1.424 | a78f0d29-05bf-4cc2-b70e-888da8575d60 |
| Y1 | RF_3V3 | F.Cu | 0.505 | 47f799e3-abf5-447f-9a62-844c9ecdebc6 |
| Y1 | RF_3V3 | F.Cu | 1.310 | 55956aca-0822-4547-aa21-cd3fef551cf0 |
| Y1 | RF_3V3 | F.Cu | 0.929 | 78c461b4-a430-44cd-bd0b-32d05c050c39 |
| Y1 | RF_3V3 | F.Cu | 0.780 | c841b166-fab5-40b7-8b79-ea0bd940225f |
| Y1 | RF_3V3 | In3.Cu | 8.936 | 05596b1a-a20f-4645-9070-e0200820ef9f |
| Y1 | RF_3V3 | In3.Cu | 2.866 | 2f302ce6-7fb7-42df-bf2a-fdfb3eae0ca1 |
| Y1 | RF_3V3 | In3.Cu | 3.353 | a6994ff7-3849-4395-9d92-d2be2eab72d8 |
| Y1 | BARO_CSB | In4.Cu | 2.259 | b062cc10-5664-4810-a98d-f453098ddcae |
| Y1 | BARO_CSB | In4.Cu | 2.256 | dc884454-1255-4ed8-bf8f-ca376648c765 |
| Y1 | BARO_CSB | In4.Cu | 2.160 | e0f0d6cf-e815-4e6a-8ea4-c5561288cd17 |
| Y1 | BARO_CSB | In4.Cu | 1.570 | e2b33830-185e-43b5-aee9-9c1be854ae79 |
| Y1 | +5V | B.Cu | 3.695 | 874020a2-8517-4b99-a053-0a2a77f770cb |
| Y1 | +5V | B.Cu | 1.551 | 9014c6d6-87fe-495b-8cb3-c93d795ffcce |
| Y1 | +5V | B.Cu | 1.544 | d609e1a1-336b-4889-9068-c9bffe19e4dd |
| Y1 | +5V | In2.Cu | 1.440 | a6ab8d54-80d5-4701-9ab4-fdd22cda2b54 |
| Y1 | +5V | In2.Cu | 3.823 | dee0df1b-df22-45b0-9517-ac852a0950a9 |
| Y1 | +5V | In3.Cu | 5.218 | fc144b94-1ea1-4eaf-8f43-b7c625d02d64 |
| Y1 | +5V | In4.Cu | 9.156 | 5d18eb64-55c7-4b94-8dee-51f660804cfd |
| Y1 | VBAT_IN | F.Cu | 2.359 | 56152a66-aa1e-4d90-ad9c-b7bfa8e7cd43 |
| Y1 | RF_GDO0 | In4.Cu | 10.620 | 2e9949ee-8e5e-4dc5-9181-9b2f5f9ee859 |
| Y1 | VBAT | In2.Cu | 3.195 | 4e3efa0a-44ff-490e-baac-03484e8acd1b |
| Y1 | VBAT | In2.Cu | 2.638 | aa2d2def-c530-4bde-9c31-c5fe242bcaab |
| Y1 | VBAT | In4.Cu | 1.554 | 0bccf5b7-39f8-4191-b918-a702d85748cd |
| Y1 | SD_DETECT | F.Cu | 0.913 | 8ba46244-43c2-4cdd-ab82-ff1aa2450a38 |
| Y1 | SD_DETECT | In4.Cu | 0.862 | 4cd32eae-7d84-4700-8714-b5720387b912 |
| Y1 | SD_DETECT | In4.Cu | 0.658 | 815986b1-19a6-4d86-b096-a65fe2b0442d |
| Y1 | UART8_RX | In2.Cu | 7.202 | 2aab356c-1741-468b-8b36-a74468fcf96c |
| Y1 | UART8_TX | B.Cu | 1.330 | 1165d941-c1d6-4ea8-80c6-b6173528806b |
| Y1 | UART8_TX | B.Cu | 1.611 | f1fc09d1-63b6-400f-9237-5466ab419b6e |
| C28 | +3V3 | F.Cu | 4.582 | 1c318942-9914-4535-95ff-1d267452e86e |
| C28 | +3V3 | F.Cu | 0.877 | 2856834a-54bb-4576-b8ed-de456cb317c9 |
| C28 | +3V3 | F.Cu | 3.020 | 8b5f9268-8089-4db4-b272-2ad57f41a8d5 |
| C28 | +3V3 | F.Cu | 1.688 | 9ae62ae6-6da1-44ed-b339-306f473932e0 |
| C28 | +3V3 | F.Cu | 0.160 | a744ed25-40f5-469a-9c04-9bb1eee89b1c |
| C28 | +3V3 | F.Cu | 0.206 | c25aec05-e569-4622-99ce-82bd84cd8207 |
| C28 | +3V3 | F.Cu | 0.367 | d7a63977-9717-4eda-8b6d-16823194699e |
| C28 | +3V3 | F.Cu | 0.117 | fa79df36-becc-41d0-9644-a07a00a8fe31 |
| C28 | VDDA | F.Cu | 0.467 | 7a212142-b8c0-40d1-a6a2-4c4f803ed3ca |
| C28 | VDDA | In3.Cu | 0.202 | 150fe392-72b9-4f40-a34c-75ce566593c9 |
| C28 | VDDA | In3.Cu | 1.267 | e4b0f543-3e5a-4137-a90d-44f0ed0c57e2 |
| C28 | I2C1_SDA | F.Cu | 0.166 | 6505581a-778a-4398-9ef9-fd1173622920 |
| C28 | I2C1_SDA | F.Cu | 8.573 | 688b3920-94f6-4dc0-81ca-a333abf0a168 |
| C28 | I2C1_SDA | F.Cu | 1.086 | b237c38a-2f32-4419-84af-979df091c5fc |
| C28 | I2C1_SDA | In3.Cu | 1.264 | 0e8b1b29-ef20-4fbc-9f5d-e623ce9ad433 |
| C28 | I2C1_SDA | In3.Cu | 1.691 | a11abe4e-5a96-4c4d-bd12-3b8eea44c352 |
| C28 | I2C1_SDA | In3.Cu | 1.277 | a55f01c4-699a-4c60-ba24-a11ee163e208 |
| C28 | I2C1_SCL | F.Cu | 0.894 | 571c0baf-dc2d-4998-a5d4-c40af882baee |
| C28 | I2C1_SCL | F.Cu | 1.322 | 6753c22b-6911-457c-881a-0eff12bd4162 |
| C28 | I2C1_SCL | F.Cu | 0.144 | 681d2125-ced8-444b-9bde-a71bbb9e1ff8 |
| C28 | I2C1_SCL | F.Cu | 0.448 | 9fbc8e94-f559-4abf-b6c3-4bbfc9088d88 |
| C28 | I2C1_SCL | In2.Cu | 0.471 | 00f5e69e-cc16-45e9-8f27-2edd97d1ac5c |
| C28 | I2C1_SCL | In2.Cu | 0.260 | 40da4ab4-0606-48bd-b5f3-bc5b403bfc76 |
| C28 | I2C1_SCL | In2.Cu | 0.766 | 523ba7b2-24d1-482c-82a9-f4b1b2dc1a01 |
| C28 | I2C1_SCL | In2.Cu | 1.183 | 57365eaa-a306-491c-8f6c-8e4016f17bfd |
| C28 | I2C1_SCL | In2.Cu | 4.790 | 6cece992-4a83-47d8-b55d-df81f84bd838 |
| C28 | I2C1_SCL | In2.Cu | 1.528 | 6da2034c-5cc8-400c-b6c7-9dcc4ce095f8 |
| C28 | I2C1_SCL | In2.Cu | 1.412 | a2d1809e-1281-4f14-b88f-a044787f539e |
| C28 | I2C1_SCL | In2.Cu | 1.424 | a78f0d29-05bf-4cc2-b70e-888da8575d60 |
| C28 | I2C1_SCL | In2.Cu | 2.173 | a8fdbc72-055a-43e8-8b24-ca33f2965940 |
| C28 | RF_3V3 | F.Cu | 0.505 | 47f799e3-abf5-447f-9a62-844c9ecdebc6 |
| C28 | RF_3V3 | F.Cu | 1.310 | 55956aca-0822-4547-aa21-cd3fef551cf0 |
| C28 | RF_3V3 | F.Cu | 0.929 | 78c461b4-a430-44cd-bd0b-32d05c050c39 |
| C28 | RF_3V3 | F.Cu | 0.780 | c841b166-fab5-40b7-8b79-ea0bd940225f |
| C28 | RF_3V3 | In2.Cu | 2.424 | aa2bb84a-3259-4b51-a0ea-82e5e1b951e1 |
| C28 | RF_3V3 | In2.Cu | 0.025 | b75efb31-1d6f-46f9-bc64-509d936e0536 |
| C28 | RF_3V3 | In3.Cu | 2.866 | 2f302ce6-7fb7-42df-bf2a-fdfb3eae0ca1 |
| C28 | RF_3V3 | In3.Cu | 1.899 | 32b3283c-5c94-416b-95cd-9bbff9676219 |
| C28 | RF_3V3 | In3.Cu | 3.353 | a6994ff7-3849-4395-9d92-d2be2eab72d8 |
| C28 | RF_3V3 | In3.Cu | 0.563 | c80e73f4-c6a7-4a7b-9ade-14bd881e2daf |
| C28 | BARO_CSB | F.Cu | 0.300 | 051c0147-cc01-4924-b80b-c94f23988749 |
| C28 | BARO_CSB | F.Cu | 0.061 | 3f8789ea-e7de-45a2-b3e1-2cf7ffe432fa |
| C28 | BARO_CSB | F.Cu | 2.404 | 69a9b647-63ad-4063-beaa-f2a5e759911f |
| C28 | BARO_CSB | F.Cu | 0.068 | b779d2d3-b360-46cd-8cf0-edf09dc4c47a |
| C28 | BARO_CSB | F.Cu | 0.400 | d3085c6f-cd1a-4adc-b71e-00008900d3f1 |
| C28 | BARO_CSB | In4.Cu | 0.452 | 72c27cc1-9a7f-4474-a69a-13abc5b96916 |
| C28 | BARO_CSB | In4.Cu | 0.371 | ad618c54-e33d-4030-a34e-a7b8b12a116b |
| C28 | BARO_CSB | In4.Cu | 1.421 | b01d1763-0f31-44ad-894b-161cdc29a4cf |
| C28 | BARO_CSB | In4.Cu | 2.259 | b062cc10-5664-4810-a98d-f453098ddcae |
| C28 | BARO_CSB | In4.Cu | 2.256 | dc884454-1255-4ed8-bf8f-ca376648c765 |
| C28 | BARO_CSB | In4.Cu | 2.160 | e0f0d6cf-e815-4e6a-8ea4-c5561288cd17 |
| C28 | BARO_CSB | In4.Cu | 1.570 | e2b33830-185e-43b5-aee9-9c1be854ae79 |
| C28 | BARO_INT | F.Cu | 0.407 | 6e1053f7-44b6-48ef-89af-2ef17afb9117 |
| C28 | BARO_INT | F.Cu | 0.327 | 7d22a227-b606-461f-ab8f-0e13e95603a6 |
| C28 | BARO_INT | F.Cu | 0.162 | e40db451-ca5f-49ec-acb5-113f3a57d192 |
| C28 | BARO_INT | In2.Cu | 3.189 | 247b8a0d-5b0e-4010-bf0f-a470b78ad865 |
| C28 | BARO_INT | In2.Cu | 1.188 | fe0eee66-9dc4-4a45-9f21-75b2ac6e5563 |
| C28 | +5V | B.Cu | 0.400 | 2fae0fc6-7312-4713-9a2e-6ccefc434342 |
| C28 | +5V | B.Cu | 3.695 | 874020a2-8517-4b99-a053-0a2a77f770cb |
| C28 | +5V | B.Cu | 1.551 | 9014c6d6-87fe-495b-8cb3-c93d795ffcce |
| C28 | +5V | B.Cu | 1.544 | d609e1a1-336b-4889-9068-c9bffe19e4dd |
| C28 | +5V | In2.Cu | 0.539 | 040d354f-7130-4093-9098-b9163998d1a0 |
| C28 | +5V | In2.Cu | 1.440 | a6ab8d54-80d5-4701-9ab4-fdd22cda2b54 |
| C28 | +5V | In2.Cu | 3.823 | dee0df1b-df22-45b0-9517-ac852a0950a9 |
| C28 | +5V | In2.Cu | 2.020 | fb6dacd5-c23e-4e9e-bc7d-741b5f50fb9a |
| C28 | +5V | In3.Cu | 0.190 | d12ff876-3b7b-4650-8651-79b32023ac61 |
| C28 | +5V | In3.Cu | 5.218 | fc144b94-1ea1-4eaf-8f43-b7c625d02d64 |
| C28 | +5V | In4.Cu | 9.156 | 5d18eb64-55c7-4b94-8dee-51f660804cfd |
| C28 | VBAT_IN | F.Cu | 2.359 | 56152a66-aa1e-4d90-ad9c-b7bfa8e7cd43 |
| C28 | VBAT_IN | F.Cu | 0.137 | 64638935-1740-4b37-bc08-a171c50011c2 |
| C28 | VBAT_IN | B.Cu | 1.425 | 3e49821c-c327-406c-824b-4bf13b51a2af |
| C28 | VBAT_IN | B.Cu | 0.265 | 682826fa-7f46-4264-a508-366fe61e2d25 |
| C28 | VBAT_IN | In3.Cu | 0.337 | 21c8862e-eda8-48a3-be63-7b39818f0762 |
| C28 | VBAT_IN | In3.Cu | 0.337 | 8fdc6e8b-730f-4131-9a4f-5ed44ee11392 |
| C28 | VBAT_IN | In3.Cu | 3.655 | 91206efe-211f-4259-845c-82e6a1bd4434 |
| C28 | VBAT_IN | In3.Cu | 4.470 | caad071d-df6d-499a-b6a4-9cf316e3ef98 |
| C28 | VBAT_IN | In3.Cu | 0.117 | e45f6c69-6e64-4da7-94c2-fd0868d4fa2e |
| C28 | VBAT | F.Cu | 1.024 | 7a65e39d-358a-49bc-85c0-2760598af89e |
| C28 | VBAT | B.Cu | 0.141 | 5f6a4140-4534-4461-9568-8cdaf9406454 |
| C28 | VBAT | B.Cu | 0.914 | 84f7c523-9f16-4b1b-8c25-908aee7f8d64 |
| C28 | VBAT | B.Cu | 0.739 | 90b72b37-a4f6-4f94-bff6-b11ec35615eb |
| C28 | VBAT | In2.Cu | 2.638 | aa2d2def-c530-4bde-9c31-c5fe242bcaab |
| C28 | VBAT | In3.Cu | 0.149 | 44786c7e-6bb1-4531-a4a4-1333ccc58383 |
| C28 | VBAT | In4.Cu | 1.554 | 0bccf5b7-39f8-4191-b918-a702d85748cd |
| C28 | UART2_RX | In4.Cu | 8.306 | 01d96587-9c7a-42b6-8472-92d2874e3a4b |
| C28 | UART2_RX | In4.Cu | 0.961 | 19b085a5-c994-4084-aee2-dbee82f716ab |
| C28 | UART2_RX | In4.Cu | 3.607 | 89b07494-37e3-42ee-8e68-807acdaf986d |
| C28 | UART2_RX | In4.Cu | 0.405 | bd7924d8-627a-4d5a-afd9-3a8c056bea63 |
| C28 | UART2_RX | In4.Cu | 0.789 | cd55f3fd-aee7-4e65-99d7-a82877c15e8e |
| C28 | UART2_RX | In4.Cu | 1.948 | e2c21ae6-8d8c-4fd5-9550-5ecf2590f86b |
| C28 | SD_DETECT | F.Cu | 10.721 | 8966a6ed-1d46-47d8-b2b9-6b6dad67e891 |
| C28 | SD_DETECT | F.Cu | 0.913 | 8ba46244-43c2-4cdd-ab82-ff1aa2450a38 |
| C28 | SD_DETECT | In4.Cu | 0.546 | 2a93e405-daa6-4f5e-af87-80a7eacec973 |
| C28 | SD_DETECT | In4.Cu | 0.862 | 4cd32eae-7d84-4700-8714-b5720387b912 |
| C28 | SD_DETECT | In4.Cu | 1.332 | 6aa6962c-469b-4e44-9016-1b0da4c76070 |
| C28 | SD_DETECT | In4.Cu | 0.658 | 815986b1-19a6-4d86-b096-a65fe2b0442d |
| C28 | UART8_RX | B.Cu | 1.312 | 52cbd240-1230-4dde-9c0d-bc6f3270460b |
| C28 | UART8_RX | B.Cu | 0.786 | ca8acd0f-c880-4306-9bad-14c75c68c756 |
| C28 | UART8_RX | In2.Cu | 0.134 | 069e585c-39da-450e-a8cf-a62ed3031165 |
| C28 | UART8_RX | In2.Cu | 7.202 | 2aab356c-1741-468b-8b36-a74468fcf96c |
| C28 | UART8_TX | B.Cu | 1.330 | 1165d941-c1d6-4ea8-80c6-b6173528806b |
| C28 | UART8_TX | B.Cu | 0.406 | 1a9177a5-29b3-4412-bc24-9c88df2c82a9 |
| C28 | UART8_TX | B.Cu | 1.003 | 1f2c1638-d776-45af-b2be-a5a59ff0fb8c |
| C28 | UART8_TX | B.Cu | 0.380 | 4aab626d-7af5-4536-9660-f1ae47a3d210 |
| C28 | UART8_TX | B.Cu | 0.385 | 7c6a91ec-5e5f-4035-b63b-22b32aea6667 |
| C28 | UART8_TX | B.Cu | 0.634 | a1dcbe0a-93be-4dee-b96b-35b069e2cd61 |
| C28 | UART8_TX | B.Cu | 3.190 | be66fbc6-412d-44f4-8efa-02a382d9e487 |
| C28 | UART8_TX | B.Cu | 1.181 | dc6b42c9-857c-4828-9ad6-da1eedbe1bf8 |
| C28 | UART8_TX | B.Cu | 1.611 | f1fc09d1-63b6-400f-9237-5466ab419b6e |
| C28 | BB_VAUX | B.Cu | 0.424 | 579b7096-a059-47e5-a482-5471e95f9a1b |
| C28 | BB_VAUX | B.Cu | 0.400 | bfb47c95-b68a-49e9-84bc-39fe1c26f096 |
| C28 | BB_VAUX | In2.Cu | 5.895 | 1cf241de-2736-43d1-bd33-6e91df4b057d |
| C29 | +3V3 | F.Cu | 0.334 | 01fd5bf6-eda1-45b2-ab6f-9fbb634949f3 |
| C29 | +3V3 | F.Cu | 4.582 | 1c318942-9914-4535-95ff-1d267452e86e |
| C29 | +3V3 | F.Cu | 0.527 | 38c99e4d-0035-48a1-ad18-b868d97a3148 |
| C29 | +3V3 | F.Cu | 0.269 | 88831e07-b70f-4e9f-845d-926bdb2e6146 |
| C29 | +3V3 | F.Cu | 1.688 | 9ae62ae6-6da1-44ed-b339-306f473932e0 |
| C29 | +3V3 | F.Cu | 0.206 | c25aec05-e569-4622-99ce-82bd84cd8207 |
| C29 | +3V3 | F.Cu | 0.838 | c3fbca03-1370-4c61-af68-52583cb20315 |
| C29 | +3V3 | F.Cu | 0.367 | d7a63977-9717-4eda-8b6d-16823194699e |
| C29 | +3V3 | F.Cu | 0.117 | fa79df36-becc-41d0-9644-a07a00a8fe31 |
| C29 | +3V3 | In4.Cu | 2.807 | cb1abaa0-4448-496e-b7d2-30bd087e0fe7 |
| C29 | I2C1_SDA | In3.Cu | 1.264 | 0e8b1b29-ef20-4fbc-9f5d-e623ce9ad433 |
| C29 | I2C1_SDA | In3.Cu | 1.691 | a11abe4e-5a96-4c4d-bd12-3b8eea44c352 |
| C29 | I2C1_SCL | F.Cu | 1.322 | 6753c22b-6911-457c-881a-0eff12bd4162 |
| C29 | I2C1_SCL | In2.Cu | 3.179 | 21bdc9d4-a392-4432-bf0d-788406a73070 |
| C29 | I2C1_SCL | In2.Cu | 0.766 | 523ba7b2-24d1-482c-82a9-f4b1b2dc1a01 |
| C29 | I2C1_SCL | In2.Cu | 4.790 | 6cece992-4a83-47d8-b55d-df81f84bd838 |
| C29 | I2C1_SCL | In2.Cu | 1.528 | 6da2034c-5cc8-400c-b6c7-9dcc4ce095f8 |
| C29 | I2C1_SCL | In2.Cu | 1.412 | a2d1809e-1281-4f14-b88f-a044787f539e |
| C29 | I2C1_SCL | In2.Cu | 1.424 | a78f0d29-05bf-4cc2-b70e-888da8575d60 |
| C29 | I2C1_SCL | In2.Cu | 2.173 | a8fdbc72-055a-43e8-8b24-ca33f2965940 |
| C29 | I2C1_SCL | In3.Cu | 0.688 | 2fb73336-84a6-413c-8248-2c64a152d0c6 |
| C29 | I2C1_SCL | In3.Cu | 2.320 | 576b4796-b152-4f32-b12e-1457206290d6 |
| C29 | RF_3V3 | In3.Cu | 2.866 | 2f302ce6-7fb7-42df-bf2a-fdfb3eae0ca1 |
| C29 | RF_3V3 | In3.Cu | 1.899 | 32b3283c-5c94-416b-95cd-9bbff9676219 |
| C29 | RF_3V3 | In3.Cu | 3.353 | a6994ff7-3849-4395-9d92-d2be2eab72d8 |
| C29 | BARO_CSB | F.Cu | 0.300 | 051c0147-cc01-4924-b80b-c94f23988749 |
| C29 | BARO_CSB | F.Cu | 0.061 | 3f8789ea-e7de-45a2-b3e1-2cf7ffe432fa |
| C29 | BARO_CSB | F.Cu | 2.404 | 69a9b647-63ad-4063-beaa-f2a5e759911f |
| C29 | BARO_CSB | F.Cu | 0.068 | b779d2d3-b360-46cd-8cf0-edf09dc4c47a |
| C29 | BARO_CSB | F.Cu | 0.400 | d3085c6f-cd1a-4adc-b71e-00008900d3f1 |
| C29 | BARO_CSB | In4.Cu | 2.160 | e0f0d6cf-e815-4e6a-8ea4-c5561288cd17 |
| C29 | BARO_INT | F.Cu | 0.407 | 6e1053f7-44b6-48ef-89af-2ef17afb9117 |
| C29 | BARO_INT | F.Cu | 0.327 | 7d22a227-b606-461f-ab8f-0e13e95603a6 |
| C29 | BARO_INT | F.Cu | 0.162 | e40db451-ca5f-49ec-acb5-113f3a57d192 |
| C29 | BARO_INT | In2.Cu | 3.189 | 247b8a0d-5b0e-4010-bf0f-a470b78ad865 |
| C29 | BARO_INT | In2.Cu | 0.271 | aca8a58a-af56-43ab-954e-066539e4e76f |
| C29 | BARO_INT | In2.Cu | 1.188 | fe0eee66-9dc4-4a45-9f21-75b2ac6e5563 |
| C29 | BARO_INT | In3.Cu | 1.687 | 0f9b6c96-e95c-4bfb-8d02-4b73bf40857e |
| C29 | BARO_INT | In3.Cu | 0.060 | 1bbf4640-36cd-45bb-9a31-c80f865594e9 |
| C29 | BARO_INT | In3.Cu | 0.156 | 7cff07be-360e-45e2-ae47-2b25bb235561 |
| C29 | +5V | B.Cu | 0.400 | 2fae0fc6-7312-4713-9a2e-6ccefc434342 |
| C29 | +5V | B.Cu | 1.544 | d609e1a1-336b-4889-9068-c9bffe19e4dd |
| C29 | VBAT | F.Cu | 0.336 | 440d688a-f2ee-4063-b920-4cd01157132b |
| C29 | VBAT | F.Cu | 0.046 | 4e418dc5-17d9-4189-9a50-99d9b94efbe7 |
| C29 | VBAT | In2.Cu | 2.320 | 647a029a-593c-441a-ad8e-57228c9f732e |
| C29 | VBAT | In2.Cu | 0.086 | 9b25cb94-4beb-469c-ba7c-e07cd5d70132 |
| C29 | VBAT | In3.Cu | 0.483 | 60dc220c-f560-4977-8164-d075bfdab9fd |
| C29 | VBAT | In3.Cu | 1.287 | a055f446-5d78-4126-a046-532c48787f63 |
| C29 | VBAT | In3.Cu | 0.176 | d21d46a8-c0d9-426c-8b2f-02c3da455c42 |
| C29 | VBAT | In3.Cu | 3.166 | ffdbce79-09b6-470f-90e4-3d0a8f763092 |
| C29 | SD_DETECT | In4.Cu | 0.493 | 66a947d9-73eb-469b-8cbe-666755e5552d |
| C29 | SD_DETECT | In4.Cu | 1.332 | 6aa6962c-469b-4e44-9016-1b0da4c76070 |
| C29 | SD_DETECT | In4.Cu | 1.187 | ad37e5d2-3ffd-4dcf-8125-5c6895d47469 |
| C29 | SD_DETECT | In4.Cu | 1.367 | b40ed70f-865c-454f-820b-798ee545cb42 |
| C29 | UART8_RX | B.Cu | 1.312 | 52cbd240-1230-4dde-9c0d-bc6f3270460b |
| C29 | UART8_RX | B.Cu | 0.786 | ca8acd0f-c880-4306-9bad-14c75c68c756 |
| C29 | UART8_TX | B.Cu | 1.003 | 1f2c1638-d776-45af-b2be-a5a59ff0fb8c |
| C29 | UART8_TX | B.Cu | 0.634 | a1dcbe0a-93be-4dee-b96b-35b069e2cd61 |
| C29 | UART8_TX | B.Cu | 1.181 | dc6b42c9-857c-4828-9ad6-da1eedbe1bf8 |

## DFM and via intersections

DRC warning types: track_dangling (45).
Via overlap lists same-net copper overlaps and separates drill overlap from annular-ring-only overlap. A via hole in a solderable pad, including J5.2, still needs review against the assembly process even where DRC passes.

| Pad | Pad net | Via net | Layer | Via x, y mm | Drill mm | Drill overlap | Via UUID |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C21.2 | GND | GND | F.Cu | 3.6135, 14.6165 | 0.200 | True | 299de8ee-2cac-4466-a327-1bfdec3078e8 |
| U4.1 | I2C1_SCL | I2C1_SCL | F.Cu | 3.6125, 10.7058 | 0.225 | True | 37af0094-6e1a-4c5d-b76a-4f164d607ffe |
| U4.4 | GND | GND | F.Cu | 5.3875, 12.3459 | 0.200 | True | dcc60fb4-703c-47a7-901e-09e7ea143ba9 |
| Y1.2 | GND | GND | F.Cu | 5.4979, 14.2500 | 0.250 | True | 67d7f7ae-7491-4674-b786-c8eebb2b4e0e |
| Y1.4 | GND | GND | F.Cu | 7.3722, 15.3222 | 0.200 | True | 8211c129-878f-44f7-95ff-a17bad626a83 |
| C56.2 | GND | GND | F.Cu | 37.1200, 9.0200 | 0.250 | True | c7b8c9c3-6afa-4cf8-b539-b8c7afb16473 |
| J8.1 | +5V | +5V | F.Cu | 5.3800, 19.0000 | 0.200 | True | 71c91709-be15-4e3b-a17a-1bb05140ce93 |
| J8.2 | GND | GND | F.Cu | 5.3800, 20.0852 | 0.200 | True | d065a8b7-43c7-4ce2-b044-f93a9600563f |
| J1.A4 | USB_VBUS | USB_VBUS | F.Cu | 20.4000, 8.1300 | 0.225 | True | 6c6884fb-941b-4ec6-b4ab-9ab15b613ea3 |
| J1.A6 | USB_DP | USB_DP | F.Cu | 18.2500, 9.2300 | 0.200 | False | ec260c77-b64e-4584-a274-187c9d4fa971 |
| J1.A7 | USB_DM | USB_DM | F.Cu | 17.7500, 9.2300 | 0.200 | False | 131703e1-bc67-49c9-aaeb-b60f631086e3 |
| J1.A9 | USB_VBUS | USB_VBUS | F.Cu | 15.6000, 8.8300 | 0.225 | True | c81d9e54-88aa-4a31-a5a1-e6113d6c2fc4 |
| J1.B4 | USB_VBUS | USB_VBUS | F.Cu | 15.6000, 8.8300 | 0.225 | True | c81d9e54-88aa-4a31-a5a1-e6113d6c2fc4 |
| J1.B9 | USB_VBUS | USB_VBUS | F.Cu | 20.4000, 8.1300 | 0.225 | True | 6c6884fb-941b-4ec6-b4ab-9ab15b613ea3 |
| R18.2 | BARO_CSB | BARO_CSB | F.Cu | 1.8989, 7.7932 | 0.200 | True | 415b3646-c50b-48cc-adde-17d1948d46bb |
| J2.4 | ESC_TLM | ESC_TLM | F.Cu | 18.5000, 30.6029 | 0.250 | True | 35b205d5-f630-4c62-8b27-885e27f3c96c |
| U2.5 | USB_VBUS | USB_VBUS | F.Cu | 12.3375, 4.2500 | 0.225 | True | 3e55c076-edc1-4442-83a6-0dd8cf7fb737 |
| U11.21 | GND | GND | F.Cu | 26.0000, 6.7000 | 0.200 | True | 06c4453f-221f-4a31-9671-75ad4410fe50 |
| U11.21 | GND | GND | F.Cu | 26.0000, 5.4400 | 0.200 | True | c5988158-175e-497a-9615-cddf7bc354d8 |
| U11.21 | GND | GND | F.Cu | 26.3600, 6.0400 | 0.200 | True | e0fd4cda-f359-42c1-9525-2c00561c4ad4 |
| U11.21 | GND | GND | F.Cu | 27.3200, 5.8000 | 0.200 | True | e966f68f-af43-4152-a226-194ae3dc7ce3 |
| R3.1 | VBAT | VBAT | F.Cu | 1.2826, 15.3583 | 0.200 | True | 7d9235dc-e2b7-4cec-aeb5-2cc40f6d3b9d |
| U1.4 | RF_MISO | RF_MISO | F.Cu | 10.2972, 14.1500 | 0.200 | True | 6a6e4444-6a04-49ac-bc71-c8380db6e82c |
| U1.6 | +3V3 | +3V3 | F.Cu | 10.4250, 15.1500 | 0.225 | True | 64c9b034-9441-4b0d-b3ba-12af6c6f748c |
| U1.29 | FLASH_SCK | FLASH_SCK | F.Cu | 13.0000, 25.5250 | 0.225 | True | 974fd2a3-ca00-40e3-9ca1-37d82b1483d9 |
| U1.31 | FLASH_MOSI | FLASH_MOSI | F.Cu | 14.0000, 25.5250 | 0.225 | True | 17bdb51b-f35e-4de8-b9be-f2ed3827f1d2 |
| U1.70 | USB_DM | USB_DM | F.Cu | 26.1250, 15.1500 | 0.200 | False | 15925ac9-e011-451a-819c-cb6728e58e0c |
| U1.71 | USB_DP | USB_DP | F.Cu | 26.1250, 14.6500 | 0.200 | False | d7158862-e8e1-41b3-aec5-c499f566e71c |
| U1.76 | SWCLK | SWCLK | F.Cu | 23.7000, 11.3750 | 0.200 | True | 6879d03e-4cf5-4a46-be0b-f599b68c3c4d |
| J17.3 | GND | GND | F.Cu | 9.8800, 9.0000 | 0.200 | True | 36aab849-a195-4381-b792-e998ba756c83 |
| J17.3 | GND | GND | F.Cu | 10.7412, 7.4661 | 0.200 | True | f306b7b9-8ad6-4666-9991-4c09f2f67c92 |
| R33.1 | M7 | M7 | B.Cu | 36.4615, 9.9318 | 0.225 | True | 0e909033-271e-4346-b96d-4109c6f1d32f |
| J9.MP | GND | GND | B.Cu | 5.3875, 12.3459 | 0.200 | False | dcc60fb4-703c-47a7-901e-09e7ea143ba9 |
| C12.2 | GND | GND | B.Cu | 26.0000, 6.7000 | 0.200 | True | 06c4453f-221f-4a31-9671-75ad4410fe50 |
| U10.11 | GND | GND | B.Cu | 9.8800, 9.0000 | 0.200 | False | 36aab849-a195-4381-b792-e998ba756c83 |
| U10.11 | GND | GND | B.Cu | 9.8800, 9.0000 | 0.200 | False | 36aab849-a195-4381-b792-e998ba756c83 |
| U10.11 | GND | GND | B.Cu | 9.4600, 9.1800 | 0.200 | True | e6a2eced-d251-4d36-8cdf-60fa210838de |
| U10.11 | GND | GND | B.Cu | 9.8800, 9.0000 | 0.200 | True | 36aab849-a195-4381-b792-e998ba756c83 |
| U10.11 | GND | GND | B.Cu | 9.4600, 9.1800 | 0.200 | True | e6a2eced-d251-4d36-8cdf-60fa210838de |
| U10.11 | GND | GND | B.Cu | 10.7412, 7.4661 | 0.200 | True | f306b7b9-8ad6-4666-9991-4c09f2f67c92 |
| U10.11 | GND | GND | B.Cu | 10.7412, 7.4661 | 0.200 | True | f306b7b9-8ad6-4666-9991-4c09f2f67c92 |
| J5.2 | UART2_TX | UART2_TX | B.Cu | 8.6250, 13.8000 | 0.225 | True | 3aad8652-2b27-4a97-925e-8a25eb4cc02d |
| J5.3 | UART2_RX | UART2_RX | B.Cu | 8.6500, 11.8960 | 0.200 | True | 8d39b23f-ce48-4fd5-abce-110ecf6e3fa9 |
| U6.5 | FLASH_MOSI | FLASH_MOSI | B.Cu | 28.3950, 7.6625 | 0.225 | False | 51a340a4-cf8a-4f47-aab9-915348645fcd |
| R13.1 | CC1 | CC1 | B.Cu | 19.7600, 7.5500 | 0.225 | True | 0d561bc6-f203-4c5b-a336-0ad592dab66b |

| DRC rule | Net | Layer(s) | Length mm | UUID |
| --- | --- | --- | --- | --- |
| track_dangling | +3V3 | F.Cu | 2.178 | 93ae1039-c1ed-4a6e-bcce-85beab6beb64 |
| track_dangling | +3V3 | In3.Cu | 5.978 | cba14294-955e-41c1-bd8d-c830b1df2adf |
| track_dangling | +3V3 | In4.Cu | 6.604 | e5933fea-2328-4104-b0d6-481c3cc0d4d0 |
| track_dangling | RF_CS | In2.Cu | 2.116 | 8ca144a6-749d-4425-877e-4ba8387e49eb |
| track_dangling | GND | In3.Cu | 0.723 | 0150c4c2-0c32-4602-919e-392f9bcbfcf6 |
| track_dangling | I2C1_SDA | F.Cu | 2.041 | cee4feb2-98a3-4b2b-9c94-878695c44e0a |
| track_dangling | I2C1_SDA | F.Cu | 1.008 | dc738dae-c41a-4ecd-9323-42d541389069 |
| track_dangling | I2C1_SCL | B.Cu | 1.100 | 2e4b4c84-bf09-48a8-a961-d6e999db6c71 |
| track_dangling | I2C1_SCL | In2.Cu | 3.179 | 21bdc9d4-a392-4432-bf0d-788406a73070 |
| track_dangling | I2C1_SCL | In2.Cu | 0.221 | be039efc-3cbd-4a97-a128-2295548cf4ac |
| track_dangling | +5V | B.Cu | 0.508 | e84ade66-0cdf-409d-a969-ecdc396f0d18 |
| track_dangling | +5V | In2.Cu | 3.059 | 23e72874-a330-4e56-b1d4-85231a97f7ba |
| track_dangling | +5V | In4.Cu | 0.177 | d938cf1d-a743-47ce-882a-b3672e0b00a8 |
| track_dangling | GPS_TX | F.Cu | 1.355 | e3913cf8-30f0-42ef-b4b3-5232f1943157 |
| track_dangling | M2 | In3.Cu | 3.462 | 85f48671-9c9b-4ff6-8224-13f1fca888f6 |
| track_dangling | M2 | In3.Cu | 1.706 | 9d692bbe-a87c-476b-a166-d16bd2cf9ee4 |
| track_dangling | RF_GDO0 | In4.Cu | 10.620 | 2e9949ee-8e5e-4dc5-9181-9b2f5f9ee859 |
| track_dangling | RF_MOSI | In4.Cu | 2.757 | fa1af1db-8c79-4f52-a7d8-253c4ebe4fb4 |
| track_dangling | M8 | F.Cu | 1.651 | 8b2c8025-7afa-4f72-9426-9b2ac5352dbb |
| track_dangling | M8 | In3.Cu | 0.226 | 9444b3fe-2ca1-4edb-b6c0-92a0afd1d49f |
| track_dangling | M8 | In3.Cu | 1.287 | f19e63c3-00ea-4570-b3db-0fa8668778b8 |
| track_dangling | M8 | In4.Cu | 1.184 | 60d6561a-4382-43dc-93c5-aec79f2b3bc3 |
| track_dangling | M8 | In4.Cu | 1.149 | f91bdc06-74c4-4e2b-8187-85f06434c95c |
| track_dangling | VBAT | F.Cu | 1.024 | 7a65e39d-358a-49bc-85c0-2760598af89e |
| track_dangling | VBAT | In2.Cu | 2.472 | c6d93aa5-d415-43b6-931b-1caf12329cdf |
| track_dangling | VBAT | In3.Cu | 11.646 | 17712559-f567-4ce9-baf0-c2ff94295489 |
| track_dangling | VBAT | In3.Cu | 2.929 | 18f868c7-1c08-4c69-852d-dbab3830e74f |
| track_dangling | VBAT | In3.Cu | 3.166 | ffdbce79-09b6-470f-90e4-3d0a8f763092 |
| track_dangling | VBAT | In4.Cu | 1.554 | 0bccf5b7-39f8-4191-b918-a702d85748cd |
| track_dangling | CUR_DIV | B.Cu | 0.948 | 6127ff1e-a3df-46ed-b4e4-9e2a009ccd0b |
| track_dangling | NRST | B.Cu | 1.445 | 3551a274-0e74-44ff-83f3-f8a7b1b28462 |
| track_dangling | NRST | In4.Cu | 0.000 | b49c7ce6-9bf2-4554-b0db-a0f700142c27 |
| track_dangling | UART2_RX | F.Cu | 4.788 | 6231588d-d9b0-417d-abec-7094cbd27156 |
| track_dangling | FLASH_CS | In3.Cu | 16.852 | 0e4e2402-1178-4fa8-bf73-40c1bb0a546e |
| track_dangling | SD_D1 | In4.Cu | 0.182 | 5e237d6f-0690-47c3-a8c7-239ae6cbdbe0 |
| track_dangling | USB_VBUS_SENSE | In3.Cu | 6.317 | 68c19dcc-b3f0-456c-b302-41cfe6f9d977 |
| track_dangling | SWDIO | B.Cu | 0.818 | 341652fa-6ee2-484d-bca8-a6788e82ae9d |
| track_dangling | SWDIO | In2.Cu | 0.545 | 266e27f9-a293-4df4-a37a-15c196682b09 |
| track_dangling | SWCLK | In3.Cu | 1.843 | 9266c40a-9276-41f6-8de3-84256ea49156 |
| track_dangling | SD_D2 | F.Cu | 0.014 | 3dc266ee-bb64-4f3c-ba60-d30278cbc625 |
| track_dangling | SD_D2 | In2.Cu | 1.943 | fd0a1753-758a-488e-8f7e-a0cf85b8513a |
| track_dangling | SD_CMD | F.Cu | 0.560 | d5a6a377-58ee-4e34-a9bc-7b977827f9e7 |
| track_dangling | SWO | In3.Cu | 1.134 | f98de3df-61aa-4500-b87b-4f39371b1dcb |
| track_dangling | UART8_TX | B.Cu | 1.181 | dc6b42c9-857c-4828-9ad6-da1eedbe1bf8 |
| track_dangling | UART8_TX | In3.Cu | 0.273 | 72e8abf2-49e5-45ac-9126-069cfbd6e41d |

The via length in this table is the assumed drilled span. Track length is the length of the DRC-reported track item, which can include copper beyond the open end.

## Reproduce

From this folder, run `run.ps1`. It invokes the KiCad 10 CLI on the original layout and schematic without a save flag, then regenerates the extraction and this report. The runner checks the source hashes before and after.
