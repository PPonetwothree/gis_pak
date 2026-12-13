"""Step 1 - list the autumn Sentinel-2 passes over each dam site, 2024 to 2026.

Only late September to mid-December is used. After the monsoon the air is
clear, snow has not yet reached the valley floors, and river flow is low.
Comparing the same weeks each year also means the sun stands at about the same
height, which matters in steep valleys where shadows move a lot through the
year. One pass = one spacecraft on one date (see s2.passes); a date with
several passes keeps the one covering the most tiles, then the least cloudy.

Usage:   python dam-construction/find_scenes.py
Output:  dam-construction/data/scenes_<site>.csv   one row per pass
"""
import csv
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402

YEARS = (2024, 2025, 2026)
SEASON = ((9, 20), (12, 15))   # (month, day) to (month, day)
MAX_TILE_CLOUD = 40            # % of the whole tile; cloud over the works is checked later


def main():
    (HERE / "data").mkdir(exist_ok=True)
    for site in sites.load("dam-construction"):
        out = []
        for y in YEARS:
            by_date = {}
            for p in s2.passes(site["tiles"], date(y, *SEASON[0]), date(y, *SEASON[1])):
                by_date.setdefault(p["date"], []).append(p)
            for d, options in sorted(by_date.items()):
                p = min(options, key=lambda p: (-len(p["scenes"]), p["max_tile_cloud"]))
                if p["max_tile_cloud"] > MAX_TILE_CLOUD:
                    continue
                out.append({"date": d, "spacecraft": p["spacecraft"],
                            "tile_cloud": round(p["max_tile_cloud"], 1),
                            "prefixes": ";".join(p["scenes"][t]["prefix"] for t in site["tiles"]
                                                 if t in p["scenes"])})
        path = HERE / "data" / f"scenes_{site['id']}.csv"
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=["date", "spacecraft", "tile_cloud", "prefixes"])
            w.writeheader()
            w.writerows(out)
        print(f"{site['id']}: {len(out)} passes -> {path}")


if __name__ == "__main__":
    main()
