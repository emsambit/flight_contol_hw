"""Check the expanded FC-01 KiCad XML netlist and generate the review BOM."""
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

source = ET.parse(sys.argv[1])
target = Path(sys.argv[2])
expected = {
    "VDD_3V3": "U1:11 U3:1 L1:2 U7:5 U7:8 U8:2 U8:13 U9:1 U9:10 U10:3 SW2:2",
    "GND": "J5:2 U1:10 U3:4 U7:1 U7:6 U7:7 U7:9 U8:9 U8:11 U9:3 U9:5 U9:8 U9:9 U10:1 U10:49 SW1:2",
    "I2C_SDA": "U1:93 U4:6 U5:4 U7:14 U8:16 U9:4",
    "I2C_SCL": "U1:92 U4:1 U5:5 U7:13 U8:1 U9:2",
    "IMU_INT": "U1:32 U7:4",
    "ESP_RX": "U1:55 U10:18",
    "ESP_TX": "U1:56 U10:19",
    "BMP_CSB": "U1:33 U9:6 R16:2",
    "BENCH_5V": "J5:1 F1:1",
    "FUSED_5V": "F1:2 D3:2",
    "SHUNT_HI": "D3:1 R10:1 U5:10",
    "VIN_5V": "R10:2 U5:8 U5:9 U3:2 U3:3 C12:1",
    "BUCK_SW": "U3:5 L1:1 C29:2",
    "BUCK_BST": "U3:6 C29:1",
    "SWO": "U1:89 J2:6",
    "NRST": "U1:14 J2:10 SW1:1",
    "BOOT0": "U1:94 SW2:1",
    "VCORE": "U1:48 U1:73 C7:1 C8:1",
    "MAG_CAP": "U8:10 C20:1",
}
nets = {}
for net in source.findall("./nets/net"):
    key = net.attrib["name"].rsplit("/", 1)[-1]
    if key in expected and key in nets:
        raise ValueError(f"Ambiguous critical net name {key}")
    nets[key] = {f'{n.get("ref")}:{n.get("pin")}' for n in net.findall("node")}
results = []
for name, pins in expected.items():
    missing = set(pins.split()) - nets.get(name, set())
    results.append(f"{'FAIL' if missing else 'PASS'} {name}" + (f" missing {', '.join(sorted(missing))}" if missing else ""))
results.append("PASS USB VBUS is distinct from bench supply" if not nets["USB_VBUS"].intersection(nets["BENCH_5V"] | nets["VIN_5V"]) else "FAIL USB input topology")
(target/"validation/electrical/netlist-check.txt").write_text("\n".join(results)+"\n",encoding="utf-8")
bom = ["# Preliminary schematic BOM", "", "**Review only.** A blank order code requires part selection.", "",
       "| Reference | Value | Candidate MPN | Footprint |","|---|---|---|---|"]
components = source.findall("./components/comp")
for c in components:
    ref=c.get("ref","")
    if ref.startswith("#"):
        continue
    value=c.findtext("value","")
    footprint=c.findtext("footprint","")
    mpn=c.findtext("fields/field[@name='MPN']") or ""
    bom.append(f"| {ref} | {value} | {mpn} | {footprint} |")
(target/"manufacturing/bom/preliminary-bom.md").write_text("\n".join(bom)+"\n",encoding="utf-8")
print(f"BOM entries: {len(bom)-6}")
print("\n".join(results))
raise SystemExit(any(s.startswith("FAIL") for s in results))
