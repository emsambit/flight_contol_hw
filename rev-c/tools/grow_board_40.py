"""Grow the Rev C board from 38 x 36 mm to 40 x 40 mm, keeping the 30.5 mm M3 pattern centred (holes at 4.75 / 35.25).
Everything moves by (+2, +2). The edge connectors are then moved back out to the new edge (J1 up, J7/J8/J9 left, J2 down)
and the full-board zones are re-outlined. Run once, on the 38 x 36 board."""
import os, pcbnew
BOARD = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "FC01-RevC.kicad_pcb")
b = pcbnew.LoadBoard(BOARD); MM = pcbnew.FromMM; mm = pcbnew.ToMM
ol = b.GetBoardEdgesBoundingBox()
if round(mm(ol.GetWidth())) != 38 or round(mm(ol.GetHeight())) != 36: raise SystemExit("board is not 38 x 36 - already grown?")
d = pcbnew.VECTOR2I(MM(2), MM(2))
FP = {f.GetReference(): f for f in b.GetFootprints()}
EDGE = {"J1": (0, -2), "J7": (-2, 0), "J8": (-2, 0), "J9": (-2, 0), "J2": (0, 2)}   # back out to the new edge
for f in b.GetFootprints():
    dx, dy = EDGE.get(f.GetReference(), (0, 0))
    f.Move(pcbnew.VECTOR2I(MM(2 + dx), MM(2 + dy)))
for t in b.GetTracks(): t.Move(d)
ZONES = [b.GetArea(i) for i in range(b.GetAreaCount())]
for z in ZONES: z.Move(d)
for g in list(b.GetDrawings()):
    if g.GetLayer() == pcbnew.Edge_Cuts: b.Remove(g)
    else: g.Move(d)
def seg(x0, y0, x1, y1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05))
    s.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0))); s.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1))); b.Add(s)
for a in ((0, 0, 40, 0), (40, 0, 40, 40), (40, 40, 0, 40), (0, 40, 0, 0)): seg(*a)
for z in ZONES:
    if z.GetIsRuleArea(): continue
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for x, y in ((0.5, 0.5), (39.5, 0.5), (39.5, 39.5), (0.5, 39.5)): ps.Append(MM(x), MM(y))
    z.SetOutline(ps)
b.Save(BOARD); print("grown to 40 x 40")
