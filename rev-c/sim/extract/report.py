"""Baseline report generated from the machine-readable extraction."""
from pathlib import Path
from collections import Counter
import json

out=Path(__file__).resolve().parent
d=json.loads((out/"parasitics.json").read_text(encoding="utf-8"))
dfm=d["dfm"]
num=lambda v: "—" if v is None else f"{v:.3f}"
lines=[]
def put(*rows):
    lines.extend(rows)
def table(header, data):
    put("| "+" | ".join(header)+" |", "| "+" | ".join("---" for _ in header)+" |")
    for row in data:
        put("| "+" | ".join(str(i).replace("|","/") for i in row)+" |")
    put("")

put("# FC01 Rev C baseline audit", "",
    f"Source commit `{d['source']['commit'][:7]}`. PCB SHA-256 `{d['source']['pcb_sha256']}`. Project SHA-256 `{d['source']['project_sha256']}`.",
    "",
    f"KiCad {d['source']['kicad_version']} reported **{dfm['unconnected']} opens, {dfm['drc_counts']['error']} DRC errors, {dfm['drc_counts']['warning']} DRC warnings, {dfm['schematic_parity']} schematic parity issues and {dfm['erc_count']} ERC violations**. See [DRC](drc.json), [ERC](erc.json) and [per-segment data](parasitics.json). DRC used an in-memory zone refill. The geometry extraction reads the saved filled copper and treats In2.Cu as +3V3 where a zone exists. In1.Cu and In4.Cu contain GND zones.",
    "", "## Power and switching loops", "",
    "**PCB pin mapping.** Q1.3 is VBAT_IN and Q1.2 is VBAT. The two crossed requests are flagged as different nets. U10.2 is VIN, .3 EN, .4 PS/SYNC, .8 FB/SENSE and .9 VOUT. U3.3 is VIN. C11.1 is BST and C11.2 is SW. C1 and R2 share VBAT_SNUB. C1.1 connects to Q1.2 and D1.1 on VBAT, and R2.2 and D1.2 return on GND.",
    "",
    "Layer depths are assumptions within the six-layer 1.60 mm board. The assumed copper-layer depths from the top are 0, 0.10, 0.65, 0.95, 1.50 and 1.60 mm. No production dielectric stackup was supplied.",
    "",
    "- Copper thickness is 35 um outer and 17.5 um inner. Each trace piece uses R20 = rho*l/(w*t), with rho = 1.724e-8 ohm m and inputs converted to SI units. R85 = R20*(1+0.00393*(85-20)). The effective width is the length-weighted harmonic mean of trace widths, independent of layer thickness.",
    "- Via resistance uses the traversed span between the two connected layers and an annular barrel area A = pi*(d^2-(d-2*p)^2)/4 with d the nominal drill and radial plating p = 0.020 mm. Drill diameters are read individually. These are series copper estimates and exclude plane spreading, constriction and alternate paths.",
    "- Conditional external trace inductance uses u = (w+t)/h and L/l = 0.2 ln(8/u+u/4) nH/mm for u <= 1, or 0.2*pi/(u+1.393+0.667 ln(u+1.444)) nH/mm for u > 1, from quasi-static microstrip expressions. h is the assumed distance to the nearest distinct In1/In4 reference plane. Via proxy L ~= 0.2*h*(1+ln(max(1,4*h/d))) nH with h and d in mm. The sums are screening values even when both legs are discrete. Coupling, plane voids, transitions, ESR/ESL and internal device or winding parasitics require a separate model. Plane-return loops with unresolved distributed copper retain a null total.",
    "",
    "[TI TPS63061 pin definitions](https://www.ti.com/lit/ds/symlink/tps63061.pdf) · [Copper resistivity and temperature coefficient](https://nvlpubs.nist.gov/nistpubs/Legacy/circ/nbscircular31e2.pdf) · [PCB inductance and reference planes](https://www.analog.com/en/resources/technical-articles/avoid-pclayout-gotchas-in-ismrf-products.html)",
    "")
table(["Net","From","To","Copper mm","Min / eff. width mm","Vias","R20 / R85 mΩ","Conditional L nH / status"],
      [(p["label"],p["source"],p["destination"],num(p.get("track_length_mm")),
        f'{num(p.get("min_width_mm"))} / {num(p.get("effective_width_mm"))}',
        p.get("via_count","—"),
        f'{num(1000*p["r20_ohm"])} / {num(1000*p["r85_ohm"])}' if "r20_ohm" in p else "—",
        num(p["conditional_L_nH"]) if "conditional_L_nH" in p else p["status"])
       for p in d["power_paths"]])
table(["Loop","Discrete legs subtotal nH","Conditional total nH"],
      [(r["label"],num(r["discrete_leg_L_nH"]),num(r["estimated_copper_loop_L_nH"])) for r in d["power_loops"]])
for key in ("U10_thermal","U11_thermal"):
    r=dfm[key]
    put(f"- **{r['pad']}** has {r['ground_via_centers_inside']} GND via centers inside its exposed pad. The closest GND via center is {r['nearest_GND_via']['distance_mm']:.3f} mm away. Filled GND under the pad center is present on {', '.join(r['local_filled_ground_at_center']) or 'no sampled layer'}.")
put("", "## Signal integrity and RF", "",
    "Layer lengths below sum all routed copper for each net, including branches. Coverage is length-weighted over samples spaced at most 0.05 mm along each segment. Center coverage samples along the trace axis. Width coverage requires ground beneath the center and both edges at each station. Coverage on nonadjacent layers is geometric and does not establish return continuity through a layer transition or controlled impedance.", "")
rows=[]
for n,v in d["net_geometry"].items():
    for layer,info in v["layers"].items():
        def cov(ref,net="GND"):
            r=info.get(ref+"_"+net)
            return "—" if r is None else f"{100*r['centerline_fraction']:.1f}% / {100*r['transverse_three_point_fraction']:.1f}%"
        rows.append((n,layer,num(info["length_mm"]),", ".join(map(str,info["widths_mm"])),v["via_count"],cov("In1.Cu"),cov("In2.Cu"),cov("In2.Cu","+3V3")))
table(["Net","Layer","mm","Width mm","Net vias","In1 GND center / width","In2 GND center / width","In2 +3V3 center / width"],rows)
for n,r in d["usb"]["paths"].items():
    for t in r["connector_to_MCU"]:
        put(f"- {n} {t['source']} to {t['destination']}: {num(t.get('track_length_mm'))} mm copper, {t.get('via_count','—')} transitions.")
    if s:=r.get("exclusive_ESD_branch"):
        put(f"- {n} exclusive ESD branch from {s['pad']}: {s['track_length_mm']:.3f} mm, {s['vias']} via(s), measured to first shared A-side path item. The JSON includes both physical U2 landings.")
put("",f"Absolute difference between the shortest exclusive U2 branches is **{num(d['usb']['abs_ESD_branch_length_delta_mm'])} mm**.", "")
table(["USB parallel overlap layer","Overlap mm","Center spacing mm","Edge gap mm"],
      [(g["layer"],num(g["overlap_mm"]),num(g["center_spacing_mm"]),num(g["gap_mm"])) for g in d["usb"]["parallel_edge_gaps"]])
put(f"U11.21 nearest GND via is {d['rf']['U11_ground']['nearest_GND_via']['distance_mm']:.3f} mm away center-to-center. The RF-prefixed nets have {len(d['rf']['dangling'])} DRC-reported dangling items, identified in the table below. No impedance measurement was attempted.", "",
    "## STM32 HSE and ground return", "")
table(["Source","Destination","Copper mm","Vias"],[(r["source"],r["destination"],num(r.get("track_length_mm")),r.get("via_count","—")) for r in d["hse"]["paths"]])
put("No discrete centerline return was extracted where the ground uses copper fills. The table lists the best sampled plane candidates and pad-to-via distances. These distances are geometric where there's no explicit connected trace, and are unsuitable as exact lumped inductances.", "")
table(["Ground pad","Nearest GND via mm","U1 VSS","Plane","Pad-via / plane / via-VSS mm"],
      [(r["source"],num(r["local_pad"]["nearest_GND_via"]["distance_mm"]),
        (s:=r["geometric_plane_candidate"] or {}).get("vss","—"),s.get("layer","—"),
        " / ".join(num(s.get(key)) for key in ("pad_to_via_distance_mm","straight_plane_screen_mm","vss_to_via_distance_mm")))
       for r in d["hse"]["ground_returns"]])
table(["Ground pad","Sampled return to","Sampled copper path mm","Stitching via locations"],
      [(r["source"],(c:=r["sampled_filled_copper_return"] or {}).get("vss","—"),num(c.get("length_mm")),
        c.get("via_centers_mm",[])) for r in d["hse"]["ground_returns"]])
put("The sampled copper corridors are witnesses through filled copper, not simulated return-current trajectories. If a corridor is absent, the bounded raster and geometric probes did not establish one. The JSON includes sampled return candidates for plane-fed power loops.", "")

put("Copper intersecting each F.Fab body projection is reported in the JSON, including the oscillator nets. Bounding boxes are conservative at corners. Via intersections are tabulated separately.", "")
table(["Body","Crossing net","Layer","Track length mm","Track UUID"],
      [(ref,r["net"],r["layer"],num(r["length_mm"]),r["uuid"])
       for ref,x in d["hse"]["under_components"].items() for r in x["intersecting_tracks"]])
put("## DFM and via intersections", "")
count=Counter(v["type"] for v in json.loads((out/"drc.json").read_text(encoding="utf-8-sig"))["violations"])
put("DRC warning types: "+", ".join(f"{k} ({v})" for k,v in sorted(count.items()))+".",
    "Via overlap lists same-net copper overlaps and separates drill overlap from annular-ring-only overlap. A via hole in a solderable pad, including J5.2, still needs review against the assembly process even where DRC passes.", "")
table(["Pad","Pad net","Via net","Layer","Via x, y mm","Drill mm","Drill overlap","Via UUID"],
      [(r["pad"],r["pad_net"],r["via_net"],r["layer"],", ".join(f"{x:.4f}" for x in r["position_mm"]),
        num(r["drill_mm"]),r["drill_intersects"],r["via_uuid"]) for r in dfm["smd_via_intersections"]])
table(["DRC rule","Net","Layer(s)","Length mm","UUID"],
      [(r["rule"],r.get("net","—"),", ".join(r.get("layers",[])),num(r.get("length_mm")),r.get("uuid",r.get("drc_item",{}).get("uuid","—"))) for r in dfm["dangling"]])
put("The via length in this table is the assumed drilled span. Track length is the length of the DRC-reported track item, which can include copper beyond the open end.", "",
    "## Reproduce", "",
    "From this folder, run `run.ps1`. It invokes the KiCad 10 CLI on the original layout and schematic without a save flag, then regenerates the extraction and this report. The runner checks the source hashes before and after.", "")
(out/"baseline_audit.md").write_text(chr(10).join(lines),encoding="utf-8")
