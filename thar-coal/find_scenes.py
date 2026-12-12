"""Step 1 - list the Sentinel-2 passes the Thar study uses.

Mines (both on tile 42RXN): every pass from July to October 2024, 2025 and 2026.
  The footprint method (mine_footprint.py) asks which ground stays bare through
  the monsoon, when the natural desert greens up, so only the monsoon months are needed.

Rail link (tiles 42RXN, 42RWN, 42RWP, 42RXP): one clear pass per month from each
  of the two orbits that cover the route, Nov 2024 to Nov 2026. The "east" orbit
  covers the mine end fully; the "west" orbit covers the Chhor end. A pass keeps
  only the tiles it actually covers.

Usage:   python thar-coal/find_scenes.py
Output:  thar-coal/data/scenes_mines.csv, thar-coal/data/scenes_rail.csv
"""
import csv
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402

MONSOONS = [(date(y, 7, 1), date(y, 10, 31)) for y in (2024, 2025, 2026)]
RAIL = (date(2024, 11, 1), date(2026, 11, 30))
MAX_NODATA_MINE = 20    # % of tile 42RXN; the mines sit in its middle
MAX_CLOUD_MINE = 70     # % of tile; cloud over the mines is masked per pixel later
MAX_CLOUD_RAIL = 20     # % of tile, for every tile the pass covers


def nodata(scene):
    """% of the tile without data; a few scenes don't record it (then assume full
    cover: empty pixels are caught later anyway)."""
    v = scene.get("nodata_pct")
    return 0 if v is None else v


def write(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print(f"{len(rows)} passes -> {path}")


def mines():
    rows = []
    for start, end in MONSOONS:
        for p in s2.passes(["42RXN"], start, end):
            sc = p["scenes"]["42RXN"]
            if nodata(sc) <= MAX_NODATA_MINE and sc["cloud_cover"] <= MAX_CLOUD_MINE:
                rows.append({"date": p["date"], "spacecraft": p["spacecraft"],
                             "tile_cloud": round(sc["cloud_cover"], 1), "prefixes": sc["prefix"]})
    write(HERE / "data" / "scenes_mines.csv", rows)


def rail():
    site = sites.get("thar-rail-link")
    best = {}
    for p in s2.passes(site["tiles"], *RAIL):
        covered = {t: s for t, s in p["scenes"].items() if nodata(s) < 95}
        if not covered:
            continue
        if "42RXN" in p["scenes"] and nodata(p["scenes"]["42RXN"]) < 10:
            kind = "east"
        elif "42RWP" in p["scenes"] and nodata(p["scenes"]["42RWP"]) < 10:
            kind = "west"
        else:
            continue
        cloud = max(s["cloud_cover"] for s in covered.values())
        if cloud > MAX_CLOUD_RAIL:
            continue
        key = (p["date"][:7], kind)
        if key not in best or cloud < best[key]["tile_cloud"]:
            best[key] = {"date": p["date"], "spacecraft": p["spacecraft"], "kind": kind,
                         "tile_cloud": round(cloud, 1),
                         "prefixes": ";".join(s["prefix"] for s in covered.values())}
    write(HERE / "data" / "scenes_rail.csv", sorted(best.values(), key=lambda r: (r["date"], r["kind"])))


if __name__ == "__main__":
    (HERE / "data").mkdir(exist_ok=True)
    mines()
    rail()
