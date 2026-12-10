#!/usr/bin/env python3
"""Fail closed when the FC-01 generated design and routed PCB disagree.

Static check only: it does NOT replace KiCad ERC, PCB DRC, schematic parity,
or electrical/thermal/manufacturing review. Python 3.10+, stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def sexp_at(src: str, start: int) -> str:
    """Return one balanced KiCad S-expression, respecting quoted strings."""
    if src[start] != "(":
        raise ValueError(f"Expected '(' at offset {start}")
    depth, quoted, escaped = 0, False, False
    for index in range(start, len(src)):
        ch = src[index]
        if quoted:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                quoted = False
        elif ch == '"':
            quoted = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth == 0:
                return src[start:index + 1]
    raise ValueError(f"Unclosed expression at offset {start}")


def parse_board(text: str) -> dict:
    """Read footprint refs, library IDs, and named pad nets from native PCB."""
    footprints = {}
    for m in re.finditer(r"(?m)^\t\(footprint ", text):
        block = sexp_at(text, m.start() + 1)
        fp_match = re.match(r'\(footprint "([^"]+)"', block)
        ref_match = re.search(r'\(property "Reference" "([^"]+)"', block)
        if not fp_match or not ref_match:
            raise ValueError("Footprint has no library ID or reference")
        name, lib = ref_match.group(1), fp_match.group(1)
        if name in footprints:
            raise ValueError(f"Duplicate PCB reference: {name}")
        pads = {}
        for p in re.finditer(r"\(pad ", block):
            pad = sexp_at(block, p.start())
            pad_match = re.match(r'\(pad "([^"]*)"', pad)
            if pad_match is None or not pad_match.group(1):
                continue  # paste/mask-only pad without an electrical pin number
            pin = pad_match.group(1)
            # KiCad 10 format is (net "GND"); older files use (net 1 "GND").
            net_match = re.search(r'\(net (?:\d+ )?"([^"]*)"\)', pad)
            net = net_match.group(1) if net_match else None
            if net and net.startswith("unconnected-("):
                net = None  # KiCad generated NC placeholder, not a real net
            if pin in pads and pads[pin] != net:
                raise ValueError(f"Conflicting pad nets on {name}.{pin}")
            pads[pin] = net
        footprints[name] = {"footprint": lib, "pads": pads}
    if not footprints:
        raise ValueError("No KiCad footprints found; unsupported/empty PCB")
    return footprints


def audit(design: dict, board: dict) -> dict:
    findings = []
    for ref in sorted(design):
        expected = design[ref]
        actual = board.get(ref)
        if actual is None:
            findings.append({"kind": "missing_component", "ref": ref})
            continue
        if actual["footprint"] != expected["fp"]:
            findings.append({
                "kind": "wrong_footprint", "ref": ref,
                "design": expected["fp"], "pcb": actual["footprint"],
            })
        for pin, expected_net in sorted(expected["pins"].items()):
            if pin not in actual["pads"]:
                findings.append({"kind": "missing_pad", "ref": ref, "pin": pin})
            elif actual["pads"][pin] != expected_net:
                findings.append({
                    "kind": "wrong_net", "ref": ref, "pin": pin,
                    "design": expected_net, "pcb": actual["pads"][pin],
                })
        for pin in sorted(set(actual["pads"]) - set(expected["pins"])):
            findings.append({"kind": "unexpected_pad", "ref": ref, "pin": pin})

    for ref in sorted(set(board) - set(design)):
        # Mechanical holes are intentionally absent from electrical design.json.
        if ref.startswith("H") and board[ref]["footprint"].startswith("MountingHole:"):
            continue
        findings.append({"kind": "unexpected_component", "ref": ref})

    by_kind = {}
    for finding in findings:
        kind = finding["kind"]
        by_kind[kind] = by_kind.get(kind, 0) + 1
    return {
        "passed": not findings,
        "design_components": len(design),
        "pcb_footprints": len(board),
        "counts": by_kind,
        "findings": findings,
    }


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=root / "design.json")
    parser.add_argument("--pcb", type=Path, default=root / "kicad/FC01-RevC.kicad_pcb")
    parser.add_argument("--json", type=Path, help="Optional output report path")
    args = parser.parse_args()

    try:
        design = json.loads(args.design.read_text(encoding="utf-8"))
        pcb = parse_board(args.pcb.read_text(encoding="utf-8"))
        report = audit(design, pcb)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"RELEASE GATE ERROR: {exc}", file=sys.stderr)
        return 2

    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")

    status = "PASS" if report["passed"] else "FAIL"
    print(f"FC-01 source ↔ PCB parity: {status}")
    print(f"Design components: {report['design_components']}; PCB footprints: {report['pcb_footprints']}")
    print("Findings by type:", json.dumps(report["counts"], sort_keys=True))
    for item in report["findings"]:
        print(" -", json.dumps(item, sort_keys=True))
    if not report["passed"]:
        print("HOLD FABRICATION. Update the routed PCB; then run KiCad 10 ERC and")
        print("PCB DRC with --refill-zones and --schematic-parity. Re-export fab files.")
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
