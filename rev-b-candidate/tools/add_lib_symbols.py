"""Copy schematic-cached symbols (lib_symbols "FC01:<name>") into libraries/FC01.kicad_sym as "<name>".
Used for R19, R20, C30, C31 which Rev B added to wireless.kicad_sch without library entries (ERC lib_symbol_issues)."""
import re, sys, os
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
sheet = args.pop(args.index("--sheet") + 1) if "--sheet" in args else "wireless.kicad_sch"
if "--sheet" in args: args.remove("--sheet")
sch = os.path.join(here, "..", "kicad", sheet)
lib = os.path.join(here, "..", "libraries", "FC01.kicad_sym")
names = args or ["R19", "R20", "C30", "C31"]

def block(txt, start):
    depth = 0; i = start; instr = False
    while True:
        c = txt[i]
        if instr:
            if c == "\\": i += 1
            elif c == '"': instr = False
        elif c == '"': instr = True
        elif c == "(": depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0: return txt[start:i + 1]
        i += 1

s = open(sch, encoding="utf-8").read()
L = open(lib, encoding="utf-8").read()
added = []
for n in names:
    if re.search(r'\(symbol "%s"' % re.escape(n), L):
        print(n, "already in library"); continue
    i = s.find('(symbol "FC01:%s"' % n)
    if i < 0: sys.exit(f"{n}: not cached in {sch}")
    b = block(s, i).replace('(symbol "FC01:%s"' % n, '(symbol "%s"' % n, 1)
    # re-indent to library level (one tab) for readability
    lines = b.split("\n"); base = re.match(r"\s*", s[s.rfind("\n", 0, i) + 1:i]).group(0)
    b = "\n".join("\t" + (l[len(base):] if l.startswith(base) else l.lstrip()) if k else "\t" + l for k, l in enumerate(lines))
    added.append(b)
if added:
    end = L.rstrip().rfind(")")
    L = L[:end].rstrip() + "\n" + "\n".join(added) + "\n)\n"
    open(lib, "w", encoding="utf-8", newline="\n").write(L)
print("added:", [n for n in names if f'(symbol "{n}"' in L])
