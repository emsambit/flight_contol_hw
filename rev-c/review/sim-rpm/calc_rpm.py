"""Generate and run FC01 RPM input cases with the ngspice shared library."""

import argparse
import csv
import ctypes
import gzip
import os
from pathlib import Path


ROOT = Path(__file__).resolve().parent
VDD = 3.3
FREQ = 10_000
PERIOD = 1 / FREQ
SERIES_R = 8_200
PORT_VECTORS = (
    "time", "v(stim)", "v(rpm_in)", "v(rpm)", "i(vpad)", "i(vz)",
    "i(vfilter)", "i(vinj)", "i(vrail)", "i(vleak)",
)

# Reverse curve approximations, replaced independently for corner sensitivity.
# The Zener curve is anchored at 3.0 V / 50 uA. Other points are a model,
# not tabulated production limits. The input clamp is a stress surrogate.
ZENER = (
    (0.0, 0), (1.0, 0.3e-6), (2.0, 2e-6), (2.4, 8e-6),
    (2.7, 20e-6), (3.0, 50e-6), (3.20, 200e-6),
    (3.46, 1e-3), (3.75, 5e-3), (4.04, 10e-3),
)


def spice_pwl(expression, points):
    pairs = ", ".join(f"{x:.8g}, {y:.8g}" for x, y in points)
    return f"pwl(max(0, {expression}), {pairs})"


def make_deck(name, kind, level, *, powered=True, rpu=40_000, zshift=0,
              pad_cap=141e-12, z_cap=150e-12, noise=False, prebias=None,
              filter_cap=100e-12, output_r=25, release_us=50, alternate_pad=False,
              zener_curve=ZENER, zener_forward=False, smf_pad=False,
              external_pullup=None, sink_volts=0):
    supply = VDD if powered else 0
    pullup = rpu if powered else 1e13
    leakage = 0.25e-6 if powered else 0
    zcurve = [(x + zshift if x > 0 else x, y) for x, y in zener_curve]
    pad_reverse = [(0, 0), (9, 1e-6), (12.2, 1e-3), (14.5, 1), (17, 10), (18, 20)]
    pad_forward = [(0, 0), (.45, .01), (.72, .1), (1.0, 1), (1.35, 15)]
    if alternate_pad:
        pad_reverse = [(0, 0), (12, 1e-6), (15.75, 1e-3), (19, 5), (25, 15)]
    if smf_pad:
        # Littelfuse SMF pp. 1–2. Note 4 doubles the bidirectional leakage limit.
        pad_reverse = [(0, 0), (9, 5e-6), (10, 1e-3), (15.4, 13)]
        pad_forward = pad_reverse
    if kind == "esd":
        # Stressed directly at the solder pad, with no intervening lead.
        # Precharge the gun and, if requested, set the pin's pre-strike bias.
        source = [
            f"Vstim stim 0 {prebias or 0}",
            "Rbias stim rpm_in 1meg",
            f"Vcharge charge 0 {level:g}",
            "Vpre pre 0 PULSE(1 0 96n 0.8n 0.8n 2u 4u)",
            "Spre charge gun pre 0 contactsw",
            "Cgun gun 0 150p",
            "Rgun gun contact 330",
            "Vtrigger trigger 0 PULSE(0 1 100n 0.8n 0.8n 2u 4u)",
            "Sgun contact rpm_in trigger 0 contactsw",
            ".model contactsw SW(Ron=0.01 Roff=1e14 Vt=0.5 Vh=0)",
        ]
        if prebias is not None:
            source[1:2] = ["Rbias stim srcbias 25", "Sbias srcbias rpm_in pre 0 contactsw"]
        analysis = ".tran 0.2n 1u 0 0.2n"
    else:
        source = [f"Rsrc stim near {output_r}", "Llead near rpm_in 400n",
                  "Clead rpm_in 0 40p"]
        if kind == "push":
            source.insert(0, f"Vstim stim 0 PULSE(0 {level} 10u 20n 20n 49.98u 100u)")
        elif kind == "open":
            source[0:1] = [
                f"Vstim stim 0 PULSE(0 1 10u 20n 20n {99.98-release_us:g}u 100u)",
                "Sesc near sink stim 0 escsw",
                f"Vsink sink 0 {sink_volts:g}",
                f".model escsw SW(Ron={output_r} Roff=1e10 Vt=0.5 Vh=0)",
            ]
        else:
            source.insert(0, f"Vstim stim 0 {level}")
        if noise:
            source += [
                "Vnoise noise_src 0 PULSE(0 8.4 14.13u 20n 20n 2u 7u)",
                "Rnoise noise_src aggressor 25",
                "Ccouple aggressor rpm_in 2p",
            ]
        analysis = ".tran 25n 500u 0 25n" if kind in ("push", "open") else ".tran 100n 100u"

    clamp = spice_pwl("-v(rpm)", [(0, 0), (.3, 0), (.65, .005), (1, .03)])
    pad_part = "SD12-7 alternative" if alternate_pad else "SD09-7"
    if smf_pad:
        pad_part = "Littelfuse SMF9.0CA"
    z_current = spice_pwl("v(z_j)", zcurve)
    if zener_forward:
        forward = [(0, 0), (.42, 10e-6), (.52, 100e-6), (.62, 1e-3), (.76, .01)]
        z_current += "-" + spice_pwl("-v(z_j)", forward)
    lines = [
        f"FC01 PA1 RPM stage: {name}",
        f"* Dpad {pad_part}. Dz BZX38450 series. Cf C0G.",
        "* B sources approximate conductive I-V; parallel C models charge.",
        "* Vx=0 senses branch current. RP models the enabled PA1 pull-up.",
        "* No positive MCU clamp. Negative clamp is an uncharacterized surrogate.",
        *source,
        f"Rseries rpm_in rpm {SERIES_R}",
        "Vpad rpm_in pad_j 0",
        f"Bpad pad_j 0 I={spice_pwl('v(pad_j)', pad_reverse)}"
        f"-{spice_pwl('-v(pad_j)', pad_forward)}",
        f"Cpad rpm_in 0 {pad_cap}",
        "Vz rpm z_j 0",
        f"Bz z_j 0 I={z_current}",
        f"Cz rpm 0 {z_cap}",
        "Vfilter rpm cap_j 0",
        f"Cfilter cap_j 0 {filter_cap}",
        "Cpa1 rpm 0 5p",
        "Vinj rpm inj 0",
        f"Binj inj 0 I=-{clamp}",
        "Vleak rpm leak 0",
        f"Bleak leak 0 I={leakage:g}*tanh(v(leak)/0.4)",
        f"Rp rpm vdd {pullup:g}",
        *([f"Rext rpm vdd {external_pullup:g}"] if external_pullup else []),
        f"Vrail vdd 0 {supply}",
        ".options method=gear reltol=1e-4 abstol=1e-11 vntol=1e-6",
        ".save " + " ".join(PORT_VECTORS[1:]),
        analysis,
        ".end",
    ]
    return lines


class Vector(ctypes.Structure):
    _fields_ = [
        ("name", ctypes.c_char_p), ("code", ctypes.c_int),
        ("flags", ctypes.c_short), ("real", ctypes.POINTER(ctypes.c_double)),
        ("complex", ctypes.c_void_p), ("size", ctypes.c_int),
    ]


class Spice:
    def __init__(self, path):
        path = path.resolve(strict=True)
        self.dll_dir = os.add_dll_directory(str(path.parent))
        self.dll = ctypes.CDLL(str(path))
        self.log = []
        callback = ctypes.CFUNCTYPE(ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_void_p)

        def log(message, _identifier, _data):
            self.log.append(message.decode(errors="replace"))
            return 0

        self.callback = callback(log)
        self.dll.ngSpice_Init.argtypes = [callback, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p,
                                        ctypes.c_void_p]
        self.dll.ngSpice_Circ.argtypes = [ctypes.POINTER(ctypes.c_char_p)]
        self.dll.ngSpice_Command.argtypes = [ctypes.c_char_p]
        self.dll.ngGet_Vec_Info.argtypes = [ctypes.c_char_p]
        self.dll.ngGet_Vec_Info.restype = ctypes.POINTER(Vector)
        code = self.dll.ngSpice_Init(self.callback, None, None, None, None, None, None)
        if code:
            raise RuntimeError(f"ngSpice_Init returned {code}")
        self.banner = "\n".join(self.log)

    def run(self, deck, end_time):
        self.dll.ngSpice_Command(b"destroy all")
        self.log.clear()
        source = (ctypes.c_char_p * (len(deck) + 1))(
            *(line.encode("ascii") for line in deck), None
        )
        if self.dll.ngSpice_Circ(source) or self.dll.ngSpice_Command(b"run"):
            raise RuntimeError("\n".join(self.log[-40:]))
        values = {}
        for name in PORT_VECTORS:
            ptr = self.dll.ngGet_Vec_Info(name.encode("ascii"))
            if not ptr or not ptr.contents.real:
                raise RuntimeError(f"Missing {name}\n" + "\n".join(self.log[-40:]))
            vector = ptr.contents
            values[name] = vector.real[:vector.size]
        if values["time"][-1] < 0.999 * end_time:
            raise RuntimeError("Transient incomplete\n" + "\n".join(self.log[-40:]))
        return values


def integrate(times, values):
    return sum(
        (b - a) * (x + y) / 2
        for a, b, x, y in zip(times, times[1:], values, values[1:])
    )


def edges(times, volts, low, high):
    state = volts[0] >= high
    result = []
    for a, b, x, y in zip(times, times[1:], volts, volts[1:]):
        if (not state and y >= high and y > x) or (state and y <= low and y < x):
            threshold = low if state else high
            time = a + (b - a) * (threshold - x) / (y - x)
            state = not state
            result.append((time, state))
    return result


def summarize(values, kind, powered):
    start = {"push": 0.2e-3, "open": 0.2e-3, "esd": 99e-9, "dc": 90e-6}[kind]
    cut = next(i for i, t in enumerate(values["time"]) if t >= start)
    t, src, pad, pin, pdi, zi, capi, inj, rail, leak = [
        values[name][cut:] for name in PORT_VECTORS
    ]
    result = {
        "pin_min_v": min(pin), "pin_max_v": max(pin),
        "pad_min_v": min(pad), "pad_max_v": max(pad),
        "pad_current_peak_a": max(map(abs, pdi)),
        "Z_current_peak_ma": max(map(abs, zi)) * 1e3,
        "inj_neg_ua": min(inj) * 1e6, "inj_pos_ua": max(inj) * 1e6,
        "pin_leak_peak_ua": max(map(abs, leak)) * 1e6,
        "rail_feed_peak_ua": max(0, max(rail) * 1e6),
    }
    powers = {
        "Rseries": [(a - b) ** 2 / SERIES_R for a, b in zip(pad, pin)],
        "Dpad": [a * b for a, b in zip(pad, pdi)],
        "Dz": [a * b for a, b in zip(pin, zi)],
        "Rp": [(b - (VDD if powered else 0)) * a for a, b in zip(rail, pin)],
    }
    for part, power in powers.items():
        energy = integrate(t, power)
        result[f"{part}_avg_mw"] = 1000 * energy / (t[-1] - t[0])
        result[f"{part}_peak_mw"] = 1000 * max(power)
        result[f"{part}_energy_nj"] = 1e9 * energy
    result["Cf_peak_abs_mva"] = 1000 * max(abs(a * b) for a, b in zip(pin, capi))

    if kind in ("push", "open"):
        pin_edges = edges(t, pin, 0.3 * VDD, 0.7 * VDD)
        ref_v = 0.5 if kind == "open" else max(src) / 2
        ref_edges = edges(t, src, ref_v, ref_v)
        if kind == "open":
            ref_edges = [(time, not state) for time, state in ref_edges]
        delays = []
        for k in range(1, len(ref_edges) - 1):
            launch, state = ref_edges[k]
            matching = [time - launch for time, hit in pin_edges
                        if hit == state and launch - 20e-9 <= time < ref_edges[k + 1][0]]
            if len(matching) == 1:
                delays.append((state, matching[0]))
        rise = [x for state, x in delays if state]
        fall = [x for state, x in delays if not state]
        result.update(
            edge_count=len(pin_edges), ref_edge_count=len(ref_edges),
            matched_interior_edges=len(delays),
            rise_max_us=1e6 * max(rise) if rise else None,
            fall_max_us=1e6 * max(fall) if fall else None,
            duty_error_pp=100 * (sum(fall) / len(fall) - sum(rise) / len(rise)) / PERIOD
            if rise and fall else None,
        )
    return result


CASES = {
    "push3v3": ("push", 3.3, {}),
    "push5": ("push", 5, {}),
    "open_drain": ("open", 0, {}),
    "open_drain_corner": ("open", 0, dict(rpu=50_000, zshift=-0.18,
                                          z_cap=170e-12, pad_cap=180e-12,
                                          filter_cap=105e-12, output_r=100)),
    "open_drain_corner_25pct": ("open", 0, dict(rpu=50_000, zshift=-0.18,
                                               z_cap=170e-12, pad_cap=180e-12,
                                               filter_cap=105e-12, output_r=100, release_us=25)),
    "open_drain_corner_40pct": ("open", 0, dict(rpu=50_000, zshift=-0.18,
                                               z_cap=170e-12, pad_cap=180e-12,
                                               filter_cap=105e-12, output_r=100, release_us=40)),
    "push3v3_noise": ("push", 3.3, dict(noise=True)),
    "open_drain_noise": ("open", 0, dict(noise=True)),
    "fault_8v4": ("dc", 8.4, {}),
    "off_5v": ("dc", 5, dict(powered=False)),
    "off_8v4": ("dc", 8.4, dict(powered=False)),
    "off_8v4_cold": ("dc", 8.4, dict(powered=False, zshift=0.18)),
    "esd_pos": ("esd", 4000, {}),
    "esd_neg": ("esd", -4000, {}),
    "esd_powered_low_neg": ("esd", -4000, dict(prebias=0, filter_cap=95e-12)),
    "esd_off_pos": ("esd", 4000, dict(powered=False)),
    "esd_off_neg": ("esd", -4000, dict(powered=False, filter_cap=95e-12)),
    "esd_off_5v_pos": ("esd", 4000, dict(powered=False, prebias=5, zshift=0.18)),
    "alt_sd12_esd_off_5v": ("esd", 4000, dict(alternate_pad=True, powered=False,
                                             prebias=5, zshift=0.18, pad_cap=130e-12)),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    kicad_dll = Path(os.environ["LOCALAPPDATA"]) / "Programs/KiCad/10.0/bin/ngspice.dll"
    parser.add_argument("--dll", type=Path, default=kicad_dll)
    args = parser.parse_args()
    spice = Spice(args.dll)
    decks = ROOT / "cir"
    output = ROOT / "results"
    decks.mkdir(exist_ok=True)
    output.mkdir(exist_ok=True)
    (output / "engine.txt").write_text(spice.banner + "\n", encoding="utf-8")
    rows = []
    for name, (kind, level, settings) in CASES.items():
        deck = make_deck(name, kind, level, **settings)
        (decks / f"{name}.cir").write_text("\n".join(deck) + "\n", encoding="ascii")
        stop = {"push": 500e-6, "open": 500e-6, "dc": 100e-6, "esd": 1e-6}[kind]
        values = spice.run(deck, stop)
        result = summarize(values, kind, settings.get("powered", True))
        rows.append({"case": name, **result})
        with gzip.open(output / f"{name}.csv.gz", "wt", newline="", encoding="ascii") as stream:
            writer = csv.writer(stream)
            writer.writerow(values.keys())
            writer.writerows(zip(*values.values()))
        print(name, f"{result['pin_min_v']:.4f} .. {result['pin_max_v']:.4f} V",
              result.get("duty_error_pp"), flush=True)
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with (output / "summary.csv").open("w", newline="", encoding="ascii") as stream:
        writer = csv.DictWriter(stream, columns)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
