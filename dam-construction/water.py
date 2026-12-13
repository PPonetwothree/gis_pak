"""Step 4 - where did the river run through the works, each autumn?

Building a dam in a river means moving the river out of the way first: it is
sent through diversion tunnels or a canal, and small dams (cofferdams) upstream
and downstream keep the dam site dry. From above, that shows as a stretch of
river bed that has gone dry, and water where there was none.

For every usable pass (see change.py) a pixel is water if:
  - its water index MNDWI = (green - SWIR) / (green + SWIR) is above 0.1, and
  - it is dark in near-infrared (B08 < 0.15), as water is, and
  - its green is above 0.04, so a deep shadow is not taken for water.
The share of passes in which a pixel is water is its water frequency for that
autumn. Water area = pixels that are water in at least half the passes.

Usage:   python dam-construction/water.py      (after change.py)
Output:  output/water_<site>.csv    per autumn: passes, water hectares in the works zone
                                     and within 500 m of the dam axis
         data/water_<site>.npz      frequency maps for the figures (git-ignored)
"""
import csv

import numpy as np

import common
from common import OUT, sites

YEARS = (2024, 2025, 2026)
NEAR_AXIS_M = 500


def is_water(b):
    g, s, n = b["B03"].astype("float32"), b["B11"].astype("float32"), b["B08"]
    return ((g - s) / (g + s + 1) > 0.1) & (n < 1500) & (g > 400)


def main():
    for site in sites.load("dam-construction"):
        works = common.works_zone(site)
        near = works & (common.works_zone(dict(site, works=dict(site["works"], radius_m=NEAR_AXIS_M))))
        rows = common.quality(site, common.passes(site), works)
        maps, table = {}, []
        for y in YEARS:
            use = [r for r in rows if r["usable"] and r["date"].startswith(str(y))]
            wet = np.zeros(works.shape, "int16")
            seen = np.zeros(works.shape, "int16")
            for r in use:
                b = common.load(r)
                ok = ~np.isin(b["SCL"], common.BAD)
                wet += is_water(b) & ok
                seen += ok
            freq = np.where(seen > 0, wet / np.maximum(seen, 1), np.nan).astype("float32")
            maps[f"freq_{y}"] = freq
            water = freq >= 0.5
            table.append({"autumn": y, "passes": len(use),
                          "water_ha_works": round(float((water & works).sum()) * 0.01, 1),
                          "water_ha_near_axis": round(float((water & near).sum()) * 0.01, 1)})
            print(f"{site['id']} {y}: {len(use)} passes, water {table[-1]['water_ha_works']} ha in works zone, "
                  f"{table[-1]['water_ha_near_axis']} ha within {NEAR_AXIS_M} m of the axis")
        with open(OUT / f"water_{site['id']}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(table[0]))
            w.writeheader()
            w.writerows(table)
        np.savez_compressed(common.DATA / f"water_{site['id']}.npz", **maps)


if __name__ == "__main__":
    main()
