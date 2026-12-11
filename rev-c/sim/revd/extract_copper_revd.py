"""Rev D DC copper extraction (WP08 wave 4, Claude subagent). Same solver as ../extract_copper.py (its functions
`thick` and `net_resistances` are loaded from that file unchanged, so the 35d6a54 reproduction is untouched), with the
Rev D pin map (U10 TPS630701RNMR, U13 TPS2553, J17 separate SERVO_V input, C63/C64) and the JLC stackup of --fab
(outer 35 um, inner 15.2 um, via plating 20 um, 20 C).

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" -I -B extract_copper_revd.py <board.kicad_pcb> <design.json> <out.json>

Tracks and vias only: copper pours are NOT credited (the Rev D board has VBAT_IN on an In4 strip, SERVO_V pours on
F.Cu/B.Cu and a Q1 source pour), so pour-assisted paths read high. For the 1S input-drop cases this is conservative
(more drop); "open" means the pair is joined only through a pour."""
import ast, sys, json, math, itertools
from pathlib import Path
import numpy as np
import pcbnew

HERE = Path(__file__).resolve().parent
board, design_path, out_path = sys.argv[1:4]
ns = dict(pcbnew=pcbnew, np=np, math=math, itertools=itertools, RHO=1.72e-8, T_OUT=35e-6, T_IN=15.2e-6, PLATING=20e-6,
          BOARD_T=1.6e-3, b=pcbnew.LoadBoard(board))
src = (HERE.parent / "extract_copper.py").read_text(encoding="utf-8")
for node in ast.parse(src).body:
    if isinstance(node, ast.FunctionDef) and node.name in ("thick", "net_resistances"):
        exec(compile(ast.Module([node], []), "extract_copper.py", "exec"), ns)
design = json.load(open(design_path, encoding="utf-8"))
assert design["U10"]["mpn"] == "TPS630701RNMR" and design["U13"]["mpn"] == "TPS2553DBVR", "not a Rev D design.json"
studies = {
    "VBAT_IN": [("J3.1", "Q1.3"), ("J3.1", "J2.1"), ("J2.1", "Q1.3"), ("J3.1", "D10.1")],
    "VBAT": [("Q1.2", "U10.12"), ("Q1.2", "U10.13"), ("Q1.2", "D1.1")],
    "+5V": [("U10.7", "D8.2"), ("U10.7", "U13.1"), ("U10.8", "D8.2"), ("U10.8", "U13.1")],
    "REG3V3_IN": [("D8.1", "U3.3"), ("D2.1", "U3.3")],
    "+5V_PORTS": [("U13.6", "J7.1"), ("U13.6", "J8.1"), ("U13.6", "J9.1")],
    "SERVO_V": [("J17.1", f"J{i}.2") for i in (11, 12, 13, 14)] + [("J17.1", r + ".1") for r in ("C15", "C16", "C63", "C64", "D6")],
    "+3V3": [("L2.2", "U1.50")],
    "BB_L1": [("U10.11", "L1.1")], "BB_L2": [("U10.9", "L1.2")],
}
out = {"board": str(Path(board).name), "assumptions": "JLC 6-layer: outer 35 um, inner 15.2 um, via 20 um plating, 20 C; tracks and vias "
       "only (pours ignored, so pour-assisted nets read high; 'null' = joined only through a pour)", "nets": {}}
for net, pairs in studies.items():
    res, widths, nvia = ns["net_resistances"](net, pairs)
    out["nets"][net] = {"pairs_ohm": res, "track_widths_mm": widths, "vias": nvia}
    print(f"{net:10} widths {widths} vias {nvia}")
    for k, v in res.items():
        print(f"   {k:22} {'open (pour only)' if v is None else f'{v * 1e3:8.2f} mOhm'}")
json.dump(out, open(out_path, "w", encoding="utf-8", newline="\n"), indent=1)
