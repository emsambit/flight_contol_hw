import csv
import heapq
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path


ROOT = Path(r"C:\Personal\New folder\flight_contol_hw\rev-c")
TOKEN = re.compile(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+')


def board_tree(path):
    stack = [[]]
    for token in TOKEN.findall(path.read_text(encoding="utf-8")):
        if token == "(":
            child = []
            stack[-1].append(child)
            stack.append(child)
        elif token == ")":
            stack.pop()
        else:
            stack[-1].append(token.strip('"'))
    return stack[0][0]


def children(node, key):
    return [entry for entry in node if isinstance(entry, list) and entry[0] == key]


def first(node, key):
    return next(iter(children(node, key)), [key, ""])[1:]


def coordinates(node, key):
    return tuple(map(float, first(node, key)[:2]))


def read_bom(path, ref_column):
    parts = {}
    with path.open(encoding="utf-8-sig", newline="") as source:
        for row in csv.DictReader(source):
            refs = row[ref_column].split(",")
            if "Qty" in row:
                assert int(row["Qty"]) == len(refs), row
            for ref in refs:
                assert ref not in parts, ref
                parts[ref] = row
    return parts


def pad_location(footprint, pad):
    origin_x, origin_y = coordinates(footprint, "at")
    local_x, local_y = coordinates(pad, "at")
    placement = first(footprint, "at")
    angle = math.radians(float(placement[2])) if len(placement) > 2 else 0
    return (origin_x + local_x * math.cos(angle) + local_y * math.sin(angle),
            origin_y - local_x * math.sin(angle) + local_y * math.cos(angle))


def pad_terminals(graph, footprint, number, net):
    matches = set()
    for pad in children(footprint, "pad"):
        if pad[1] != number or first(pad, "net")[-1] != net:
            continue
        center_x, center_y = pad_location(footprint, pad)
        width, height = coordinates(pad, "size")
        placement = first(pad, "at")
        angle = math.radians(float(placement[2])) if len(placement) > 2 else 0
        for x, y in graph:
            delta_x, delta_y = x - center_x, y - center_y
            pad_x = delta_x * math.cos(angle) - delta_y * math.sin(angle)
            pad_y = delta_x * math.sin(angle) + delta_y * math.cos(angle)
            if abs(pad_x) <= width / 2 + 0.025 and abs(pad_y) <= height / 2 + 0.025:
                matches.add((x, y))
    return matches


def path_lengths(pcb, footprints):
    pairs = [
        ("VBAT", "Q1.2", "C5.1"), ("VBAT", "Q1.2", "U10.2"), ("VBAT", "U10.2", "C5.1"),
        ("VBAT", "U10.2", "C6.1"), ("+5V", "U10.9", "C7.1"), ("+5V", "U13.5", "C57.1"),
        ("REG3V3_IN", "D2.1", "C12.1"), ("REG3V3_IN", "D2.1", "U3.3"),
        ("REG3V3_IN", "C12.1", "U3.3"), ("+5V_PORTS", "U13.1", "C58.1"),
        ("VDDA", "U1.20", "C25.1"), ("VDDA", "U1.21", "C26.1"),
        ("VCORE", "U1.48", "C23.1"), ("VCORE", "U1.73", "C24.1"),
        ("RF_3V3", "R37.2", "U11.4"), ("RF_3V3", "U11.14", "U11.15"),
        ("USB_DP", "J1.A6", "U2.1"), ("USB_DM", "J1.A7", "U2.3"),
        ("USB_DP", "J1.B6", "U2.1"), ("USB_DM", "J1.B7", "U2.3"),
    ]
    graphs = defaultdict(lambda: defaultdict(list))
    for segment in children(pcb, "segment"):
        graph = graphs[first(segment, "net")[-1]]
        start = coordinates(segment, "start")
        end = coordinates(segment, "end")
        length = math.dist(start, end)
        graph[start].append((length, end))
        graph[end].append((length, start))

    def terminals(graph, net, terminal):
        ref, number = terminal.split(".")
        return pad_terminals(graph, footprints[ref], number, net)

    print("Pad-to-pad copper paths in XY (mm, plane-only connections omitted):")
    for net, source, destination in pairs:
        graph = graphs[net]
        targets = terminals(graph, net, destination)
        pending = [(0, pos) for pos in terminals(graph, net, source)]
        heapq.heapify(pending)
        visited = set()
        while pending:
            distance, pos = heapq.heappop(pending)
            if pos in visited:
                continue
            if pos in targets:
                print(net, source, destination, f"{distance:.2f}")
                break
            visited.add(pos)
            for length, end in graph[pos]:
                if end not in visited:
                    heapq.heappush(pending, (distance + length, end))
        else:
            print(net, source, destination, "no track-only path")


def audit_board():
    design = json.loads((ROOT / "design.json").read_text(encoding="utf-8"))
    bom = read_bom(ROOT / "FC01-RevC-bom.csv", "Refs")
    jlc = read_bom(ROOT / "fab" / "FC01-RevC-bom-jlc.csv", "Designator")
    cpl = read_bom(ROOT / "fab" / "FC01-RevC-cpl.csv", "Designator")
    pcb = board_tree(ROOT / "kicad" / "FC01-RevC.kicad_pcb")
    footprints = {}
    for fp in children(pcb, "footprint"):
        fields = {prop[1]: prop[2] for prop in children(fp, "property")}
        footprints[fields["Reference"]] = fp

    print("BOM counts (rows, references):", len({id(r) for r in bom.values()}), len(bom))
    print("JLC, CPL, design and PCB counts:", len(jlc), len(cpl), len(design), len(footprints))
    print("BOM/JLC symmetric difference:", sorted(bom.keys() ^ jlc.keys()))
    print("CPL/JLC symmetric difference:", sorted(cpl.keys() ^ jlc.keys()))
    print("Unspecified JLC order codes:", [ref for ref, row in jlc.items() if not row["LCSC Part #"]])
    print("BOM/design/PCB footprint or MPN discrepancies:")
    for ref, row in bom.items():
        columns = (row["MPN"], row["Footprint"])
        pcb_fields = {p[1]: p[2] for p in children(footprints[ref], "property")}
        others = ((jlc[ref]["MPN"], jlc[ref]["Footprint"]),
                  (design[ref]["mpn"], design[ref]["fp"]),
                  (pcb_fields.get("MPN"), footprints[ref][1]))
        if any(columns != other for other in others):
            print(ref, columns, others)

    mismatches = []
    nets = defaultdict(list)
    for ref, part in design.items():
        fp = footprints[ref]
        pads = defaultdict(set)
        for pad in children(fp, "pad"):
            net = first(pad, "net")[-1]
            if net.startswith(("unconnected-", "Net-(")) and not part["pins"].get(pad[1]):
                net = ""
            pads[pad[1]].add(net)
            if net:
                nets[net].append(f"{ref}.{pad[1]}")
        for pin in pads.keys() | part["pins"].keys():
            want = part["pins"].get(pin) or ""
            if (pin in pads or want) and pads[pin] != {want}:
                mismatches.append((ref, pin, want, sorted(pads[pin])))
    print("Design-to-PCB pad net discrepancies:", mismatches)

    print("BOM MPN and pad inventory:")
    for row in {id(row): row for row in bom.values()}.values():
        refs = row["Refs"].split(",")
        counts = Counter(len({pad[1] for pad in children(footprints[ref], "pad") if pad[1]}) for ref in refs)
        print(row["Refs"], row["MPN"], row["Footprint"], dict(counts))

    lengths = defaultdict(float)
    layers = defaultdict(set)
    via_counts = Counter()
    for segment in children(pcb, "segment"):
        net = first(segment, "net")[-1]
        lengths[net] += math.dist(coordinates(segment, "start"), coordinates(segment, "end"))
        layers[net].add(first(segment, "layer")[0])
    for via in children(pcb, "via"):
        via_counts[first(via, "net")[-1]] += 1
    print("Track totals (mm, excluding via barrels; branched totals include stubs):")
    for net in sorted(lengths):
        if net.startswith(("FLASH_", "IMU_", "RF_", "SD_", "USB_", "I2C", "HSE")) or net in {
            "VCORE", "VDDA", "BB_VAUX", "BUCK_BST", "REG3V3_IN", "RPM", "RPM_IN", "VBAT_SENSE",
        }:
            print(net, round(lengths[net], 2), via_counts[net], "/".join(sorted(layers[net])), " ".join(nets[net]))

    nearby = {
        "U10": "C5 C6 C7 C8 C9 C10 L1 R2 D1 C57",
        "U3": "C11 C12 C13 C14 L2 D2 D8",
        "U13": "C57 C58 U10",
        "U1": "C17 C18 C19 C20 C21 C22 C23 C24 C25 C26 C27 C38 C39 C40 C41 C42 R8 Y1",
        "U2": "J1 U1",
        "U4": "C4 C35 C36 C37",
        "U7": "C30 C31 C32",
        "U8": "C33 C34 C35 C36 C37",
        "U9": "C34 C35 C36 C37",
        "U11": "C43 C44 C45 C46 C47 C48 R37 R39 Y2",
        "J6": "R22 C38 C39 C40 C41 C42 U1",
        "D10": "J2 J3 Q1",
    }
    print("Component center distances (mm; side from actual PCB):")
    for ref, candidates in nearby.items():
        origin = coordinates(footprints[ref], "at")
        values = []
        for other in candidates.split():
            fp = footprints[other]
            values.append(f'{other} {math.dist(origin, coordinates(fp, "at")):.2f} {first(fp, "layer")[0]}')
        print(ref, first(footprints[ref], "layer")[0], ", ".join(values))

    for ref in ("SW1", "D11", "D12", "L1", "L2", "U4", "U6", "U7", "U8", "U9", "U10", "U11"):
        print("Physical pads for", ref, [(p[1], first(p, "at"), first(p, "size"), first(p, "net")[-1])
                                       for p in children(footprints[ref], "pad") if p[1]])
    path_lengths(pcb, footprints)


def murata_bias():
    path = Path(__file__).with_name("datasheets") / "Murata_DC_bias_25C_10mVrms.json"
    curves = json.loads(path.read_text(encoding="utf-8"))["JsonCharaData"]
    for curve in curves:
        points = [(voltage[0], cap[0]) for voltage, cap in curve["charadata"][0]["data"]]
        results = []
        for bias in (3.3, 4.0, 4.4, 5.0, 8.4):
            for (left_v, left_c), (right_v, right_c) in zip(points, points[1:]):
                if left_v <= bias <= right_v:
                    cap = left_c + (right_c - left_c) * (bias - left_v) / (right_v - left_v)
                    results.append(f"{bias:g} V = {cap:.2f} uF")
                    break
        print(curve["partnumber"], ", ".join(results))

    # Approximate curve readings from the exact-part Murata EC-data plot 4
    # at 120 Hz and 0.5 Vrms, separate from the 10 mVrms curves above.
    for bias, change, count in ((3.0, -30, 2), (5.0, -54, 1), (8.4, -74, 2)):
        typical = count * 22 * (1 + change / 100)
        print(f"GRM21BR61E226ME44 at {bias:g} V, {count} part(s): "
              f"{typical:.2f} uF typical, {typical * .8 * .85:.2f} uF screened")


def arithmetic():
    for nominal in (4_700, 2_200):
        worst = nominal * 1.01
        print(f"I2C {nominal} ohm: Cmax at 100/400 kHz = "
              f"{1e3 / (0.8473 * worst) * 1000:.1f}/{300 / (0.8473 * worst) * 1000:.1f} pF, "
              f"sink at 0.4 V = {(3.3 - 0.4) * 1000 / (nominal * .99):.2f} mA")
    for peak_a in (1, 3, 5, 10, 13):
        slope = (15.4 - 11.1) / (13 - 0.001)
        clamp = 11.1 + (peak_a - .001) * slope
        print(f"TVS secant sensitivity at {peak_a} A: {clamp:.2f} V; ADC nominal {clamp / 3:.2f} V")
    for peak_a in (5, 10):
        print(f"SMBJ8.5CA secant sensitivity at {peak_a} A: "
              f"{10.4 + (peak_a - .001) * (14.4 - 10.4) / (41.7 - .001):.2f} V")
    print("Worst VBAT divider gain:", 10_100 / (19_800 + 10_100))
    adc_tau = (20e3 * 10e3 / 30e3) * 100e-9
    adc_from, adc_to, ceiling = 8.4 / 3, 15.4 / 3, 3.6
    print("VBAT pulse at ADC crossing (ms):", 1e3 * -adc_tau * math.log((adc_to - ceiling) / (adc_to - adc_from)))
    print("USB divider worst low at 4.4 V:", 4.4 * 5_544 / (3_333 + 5_544))
    print("USB divider worst high at 5.5 V:", 5.5 * 5_656 / (3_267 + 5_656))
    print("R2 8.4-V ideal step (I, peak W, J):", 8.4 / .47, 8.4 ** 2 / .47, .5 * 22e-6 * 8.4 ** 2)
    print("HSE/RF load for 1.5-5 pF common stray:", [(c / 2 + 1.5, c / 2 + 5) for c in (15, 27)])
    print("1S input current at 3 V, 85% for 0.50/0.90 A at 5 V:", [5 * load / (3 * .85) for load in (.50, .90)])
    print("Replacement VBAT-sense worst 1% ratio, 15.4/17 V and nominal 8.4 V:",
          [voltage * 10.1 / (41.2 * .99 + 10.1) for voltage in (15.4, 17)], 8.4 * 10 / 51.2)
    print("Current sense off/on at 5 V, existing divider:", 5 * 10 / 14.7, 5 * 5 / 9.7)
    print("RPM 3.3 V logic margin before Zener leakage:", (3.3 - .7 * 3.3) / 10e3)


if __name__ == "__main__":
    audit_board()
    murata_bias()
    arithmetic()
