"""Compare a reproduction run with the published (archived) simulation results.

  python -I -B rev-c/sim/compare_repro.py power <out_repro/power_fab/out_fab/results.json> <rev-c/review/power-sim-results.md>
  python -I -B rev-c/sim/compare_repro.py heli  <out_repro/<tag>/out_heli/checks_all.json> <rev-c/review/heli-sim/checks_all.json>

Prints a Markdown table of every published value next to the reproduced one, the difference, and a summary line.
Tolerance (WP08): |difference| <= max(0.5 % of the published value, 1 unit in the last published digit).
The published power table rounds to 3 decimals; the heli checks to 4 significant decimals (as written by heli_analyse.py).
WP08 / FIX-009, Claude fixer."""
import sys, re, json


def tol(pub_text):
    v = float(pub_text)
    dec = len(pub_text.split(".")[1]) if "." in pub_text else 0
    return max(abs(v) * 0.005, 10 ** -dec)


def power(new_json, pub_md):
    new = {r["scenario"]: r for r in json.load(open(new_json, encoding="utf-8"))}
    pub, sc = {}, None
    for line in open(pub_md, encoding="utf-8"):
        m = re.match(r"## (\S+)", line)
        if m: sc = m.group(1); pub[sc] = {}; continue
        m = re.match(r"\| (.+?) \| (-?[\d.]+) \| ([<>]) ([\d.]+) \| (\S+) \|$", line.strip())
        if m and sc: pub[sc]["check: " + m.group(1)] = (m.group(2), m.group(5).strip("*"))
        if line.startswith("Measured:") and sc:
            for k, v in re.findall(r"(\w+) = (-?[\d.]+|None)", line):
                pub[sc][k] = (v, "")
    rows = []
    for sc, items in pub.items():
        r = new.get(sc)
        for k, (pv, pres) in items.items():
            if r is None: rows.append((sc, k, pv, "MISSING", "", "MISSING")); continue
            if k.startswith("check: "):
                c = next((c for c in r["checks"] if c["why"] == k[7:]), None)
                nv = None if c is None else c["value"]; nres = "" if c is None else ("PASS" if c["ok"] else "FAIL")
            else:
                nv = r.get(k); nres = ""
            rows.append(row(sc, k, pv, nv, pres, nres))
    return rows


def heli(new_json, pub_json):
    new, pub = json.load(open(new_json, encoding="utf-8")), json.load(open(pub_json, encoding="utf-8"))
    rows = []
    for sc, checks in pub.items():
        nc = new.get(sc, [])
        for i, c in enumerate(checks):
            # match by item text; the VBAT ADC check text contains the divider ratio, so fall back to position
            m = next((x for x in nc if x["item"] == c["item"]), None)
            if m is None and i < len(nc) and nc[i]["item"].split("(")[0] == c["item"].split("(")[0]: m = nc[i]
            rows.append(row(sc, c["item"], repr(c["value"]), None if m is None else m["value"], c["result"], "" if m is None else m["result"]))
        extra = [x["item"] for x in nc if not any(x["item"] == c["item"] for c in checks)]
        for e in extra:
            if not any(r[1].split("(")[0] == e.split("(")[0] for r in rows if r[0] == sc):
                rows.append((sc, e, "", "NEW", "", "NEW"))
    return rows


def row(sc, k, pv, nv, pres, nres):
    if nv is None or pv in ("None", ""):
        st = "MATCH" if (nv is None and pv == "None") else "MISSING"
        return (sc, k, pv, str(nv), "", st if not (pres and nres and pres != nres) else "RESULT CHANGED")
    if isinstance(nv, str):
        return (sc, k, pv, nv, "", "MATCH" if nv == pv else "DIFF")
    d = nv - float(pv)
    st = "MATCH" if abs(d) <= tol(pv) else "DIFF"
    if pres and nres and pres != nres: st += " / RESULT CHANGED"
    return (sc, k, pv, f"{nv:.6g}", f"{d:+.4g}", st + (f" ({pres}->{nres})" if pres and nres and pres != nres else ""))


if __name__ == "__main__":
    kind, a, b = sys.argv[1:4]
    rows = power(a, b) if kind == "power" else heli(a, b)
    only_diff = "--diff" in sys.argv
    print("| Scenario | Quantity | Published | Reproduced | Δ | Status |\n|---|---|---|---|---|---|")
    for r in rows:
        if only_diff and r[5] == "MATCH": continue
        print("| " + " | ".join(str(x) for x in r) + " |")
    n = len(rows); ok = sum(r[5] == "MATCH" for r in rows)
    print(f"\n{ok}/{n} published values reproduced within tolerance; {n - ok} differ or are missing.")
