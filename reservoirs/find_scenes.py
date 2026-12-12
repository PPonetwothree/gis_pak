"""Step 1 - list every Sentinel-2 pass over each reservoir, Nov 2024 to Nov 2026.

A reservoir can lie on several tiles (Tarbela is on four). One satellite images
neighbouring tiles in the same pass, so we group scenes by date *and spacecraft*
and stitch the tiles of one pass together. Two satellites (Sentinel-2A, 2B, 2C)
can both see part of the site on the same day; those are separate passes with
their own cloud and light, so they are never stitched together. If a date has
more than one pass, we keep the one that covers the most tiles (then the least
cloudy). Some passes only reach part of the site (the edge of the orbit's
swath); they are kept here and rejected later if the stitched image leaves part
of the reservoir empty.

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
        passes = {}   # (date, spacecraft) -> {tile: scene}
        for tile in site["tiles"]:
            rows = s2.list_scenes(tile, START, END)
            print(f"{site['id']} {tile}: {len(rows)} scenes", file=sys.stderr)
            for r in rows:
                passes.setdefault((r["date"], r["spacecraft"]), {})[tile] = r
        by_date = {}
        for (d, _), tiles in passes.items():
            by_date.setdefault(d, []).append(tiles)
        out = []
        for d, options in sorted(by_date.items()):
            tiles = min(options, key=lambda t: (-len(t), max(s["cloud_cover"] for s in t.values())))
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
