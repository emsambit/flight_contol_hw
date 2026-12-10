"""Place every reference designator on the silkscreen where it overlaps no pad, other silk or the board edge; hide it if
there is no such spot (the assembly drawing and the CPL still carry every designator).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I rev-c/tools/tidy_silk.py

Candidates per part: centred above, below, left and right of the courtyard (vertical text on the sides), then the same
spots 0.5 mm further out. Mounting holes keep no designator."""
import os
import pcbnew
BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "FC01-RevC.kicad_pcb")
MM = pcbnew.FromMM; mm = pcbnew.ToMM
b = pcbnew.LoadBoard(BOARD)
E = b.GetBoardEdgesBoundingBox()
X0, Y0, X1, Y1 = mm(E.GetLeft()) + 0.3, mm(E.GetTop()) + 0.3, mm(E.GetRight()) - 0.3, mm(E.GetBottom()) - 0.3

# Polarity marks: J17 servo supply, right of its pads (pad 1 SERVO+ at y 33.5, pad 2 GND at y 36.5); J3 battery, above
# its pads (pad 1 VBAT_IN at x 10.05, pad 2 GND at x 13.05, lands start at y 33.9)
have = {(d.GetText(), round(mm(d.GetPosition().x), 2), round(mm(d.GetPosition().y), 2)) for d in b.GetDrawings() if d.GetClass() == "PCB_TEXT"}
# J18 RPM input (bottom side): "G" above its GND pad (pad 2 at y 34.7; the signal pad 1 is at y 36.2, next to D11).
for txt, x, y, side in (("+", 31.6, 33.5, "F"), ("-", 31.6, 36.5, "F"), ("+", 10.05, 33.25, "F"), ("-", 13.05, 33.25, "F"),
                        ("G", 1.6, 33.55, "B")):
    if (txt, x, y) in have: continue
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y)))
    t.SetLayer(pcbnew.F_SilkS if side == "F" else pcbnew.B_SilkS); t.SetMirrored(side == "B")
    t.SetTextSize(pcbnew.VECTOR2I(MM(1.0), MM(1.0))); t.SetTextThickness(MM(0.15)); b.Add(t)   # FIX-033: 1.0 mm / 0.15 mm

def box(bb, grow=0.0):
    return (mm(bb.GetLeft()) - grow, mm(bb.GetTop()) - grow, mm(bb.GetRight()) + grow, mm(bb.GetBottom()) + grow)
def hit(a, c): return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]

fps = sorted(b.GetFootprints(), key=lambda f: -box(f.GetBoundingBox(False, False))[2] + box(f.GetBoundingBox(False, False))[0])
side = lambda f: "B" if f.IsFlipped() else "F"
pads = {"F": [], "B": []}
for p in b.GetPads():
    for s, L in (("F", pcbnew.F_Mask), ("B", pcbnew.B_Mask)):
        if p.IsOnLayer(L) or p.GetDrillSize().x > 0: pads[s].append(box(p.GetBoundingBox(), 0.15))
silk = {"F": [], "B": []}              # footprint outline graphics (not texts) on each silk layer
for f in fps:
    for g in f.GraphicalItems():
        if g.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS) and g.GetClass() != "PCB_TEXT" and g.GetClass() != "FP_TEXT":
            silk["F" if g.GetLayer() == pcbnew.F_SilkS else "B"].append(box(g.GetBoundingBox(), 0.1))
placed = {"F": [], "B": []}
for d in b.GetDrawings():                # board-level silk texts (header and J17 labels)
    if d.GetClass() == "PCB_TEXT" and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
        placed["F" if d.GetLayer() == pcbnew.F_SilkS else "B"].append(box(d.GetBoundingBox(), 0.1))
moved = hidden = 0
for f in fps:                                # only reference designators go on the silkscreen: no values, MPNs or other fields
    for fld in f.GetFields():
        if not fld.IsReference() and fld.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS): fld.SetVisible(False)
for f in fps:
    ref = f.Reference(); s = side(f)
    if f.GetReference().startswith("H"):
        ref.SetVisible(False); continue
    cy = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    c = box(cy.BBox()) if cy.OutlineCount() else box(f.GetBoundingBox(False, False))
    cx, cyy = (c[0] + c[2]) / 2, (c[1] + c[3]) / 2
    ref.SetVisible(True)
    best = None
    for gap in (0.0, 0.5):
        for ang, x, y in ((0, cx, None), (0, cx, "below"), (90, "left", cyy), (90, "right", cyy)):
            ref.SetTextAngleDegrees(ang)
            t = box(ref.GetBoundingBox()); w, h = t[2] - t[0], t[3] - t[1]
            px = c[0] - gap - w / 2 - 0.05 if x == "left" else c[2] + gap + w / 2 + 0.05 if x == "right" else x
            py = (c[1] - gap - h / 2 - 0.05) if y is None else (c[3] + gap + h / 2 + 0.05) if y == "below" else y
            ref.SetPosition(pcbnew.VECTOR2I(MM(px), MM(py)))
            t = box(ref.GetBoundingBox())
            if t[0] < X0 or t[1] < Y0 or t[2] > X1 or t[3] > Y1: continue
            if any(hit(t, o) for o in pads[s] + silk[s] + placed[s]): continue
            best = t; break
        if best: break
    if best: placed[s].append(best); moved += 1
    else: ref.SetVisible(False); hidden += 1
b.Save(BOARD)
print(f"designators placed {moved}, hidden {hidden}")
