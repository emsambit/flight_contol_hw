"""Run the Task I candidate matrix and controlled comparison cases."""

import argparse
import csv
from dataclasses import dataclass, replace
from pathlib import Path
import sys

# The portable CPython used in Task H has an isolated ._pth configuration.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import calc_rpm as rpm


# Read at fixed log-current ordinates from Nexperia Fig. 5 (rev. 3 p. 6).
# Align its typical C-grade traces to the B-grade 50 uA nominal in rev. 4 Table 8.
FIGURE_5 = (
    # uA       3V0     3V3     3V6
    (1.08,     2.024,  2.240,  2.470),
    (1.98,     2.173,  2.382,  2.633),
    (2.86,     2.254,  2.470,  2.728),
    (4.84,     2.389,  2.606,  2.863),
    (8.86,     2.538,  2.775,  3.039),
    (10.8,     2.592,  2.836,  3.107),
    (18.9,     2.755,  2.998,  3.283),
    (36.7,     2.964,  3.208,  3.499),
    (50,       3.046,  3.303,  3.601),
    (62.2,     3.120,  3.384,  3.682),
    (91.8,     3.249,  3.519,  3.817),
    (116,      3.330,  3.607,  3.905),
    (192,      3.513,  3.783,  4.088),
    (248,      3.607,  3.878,  4.176),
    (411,      3.783,  4.061,  4.352),
    (631,      3.946,  4.217,  4.501),
    (846,      4.054,  4.325,  4.589),
    (1090,     4.149,  4.406,  4.663),
    (1460,     4.257,  4.501,  4.731),
    (1920,     4.352,  4.582,  4.812),
    (3370,     4.528,  4.731,  4.927),
    (4520,     4.609,  4.799,  4.975),
)


def zener_curve(column, nominal):
    offset = nominal - next(row[column] for row in FIGURE_5 if row[0] == 50)
    return ((0, 0), *((row[column] + offset, row[0] * 1e-6) for row in FIGURE_5))


B30 = zener_curve(1, 3.0)
B33 = zener_curve(2, 3.3)
B36 = zener_curve(3, 3.6)
NO_ZENER = ((0, 0), (10, 0))


@dataclass(frozen=True)
class Candidate:
    series: int
    filter_pf: float
    zener: tuple
    zener_pf: float = 150
    corner_zener_pf: float = 170
    pad_pf: float = 141
    corner_pad_pf: float = 180
    smf: bool = False
    external_pullup: int | None = None
    zener_forward: bool = False


CANDIDATES = {
    "H-orig": Candidate(8200, 100, B30, zener_forward=True),
    "H-alt": Candidate(10000, 220, B30, zener_forward=True),
    # SMF Fig. 6 reads ~580–640 pF at zero bias and ~260–300 pF at VR.
    # Use 600 pF throughout the signal swing, then apply +25% for sensitivity.
    "C1": Candidate(10000, 100, B33, 145, 160, 600, 750, True, zener_forward=True),
    "C2": Candidate(10000, 100, B36, 145, 160, 600, 750, True, zener_forward=True),
}
CANDIDATES["C3"] = replace(CANDIDATES["C2"], external_pullup=10000)


def experiment(spice, candidate_name, candidate, case, *, overrides=None):
    kind, level, settings = CASES[case]
    options = dict(settings)
    slow_rise = kind == "open" and options.get("zshift", 0) < 0
    options.update(
        filter_cap=options.get("filter_cap", 100e-12) / 100 * candidate.filter_pf,
        z_cap=1e-12 * (candidate.corner_zener_pf if slow_rise else candidate.zener_pf),
        pad_cap=1e-12 * (candidate.corner_pad_pf if slow_rise else candidate.pad_pf),
        smf_pad=candidate.smf,
        zener_curve=candidate.zener,
        zener_forward=candidate.zener_forward,
        external_pullup=candidate.external_pullup,
    )
    if overrides:
        options.update(overrides)
    rpm.SERIES_R = candidate.series
    name = f"{candidate_name}_{case}"
    deck = rpm.make_deck(name, kind, level, **options)
    stop = {"push": 500e-6, "open": 500e-6, "dc": 100e-6, "esd": 1e-6}[kind]
    data = spice.run(deck, stop)
    powered = options.get("powered", True)
    metrics = rpm.summarize(data, kind, powered)
    upper = min(3.3 + 4, 6) if powered else 4.0
    digital_pass = kind not in ("push", "open") or (
        metrics["edge_count"] == metrics["ref_edge_count"] == 6
        and metrics["matched_interior_edges"] == 4
        and metrics["pin_min_v"] <= .99 and metrics["pin_max_v"] >= 2.31
    )
    voltage_pass = metrics["pin_min_v"] >= -.3 and metrics["pin_max_v"] <= upper
    configured_pass = voltage_pass and (not powered or metrics["pin_max_v"] <= 4)
    operating_pass = not powered or metrics["pin_max_v"] <= 3.6
    if candidate.external_pullup:
        supply = 3.3 if powered else 0
        metrics["external_pullup_peak_mw"] = 1e3 * max(
            (volts - supply) ** 2 / candidate.external_pullup for volts in data["v(rpm)"]
        )
    return {"candidate": candidate_name, "case": case, "kind": kind,
            "ft_voltage_pass": voltage_pass, "configured_voltage_pass": configured_pass,
            "powered_operating_voltage_pass": operating_pass,
            "logic_pass": digital_pass, **metrics}


CASES = {case: data for case, data in rpm.CASES.items() if case != "alt_sd12_esd_off_5v"}
CASES.update({
    "open_drain_25pct": ("open", 0, {"release_us": 25}),
    "open_drain_vol_corner": ("open", 0, {"rpu": 30000, "sink_volts": .2, "output_r": 100}),
    "fault_8v4_cold": ("dc", 8.4, {"zshift": .19}),
    "esd_off_5v_neg": ("esd", -4000, {"powered": False, "prebias": 5, "zshift": .18}),
})


def diagnostics(spice):
    h_orig = CANDIDATES["H-orig"]
    c1 = CANDIDATES["C1"]
    c2 = CANDIDATES["C2"]
    for name, candidate in {
        "H-220p-only": replace(h_orig, filter_pf=220),
        "H-no-zener-conduction": replace(h_orig, zener=NO_ZENER),
        "H-no-zener-or-pad-cap": replace(h_orig, zener=NO_ZENER, pad_pf=0, corner_pad_pf=0),
        "H-B3V3-only": replace(h_orig, zener=B33),
        "H-B3V6-only": replace(h_orig, zener=B36),
        "C1-SD09-only": replace(c1, smf=False, pad_pf=141, corner_pad_pf=180),
        "C1-SD09-cap-only": replace(c1, pad_pf=141, corner_pad_pf=180),
        **{f"C1-{cap}p": replace(c1, pad_pf=cap, corner_pad_pf=cap)
           for cap in (100, 250, 350, 500, 600, 750, 1000)},
    }.items():
        for case in ("open_drain", "open_drain_25pct", "open_drain_corner",
                     "open_drain_corner_25pct"):
            yield experiment(spice, name, candidate, case)

    for name, candidate, voltage_delta in (
        ("H-alt-C-grade", CANDIDATES["H-alt"], .15),
        ("C1-C-grade", c1, .17), ("C2-C-grade", c2, .18),
        ("as-routed-B3V6", replace(c2, smf=False, pad_pf=141, corner_pad_pf=180), .07),
    ):
        for case in ("open_drain_corner", "open_drain_corner_25pct", "fault_8v4_cold",
                     "off_8v4_cold", "esd_off_5v_pos", "esd_off_neg"):
            shift = (-1 if case.startswith("open") else 1) * (voltage_delta + .1225)
            yield experiment(spice, name, candidate, case, overrides={"zshift": shift})

    yield experiment(spice, "H-alt-filter-min", CANDIDATES["H-alt"],
                     "esd_off_5v_pos", overrides={"filter_cap": 209e-12})

    for case in ("open_drain", "open_drain_vol_corner", "off_5v", "off_8v4",
                 "off_8v4_cold", "esd_off_5v_pos", "esd_off_neg"):
        yield experiment(spice, "C3-external-only", CANDIDATES["C3"], case,
                         overrides={"rpu": 1e13})

    for name in ("H-orig", "H-alt"):
        historical = replace(CANDIDATES[name], zener=rpm.ZENER, zener_forward=False)
        for case in rpm.CASES:
            if case in CASES:
                yield experiment(spice, name + "-legacy-curve", historical, case)

    # H ran this extra TVS comparison separately from its population matrix.
    yield experiment(spice, "H-SD12", h_orig, "esd_off_5v_pos",
                     overrides={"alternate_pad": True, "pad_cap": 130e-12})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dll", type=Path, required=True)
    args = parser.parse_args()
    spice = rpm.Spice(args.dll)
    print(spice.banner)
    rows = [experiment(spice, name, candidate, case)
            for name, candidate in CANDIDATES.items() for case in CASES]
    rows.extend(diagnostics(spice))
    columns = list(dict.fromkeys(key for row in rows for key in row))
    with (rpm.ROOT / "results" / "debate.csv").open("w", newline="", encoding="ascii") as stream:
        writer = csv.DictWriter(stream, columns)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Completed {len(rows)} cases.")


if __name__ == "__main__":
    (rpm.ROOT / "results").mkdir(exist_ok=True)
    main()
