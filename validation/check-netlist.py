"""Check selected FC-01 design interfaces against a KiCad XML netlist."""
import sys
import xml.etree.ElementTree as ET

expected = {
    "VDD_3V3": "U1:6 U1:11 U1:27 U1:50 U1:75 U1:100 U3:5 U4:5 U5:2 U5:6 U6:8",
    "GND": "U1:10 U1:19 U1:26 U1:49 U1:74 U1:99 U4:2 U5:1 U5:7 U6:4 J1:SH",
    "VDDA": "U1:20 U1:21 C9:1 C10:1",
    "VCORE": "U1:48 U1:73 C7:1 C8:1",
    "NRST": "U1:14 J2:10 TP6:1",
    "BOOT0": "U1:94 R2:1 TP7:1",
    "I2C_SCL": "U1:92 U4:1 U5:5 TP8:1",
    "I2C_SDA": "U1:93 U4:6 U5:4 TP9:1",
    "USB_RAW_DP": "J1:A6 J1:B6 U2:1 U2:6 R4:1",
    "USB_RAW_DM": "J1:A7 J1:B7 U2:3 U2:4 R5:1",
    "USB_DP": "R4:2 U1:71",
    "USB_DM": "R5:2 U1:70",
    "USB_VBUS_SENSE": "R8:2 R9:1 U1:68",
    "USB_VBUS": "J1:A4 J1:B4 J1:A9 J1:B9 F1:1 U2:5",
    "SHUNT_HI": "F1:2 R10:1 U5:10",
    "VIN_5V": "R10:2 U3:1 U3:3 U5:8 U5:9",
    "FLASH_CS": "U1:28 U6:1",
    "FLASH_SCK": "U1:29 U6:6",
    "FLASH_MISO": "U1:30 U6:2",
    "FLASH_MOSI": "U1:31 U6:5",
    "SWDIO": "U1:72 J2:2",
    "SWCLK": "U1:76 J2:4",
    "UART_TX": "U1:24 J3:2",
    "UART_RX": "U1:25 J3:3",
}
xml = ET.parse(sys.argv[1])
nets = {
    net.get("name").lstrip("/"): {node.get("ref") + ":" + node.get("pin") for node in net.findall("node")}
    for net in xml.findall("./nets/net")
}
failures = 0
for name, pins in expected.items():
    missing = set(pins.split()) - nets.get(name, set())
    print(f"{'FAIL' if missing else 'PASS'} {name}" + (f" missing {', '.join(sorted(missing))}" if missing else ""))
    failures += bool(missing)
raise SystemExit(bool(failures))
