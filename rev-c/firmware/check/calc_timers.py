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


# ---- Required defines: effective value from the real preprocessor (WP07-VF-07..11, coordinator decision round 5) ----
# The hand-written directive parser of rounds 2-4 is removed: GCC decides. The pinned compiler is xPack GNU Arm Embedded
# GCC 10.3.1-2.3 (win32-x64). Its release zip matched the xPack published SHA-256 169744f7...f9c4 (WP07 downloads.log);
# the two files below are byte-identical to the zip members. Any other compiler, a missing compiler or a failed run
# makes the audit FAIL; there is no fallback.
GCC_ENV = "FC01_ARM_GCC"
GCC_PINNED = {
    "arm-none-eabi-gcc.exe": "c141461948dd5f551b647e08dd7ed2c9de06920232c83a08c429eda420e57baa",
    "cc1.exe": "911f28c190c9af8c0ead6452050394fb4a60f6c800d8cac8e0450e76d4cdb0fe",
}
GCC_VERSION = "arm-none-eabi-gcc.exe (xPack GNU Arm Embedded GCC x86_64) 10.3.1 20210824 (release)"
# Variables that could make the driver load another cc1 or extra headers are removed from its environment.
GCC_ENV_DROP = ("GCC_EXEC_PREFIX", "COMPILER_PATH", "LIBRARY_PATH", "CPATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH",
                "OBJC_INCLUDE_PATH", "DEPENDENCIES_OUTPUT", "SUNPRO_DEPENDENCIES", "GCC_COMPARE_DEBUG")
_GCC = None


def sha256_file(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def gcc_env():
    import os
    return {key: value for key, value in os.environ.items() if key.upper() not in GCC_ENV_DROP}


def validate_gcc(path):
    """Return the validated compiler path or raise ValueError (no fallback)."""
    import subprocess
    require(path, f"arm-none-eabi-gcc not given: pass --gcc or set {GCC_ENV} "
                  "(pinned xPack 10.3.1-2.3, see firmware/README.md)")
    gcc = Path(path).resolve()
    require(gcc.is_file(), f"compiler not found: {gcc}")
    require(sha256_file(gcc) == GCC_PINNED["arm-none-eabi-gcc.exe"],
            f"compiler SHA-256 {sha256_file(gcc)} is not the pinned xPack 10.3.1-2.3 driver")
    cc1 = subprocess.run([str(gcc), "-print-prog-name=cc1"], capture_output=True, text=True, env=gcc_env())
    require(cc1.returncode == 0, f"gcc -print-prog-name=cc1 exit {cc1.returncode}")
    cc1_path = Path(cc1.stdout.strip()).resolve()
    require(cc1_path.is_file() and sha256_file(cc1_path) == GCC_PINNED["cc1.exe"],
            f"cc1 {cc1_path} missing or not the pinned xPack 10.3.1-2.3 cc1")
    version = subprocess.run([str(gcc), "--version"], capture_output=True, text=True, env=gcc_env())
    require(version.returncode == 0 and version.stdout.splitlines()[:1] == [GCC_VERSION],
            f"unexpected gcc --version: {version.stdout.splitlines()[:1]}")
    return gcc


def gcc_macros(path):
    """Macros in effect after preprocessing `path` alone: name -> replacement text (object-like macros only)."""
    import subprocess
    require(_GCC is not None, "compiler not validated")
    run = subprocess.run([str(_GCC), "-E", "-dM", "-undef", "-nostdinc", "-x", "c", "-std=gnu11", str(path)],
                         capture_output=True, text=True, env=gcc_env())
    require(run.returncode == 0, f"gcc -E -dM {Path(path).name} exit {run.returncode}: {run.stderr.strip()[:200]}")
    macros = {}
    for line in run.stdout.splitlines():
        match = re.match(r"#define (\w+)(?: (.*))?$", line)
        if match:
            macros[match[1]] = match[2] if match[2] is not None else ""
    return macros


def require_define(macros, name, value, message):
    require(name in macros, f"{message}: {name} is not defined after preprocessing")
    require(macros[name] == value, f"{message}: {name} expands to {macros[name]!r}")


def self_test(upstream):
    """All verifier variants (WP07-VF-06..11) and earlier cases through the GCC path. Each must give the stated verdict."""
    import tempfile
    name, value = "DEFAULT_DSHOT_BITBANG", "DSHOT_BITBANG_OFF"
    good = f"#define {name}  {value}  // note\n"
    cases = {  # case -> (text, accepted?)
        "plain": (good, True),
        "spliced value": (f"#define {name} \\\n  {value}\n", True),
        "spliced keyword": (f"#def\\\nine {name} {value}\n", True),
        "comment between tokens": (f"#define /* x */ {name} {value}\n", True),
        "#ifndef guard (defined)": (f"#ifndef {name}\n" + good + "#endif\n", True),
        "#elif 1 branch (defined)": ("#if 0\n#elif 1\n" + good + "#endif\n", True),
        "line comment": (f"// #define {name}  {value}\n", False),
        "block comment": (f"/*\n#define {name}  {value}\n*/\n", False),
        "inline block comment": (f"/* #define {name} {value} */\n", False),
        "wrong value": (f"#define {name}  DSHOT_BITBANG_AUTO\n", False),
        "longer name": (f"#define {name}_X  {value}\n", False),
        "undef": (good + f"#undef {name}\n", False),
        "redefined": (good + f"#define {name}  DSHOT_BITBANG_ON\n", False),
        "absent": ("\n", False),
        "#if 0": ("#if 0\n" + good + "#endif\n", False),
        "#ifdef undefined": ("#ifdef USE_DSHOT\n" + good + "#endif\n", False),
        "#else branch": ("#if 1\n#else\n" + good + "#endif\n", False),
        "#  if 0 with spaces": ("  #  if 0\n" + good + "  #  endif\n", False),
        "unbalanced #if (gcc error)": ("#if 0\n" + good, False),
        "spliced wrong value": (f"#define {name} \\\n  DSHOT_BITBANG_AUTO\n", False),
        "spliced #if 0/#endif (VF-08)": ("#i\\\nf 0\n" + good + "#end\\\nif\n", False),
        "spliced #if 0, blank after backslash": ("#if \\ \n 0\n" + good + "#endif\n", False),
        "spliced line comment": ("// note \\\n" + good, False),
        "comment inside keyword (gcc error)": (f"#de/**/fine {name} {value}\n", False),
        "VF-09 // /* around spliced #if 0": ("// /*\n#i\\\nf 0\n// */\n" + good + "// /*\n#end\\\nif\n// */\n", False),
        "VF-09 // /* around #if 0": ("// /*\n#if 0\n// */\n" + good + "// /*\n#endif\n// */\n", False),
        "VF-09 multiline comment after #": ("# /* text\n*/ if 0\n" + good + "# /* text\n*/ endif\n", False),
        "VF-10 digraph %:if 0": ("%:if 0\n" + good + "%:endif\n", False),
        "VF-11 final backslash, no newline": (f"#define {name} {value}\\", False),
    }
    with tempfile.TemporaryDirectory() as folder:
        for index, (case, (text, accepted)) in enumerate(cases.items()):
            path = Path(folder) / f"case{index}.h"
            path.write_bytes(text.encode())
            try:
                require_define(gcc_macros(path), name, value, case)
                verdict = True
            except ValueError:
                verdict = False
            require(verdict == accepted, f"self-test: '{case}' was {'accepted' if verdict else 'rejected'}")
    # End to end: the shipped Betaflight config.h with each DShot define hidden must fail the full Betaflight audit.
    shipped = (REV_C / "firmware/betaflight/FC01REVC/config.h").read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    mutations = {
        "commented out": lambda line: "// " + line,
        "inside #if 0": lambda line: "#if 0\n" + line + "\n#endif",
        "inside spliced #if 0": lambda line: "#i\\\nf 0\n" + line + "\n#end\\\nif",
        "VF-09 comment-wrapped spliced #if 0": lambda line: "// /*\n#i\\\nf 0\n// */\n" + line + "\n// /*\n#end\\\nif\n// */",
        "VF-10 digraph #if 0": lambda line: "%:if 0\n" + line + "\n%:endif",
    }
    runs = 0
    for define in ("DEFAULT_DSHOT_BITBANG", "DEFAULT_DSHOT_BURST"):
        for how, mutate in mutations.items():
            mutated, count = re.subn(rf"(?m)^[ \t]*#define[ \t]+{define}\b.*$", lambda m: mutate(m[0]), shipped)
            require(count == 1, f"self-test: shipped config.h has {count} lines defining {define}")
            variants = {how: mutated}
            if how == "commented out":  # VF-11: definition moved to the end, final backslash, no newline
                stripped = re.sub(rf"(?m)^[ \t]*#define[ \t]+{define}\b.*\n", "", shipped).rstrip("\n")
                value = "DSHOT_BITBANG_OFF" if define.endswith("BITBANG") else "DSHOT_DMAR_OFF"
                variants["VF-11 final backslash"] = stripped + f"\n#define {define} {value}\\"
            for label, text in variants.items():
                with tempfile.TemporaryDirectory() as folder:
                    path = Path(folder) / "config.h"
                    path.write_bytes(text.encode())
                    try:
                        betaflight(path, upstream, quiet=True)
                    except ValueError:
                        runs += 1
                        continue
                raise ValueError(f"self-test: config.h with {define} {label} passed")
    accepted = sum(1 for _, ok in cases.values() if ok)
    print(f"PASS self-test (GCC path): {accepted} accepted and {len(cases) - accepted} rejected define variants as "
          f"expected; shipped config.h with either DShot define hidden fails ({runs} cases, incl. VF-07..11 forms).")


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
    banks = {}
    adc_stream = "DMA2 S0"
    if name == "Rotorflight":
        header = gcc_macros(path.parent / "target.h")  # effective values from the pinned GCC
        require("ADC1_DMA_OPT" in header, "Rotorflight ADC1_DMA_OPT not defined after preprocessing")
        adc_stream = stream(int(header["ADC1_DMA_OPT"]))
        require_define(header, "ENABLE_DSHOT_DMAR", "DSHOT_DMAR_OFF", "Rotorflight burst setting changed")
        require_define(header, "DSHOT_BITBANG_DEFAULT", "DSHOT_BITBANG_OFF", "Rotorflight bitbang setting changed")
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
        banks[port] = (tim, int(option), flag)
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
    return banks


def ardupilot(generated):
    content = generated.read_text()
    allocations = {}
    pattern = r"^#define STM32_\w+?_(\w+?)_DMA_STREAM\s+STM32_DMA_STREAM_ID\((\d),\s*(\d)\)"
    for name, controller, index in re.findall(pattern, content, re.M):
        allocations[name] = f"DMA{controller} S{index}"
    rows = {}
    banks = {}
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
            banks[port] = (tim, allocations[update])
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
    return banks, bidir


def betaflight(config, upstream, quiet=False):
    definitions = defaultdict(list)
    for match in C_TIMER.finditer(upstream.read_text()):
        tim, ch, pin, *_ = match.groups()
        definitions[pin].append(f"{tim}_{ch}")
    rows = {}
    banks = {}
    streams = []
    text = config.read_text(encoding="utf-8-sig")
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
        banks[port] = (function.split("_")[0], int(option))
    require(set(rows) == set(PORTS[:-1]), "Betaflight output is missing")
    macros = gcc_macros(config)  # effective values from the pinned GCC (WP07-VF-07..11)
    require("ADC1_DMA_OPT" in macros, "Betaflight ADC1_DMA_OPT not defined after preprocessing")
    adc_stream = stream(int(macros["ADC1_DMA_OPT"]))
    unique_streams(streams + [(adc_stream, "ADC1")])
    # Betaflight 024f8e13: pg/motor.c:35-36 defaults DEFAULT_DSHOT_BITBANG to AUTO, and drivers/motor.c:395-402
    # selects bitbang DShot on non-F4 under AUTO (USE_DSHOT_BITBANG from target/common_pre.h:57). Bitbang DMA
    # is not audited here, so the shipped config must select timer DShot and burst off.
    # Values as GCC sees them after preprocessing config.h; negative cases in self_test().
    require_define(macros, "DEFAULT_DSHOT_BITBANG", "DSHOT_BITBANG_OFF",
                   "Betaflight config must set DEFAULT_DSHOT_BITBANG DSHOT_BITBANG_OFF (audited timer DShot path)")
    require_define(macros, "DEFAULT_DSHOT_BURST", "DSHOT_DMAR_OFF",
                   "Betaflight config must set DEFAULT_DSHOT_BURST DSHOT_DMAR_OFF")
    if quiet:
        return banks
    show_table("Betaflight (read-only comparison)", rows)
    print("PASS for timer-channel DMA in config.h. config.h selects timer DShot (DEFAULT_DSHOT_BITBANG OFF) and")
    print("burst off, so the Y verdicts cover this channel-DMA path. Bitbang DShot (dshot_bitbang = ON/AUTO) is not checked.")
    return banks


# FIX-029: output/protocol matrix. Each configuration assigns a rate class to outputs.
# Hardware rule: every output on one timer shares one rate class (one prescaler/period per timer).
# ESC = main/tail ESC PWM; SERVO = swash rate; TAIL = tail-servo rate (independent); DSHOT = DShot.
SWASH3 = {"M5": "SERVO", "M6": "SERVO", "M7": "SERVO"}
SWASH4 = {**SWASH3, "M8": "SERVO"}
CONFIGS = (
    ("Heli H3 swash + motor tail", "heli3", {"M1": "ESC", **SWASH3, "M8": "ESC"}, False),
    ("Heli H3 swash + servo tail", "heli3", {"M1": "ESC", **SWASH3, "M8": "TAIL"}, False),
    ("Heli H3 + bidir DShot main ESC", "heli3", {"M1": "DSHOT", **SWASH3, "M8": "TAIL"}, True),
    ("Heli H4 swash + motor tail", "heli4", {"M1": "ESC", "M2": "ESC", **SWASH4}, False),
    ("Heli H4 swash + servo tail", "heli4", {"M1": "ESC", "M2": "TAIL", **SWASH4}, False),
    ("Quad DShot M1-M4", "multi", {f"M{i}": "DSHOT" for i in range(1, 5)}, False),
    ("Hex DShot M1-M6", "multi", {f"M{i}": "DSHOT" for i in range(1, 7)}, False),
    ("Octo DShot M1-M8", "multi", {f"M{i}": "DSHOT" for i in range(1, 9)}, False),
    ("Quad bidir DShot M1-M4", "multi", {f"M{i}": "DSHOT" for i in range(1, 5)}, True),
    ("Hex bidir DShot M1-M6", "multi", {f"M{i}": "DSHOT" for i in range(1, 7)}, True),
    ("Octo bidir DShot M1-M8", "multi", {f"M{i}": "DSHOT" for i in range(1, 9)}, True),
)
# Firmware capabilities at the pinned upstream commits (sources in firmware/README.md, FIX-029 section).
CAPS = {
    "Rotorflight": {"heli3": "YES", "heli4": "COND: no 4-servo swash type; SWASH_TYPE_THRU + custom mixer rules",
                    "multi": "NO: helicopter-only mixer", "dshot": "channel", "bidir": "channel"},
    "ArduPilot": {"heli3": "YES", "heli4": "YES", "multi": "YES", "dshot": "bank", "bidir": "flag"},
    "INAV": {"heli3": "NO: no helicopter mixer", "heli4": "NO: no helicopter mixer", "multi": "YES",
             "dshot": "channel", "bidir": "NO: 8.0.1 has no bidirectional DShot"},
    "Betaflight": {"heli3": "NO: no helicopter mixer (use Rotorflight)", "heli4": "NO: no helicopter mixer",
                   "multi": "YES", "dshot": "channel", "bidir": "channel"},
}
# Expected verdict letters (Y = YES, C = CONDITIONAL, N = NO), one per configuration, in CONFIGS order.
EXPECTED_MATRIX = {
    "Rotorflight": "YCCCNNNNNNN",
    "ArduPilot":   "YYYYCYYYNNN",
    "INAV":        "NNNNNYYYNNN",
    "Betaflight":  "NNNNNYYYYYY",
}
# Timer usage flag a plan rate class needs (checked only where the target fixes TIM_USE flags).
REQUIRED_USE = {"ESC": "MOTOR", "DSHOT": "MOTOR", "SERVO": "SERVO", "TAIL": "SERVO"}


def verdict(name, config, banks, bidir_ports):
    label, kind, plan, bidir = config
    capability = CAPS[name][kind]
    if capability.startswith("NO"):
        return capability
    timers = defaultdict(set)
    for port, rate in plan.items():
        require(port in banks, f"{name}: {port} has no timer in the target")
        timers[banks[port][0]].add(rate)
    mixed = {timer: rates for timer, rates in timers.items() if len(rates) > 1}
    notes = [] if capability == "YES" else [capability[6:]]
    # Targets with fixed TIM_USE flags (Rotorflight) derive default MOTOR/SERVO resources from them
    # (RF 118e9120 pg/motor.c:52, pg/servos.c:39 timerioTagGetByUsage). A plan that needs another use is a remap.
    remaps = [f"{port} {banks[port][2]}->{REQUIRED_USE[rate]}" for port, rate in plan.items()
              if len(banks[port]) > 2 and banks[port][2] in ("MOTOR", "SERVO", "NONE")
              and banks[port][2] != REQUIRED_USE[rate]]
    if remaps:
        notes.append("resource remap " + ", ".join(remaps))
    if mixed:
        timer, rates = next(iter(mixed.items()))
        if name == "ArduPilot":
            notes.append(f"{timer} carries {'+'.join(sorted(rates))}: one rate per timer, main ESC must accept it")
        else:
            return f"NO: {timer} would carry {'+'.join(sorted(rates))}; one rate per timer"
    dshot = [port for port, rate in plan.items() if rate == "DSHOT"]
    if dshot:
        if CAPS[name]["dshot"] == "channel":
            streams = [banks[port][1] for port in dshot]
            if any(option < 0 for option in streams) or len(set(streams)) != len(streams):
                return "NO: DShot output without a unique channel DMA stream"
        # "bank": ArduPilot() already required a generated TIMx_UP stream for every PWM timer.
    if bidir:
        if CAPS[name]["bidir"].startswith("NO"):
            return CAPS[name]["bidir"]
        if CAPS[name]["bidir"] == "flag" and not set(dshot) <= bidir_ports:
            missing = ", ".join(sorted(set(dshot) - bidir_ports))
            return f"NO: hwdef has BIDIR only on {', '.join(sorted(bidir_ports))} (needs {missing})"
    return ("COND: " + "; ".join(notes)) if notes else "YES"


def protocol_matrix(boards):
    print("\nFIX-029 output/protocol matrix (static; Y = YES, C = CONDITIONAL, N = NO)")
    print("Rule: one rate class per timer. TIM1 = M1-M4, TIM4 = M5-M7, TIM2 = M8 (see tables above).")
    failures = []
    for name, (banks, bidir_ports) in boards.items():
        print(f"\n{name}")
        letters = ""
        for config in CONFIGS:
            result = verdict(name, config, banks, bidir_ports)
            letters += result[0]
            print(f"  {config[0]:<32} {result}")
        if letters != EXPECTED_MATRIX[name]:
            failures.append(f"{name}: matrix {letters} differs from documented {EXPECTED_MATRIX[name]}")
    for failure in failures:
        print(f"FAIL: {failure}")
    require(not failures, "output/protocol matrix changed; update firmware/README.md and EXPECTED_MATRIX")
    print("\nPASS: matrix matches the documented FIX-029 table in firmware/README.md.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ap-hwdef", type=Path, default=ROOT / "check/ref/ardupilot-generated-hwdef.h")
    parser.add_argument("--betaflight-timers", type=Path, default=ROOT / "check/ref/betaflight-timer_stm32h7xx.c")
    parser.add_argument("--betaflight", type=Path,
                        default=REV_C / "firmware/betaflight/FC01REVC/config.h")
    parser.add_argument("--gcc", help=f"pinned arm-none-eabi-gcc.exe (xPack 10.3.1-2.3); default: ${GCC_ENV}")
    args = parser.parse_args()
    print("AF: ST DS12110 Rev 11 Table 10. DMAMUX1: ST RM0433 Rev 9 Table 124.")
    print("Rate groups are the reference installation. M1-M4 share TIM1 intentionally.")
    print("M5-M7 share TIM4 at 333 Hz. M8 has an independent tail timebase on TIM2.")
    print("TIM3 (beeper) and TIM5 (RPM, when enabled) are independent of the motor timers.")
    try:
        import os
        global _GCC
        _GCC = validate_gcc(args.gcc or os.environ.get(GCC_ENV))
        print("Required defines: effective values from xPack arm-none-eabi-gcc 10.3.1-2.3 -E -dM "
              f"(driver SHA-256 {GCC_PINNED['arm-none-eabi-gcc.exe'][:16]}..., cc1 {GCC_PINNED['cc1.exe'][:16]}...).")
        self_test(args.betaflight_timers)
        boards = {"Rotorflight": (c_target("Rotorflight"), set())}
        boards["ArduPilot"] = ardupilot(args.ap_hwdef)
        boards["INAV"] = (c_target("INAV"), set())
        boards["Betaflight"] = (betaflight(args.betaflight, args.betaflight_timers), set())
        protocol_matrix(boards)
    except (OSError, ValueError, KeyError, TypeError, IndexError) as error:
        print(f"FAIL: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
