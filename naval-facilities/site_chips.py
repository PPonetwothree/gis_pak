r"""
site_chips.py - zoomed strips (every date, fixed stretch) around the change
patches worth a human look. Run after site_change.py, from D:\GIS_Pakistan:
    .venv\Scripts\python.exe naval-facilities\site_chips.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import site_change as sc  # noqa: E402

# (site, label, lat, lon, half-size in pixels). Picked from the change maps.
CHIPS = [
    ("akram", "K1 north jetty", 25.1050, 62.3763, 25),
    ("akram", "K2 white-roofed building W of published point", 25.1002, 62.3691, 20),
    ("akram", "K3 compound around published point", 25.1009, 62.3729, 30),
    ("jiwani", "J1 town south-west", 25.04503, 61.75122, 30),
    ("jiwani", "J2 north-east edge", 25.09836, 61.84696, 30),
    ("jiwani", "J3 inland linear patch", 25.05872, 61.80233, 30),
    ("jiwani", "J4 Gwatar Bay shore north of town", 25.0890, 61.7700, 40),
    ("jiwani", "J5 town harbour front", 25.0520, 61.7420, 40),
]


def main():
    loaded = {}
    for site, label, lat, lon, h in CHIPS:
        if site not in loaded:
            dates, S, crs, tr = sc.load(site)
            loaded[site] = (dates, S, crs, tr)
        dates, S, crs, tr = loaded[site]
        x, y = sc.transform("EPSG:4326", crs, [lon], [lat])
        r, c = ~tr * (x[0], y[0])
        r, c = int(c), int(r)          # inverse affine gives (col, row)
        fig, ax = plt.subplots(1, len(dates), figsize=(2.4 * len(dates), 2.8))
        for i, a in enumerate(ax):
            sub = S[i][:, max(r - h, 0):r + h, max(c - h, 0):c + h]
            a.imshow(sc.rgb(sub), interpolation="nearest")
            a.set_title(dates[i], fontsize=8)
            a.axis("off")
        fig.suptitle(f"{site} {label} ({lat}, {lon}), {2*h*10} m wide", fontsize=10)
        fig.tight_layout()
        name = label.split()[0]
        fig.savefig(sc.OUT / f"{site}_04_chip_{name}.png", dpi=100)
        plt.close(fig)
        print("saved", name)


if __name__ == "__main__":
    main()
