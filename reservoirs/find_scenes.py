"""Step 1 - list every Sentinel-2 pass over each reservoir, Nov 2024 to Nov 2026.

A reservoir can lie on several tiles (Tarbela is on four). The satellite images
neighbouring tiles in the same pass, so we group scenes by date and stitch the
tiles of one date together. Some passes only reach part of the site (the edge of
the orbit's swath); those dates are kept here and rejected later if the stitched
image leaves part of the reservoir empty.

Usage:   python reservoirs/find_scenes.py
Output:  reservoirs/data/scenes_<site>.csv   one row per usable date
"""
import csv
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402

START, END = date(2024, 11, 1), date(2026, 11, 30)
MAX_TILE_CLOUD = 60   # % of the whole tile; the per-reservoir check comes later


def main():
    (HERE / "data").mkdir(exist_ok=True)
    for site in sites.load("reservoir"):
        by_date = {}
        for tile in site["tiles"]:
            rows = s2.list_scenes(tile, START, END)
            print(f"{site['id']} {tile}: {len(rows)} scenes", file=sys.stderr)
            for r in rows:
                by_date.setdefault(r["date"], {})[tile] = r
        out = []
        for d, tiles in sorted(by_date.items()):
            cloud = max(t["cloud_cover"] for t in tiles.values())
            if cloud > MAX_TILE_CLOUD:
                continue
            out.append({"date": d, "max_tile_cloud": round(cloud, 1),
                        "tiles": len(tiles),
                        "prefixes": ";".join(tiles[t]["prefix"] for t in site["tiles"] if t in tiles)})
        path = HERE / "data" / f"scenes_{site['id']}.csv"
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["date", "max_tile_cloud", "tiles", "prefixes"])
            w.writeheader()
            w.writerows(out)
        print(f"{site['id']}: {len(out)} dates with tile cloud <= {MAX_TILE_CLOUD}% -> {path}")


if __name__ == "__main__":
    main()
