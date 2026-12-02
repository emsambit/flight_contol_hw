"""Build documentation/FC-01_Design_Report.pdf from FC-01_Design_Report.html.

  "%LOCALAPPDATA%\\Programs\\KiCad\\10.0\\bin\\python.exe" documentation/report/build_report.py

1. kicad-cli exports every Rev B / Rev C schematic sheet to SVG (vector, no drawing sheet).
2. Each SVG is cropped to the circuitry on that sheet (bounds taken from the .kicad_sch item coordinates,
   which equal the SVG's millimetre user units), so sparse A3 sheets print large.
3. Microsoft Edge (headless) prints the HTML to PDF: A4 portrait text pages, A3 landscape schematic pages."""
import os, re, subprocess, glob, shutil
HERE = os.path.dirname(os.path.abspath(__file__)); REPO = os.path.normpath(os.path.join(HERE, "..", ".."))
CLI = os.path.join(os.environ["LOCALAPPDATA"], "Programs", "KiCad", "10.0", "bin", "kicad-cli.exe")
SHEETS = {  # svg name -> schematic file
    "revb/FC01-RevA.svg": "rev-b-candidate/kicad/FC01-RevA.kicad_sch",
    "revb/FC01-RevA-Bench power and regulation.svg": "rev-b-candidate/kicad/power.kicad_sch",
    "revb/FC01-RevA-Inertial measurements.svg": "rev-b-candidate/kicad/imu.kicad_sch",
    "revb/FC01-RevA-Magnetic field measurements.svg": "rev-b-candidate/kicad/magnetometer.kicad_sch",
    "revb/FC01-RevA-Atmospheric pressure measurements.svg": "rev-b-candidate/kicad/barometer.kicad_sch",
    "revb/FC01-RevA-Reset and boot recovery.svg": "rev-b-candidate/kicad/reset-boot.kicad_sch",
    "revb/FC01-RevA-ESP32-C3 local diagnostics.svg": "rev-b-candidate/kicad/wireless.kicad_sch",
    "revc/FC01-RevC.svg": "rev-c/kicad/FC01-RevC.kicad_sch",
}

def content_bounds(sch_path, margin=10.0):
    t = open(sch_path, encoding="utf-8").read()
    # drop the library-symbol cache (symbol-local coordinates) before collecting placement coordinates
    i = t.find("(lib_symbols")
    if i >= 0:
        d = 0
        for j in range(i, len(t)):
            if t[j] == "(": d += 1
            elif t[j] == ")":
                d -= 1
                if d == 0: t = t[:i] + t[j + 1:]; break
    xs, ys = [], []
    for m in re.finditer(r"\((?:at|xy|start|end) (-?[\d.]+) (-?[\d.]+)", t):
        xs.append(float(m.group(1))); ys.append(float(m.group(2)))
    return min(xs) - margin, min(ys) - margin, max(xs) + margin, max(ys) + margin

def export_and_crop():
    for sub, sch in (("revb", "rev-b-candidate/kicad/FC01-RevA.kicad_sch"), ("revc", "rev-c/kicad/FC01-RevC.kicad_sch")):
        out = os.path.join(HERE, "img", sub); os.makedirs(out, exist_ok=True)
        subprocess.run([CLI, "sch", "export", "svg", "--exclude-drawing-sheet", "-o", out, os.path.join(REPO, sch)], check=True,
                       stdout=subprocess.DEVNULL)
    for svg, sch in SHEETS.items():
        p = os.path.join(HERE, "img", svg); s = open(p, encoding="utf-8").read()
        x0, y0, x1, y1 = content_bounds(os.path.join(REPO, sch))
        w, h = x1 - x0, y1 - y0
        s = re.sub(r'width="[\d.]+mm" height="[\d.]+mm" viewBox="[^"]+"',
                   f'width="{w:.2f}mm" height="{h:.2f}mm" viewBox="{x0:.2f} {y0:.2f} {w:.2f} {h:.2f}"', s, count=1)
        open(p, "w", encoding="utf-8").write(s)
        print(f"cropped {svg}: {w:.0f} x {h:.0f} mm")

def print_pdf():
    html = os.path.join(HERE, "FC-01_Design_Report.html"); out = os.path.join(REPO, "documentation", "FC-01_Design_Report.pdf")
    edge = next(p for p in (os.path.expandvars(r"%ProgramFiles(x86)%\Microsoft\Edge\Application\msedge.exe"),
                            os.path.expandvars(r"%ProgramFiles%\Microsoft\Edge\Application\msedge.exe")) if os.path.exists(p))
    prof = os.path.join(os.environ.get("TEMP", HERE), "fc01_report_edge")
    url = "file:///" + html.replace("\\", "/").replace(" ", "%20")
    subprocess.run([edge, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", f"--user-data-dir={prof}",
                    "--virtual-time-budget=10000", f"--print-to-pdf={out}", url], check=True)
    print("wrote", out, os.path.getsize(out), "bytes")

if __name__ == "__main__":
    export_and_crop(); print_pdf()
