"""Audit FC01 Rev C timer channels, rate groups and DMA allocations."""
import argparse
from collections import defaultdict
from pathlib import Path
import re
import sys

from calc_pins import REV_C, ROOT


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


# ---- Pinned inputs (WP07-VF-12/14/15/16, coordinator decision round 7) ----
# No check in this file models every way C source can change a value: a local #include, a nested macro or a compiler
# macro can make the real build differ from what is read here. So the audited files are pinned: LF-normalised SHA-256
# of content that was preprocessed with each firmware's own build flags and compared row by row with this check's
# output (records/WP07/w5r7). The ArduPilot definitions are pinned to their audited source bytes. To change a pinned file follow "Changing a pinned file" in firmware/README.md.
# There is no option or environment variable that skips or updates the pins.
PINS = {
    "betaflight/FC01REVC/config.h": "5796e4dea58f7fe746dd103cec00e032c3b4902c7768b2bd46145b6b5f85ddb2",
    "rotorflight/FC01REVC/target.h": "12794450eda0862b1c07217305f742f6a4801e4c5a8c9830f370dcc58d05f777",
    "rotorflight/FC01REVC/target.c": "f4a869784aca33f0c2f638e729bc8ea90a11e8bc1eeb5977e4daa2334bd8aaf8",
    "rotorflight/FC01REVC/config.c": "9b5ed3c419f2868359acd38df52cb851e46b5b369396a9c3d7951217a188ec15",
    "rotorflight/FC01REVC/target.mk": "a61b7797f6fb60b5b2c91843bbb219c9fa50958f589a7dbf7d5861136dc6acaa",
    "inav/FC01REVC/target.h": "852ae99499f2b2f5e041775f85475feeb45a003a83e9c791ff9794b8d7b6082c",
    "inav/FC01REVC/target.c": "13542cc9971fa7ac9d38069b49e4cc681f0cc100adb2b1f1be150fe126c21601",
    "inav/FC01REVC/config.c": "d55516e85ddc4dae19bee56e33350ba9ee07e0737b8ad0c37ba58dfc10e6b914",
    "inav/FC01REVC/CMakeLists.txt": "ec2a9d5987ddbea67096d6d6ff4f9d468662aa01845741254b1da46640d88946",
    "check/ref/ardupilot-generated-hwdef.h": "1c3fb4a89fe205226eccf91e5a48dca81174ee9c59e9529b6d9b60cc8a0db4ee",
    "ardupilot/FC01REVC/hwdef.dat": "9db5659f35a8a00c00464702a0832275d61182ded85cfb07ef6cd9c4812d859c",
    "ardupilot/FC01REVC/hwdef-bl.dat": "6b74c2ef0a1528103e2d90be564e0f7067f880dc19011a2c689b7671fda5f4a5",
    "check/ref/betaflight-timer_stm32h7xx.c": "4219553a96e5eb88bfebd87da7cfc1bcb6c4b8b18d3aa295ebda65a17da12b58",
}
# Every file in these folders is copied into the firmware tree and is on the compiler's include path, so a file that
# is not pinned (for example a local platform.h) is refused too. Only this README, which no build reads, is exempt.
PINNED_FOLDERS = ("betaflight/FC01REVC", "rotorflight/FC01REVC", "inav/FC01REVC", "ardupilot/FC01REVC")
UNPINNED = {"betaflight/FC01REVC/README.md"}
ARDUPILOT_HWDEF = "check/ref/ardupilot-generated-hwdef.h"
BETAFLIGHT_CONFIG = "betaflight/FC01REVC/config.h"
BETAFLIGHT_TIMERS = "check/ref/betaflight-timer_stm32h7xx.c"


def require_pins(root, betaflight=None, upstream=None, ap_hwdef=None):
    """Fail unless every audited file is byte-identical (after CRLF -> LF) to the content that was audited.

    The command line can name alternate paths for the files actually read. They must
    match the same pins, in addition to the files under `root`.
    """
    import hashlib
    files = [(name, Path(root) / name) for name in PINS]
    overrides = ((BETAFLIGHT_CONFIG, betaflight), (BETAFLIGHT_TIMERS, upstream), (ARDUPILOT_HWDEF, ap_hwdef))
    files.extend((name, Path(path)) for name, path in overrides if path is not None)
    problems = []
    for name, path in files:
        if not path.is_file():
            problems.append(f"{path} is missing")
            continue
        digest = hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()
        if digest != PINS[name]:
            problems.append(f"{path} changed (LF SHA-256 {digest}, pinned {PINS[name]})")
    for folder in PINNED_FOLDERS:
        for path in sorted((Path(root) / folder).rglob("*")):
            name = path.relative_to(root).as_posix()
            if not path.is_dir() and name not in PINS and name not in UNPINNED:
                problems.append(f"{path} is not a pinned file")
    require(not problems, "pinned input: " + "; ".join(problems) +
            '. Must be re-audited: see "Changing a pinned file" in firmware/README.md')
    return len(PINS)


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
# Language mode as in the Betaflight 4.5.2 and Rotorflight 4.6.0 builds (Makefile CFLAGS -std=gnu17): trigraphs off,
# digraphs on. Variables that could make the driver load another cc1 or extra headers are removed from its environment.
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


def require_no_conditionals(path):
    """Hard rule (WP07-VF-12/13): an audited target file contains no conditional directive of any kind.

    Detected by the pinned GCC itself, so comments, line splicing and digraphs count as the compiler sees them.
    Every physical-line prefix of the file is written to its own header and one `gcc -M -MG` run #includes them
    all. GCC checks conditional balance per file, so a prefix that ends after the line opening a conditional
    group reports "unterminated #if/#ifdef/#ifndef/#elif/#else" at that line. Every group's opening directive
    ends on an earlier physical line than its #endif, so every group is caught. The whole file must also
    preprocess without any error (no stray #else/#endif). -MG keeps missing #include files from stopping GCC.
    The file name in GCC's message is not trusted: a #line directive or a linemarker can change it, so any
    "unterminated #..." message fails the file, and so does a run that stopped early.
    """
    import subprocess
    import tempfile
    require(_GCC is not None, "compiler not validated")
    data = Path(path).read_bytes()
    lines = data.splitlines(keepends=True)
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "whole.h").write_bytes(data)
        driver = []
        for count in range(1, len(lines) + 1):
            (folder / f"p{count:05d}.h").write_bytes(b"".join(lines[:count]))
            driver.append(f'#include "p{count:05d}.h"\n')
        (folder / "driver.c").write_text("".join(driver))
        # "-I ." only gives <...> includes a search path, so -MG can treat a missing one as generated.
        base = [str(_GCC), "-M", "-MG", "-nostdinc", "-undef", "-std=gnu17", "-I", ".", "-x", "c", "-o", "deps.txt"]
        whole = subprocess.run(base + ["whole.h"], cwd=folder, capture_output=True, text=True, errors="replace",
                               env=gcc_env())
        require(whole.returncode == 0 and "error:" not in whole.stderr,
                f"{Path(path).name}: gcc reports an error: {whole.stderr.strip()[:200]}")
        scan = subprocess.run(base + ["driver.c"], cwd=folder, capture_output=True, text=True, errors="replace",
                              env=gcc_env())
    open_lines = sorted({int(number) for number in re.findall(r":(\d+)(?::\d+)?: error: unterminated #", scan.stderr)})
    require("unterminated #" not in scan.stderr,
            f"{Path(path).name}: preprocessor conditional opened at line(s) "
            f"{', '.join(map(str, open_lines)) or 'UNKNOWN'}; conditionals are not allowed in audited files")
    require("fatal error" not in scan.stderr and "compilation terminated" not in scan.stderr,
            f"{Path(path).name}: gcc stopped before the conditional scan finished: {scan.stderr.strip()[-200:]}")
    return len(lines)


def gcc_macros(path):
    """Macros in effect after preprocessing `path` alone: name -> replacement text (object-like macros only).

    The file must first pass require_no_conditionals(). That alone does not make -undef equal to the real build: a
    local #include or a pasted compiler macro can still differ (WP07-VF-14/16). The pins close that gap, because
    the pinned content was compared with the real build flags (require_pins).
    """
    import subprocess
    require_no_conditionals(path)
    run = subprocess.run([str(_GCC), "-E", "-dM", "-undef", "-nostdinc", "-x", "c", "-std=gnu17", str(path)],
                         capture_output=True, text=True, env=gcc_env())
    require(run.returncode == 0, f"gcc -E -dM {Path(path).name} exit {run.returncode}: {run.stderr.strip()[:200]}")
    macros = {}
    for line in run.stdout.splitlines():
        match = re.match(r"#define (\w+)(?: (.*))?$", line)
        if match:
            macros[match[1]] = match[2] if match[2] is not None else ""
    return macros


def gcc_code(path):
    """Lines of `path` as the compiler sees them (gcc -E -P), for the timer tables in target.c (WP07-VF-13).

    The file must pass require_no_conditionals(). Its #include files are replaced by empty stubs: the names come
    from GCC's own `-M -MG` dependency list, so DEF_TIM(...) stays unexpanded and is read from the token stream
    GCC produces (comments removed, lines spliced).
    """
    import subprocess
    import tempfile
    require_no_conditionals(path)
    with tempfile.TemporaryDirectory() as folder:
        folder = Path(folder)
        (folder / "target.c").write_bytes(Path(path).read_bytes())
        (folder / "stubs").mkdir()  # must exist: GCC drops a missing -I directory
        deps = subprocess.run([str(_GCC), "-M", "-MG", "-nostdinc", "-undef", "-std=gnu17", "-I", "stubs", "-x", "c",
                               "target.c"],
                              cwd=folder, capture_output=True, text=True, env=gcc_env())
        require(deps.returncode == 0, f"gcc -M -MG {Path(path).name} exit {deps.returncode}")
        names = deps.stdout.replace("\\\n", " ").split(":", 1)[1].split()
        for name in names:
            if name == "target.c":
                continue
            require(not Path(name).is_absolute() and ".." not in Path(name).parts, f"unexpected include {name}")
            stub = folder / "stubs" / name
            stub.parent.mkdir(parents=True, exist_ok=True)
            stub.write_text("")
        run = subprocess.run([str(_GCC), "-E", "-P", "-undef", "-nostdinc", "-std=gnu17", "-x", "c", "-I", "stubs",
                              "target.c"], cwd=folder, capture_output=True, text=True, env=gcc_env())
    require(run.returncode == 0, f"gcc -E {Path(path).name} exit {run.returncode}: {run.stderr.strip()[:200]}")
    return run.stdout.splitlines()


def require_define(macros, name, value, message):
    require(name in macros, f"{message}: {name} is not defined after preprocessing")
    require(macros[name] == value, f"{message}: {name} expands to {macros[name]!r}")


def pin_self_test():
    """WP07-VF-14/15/16 variants and a one-byte change, removal or addition of a file must all fail require_pins()."""
    import shutil
    import tempfile
    off = r"(?m)^#define DEFAULT_DSHOT_BITBANG\b.*$"
    row = r"(?m)^.*DEF_TIM\(TIM2, CH1, PA15.*$"
    paste = "#define SEL_(v) SEL_##v\n#define SEL(v) SEL_(v)\n#define SEL___GNUC__\n"
    pop = '_Pragma("pop_macro(\\"DEFAULT_DSHOT_BITBANG\\")")'
    auto = "#define DEFAULT_DSHOT_BITBANG DSHOT_BITBANG_AUTO\n"
    config, rf_target = BETAFLIGHT_CONFIG, "rotorflight/FC01REVC/target.c"
    variants = {  # label -> (file, pattern, replacement of the matched text)
        "VF-14 config.h local #include": (config, off, lambda t: '#include "dshot_opts.h"'),
        "VF-14 Rotorflight target.c local #include":
            (rf_target, r'(?m)^#include "drivers/timer_def.h"$', lambda t: t + '\n#include "opts.h"'),
        "VF-15 t1 helper macro in TIMER_PIN_MAPPING":
            (config, r"#define TIMER_PIN_MAPPING\b(?:.*\\\n)*.*",
             lambda t: "#define M8_MAP TIMER_PIN_MAP( 7, PA15, 1, 6)\n" + t + " \\\n    M8_MAP"),
        "VF-15 t2 redefined pin": (config, r"(?m)^#define TIMER_PIN_MAPPING\b", lambda t: "#define PA15 PB3\n" + t),
        "VF-16 x1 #pragma push_macro and pasted pop_macro":
            (config, off, lambda t: auto + '#pragma push_macro("DEFAULT_DSHOT_BITBANG")\n#undef DEFAULT_DSHOT_BITBANG\n' +
             t + "\n" + paste + f"#define SEL_10 {pop}\nSEL(__GNUC__)"),
        "VF-16 x2 _Pragma only":
            (config, off, lambda t: auto + pop.replace("pop_", "push_") + "\n" + t + "\n" + paste +
             f"#define SEL_10 {pop}\nSEL(__GNUC__)"),
        "VF-16 Rotorflight M8 row selected by __GNUC__":
            (rf_target, row, lambda t: "    ROW(__GNUC__)"),
    }
    runs = 0

    def must_fail(label, root, expect, **files):
        nonlocal runs
        try:
            require_pins(root, **files)
        except ValueError as error:
            require(expect in str(error) and "re-audited" in str(error),
                    f"self-test: {label} failed for another reason: {error}")
            runs += 1
            return
        raise ValueError(f"self-test: {label} passed the pin check")

    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for name in PINS:
            (root / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, root / name)
        require_pins(root)  # an unchanged copy passes
        for name in PINS:
            path, original = root / name, (ROOT / name).read_bytes()
            middle = len(original) // 2
            while original[middle:middle + 1] in b"\r\n":
                middle += 1
            for how, data in (("one byte changed", original[:middle] + bytes([original[middle] ^ 1]) + original[middle + 1:]),
                              ("one byte appended", original + b" ")):
                path.write_bytes(data)
                must_fail(f"{name} {how}", root, f"{path} changed")
            path.unlink()
            must_fail(f"{name} removed", root, f"{path} is missing")
            path.write_bytes(original)
        for label, (name, pattern, change) in variants.items():
            path, original = root / name, (ROOT / name).read_bytes()
            text, count = re.subn(pattern, lambda m: change(m[0]), original.decode().replace("\r\n", "\n"))
            require(count == 1, f"self-test: {label}: pattern found {count} times")
            if label.endswith("selected by __GNUC__"):
                text = text.replace("const timerHardware_t", "#define ROW_(v) ROW_##v\n#define ROW(v) ROW_(v)\n"
                                    "#define ROW___GNUC__ DEF_TIM(TIM2, CH1, PA15, TIM_USE_MOTOR,  0, 7, 13),\n"
                                    "#define ROW_9 DEF_TIM(TIM2, CH1, PA15, TIM_USE_MOTOR,  0, 6, 13),\n"
                                    "const timerHardware_t", 1)
            path.write_bytes(text.encode())
            must_fail(label, root, f"{path} changed")
            if name == config:  # the same file given with --betaflight
                path.write_bytes(original)
                other = root / "variant.h"
                other.write_bytes(text.encode())
                must_fail(label + " via --betaflight", root, f"{other} changed", betaflight=other)
            path.write_bytes(original)
        for pinned_folder in PINNED_FOLDERS:
            extra = root / pinned_folder / "platform.h"
            extra.write_bytes(b"")
            must_fail(f"extra file in {pinned_folder}", root, f"{extra} is not a pinned file")
            extra.unlink()
        ap_override = root / "ap-hwdef-override.h"
        ap_override.write_bytes((root / ARDUPILOT_HWDEF).read_bytes())
        require_pins(root, ap_hwdef=ap_override)
        with ap_override.open("ab") as f:
            f.write(b" ")
        must_fail("changed --ap-hwdef input", root, f"{ap_override} changed", ap_hwdef=ap_override)
        require_pins(root)  # default inputs restored
    print(f"PASS pin self-test: {len(PINS)} pinned files; {runs} changed inputs fail (one byte changed, one byte "
          "appended or file removed for each file; VF-14, VF-15 and VF-16 variants; unpinned file in a target folder).")


def self_test(upstream):
    """Verifier variants (WP07-VF-06..13) and earlier cases through the GCC path. Each must give the stated verdict."""
    import contextlib
    import io
    import shutil
    import tempfile
    name, value = "DEFAULT_DSHOT_BITBANG", "DSHOT_BITBANG_OFF"
    good = f"#define {name}  {value}  // note\n"
    cases = {  # case -> (text, accepted?)
        "plain": (good, True),
        "spliced value": (f"#define {name} \\\n  {value}\n", True),
        "spliced keyword": (f"#def\\\nine {name} {value}\n", True),
        "comment between tokens": (f"#define /* x */ {name} {value}\n", True),
        "#if 0 only inside a block comment": ("/*\n#if 0\n*/\n" + good + "/* #endif */\n", True),
        "#pragma once": ("#pragma once\n" + good, True),
        "trigraph ??=if 0 (not a directive in gnu17, as in the -std=gnu17 BF/RF builds)": ("??=if 0\n" + good + "??=endif\n", True),
        "#include in a required-define header (cannot be evaluated alone)": ('#include "x.h"\n' + good, False),
        "#ifndef guard (rejected since round 6)": (f"#ifndef {name}\n" + good + "#endif\n", False),
        "#elif 1 branch (rejected since round 6)": ("#if 0\n#elif 1\n" + good + "#endif\n", False),
        "#if 1 wrapper": ("#if 1\n" + good + "#endif\n", False),
        "VF-12 m1 #ifndef __GNUC__": ("#ifndef __GNUC__\n" + good + "#endif\n", False),
        "VF-12 m2 #ifndef STM32H743xx": ("#ifndef STM32H743xx\n" + good + "#endif\n", False),
        "VF-12 m3 #if !defined(USE_DSHOT)": ("#if !defined(USE_DSHOT)\n" + good + "#endif\n", False),
        "VF-12 m4 #if defined(__arm__) AUTO #else OFF":
            (f"#if defined(__arm__)\n#define {name} DSHOT_BITBANG_AUTO\n#else\n" + good + "#endif\n", False),
        "unrelated #ifdef elsewhere": ("#ifdef FOO\n#define BAR 1\n#endif\n" + good, False),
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
        "unbalanced #if": ("#if 0\n" + good, False),
        "stray #endif": (good + "#endif\n", False),
        "spliced wrong value": (f"#define {name} \\\n  DSHOT_BITBANG_AUTO\n", False),
        "spliced #if 0/#endif (VF-08)": ("#i\\\nf 0\n" + good + "#end\\\nif\n", False),
        "spliced #if 1/#endif": ("#i\\\nf 1\n" + good + "#end\\\nif\n", False),
        "spliced #if 0, blank after backslash": ("#if \\ \n 0\n" + good + "#endif\n", False),
        "spliced line comment": ("// note \\\n" + good, False),
        "comment inside keyword": (f"#de/**/fine {name} {value}\n", False),
        "VF-09 // /* around spliced #if 0": ("// /*\n#i\\\nf 0\n// */\n" + good + "// /*\n#end\\\nif\n// */\n", False),
        "VF-09 // /* around #if 0": ("// /*\n#if 0\n// */\n" + good + "// /*\n#endif\n// */\n", False),
        "VF-09 multiline comment after #": ("# /* text\n*/ if 0\n" + good + "# /* text\n*/ endif\n", False),
        "VF-10 digraph %:if 0": ("%:if 0\n" + good + "%:endif\n", False),
        "VF-10 digraph %:if 1": ("%:if 1\n" + good + "%:endif\n", False),
        "#if after a #line rename": ('#line 1 "other.h"\n#if defined(__arm__)\n' + good + "#endif\n", False),
        "#if after a linemarker rename": ('# 1 "other.h"\n#if defined(__arm__)\n' + good + "#endif\n", False),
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
    # End to end: each mutation of a shipped target file must make the full audit of that target fail.
    shipped = (REV_C / "firmware/betaflight/FC01REVC/config.h").read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
    wrap = {
        "commented out": lambda line: "// " + line,
        "inside #if 0": lambda line: "#if 0\n" + line + "\n#endif",
        "inside #if 1": lambda line: "#if 1\n" + line + "\n#endif",
        "inside spliced #if 0": lambda line: "#i\\\nf 0\n" + line + "\n#end\\\nif",
        "VF-09 comment-wrapped spliced #if 0": lambda line: "// /*\n#i\\\nf 0\n// */\n" + line + "\n// /*\n#end\\\nif\n// */",
        "VF-10 digraph #if 0": lambda line: "%:if 0\n" + line + "\n%:endif",
        "VF-12 #ifndef STM32H743xx": lambda line: "#ifndef STM32H743xx\n" + line + "\n#endif",
        "VF-12 #if defined(__arm__) AUTO #else":
            lambda line: "#if defined(__arm__)\n" + re.sub(r"\b(\w+_OFF)\b", "AUTO", line) + "\n#else\n" + line + "\n#endif",
    }
    runs = 0

    def must_fail(label, call, expect):
        nonlocal runs
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                call()
        except ValueError as error:
            require(expect in str(error), f"self-test: {label} failed for another reason: {error}")
            runs += 1
            return
        raise ValueError(f"self-test: {label} passed")

    def bf_variant(text):
        def call():
            with tempfile.TemporaryDirectory() as folder:
                path = Path(folder) / "config.h"
                path.write_bytes(text.encode())
                betaflight(path, upstream, quiet=True)
        return call

    for define in ("DEFAULT_DSHOT_BITBANG", "DEFAULT_DSHOT_BURST"):
        for how, mutate in wrap.items():
            mutated, count = re.subn(rf"(?m)^[ \t]*#define[ \t]+{define}\b.*$", lambda m: mutate(m[0]), shipped)
            require(count == 1, f"self-test: shipped config.h has {count} lines defining {define}")
            must_fail(f"config.h with {define} {how}", bf_variant(mutated),
                      "is not defined" if how == "commented out" else "conditional opened")
        stripped = re.sub(rf"(?m)^[ \t]*#define[ \t]+{define}\b.*\n", "", shipped).rstrip("\n")
        final = "DSHOT_BITBANG_OFF" if define.endswith("BITBANG") else "DSHOT_DMAR_OFF"
        must_fail(f"config.h with {define} VF-11 final backslash", bf_variant(stripped + f"\n#define {define} {final}\\"),
                  "expands to")
    # VF-13: the Betaflight timer table wrapped in #if 0 (and in #if 1).
    table = re.search(r"(?m)^#define TIMER_PIN_MAPPING\b(?:.*\\\n)*.*$", shipped)
    require(table is not None, "self-test: TIMER_PIN_MAPPING not found in shipped config.h")
    for guard in ("0", "1"):
        must_fail(f"config.h TIMER_PIN_MAPPING inside #if {guard}", bf_variant(
            shipped.replace(table[0], f"#if {guard}\n" + table[0] + "\n#endif")), "conditional opened")
    must_fail("config.h TIMER_PIN_MAPPING commented out", bf_variant(shipped.replace(table[0], "/*\n" + table[0] + "\n*/")),
              "TIMER_PIN_MAPPING not defined")
    # VF-12/13 on Rotorflight: target.c M8 DEF_TIM line and a target.h define wrapped in conditionals.
    rf_source = ROOT / "rotorflight" / "FC01REVC"

    def rf_variant(file_name, pattern, mutate):
        def call():
            with tempfile.TemporaryDirectory() as folder:
                copy = Path(folder) / "FC01REVC"
                shutil.copytree(rf_source, copy)
                text = (copy / file_name).read_bytes().decode("utf-8-sig").replace("\r\n", "\n")
                mutated, count = re.subn(pattern, lambda m: mutate(m[0]), text, count=1, flags=re.M)
                require(count == 1, f"self-test: pattern not found in Rotorflight {file_name}")
                (copy / file_name).write_bytes(mutated.encode())
                c_target("Rotorflight", folder=copy)
        return call

    must_fail("RF target.c M8 DEF_TIM inside #if 0",
              rf_variant("target.c", r"^.*DEF_TIM\(TIM2, CH1, PA15.*$", lambda line: "#if 0\n" + line + "\n#endif"),
              "conditional opened")
    must_fail("RF target.c M8 DEF_TIM inside #if 1",
              rf_variant("target.c", r"^.*DEF_TIM\(TIM2, CH1, PA15.*$", lambda line: "#if 1\n" + line + "\n#endif"),
              "conditional opened")
    must_fail("RF target.c M8 DEF_TIM inside #if 1 after a #line rename",
              rf_variant("target.c", r"^.*DEF_TIM\(TIM2, CH1, PA15.*$",
                         lambda line: '#line 1 "other.c"\n#if 1\n' + line + "\n#endif"), "conditional opened")
    must_fail("RF target.c M8 DEF_TIM in a block comment",
              rf_variant("target.c", r"^.*DEF_TIM\(TIM2, CH1, PA15.*$", lambda line: "/* " + line.replace("*/", "") + " */"),
              "timer usage flags changed")
    must_fail("RF target.h DSHOT_BITBANG_DEFAULT inside #ifndef __GNUC__",
              rf_variant("target.h", r"^#define DSHOT_BITBANG_DEFAULT.*$", lambda line: "#ifndef __GNUC__\n" + line + "\n#endif"),
              "conditional opened")
    accepted = sum(1 for _, ok in cases.values() if ok)
    print(f"PASS self-test (GCC path): {accepted} accepted and {len(cases) - accepted} rejected header variants as "
          f"expected; {runs} end-to-end mutations of the shipped Betaflight and Rotorflight files fail "
          "(VF-07..13 forms incl. conditionals of any kind, comments, splices, digraphs, timer tables).")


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


def c_target(name, folder=None):
    path = (folder or ROOT / name.lower() / "FC01REVC") / "target.c"
    # Timer table from the compiler's view of target.c (no conditionals allowed; WP07-VF-13).
    matches = [match for line in gcc_code(path) if (match := C_TIMER.search(line))]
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
    macros = gcc_macros(config)  # no conditionals allowed; effective values from the pinned GCC (WP07-VF-07..13)
    require("TIMER_PIN_MAPPING" in macros, "Betaflight TIMER_PIN_MAPPING not defined after preprocessing")
    text = macros["TIMER_PIN_MAPPING"]  # timer table as GCC sees it, not the raw file text (WP07-VF-13)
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
    parser.add_argument("--ap-hwdef", type=Path, default=ROOT / ARDUPILOT_HWDEF)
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
        count = require_pins(ROOT, args.betaflight, args.betaflight_timers, args.ap_hwdef)  # first: nothing else runs on changed inputs
        print(f"PASS pins: {count} audited files match their pinned SHA-256.")
        pin_self_test()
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
