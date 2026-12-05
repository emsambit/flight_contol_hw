# Rev C fabrication notes

**Fabrication hold.** Use this schedule for CAM review. Release requires closing the routing, impedance, and DFM gates in [Routing status](ROUTING-STATUS.md).

## Intentional via-in-pad schedule

Order IPC-4761 Type VII epoxy-filled and copper-capped plated through vias (POFV) at the locations below. Dimensions are in millimeters using the KiCad board origin. Include this schedule in the CAM drawing and order notes. Confirm cap flatness, solder-mask openings, and paste apertures with the assembly provider.

| Pad | Net | X | Y | Nominal drill |
| --- | --- | ---: | ---: | ---: |
| J5.2 | UART2_TX | 8.6250 | 13.8000 | 0.2250 |
| U10.11 | GND | 9.4600 | 9.1800 | 0.2000 |
| U10.11 | GND | 9.8800 | 9.0000 | 0.2000 |
| U11.21 | GND | 26.0000 | 5.4400 | 0.2000 |
| U11.21 | GND | 26.0000 | 6.7000 | 0.2000 |
| U11.21 | GND | 26.3600 | 6.0400 | 0.2000 |
| U11.21 | GND | 27.3200 | 5.8000 | 0.2000 |
| Y1.2 | GND | 5.4979 | 14.2500 | 0.2500 |
| Y1.4 | GND | 7.3722 | 15.3222 | 0.2000 |

## Open intersections

Opposite-side and adjacent-land overlaps at scheduled drill coordinates still require separate CAM review, including J17.3 at the U10 drill and C12.2 at the U11 drill. The list below includes every unresolved extracted pad/via pair, including annular-ring-only overlaps.

| Pad | Layer | Via X | Via Y | Nominal drill | Drill intersects land |
| --- | --- | ---: | ---: | ---: | --- |
| C21.2 | F.Cu | 3.6135 | 14.6165 | 0.2000 | Yes |
| U4.1 | F.Cu | 3.6125 | 10.7058 | 0.2250 | Yes |
| U4.4 | F.Cu | 5.3875 | 12.3459 | 0.2000 | Yes |
| C56.2 | F.Cu | 37.1200 | 9.0200 | 0.2500 | Yes |
| J8.1 | F.Cu | 5.3800 | 19.0000 | 0.2000 | Yes |
| J8.2 | F.Cu | 5.3800 | 20.0852 | 0.2000 | Yes |
| J1.A4 | F.Cu | 20.4000 | 8.1300 | 0.2250 | Yes |
| J1.A6 | F.Cu | 18.2500 | 9.2300 | 0.2000 | No |
| J1.A7 | F.Cu | 17.7500 | 9.2300 | 0.2000 | No |
| J1.A9 | F.Cu | 15.6000 | 8.8300 | 0.2250 | Yes |
| J1.B4 | F.Cu | 15.6000 | 8.8300 | 0.2250 | Yes |
| J1.B9 | F.Cu | 20.4000 | 8.1300 | 0.2250 | Yes |
| R18.2 | F.Cu | 1.8989 | 7.7932 | 0.2000 | Yes |
| J2.4 | F.Cu | 18.5000 | 30.6029 | 0.2500 | Yes |
| U2.5 | F.Cu | 12.3375 | 4.2500 | 0.2250 | Yes |
| R3.1 | F.Cu | 1.2826 | 15.3583 | 0.2000 | Yes |
| U1.4 | F.Cu | 10.2972 | 14.1500 | 0.2000 | Yes |
| U1.6 | F.Cu | 10.4250 | 15.1500 | 0.2250 | Yes |
| U1.29 | F.Cu | 13.0000 | 25.5250 | 0.2250 | Yes |
| U1.31 | F.Cu | 14.0000 | 25.5250 | 0.2250 | Yes |
| U1.70 | F.Cu | 26.1250 | 15.1500 | 0.2000 | No |
| U1.71 | F.Cu | 26.1250 | 14.6500 | 0.2000 | No |
| U1.76 | F.Cu | 23.7000 | 11.3750 | 0.2000 | Yes |
| J17.3 | F.Cu | 9.8800 | 9.0000 | 0.2000 | Yes |
| J17.3 | F.Cu | 10.7412 | 7.4661 | 0.2000 | Yes |
| R33.1 | B.Cu | 36.4615 | 9.9318 | 0.2250 | Yes |
| J9.MP | B.Cu | 5.3875 | 12.3459 | 0.2000 | No |
| C12.2 | B.Cu | 26.0000 | 6.7000 | 0.2000 | Yes |
| U10.11 | B.Cu | 10.7412 | 7.4661 | 0.2000 | Yes |
| U10.11 | B.Cu | 10.7412 | 7.4661 | 0.2000 | Yes |
| J5.3 | B.Cu | 8.6500 | 11.8960 | 0.2000 | Yes |
| U6.5 | B.Cu | 28.3950 | 7.6625 | 0.2250 | No |
| R13.1 | B.Cu | 19.7600 | 7.5500 | 0.2250 | Yes |
