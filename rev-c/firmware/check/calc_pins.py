"""Check FC01 Rev C target pin assignments against the physical U1 netlist."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import re
import sys


ROOT = Path(__file__).resolve().parent.parent   # rev-c/firmware
REV_C = ROOT.parent
GPIO = re.compile(r"\bP[A-K](?:[0-9]|1[0-5])\b")
# ST DS12110 Rev 11 Fig. 5 / Table 9, STM32H743VI LQFP100. Omit non-GPIO lands.
LANDS = {
    f"P{port}{index}": number
    for port, numbers in {
        "A": (22, 23, 24, 25, 28, 29, 30, 31, 67, 68, 69, 70, 71, 72, 76, 77),
        "B": (34, 35, 36, 89, 90, 91, 92, 93, 95, 96, 46, 47, 51, 52, 53, 54),
        "C": (15, 16, 17, 18, 32, 33, 63, 64, 65, 66, 78, 79, 80, 7, 8, 9),
        "D": (81, 82, 83, 84, 85, 86, 87, 88, 55, 56, 57, 58, 59, 60, 61, 62),
        "E": (97, 98, 1, 2, 3, 4, 5, 37, 38, 39, 40, 41, 42, 43, 44, 45),
        "H": (12, 13),
    }.items()
    for index, number in enumerate(numbers)
}
# Columns bind source names to independent electrical intent. AP bootloader is
# in the same display column as the application, with separate required names.
FIRMWARE = ("Rotorflight", "ArduPilot", "INAV", "Betaflight")
ROLES = {}


def role(net, rf="", ap="", inav="", bf=""):
    ROLES[net] = dict(zip(FIRMWARE, (rf.split(), ap.split(), inav.split(), bf.split())))


for channel in range(1, 9):
    net = f"M{channel}"
    role(net, f"timer:{net}", f"PWM({channel}) boot:{net}_SAFE", f"timer:{net}",
         f"MOTOR{channel}_PIN timer:{net}")
role("BUZZER", "BEEPER_PIN timer:BEEPER", "ALARM boot:BUZZER_SAFE",
     "BEEPER timer:BEEPER", "BEEPER_PIN timer:BEEPER")
role("STATUS", "LED0_PIN", "LED0 boot:LED_BOOTLOADER", "LED0", "LED0_PIN")
role("RPM", "timer:FREQ", "RPM_IN")
role("UART2_TX", "UART2_TX_PIN", "USART2_TX", "UART2_TX_PIN", "UART2_TX_PIN")
role("UART2_RX", "UART2_RX_PIN", "USART2_RX", "UART2_RX_PIN", "UART2_RX_PIN")
role("GPS_TX", "UART4_TX_PIN", "UART4_TX", "UART4_TX_PIN", "UART4_TX_PIN")
role("GPS_RX", "UART4_RX_PIN", "UART4_RX", "UART4_RX_PIN", "UART4_RX_PIN")
role("RC_TX", "UART6_TX_PIN", "USART6_TX", "UART6_TX_PIN", "UART6_TX_PIN")
role("RC_RX", "UART6_RX_PIN", "USART6_RX", "UART6_RX_PIN", "UART6_RX_PIN")
role("ESC_TLM", "UART7_RX_PIN", "UART7_RX", "UART7_RX_PIN", "UART7_RX_PIN")
role("UART8_TX", "UART8_TX_PIN", "UART8_TX", "UART8_TX_PIN", "UART8_TX_PIN")
role("UART8_RX", "UART8_RX_PIN", "UART8_RX", "UART8_RX_PIN", "UART8_RX_PIN")
for signal in ("I2C1_SCL", "I2C1_SDA", "I2C2_SCL", "I2C2_SDA"):
    role(signal, signal, signal, signal, f"{signal}_PIN")
for bus, prefix in ((1, "FLASH"), (2, "IMU"), (4, "RF")):
    for line, bf_line in (("SCK", "SCK"), ("MISO", "SDI"), ("MOSI", "SDO")):
        signal = f"SPI{bus}_{line}"
        role(f"{prefix}_{line}", f"{signal}_PIN", signal if bus != 4 else "",
             f"{signal}_PIN" if bus != 4 else "", f"SPI{bus}_{bf_line}_PIN")
role("FLASH_CS", "FLASH_CS_PIN", "FLASH_CS boot:FLASH_CS", "M25P16_CS_PIN", "FLASH_CS_PIN")
role("IMU_CS", "GYRO_1_CS_PIN", "IMU_CS boot:IMU_CS", "ICM42605_CS_PIN", "GYRO_1_CS_PIN")
role("IMU_INT", "GYRO_1_EXTI_PIN", "IMU_DRDY", "ICM42605_EXTI_PIN", "GYRO_1_EXTI_PIN")
role("MAG_INT", "", "MAG_INT")
role("BARO_INT", "", "BARO_INT")
role("RF_GDO2", "", "RF_GDO2")
role("RF_CS", "RX_NSS_PIN", "RF_CS boot:RF_CS", "", "RX_SPI_CS_PIN")
role("RF_GDO0", "RX_SPI_EXTI_PIN", "", "", "RX_SPI_EXTI_PIN")
for signal in ("D0", "D1", "D2", "D3", "CK", "CMD"):
    role(f"SD_{'CLK' if signal == 'CK' else signal}", f"SDIO_{signal}_PIN",
         f"SDMMC1_{signal}", f"fixed:SDMMC1_{signal}", f"SDIO_{signal}_PIN")
role("SD_DETECT", "SDCARD_DETECT_PIN", "SDCARD_DETECT", "SDCARD_DETECT_PIN", "SDCARD_DETECT_PIN")
role("VBAT_SENSE", "VBAT_ADC_PIN", "BATT_VOLTAGE_SENS", "ADC_CHANNEL_1_PIN", "ADC_VBAT_PIN")
role("CUR_SENSE", "CURRENT_METER_ADC_PIN", "BATT_CURRENT_SENS", "ADC_CHANNEL_2_PIN", "ADC_CURR_PIN")
role("USB_VBUS_SENSE", "USB_DETECT_PIN", "VBUS", "", "USB_DETECT_PIN")
for signal in ("DM", "DP"):
    role(f"USB_{signal}", f"fixed:USB_{signal}", f"OTG_FS_{signal} boot:OTG_FS_{signal}",
         f"fixed:USB_{signal}", f"fixed:USB_{signal}")
role("SWDIO", "", "JTMS-SWDIO boot:JTMS-SWDIO")
role("SWCLK", "", "JTCK-SWCLK boot:JTCK-SWCLK")
role("SWO", "", "TRACESWO")

# Standard OTG FS AF10 pins (no remap). INAV 8.0.1 programs the SD pins
# directly in drivers/sdcard/sdmmc_sdio_hal.c (SDMMC1, 4-bit, AF12).
USB = {"fixed:USB_DM": "PA11", "fixed:USB_DP": "PA12"}
INAV_SD = {f"fixed:SDMMC1_{signal}": pin for signal, pin in
           zip(("D0", "D1", "D2", "D3", "CK", "CMD"), ("PC8", "PC9", "PC10", "PC11", "PC12", "PD2"))}


# FIX-011 / FIX-028: interrupt and sense lines that every target must either assign (checked in the
# table above) or leave unassigned with a written disposition in its own source. A disposition is a
# source line (comments included) carrying the FIX tag, the net name and the GPIO name.
DISPOSITION = {"IMU_INT": ("PC4", "FIX-011"), "MAG_INT": ("PE10", "FIX-011"),
               "BARO_INT": ("PE12", "FIX-011"), "RF_GDO2": ("PE15", "FIX-011"),
               "USB_VBUS_SENSE": ("PA9", "FIX-028")}
SOURCES = {
    "Rotorflight": ("rotorflight/FC01REVC/target.h", "rotorflight/FC01REVC/target.c"),
    "ArduPilot": ("ardupilot/FC01REVC/hwdef.dat",),
    "INAV": ("inav/FC01REVC/target.h", "inav/FC01REVC/target.c"),
}
# Divider expectations, read back from design.json (R15/R16 VBUS sense, R3/R4 VBAT sense).
DIVIDERS = {"USB_VBUS_SENSE": ("R15", "R16", "3.3 k", "5.6 k"), "VBAT_SENSE": ("R3", "R4", "41.2 k", "10 k")}


def c_lines(path):
    text = path.read_text(encoding="utf-8-sig")
    text = re.sub(r"/\*.*?\*/", lambda match: "\n" * match[0].count("\n"), text, flags=re.S)
    for number, line in enumerate(text.splitlines(), 1):
        yield f"{path.name}:{number}", line.split("//", 1)[0]


def parse_c(paths, entries):
    timers = 0
    for path in paths:
        for origin, line in c_lines(path):
            pins = GPIO.findall(line)
            if not pins:
                continue
            match = re.match(r"\s*#define\s+(\w+)\s+(P[A-K]\d+)\s*$", line)
            if match:
                entries[match[1]].append((match[2], origin))
                continue
            match = re.search(r"\bDEF_TIM\(\s*TIM\d+,\s*CH\dN?,\s*(\w+),\s*(\w+),", line)
            if match and len(pins) == 1:
                timers += 1
                special = {"TIM_USE_FREQ": "FREQ", "TIM_USE_BEEPER": "BEEPER"}
                key = special.get(match[2], f"M{timers}")
                entries[f"timer:{key}"].append((match[1], origin))
                continue
            match = re.search(r"\bTIMER_PIN_MAP\(\s*(\d+),\s*(\w+)\s*,", line)
            if match and len(pins) == 1:
                index = int(match[1])
                key = f"M{index + 1}" if index < 8 else "BEEPER" if index == 8 else f"index{index}"
                entries[f"timer:{key}"].append((match[2], origin))
                continue
            for pin in pins:
                entries[f"unclassified:{origin}"].append((pin, origin))


def parse_hwdef(entries):
    for filename, prefix in (("hwdef.dat", ""), ("hwdef-bl.dat", "boot:")):
        path = ROOT / "ardupilot" / "FC01REVC" / filename
        for number, line in enumerate(path.read_text(encoding="utf-8-sig").splitlines(), 1):
            line = line.split("#", 1)[0]
            pins = GPIO.findall(line)
            if not pins:
                continue
            origin = f"{path.name}:{number}"
            fields = line.split()
            if len(pins) != 1 or fields[0] != pins[0] or len(fields) < 3:
                for pin in pins:
                    entries[f"unclassified:{origin}"].append((pin, origin))
                continue
            flags = fields[3:]
            key = next((flag for flag in flags if flag == "ALARM" or flag.startswith("PWM(")), fields[1])
            entries[prefix + key].append((pins[0], origin))


def table(design, betaflight):
    u1 = json.loads(design.read_text(encoding="utf-8-sig"))["U1"]
    if "LQFP-100" not in u1["fp"] or not u1["mpn"].startswith("STM32H743VI"):
        raise ValueError("U1 must be STM32H743VI in LQFP100 for this package map")
    nets = u1["pins"]
    entries = {name: defaultdict(list) for name in FIRMWARE}
    for name in ("Rotorflight", "INAV"):
        paths = sorted((ROOT / name.lower() / "FC01REVC").glob("*.c")) + sorted((ROOT / name.lower() / "FC01REVC").glob("*.h"))
        parse_c(paths, entries[name])
    parse_c([betaflight], entries["Betaflight"])
    parse_hwdef(entries["ArduPilot"])
    for name in ("Rotorflight", "INAV", "Betaflight"):
        for key, pin in (USB | (INAV_SD if name == "INAV" else {})).items():
            entries[name][key].append((pin, "fixed upstream peripheral pin"))

    errors = defaultdict(list)
    totals = defaultdict(int)
    print(f"Design: {design}\nBetaflight: {betaflight}")
    print("Pin numbers: ST DS12110 Rev 11 Fig. 5 and Table 9 (LQFP100).")
    print("Cell: GPIO/U1 land. A = ArduPilot application; B = bootloader; * = fixed upstream pin.")
    print("A dash means the target assigns no resource to that net.")
    template = "{:<17} {:<14} {:<23} {:<14} {:<14}"
    print()
    print(template.format("Expected U1 net", *FIRMWARE))
    print(template.format("-" * 17, "-" * 14, "-" * 23, "-" * 14, "-" * 14))
    for net, columns in ROLES.items():
        cells = []
        for name, keys in columns.items():
            assigned = set()
            for key in keys:
                records = entries[name].pop(key, [])
                if len(records) != 1:
                    errors[name].append(f"{key}: expected one assignment, found {len(records)}")
                for pin, source in records:
                    totals[name] += 1
                    land = LANDS.get(pin)
                    actual = nets.get(str(land))
                    tag = "B " if key.startswith("boot:") else "A " if name == "ArduPilot" else ""
                    fixed = "*" if key.startswith("fixed:") else ""
                    ok = actual == net
                    assigned.add(f"{tag}{pin}/{land}{fixed}{'' if ok else '!'}")
                    if not ok:
                        errors[name].append(f"{source} {key}: {pin}/U1.{land} is {actual!r}, expected {net}")
            cells.append(", ".join(sorted(assigned)) or "-")
        print(template.format(net, *cells))
    print()
    for name in FIRMWARE:
        for key, records in entries[name].items():
            for pin, source in records:
                errors[name].append(f"{source} {key}: unexpected assignment of {pin}")
        print(f"{name}: {'FAIL' if errors[name] else 'PASS'} ({totals[name]} mappings)")
        for issue in errors[name]:
            print(f"  {issue}")
    disposition_errors = dispositions(json.loads(design.read_text(encoding="utf-8-sig")), betaflight, nets)
    return int(any(errors.values()) or bool(disposition_errors))


def raw_sources(name, betaflight):
    paths = [betaflight] if name == "Betaflight" else [ROOT / item for item in SOURCES[name]]
    return [line for path in paths for line in path.read_text(encoding="utf-8-sig").splitlines()]


def assigned_pin(name, net, betaflight):
    """Return the pin a target assigns to the net (comments stripped), or None."""
    keys = [key for key in ROLES[net][name] if not key.startswith(("boot:", "fixed:"))]
    for line in raw_sources(name, betaflight):
        code = line.split("#", 1)[0] if name == "ArduPilot" else line.split("//", 1)[0]
        fields = code.split()
        for key in keys:
            if name == "ArduPilot" and len(fields) >= 2 and fields[1] == key:
                return fields[0]
            if name != "ArduPilot" and len(fields) >= 3 and fields[:2] == ["#define", key]:
                return fields[2]
    return None


def value_ohms(text):
    match = re.match(r"\s*([0-9.]+)\s*([kM]?)", text)
    return float(match[1]) * {"": 1, "k": 1e3, "M": 1e6}[match[2]]


def dispositions(design, betaflight, nets):
    """FIX-011/FIX-028: every listed net is assigned to its GPIO or carries a tagged disposition."""
    errors = []
    print("\nFIX-011 / FIX-028 interrupt and sense-line dispositions")
    print("Cell: assigned GPIO, or 'doc' = unassigned, with a source line naming the FIX tag, net and GPIO.")
    template = "{:<15} {:<5} {:<12} {:<12} {:<12} {:<12}"
    print(template.format("Net", "GPIO", *FIRMWARE))
    for net, (pin, tag) in DISPOSITION.items():
        land = LANDS[pin]
        if nets.get(str(land)) != net:
            errors.append(f"design: {pin}/U1.{land} is {nets.get(str(land))!r}, expected {net}")
        cells = []
        for name in FIRMWARE:
            lines = raw_sources(name, betaflight)
            assigned = assigned_pin(name, net, betaflight)
            if assigned is not None:
                cells.append(assigned + ("" if assigned == pin else "!"))
                if assigned != pin:
                    errors.append(f"{name} {net}: assigned {assigned}, expected {pin}")
                continue
            documented = any(tag in line and net in line and pin in line for line in lines)
            if name == "Betaflight" and not documented:
                # Generated header: one tagged heading line, then one line per net with its GPIO.
                documented = any(tag in line for line in lines) and \
                    any(net in line and pin in line and "//" in line for line in lines)
            cells.append("doc" if documented else "MISSING")
            if not documented:
                errors.append(f"{name} {net}: neither assigned nor documented ({tag}, {pin})")
        print(template.format(net, pin, *cells))
    print("\nDivider documentation (values from design.json)")
    for net, (top, bottom, top_value, bottom_value) in DIVIDERS.items():
        actual = (design[top]["value"], design[bottom]["value"])
        if not (actual[0].startswith(top_value) and actual[1].startswith(bottom_value)):
            errors.append(f"design {top}/{bottom} = {actual}, expected {top_value}/{bottom_value}")
        ratio = (value_ohms(actual[0]) + value_ohms(actual[1])) / value_ohms(actual[1])
        print(f"{net}: {top} {actual[0]} / {bottom} {actual[1]} -> (Rtop + Rbot) / Rbot = {ratio:.4f}")
    for name in FIRMWARE:
        if not any("VBUS" in line and "3.3k" in line and "5.6k" in line for line in raw_sources(name, betaflight)):
            errors.append(f"{name}: no line documents the VBUS divider as 3.3k/5.6k")
    docs = [path for path in sorted(ROOT.rglob("*")) if path.is_file() and path.suffix in (".h", ".c", ".dat", ".md")]
    for path in docs + [betaflight]:
        for number, line in enumerate(path.read_text(encoding="utf-8-sig", errors="replace").splitlines(), 1):
            if re.search(r"15\s*k\s*/\s*22\s*k", line, re.I):
                errors.append(f"stale 15k/22k divider text at {path.name}:{number}")
    print(f"Dispositions and divider text: {'FAIL' if errors else 'PASS'}")
    for issue in errors:
        print(f"  {issue}")
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--design", type=Path, default=REV_C / "design.json")
    parser.add_argument("--betaflight", type=Path,
                        default=REV_C / "firmware/betaflight/FC01REVC/config.h")
    args = parser.parse_args()
    try:
        return table(args.design, args.betaflight)
    except (OSError, ValueError, KeyError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
