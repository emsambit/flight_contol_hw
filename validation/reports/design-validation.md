> **Historical — FC-01 Rev A archive (76d9246519f39f75be45877dcd198cc5107eab76).** Evidence applies to Rev A only. Use revision-pinned Rev C evidence for Rev C gate decisions.

# Rev A design validation

## Phase 1 — Requirements and parts

**WARNING.** The source index and design notes record the candidate part numbers, device pinouts, supply ranges, application guidance, and process assumptions. KiCad library land patterns were selected by package. Complete sourcing, passive qualification, and a dimension-by-dimension footprint review are open.

Evidence: `datasheets/SOURCES.md`, manufacturer PDFs, and `documentation/design-notes.md`.

## Phase 2 — Electrical schematic

**PASS for the checks run.** KiCad 10.0.8 reported zero ERC violations. A separate script compared 24 critical netlist connections against the recorded intent. The schematic PDF was rendered and visually inspected. The schematic includes USB-C bench power, INA226 input monitoring, TMP117 local temperature, SPI flash, SWD, UART, reset and boot pads, and status LEDs.

Evidence: native schematic and libraries, `hardware/schematics/FC01-RevA.pdf`, `validation/erc/erc.json`, and `validation/reports/netlist-check.txt`.

## Phase 3 — PCB

**PASS for outline and layer count.** The native board has a 35.000 × 35.000 mm outline, six copper layers, nominal 1.600 mm thickness, and footprints on both sides. L2 and L5 carry ground fills. L3 and L4 carry internal routes, with a local 3.3 V fill on L4.

**WARNING for fabrication and assembly.** The candidate factory stack-up and cable and probe envelopes require written confirmation. The output contains editable landing patterns and routing. Independent dimensions, component heights, stack-up, and assembly feasibility have yet to be signed off.

Evidence: native PCB and `validation/reports/board-statistics.json`.

## Phase 4 — Design verification

| Check | Result | Evidence or limitation |
|---|---|---|
| Schematic ERC | PASS | 0 violations. |
| Selected schematic nets | PASS | 24 automated net membership checks. |
| PCB-to-schematic parity | PASS | 0 parity issues. |
| PCB route connectivity | PASS | 0 unconnected items in KiCad's DRC. |
| DRC | FAIL | 4 hole-clearance errors at J1. The calculated clearance is 0.1944 mm and the active board constraint is 0.2500 mm. No exclusions were added. |
| Symbol pin / pad numbering | PASS | All 52 footprint pad identifiers matched the schematic pin identifiers. |
| Footprint dimensions, orientation and access | WARNING | The pad-number comparison and DRC do not establish solder-joint fit, polarity, cable access, or probe ergonomics. Independent review is open. |
| USB, power, and measurement layout | WARNING | USB pair impedance and return paths, LDO load and thermal margins, shunt Kelvin geometry, and sensor thermal isolation require engineering review. |
| Physical functionality and thermal accuracy | NOT TESTED | No assembled hardware. |

Evidence: `validation/drc/drc.json`, `validation/erc/erc.json`, `validation/check-netlist.py`, and the native files.

To repeat the net membership check, export KiCad XML and run the validation script with Python 3.

```powershell
kicad-cli sch export netlist --format kicadxml -o design.xml hardware/kicad/FC01-RevA.kicad_sch
python validation/check-netlist.py design.xml
```

## Phase 5 — Manufacturing release

**FAIL.** The unresolved DRC errors and pending engineering verification keep release on hold. Fabrication and assembly exports were withheld. See `documentation/manufacturing-limitations.md` for the release actions and first bench checks.
