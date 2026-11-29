r"""
may2025_berth.py - test a public claim with free imagery.

Claim (The Defense News, 18 Aug 2025, citing Maxar imagery): by 10 May 2025,
during the India-Pakistan conflict, "Gwadar's 600-meter berth" was "packed
with warships". Sentinel-2 passed over Gwadar every 2 to 5 days that spring,
so we can look at the same berth before, during and after, at 10 m.

What 10 m can and can't do here: a frigate is ~130-150 m long and ~15 m
wide, so it shows as a dark-grey or bright streak of ~2 x 14 pixels along
the quay. We can count ship-sized objects alongside; we CANNOT tell a
warship from a cargo ship, tug or barge.

Run from D:\GIS_Pakistan:
    .venv\Scripts\python.exe military-facilities\may2025_berth.py
"""
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scene-finder"))
import download_clips as dc  # noqa: E402

# Small box around the multipurpose quay (port study site A).
BERTH_BBOX = [62.325, 25.100, 62.355, 25.122]
START, END = "2025-04-15", "2025-06-05"
OUT = HERE / "output"
IMG = HERE / "imagery_may2025"


def main():
    OUT.mkdir(exist_ok=True)
    IMG.mkdir(exist_ok=True)
    with open(HERE.parent / "scene-finder" / "gwadar_scenes.csv", encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if START <= r["date"] <= END]

    dates, cubes, clouds = [], [], []
    with rasterio.Env(**dc.GDAL_OPTIONS):
        for r in rows:
            tif = IMG / f"berth_{r['date']}.tif"
            item = dc.get_item(r["scene_id"])
            cov, cloud = dc.check_box(item, BERTH_BBOX)
            if cov < 99:
                print(r["date"], "box not fully covered, skipped")
                continue
            if not tif.exists():
                bands = []
                for key, _ in dc.BANDS:
                    data, t, crs, nd = dc.read_clip(item["assets"][key]["href"], BERTH_BBOX)
                    bands.append(data)
                dc.save_geotiff(tif, bands, t, crs, nd, item)
            with rasterio.open(tif) as s:
                cubes.append(s.read().astype("float32") / 10000.0)
            dates.append(r["date"])
            clouds.append(cloud)
            print(r["date"], f"cloud over box {cloud}%")

    # one picture per date, same colour stretch everywhere
    n = len(dates)
    cols = 5
    rws = int(np.ceil(n / cols))
    fig, ax = plt.subplots(rws, cols, figsize=(4.2 * cols, 3.6 * rws))
    for a in ax.flat:
        a.axis("off")
    for i, a in enumerate(ax.flat[:n]):
        c = cubes[i]
        rgb = np.clip(np.dstack([c[2], c[1], c[0]]) / 0.30, 0, 1)
        a.imshow(rgb, interpolation="nearest")
        flag = " *" if "2025-05-06" <= dates[i] <= "2025-05-13" else ""
        a.set_title(f"{dates[i]}{flag}  (cloud {clouds[i]}%)", fontsize=10)
    fig.suptitle("Gwadar multipurpose quay, Sentinel-2 10 m, Apr-Jun 2025 "
                 "(* = days around the reported 10 May warship concentration)")
    fig.tight_layout()
    fig.savefig(OUT / "may2025_berth_all_dates.png", dpi=90)
    plt.close(fig)


if __name__ == "__main__":
    main()
