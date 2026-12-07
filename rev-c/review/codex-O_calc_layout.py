"""Read-only geometry audit of the FC01 layout. Python standard library only."""

import argparse
from collections import Counter, defaultdict
import heapq
from itertools import combinations, groupby
import json
import math
from pathlib import Path
import re


HERE = Path(__file__).resolve().parent
REPO = HERE.parent.parent / "flight_contol_hw" / "rev-c"
LAYERS = ("F.Cu", "In1.Cu", "In2.Cu", "In3.Cu", "In4.Cu", "B.Cu")
REFERENCES = {"F.Cu": ("In1.Cu",), "In3.Cu": ("In2.Cu", "In4.Cu"), "B.Cu": ("In4.Cu",)}
BUS = (
    "FLASH_CS FLASH_MISO FLASH_MOSI FLASH_SCK IMU_CS IMU_INT IMU_MISO IMU_MOSI IMU_SCK "
    "RF_CS RF_GDO0 RF_GDO2 RF_MISO RF_MOSI RF_SCK SD_CLK SD_CLK_CARD SD_CMD "
    "SD_D0 SD_D1 SD_D2 SD_D3 SD_DETECT USB_DM USB_DP CC1 CC2 USB_VBUS USB_VBUS_SENSE"
).split()
POWER = (
    "GND VBAT_IN VBAT BB_L1 BB_L2 BUCK_SW +5V +5V_PORTS REG3V3_IN USB_VBUS "
    "+3V3 SERVO_V RF_3V3 VDDA VCORE"
).split()


def xy(obj):
    return obj["x"], obj["y"]


def endpoints(track):
    return (track["x1"], track["y1"]), (track["x2"], track["y2"])


def sub(a, b):
    return a[0] - b[0], a[1] - b[1]


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1]


def cross(a, b):
    return a[0] * b[1] - a[1] * b[0]


def point_segment(p, a, b):
    v = sub(b, a)
    t = min(1, max(0, dot(sub(p, a), v) / dot(v, v))) if a != b else 0
    return math.hypot(p[0] - a[0] - t * v[0], p[1] - a[1] - t * v[1])


def segment_distance(a, b, c, d):
    v, w = sub(b, a), sub(d, c)
    det = cross(v, w)
    if det:
        u, t = cross(sub(c, a), w) / det, cross(sub(c, a), v) / det
        if 0 <= u <= 1 and 0 <= t <= 1:
            return 0
    return min(point_segment(a, c, d), point_segment(b, c, d),
               point_segment(c, a, b), point_segment(d, a, b))


def edges(points):
    return list(zip(points, points[1:] + points[:1]))


def box(center, width, height):
    x, y = center
    r, s = width / 2, height / 2
    return [(x-r, y-s), (x+r, y-s), (x+r, y+s), (x-r, y+s)]


def in_box(p, rect):
    return rect[0][0] <= p[0] <= rect[2][0] and rect[0][1] <= p[1] <= rect[2][1]


def sexpr(content):
    """Read KiCad S-expressions, retaining quoted pad and layer names."""
    stack = [[]]
    for tok in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()"]+', content):
        value = tok.group()
        if value == "(":
            item = []
            stack[-1].append(item)
            stack.append(item)
        elif value == ")":
            stack.pop()
        else:
            stack[-1].append(value.strip('"'))
    return stack[0][0]


def children(node, key):
    return [item for item in node if isinstance(item, list) and item[0] == key]


def field(node, key, default=None):
    return next(iter(children(node, key)), [key, default])[1:]


class Polygon:
    def __init__(self, points):
        self.points = points
        self.edges = edges(points)
        self.rows = defaultdict(list)
        for a, b in self.edges:
            for row in range(math.floor(5 * min(a[1], b[1])), math.floor(5 * max(a[1], b[1])) + 1):
                self.rows[row].append((a, b))

    def contains(self, point):
        x, y = point
        inside = False
        for (ax, ay), (bx, by) in self.rows[math.floor(5 * y)]:
            if (ay > y) != (by > y) and x < ax + (y - ay) * (bx - ax) / (by - ay):
                inside = not inside
        return inside

    def intervals(self, axis, value):
        cuts = []
        for a, b in self.edges:
            if (a[axis] > value) != (b[axis] > value):
                q = 1 - axis
                cuts.append(a[q] + (b[q] - a[q]) * (value-a[axis]) / (b[axis]-a[axis]))
        cuts.sort()
        return [(a, b) for a, b in zip(cuts[::2], cuts[1::2]) if b - a > 1e-6]


def fmt(point):
    return f"({point[0]:.3f},{point[1]:.3f})"


def line_samples(a, b, step):
    length = math.dist(a, b)
    count = max(1, math.ceil(length / step))
    for i in range(count):
        t = (i + 0.5) / count
        yield (a[0] + t * (b[0]-a[0]), a[1] + t * (b[1]-a[1])), length / count


def rotation_size(pad, angle):
    return (pad["sy"], pad["sx"]) if round(angle) % 180 == 90 else (pad["sx"], pad["sy"])


def usb_paths(tracks, vias, pads, angles):
    for net in ("USB_DP", "USB_DM"):
        graph = defaultdict(list)

        def join(a, b, length):
            graph[a].append((b, length))
            graph[b].append((a, length))

        for t in (t for t in tracks if t["net"] == net):
            a, b = endpoints(t)
            join((t["layer"], a), (t["layer"], b), math.dist(a,b))
        for via in (v for v in vias if v["net"] == net):
            attached = [(layer, xy(via)) for layer in LAYERS if (layer, xy(via)) in graph]
            for a, b in combinations(attached, 2):
                join(a, b, 0)
        for p in (p for p in pads if p["net"] == net):
            land = box(xy(p), *rotation_size(p, angles[p["ref"], p["num"]]))
            label = "PAD", f"{p['ref']}.{p['num']}"
            for layer, q in list(graph):
                if layer in p["layers"] and in_box(q, land):
                    join(label, (layer, q), math.dist(xy(p), q))
        starts = [n for n in graph if n[0] == "PAD" and n[1].startswith(("U1.", "J1.A"))]
        for start in starts:
            pending = [(0, start)]
            settled = {}
            while pending:
                distance, node = heapq.heappop(pending)
                if node in settled:
                    continue
                settled[node] = distance
                for neighbor, length in graph[node]:
                    if neighbor not in settled:
                        heapq.heappush(pending, (distance + length, neighbor))
            print("USB planar centerline from", start[1], net,
                  {pad: round(settled.get((kind,pad), math.inf), 3) for kind,pad in graph if kind == "PAD"})


def inspect_imu(tracks, vias, pads, footprints, zones, angles):
    p = xy(footprints["U7"])
    body = box(p, 3, 2.5)
    print("\nIMU U7, package x 26.10–29.10 and y 15.75–18.25 mm")
    for ref in "U10 L1 U3 L2 U11 J16 Y1 Y2 H1 H2 H3 H4 J2 J17 J11 J6 J15 U1".split():
        print(ref, fmt(xy(footprints[ref])), f"center {math.dist(p, xy(footprints[ref])):.3f}")
    print("nearest connector/hole pad centers to package edge")
    ranked = sorted((min(point_segment(xy(pad), a, b) for a, b in edges(body)), pad["ref"], pad["num"])
                    for pad in pads if pad["ref"].startswith(("J", "SW", "H")))
    print(ranked[:12])
    relevant = "BB_L1 BB_L2 BUCK_SW VBAT_IN VBAT +5V SERVO_V ESC_CUR ESC_TLM M1 M2 M3 M4 M5 M6 M7 M8 RF_ANT RF_J RF_P RF_N RF_P1 RF_N1 RF_XQ1 RF_XQ2 HSE_IN HSE_OUT".split()
    for net in relevant:
        distances = []
        for t in tracks:
            if t["net"] != net:
                continue
            a, b = endpoints(t)
            dist = 0 if in_box(a, body) or in_box(b, body) else min(
                segment_distance(a, b, c, d) for c, d in edges(body))
            distances.append((dist-t["w"]/2, t["layer"], a, b))
        if distances:
            print(net, "edge to nearest track", min(distances))
    for (net, layer), polygons in zones.items():
        if net in relevant:
            closest = min(segment_distance(a,b,c,d) for poly in polygons
                          for a,b in poly.edges for c,d in edges(body))
            print(net, layer, "edge to nearest filled zone", round(closest, 4))
    pad = next(pad for pad in pads if (pad["ref"], pad["num"]) == ("J11", "1"))
    land = box(xy(pad), *rotation_size(pad, angles["J11", "1"]))
    land_gap = min(segment_distance(a,b,c,d) for a,b in edges(land) for c,d in edges(body))
    print("IMU J11.1 square land gap", land_gap)
    covered = defaultdict(set)
    for t in tracks:
        a, b = endpoints(t)
        if in_box(a, body) or in_box(b, body) or any(
            segment_distance(a, b, c, d) <= t["w"]/2 for c, d in edges(body)
        ):
            covered[t["layer"]].add(t["net"])
    print("tracks intersecting body", {layer: sorted(nets) for layer, nets in covered.items()})
    inset = box(p, 1.5, 1.1)
    for t in tracks:
        if t["layer"] == "B.Cu" and any(
            in_box(q, inset) for q in endpoints(t)
        ):
            print("track end inside B.Cu inter-land window", t["net"], *endpoints(t))
    for pad in pads:
        if pad["ref"] == "U7" or not pad["layers"]:
            continue
        bounds = box(xy(pad), *rotation_size(pad, angles.get((pad["ref"], pad["num"]), 0)))
        if all(bounds[0][i] <= body[2][i] and bounds[2][i] >= body[0][i] for i in (0, 1)):
            print("overlapping foreign pad bounding box", pad["ref"], pad["num"], pad["net"], pad["layers"], xy(pad))
    print("through vias under body", [(v["net"], fmt(xy(v))) for v in vias if in_box(xy(v), body)])
    for (net, layer), polygons in zones.items():
        samples = [(body[0][0] + (i+.5)*.05, body[0][1] + (j+.5)*.05)
                   for i in range(60) for j in range(50)]
        covered_count = sum(any(poly.contains(p) for poly in polygons) for p in samples)
        if covered_count:
            print("zone under body", net, layer, f"{covered_count / len(samples):.1%}")


def inspect_planes(tracks, vias, pads, zones, angles, show_segments):
    planes = {layer: zones[net, layer][0]
              for layer, net in (("In1.Cu", "GND"), ("In2.Cu", "+3V3"), ("In4.Cu", "GND"))}
    gnd_vias = [xy(v) for v in vias if v["net"] == "GND"]
    stitches = [p for p in gnd_vias if planes["In1.Cu"].contains(p) and planes["In4.Cu"].contains(p)]
    ground_pth = [xy(p) for p in pads if p["net"] == "GND" and p["drill"] > 0]
    stitches += [p for p in ground_pth if all(planes[layer].contains(p) for layer in ("In1.Cu", "In4.Cu"))]
    print("\nPLANE STITCHING and BUS AUDIT")
    print("GND vias", len(gnd_vias), "both plane joins incl. PTH (center in polygon)", len(stitches),
          "GND vias missing join", [p for p in gnd_vias if p not in stitches])
    nn = sorted(min(math.dist(p, q) for q in stitches if q != p) for p in stitches)
    cover = max((min(math.dist((x/2, y/2), p) for p in stitches), (x/2, y/2))
                for x in range(1, 80) for y in range(1, 80))
    print("nearest stitch spacing min/median/max", nn[0], nn[len(nn)//2], nn[-1], "grid max", cover)
    for name in ("RF_ANT", "RF_J", "RF_P1", "RF_N1"):
        far = max((min(math.dist(point,g) for g in stitches), point)
                  for t in tracks if t["net"] == name for point,_ in line_samples(*endpoints(t), .025))
        print("RF worst trace-center to GND through tie", name, far)
    for net, layer in (("GND", "F.Cu"), ("GND", "B.Cu")):
        islands = zones[net, layer]
        no_via = [i for i, poly in enumerate(islands) if not any(poly.contains(p) for p in gnd_vias + ground_pth)]
        print(net, layer, "islands without via/PTH center", no_via)
    for net in BUS + ["RF_ANT", "RF_J", "RF_P", "RF_N", "RF_P1", "RF_N1"]:
        totals = Counter()
        gaps = Counter()
        worst = {}
        both = 0
        signal_tracks = [t for t in tracks if t["net"] == net]
        for t in signal_tracks:
            a, b = endpoints(t)
            layer = t["layer"]
            totals[layer] += math.dist(a, b)
            if layer == "In3.Cu":
                both += sum(ds for point, ds in line_samples(a, b, .025)
                            if not any(planes[ref].contains(point) for ref in REFERENCES[layer]))
            segment_gaps = Counter()
            for ref in REFERENCES[layer]:
                for in_plane, points in groupby(line_samples(a, b, .025), lambda item: planes[ref].contains(item[0])):
                    if not in_plane:
                        points = list(points)
                        run = sum(ds for _, ds in points)
                        gaps[ref] += run
                        segment_gaps[ref] += run
                        if run > worst.get(ref, (0,))[0]:
                            worst[ref] = run, fmt(points[0][0]), fmt(points[-1][0])
            if show_segments:
                print("segment", net, layer, fmt(a), fmt(b), "references and gap lengths",
                      {ref: round(segment_gaps[ref], 3) for ref in REFERENCES[layer]})
        print(net, "length", {k: round(v, 2) for k, v in totals.items()},
              "over gaps", {k: round(v, 2) for k, v in gaps.items()}, "both", round(both, 2),
              "longest within one segment", {k: (round(w[0], 3), *w[1:]) for k, w in worst.items() if w[0] > .3})
        for v in (v for v in vias if v["net"] == net):
            p = xy(v)
            layers = sorted({t["layer"] for t in signal_tracks if min(math.dist(p, q) for q in endpoints(t)) < .0002})
            dist, tie = min((math.dist(p, g), g) for g in stitches)
            labels = []
            if "In3.Cu" in layers:
                caps = [pad for pad in pads if pad["ref"].startswith("C") and pad["net"] == "+3V3"
                        and any(q["ref"] == pad["ref"] and q["net"] == "GND" for q in pads)]
                cap = min(caps, key=lambda cap: math.dist(p, xy(cap)))
                labels.append((cap["ref"], round(math.dist(p, xy(cap)), 2)))
            print(" ", fmt(p), "/".join(layers), "GND tie", round(dist, 2), fmt(tie), "nearest 3V3 cap", labels)
    for h in (250, 500, 1000, 2400, 4800):
        print("lambda/20 mm", h, 299792.458 / (h * math.sqrt(4.6) * 20))
    usb_paths(tracks, vias, pads, angles)


def inspect_power(tracks, vias, pads, zones, angles):
    print("\nPOWER")
    for net in POWER:
        power_tracks = [t for t in tracks if t["net"] == net]
        print(net, "width ranges", {
            layer: (min(widths), max(widths)) for layer in LAYERS
            if (widths := [t["w"] for t in power_tracks if t["layer"] == layer])
        })
        if power_tracks:
            width = min(t["w"] for t in power_tracks)
            print(" narrowest", [(t["layer"], *endpoints(t)) for t in power_tracks if t["w"] == width][:6])
        transitions = Counter()
        for v in (v for v in vias if v["net"] == net):
            p = xy(v)
            layers = []
            for layer in LAYERS:
                if (any(poly.contains(p) for poly in zones.get((net, layer), ())) or
                    any(t["layer"] == layer and point_segment(p, *endpoints(t)) <= v["dia"]/2 + t["w"]/2
                        for t in power_tracks) or
                    any(pin["net"] == net and layer in pin["layers"] and in_box(
                        p, box(xy(pin), *rotation_size(pin, angles.get((pin["ref"], pin["num"]), 0))))
                        for pin in pads)):
                    layers.append(layer)
            transitions[tuple(layers)] += 1
            if net in {"VBAT_IN", "VBAT", "+5V", "+5V_PORTS", "SERVO_V", "REG3V3_IN", "USB_VBUS"}:
                print(" ", fmt(p), v["drill"], "/".join(layers))
        if transitions:
            print(" via layer contacts", dict(transitions))
    for ref in ("J2", "J3", "J17", "J11", "J12", "J13", "J14", "U10", "U11", "U3", "C13", "C14"):
        for p in (p for p in pads if p["ref"] == ref and p["net"] in {"GND", "+3V3", "SERVO_V", "VBAT_IN"}):
            if (ref, p["num"]) in {("U10", "11"), ("U11", "21")} and (ref == "U11" or p["sx"] == 1.7):
                rect = box(xy(p), *rotation_size(p, angles.get((ref, p["num"]), 0)))
                ground = sorted((math.dist(xy(v), xy(p)), xy(v), in_box(xy(v), rect)) for v in vias if v["net"] == "GND")
                print(ref, p["num"], "nearest GND vias, center in main land", ground[:6])
            if ref.startswith("J") or ref in ("U3", "C13", "C14"):
                distances = sorted((math.dist(xy(v), xy(p)), xy(v)) for v in vias if v["net"] == p["net"])
                print(ref, p["num"], p["net"], fmt(xy(p)), "nearest vias", distances[:3])
            if ((ref, p["num"]) in {("J2","2"), ("J3","2"), ("J17","2"), ("J17","1")}
                    or (ref == "U10" and p["num"] == "11" and p["sx"] == 1.7)):
                for layer in p["layers"]:
                    for i, poly in enumerate(zones.get((p["net"], layer), ())):
                        if poly.contains(xy(p)):
                            interconnects = [(v["x"], v["y"]) for v in vias if v["net"] == p["net"] and poly.contains(xy(v))]
                            print("  direct zone island", ref, p["num"], layer, i,
                                  "via count", len(interconnects), "closest",
                                  sorted(interconnects, key=lambda v: math.dist(xy(p), v))[:6])
    for net, layer, yvals, keep in (
        ("SERVO_V", "F.Cu", (18,20,22,24,26,28,30,31,32,33,34), (27,35)),
        ("SERVO_V", "B.Cu", (18,20,22,24,26,28,30,31,32,33,34), (27,35)),
        ("VBAT_IN", "In4.Cu", (8,10,15,20,25,30,33,34), (0,12)),
        ("GND", "In4.Cu", (7,10,15,20,25,30,33,34,36), (0,40)),
    ):
        print("filled horizontal cuts", net, layer)
        for y in yvals:
            widths = [(round(a, 3), round(b, 3)) for poly in zones[net, layer]
                      for a, b in poly.intervals(1, y + .003) if a < keep[1] and b > keep[0]]
            print(y, widths)
    print("IPC-2152 baseline fit, 10 C rise, mm outer/inner")
    for current in (.42, .5, .6, .91, 1.05, 1.3, 2, 3, 3.6, 6, 9):
        # 100nF's published fit to the IPC-2152 universal chart, with no plane correction.
        area_mm2 = (current / (0.0454 * 10**.5453))**(1/.6533) * .0254**2
        print(current, round(area_mm2/.035, 3), round(area_mm2/.0152, 3))
    for length, width in ((.625, .350), (.450, .300), (.275, .250)):
        print("LGA stencil arithmetic", length, width, "90% dimensions",
              round(length*math.sqrt(.9), 3), round(width*math.sqrt(.9), 3),
              "AR @ 0.10 and 0.125", [round(length*width/(2*(length+width)*t), 3) for t in (.100, .125)])
    rho = 1.68e-5 * (1 + .00393 * (70-20))  # ohm-mm at 60 C ambient + 10 C rise
    j2_branch = [(16.9943,34.63), (15.8975,33.5332), (12.174,33.5332),
                 (8.3832,33.5332), (8.1,33.25)]
    j2_inner = sum(math.dist(a,b) for a,b in zip(j2_branch,j2_branch[1:]))
    print("J2 0.6 mm In3 branch to bank, length/R70/P at .91 A/peak drop at 3.6 A",
          j2_inner, rho*j2_inner/(.6*.0152), .91**2*rho*j2_inner/(.6*.0152),
          3.6*rho*j2_inner/(.6*.0152))
    for drill in (.2, .25, .3):
        print("18 um plating, 1.6 mm barrel", drill, "R70 milliohm",
              1000*rho*1.6/(math.pi*drill*.018))


def inspect_holes(pads, vias, zones, native_pads):
    holes = []
    for pad in pads:
        if not pad["drill"]:
            continue
        native = min(native_pads[pad["ref"], pad["num"]],
                     key=lambda p: abs(float(field(p, "size")[0])-pad["sx"]) + abs(float(field(p, "size")[1])-pad["sy"]))
        drill = field(native, "drill")
        center = xy(pad)
        a = b = center
        if drill[0] == "oval":
            w, h = map(float, drill[1:3])
            angle = field(native, "at")
            if len(angle) == 3 and round(float(angle[2])) % 180 == 90:
                w, h = h, w
            r = min(w, h)/2
            dx, dy = w/2-r, h/2-r
            a, b = (center[0]-dx, center[1]-dy), (center[0]+dx, center[1]+dy)
        else:
            r = float(drill[0])/2
        holes.append((a, b, r, pad, native[2]))
    for tag, predicate in (("NPTH", lambda kind: kind == "np_thru_hole"),
                           ("PTH", lambda kind: kind == "thru_hole")):
        results = []
        for a,b,r,pad,kind in holes:
            if not predicate(kind):
                continue
            for (net, layer), polys in zones.items():
                if net == pad["net"] or layer not in LAYERS[1:5]:
                    continue
                gap = min(segment_distance(a,b,c,d) for poly in polys for c,d in poly.edges)-r
                results.append((gap, pad["ref"], pad["num"], xy(pad), net, layer))
        print("inner zone to", tag, sorted(results)[:6])
    print("via-via drill spacing", min((math.dist(xy(u), xy(v))-(u["drill"]+v["drill"])/2,
                                       xy(u), xy(v)) for u,v in combinations(vias,2)))
    near = sorted((point_segment(xy(v), a,b) - r - v["drill"]/2, xy(v), v["net"], pad["ref"], pad["num"])
                  for a,b,r,pad,_ in holes for v in vias)
    print("POFV to component hole edge", near[:6], "below .45 mm", sum(entry[0] <= .45 for entry in near))


def inspect_dfm(board, tracks, vias, pads, zones, native_pads, angles, repo):
    print("\nDFM")
    for layer in LAYERS:
        ts = [(t, endpoints(t)) for t in tracks if t["layer"] == layer]
        best = (math.inf, None, None)
        acute = []
        close_same = []
        for (t, (a, b)), (u, (c, d)) in combinations(ts, 2):
            common = {a,b} & {c,d}
            if t["net"] == u["net"] and common:
                p = next(iter(common))
                v, w = sub(b if p == a else a, p), sub(d if p == c else c, p)
                if v != (0,0) and w != (0,0):
                    angle = math.degrees(math.atan2(abs(cross(v,w)), dot(v,w)))
                    if .01 < angle < 89.9:
                        acute.append((angle, t["net"], p))
                continue
            if any(max(a[i], b[i]) + t["w"]/2 + .26 < min(c[i], d[i]) - u["w"]/2 or
                   max(c[i], d[i]) + u["w"]/2 + .26 < min(a[i], b[i]) - t["w"]/2 for i in (0,1)):
                continue
            gap = segment_distance(a,b,c,d) - (t["w"]+u["w"])/2
            if t["net"] != u["net"] and gap < best[0]:
                best = gap, t, u
            elif t["net"] == u["net"] and .002 < gap < .15:
                close_same.append((gap, t["net"], a, c))
        print(layer, "min track", min((t["w"] for t,_ in ts), default=None),
              "different-net track gap", best, "acute", len(acute), sorted(acute)[:8],
              "close same net", len(close_same), sorted(close_same)[:4])
    via_clearances = []
    pth_clearances = []
    for t in tracks:
        a, b = endpoints(t)
        for v in vias:
            if t["net"] != v["net"]:
                gap = point_segment(xy(v), a, b) - (v["drill"] + t["w"])/2
                via_clearances.append((gap, v["net"], xy(v), t["net"], t["layer"]))
        for p in pads:
            if p["drill"] and t["net"] != p["net"]:
                gap = point_segment(xy(p), a, b) - (p["drill"] + t["w"])/2
                pth_clearances.append((gap, p["ref"], p["num"], xy(p), t["net"], t["layer"]))
    print("via hole to foreign track", sorted(via_clearances)[:8])
    print("component hole to foreign track (slot modeled by nominal diameter)", sorted(pth_clearances)[:10])
    inspect_holes(pads, vias, zones, native_pads)
    print("min track to square outline", min(min(a[0], a[1],40-a[0],40-a[1],
          b[0],b[1],40-b[0],40-b[1])-t["w"]/2 for t in tracks for a,b in [endpoints(t)]))
    print("min rounded land bounding box to square outline",
          min((min(bounds[0][0], bounds[0][1], 40-bounds[2][0], 40-bounds[2][1]), p["ref"], p["num"])
              for p in pads if p["layers"] for bounds in
              [box(xy(p), *rotation_size(p, angles[p["ref"], p["num"]]))]))
    print("via sizes", Counter((v["dia"], v["drill"]) for v in vias))
    silk = defaultdict(list)
    for fp in children(board, "footprint"):
        ref = next((p[2] for p in children(fp, "property") if p[1] == "Reference"), "?")
        for p in children(fp, "fp_text") + children(fp, "property"):
            layer = field(p, "layer")[0]
            if layer not in ("F.SilkS", "B.SilkS") or children(p, "hide") or "hide" in p:
                continue
            font = children(children(p, "effects")[0], "font")[0]
            silk[layer].append((ref, p[2], field(font, "size"), field(font, "thickness"), field(p, "at")))
        if ref in ("U7", "U8", "U9", "U10", "U11"):
            print(ref, "native pad types and paste", Counter(
                (p[2], p[3], tuple(field(p, "size")), tuple(field(p, "layers")),
                 tuple(field(p, "solder_paste_margin")), tuple(field(p, "solder_paste_margin_ratio")))
                for p in children(fp, "pad")))
    for p in children(board, "gr_text"):
        layer = field(p, "layer")[0]
        if layer in ("F.SilkS", "B.SilkS"):
            font = children(children(p, "effects")[0], "font")[0]
            silk[layer].append(("-", p[1], field(font, "size"), field(font, "thickness"), field(p, "at")))
    for layer, data in silk.items():
        print(layer, "visible text", len(data), Counter((tuple(i[2]),tuple(i[3])) for i in data))
        print(" sizes and coordinates", data)
        gerber = (repo / "fab" / "gerbers" / f"FC01-RevC-{layer[0]}_Silkscreen.gbr").read_text()
        clear = gerber.partition("%LPC*%")[2].partition("%LPD*%")[0]
        print(" silk masking region count / flashes", clear.count("G36*"), len(re.findall(r"D03\*", clear)))
    print("zone neck sample between In1 antipads at y=20.000",
          [i for i in zones["GND", "In1.Cu"][0].intervals(1, 20) if 25 < i[0] < 35])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--repo", type=Path, default=REPO)
    parser.add_argument("--segments", action="store_true", help="print every audited signal segment and its reference gaps")
    parser.add_argument("section", nargs="*", choices=("imu", "planes", "power", "dfm"))
    args = parser.parse_args()
    layout = json.loads((HERE / "layout.json").read_text(encoding="utf-8-sig"))
    board = sexpr((args.repo / "kicad" / "FC01-RevC.kicad_pcb").read_text(encoding="utf-8-sig"))
    netlist = json.loads((args.repo / "design.json").read_text(encoding="utf-8-sig"))
    tracks, vias, pads = (layout[k] for k in ("tracks", "vias", "pads"))
    footprints = {fp["ref"]: fp for fp in layout["footprints"]}
    zones = defaultdict(list)
    for z in children(board, "zone"):
        net = field(z, "net_name")[0] or field(z, "net")[0]
        for fill in children(z, "filled_polygon"):
            pts = [tuple(map(float, p[1:])) for p in children(children(fill, "pts")[0], "xy")]
            zones[net, field(fill, "layer")[0]].append(Polygon(pts))
    angles = {}
    native_pads = defaultdict(list)
    for fp in children(board, "footprint"):
        ref = next((p[2] for p in children(fp, "property") if p[1] == "Reference"), "?")
        for p in children(fp, "pad"):
            at = field(p, "at")
            angles[ref, p[1]] = float(at[2]) if len(at) > 2 else 0
            native_pads[ref, p[1]].append(p)
    native_tracks = children(board, "segment")
    expected = Counter((field(t, "net")[0], field(t, "layer")[0], round(float(field(t, "width")[0]), 4),
                        *sorted(tuple(round(float(v), 4) for v in field(t, key)) for key in ("start", "end")))
                       for t in native_tracks)
    extracted = Counter((t["net"], t["layer"], t["w"], *sorted(endpoints(t))) for t in tracks)
    print("native/JSON track counts and two-way differences", len(native_tracks), len(tracks),
          sum((expected-extracted).values()), sum((extracted-expected).values()))
    print("zones", {k: len(polys) for k, polys in zones.items()})
    for ref in ("U1", "J1", "J2", "J3", "J6", "J17", "U3", "U6", "U7", "U10", "U11", "U13", "Q1"):
        print(ref, {pin: net for pin, net in netlist[ref]["pins"].items()
                    if ref != "U1" or net in BUS})
    jobs = {
        "imu": (inspect_imu, (tracks, vias, pads, footprints, zones, angles)),
        "planes": (inspect_planes, (tracks, vias, pads, zones, angles, args.segments)),
        "power": (inspect_power, (tracks, vias, pads, zones, angles)),
        "dfm": (inspect_dfm, (board, tracks, vias, pads, zones, native_pads, angles, args.repo)),
    }
    for section in args.section or jobs:
        call, params = jobs[section]
        call(*params)


if __name__ == "__main__":
    main()
