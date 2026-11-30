# GAGANBOT FC-01 Rev A

**Engineering draft. Fabrication release is on hold.**

FC-01 is a standalone bench board for board-temperature measurement, USB input-current and voltage monitoring, and diagnostic logging. Open `hardware/kicad/FC01-RevA.kicad_pro` with KiCad 10.0.8. The schematic and PCB are editable. Keep the project-relative symbol and footprint libraries alongside the files.

- `hardware/schematics/FC01-RevA.pdf` is the schematic review copy.
- `datasheets` contains manufacturer documents and the source index.
- `documentation/design-notes.md` records interface and power decisions.
- `validation` contains the KiCad rules reports and release assessment.

Run the following from the package root with KiCad 10.0.8 on PATH.

```powershell
kicad-cli sch erc --format json --exit-code-violations -o erc.json hardware/kicad/FC01-RevA.kicad_sch
kicad-cli pcb drc --format json --schematic-parity --exit-code-violations -o drc.json hardware/kicad/FC01-RevA.kicad_pcb
```

No board has been built or physically tested.

## Updated prototype candidate

The [prototype review package](prototype-review/README.md) contains the revised KiCad design and final automated checks. Its [assembly release review](prototype-review/validation/release-review.md) records the remaining USB, power, fabrication, and bench validation gates.
