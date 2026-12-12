"""Step 3 - measure the water surface of each reservoir on every clear date.

For each cached date:

1. Limit the analysis to the site's outline (config/sites.json): the reservoir at
   its fullest plus a margin, drawn to leave out the river below the dam,
   canals and farm ponds.
2. Scene check: count outline pixels that the scene classification layer marks
   as cloud, cloud shadow, cirrus, saturated or no data. If more than 1% of the
   outline is affected, the date is dropped, because a hidden patch of reservoir
   would read as "no water".
3. Water = MNDWI above a threshold chosen for that date by Otsu's method: the
   cut that best splits the outline's pixels into two groups (lake and shore).
   A fixed cut at 0 failed on hazy or glinting days, when the whole lake's
   MNDWI sinks towards zero (Sep 2025 read 30 km2 too low). The threshold is
   kept between -0.20 and +0.30 and written to the table so odd dates show.
   Specks smaller than 1 ha (25 pixels) are dropped as noise.
4. Area = water pixels x 400 m2 (20 m pixels).

It also counts, for every pixel, how often it was water on clear dates. Pixels
that are always water are the reservoir that never drains; pixels that are water
only sometimes are the drawdown zone, the shore that is flooded when the lake
is full and exposed when it is drawn down.

Usage:   python reservoirs/water_area.py
Output:  reservoirs/output/water_area_<site>.csv    one row per date
         reservoirs/data/frequency_<site>.npz       (git-ignored) per-pixel water frequency
"""
import csv
import sys
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.features import rasterize
from rasterio.warp import transform_geom
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402

MAX_BAD = 0.01        # at most 1% of the outline cloudy / shadowed / empty
MIN_SPECK = 25        # pixels; 25 x 400 m2 = 1 ha
PIXEL_KM2 = 20 * 20 / 1e6


def outline_mask(site, shape, transform, crs):
    if not site.get("outline"):
        return np.ones(shape, bool)
    geom = transform_geom("EPSG:4326", crs, {"type": "Polygon", "coordinates": [site["outline"]]})
    return rasterize([(geom, 1)], out_shape=shape, transform=transform, fill=0, dtype="uint8").astype(bool)


def otsu(values):
    """Otsu threshold of int8 MNDWI values (x100)."""
    hist = np.bincount(values.astype(int).ravel() + 128, minlength=256).astype(float)
    x = np.arange(256) - 128
    w0 = np.cumsum(hist)
    w1 = w0[-1] - w0
    m0 = np.cumsum(hist * x)
    with np.errstate(all="ignore"):
        between = (m0 / w0 - (m0[-1] - m0) / w1) ** 2 * w0 * w1
    return int(np.clip(x[np.nanargmax(between)], -20, 30))


def water_of(mndwi, threshold=0):
    water = mndwi > threshold
    lab, n = ndimage.label(water)
    if n:
        sizes = np.bincount(lab.ravel())
        keep = sizes >= MIN_SPECK
        keep[0] = False
        water = keep[lab]
    return water


def main():
    for site in sites.load("reservoir"):
        files = sorted((HERE / "data" / "raw" / site["id"]).glob("*.npz"))
        rows, freq, n_clear, mask = [], None, 0, None
        for f in files:
            d = np.load(f)
            if mask is None:
                transform, crs = Affine(*d["transform"]), str(d["crs"])
                mask = outline_mask(site, d["scl"].shape, transform, crs)
                freq = np.zeros(mask.shape, "uint16")
            bad = np.isin(d["scl"], s2.SCL_BAD) & mask
            bad_frac = bad.sum() / mask.sum()
            ok = bad_frac <= MAX_BAD
            t = otsu(d["mndwi"][mask & ~bad]) if ok else 0
            water = water_of(d["mndwi"], t) & mask
            if ok:
                freq += water
                n_clear += 1
            rows.append({"date": f.stem, "bad_pct": round(100 * bad_frac, 2), "used": int(ok),
                         "threshold": t / 100,
                         "water_km2": round(water.sum() * PIXEL_KM2, 2)})
        with open(HERE / "output" / f"water_area_{site['id']}.csv", "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        np.savez_compressed(HERE / "data" / f"frequency_{site['id']}.npz", freq=freq, n=n_clear,
                            mask=mask, transform=np.array(transform)[:6], crs=crs)
        used = [r for r in rows if r["used"]]
        a = [r["water_km2"] for r in used]
        print(f"{site['id']}: {len(used)}/{len(rows)} clear dates; water {min(a):.1f}-{max(a):.1f} km2")


if __name__ == "__main__":
    main()
