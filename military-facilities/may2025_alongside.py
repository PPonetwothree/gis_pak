r"""
may2025_alongside.py - put a number on "something is moored at the quay".

1. On a clear date with an empty-looking quay (2025-04-15), find the quay
   edge: for each pixel column, the first land pixel going south from the
   water.
2. The "alongside strip" is the 4 pixels (40 m) of water just north of that
   edge, along the 600 m quay face. A ship moored there is 15-20 m wide,
   so it fills about 2 of those 4 pixels.
3. Water absorbs near-infrared (NIR); a ship's deck and hull reflect it.
   So for each date we count strip pixels whose NIR is at least 0.04 above
   the open sea's NIR on that date (muddy or wavy water is brighter, so a
   fixed threshold would count mud as ships).
Run from D:\GIS_Pakistan after may2025_berth.py.
"""
import csv
from pathlib import Path
import numpy as np
import rasterio

HERE = Path(__file__).resolve().parent
files = sorted((HERE / "imagery_may2025").glob("berth_*.tif"))
CLOUDY = {"2025-05-01", "2025-05-06", "2025-05-08", "2025-05-18"}
R0, R1, C0, C1 = 85, 130, 110, 240           # same window as the zoom figure


def load(f):
    with rasterio.open(f) as s:
        return s.read().astype("float32")[:, R0:R1, C0:C1] / 10000.0


ref = load(HERE / "imagery_may2025" / "berth_2025-04-15.tif")
water = ((ref[1] - ref[3]) / (ref[1] + ref[3]) > 0) & (ref[3] < 0.12)
strip = np.zeros_like(water)
quay_cols = 0
QUAY_COLS = range(26, 97)                  # the port block's north face only (~700 m), read off the zoom figure
for c in QUAY_COLS:
    col = water[:, c]
    if not col[0]:
        continue
    edge = np.argmax(~col)                   # first land pixel from the top
    if edge >= 8 and not col[edge:].any():   # a real E-W quay face, not open sea
        strip[edge - 4:edge, c] = True
        quay_cols += 1
print(f"quay face found over {quay_cols} columns (~{quay_cols*10} m); strip {strip.sum()} px")

rows = []
for f in files:
    d = f.stem.split("_")[1]
    cube = load(f)
    nir = cube[3][strip]
    # Sea brightness changes with mud and waves, so compare with the sea
    # itself: open water in the top 10 rows of the window.
    sea = np.median(cube[3][:10][water[:10]])
    hits = int((nir > sea + 0.04).sum())
    rows.append(dict(date=d, cloudy=d in CLOUDY, strip_px=int(strip.sum()),
                     bright_px=hits, bright_pct=round(100 * hits / strip.sum(), 1),
                     median_nir=round(float(np.median(nir)), 4), sea_nir=round(float(sea), 4)))
    print(f"{d} {'(cloud)' if d in CLOUDY else '       '} bright {hits:3d} px ({rows[-1]['bright_pct']:5.1f}%)  median NIR {rows[-1]['median_nir']}")
with open(HERE / "output" / "may2025_alongside.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0]))
    w.writeheader()
    w.writerows(rows)
