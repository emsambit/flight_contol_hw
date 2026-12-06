"""place_parts.py <board> <plan.json> <out_board>
plan: {"fixed": {"REF": [x, y, rot, side]}, "auto": {"REF": [tx, ty, "B"|"F"|"any"]}, "keepout": [[side, x0, y0, x1, y1], ...]}
Fixed parts are placed first. Every other part whose courtyard collides with a fixed part (or sits in a keep-out) is evicted
and re-placed with the "auto" parts: nearest legal spot to its target (default: where it was), spiral search, 4 rotations,
same side preferred. Prints every move."""
import sys, json, math, pcbnew
b = pcbnew.LoadBoard(sys.argv[1]); plan = json.load(open(sys.argv[2])); mm = pcbnew.ToMM; MM = pcbnew.FromMM
FP = {f.GetReference(): f for f in b.GetFootprints()}
ol = b.GetBoardEdgesBoundingBox(); EX0, EY0, EX1, EY1 = mm(ol.GetLeft()), mm(ol.GetTop()), mm(ol.GetRight()), mm(ol.GetBottom())
def crt(f):
    s = f.GetCourtyard(pcbnew.B_CrtYd if f.IsFlipped() else pcbnew.F_CrtYd)
    bb = s.BBox() if s.OutlineCount() else f.GetBoundingBox(False, False)
    return (mm(bb.GetLeft()), mm(bb.GetTop()), mm(bb.GetRight()), mm(bb.GetBottom()))
def inter(a, c): return a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
def put(f, x, y, rot, side):
    if (side == "B") != f.IsFlipped(): f.Flip(f.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); f.SetOrientationDegrees(rot)
def holes_of(f): return [(mm(p.GetPosition().x), mm(p.GetPosition().y), mm(max(p.GetSize(pcbnew.F_Cu).x, p.GetSize(pcbnew.F_Cu).y)) / 2) for p in f.Pads() if p.GetDrillSize().x > 0]
fixed = plan.get("fixed", {}); auto = dict(plan.get("auto", {})); keep = plan.get("keepout", [])
for h in ("H1", "H2", "H3", "H4"):      # M3 standoff / screw head: both sides
    hx, hy = mm(FP[h].GetPosition().x), mm(FP[h].GetPosition().y)
    for sd in ("F", "B"): keep.append([sd, hx - 3.3, hy - 3.3, hx + 3.3, hy + 3.3])
orig = {r: (mm(f.GetPosition().x), mm(f.GetPosition().y), f.GetOrientationDegrees(), "B" if f.IsFlipped() else "F") for r, f in FP.items()}
for r, (x, y, rot, side) in fixed.items(): put(FP[r], x, y, rot, side)
placed = set(fixed)
# evict
def side_of(f): return "B" if f.IsFlipped() else "F"
for r, f in FP.items():
    if r in placed or r in auto or r.startswith("H"): continue
    c = crt(f); s = side_of(f)
    hit = any(side_of(FP[q]) == s and inter(c, crt(FP[q])) for q in placed)
    hit = hit or any(k[0] == s and inter(c, k[1:]) for k in keep)
    hh = [h for q in FP if q != r for h in holes_of(FP[q])]   # any other part's drilled pad (both sides)
    hit = hit or any(inter(c, (hx - hr - 0.2, hy - hr - 0.2, hx + hr + 0.2, hy + hr + 0.2)) for hx, hy, hr in hh)
    if hit: auto[r] = [orig[r][0], orig[r][1], s]
print("evicted/auto:", sorted(auto))
movable = set(auto)
def legal(f, others_boxes, holes):
    c = crt(f)
    if c[0] < EX0 + 0.3 or c[1] < EY0 + 0.3 or c[2] > EX1 - 0.3 or c[3] > EY1 - 0.3: return False
    s = side_of(f)
    if any(inter(c, o) for o in others_boxes[s]): return False
    if any(k[0] == s and inter(c, k[1:]) for k in keep): return False
    if any(inter(c, (hx - hr - 0.2, hy - hr - 0.2, hx + hr + 0.2, hy + hr + 0.2)) for hx, hy, hr in holes): return False
    if f.GetReference() in ("J4",) or any(p.GetDrillSize().x > 0 for p in f.Pads()):   # THT part: needs both sides clear
        o = "F" if s == "B" else "B"
        if any(inter(c, ob) for ob in others_boxes[o]): return False
    return True
# boxes of everything that stays
def boxes(excl):
    bx = {"F": [], "B": []}; holes = []
    for r, f in FP.items():
        if r in excl: continue
        bx[side_of(f)].append(crt(f)); holes += holes_of(f)
    return bx, holes
# biggest first
first = [r for r in plan.get("order", []) if r in auto]
order = first + sorted([r for r in auto if r not in first], key=lambda r: -((crt(FP[r])[2] - crt(FP[r])[0]) * (crt(FP[r])[3] - crt(FP[r])[1])))
pending = set(auto)
for r in order:
    f = FP[r]; tx, ty, sp = auto[r]; pending.discard(r)
    bx, holes = boxes(pending | {r})
    sides = sp.split("|") if "|" in sp else ([sp] if sp in ("F", "B") else ["B", "F"])
    if sp in ("F", "B") and "--any" in sys.argv: sides = [sp, "F" if sp == "B" else "B"]
    best = None
    for rr in range(0, 160):
        for k in range(max(1, 8 * rr)):
            a = 2 * math.pi * k / max(1, 8 * rr); x = tx + 0.25 * rr * math.cos(a); y = ty + 0.25 * rr * math.sin(a)
            for side in sides:
                for rot in (orig[r][2], orig[r][2] + 90, 0, 90, 180, 270):
                    put(f, x, y, rot % 360, side)
                    if legal(f, bx, holes): best = (x, y, rot % 360, side); break
                if best: break
            if best: break
        if best: break
    if not best: print("  NO SPOT for", r); put(f, *orig[r]); continue
    put(f, *best); print(f"  {r}: ({orig[r][0]:.2f},{orig[r][1]:.2f},{orig[r][3]}) -> ({best[0]:.2f},{best[1]:.2f}) rot {best[2]:.0f} {best[3]}  [{math.dist(best[:2], (tx, ty)):.1f} mm from target]")
# final overlap audit
bad = 0
allr = [r for r in FP if not r.startswith("H")]
for i, r in enumerate(allr):
    for q in allr[i + 1:]:
        if side_of(FP[r]) == side_of(FP[q]) and inter(crt(FP[r]), crt(FP[q])): bad += 1; print("  overlap", r, q)
print("overlaps:", bad)
b.Save(sys.argv[3])
