# FC-01 Rev C critical layout rework

KiCad 10.0.8 reports zero open connections, zero geometric DRC errors, 22 warnings, zero schematic ERC violations, and zero PCB-to-schematic differences after zone refill. The warnings concern dangling tracks. Processor, components, outline, six-layer count, connector pin assignments, and separate servo power are preserved. The moved or rotated footprints are C11, C49, C50, J16, Y2. The servo column legend moved below the header bank.

## Measured copper

The lengths are sums of copper segments per net and include branches. They do not measure end-to-end signal skew or impedance.

| Net | Copper before | Copper after | Vias before → after | Final layers |
|---|---:|---:|---:|---|
| BUCK_SW | 40.81 mm | 14.51 mm | 4 → 0 | B.Cu |
| BUCK_BST | 15.04 mm | 7.66 mm | 2 → 0 | B.Cu |
| RF_ANT | 19.12 mm | 4.53 mm | 3 → 0 | F.Cu |
| RF_XQ1 | 21.27 mm | 10.76 mm | 3 → 0 | F.Cu |
| RF_XQ2 | 12.96 mm | 5.86 mm | 2 → 0 | F.Cu |
| HSE_IN | 10.41 mm | 10.41 mm | 1 → 1 | B.Cu, F.Cu |
| HSE_OUT | 22.61 mm | 22.61 mm | 4 → 4 | B.Cu, F.Cu, In3.Cu, In4.Cu |
| USB_DP | 53.38 mm | 62.43 mm | 4 → 5 | F.Cu, In2.Cu, In3.Cu |
| USB_DM | 23.59 mm | 23.59 mm | 2 → 2 | F.Cu, In2.Cu |

The switching node and bootstrap connection now stay on the back copper. The narrowest switching-node segment is 0.16 mm. The antenna feed and CC2500 crystal use the top copper without signal vias. The antenna connector was rotated in place, and the shunt capacitor ground uses a via in its land.

## Fabrication blockers

- Validate the 3.3 V switching loop, current carrying width, and input/output bypass placement. The main inductor position is unchanged.
- The STM32 HSE oscillator placement and USB differential geometry remain unresolved. USB DP currently has more routed copper after clearing space for the RF crystal. Re-route the pair together and verify USB and RF impedances against a chosen stackup.
- Confirm 0.10 mm trace/space and 0.20 mm finished drill capability, plus filled/capped-via assembly requirements where applicable. Review the remaining DRC warnings.

No assembled-board or flight tests were run. Hold fabrication while the release blockers are open.
