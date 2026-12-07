"""Audit FC01 Rev C timer channels, rate groups and DMA allocations."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import sys

from calc_pins import REV_C, ROOT, c_lines


# ST DS12110 Rev 11 Table 10, GPIO alternate functions.
AF = {
    ("PE9", "TIM1_CH1"): 1, ("PE11", "TIM1_CH2"): 1,
    ("PE13", "TIM1_CH3"): 1, ("PE14", "TIM1_CH4"): 1,
    ("PD12", "TIM4_CH1"): 2, ("PD13", "TIM4_CH2"): 2,
    ("PD14", "TIM4_CH3"): 2, ("PA15", "TIM2_CH1"): 1,
    ("PB0", "TIM3_CH3"): 2, ("PA1", "TIM5_CH2"): 2,
}
# ST RM0433 Rev 9 Table 124 (DMAMUX1 selector values).
REQUEST = {
    "ADC1": 9, "TIM1_CH1": 11, "TIM1_CH2": 12, "TIM1_CH3": 13,
    "TIM1_CH4": 14, "TIM1_UP": 15, "TIM2_CH1": 18, "TIM2_UP": 22,
    "TIM3_CH3": 25, "TIM3_UP": 27, "TIM4_CH1": 29, "TIM4_CH2": 30,
    "TIM4_CH3": 31, "TIM4_UP": 32, "TIM5_CH2": 56, "TIM5_UP": 59,
}
PORTS = ("M1", "M2", "M3", "M4", "M5", "M6", "M7", "M8", "Beeper", "RPM")
GROUPS = dict(zip(PORTS, ("ESC",) * 4 + ("Swash 333 Hz",) * 3 + ("Tail", "Tone", "Capture")))
EXPECTED_USAGE = {
    "Rotorflight": ["MOTOR", "NONE", "NONE", "NONE", "SERVO", "SERVO", "SERVO", "MOTOR", "BEEPER", "FREQ"],
    "INAV": ["OUTPUT_AUTO"] * 8 + ["BEEPER"],
}
C_TIMER = re.compile(
    r"\bDEF_TIM\(\s*(TIM\d+),\s*(CH\dN?),\s*(P[A-E]\d+),\s*(?:TIM_USE_)?(\w+),"
    r"\s*\d+,\s*(\d+)(?:,\s*(\d+))?\s*\)"
)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def stream(option):
    require(0 <= option < 16, f"invalid H7 DMA option {option}")
    return f"DMA{1 + option // 8} S{option % 8}"


def mux(dma_stream, request):
    return f"{dma_stream} / {REQUEST[request]} ({request})"


def unique_streams(entries):
    clients = defaultdict(set)
    for dma_stream, client in entries:
        clients[dma_stream].add(client)
    for dma_stream, owners in sorted(clients.items()):
        require(len(owners) == 1, f"{dma_stream} has competing clients: {', '.join(sorted(owners))}")


def show_table(name, rows):
    print(f"\n{name}")
    print(f"{'Port':<7} {'Pin':<6} {'Function':<12} {'AF':<6} {'Rate group':<14} DMA stream / request")
    used_groups = defaultdict(set)
    for port in PORTS:
        if port not in rows:
            timer_note = "PA1 TIM5_CH2 AF2 available; stock pulse input absent" if port == "RPM" else "unassigned"
            print(f"{port:<7} {timer_note}")
            continue
        pin, function, transfer = rows[port]
        af = AF[(pin, function)] if function != "GPIO IRQ" else "GPIO"
        rate_group = GROUPS[port]
        if function.startswith("TIM"):
            used_groups[function.split("_")[0]].add(rate_group)
        print(f"{port:<7} {pin:<6} {function:<12} {af!s:<6} {rate_group:<14} {transfer}")
    for timer, groups in used_groups.items():
        require(len(groups) == 1, f"{timer} mixes rate groups: {', '.join(sorted(groups))}")
    require(all(not rows[port][1].startswith("TIM5_") for port in PORTS[:8]),
            "TIM5 collides with a motor/servo output")


def c_target(name):
    path = ROOT / name.lower() / "FC01REVC" / "target.c"
    matches = [match for _, line in c_lines(path) if (match := C_TIMER.search(line))]
    entries = {}
    usage = {}
    dma = []
    update = {}
    adc_stream = "DMA2 S0"
    if name == "Rotorflight":
        header = (path.parent / "target.h").read_text()
        adc_stream = stream(int(re.search(r"#define ADC1_DMA_OPT\s+(\d+)", header)[1]))
        require(bool(re.search(r"#define ENABLE_DSHOT_DMAR\s+DSHOT_DMAR_OFF", header)),
                "Rotorflight burst setting changed")
        require(bool(re.search(r"#define DSHOT_BITBANG_DEFAULT\s+DSHOT_BITBANG_OFF", header)),
                "Rotorflight bitbang setting changed")
    for index, match in enumerate(matches):
        tim, ch, pin, flag, option, update_option = match.groups()
        port = {"BEEPER": "Beeper", "FREQ": "RPM"}.get(flag, f"M{index + 1}")
        require(port in PORTS and port not in entries, f"unexpected or duplicate {port}")
        function = f"{tim}_{ch}"
        dma_stream = stream(int(option))
        descriptor = mux(dma_stream, function)
        dma.append((dma_stream, function))
        usage[port] = flag
        if update_option is not None:
            request = f"{tim}_UP"
            update_stream = stream(int(update_option))
            require(update.setdefault(request, update_stream) == update_stream,
                    f"inconsistent update stream for {tim}")
        if port == "RPM":
            descriptor = f"IRQ; DMA unused (descriptor {descriptor})"
        elif port == "Beeper" or flag in ("SERVO", "NONE"):
            mode = "PWM" if flag != "NONE" else "spare"
            descriptor = f"{mode}; DMA unused (descriptor {descriptor})"
        entries[port] = (pin, function, descriptor)
    require([usage.get(port) for port in PORTS if port in usage] == EXPECTED_USAGE[name],
            f"{name} timer usage flags changed")
    unique_streams(dma + [(value, key) for key, value in update.items()] + [(adc_stream, "ADC1")])
    show_table(name, entries)
    print(f"ADC1: {mux(adc_stream, 'ADC1')}. SDMMC1 uses its internal DMA.")
    if update:
        print("Burst off. Dormant update descriptors: " +
              "; ".join(mux(value, key) for key, value in sorted(update.items())))
        print("Default M1 (main) and M8 (tail, MOTOR 2) are 250 Hz PWM; optional channel-DMA DShot/bidir uses their listed streams.")
        print("M2-M4 are unassigned by default. Swash servo PWM uses no DMA.")
    else:
        print("M1-M8 list channel DMA for unidirectional DShot; all ordinary PWM uses no DMA.")
        print("For mixed outputs use TIM1 motor bank and TIM4/TIM2 servo banks. Servo rate is global.")
    print("PASS: channel streams are unique and rate groups are isolated in the stated configuration.")


def ardupilot(generated):
    content = generated.read_text()
    allocations = {}
    pattern = r"^#define STM32_\w+?_(\w+?)_DMA_STREAM\s+STM32_DMA_STREAM_ID\((\d),\s*(\d)\)"
    for name, controller, index in re.findall(pattern, content, re.M):
        allocations[name] = f"DMA{controller} S{index}"
    rows = {}
    bidir = set()
    for line in (ROOT / "ardupilot/FC01REVC/hwdef.dat").read_text().splitlines():
        fields = line.split("#", 1)[0].split()
        if len(fields) < 3:
            continue
        pin, function, tim, *flags = fields
        pwm = next((flag for flag in flags if flag.startswith("PWM(")), None)
        if pwm:
            port = "M" + pwm[4:-1]
            update = f"{tim}_UP"
            require(f"STM32_DMAMUX1_{update}" in content, f"missing generated request {update}")
            transfers = f"bank DShot TX {mux(allocations[update], update)}"
            if "BIDIR" in flags:
                bidir.add(port)
                require(f"STM32_DMAMUX1_{function}" in content, f"missing generated request {function}")
                transfers += f"; bidir RX {mux(allocations[function], function)}"
            rows[port] = (pin, function, transfers)
        elif "ALARM" in flags:
            require(function not in allocations, "unexpected alarm DMA")
            rows["Beeper"] = (pin, function, "PWM; DMA unused")
        elif function == "RPM_IN":
            require(tim == "INPUT" and "PULLUP" in flags, "RPM GPIO disagrees with documented hwdef")
            require((pin, "TIM5_CH2") in AF and not any(key.startswith("TIM5_") for key in allocations),
                    "RPM alternate capture disagrees with generated allocation")
            rows["RPM"] = (pin, "GPIO IRQ", "DMA unused; optional TIM5_CH2 AF2, request 56")
    require(set(rows) == set(PORTS), "ArduPilot output is missing")
    require(bidir == {"M1"}, "only the main ESC is configured for bidirectional DShot")
    for port in bidir:
        capture = rows[port][1]
        require(allocations[capture] == allocations[capture.split("_")[0] + "_UP"],
                "expected stock H7 phased TX/RX on one bank stream")
    # ChibiOS DShot uses a single burst client per timer; only M1 is active
    # for DShot in the reference heli. Its capture reuses that same stream
    # after TX completion. Everything outside that phased pair is exclusive.
    unique_streams((dma_stream, key.split("_")[0] if key == rows["M1"][1] or key.endswith("_UP") else key)
                   for key, dma_stream in allocations.items())
    show_table("ArduPilot", rows)
    print("PWM uses no DMA. M2-M4 are spare in the reference heli; only M1 is the main ESC.")
    print("TIM1 burst sends one transfer for the bank. The stock H7 backend switches its stream")
    print("to capture M1 after TX. Independent per-pin streams for M1-M4 are unavailable in stock hwdef.")
    print("Other generated DMA clients: " + ", ".join(f"{key} {value}" for key, value in allocations.items()
                                                         if not key.startswith("TIM")))
    print("PASS for the reference heli: one DShot output, isolated bank streams and no TIM5 collision.")


def betaflight(config, upstream):
    definitions = defaultdict(list)
    for match in C_TIMER.finditer(upstream.read_text()):
        tim, ch, pin, *_ = match.groups()
        definitions[pin].append(f"{tim}_{ch}")
    rows = {}
    streams = []
    text = config.read_text()
    for match in re.finditer(r"TIMER_PIN_MAP\(\s*(\d+),\s*(\w+)\s*,\s*(\d+),\s*(-?\d+)\)", text):
        index, pin, occurrence, option = match.groups()
        port = PORTS[int(index)]
        function = definitions[pin][int(occurrence) - 1]
        if int(option) >= 0:
            dma_stream = stream(int(option))
            streams.append((dma_stream, function))
            dma = mux(dma_stream, function)
        else:
            dma = "PWM; DMA unused"
        rows[port] = (pin, function, dma)
    require(set(rows) == set(PORTS[:-1]), "Betaflight output is missing")
    adc_stream = stream(int(re.search(r"#define ADC1_DMA_OPT\s+(\d+)", text)[1]))
    unique_streams(streams + [(adc_stream, "ADC1")])
    show_table("Betaflight (read-only comparison)", rows)
    print("PASS for timer-channel DMA in config.h. The table assumes timer DShot and burst off.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ap-hwdef", type=Path, default=ROOT / "check/ref/ardupilot-generated-hwdef.h")
    parser.add_argument("--betaflight-timers", type=Path, default=ROOT / "check/ref/betaflight-timer_stm32h7xx.c")
    parser.add_argument("--betaflight", type=Path,
                        default=REV_C / "firmware/betaflight/FC01REVC/config.h")
    args = parser.parse_args()
    print("AF: ST DS12110 Rev 11 Table 10. DMAMUX1: ST RM0433 Rev 9 Table 124.")
    print("Rate groups are the reference installation. M1-M4 share TIM1 intentionally.")
    print("M5-M7 share TIM4 at 333 Hz. M8 has an independent tail timebase on TIM2.")
    print("TIM3 (beeper) and TIM5 (RPM, when enabled) are independent of the motor timers.")
    try:
        c_target("Rotorflight")
        ardupilot(args.ap_hwdef)
        c_target("INAV")
        betaflight(args.betaflight, args.betaflight_timers)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
