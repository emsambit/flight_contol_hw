"""Rev B design-review fixes, schematic side (text edits of the KiCad 10 sheets). Run once; refuses to run twice.
 1. L1 2.2 uH -> 3.9 uH XAL4020-392MEC  (AP63203 datasheet DS41326 Table 2: 3.3 V out -> L 3.9 uH, 10 uF in, 2 x 22 uF out, 100 nF BST)
 2. R1 0R -> ferrite BLM18PG121SN1D between VDD_3V3 and VDDA
 3. U1 PC5 disconnected from BMP_CSB (a low on CSB latches the BMP390 into SPI mode); R16 pull-up keeps CSB high
 4. U1 PC8 -> ESP_EN, PC7 -> ESP_BOOT (STM32 can reset the ESP32-C3 / enter its ROM bootloader; drive as open-drain)
    ESP_EN / ESP_BOOT become global labels on the wireless sheet so the root sheet can reach them
 5. D4 B5819WS Schottky: USB_VBUS (anode) -> VIN_5V (cathode), so USB alone powers the board for bring-up/config"""
import os, re, uuid, sys
HERE = os.path.dirname(os.path.abspath(__file__)); KD = os.path.join(HERE, "..", "kicad"); LIB = os.path.join(HERE, "..", "libraries", "FC01.kicad_sym")
U = lambda: str(uuid.uuid4())
def rd(n): return open(os.path.join(KD, n), encoding="utf-8", newline="").read()
def wr(n, s): open(os.path.join(KD, n), "w", encoding="utf-8", newline="").write(s)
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
def once(s, old, new, what):
    if s.count(old) != 1: sys.exit(f"{what}: expected exactly one match, found {s.count(old)}")
    return s.replace(old, new)

root, power, wl = rd("FC01-RevA.kicad_sch"), rd("power.kicad_sch"), rd("wireless.kicad_sch")
if '"FC01:D4"' in root: sys.exit("already applied")
nl = "\r\n" if "\r\n" in root else "\n"

# 1. L1 value + MPN (power sheet instance)
blk = block(power, power.index('(symbol (lib_id "FC01:L1")'))
nb = once(blk, '"Value" "2.2 uH"', '"Value" "3.9 uH"', "L1 value")
nb = re.sub(r'\(property "MPN" "[^"]*"', '(property "MPN" "XAL4020-392MEC"', nb, count=1)
power = power.replace(blk, nb)

# 2. R1 ferrite
blk = block(root, root.index('(symbol (lib_id "FC01:R1")'))
nb = once(blk, '"Value" "0R"', '"Value" "Ferrite 120R@100MHz"', "R1 value")
nb = re.sub(r'\(property "MPN" "[^"]*"', '(property "MPN" "BLM18PG121SN1D"', nb, count=1)
root = root.replace(blk, nb)

# 3. PC5: drop stub wire + BMP_CSB label at the pin, mark no-connect
w = re.search(r'\(wire \(pts \(xy 45\.72 73\.66\) \(xy 35\.56 73\.66\)\)[^\r\n]*', root).group(0)   # no trailing CR (CRLF files)
lab = re.search(r'[ \t]*\(global_label "BMP_CSB" \(shape passive\) \(at 35\.56 73\.66 0\)[^\r\n]*', root).group(0)
root = root.replace(lab, "", 1).replace(w, f'(no_connect (at 45.72 73.66) (uuid {U()}))', 1)

# 4. PA8 / PA10 -> global labels ESP_EN / ESP_BOOT (pins end at x = 81.28; draw right, like the other right-side pins)
for y, net in ((101.6, "ESP_EN"), (99.06, "ESP_BOOT")):   # PC8 / PC7 (PA8/PA10 pads are boxed in by a via and the USB pair)
    nc = re.search(r'\(no_connect \(at 81\.28 %s\) \(uuid [0-9a-f-]+\)\)' % re.escape(f"{y:g}"), root).group(0)
    root = root.replace(nc, f'(wire (pts (xy 81.28 {y:g}) (xy 91.44 {y:g})) (stroke (width 0) (type default)) (uuid {U()})){nl}'
                            f'    (global_label "{net}" (shape passive) (at 91.44 {y:g} 0) (effects (font (size .8 .8)) (justify left)) (uuid {U()}))', 1)
n = 0
def to_global(m):
    global n; n += 1
    return f'(global_label "{m.group(1)}" (shape passive) (at {m.group(2)}) (effects (font (size .8 .8)) (justify left)) (uuid {m.group(3)}))'
wl = re.sub(r'\(label "(ESP_EN|ESP_BOOT)" \(at ([\d. ]+)\) \(effects \(font \(size \.8 \.8\)\) \(justify left bottom\)\) \(uuid ([0-9a-f-]+)\)\)', to_global, wl)
if n != 7: sys.exit(f"expected 7 ESP_EN/ESP_BOOT labels on the wireless sheet, converted {n}")

# 5. D4 Schottky in the root sheet (free slot below C15), library symbol from D3
X, Y = 259.08, 226.06
for m in re.finditer(r'\(at ([\d.]+) ([\d.]+)', root):
    x, y = float(m.group(1)), float(m.group(2))
    if 238 <= x <= 262 and Y - 3 <= y <= Y + 8: sys.exit(f"D4 slot not free: item at {x},{y}")
L = open(LIB, encoding="utf-8").read()
d3 = block(L, L.index('(symbol "D3"'))
d4lib = d3.replace('(symbol "D3"', '(symbol "D4"', 1).replace('"D3_0_1"', '"D4_0_1"').replace('"D3_1_1"', '"D4_1_1"')
L = L.rstrip()[:-1].rstrip() + "\n\t" + d4lib + "\n)\n"
open(LIB, "w", encoding="utf-8", newline="\n").write(L)
cache = d4lib.replace('(symbol "D4"', '(symbol "FC01:D4"', 1)
ins = root.index("(lib_symbols") + len("(lib_symbols")
root = root[:ins] + " " + cache + root[ins:]
path = re.search(r'\(instances \(project "FC01-RevA" \(path "([^"]+)" \(reference "R1"\)', root).group(1)
sid = U()
inst = (f'(symbol (lib_id "FC01:D4") (at {X:g} {Y:g} 0) (unit 1) (exclude_from_sim no) (in_bom yes) (on_board yes) (dnp no) (uuid {sid}){nl}'
        f'    (property "Reference" "D4" (at {X - 5.08:g} {Y - 3.81:g} 0) (effects (font (size 1 1)) (justify left))) '
        f'(property "Value" "B5819WS" (at {X - 5.08:g} {Y - 1.27:g} 0) (effects (font (size 1 1)) (justify left))) '
        f'(property "Footprint" "Diode_SMD:D_SOD-323" (at {X:g} {Y:g} 0) (effects (font (size 1 1)) (hide yes))) '
        f'(property "Datasheet" "" (at {X:g} {Y:g} 0) (effects (font (size 1 1)) (hide yes))){nl}'
        f'    (property "MPN" "B5819WS" (at {X:g} {Y:g} 0) (effects (font (size 1 1)) (hide yes))) (pin "1" (uuid {U()})) (pin "2" (uuid {U()})){nl}'
        f'    (instances (project "FC01-RevA" (path "{path}" (reference "D4") (unit 1)))))')
px = X - 7.62
wires = (f'(wire (pts (xy {px:g} {Y + 2.54:g}) (xy {px - 10.16:g} {Y + 2.54:g})) (stroke (width 0) (type default)) (uuid {U()})){nl}'
         f'    (global_label "VIN_5V" (shape passive) (at {px - 10.16:g} {Y + 2.54:g} 180) (effects (font (size .8 .8)) (justify right)) (uuid {U()})){nl}'
         f'(wire (pts (xy {px:g} {Y + 5.08:g}) (xy {px - 10.16:g} {Y + 5.08:g})) (stroke (width 0) (type default)) (uuid {U()})){nl}'
         f'    (label "USB_VBUS" (at {px - 10.16:g} {Y + 5.08:g} 0) (effects (font (size .8 .8)) (justify right bottom)) (uuid {U()})){nl}'
         f'(text "D4: USB VBUS feeds VIN_5V (diode-OR with the bench input after D3). USB current bypasses the INA226 shunt." '
         f'(exclude_from_sim yes) (at {px - 10.16:g} {Y + 10.16:g} 0) (effects (font (size 1 1)) (justify left)) (uuid {U()}))')
anchor = root.index('(symbol (lib_id "FC01:R1")')
root = root[:anchor] + inst + nl + wires + nl + root[anchor:]
wr("FC01-RevA.kicad_sch", root); wr("power.kicad_sch", power); wr("wireless.kicad_sch", wl)
open(os.path.join(HERE, "d4_symbol.txt"), "w").write(f"{path}/{sid}\n")
print("schematic updated; D4 symbol path", f"{path}/{sid}")
