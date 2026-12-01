"""Add 4x M2 non-plated mounting holes (KiCad stock MountingHole_2.2mm_M2, board-only, no BOM/pos entry).
Positions were picked by clearance search on Rev B (the 56 x 52 mm outline has no free bottom-left corner):
  H1 (3, 3)  H2 (53, 3)  H3 (53.6, 48.6)  H4 (30, 49.2)  -> every courtyard >= 2.5 mm, copper >= 2.2 mm from centre.
Not a standard pattern: check against the enclosure before fabrication."""
import os, sys, pcbnew
HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "kicad", "FC01-RevA.kicad_pcb")
LIB = os.path.join(HERE, "..", "libraries", "MountingHole.pretty")
HOLES = {"H1": (3.0, 3.0), "H2": (53.0, 3.0), "H3": (53.6, 48.6), "H4": (30.0, 49.2)}
b = pcbnew.LoadBoard(PCB)
for ref, (x, y) in HOLES.items():
    if b.FindFootprintByReference(ref): print(ref, "already present"); continue
    f = pcbnew.FootprintLoad(LIB, "MountingHole_2.2mm_M2")
    f.SetFPIDAsString("MountingHole:MountingHole_2.2mm_M2")
    f.SetReference(ref); f.SetValue("M2 mounting hole")
    f.SetBoardOnly(True); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
    f.Reference().SetVisible(False)
    f.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))); b.Add(f)
    print("added", ref, x, y)
b.Save(PCB)
# board title silkscreen ran over H4; move it right and mark the revision
for d in b.GetDrawings():
    if isinstance(d, pcbnew.PCB_TEXT) and d.GetText().startswith("FC-01 REV"):
        d.SetText("FC-01 REV B"); d.SetPosition(pcbnew.VECTOR2I(pcbnew.FromMM(38.2), d.GetPosition().y)); print("title moved")
b.Save(PCB)
