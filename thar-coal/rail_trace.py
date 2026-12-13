"""Step 4 - find the rail link's exact centreline from the imagery.

The route in config/sites.json was traced by eye on a 40 m overview and is up
to ~1 km off. This step finds the real line:

1. Mosaic November 2026 (one west and one east pass) at 20 m and take visible
   brightness. Cloud and shadow are masked.
2. Local contrast = brightness minus the 500 m neighbourhood mean. Fresh
   earthworks, a bare strip through scrub-covered dunes, stand out as a
   bright line.
3. Least-cost path: walking from the mine end to the Chhor end, each pixel
   costs less the brighter it is than its surroundings, and leaving a 3 km
   band around the rough route costs a fortune. The cheapest walk follows the
   bright line. (The first try, sliding the rough route sideways onto the
   brightest point of short cross-sections, failed: the rough route was too
   far off, and dry 2026 made the whole desert brighter than 2024.)
4. Simplify to 30 m (removes the pixel staircase) and save.

Usage:   python thar-coal/rail_trace.py
Output:  "centreline" of thar-rail-link in config/sites.json,
         thar-coal/data/rail_mosaic_2026.npz (git-ignored) for the figures
"""
import csv
import json
import sys
from pathlib import Path

import numpy as np
from rasterio.features import rasterize
from scipy.ndimage import uniform_filter
from shapely.geometry import LineString
from skimage.graph import route_through_array

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
sys.path.insert(0, str(HERE.parent / "reservoirs"))
from pakgeoint import profiles, s2, sites  # noqa: E402
from make_outline import dump  # noqa: E402

PASSES = ("2026-11-08west", "2026-11-25east")
RES = 20
BAND_M = 3000


def mosaic(site):
    rows = {r["date"] + r["kind"]: r for r in csv.DictReader(open(HERE / "data" / "scenes_rail.csv"))}
    lon, lat = zip(*site["route"])
    bbox = (min(lon) - 0.04, min(lat) - 0.03, max(lon) + 0.04, max(lat) + 0.03)
    acc = None
    for key in PASSES:
        b, tr, _ = s2.read_box(rows[key]["prefixes"].split(";"), ["B02", "B03", "B04", "SCL"],
                               bbox, RES, crs=profiles.CRS)
        v = (b["B02"].astype("float32") + b["B03"] + b["B04"]) / 3
        v[(b["B04"] == 0) | np.isin(b["SCL"], (3, 8, 9, 10))] = np.nan
        acc = v if acc is None else np.where(np.isnan(acc), v, acc)
    return acc, tr


def main():
    site = sites.get("thar-rail-link")
    v, tr = mosaic(site)
    np.savez_compressed(HERE / "data" / "rail_mosaic_2026.npz", bright=v, transform=np.array(tr)[:6])
    v = np.nan_to_num(v, nan=float(np.nanmedian(v)))
    contrast = v - uniform_filter(v, 25)
    lon, lat = zip(*site["route"])
    x, y = profiles.warp_xy("EPSG:4326", profiles.CRS, list(lon), list(lat))
    band = LineString(zip(x, y)).buffer(BAND_M)
    inside = rasterize([(band.__geo_interface__, 1)], out_shape=v.shape, transform=tr).astype(bool)
    cost = np.exp(-np.clip(contrast, -200, 600) / 120)
    cost[~inside] = 1e6

    def cell(xx, yy):
        c, r = ~tr * (xx, yy)
        return int(r), int(c)

    path, _ = route_through_array(cost, cell(x[0], y[0]), cell(x[-1], y[-1]),
                                  fully_connected=True, geometric=True)
    path = np.array(path)
    px, py = tr * (path[:, 1] + 0.5, path[:, 0] + 0.5)
    line = LineString(zip(px, py)).simplify(30)
    lon2, lat2 = profiles.to_lonlat(*line.xy)
    print(f"centreline {line.length / 1000:.1f} km, {len(lon2)} vertices")
    cfg = json.loads(sites.CONFIG.read_text(encoding="utf-8"))
    for s in cfg["sites"]:
        if s["id"] == "thar-rail-link":
            s["centreline"] = [[round(a, 5), round(b, 5)] for a, b in zip(lon2, lat2)]
    sites.CONFIG.write_text(dump(cfg) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
