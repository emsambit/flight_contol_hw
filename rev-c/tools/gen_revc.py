"""FC-01 Rev C generator: one source of truth for the Rev C design.

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" rev-c/tools/gen_revc.py [--pcb]

Writes (all under rev-c/):
  libraries/FC01C.kicad_sym      flattened symbols (Rev B FC01 parts + KiCad 10 stock parts)
  libraries/*.pretty             footprint snapshots (Rev B libraries + KiCad 10 stock + generated solder pads)
  kicad/FC01-RevC.kicad_sch      flat A1 schematic: every used pin gets a short wire + net label, unused pins a no-connect
  kicad/FC01-RevC.kicad_pro, sym-lib-table, fp-lib-table
  kicad/FC01-RevC.kicad_pcb      (--pcb) starter board: 36 x 36 mm, 6 layers, 4x M3 on 30.5 mm, all footprints with nets,
                                 placed beside the outline for interactive placement/routing in KiCad.
Design decisions: see rev-c/SPEC.md (2026-12-01 answers: no ESP32-C3, servo rail jumper VBAT/5V, no INA226, solder pads)."""
import os, re, sys, json, shutil, uuid, hashlib

HERE = os.path.dirname(os.path.abspath(__file__))
REVC = os.path.normpath(os.path.join(HERE, ".."))
REPO = os.path.normpath(os.path.join(REVC, ".."))
KICAD = os.path.join(os.environ.get("LOCALAPPDATA", ""), "Programs", "KiCad", "10.0")
STOCK_SYM = os.path.join(KICAD, "share", "kicad", "symbols")
STOCK_FP = os.path.join(KICAD, "share", "kicad", "footprints")
REVB_LIB = os.path.join(REPO, "rev-b-candidate", "libraries")
LIBDIR = os.path.join(REVC, "libraries"); KDIR = os.path.join(REVC, "kicad")
PROJECT = "FC01-RevC"
# deterministic uuids so regenerating does not churn the files
def U(*key): return str(uuid.UUID(hashlib.md5(("fc01c/" + "/".join(map(str, key))).encode()).hexdigest()))
ROOT = U("root")

# ----------------------------------------------------------------------------------------------- s-expression helpers
def block(t, s):
    d = 0; ins = False; i = s
    while True:
        c = t[i]
        if ins:
            if c == "\\": i += 1
            elif c == '"': ins = False
        elif c == '"': ins = True
        elif c == "(": d += 1
        elif c == ")":
            d -= 1
            if d == 0: return t[s:i + 1]
        i += 1
def find_symbol(txt, name):
    m = re.search(r'\(symbol "%s"' % re.escape(name), txt)
    if not m: raise KeyError(name)
    return block(txt, m.start())

# ----------------------------------------------------------------------------------------------- symbol library
# local name -> (source library file, source symbol name)
SYMS = {
    "STM32H743VIT6": ("revb", "U1"), "ICM-42688-P": ("revb", "U7"), "MMC5983MA": ("revb", "U8"), "BMP390": ("revb", "U9"),
    "TMP117": ("revb", "U4"), "W25Q128JVSIQ": ("revb", "U6"), "USBLC6-2SC6": ("revb", "U2"), "AP63203WU-7": ("revb", "U3"),
    "USB4105-GF-A": ("revb", "J1"), "SW_Push": ("revb", "SW2"), "LED": ("revb", "D1"), "C": ("revb", "C1"), "R": ("revb", "R2"),
    "L": ("revb", "L1"), "TestPoint": ("revb", "TP1"),
    "TPS63061": ("Regulator_Switching", "TPS63061"), "Micro_SD_Card_Det_Hirose_DM3AT": ("Connector", "Micro_SD_Card_Det_Hirose_DM3AT"),
    "Crystal_GND24": ("Device", "Crystal_GND24"), "D_TVS": ("Device", "D_TVS"), "D_Schottky": ("Device", "D_Schottky"),
    "D_Zener": ("Device", "D_Zener"),
    "Q_PMOS_GSD": ("Transistor_FET", "Q_PMOS_GSD"), "Q_NMOS_GSD": ("Transistor_FET", "Q_NMOS_GSD"),
    "SolderJumper_3_Bridged12": ("Jumper", "SolderJumper_3_Bridged12"),
    "Conn_01x02": ("Connector_Generic", "Conn_01x02"), "Conn_01x03": ("Connector_Generic", "Conn_01x03"),
    "Conn_01x05": ("Connector_Generic", "Conn_01x05"), "Conn_01x06": ("Connector_Generic", "Conn_01x06"),
    "Conn_01x04_MountingPin": ("Connector_Generic_MountingPin", "Conn_01x04_MountingPin"),
    "Conn_01x06_MountingPin": ("Connector_Generic_MountingPin", "Conn_01x06_MountingPin"),
    "Conn_01x08_MountingPin": ("Connector_Generic_MountingPin", "Conn_01x08_MountingPin"),
    "PWR_FLAG": ("power", "PWR_FLAG"),
    "CC2500": ("RF", "CC2500"), "Conn_Coaxial": ("Connector", "Conn_Coaxial"),
}
_libcache = {}
def libtext(src):
    if src not in _libcache:
        p = os.path.join(REVB_LIB, "FC01.kicad_sym") if src == "revb" else os.path.join(STOCK_SYM, src + ".kicad_sym")
        _libcache[src] = open(p, encoding="utf-8").read()
    return _libcache[src]
def rename_symbol(b, old, new):
    b = b.replace('(symbol "%s"' % old, '(symbol "%s"' % new, 1)
    return re.sub(r'\(symbol "%s_(\d+)_(\d+)"' % re.escape(old), lambda m: '(symbol "%s_%s_%s"' % (new, m.group(1), m.group(2)), b)
FLAT = {   # local symbol -> {"pins": ((number, name, type, x, y, angle), ...), optional "box" (x0, y0, x1, y1), "ref_y", "value_y"}
    # CR-WP02-01 r2 (D-03): TI SLVS841G (TPS2552/53) DBV pin table: 1 IN, 2 GND, 3 EN (TPS2553: active high),
    # 4 /FAULT (open drain), 5 ILIM, 6 OUT. Replaces the TPS2051CDBV symbol (TI SLVSAU6), no longer used.
    "TPS2553DBV": {"pins": ((1, "IN", "power_in", -10.16, 2.54, 0), (2, "GND", "power_in", 0, -7.62, 90),
                            (3, "EN", "input", -10.16, -2.54, 0), (4, "~{FAULT}", "open_collector", 10.16, -2.54, 180),
                            (5, "ILIM", "input", 10.16, 0, 180), (6, "OUT", "power_out", 10.16, 2.54, 180))},
    # CR-WP02-01 r2 (D-02 amended): TI SLVSC58B section 6 Pin Functions, TPS630701 in RNM0015A (VQFN-HR 15). The second VOUT
    # pin (8) is typed passive so that the two VOUT pins of one device on one net raise no power_out/power_out ERC conflict.
    "TPS630701": {"pins": ((12, "VIN", "power_in", -12.7, 10.16, 0), (13, "VIN", "power_in", -12.7, 7.62, 0),
                           (14, "EN", "input", -12.7, 2.54, 0), (1, "PS/SYNC", "input", -12.7, 0, 0),
                           (15, "VSEL", "input", -12.7, -2.54, 0), (11, "L1", "passive", -12.7, -7.62, 0),
                           (7, "VOUT", "power_out", 12.7, 10.16, 180), (8, "VOUT", "passive", 12.7, 7.62, 180),
                           (5, "FB", "input", 12.7, 2.54, 180), (6, "FB2", "input", 12.7, 0, 180),
                           (2, "PG", "open_collector", 12.7, -2.54, 180), (3, "VAUX", "passive", 12.7, -5.08, 180),
                           (9, "L2", "passive", 12.7, -7.62, 180),
                           (4, "GND", "power_in", -2.54, -15.24, 90), (10, "PGND", "power_in", 2.54, -15.24, 90)),
                  "box": (-10.16, 12.7, 10.16, -12.7), "ref_y": 15.24, "value_y": -17.78},
}
# Sprint 1 Fix A (owner decision D-18, 2026-12-12; fixer_hw_flc records/SPRINT1/FINDINGS.md): pin electrical types
# corrected to the manufacturer pin tables. Names, numbers, positions and nets are unchanged.
PIN_FIX = {
    "STM32H743VIT6": {"13": "bidirectional",   # PH1-OSC_OUT, I/O (F-U1-1)
                      "14": "bidirectional",   # NRST, I/O (F-U1-2)
                      "17": "input", "18": "input"},   # PC2_C / PC3_C, ANA analog-only input (F-U1-3)
    "W25Q128JVSIQ": {"3": "bidirectional", "7": "bidirectional"},   # /WP (IO2), /HOLD (IO3) (F-U6-1)
    "ICM-42688-P": {"1": "bidirectional"},     # AP_SDO (SPI output) / AP_AD0 (I2C input) (F-U7-1)
    "MMC5983MA": {"5": "output", "10": "power_in", "15": "output"},   # SDO O, CAP P, INT O (F-U8-1/2/3)
    "BMP390": {"7": "output"},                 # INT output, push-pull after reset (F-U9-1)
    "CC2500": {"2": "tri_state", "3": "tri_state"},   # SO (GDO1), GDO2: digital outputs, 3-state (F-U11-1)
    "TPS2553DBV": {"5": "output"},             # ILIM (F-U13-1)
}
def apply_pin_fix(local, b):
    fx = PIN_FIX.get(local)
    if not fx: return b
    out = []; i = 0
    for m in re.finditer(r'\(pin (\w+) (\w+)', b):
        if m.start() < i: continue
        pb = block(b, m.start()); num = re.search(r'\(number "([^"]*)"', pb).group(1)
        out.append(b[i:m.start()])
        out.append(pb.replace("(pin %s " % m.group(1), "(pin %s " % fx[num], 1) if num in fx else pb)
        i = m.start() + len(pb)
    out.append(b[i:])
    return "".join(out)
def flat_symbol(local):
    return apply_pin_fix(local, _flat_symbol(local))
def _flat_symbol(local):
    if local in FLAT:
        spec = FLAT[local]; x0, y0, x1, y1 = spec.get("box", (-7.62, 5.08, 7.62, -5.08))
        effects = '(effects (font (size 1.27 1.27)))'
        pins = " ".join(
            f'(pin {kind} line (at {x} {y} {angle}) (length 2.54) '
            f'(name "{name}" {effects}) (number "{number}" {effects}))'
            for number, name, kind, x, y, angle in spec["pins"])
        return (
            f'(symbol "{local}" (in_bom yes) (on_board yes) '
            f'(property "Reference" "U" (at 0 {spec.get("ref_y", 7.62)} 0) {effects}) '
            f'(property "Value" "{local}" (at 0 {spec.get("value_y", -10.16)} 0) {effects}) '
            f'(symbol "{local}_0_1" (rectangle (start {x0} {y0}) (end {x1} {y1}) '
            f'(stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol "{local}_1_1" {pins}))'
        )
    if local == "TS5A3160DBV":
        # Single unit with visible power pins. DBV pinout from TI SCDS216E.
        rows = (
            (1, "NO", "passive", -10.16, 2.54, 0),
            (2, "GND", "power_in", 10.16, -2.54, 180),
            (3, "NC", "passive", -10.16, 0, 0),
            (4, "COM", "passive", 10.16, 0, 180),
            (5, "V+", "power_in", 10.16, 2.54, 180),
            (6, "IN", "input", -10.16, -2.54, 0),
        )
        effects = '(effects (font (size 1.27 1.27)))'
        pins = "\n".join(
            f'(pin {kind} line (at {x} {y} {angle}) (length 2.54) '
            f'(name "{name}" {effects}) (number "{number}" {effects}))'
            for number, name, kind, x, y, angle in rows
        )
        return (
            f'(symbol "{local}" (in_bom yes) (on_board yes) '
            f'(property "Reference" "U" (at 0 7.62 0) {effects}) '
            f'(property "Value" "{local}" (at 0 -7.62 0) {effects}) '
            f'(symbol "{local}_0_1" (rectangle (start -7.62 5.08) (end 7.62 -5.08) '
            f'(stroke (width 0.254) (type default)) (fill (type background)))) '
            f'(symbol "{local}_1_1" {pins}))'
        )
    src, name = SYMS[local]
    txt = libtext(src); b = find_symbol(txt, name)
    ext = re.search(r'\(extends "([^"]+)"\)', b)
    if ext:  # stock derived symbol: parent graphics/pins + child properties
        parent = find_symbol(txt, ext.group(1))
        pb = rename_symbol(parent, ext.group(1), local)
        for pm in re.finditer(r'\(property "([^"]+)" "([^"]*)"', b):
            k, v = pm.group(1), pm.group(2)
            if re.search(r'\(property "%s" "' % re.escape(k), pb):
                pb = re.sub(r'(\(property "%s" )"[^"]*"' % re.escape(k), lambda m: m.group(1) + '"%s"' % v.replace("\\", "\\\\"), pb, count=1)
        return pb
    return rename_symbol(b, name, local)
def sym_pins(symtext):
    """number -> (name, x, y, angle, type)"""
    out = {}
    for pm in re.finditer(r'\(pin (\w+) \w+\s*\(at ([-\d.]+) ([-\d.]+) ?([-\d.]*)\)(.*?)\(name "([^"]*)"(.*?)\(number "([^"]*)"', symtext, re.S):
        out[pm.group(8)] = (pm.group(6), float(pm.group(2)), float(pm.group(3)), float(pm.group(4) or 0), pm.group(1))
    return out

# ----------------------------------------------------------------------------------------------- footprints
FP_SRC = {  # lib -> list of (footprint, source: "revb" | "stock")
    "Package_QFP": [("LQFP-100_14x14mm_P0.5mm", "revb")],
    "Package_LGA": [("LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "revb")],
    "FC01_Parts": [("MMC5983MA_LGA16", "revb"), ("BMP390_LGA-10_2x2mm", "revb"), ("TMP117_DRV_NoExposedPadPaste", "revb")],
    "Package_SO": [("SOIC-8_5.3x5.3mm_P1.27mm", "revb")],
    "Package_TO_SOT_SMD": [("SOT-23-6", "revb"), ("SOT-23", "stock"), ("SOT-23-5", "stock")],
    "Connector_PinHeader_2.54mm": [("PinHeader_1x03_P2.54mm_Vertical", "stock")],
    "Connector_USB": [("USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "revb")],
    "LED_SMD": [("LED_0603_1608Metric", "revb")],
    "Inductor_SMD": [("L_Coilcraft_XAL4020-XXX", "revb"), ("L_Coilcraft_XxL4020", "stock"), ("L_0402_1005Metric", "stock")],
    "Package_DFN_QFN": [("Texas_RGP0020H_VQFN-20-1EP_4x4mm_P0.5mm_EP2.4x2.4mm", "stock")],
    "Connector_Coaxial": [("U.FL_Hirose_U.FL-R-SMT-1_Vertical", "stock")],
    "Capacitor_SMD": [("C_0402_1005Metric", "stock"), ("C_0603_1608Metric", "revb"), ("C_0805_2012Metric", "revb"), ("C_1206_3216Metric", "stock")],
    "Resistor_SMD": [("R_0402_1005Metric", "stock"), ("R_0603_1608Metric", "revb")],
    "TestPoint": [("TestPoint_Pad_D1.0mm", "stock")],
    "Button_Switch_SMD": [("SW_SPST_PTS810", "stock")],
    "Package_SON": [("Texas_S-PWSON-N10", "stock")],   # thermal vias are added during layout
    "Crystal": [("Crystal_SMD_3225-4Pin_3.2x2.5mm", "stock")],
    "Diode_SMD": [("D_SOD-123F", "stock"), ("D_SOD-323", "stock")],
    "Connector_JST": [("JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "stock"), ("JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal", "stock"),
                      ("JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal", "stock")],
    "Connector": [("Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "stock")],
    "Connector_Card": [("microSD_HC_Hirose_DM3AT-SF-PEJM5", "stock")],
    "MountingHole": [("MountingHole_3.2mm_M3", "stock")],
}
def pad_fp(name, n, pitch, w, h, label):
    """generated SMD solder-pad row footprint"""
    pads = []; x0 = -(n - 1) * pitch / 2
    for i in range(n):
        pads.append(f'\t(pad "{i + 1}" smd roundrect (at {x0 + i * pitch:.3f} 0) (size {w} {h}) (layers "F.Cu" "F.Mask") (roundrect_rratio 0.25))')
    cx = (n - 1) * pitch / 2 + w / 2 + 0.25; cy = h / 2 + 0.25
    return f'''(footprint "{name}"
\t(version 20241229)
\t(generator "fc01c_gen")
\t(layer "F.Cu")
\t(descr "{label}: {n} solder pads, pitch {pitch} mm, {w} x {h} mm (generated by rev-c/tools/gen_revc.py)")
\t(attr smd)
\t(property "Reference" "REF**" (at 0 {-h / 2 - 1:.2f} 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))
\t(property "Value" "{name}" (at 0 {h / 2 + 1:.2f} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))
\t(fp_rect (start {-cx:.3f} {-cy:.3f}) (end {cx:.3f} {cy:.3f}) (stroke (width 0.05) (type default)) (fill no) (layer "F.CrtYd"))
\t(fp_rect (start {-cx + 0.15:.3f} {-cy + 0.15:.3f}) (end {cx - 0.15:.3f} {cy - 0.15:.3f}) (stroke (width 0.1) (type default)) (fill no) (layer "F.Fab"))
{chr(10).join(pads)}
)
'''
GEN_FP = {"FC01C_Pads": {
    "SolderPads_1x02_P3.0mm_2.2x3.0mm": (2, 3.0, 2.2, 3.0, "Battery leads"),
    "SolderPads_1x02_P3.0mm_2.0x2.8mm": (2, 3.0, 2.0, 2.8, "Servo power input: SERVO+, GND (20 AWG)"),
    "SolderPads_1x03_P3.0mm_2.2x3.0mm": (3, 3.0, 2.2, 3.0, "Servo power: BAT+, SERVO+, GND"),
    "SolderPads_1x02_P1.5mm_1.0x1.8mm": (2, 1.5, 1.0, 1.8, "Buzzer"),
    "SolderPads_1x03_P1.5mm_1.0x1.8mm": (3, 1.5, 1.0, 1.8, "Servo output / debug UART"),
    "SolderPads_1x05_P1.5mm_1.0x1.8mm": (5, 1.5, 1.0, 1.8, "Motor outputs 1-4 + GND"),
}}
# CR-WP02-01 r2 / CR-WP02-02 r2: U10 TPS630701RNMR land. KiCad 10.0.8 has no RNM0015A footprint. Source: TI SLVSC58B mechanical
# pages, RNM0015A "Example Board Layout" and "Example Stencil Design", drawing 4222000/B 03/2020 (top view, mm, origin = package
# centre, +y down). Coordinates were read from the drawing's vector geometry (scale 20:1 and 30:1, calibrated on the 0.5 mm pitch)
# and agree with every labelled dimension: 8X (0.6) x 8X (0.25), 5X (0.5) pitch, (1.15), 2X (0.725), 2X (0.775), (2.8), (1.7),
# 2X (1.35), 2X (0.75), 4X (0.6); stencil 4X (0.575), 2X (0.388), 2X (1.163), 2X (0.72), (0.14), (1.06).
#  - Pads 1-6, 14, 15: non-solder-mask-defined, metal 0.6 x 0.25 (R0.05), mask opening +0.05 all round, paste = metal.
#  - Pads 7-13: solder-mask-defined. Copper = "metal under solder mask" outline (R0.1); mask opening 0.05 inside it (R0.05).
#    Pins 7/8 (VOUT) and 12/13 (VIN) share one metal land 0.85 x 0.70 whose mask opening is a U (two 0.25 x 0.60 fingers joined
#    by a 0.75 x 0.25 bar). Modelled as pad 8 / 12 = the whole metal land, pad 7 / 13 = the finger inside it (same net), plus a
#    mask-only and a paste-only aperture pad carrying the U outline (corners square; drawing R0.05 / 0.05 chamfer).
#  - Paste for pads 9-11: two chamfered apertures each per the stencil drawing (0.125 mm stencil). No exposed pad.
def rnm0015a_fp(name):
    e = '(effects (font (size 0.8 0.8) (thickness 0.12)))'
    out = []
    def rr(num, x, y, w, h, r, layers, extra=""):
        out.append(f'\t(pad "{num}" smd roundrect (at {x:g} {y:g}) (size {w:g} {h:g}) (layers {layers}) '
                   f'(roundrect_rratio {r / min(w, h):.6f}){extra})')
    NSMD = '"F.Cu" "F.Paste" "F.Mask"'
    for n, y in ((1, -0.75), (2, -0.25), (3, 0.25), (4, 0.75)): rr(n, -1.15, y, 0.6, 0.25, 0.05, NSMD, " (solder_mask_margin 0.05)")
    for n, x, y in ((5, -0.725, 1.4), (6, -0.225, 1.4), (14, -0.225, -1.4), (15, -0.725, -1.4)):
        rr(n, x, y, 0.25, 0.6, 0.05, NSMD, " (solder_mask_margin 0.05)")
    for n, x, y, w in ((9, 0.775, 0.5, 1.45), (10, 0.6, 0.0, 1.8), (11, 0.775, -0.5, 1.45)):
        rr(n, x, y, w, 0.35, 0.1, '"F.Cu" "F.Mask"', " (solder_mask_margin -0.05)")
    for y in (-0.5, 0.5):
        for x, w in ((0.3875, 0.575), (1.1625, 0.575)):
            out.append(f'\t(pad "" smd roundrect (at {x:g} {y:g}) (size {w:g} 0.25) (layers "F.Paste") (roundrect_rratio 0) '
                       f'(chamfer_ratio 0.2) (chamfer top_left top_right bottom_left bottom_right))')
    for x, w in ((0.14, 0.72), (1.06, 0.72)):
        out.append(f'\t(pad "" smd roundrect (at {x:g} 0) (size {w:g} 0.25) (layers "F.Paste") (roundrect_rratio 0) '
                   f'(chamfer_ratio 0.2) (chamfer top_left top_right bottom_left bottom_right))')
    for land, finger, s in (("12", "13", -1), ("8", "7", 1)):
        rr(land, 0.525, 1.4 * s, 0.85, 0.7, 0.1, '"F.Cu"')
        out.append(f'\t(pad "{finger}" smd rect (at 0.275 {1.4 * s:g}) (size 0.25 0.6) (layers "F.Cu"))')
        u = [(0.15, 1.10), (0.90, 1.10), (0.90, 1.70), (0.65, 1.70), (0.65, 1.35), (0.40, 1.35), (0.40, 1.70), (0.15, 1.70)]
        pts = " ".join(f"(xy {x - 0.275:g} {(y - 1.4) * s:g})" for x, y in u)
        for layer in ("F.Mask", "F.Paste"):
            out.append(f'\t(pad "" smd custom (at 0.275 {1.4 * s:g}) (size 0.25 0.25) (layers "{layer}") '
                       f'(options (clearance outline) (anchor rect)) (primitives (gr_poly (pts {pts}) (width 0) (fill yes))))')
    return f'''(footprint "{name}"
\t(version 20241229)
\t(generator "fc01c_gen")
\t(layer "F.Cu")
\t(descr "TI RNM0015A VQFN-HR 15 pins, 2.5 x 3.0 mm, no exposed pad (TPS63070/TPS630701/TPS630702). Land and stencil per TI SLVSC58B, RNM0015A Example Board Layout / Example Stencil Design, drawing 4222000/B 03/2020 (generated by rev-c/tools/gen_revc.py)")
\t(tags "VQFN-HR RNM0015A TPS630701 TPS63070")
\t(attr smd)
\t(property "Reference" "REF**" (at 0 -2.5 0) (layer "F.SilkS") {e})
\t(property "Value" "{name}" (at 0 2.5 0) (layer "F.Fab") {e})
\t(fp_poly (pts (xy -0.75 -1.5) (xy 1.25 -1.5) (xy 1.25 1.5) (xy -1.25 1.5) (xy -1.25 -1)) (stroke (width 0.1) (type default)) (fill no) (layer "F.Fab"))
\t(fp_rect (start -1.75 -2) (end 1.75 2) (stroke (width 0.05) (type default)) (fill no) (layer "F.CrtYd"))
\t(fp_circle (center -1.35 -1.35) (end -1.25 -1.35) (stroke (width 0.1) (type default)) (fill yes) (layer "F.SilkS"))
\t(fp_text user "${{REFERENCE}}" (at 0 0 0) (layer "F.Fab") (effects (font (size 0.5 0.5) (thickness 0.08))))
{chr(10).join(out)}
)
'''
GEN_PKG = {"FC01C_Packages": {"TI_RNM0015A_VQFN-HR-15_2.5x3mm": rnm0015a_fp}}
def build_footprints():
    for lib, items in GEN_PKG.items():
        d = os.path.join(LIBDIR, lib + ".pretty"); os.makedirs(d, exist_ok=True)
        for name, fn in items.items():
            open(os.path.join(d, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(fn(name))
    for lib, items in FP_SRC.items():
        d = os.path.join(LIBDIR, lib + ".pretty"); os.makedirs(d, exist_ok=True)
        for fp, src in items:
            s = os.path.join(REVB_LIB if src == "revb" else STOCK_FP, lib + ".pretty", fp + ".kicad_mod")
            dst = os.path.join(d, fp + ".kicad_mod")
            if os.path.exists(dst): os.chmod(dst, 0o666)   # stock files are read-only; copy content only
            shutil.copyfile(s, dst)
    for lib, items in GEN_FP.items():
        d = os.path.join(LIBDIR, lib + ".pretty"); os.makedirs(d, exist_ok=True)
        for name, (n, p, w, h, lab) in items.items():
            open(os.path.join(d, name + ".kicad_mod"), "w", encoding="utf-8", newline="\n").write(pad_fp(name, n, p, w, h, lab))
    return sorted(list(FP_SRC) + list(GEN_FP) + list(GEN_PKG))

# ----------------------------------------------------------------------------------------------- the design
FP = {"C0402": "Capacitor_SMD:C_0402_1005Metric", "C0603": "Capacitor_SMD:C_0603_1608Metric", "C0805": "Capacitor_SMD:C_0805_2012Metric",
      "C1206": "Capacitor_SMD:C_1206_3216Metric", "R0402": "Resistor_SMD:R_0402_1005Metric", "R0603": "Resistor_SMD:R_0603_1608Metric"}
PARTS = []      # dicts: ref, sym, value, fp, mpn, mfr, pins{number: net}, group
_auto = {"C": 0, "R": 0}
# CR-WP04-02 r3 (D-10, owner 2026-12-08): every BOM line names its manufacturer. Source: rev-c/requirements/APPROVED_PARTS.md
# (WP04, D-10 approved) section 1 "Manufacturer (JLC-reported)" column; where a CR names the maker (CR-WP04-02 r2/r3,
# CR-WP04-01 r2, CR-WP04-08 r3, CR-WP02-01 r2) that name is used. D11/D12 have no JLC listing ("n/a"): the maker of the MPN
# (Diodes SD09 datasheet / Nexperia BZX38450 datasheet, both cited in APPROVED_PARTS A-05/A-06) is used.
MFR = {
    "CL31A226KAHNNNE": "Samsung Electro-Mechanics",
    "GRM155R71C104KA88D": "Murata Electronics", "GRM155R71H103KA88D": "Murata Electronics", "GRM21BR61E226ME44L": "Murata Electronics",
    "GRM21BR61A226ME44L": "Murata Electronics", "GRM21BR61E106KA73L": "Murata Electronics", "GRM188R61A106KE69D": "Murata Electronics",
    "GRM155R61A225KE95D": "Murata Electronics", "GRM155R61A105KE15D": "Murata Electronics", "GRM1555C1H150JA01D": "Murata Electronics",
    "GRM155R61A104KA01D": "Murata Electronics", "GRM1555C1H270JA01J": "Murata Electronics", "GRM1555C1H101JA01D": "Murata Electronics",
    "GRM1555C1H1R0CA01D": "Murata Electronics", "GJM1555C1H1R8BB01D": "Murata Electronics", "GRM1555C1H1R5CA01D": "Murata Electronics",
    "GRM1555C1H221JA01D": "Murata Electronics", "BLM15PX121SN1D": "Murata Electronics", "LQG15HS1N2S02D": "Murata Electronics",
    "SMF9.0CA": "Littelfuse",                                   # D1, D6, D10: CR-WP04-02 r3 (Littelfuse C1851351)
    "B5819WS": "Jiangsu Changjiang Electronics (CJ)",           # D2, D5, D8: CR-WP04-02 r2 (CJ C22624)
    "BZT52C10S-7-F": "Diodes Incorporated",                     # D7: CR-WP04-02 r2, CR-WP02-01 r2 section 3 (C260895)
    "BAT54WS-7-F": "Diodes Incorporated",                       # D9: CR-WP04-02 r2 (C124205)
    "AO3401A": "Alpha & Omega Semiconductor",                   # Q1: CR-WP04-02 r2 (AOS C15127, not UMW C347476)
    "AO3400A": "Alpha & Omega Semicon",
    "150060GS75000": "Wurth Elektronik", "150060AS75000": "Wurth Elektronik",
    "SD09-7": "Diodes Incorporated", "BZX38450-B3V0X": "Nexperia",
    "USB4105-GF-A": "Global Connector Technology",
    "SM08B-SRSS-TB": "JST", "SM06B-SRSS-TB": "JST", "SM04B-SRSS-TB": "JST",
    "DM3AT-SF-PEJM5": "HRS(Hirose)", "U.FL-R-SMT-1(10)": "HRS(Hirose)", "TSW-103-07-L-S": "Samtec",
    "XFL4020-102MEC": "Coilcraft", "XAL4030-332MEC": "Coilcraft",
    "RC0402FR-0710KL": "YAGEO", "RL0603FR-070R47L": "YAGEO", "RC0402FR-0741K2L": "YAGEO", "RC0402FR-074K7L": "YAGEO",
    "RC0402FR-071KL": "YAGEO", "RC0402FR-075K1L": "YAGEO", "RC0402FR-073K3L": "YAGEO", "RC0402FR-075K6L": "YAGEO",
    "RC0402FR-0722RL": "YAGEO", "RC0402FR-0747KL": "YAGEO", "RC0402FR-072K2L": "YAGEO", "RC0402FR-07100KL": "YAGEO",
    "RC0402FR-07100RL": "YAGEO", "RC0402FR-0756KL": "YAGEO",
    "PTS810SJM250SMTRLFS": "C&K", "STM32H743VIT6TR": "STMicroelectronics", "USBLC6-2SC6": "TECH PUBLIC",
    "AP63203WU-7": "Diodes Incorporated", "TMP117AIDRVR": "Texas Instruments", "W25Q128JVSIQ": "Winbond Elec",
    "ICM-42688-P": "TDK InvenSense", "MMC5983MA": "MEMSIC", "BMP390": "Bosch Sensortec",
    "CC2500RGPR": "Texas Instruments", "TS5A3160DBVR": "Texas Instruments",
    "TPS630701RNMR": "Texas Instruments", "TPS2553DBVR": "Texas Instruments",   # CR-WP02-01 r2 / CR-WP04-08 r3 (C2876599, C55266)
    "AC0402FR-0756K2L": "YAGEO",                                                # R_ILIM, CR-WP04-08 r3 (C227142)
    "X32258MOB4SI": "YXC Crystal Oscillators", "X322526MQB4SI": "YXC Crystal Oscillators",
}
# CR-WP04-03 r2 (D-10, owner 2026-12-08: "default build STD (U8/C33 DNP)"): build variants from one schematic.
# A part with variant="MAG" is fitted only in the MAG build; in the default STD build it is emitted (dnp yes) (in_bom no).
# Footprints, nets and placement stay identical in both builds. WP09 derives the MAG BOM/CPL from design.json ("variant").
BUILD = "STD"
def part(ref, sym, value, fp, mpn, pins, group, variant=""):
    if ref in _auto: _auto[ref] += 1; ref = f"{ref}{_auto[ref]}"
    if mpn and mpn not in MFR: raise SystemExit(f"{ref}: no manufacturer for MPN {mpn} (CR-WP04-02: every BOM line names its maker)")
    PARTS.append(dict(ref=ref, sym=sym, value=value, fp=fp, mpn=mpn, mfr=MFR.get(mpn, ""), pins=pins, group=group,
                      variant=variant, dnp=bool(variant) and variant != BUILD)); return ref
def cap(a, b, val, fp, mpn, group, variant=""): return part("C", "C", val, FP[fp], mpn, {"1": a, "2": b}, group, variant)
def res(a, b, val, fp, mpn, group): return part("R", "R", val, FP[fp], mpn, {"1": a, "2": b}, group)
C100N = ("100 nF", "C0402", "GRM155R71C104KA88D"); C10N = ("10 nF", "C0402", "GRM155R71H103KA88D")
C1U = ("1 uF", "C0402", "GRM155R61A105KE15D"); C2U2 = ("2.2 uF", "C0402", "GRM155R61A225KE95D")
C10U_6 = ("10 uF 10 V", "C0603", "GRM188R61A106KE69D"); C10U_25 = ("10 uF 25 V", "C0805", "GRM21BR61E106KA73L")
C22U_10 = ("22 uF 10 V", "C0805", "GRM21BR61A226ME44L"); C22U_16 = ("22 uF 25 V", "C1206", "CL31A226KAHNNNE")   # 25 V: the SMF9.0CA clamps at up to 15.4 V. Samsung X5R (JLC basic C12891); GRM31CR61E226ME15L not stocked at JLC
def r_(v, mpn): return (v, "R0402", mpn)

def design():
    G = "GND"
    # ---- battery input, protection, sensing
    part("J2", "Conn_01x08_MountingPin", "ESC (JST-SH 8)", "Connector_JST:JST_SH_SM08B-SRSS-TB_1x08-1MP_P1.00mm_Horizontal", "SM08B-SRSS-TB",
         {"1": "VBAT_IN", "2": G, "3": "ESC_CUR", "4": "ESC_TLM", "5": "M1", "6": "M2", "7": "M3", "8": "M4", "MP": G}, "power")
    part("J3", "Conn_01x02", "BAT 1S-2S", "FC01C_Pads:SolderPads_1x02_P3.0mm_2.2x3.0mm", "", {"1": "VBAT_IN", "2": G}, "power")
    part("Q1", "Q_PMOS_GSD", "AO3401A", "Package_TO_SOT_SMD:SOT-23", "AO3401A", {"1": "PFET_G", "2": "VBAT", "3": "VBAT_IN"}, "power")
    res("PFET_G", G, "10 k", "R0402", "RC0402FR-0710KL", "power")
    # Review 2026-12-03: clamp Q1 VGS. A VBAT spike up to the TVS clamp (~15.4 V) would exceed the AO3401A's +-12 V gate rating;
    # the Zener holds |VGS| <= ~10 V (10 k above limits its current).
    # D7 source: Diodes BZT52C10S-7-F (DS30093 Rev 20-2), C260895 (CR-WP02-01 r2 section 3, CR-WP04-02 r2); footprint and net unchanged.
    part("D7", "D_Zener", "BZT52C10S", "Diode_SMD:D_SOD-323", "BZT52C10S-7-F", {"1": "VBAT", "2": "PFET_G"}, "power")
    part("D1", "D_TVS", "SMF9.0CA", "Diode_SMD:D_SOD-123F", "SMF9.0CA", {"1": "VBAT", "2": G}, "power")
    cap("VBAT", "VBAT_SNUB", *C22U_16, "power"); res("VBAT_SNUB", G, "0.47R", "R0603", "RL0603FR-070R47L", "power")   # Yageo low-ohm series (LCSC C326953)
    # VBAT divider 41.2k/10k (gain 1/5.12; peer review 2026-12-07): 8.4 V -> 1.64 V, D1 clamp 15.4 V -> 3.06 V worst case,
    # a 3S pack by mistake (12.6 V) -> 2.48 V, all below PC0's 4.0 V abs max. Firmware scale: BF/RF 51, INAV 512, ArduPilot 5.12.
    res("VBAT", "VBAT_SENSE", "41.2 k 1%", "R0402", "RC0402FR-0741K2L", "power"); res("VBAT_SENSE", G, "10 k 1%", "R0402", "RC0402FR-0710KL", "power")
    cap("VBAT_SENSE", G, *C100N, "power")
    # Divide the specified 0-5 V ESC signal before the powered-off-protected switch.
    res("ESC_CUR", "CUR_DIV", "4.7 k 1%", "R0402", "RC0402FR-074K7L", "power")
    res("CUR_DIV", G, "10 k 1%", "R0402", "RC0402FR-0710KL", "power")
    cap("CUR_SENSE", G, *C10N, "power")
    # IN low selects NC -> COM while powered. The ADC pull-down discharges C3 when isolated.
    part("U12", "TS5A3160DBV", "TS5A3160DBVR", "Package_TO_SOT_SMD:SOT-23-6", "TS5A3160DBVR",
         {"1": None, "2": G, "3": "CUR_DIV", "4": "CUR_SENSE", "5": "+3V3", "6": G}, "power")
    res("CUR_SENSE", G, "10 k 1%", "R0402", "RC0402FR-0710KL", "power")
    cap("+3V3", G, *C100N, "power")
    part("D9", "D_Schottky", "BAT54WS", "Diode_SMD:D_SOD-323", "BAT54WS-7-F", {"1": "CUR_DIV", "2": G}, "power")   # Diodes DS30098 Rev 14-2, C124205 (CR-WP04-02 r2)
    # ---- 5 V buck-boost U10 (CR-WP02-01 r2, D-02 amended 2026-12-08): TPS630701 fixed 5 V, forced PWM (PS/SYNC low),
    # EN via 10 k (SLVSC58B section 11.1); 1S power-up >= 3.3 V (D-02). Pin map per SLVSC58B section 6: 1 PS/SYNC GND, 2 PG NC,
    # 3 VAUX, 4 GND, 5 FB to VOUT (fixed version), 6 FB2 NC, 7/8 VOUT, 9 L2, 10 PGND, 11 L1, 12/13 VIN, 14 EN, 15 VSEL GND.
    # PS/SYNC polarity is inverted against the TPS63061 (low = forced PWM). Extra VIN/VOUT capacitors (C60-C62) and the EN
    # resistor (R41) are appended at the end of design() so existing references keep their numbers.
    part("U10", "TPS630701", "TPS630701RNMR", "FC01C_Packages:TI_RNM0015A_VQFN-HR-15_2.5x3mm", "TPS630701RNMR",
         {"1": G, "2": "PORT_EN", "3": "BB_VAUX", "4": G, "5": "+5V", "6": None, "7": "+5V", "8": "+5V", "9": "BB_L2", "10": G,
          "11": "BB_L1", "12": "VBAT", "13": "VBAT", "14": "BB_EN", "15": G}, "5v")
    part("L1", "L", "1.0 uH", "Inductor_SMD:L_Coilcraft_XxL4020", "XFL4020-102MEC", {"1": "BB_L1", "2": "BB_L2"}, "5v")   # kept: SLVSC58B Table 5 (CR-WP02-01 r2)
    for _ in range(2): cap("VBAT", G, "22 uF 25 V", "C0805", "GRM21BR61E226ME44L", "5v")   # U10 input: 0805 22 uF/25 V keeps ~2x the 10 uF part's capacitance at 8.4 V bias (same land)
    for _ in range(3): cap("+5V", G, *C22U_10, "5v")
    cap("BB_VAUX", G, *C100N, "5v")   # C10: VAUX 100 nF (SLVSC58B section 7.3), now on pin 3
    # USB power (restored 2026-12-05): USB VBUS (D2) and +5V (D8) diode-OR into REG3V3_IN, the AP63203 input only.
    # On USB alone the MCU, sensors, flash, SD and CC2500 run (setup, DFU, log download) with the battery disconnected.
    # USB never reaches +5V, U10 or the 5 V ports (J7/J8/J9, buzzer), so it sees only C12 (10 uF, the USB 2.0 limit) at attach.
    # Budget: 3V3 load <= 0.42 A -> about 0.35 A from VBUS (USB 2.0 default 0.5 A with 5.1 k CC pull-downs).
    # Headroom: VBUS 4.40 V min at the device - B5819WS ~0.40 V at 0.35 A = 4.0 V > AP63203 3.8 V min VIN / 3.7 V max UVLO.
    part("D2", "D_Schottky", "B5819WS", "Diode_SMD:D_SOD-323", "B5819WS", {"1": "REG3V3_IN", "2": "USB_VBUS"}, "3v3")
    part("D8", "D_Schottky", "B5819WS", "Diode_SMD:D_SOD-323", "B5819WS", {"1": "REG3V3_IN", "2": "+5V"}, "3v3")
    # ---- 3.3 V buck (AP63203 from the REG3V3_IN diode-OR)
    part("U3", "AP63203WU-7", "AP63203WU-7", "Package_TO_SOT_SMD:SOT-23-6", "AP63203WU-7",
         {"1": "+3V3", "2": "REG3V3_IN", "3": "REG3V3_IN", "4": G, "5": "BUCK_SW", "6": "BUCK_BST"}, "3v3")
    cap("BUCK_BST", "BUCK_SW", *C100N, "3v3")
    part("L2", "L", "3.3 uH", "Inductor_SMD:L_Coilcraft_XAL4020-XXX", "XAL4030-332MEC", {"1": "BUCK_SW", "2": "+3V3"}, "3v3")   # DS41326 Table 2 asks 3.9 uH, which Coilcraft does not make in XAL4020/4030; 3.3 uH: 0.48 A ripple at 5.5 V in. XAL4030 shares the XAL4020 land (3.2 mm tall)
    cap("REG3V3_IN", G, *C10U_25, "3v3"); cap("+3V3", G, *C22U_10, "3v3"); cap("+3V3", G, *C22U_10, "3v3")
    # ---- servo power: SERVO_V is fed only through J17 (wire from the battery for HV servos, or an external BEC).
    # Never 2S on standard (4.8-6 V) servos. The +5 V servo option is removed.
    # Fabrication review 2026-12-05: the on-board BAT+ pad and link are removed. J17 (SERVO+ / GND) sits beside the servo headers
    # and takes servo power by its own wire, from the battery or an external BEC. No servo current crosses the FC's own supply
    # copper (simulation: the shared VBAT_IN track browned out the FC on 1S during a 6 A servo stall).
    part("J17", "Conn_01x02", "SERVO PWR: SERVO+ GND", "FC01C_Pads:SolderPads_1x02_P3.0mm_2.0x2.8mm", "",
         {"1": "SERVO_V", "2": G}, "outputs")
    cap("SERVO_V", G, *C22U_16, "outputs"); cap("SERVO_V", G, *C22U_16, "outputs")
    # D6: servo back-EMF / regen spikes. CR-WP03-01 r2 (D-04 c): stays SMF9.0CA bidirectional, source Littelfuse C1851351
    # (VRWM 9.0 V, VC 15.4 V at 13.0 A 10/1000 us, 200 W; Littelfuse SMF series rev. 05/15/20 via APPROVED_PARTS A-01).
    part("D6", "D_TVS", "SMF9.0CA", "Diode_SMD:D_SOD-123F", "SMF9.0CA", {"1": "SERVO_V", "2": G}, "outputs")
    # ---- MCU
    mcu = {"PA0": "STATUS", "PA1": "RPM", "PA2": "UART2_TX", "PA3": "UART2_RX", "PA4": "FLASH_CS", "PA5": "FLASH_SCK", "PA6": "FLASH_MISO", "PA7": "FLASH_MOSI",
           "PA9": "USB_VBUS_SENSE", "PA11": "USB_DM", "PA12": "USB_DP", "PA13": "SWDIO", "PA14": "SWCLK", "PB3": "SWO",
           "PB6": "I2C1_SCL", "PB7": "I2C1_SDA", "PB10": "I2C2_SCL", "PB11": "I2C2_SDA",
           "PB12": "IMU_CS", "PB13": "IMU_SCK", "PB14": "IMU_MISO", "PB15": "IMU_MOSI", "PC4": "IMU_INT",
           "PC0": "VBAT_SENSE", "PC1": "CUR_SENSE", "PC6": "RC_TX", "PC7": "RC_RX",
           "PC8": "SD_D0", "PC9": "SD_D1", "PC10": "SD_D2", "PC11": "SD_D3", "PC12": "SD_CLK", "PD2": "SD_CMD", "PD3": "SD_DETECT",
           "PD0": "GPS_RX", "PD1": "GPS_TX", "PB0": "BUZZER", "PD12": "M5", "PD13": "M6", "PD14": "M7", "PA15": "M8",
           "PE0": "UART8_RX", "PE1": "UART8_TX", "PE7": "ESC_TLM", "PE9": "M1", "PE11": "M2", "PE13": "M3", "PE14": "M4",
           "PE10": "MAG_INT", "PE12": "BARO_INT", "PH0": "HSE_IN", "PH1": "HSE_OUT",
           # CC2500 SPI receiver on SPI4 (AF5: PE2 SCK, PE5 MISO, PE6 MOSI; PE4 CS as GPIO), GDO0 -> PE3 (EXTI), GDO2 -> PE15
           "PE2": "RF_SCK", "PE5": "RF_MISO", "PE6": "RF_MOSI", "PE4": "RF_CS", "PE3": "RF_GDO0", "PE15": "RF_GDO2",
           "VDD": "+3V3", "VBAT": "+3V3", "VSS": G, "VSSA": G, "VDDA": "VDDA", "VREF+": "VDDA", "VCAP1": "VCORE", "VCAP2": "VCORE",
           "NRST": "NRST", "BOOT0": "BOOT0"}
    part("U1", "STM32H743VIT6", "STM32H743VIT6", "Package_QFP:LQFP-100_14x14mm_P0.5mm", "STM32H743VIT6TR", {"@names": mcu}, "mcu")   # TR = same die on tape and reel (LCSC C5271084)
    for _ in range(5): cap("+3V3", G, *C100N, "mcu")
    cap("+3V3", G, *C10U_6, "mcu")
    cap("VCORE", G, *C2U2, "mcu"); cap("VCORE", G, *C2U2, "mcu")
    res("+3V3", "VDDA", "Ferrite 120R@100MHz", "R0402", "BLM15PX121SN1D", "mcu")
    cap("VDDA", G, *C100N, "mcu"); cap("VDDA", G, *C1U, "mcu")
    cap("NRST", G, *C100N, "mcu"); res("+3V3", "NRST", "10 k", "R0402", "RC0402FR-0710KL", "mcu")
    res("BOOT0", G, "10 k", "R0402", "RC0402FR-0710KL", "mcu")
    part("SW1", "SW_Push", "BOOT", "Button_Switch_SMD:SW_SPST_PTS810", "PTS810SJM250SMTRLFS", {"1": "BOOT0", "2": "+3V3"}, "mcu")
    part("Y1", "Crystal_GND24", "8 MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "X32258MOB4SI",
         {"1": "HSE_IN", "2": G, "3": "HSE_OUT", "4": G}, "mcu")
    cap("HSE_IN", G, "15 pF", "C0402", "GRM1555C1H150JA01D", "mcu"); cap("HSE_OUT", G, "15 pF", "C0402", "GRM1555C1H150JA01D", "mcu")   # Y1 CL 12 pF: 2 x (12 - ~4.5 stray)
    part("D3", "LED", "Green", "LED_SMD:LED_0603_1608Metric", "150060GS75000", {"1": G, "2": "LED_PWR_A"}, "mcu")
    res("+3V3", "LED_PWR_A", "1 k", "R0402", "RC0402FR-071KL", "mcu")
    part("D4", "LED", "Amber", "LED_SMD:LED_0603_1608Metric", "150060AS75000", {"1": G, "2": "LED_STAT_A"}, "mcu")
    res("STATUS", "LED_STAT_A", "1 k", "R0402", "RC0402FR-071KL", "mcu")
    # ---- USB-C
    part("J1", "USB4105-GF-A", "USB4105-GF-A", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "USB4105-GF-A",
         {"A1": G, "A12": G, "B1": G, "B12": G, "SH": G, "A4": "USB_VBUS", "A9": "USB_VBUS", "B4": "USB_VBUS", "B9": "USB_VBUS",
          "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DM", "B7": "USB_DM", "A8": None, "B8": None}, "usb")
    res("CC1", G, "5.1 k 1%", "R0402", "RC0402FR-075K1L", "usb"); res("CC2", G, "5.1 k 1%", "R0402", "RC0402FR-075K1L", "usb")
    part("U2", "USBLC6-2SC6", "USBLC6-2SC6", "Package_TO_SOT_SMD:SOT-23-6", "USBLC6-2SC6",
         {"1": "USB_DP", "6": "USB_DP", "3": "USB_DM", "4": "USB_DM", "2": G, "5": "USB_VBUS"}, "usb")
    res("USB_VBUS", "USB_VBUS_SENSE", "3.3 k 1%", "R0402", "RC0402FR-073K3L", "usb"); res("USB_VBUS_SENSE", G, "5.6 k 1%", "R0402", "RC0402FR-075K6L", "usb")
    # PA9 (FT_u): Betaflight enables its 30-50 k pull-down. 3.3k/5.6k keeps VBUS 4.4 V >= 2.59 V (VIH 2.31 V) and an unpowered MCU at 5.5 V <= 3.46 V
    # ---- debug: Tag-Connect SWD + debug UART pads
    part("J4", "Conn_01x06", "SWD (TC2030-NL)", "Connector:Tag-Connect_TC2030-IDC-NL_2x03_P1.27mm_Vertical", "",
         {"1": "+3V3", "2": "SWDIO", "3": "NRST", "4": "SWCLK", "5": G, "6": "SWO"}, "debug")
    part("J5", "Conn_01x03", "DEBUG UART", "FC01C_Pads:SolderPads_1x03_P1.5mm_1.0x1.8mm", "", {"1": G, "2": "UART2_TX", "3": "UART2_RX"}, "debug")
    # ---- IMU on SPI2
    part("U7", "ICM-42688-P", "ICM-42688-P", "Package_LGA:LGA-14_3x2.5mm_P0.5mm_LayoutBorder3x4y", "ICM-42688-P",
         {"1": "IMU_MISO", "4": "IMU_INT", "5": "+3V3", "6": G, "7": G, "8": "+3V3", "9": G, "12": "IMU_CS", "13": "IMU_SCK", "14": "IMU_MOSI",
          "2": None, "3": None, "10": None, "11": None}, "sensors")
    cap("+3V3", G, *C100N, "sensors"); cap("+3V3", G, *C2U2, "sensors"); cap("+3V3", G, *C10N, "sensors")
    res("+3V3", "IMU_CS", "10 k", "R0402", "RC0402FR-0710KL", "sensors")
    # ---- magnetometer, barometer, temperature on I2C1
    part("U8", "MMC5983MA", "MMC5983MA", "FC01_Parts:MMC5983MA_LGA16", "MMC5983MA",
         {"1": "I2C1_SCL", "2": "+3V3", "4": "+3V3", "9": G, "10": "MAG_CAP", "11": G, "13": "+3V3", "16": "I2C1_SDA", "15": "MAG_INT",
          "3": None, "5": None, "6": None, "7": None, "8": None, "12": None, "14": None}, "sensors", variant="MAG")   # CR-WP04-03 r2: MAG build only
    # review 2026-12-03: CAP needs >= 10 uF *effective* -> 22 uF 0805 (about 11 uF after DC bias); 1 uF local VDD bypass added
    # CR-WP04-03 r2: the MAG_CAP capacitor (C33) is MAG build only; the +3V3 1 uF and 2 x 100 nF stay fitted in both builds.
    cap("MAG_CAP", G, *C22U_10, "sensors", variant="MAG"); cap("+3V3", G, *C1U, "sensors"); cap("+3V3", G, *C100N, "sensors"); cap("+3V3", G, *C100N, "sensors")
    # U9 BMP390 (D-14). Same LGA-10 land/pinout as BMP388 (Bosch DS001/DS002). Chip ID 0x60: firmware per CR-WP04-05_r2.
    # JLC stock 0 on 2026-12-08: Global Sourcing/consignment (D-10). (CR-WP04-01 r2; LCSC C5124834)
    part("U9", "BMP390", "BMP390", "FC01_Parts:BMP390_LGA-10_2x2mm", "BMP390",
         {"1": "+3V3", "2": "I2C1_SCL", "3": G, "4": "I2C1_SDA", "5": G, "6": "BARO_CSB", "7": "BARO_INT", "8": G, "9": G, "10": "+3V3"}, "sensors")
    res("+3V3", "BARO_CSB", "10 k", "R0402", "RC0402FR-0710KL", "sensors"); cap("+3V3", G, *C100N, "sensors"); cap("+3V3", G, *C100N, "sensors")
    part("U4", "TMP117", "TMP117AIDRVR", "FC01_Parts:TMP117_DRV_NoExposedPadPaste", "TMP117AIDRVR",
         {"1": "I2C1_SCL", "2": G, "3": None, "4": G, "5": "+3V3", "6": "I2C1_SDA", "7": G}, "sensors")
    cap("+3V3", G, *C100N, "sensors")
    res("+3V3", "I2C1_SCL", "4.7 k", "R0402", "RC0402FR-074K7L", "sensors"); res("+3V3", "I2C1_SDA", "4.7 k", "R0402", "RC0402FR-074K7L", "sensors")
    # ---- logging: flash + microSD
    part("U6", "W25Q128JVSIQ", "W25Q128JVSIQ", "Package_SO:SOIC-8_5.3x5.3mm_P1.27mm", "W25Q128JVSIQ",
         {"1": "FLASH_CS", "2": "FLASH_MISO", "3": "+3V3", "4": G, "5": "FLASH_MOSI", "6": "FLASH_SCK", "7": "+3V3", "8": "+3V3"}, "logging")
    cap("+3V3", G, *C100N, "logging"); res("+3V3", "FLASH_CS", "10 k", "R0402", "RC0402FR-0710KL", "logging")
    part("J6", "Micro_SD_Card_Det_Hirose_DM3AT", "microSD", "Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5", "DM3AT-SF-PEJM5",
         {"1": "SD_D2", "2": "SD_D3", "3": "SD_CMD", "4": "+3V3", "5": "SD_CLK_CARD", "6": G, "7": "SD_D0", "8": "SD_D1", "9": G, "10": "SD_DETECT", "SH": G}, "logging")
    res("SD_CLK", "SD_CLK_CARD", "22 R", "R0402", "RC0402FR-0722RL", "logging")   # source-series damping on SD clock (tune at bring-up)
    for n in ("SD_CMD", "SD_D0", "SD_D1", "SD_D2", "SD_D3", "SD_DETECT"): res("+3V3", n, "47 k", "R0402", "RC0402FR-0747KL", "logging")
    cap("+3V3", G, *C100N, "logging"); cap("+3V3", G, *C10U_6, "logging")
    # ---- peripheral connectors (JST-SH)
    part("J7", "Conn_01x04_MountingPin", "RC RX (JST-SH 4)", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "SM04B-SRSS-TB",
         {"1": "+5V_PORTS", "2": G, "3": "RC_RX", "4": "RC_TX", "MP": G}, "ports")
    part("J8", "Conn_01x06_MountingPin", "GPS (JST-SH 6)", "Connector_JST:JST_SH_SM06B-SRSS-TB_1x06-1MP_P1.00mm_Horizontal", "SM06B-SRSS-TB",
         {"1": "+5V_PORTS", "2": G, "3": "GPS_RX", "4": "GPS_TX", "5": "I2C2_SCL", "6": "I2C2_SDA", "MP": G}, "ports")
    res("+3V3", "I2C2_SCL", "2.2 k", "R0402", "RC0402FR-072K2L", "ports"); res("+3V3", "I2C2_SDA", "2.2 k", "R0402", "RC0402FR-072K2L", "ports")
    part("J9", "Conn_01x04_MountingPin", "UART8 (JST-SH 4)", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "SM04B-SRSS-TB",
         {"1": "+5V_PORTS", "2": G, "3": "UART8_RX", "4": "UART8_TX", "MP": G}, "ports")
    # ---- outputs: M1-M4 pads (also on the ESC connector), M5-M8 servo pads (SIG, SERVO_V, GND)
    part("J10", "Conn_01x05", "M1-M4", "FC01C_Pads:SolderPads_1x05_P1.5mm_1.0x1.8mm", "", {"1": "M1", "2": "M2", "3": "M3", "4": "M4", "5": G}, "outputs")
    for i, n in enumerate(("M5", "M6", "M7", "M8")):
        part(f"J{11 + i}", "Conn_01x03", "OUT 8 / TAIL" if n == "M8" else f"OUT {n[1]}", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "TSW-103-07-L-S", {"1": n, "2": "SERVO_V", "3": G}, "outputs")
        # PA15 (M8) is JTDI with a pull-up at reset (ST RM0433, GPIO functional description).
        # ST DS12110 Rev 11, Table 50: RPU = 30/40/50 k min/typ/max. R34 max = 4.7 k x 1.01 x 1.007
        # (Yageo RC_L, +/-200 ppm/C over 35 C). Worst case: 3.6 V x 4.780/(30+4.780) = 0.495 V < 0.8 V
        # (modeled ESC low). At 3.3 V, 3.3/4.7 k = 0.702 mA, plus 0.070 mA into the
        # modeled 47 k ESC input. Both loads together are below the 8 mA GPIO test in Table 51. M5-M7 use 100 k.
        res(n, G, *(("4.7 k", "R0402", "RC0402FR-074K7L") if n == "M8" else ("100 k", "R0402", "RC0402FR-07100KL")), "outputs")
    # ---- buzzer (low-side N-FET, flyback diode)
    part("J15", "Conn_01x02", "BUZZER", "FC01C_Pads:SolderPads_1x02_P1.5mm_1.0x1.8mm", "", {"1": "+5V", "2": "BUZZ_N"}, "outputs")
    part("Q2", "Q_NMOS_GSD", "AO3400A", "Package_TO_SOT_SMD:SOT-23", "AO3400A",   # RDS(on) rated at VGS 2.5 V (3.3 V drive)
         {"1": "BUZZ_G", "2": G, "3": "BUZZ_N"}, "outputs")
    res("BUZZER", "BUZZ_G", "100 R", "R0402", "RC0402FR-07100RL", "outputs"); res("BUZZ_G", G, "100 k", "R0402", "RC0402FR-07100KL", "outputs")
    part("D5", "D_Schottky", "B5819WS", "Diode_SMD:D_SOD-323", "B5819WS", {"1": "+5V", "2": "BUZZ_N"}, "outputs")
    # ---- on-board 2.4 GHz RC receiver: TI CC2500 (Betaflight "SPI RX": FrSky D8/D16, SFHSS, Redpine)
    # Circuit and values exactly per CC2500 datasheet SWRS040C Figure 3 + Table 15 (CC2500EM reference). No PA/LNA in this pass.
    part("U11", "CC2500", "CC2500RGPR", "Package_DFN_QFN:Texas_RGP0020H_VQFN-20-1EP_4x4mm_P0.5mm_EP2.4x2.4mm", "CC2500RGPR",
         {"1": "RF_SCK", "2": "RF_MISO", "3": "RF_GDO2", "4": "RF_3V3", "5": "RF_DCOUPL", "6": "RF_GDO0", "7": "RF_CS", "8": "RF_XQ1",
          "9": "RF_3V3", "10": "RF_XQ2", "11": "RF_3V3", "12": "RF_P", "13": "RF_N", "14": "RF_3V3", "15": "RF_3V3", "16": G,
          "17": "RF_RBIAS", "18": "RF_3V3", "19": G, "20": "RF_MOSI", "21": G}, "radio")
    res("+3V3", "RF_3V3", "Ferrite 120R@100MHz", "R0402", "BLM15PX121SN1D", "radio")          # keep switcher noise off the radio
    cap("RF_3V3", G, *C1U, "radio")
    for _ in range(4): cap("RF_3V3", G, *C100N, "radio")                                         # pins 4 (DVDD), 9/11, 14/15 (AVDD), 18 (DGUARD)
    cap("RF_DCOUPL", G, "100 nF", "C0402", "GRM155R61A104KA01D", "radio")                     # C51 (1.8 V core regulator)
    res("RF_RBIAS", G, "56 k 1%", "R0402", "RC0402FR-0756KL", "radio")                        # R171
    res("+3V3", "RF_CS", "10 k", "R0402", "RC0402FR-0710KL", "radio")                         # radio deselected while the MCU boots
    part("Y2", "Crystal_GND24", "26 MHz", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "X322526MQB4SI",   # YXC 26 MHz 3225, CL 16 pF, +-10 ppm (LCSC C70573; same pinout as Y1): matches 27 pF C81/C101 (SWRS040C Table 32). Was Epson X1E0000210666, not at JLC
        
         {"1": "RF_XQ1", "2": G, "3": "RF_XQ2", "4": G}, "radio")
    cap("RF_XQ1", G, "27 pF", "C0402", "GRM1555C1H270JA01J", "radio"); cap("RF_XQ2", G, "27 pF", "C0402", "GRM1555C1H270JA01J", "radio")  # C81, C101
    # balun + LC filter (Figure 3): RF_P -C121- P1 (C122 to GND) -L121- J ; RF_N -C131- N1 (L131 to GND) -C132- J ; J (C123) -L122- ANT (C124)
    cap("RF_P", "RF_P1", "100 pF", "C0402", "GRM1555C1H101JA01D", "radio")                    # C121 DC block
    cap("RF_P1", G, "1.0 pF", "C0402", "GRM1555C1H1R0CA01D", "radio")                         # C122
    part("L3", "L", "1.2 nH", "Inductor_SMD:L_0402_1005Metric", "LQG15HS1N2S02D", {"1": "RF_P1", "2": "RF_J"}, "radio")    # L121
    cap("RF_N", "RF_N1", "100 pF", "C0402", "GRM1555C1H101JA01D", "radio")                    # C131 DC block
    part("L4", "L", "1.2 nH", "Inductor_SMD:L_0402_1005Metric", "LQG15HS1N2S02D", {"1": "RF_N1", "2": G}, "radio")        # L131
    cap("RF_N1", "RF_J", "1.0 pF", "C0402", "GRM1555C1H1R0CA01D", "radio")                    # C132
    cap("RF_J", G, "1.8 pF", "C0402", "GJM1555C1H1R8BB01D", "radio")                          # C123 (Murata high-Q, +-0.1 pF)
    part("L5", "L", "1.2 nH", "Inductor_SMD:L_0402_1005Metric", "LQG15HS1N2S02D", {"1": "RF_J", "2": "RF_ANT"}, "radio")  # L122
    cap("RF_ANT", G, "1.5 pF", "C0402", "GRM1555C1H1R5CA01D", "radio")                        # C124
    part("J16", "Conn_Coaxial", "ANT u.FL", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", "U.FL-R-SMT-1(10)",
         {"1": "RF_ANT", "2": G}, "radio")
    # ---- fabrication review 2026-12-05 (new parts last so existing C/R references keep their numbers)
    # 5 V peripheral ports (J7 RX, J8 GPS, J9 UART8) behind a current-limited switch: a shorted port cable can no longer pull down
    # +5V and brown out the 3.3 V domain. CR-WP02-01 r2 (D-03 a): TPS2553 constant-current, RILIM 56.2 k -> 417-526 mA
    # (SLVS841G Eq. 1-3); R_ILIM is R42 (appended at the end of design()). EN (active high) driven by U10 PG via PORT_EN (ENG-01 option B); /FAULT unused.
    part("U13", "TPS2553DBV", "TPS2553DBVR", "Package_TO_SOT_SMD:SOT-23-6", "TPS2553DBVR",
         {"1": "+5V", "2": G, "3": "PORT_EN", "4": None, "5": "BB_ILIM", "6": "+5V_PORTS"}, "ports")   # EN from U10 PG (ENG-01 option B)
    cap("+5V", G, *C100N, "ports")                     # C57: IN bypass at U13 (kept, CR-WP02-01 r2)
    cap("+5V_PORTS", G, "22 uF 25 V", "C0805", "GRM21BR61E226ME44L", "ports")   # C58: port bulk (kept, CR-WP02-01 r2), inside the switch's current limit at turn-on
    # Raw-battery TVS ahead of Q1: also covers J2 pin 1, which bypasses Q1. Bidirectional, so a reversed 2S pack (-8.4 V)
    # stays inside its 9 V stand-off.
    part("D10", "D_TVS", "SMF9.0CA", "Diode_SMD:D_SOD-123F", "SMF9.0CA", {"1": "VBAT_IN", "2": G}, "power")
    # Governor RPM / frequency input on PA1 (TIM5_CH2, AF2; Rotorflight FREQ 1, ArduPilot RPM GPIO). Pad -> TVS at the pad ->
    # series R -> Zener clamp + filter C at U1.23. PA1 internal pull-up serves open-collector sensors. Values from the Codex
    # H/I SPICE debate (review/codex-H.md, codex-I.md): 8.4 V on the pad (powered or not) and the 4 kV pad ESD model; limits in FAB-NOTES.
    part("J18", "Conn_01x02", "RPM: SIG GND", "FC01C_Pads:SolderPads_1x02_P1.5mm_1.0x1.8mm", "", {"1": "RPM_IN", "2": G}, "rpm")
    part("D11", "D_Zener", "SD09-7", "Diode_SMD:D_SOD-323", "SD09-7", {"1": "RPM_IN", "2": G}, "rpm")   # Fix A (D-18, F-D11-1): SD09-7 is unidirectional, pin 1 cathode on RPM_IN; KiCad Device has no unidirectional TVS symbol
    res("RPM_IN", "RPM", "10 k", "R0402", "RC0402FR-0710KL", "rpm")
    # D12 3.0 V +/-2 % low-current Zener: B3V3/B3V6 clamp an 8.4 V pad fault above PA1's 4.0 V limit with the FC off (Codex I sweep).
    part("D12", "D_Zener", "BZX38450-B3V0", "Diode_SMD:D_SOD-323", "BZX38450-B3V0X", {"1": "RPM", "2": G}, "rpm")
    cap("RPM", G, "220 pF", "C0402", "GRM1555C1H221JA01D", "rpm")   # 220 pF: ESD margin (Codex H/I); open-drain needs >= 40 us high
    # ---- Rev D corrective action, wave 2 (WP05). New parts last so existing C/R references keep their numbers.
    # CR-WP02-01 r2 (U10 TPS630701): third VIN 22 uF/25 V (CR name C_IN3), 10 nF HF cap closest to VIN pins 12/13 (C_INHF,
    # SLVSC58B section 11.1: <= 0603 ceramic directly at VIN), fourth +5V 22 uF/25 V (C_OUT4, RHPZ margin, SLVSC58B section 9.2.2.2),
    # EN series 10 k from VBAT (R_EN, SLVSC58B section 11.1). Part data: CR-WP04-08 r3.
    cap("VBAT", G, "22 uF 25 V", "C0805", "GRM21BR61E226ME44L", "5v")    # C60 = C_IN3 (Murata C86816)
    cap("VBAT", G, *C10N, "5v")                                          # C61 = C_INHF 10 nF 50 V 0402 (Murata C77019), place closest to U10.12/13
    cap("+5V", G, "22 uF 25 V", "C0805", "GRM21BR61E226ME44L", "5v")     # C62 = C_OUT4 (Murata C86816)
    res("VBAT", "BB_EN", "10 k 1%", "R0402", "RC0402FR-0710KL", "5v")     # R41 = R_EN (Yageo C60490)
    # CR-WP02-01 r2 + CR-WP04-08 r3: U13 current-limit resistor (CR name R_ILIM) 56.2 k 1 %, BB_ILIM -> GND, placed at U13.5.
    # MPN per CR-WP04-08 r3 / APPROVED_PARTS A3-04: Yageo AC0402FR-0756K2L C227142 (WP02's RC0402FR-0756K2L C183355: 5 in stock).
    res("BB_ILIM", G, "56.2 k 1%", "R0402", "AC0402FR-0756K2L", "ports")  # R42 = R_ILIM
    # CR-WP03-06 (D-04 amended 2026-12-09/2026-12-10, D-10 2026-12-10 / DR-D-10 option A): SERVO_V MLCC bank at J17 replaces the
    # staged polymer C_SB (CR-WP03-01 r2 section 1, superseded). Two fitted 22 uF 25 V X5R 1206 (Samsung CL31A226KAHNNNE, LCSC C12891),
    # pin 1 SERVO_V, pin 2 GND, fitted in every build variant. WP06 places C63 at spot A and C64 at spot B, each <= 5 mm from J17
    # (nearest same-net pad centre to J17 pad centre, DR-D-04 option A). This bank does not by itself cover servo braking: the
    # installer-fitted 1000 uF across J17 stays mandatory per D-04 (INSTALL-HELI), and the ENG-04 servo-rail simulations are re-run
    # on the as-integrated bank (CR-WP03-03 r3, WP08). C15/C16 and D6 (SMF9.0CA, CR-WP03-01 r2 section 2) are unchanged.
    cap("SERVO_V", G, *C22U_16, "outputs")   # C63 = J17 MLCC spot A (CR-WP03-06)
    cap("SERVO_V", G, *C22U_16, "outputs")   # C64 = J17 MLCC spot B (CR-WP03-06)
    # ENG-01 option B (2026-12-12, owner delegated the choice to WP00 per small-UAV practice: peripheral rails stay off until
    # the main regulator reports power good). U13 EN (active high, VIH 1.1 V / VIL 0.66 V, max 6.5 V, TI SLVS841G) was tied to
    # +5V; it now follows U10 PG (open drain, held low until VOUT is regulated, VOL <= 0.4 V at 1 mA, leakage 0.2 uA, pull-up to
    # any voltage up to the VOUT rating, TI SLVSC58B 8.4.3). 100 k to +5V: 50 uA when PG is low.
    res("+5V", "PORT_EN", "100 k", "R0402", "RC0402FR-07100KL", "ports")   # R_PG pull-up
    # ---- test points
    for i, n in enumerate(("GND", "VBAT", "+5V", "+3V3")):
        part(f"TP{i + 1}", "TestPoint", n, "TestPoint:TestPoint_Pad_D1.0mm", "", {"1": n}, "test")
    # ---- power flags (ERC: nets fed only by passive/power_in pins)
    for i, n in enumerate(("GND", "VBAT", "+3V3", "VDDA", "SERVO_V", "RF_3V3", "REG3V3_IN", "MAG_CAP")):   # VCORE is driven by the MCU VCAP pins; MAG_CAP: U8.10 CAP is power_in, internally shorted to VDD (Fix A, F-U8-2)
        part(f"#FLG0{i + 1}", "PWR_FLAG", "PWR_FLAG", "", "", {"1": n}, "flags")

# ----------------------------------------------------------------------------------------------- schematic writer
def resolve_pins(p, pins):
    """returns number -> net (None = no-connect) for every pin of the symbol"""
    out = {}
    if "@names" in p["pins"]:
        names = p["pins"]["@names"]
        for num, (nm, *_rest) in pins.items():
            out[num] = names.get(nm)   # unmapped MCU pins -> no-connect
    else:
        for num in pins:
            if num not in p["pins"]: raise SystemExit(f"{p['ref']}: pin {num} ({pins[num][0]}) not assigned")
            out[num] = p["pins"][num]
        extra = set(p["pins"]) - set(pins)
        if extra: raise SystemExit(f"{p['ref']}: pins {extra} not in symbol {p['sym']}")
    return out

def fmt(v): return ("%.3f" % v).rstrip("0").rstrip(".")
def schematic(libsyms):
    pins_of = {k: sym_pins(v) for k, v in libsyms.items()}
    items = []; x_cursor = 30.0; y_cursor = 40.0; row_h = 0.0; W = 800.0
    order = ["power", "5v", "3v3", "outputs", "mcu", "usb", "debug", "rpm", "sensors", "logging", "ports", "radio", "test", "flags"]
    nets_used = {}
    for grp in order:
        for p in [q for q in PARTS if q["group"] == grp]:
            pins = pins_of[p["sym"]]; conn = resolve_pins(p, pins); p["conn"] = conn; p["pinname"] = {n: v[0] for n, v in pins.items()}
            xs = [v[1] for v in pins.values()] + [0]; ys = [-v[2] for v in pins.values()] + [0]
            lab = max([len(n or "") for n in conn.values()] + [4]) * 1.0 + 6
            w = (max(xs) - min(xs)) + 2 * lab + 10; h = (max(ys) - min(ys)) + 14
            if x_cursor + w > W: x_cursor = 30.0; y_cursor += row_h + 8; row_h = 0
            sx = round((x_cursor + lab - min(xs) + 3) / 2.54) * 2.54; sy = round((y_cursor - min(ys) + 6) / 2.54) * 2.54
            x_cursor += w; row_h = max(row_h, h)
            p["at"] = (sx, sy)
            items.append(instance(p, libsyms[p["sym"]], sx, sy, min(ys)))
            for num, net in conn.items():
                name, px, py, ang, ptype = pins[num]
                ax, ay = sx + px, sy - py
                dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[int(ang) % 360]
                if p["sym"] == "PWR_FLAG":
                    lx, ly = ax, ay + 2.54
                    items.append(f'(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(lx)} {fmt(ly)})) (stroke (width 0) (type default)) (uuid {U(p["ref"], num, "w")}))')
                    items.append(label(net, lx, ly, 270, U(p["ref"], num, "l")))
                    continue
                if net is None:
                    items.append(f'(no_connect (at {fmt(ax)} {fmt(ay)}) (uuid {U(p["ref"], num, "nc")}))'); continue
                nets_used.setdefault(net, []).append((p["ref"], num))
                lx, ly = ax + dx * 2.54, ay + dy * 2.54
                items.append(f'(wire (pts (xy {fmt(ax)} {fmt(ay)}) (xy {fmt(lx)} {fmt(ly)})) (stroke (width 0) (type default)) (uuid {U(p["ref"], num, "w")}))')
                items.append(label(net, lx, ly, {(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)], U(p["ref"], num, "l")))
    single = {n: v for n, v in nets_used.items() if len(v) < 2}
    if single: raise SystemExit(f"nets with a single connection: {single}")
    lib = "\n".join(rename_symbol(v, k, "FC01C:" + k).replace('(symbol "FC01C:%s_' % k, '(symbol "%s_' % k) for k, v in libsyms.items())
    # D-01 (owner 2026-12-07): the corrected revision is Rev D (branch rev-d); title block / board marking "FC-01 D YYYY-MM".
    head = (f'(kicad_sch (version 20250114) (generator "fc01c_gen") (generator_version "10.0") (uuid {ROOT}) (paper "A1")\n'
            f'(title_block (title "GAGANBOT FC-01 Rev D flight controller (1S-2S heli/multirotor)") (rev "D") (date "2026-12-08") '
            f'(comment 1 "Generated by rev-c/tools/gen_revc.py - edit the generator, not this file") (comment 2 "See rev-c/SPEC.md") '
            f'(comment 3 "Board marking (D-01): FC-01 D 2026-12") (comment 4 "Default build STD: U8, C33 not fitted (D-10, CR-WP04-03 r2)"))\n')
    body = head + "(lib_symbols\n" + lib + "\n)\n" + "\n".join(items) + '\n(sheet_instances (path "/" (page "1")))\n(embedded_fonts no)\n)\n'
    open(os.path.join(KDIR, PROJECT + ".kicad_sch"), "w", encoding="utf-8", newline="\n").write(body)
    return nets_used

def label(net, x, y, ang, uid):
    just = {0: "left", 180: "right", 90: "left", 270: "right"}[ang]
    return f'(global_label "{net}" (shape passive) (at {fmt(x)} {fmt(y)} {ang}) (effects (font (size 1 1)) (justify {just})) (uuid {uid}))'

def instance(p, symtext, sx, sy, ymin):
    ref = p["ref"]; pins = sym_pins(symtext)
    hide = "(hide yes)" if p["sym"] == "PWR_FLAG" else ""
    props = [("Reference", ref, sx, sy - 3.0 + ymin - 0.0, ""), ("Value", p["value"], sx, sy - 1.5 + ymin, ""),
             ("Footprint", p["fp"], sx, sy, "(hide yes)"), ("Datasheet", "", sx, sy, "(hide yes)"), ("MPN", p["mpn"], sx, sy, "(hide yes)"),
             ("Manufacturer", p["mfr"], sx, sy, "(hide yes)")]
    if p.get("variant"): props.append(("Variant", p["variant"] + " build only", sx, sy - 4.5 + ymin, ""))
    ps = " ".join(f'(property "{k}" "{v}" (at {fmt(x)} {fmt(min(y, sy - 2))} 0) (effects (font (size 1.27 1.27)) {h if k != "Reference" or not hide else hide}))'
                  for k, v, x, y, h in props)
    inbom = "no" if ref.startswith("#") or not p["mpn"] or p.get("dnp") else "yes"
    dnp = "yes" if p.get("dnp") else "no"
    onboard = "no" if ref.startswith("#") else "yes"
    pinl = " ".join(f'(pin "{n}" (uuid {U(ref, n, "pin")}))' for n in pins)
    return (f'(symbol (lib_id "FC01C:{p["sym"]}") (at {fmt(sx)} {fmt(sy)} 0) (unit 1) (exclude_from_sim no) (in_bom {inbom}) (on_board {onboard}) (dnp {dnp}) '
            f'(uuid {U(ref, "sym")}) {ps} {pinl} (instances (project "{PROJECT}" (path "/{ROOT}" (reference "{ref}") (unit 1)))))')

# ----------------------------------------------------------------------------------------------- project files
def project_files(fplibs):
    os.makedirs(KDIR, exist_ok=True)
    open(os.path.join(KDIR, "sym-lib-table"), "w", encoding="utf-8", newline="\n").write(
        '(sym_lib_table (version 7)\n  (lib (name "FC01C") (type "KiCad") (uri "${KIPRJMOD}/../libraries/FC01C.kicad_sym") (options "") (descr "FC-01 Rev C symbols (generated)"))\n)\n')
    rows = "\n".join(f'  (lib (name "{l}") (type "KiCad") (uri "${{KIPRJMOD}}/../libraries/{l}.pretty") (options "") (descr "FC-01 Rev C footprint snapshot"))' for l in fplibs)
    open(os.path.join(KDIR, "fp-lib-table"), "w", encoding="utf-8", newline="\n").write(f"(fp_lib_table (version 7)\n{rows}\n)\n")
    if os.path.exists(os.path.join(KDIR, PROJECT + ".kicad_pro")):
        return   # keep the project's net classes and rules set up during layout
    pro = json.load(open(os.path.join(REPO, "rev-b-candidate", "kicad", "FC01-RevA.kicad_pro"), encoding="utf-8"))
    pro.setdefault("meta", {})["filename"] = PROJECT + ".kicad_pro"
    pro["sheets"] = [[ROOT, "Root"]]
    if "schematic" in pro: pro["schematic"].pop("page_layout_descr_file", None)
    json.dump(pro, open(os.path.join(KDIR, PROJECT + ".kicad_pro"), "w", encoding="utf-8", newline="\n"), indent=2)

# ----------------------------------------------------------------------------------------------- starter PCB
def pcb():
    import pcbnew
    MM = pcbnew.FromMM
    path = os.path.join(KDIR, PROJECT + ".kicad_pcb")
    b = pcbnew.NewBoard(path)
    b.SetCopperLayerCount(6)
    def line(x0, y0, x1, y1):
        s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(pcbnew.VECTOR2I(MM(x0), MM(y0)))
        s.SetEnd(pcbnew.VECTOR2I(MM(x1), MM(y1))); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.05)); b.Add(s)
    for a, c in (((0, 0), (36, 0)), ((36, 0), (36, 36)), ((36, 36), (0, 36)), ((0, 36), (0, 0))): line(*a, *c)
    nets = {}
    def net(n):
        if n not in nets:
            ni = pcbnew.NETINFO_ITEM(b, n); b.Add(ni); nets[n] = ni
        return nets[n]
    for i, (x, y) in enumerate(((2.75, 2.75), (33.25, 2.75), (2.75, 33.25), (33.25, 33.25))):
        f = pcbnew.FootprintLoad(os.path.join(LIBDIR, "MountingHole.pretty"), "MountingHole_3.2mm_M3")
        f.SetFPIDAsString("MountingHole:MountingHole_3.2mm_M3"); f.SetReference(f"H{i + 1}"); f.SetValue("M3 30.5 mm")
        f.SetBoardOnly(True); f.SetExcludedFromBOM(True); f.SetExcludedFromPosFiles(True)
        f.Reference().SetVisible(False); f.SetPosition(pcbnew.VECTOR2I(MM(x), MM(y))); b.Add(f)
    # parts placed by group in columns to the right of the outline (placement is done interactively)
    col_x = {"power": 55, "5v": 72, "3v3": 87, "outputs": 102, "mcu": 122, "usb": 147, "debug": 157, "rpm": 162, "sensors": 172, "logging": 192, "ports": 212, "radio": 227, "test": 242}
    cur_y = {}
    for p in PARTS:
        if p["ref"].startswith("#"): continue
        lib, name = p["fp"].split(":")
        f = pcbnew.FootprintLoad(os.path.join(LIBDIR, lib + ".pretty"), name)
        if f is None: raise SystemExit(f"footprint {p['fp']} not found")
        f.SetFPIDAsString(p["fp"]); f.SetReference(p["ref"]); f.SetValue(p["value"])
        f.SetField("MPN", p["mpn"]); f.SetExcludedFromBOM(not p["mpn"])
        f.SetPath(pcbnew.KIID_PATH(f"/{ROOT}/{U(p['ref'], 'sym')}"))
        bb = f.GetBoundingBox(False); hgt = pcbnew.ToMM(bb.GetHeight()) + 1.5
        y = cur_y.get(p["group"], 2.0); cur_y[p["group"]] = y + hgt
        f.SetPosition(pcbnew.VECTOR2I(MM(col_x[p["group"]]), MM(y + hgt / 2))); b.Add(f)
        for pad in f.Pads():
            n = pad.GetNumber()
            if n == "": continue
            nn = p["conn"].get(n, "MISSING")
            if nn == "MISSING": raise SystemExit(f"{p['ref']} pad {n} has no symbol pin")
            pad.SetNet(net(nn if nn is not None else f"unconnected-({p['ref']}-{p['pinname'][n]}-Pad{n})"))   # KiCad no-connect net name
    b.Save(path)
    shutil.copyfile(os.path.join(REPO, "rev-b-candidate", "kicad", "FC01-RevA.kicad_dru"), os.path.join(KDIR, PROJECT + ".kicad_dru"))  # LGA 0.15 mm rule (U7/U8)
    print("pcb:", path)

# ----------------------------------------------------------------------------------------------- main
if __name__ == "__main__":
    design()
    os.makedirs(LIBDIR, exist_ok=True); os.makedirs(KDIR, exist_ok=True)
    used = sorted({p["sym"] for p in PARTS})
    libsyms = {k: flat_symbol(k) for k in used}
    lib = "(kicad_symbol_lib (version 20241209) (generator \"fc01c_gen\")\n" + "\n".join(libsyms.values()) + "\n)\n"
    open(os.path.join(LIBDIR, "FC01C.kicad_sym"), "w", encoding="utf-8", newline="\n").write(lib)
    fplibs = build_footprints()
    project_files(fplibs)
    nets = schematic(libsyms)
    nparts = len([p for p in PARTS if not p["ref"].startswith("#")])
    print(f"schematic: {nparts} parts, {len(nets)} nets")
    json.dump({p["ref"]: {"value": p["value"], "fp": p["fp"], "mpn": p["mpn"], "manufacturer": p["mfr"], "variant": p["variant"], "dnp": p["dnp"], "pins": p["conn"]} for p in PARTS if not p["ref"].startswith("#")},
              open(os.path.join(REVC, "design.json"), "w", encoding="utf-8", newline="\n"), indent=1, sort_keys=True)
    if "--pcb" in sys.argv: pcb()
