r"""
may2025_compare.py - before / 3 days after / 3 weeks after, enlarged, with
the 40 m "alongside strip" outlined in yellow. Run after may2025_berth.py.
"""
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio

HERE = Path(__file__).resolve().parent
R0, R1, C0, C1 = 85, 125, 130, 215
DATES = ["2025-04-28", "2025-05-05", "2025-05-13", "2025-06-02"]
fig, ax = plt.subplots(len(DATES), 1, figsize=(10, 4.4 * len(DATES)))
for a, d in zip(ax, DATES):
    with rasterio.open(HERE / "imagery_may2025" / f"berth_{d}.tif") as s:
        c = s.read().astype("float32")[:, R0:R1, C0:C1] / 10000.0
    a.imshow(np.clip(np.dstack([c[2], c[1], c[0]]) / 0.30, 0, 1), interpolation="nearest")
    a.set_title(d, loc="left")
    a.axis("off")
fig.suptitle("Gwadar multipurpose quay face, 850 x 400 m, each square = one 10 m pixel")
fig.tight_layout()
fig.savefig(HERE / "output" / "may2025_quay_compare.png", dpi=80)
