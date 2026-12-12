"""Step 3 - how much land each open-pit mine covered after each monsoon (2024-2026).

On a single date, spoil dumps and dry desert sand can look alike. Over a
monsoon they don't: the desert's grass and scrub green up from July to
October, while ground that is being dug or dumped on stays bare. So, for each
year's July-October passes:

1. NDVI = (NIR - red) / (NIR + red) on every clear pixel (cloud, shadow and
   no data masked with the scene classification layer).
2. Per pixel, the 75th percentile of those NDVI values: "how green did it get
   on its greener days". The maximum was tried first and was too sensitive to
   a single noisy date.
3. Bare = below half of that year's typical desert value. A fixed threshold
   failed because 2026's monsoon was weak and the whole desert stayed browner.
   Dark ground (median NIR below 0.20 reflectance: exposed coal, pit water) also counts:
   dark surfaces give a slightly positive NDVI and slipped through otherwise.
4. The mine = the bare area joined to the pit (the site's seed point), with
   holes filled. It includes haul roads and coal yards that touch it.

Reported per mine and year: bare area that year; the cumulative footprint
(everything bare in any year so far; dug land does not come back); new land
taken; and land that was bare before but greened this year (backfilled or
replanted dumps, *guess*).

Usage:   python thar-coal/mine_footprint.py     (after download.py mines)
Output:  output/mine_footprint.csv, output/monsoon_greenness.csv,
         output/mine_footprints.geojson, data/footprints.npz (git-ignored)
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.features import shapes
from rasterio.warp import transform_geom
from scipy import ndimage
from shapely.geometry import mapping, shape
from shapely.ops import unary_union

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import profiles, s2, sites  # noqa: E402

YEARS = (2024, 2025, 2026)
PCT = 75
FRACTION = 0.5          # bare = below this share of the typical desert value
DARK_NIR = 2000         # reflectance x 10000
PIXEL_HA = 0.01         # 10 m pixels
OUT = HERE / "output"


def monsoon_stats(year):
    """Per-pixel 75th-percentile NDVI and median NIR over a year's monsoon passes."""
    files = sorted((HERE / "data" / "raw" / "mines").glob(f"{year}-*.npz"))
    ndvi, nir = [], []
    for f in files:
        z = np.load(f)
        r, n = z["B04"].astype("float32"), z["B08"].astype("float32")
        ok = ~np.isin(z["SCL"], s2.SCL_BAD) & (r > 0)
        ndvi.append(np.where(ok, (n - r) / (n + r + 1e-6), np.nan))
        nir.append(np.where(ok, n, np.nan))
    ndvi, nir = np.sort(np.array(ndvi), axis=0), np.sort(np.array(nir), axis=0)  # NaN last
    k = np.sum(~np.isnan(ndvi), axis=0)

    def pick(a, q):
        i = np.clip(np.round(q * (k - 1)).astype(int), 0, None)
        return np.take_along_axis(a, i[None], 0)[0]

    return pick(ndvi, PCT / 100), pick(nir, 0.5), k, len(files), Affine(*z["transform"])


def window(site, transform, shape_):
    """Row/column slice of the site's bbox inside the shared mines grid."""
    w, s_, e, n = site["bbox"]
    x, y = profiles.warp_xy("EPSG:4326", profiles.CRS, [w, e], [n, s_])
    c0, r0 = ~transform * (x[0], y[0])
    c1, r1 = ~transform * (x[1], y[1])
    return (slice(max(0, int(r0)), min(shape_[0], int(r1))),
            slice(max(0, int(c0)), min(shape_[1], int(c1))))


def footprint(p75, nir, site, transform, win):
    desert = float(np.nanmedian(p75[win]))
    threshold = FRACTION * desert
    bare = (np.nan_to_num(p75, nan=1) < threshold) | (np.nan_to_num(nir, nan=1e4) < DARK_NIR)
    bare = ndimage.binary_opening(bare)
    sub = np.zeros_like(bare)
    sub[win] = bare[win]
    lab, _ = ndimage.label(sub)
    x, y = profiles.warp_xy("EPSG:4326", profiles.CRS, [site["seed"][0]], [site["seed"][1]])
    c, r = ~transform * (x[0], y[0])
    near = lab[int(r) - 30:int(r) + 31, int(c) - 30:int(c) + 31]
    if not (near > 0).any():
        raise SystemExit(f"{site['id']}: no bare ground near the seed point")
    keep = np.bincount(near[near > 0]).argmax()
    return ndimage.binary_fill_holes(lab == keep), desert, threshold


def to_geojson(mask, transform, props):
    polys = [shape(g) for g, v in shapes(mask.astype("uint8"), mask=mask, transform=transform) if v]
    geom = transform_geom(profiles.CRS, "EPSG:4326", mapping(unary_union(polys).simplify(10)))
    return {"type": "Feature", "properties": props, "geometry": geom}


def main():
    stats = {y: monsoon_stats(y) for y in YEARS}
    transform = stats[YEARS[0]][4]
    rows, green, feats, saved = [], [], [], {}
    for site in sites.load("mine"):
        win = window(site, transform, stats[YEARS[0]][0].shape)
        cumulative = None
        prev = None
        for y in YEARS:
            p75, nir, k, n_pass, _ = stats[y]
            fp, desert, thr = footprint(p75, nir, site, transform, win)
            cumulative = fp.copy() if cumulative is None else cumulative | fp
            new = fp & ~prev if prev is not None else np.zeros_like(fp)
            regained = prev & ~fp if prev is not None else np.zeros_like(fp)
            rows.append({"site": site["id"], "monsoon": y, "passes": n_pass,
                         "median_clear_obs": int(np.median(k[win])),
                         "desert_ndvi_p75": round(desert, 3), "bare_threshold": round(thr, 3),
                         "bare_ha": round(fp.sum() * PIXEL_HA),
                         "cumulative_ha": round(cumulative.sum() * PIXEL_HA),
                         "new_since_last_ha": round(new.sum() * PIXEL_HA) if prev is not None else "",
                         "greened_since_last_ha": round(regained.sum() * PIXEL_HA) if prev is not None else ""})
            feats.append(to_geojson(fp, transform, {"site": site["id"], "monsoon": y,
                                                     "bare_ha": rows[-1]["bare_ha"]}))
            saved[f"{site['id']}_{y}"] = fp
            prev = fp
            print(rows[-1])
    for y in YEARS:
        green.append({"monsoon": y, "passes": stats[y][3],
                      "desert_ndvi_p75_median": round(float(np.nanmedian(stats[y][0])), 3)})
    for name, data in (("mine_footprint.csv", rows), ("monsoon_greenness.csv", green)):
        with open(OUT / name, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(data[0]))
            w.writeheader()
            w.writerows(data)
    (OUT / "mine_footprints.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": feats}), encoding="utf-8")
    np.savez_compressed(HERE / "data" / "footprints.npz", **saved, transform=np.array(transform)[:6])


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    main()
