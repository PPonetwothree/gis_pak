r"""
may2025_quay_zoom.py - zoom on the quay face from may2025_berth.py's clips,
one row per clear date, so ship-sized objects alongside can be compared.
Run from D:\GIS_Pakistan after may2025_berth.py.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio

HERE = Path(__file__).resolve().parent
files = sorted((HERE / "imagery_may2025").glob("berth_*.tif"))
SKIP = {"2025-05-01", "2025-05-06", "2025-05-08", "2025-05-18"}   # cloud over the quay
ROWS, COLS = slice(85, 130), slice(110, 240)                       # quay face + water in front, 1.3 x 0.45 km

keep = [f for f in files if f.stem.split("_")[1] not in SKIP]
fig, ax = plt.subplots(len(keep), 1, figsize=(9, 1.9 * len(keep)))
for a, f in zip(ax, keep):
    with rasterio.open(f) as s:
        c = s.read().astype("float32")[:, ROWS, COLS] / 10000.0
    a.imshow(np.clip(np.dstack([c[2], c[1], c[0]]) / 0.30, 0, 1), interpolation="nearest")
    d = f.stem.split("_")[1]
    a.set_title(d + ("   <- 3 days after the reported 10 May concentration" if d == "2025-05-13" else ""),
                fontsize=10, loc="left")
    a.axis("off")
fig.tight_layout()
fig.savefig(HERE / "output" / "may2025_quay_zoom.png", dpi=90)
