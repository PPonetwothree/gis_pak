"""Step 2 - cut each dam site out of every autumn pass, and fetch a terrain model.

For every pass in data/scenes_<site>.csv: blue, green, red, near-infrared
(B02, B03, B04, B08, 10 m), shortwave infrared (B11, 20 m, resampled to 10 m)
and the scene classification layer (SCL), over the site's box, on one 10 m UTM grid.
-> data/raw/<site>/<date>_<spacecraft>.npz   (~10 MB each, git-ignored)

Once per site: the Copernicus 30 m digital elevation model (DEM), resampled to
the same grid. It is used to know how steeply the sun strikes each pixel
(change.py) and to keep the analysis to the valley floor (the works zone).
-> data/dem_<site>.npz

Each cache records the scenes it came from and is re-fetched if they change.

Usage:   python dam-construction/download.py
"""
import csv
import math
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import rasterio
from affine import Affine
from rasterio.enums import Resampling
from rasterio.vrt import WarpedVRT

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402

BANDS = ["B02", "B03", "B04", "B08", "B11", "SCL"]
RES = 10
DEM_URL = ("https://copernicus-dem-30m.s3.amazonaws.com/Copernicus_DSM_COG_10_{t}_DEM/"
           "Copernicus_DSM_COG_10_{t}_DEM.tif")


def utm(site):
    return f"EPSG:326{site['tiles'][0][:2]}"


def scenes(site):
    with open(HERE / "data" / f"scenes_{site['id']}.csv") as f:
        return list(csv.DictReader(f))


def cached(dst, prefixes):
    if not dst.exists():
        return False
    with np.load(dst) as old:
        return "prefixes" in old and str(old["prefixes"]) == prefixes


def fetch(site, row):
    dst = HERE / "data" / "raw" / site["id"] / f"{row['date']}_{row['spacecraft']}.npz"
    if cached(dst, row["prefixes"]):
        return "cached"
    b, tr, crs = s2.read_box(row["prefixes"].split(";"), BANDS, tuple(site["bbox"]), RES, crs=utm(site))
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, **b, transform=np.array(tr)[:6], crs=crs, prefixes=row["prefixes"])
    return "new"


def fetch_dem(site):
    dst = HERE / "data" / f"dem_{site['id']}.npz"
    if dst.exists():
        return
    w, s, e, n = site["bbox"]
    lat, lon = math.floor(s), math.floor(w)
    if math.floor(n) != lat or math.floor(e) != lon:
        raise SystemExit(f"{site['id']}: box spans two DEM tiles; extend fetch_dem to mosaic them")
    tile = f"N{lat:02d}_00_E{lon:03d}_00"
    transform, width, height = s2.grid_for(tuple(site["bbox"]), utm(site), RES)
    with rasterio.open(f"/vsicurl/{DEM_URL.format(t=tile)}") as src, \
            WarpedVRT(src, crs=utm(site), transform=transform, width=width, height=height,
                      resampling=Resampling.bilinear) as vrt:
        z = vrt.read(1).astype("float32")
    np.savez_compressed(dst, elev=z, transform=np.array(transform)[:6])
    print(f"{site['id']}: DEM {tile}, {z.min():.0f}-{z.max():.0f} m")


def main():
    for site in sites.load("dam-construction"):
        fetch_dem(site)
        rows = scenes(site)
        with ThreadPoolExecutor(4) as ex:
            for i, status in enumerate(ex.map(lambda r: fetch(site, r), rows), 1):
                print(f"{site['id']} {i}/{len(rows)} {status}", flush=True)
    print("done")


if __name__ == "__main__":
    main()
