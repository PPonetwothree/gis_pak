"""Step 2 - cut each reservoir out of every listed pass and cache what we need.

For each date we read three bands at 20 m (the native size of SWIR and SCL):

  B03  green  (10 m, taken at 20 m)
  B11  shortwave infrared (20 m)
  SCL  scene classification: cloud, cloud shadow, no data ... (20 m)

and keep the Modified Normalised Difference Water Index,

  MNDWI = (green - SWIR) / (green + SWIR)

which is positive over water and negative over almost everything else. SWIR is
absorbed by water much more strongly than near-infrared, so MNDWI copes better
than NDWI with muddy river water and dark hill shadow, both common here.

Tarbela lies on four tiles; read_box stitches them onto one grid.

Usage:   python reservoirs/download.py [site ...]     (default: every reservoir)
Output:  reservoirs/data/raw/<site>/<date>.npz  (git-ignored, ~1-3 MB each)
         mndwi (int8, x100), scl (uint8), transform, crs, prefixes (the scenes used)
"""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402

RES = 20


def fetch(site, row):
    dst = HERE / "data" / "raw" / site["id"] / f"{row['date']}.npz"
    if dst.exists():
        with np.load(dst) as old:   # re-fetch if the scene list now names other scenes
            if "prefixes" in old and str(old["prefixes"]) == row["prefixes"]:
                return dst, "cached"
    bands, transform, crs = s2.read_box(row["prefixes"].split(";"), ["B03", "B11", "SCL"],
                                        tuple(site["bbox"]), RES, crs="EPSG:32643")
    g, sw = bands["B03"].astype("float32"), bands["B11"].astype("float32")
    with np.errstate(invalid="ignore", divide="ignore"):
        mndwi = np.where(g + sw > 0, (g - sw) / (g + sw), 0)
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, mndwi=np.round(mndwi * 100).astype("int8"),
                        scl=bands["SCL"].astype("uint8"),
                        transform=np.array(transform)[:6], crs=crs, prefixes=row["prefixes"])
    return dst, "new"


def main(ids):
    for site in sites.load("reservoir"):
        if ids and site["id"] not in ids:
            continue
        rows = list(csv.DictReader(open(HERE / "data" / f"scenes_{site['id']}.csv")))
        with ThreadPoolExecutor(6) as ex:
            for i, (dst, how) in enumerate(ex.map(lambda r: fetch(site, r), rows), 1):
                print(f"{site['id']} {i}/{len(rows)} {dst.name} {how}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
