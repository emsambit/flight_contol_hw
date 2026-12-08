"""Extract DC copper resistance between pads on the FC-01 Rev C routed board with KiCad's pcbnew API.

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I extract_copper.py <board.kicad_pcb> <design.json> <out.json>

Per net, builds a resistor network from tracks, arcs and vias and solves the effective resistance between pad pairs
(nodal analysis, so parallel paths count). Assumptions, because the board has no stackup:
outer copper 35 um (1 oz), inner 17.5 um (0.5 oz), via plating 20 um over 1.6 mm, copper at 20 C (rho 1.72e-8 ohm m).
Pads and pours are ideal; these nets have no pours on the routed board."""
import sys, json, math, itertools
import numpy as np
import pcbnew

FAB = "--fab" in sys.argv          # rev-c-fab board: JLC stackup (inner 15.2 um), J17 = SERVO+/GND only
if FAB: sys.argv.remove("--fab")
RHO = 1.72e-8; T_OUT = 35e-6; T_IN = 15.2e-6 if FAB else 17.5e-6; PLATING = 20e-6; BOARD_T = 1.6e-3
b = pcbnew.LoadBoard(sys.argv[1])
design = json.load(open(sys.argv[2]))


def thick(layer):
    return T_OUT if layer in (pcbnew.F_Cu, pcbnew.B_Cu) else T_IN


def net_resistances(net, pairs):
    items = [t for t in b.GetTracks() if t.GetNetname() == net]
    pads = [p for p in b.GetPads() if p.GetNetname() == net]
    nodes = {}

    def node(key):
        if key not in nodes:
            nodes[key] = len(nodes)
        return nodes[key]

    def pname(p):
        return f"{p.GetParentFootprint().GetReference()}.{p.GetNumber()}"

    edges = []
    ends = []   # (x, y, layer, node, reach_nm)
    cu_layers = list(b.GetEnabledLayers().CuStack())
    for t in items:
        if t.Type() == pcbnew.PCB_VIA_T:
            d = t.GetDrillValue() * 1e-9
            r_barrel = RHO * BOARD_T / (math.pi * d * PLATING)
            centre = node(("via", t.m_Uuid.AsString()))
            for L in cu_layers:
                if t.IsOnLayer(L):
                    n = node(("via", t.m_Uuid.AsString(), L))
                    edges.append((n, centre, r_barrel / 2))   # any layer-to-layer traversal = one barrel
                    ends.append((t.GetPosition().x, t.GetPosition().y, L, n, t.GetWidth(L) / 2))
            continue
        a = node(("e", t.m_Uuid.AsString(), 0)); c = node(("e", t.m_Uuid.AsString(), 1))
        length = t.GetLength() * 1e-9
        w = t.GetWidth() * 1e-9
        edges.append((a, c, RHO * length / (w * thick(t.GetLayer())) + 1e-9))
        ends.append((t.GetStart().x, t.GetStart().y, t.GetLayer(), a, t.GetWidth() / 2))
        ends.append((t.GetEnd().x, t.GetEnd().y, t.GetLayer(), c, t.GetWidth() / 2))
    padnode = {pname(p): node(("pad", pname(p))) for p in pads}
    J = 1e-6   # junction resistance
    for x, y, L, n, reach in ends:
        for p in pads:
            if p.IsOnLayer(L) and p.HitTest(pcbnew.VECTOR2I(int(x), int(y))):
                edges.append((n, padnode[pname(p)], J))
    for (x1, y1, L1, n1, r1), (x2, y2, L2, n2, r2) in itertools.combinations(ends, 2):
        if L1 == L2 and n1 != n2 and math.hypot(x1 - x2, y1 - y2) <= max(r1, r2, 1000):
            edges.append((n1, n2, J))
    for t in items:   # T-junctions: an endpoint landing mid-segment (attached at the nearer end; slightly pessimistic)
        if t.Type() == pcbnew.PCB_VIA_T:
            continue
        a = nodes[("e", t.m_Uuid.AsString(), 0)]; c = nodes[("e", t.m_Uuid.AsString(), 1)]
        for x, y, L, n, reach in ends:
            if L == t.GetLayer() and n not in (a, c) and t.HitTest(pcbnew.VECTOR2I(int(x), int(y)), 0):
                da = math.hypot(x - t.GetStart().x, y - t.GetStart().y); dc = math.hypot(x - t.GetEnd().x, y - t.GetEnd().y)
                edges.append((n, a if da < dc else c, J))
    N = len(nodes); G = np.zeros((N, N))
    for a, c, r in edges:
        if a != c:
            g = 1.0 / r; G[a, a] += g; G[c, c] += g; G[a, c] -= g; G[c, a] -= g
    Gp = np.linalg.pinv(G, rcond=1e-15)
    res = {}
    for p1, p2 in pairs:
        i, j = padnode.get(p1), padnode.get(p2)
        if i is None or j is None:
            res[f"{p1}->{p2}"] = None
            continue
        e = np.zeros(N); e[i] = 1; e[j] = -1
        r = float(e @ Gp @ e)
        res[f"{p1}->{p2}"] = r if r < 10 else None   # None = not connected through copper
    widths = sorted({round(t.GetWidth() * 1e-6, 3) for t in items if t.Type() != pcbnew.PCB_VIA_T})
    nvia = sum(1 for t in items if t.Type() == pcbnew.PCB_VIA_T)
    return res, widths, nvia


def pads_on(net, ref_prefix=None, pin=None):
    out = []
    for ref, p in design.items():
        for k, n in p["pins"].items():
            if n == net and (ref_prefix is None or ref.startswith(ref_prefix)) and (pin is None or k == pin):
                out.append(f"{ref}.{k}")
    return out


def ref_of(mpn_or_value, net):
    for ref, p in design.items():
        if (p["mpn"] == mpn_or_value or p["value"] == mpn_or_value) and net in p["pins"].values():
            return ref
    raise SystemExit(f"no part {mpn_or_value} on {net}")


q1 = ref_of("AO3401A", "VBAT"); u10 = ref_of("TPS63061DSCR", "VBAT"); u3 = ref_of("AP63203WU-7", "+3V3")
pin = lambda ref, net: next(f"{ref}.{k}" for k, n in design[ref]["pins"].items() if n == net)
studies = {
    "VBAT_IN": [("J3.1", pin(q1, "VBAT_IN")), ("J3.1", "J2.1")] if FAB else
               [("J3.1", pin(q1, "VBAT_IN")), ("J3.1", "J17.1"), ("J3.1", "J2.1"), (pin(q1, "VBAT_IN"), "J17.1")],
    "SERVO_V": [("J17.1" if FAB else "J17.2", f"J{i}.2") for i in (11, 12, 13, 14)],
    "VBAT": [(pin(q1, "VBAT"), f"{u10}.2")],
    "+5V": [(f"{u10}.9", "D8.2"), (f"{u10}.9", "U13.5")] if FAB else
           [(f"{u10}.9", f"{u3}.3"), (f"{u10}.9", "J7.1"), (f"{u10}.9", "J8.1")],
    **({"REG3V3_IN": [("D8.1", f"{u3}.3"), ("D2.1", f"{u3}.3")],          # fab: U3 fed through the D2/D8 diode-OR
        "+5V_PORTS": [("U13.1", "J7.1"), ("U13.1", "J8.1"), ("U13.1", "J9.1")]} if FAB else {}),
    "+3V3": [("L2.2", "U1.50")] if "L2" in design else [],
    "BB_L1": [(f"{u10}.1", "L1.1")], "BB_L2": [(f"{u10}.10", "L1.2")],
}
out = {"assumptions": ("JLC 6-layer stackup: outer 35 um, inner 15.2 um, via 20 um plating, 20 C; tracks and vias only "
                       "(pours ignored, so pour-assisted nets read high)") if FAB else
       "outer 1 oz, inner 0.5 oz, via 20 um plating, 20 C; no stackup in the board file", "nets": {}}
for net, pairs in studies.items():
    res, widths, nvia = net_resistances(net, pairs)
    out["nets"][net] = {"pairs_ohm": res, "track_widths_mm": widths, "vias": nvia}
    print(f"{net:8} widths {widths} vias {nvia}")
    for k, v in res.items():
        print(f"   {k:22} {'open' if v is None else f'{v * 1e3:8.2f} mOhm'}")
json.dump(out, open(sys.argv[3], "w"), indent=1)
