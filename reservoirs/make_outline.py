"""Step 3 - draw each reservoir's outline from the imagery itself.

A box around a reservoir also holds things that must not be counted: the river
and canals below the dam, farm ponds, and hill shadows that the water index
sometimes mistakes for water. So before measuring, we decide once which part of
the box *is the reservoir*:

1. On every date where the whole box is clear, mark water (MNDWI > 0).
2. Water frequency = share of those dates each pixel was water.
3. Start at the site's seed point (on the lake) and grow through every pixel
   that was water on at least 5% of dates. Rare false water (shadows) and
   anything not joined to the lake drops out.
4. Cut away the hand-drawn `exclude` polygon below the dam. The tailwater
   touches the dam, so without this cut it could join the lake.
5. Widen by 500 m so a higher water level than any seen still falls inside,
   then turn the area into a polygon and save it in config/sites.json.

Usage:   python reservoirs/make_outline.py      (after download.py)
Output:  "outline" of each reservoir in config/sites.json
"""
import json
import sys
from pathlib import Path

import numpy as np
from affine import Affine
from rasterio.features import rasterize, shapes
from rasterio.warp import transform_geom
from scipy import ndimage
from shapely.geometry import Polygon, shape

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402
from water_area import water_of  # noqa: E402

MIN_FREQ = 0.05
MARGIN_PX = 25          # 25 x 20 m = 500 m
MAX_BAD_BOX = 0.01      # whole-box clear test, stricter than the measuring step


def outline(site):
    files = sorted((HERE / "data" / "raw" / site["id"]).glob("*.npz"))
    freq, n = None, 0
    for f in files:
        d = np.load(f)
        if np.isin(d["scl"], s2.SCL_BAD).mean() > MAX_BAD_BOX:
            continue
        w = water_of(d["mndwi"])
        freq = w.astype("uint16") if freq is None else freq + w
        n += 1
    transform, crs = Affine(*d["transform"]), str(d["crs"])
    shape_ = freq.shape
    excl = rasterize([(transform_geom("EPSG:4326", crs, {"type": "Polygon", "coordinates": [site["exclude"]]}), 1)],
                     out_shape=shape_, transform=transform, dtype="uint8").astype(bool)
    often = (freq / n >= MIN_FREQ) & ~excl
    lab, _ = ndimage.label(often)
    col, row = ~transform * tuple(transform_geom(
        "EPSG:4326", crs, {"type": "Point", "coordinates": site["seed"]})["coordinates"])
    seed_label = lab[int(row), int(col)]
    if seed_label == 0:
        raise SystemExit(f"{site['id']}: seed point is not on water - move it in config/sites.json")
    lake = lab == seed_label
    yy, xx = np.ogrid[-MARGIN_PX:MARGIN_PX + 1, -MARGIN_PX:MARGIN_PX + 1]
    area = ndimage.binary_dilation(lake, structure=xx ** 2 + yy ** 2 <= MARGIN_PX ** 2)
    area = ndimage.binary_fill_holes(area) & ~excl
    polys = [shape(g) for g, v in shapes(area.astype("uint8"), mask=area, transform=transform) if v == 1]
    big = max(polys, key=lambda p: p.area)
    big = Polygon(big.exterior).simplify(40)      # metres; drop islands, smooth the staircase
    geo = transform_geom(crs, "EPSG:4326", big.__geo_interface__)
    ring = [[round(x, 4), round(y, 4)] for x, y in geo["coordinates"][0]]
    print(f"{site['id']}: {n} fully clear dates, lake {lake.sum() * 400 / 1e6:.0f} km2 "
          f"ever-water, outline {big.area / 1e6:.0f} km2, {len(ring)} vertices")
    return ring


def dump(cfg):
    """JSON with each [lon, lat] pair on one line, so the file stays readable."""
    text = json.dumps(cfg, indent=1)
    import re
    return re.sub(r"\[\s+(-?[\d.]+),\s+(-?[\d.]+)\s+\]", r"[\1, \2]", text)


def main():
    cfg = json.loads(sites.CONFIG.read_text(encoding="utf-8"))
    for s in cfg["sites"]:
        if s["category"] == "reservoir":
            s["outline"] = outline(s)
    sites.CONFIG.write_text(dump(cfg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
