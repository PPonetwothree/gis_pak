"""Step 2 - download what the analyses need (git-ignored caches in thar-coal/data/raw/).

  python thar-coal/download.py mines
      For every monsoon pass in scenes_mines.csv: red (B04), near-infrared (B08)
      and the scene classification (SCL) at 10 m over a box holding both mines.
      -> data/raw/mines/<date>_<spacecraft>.npz  (~5 MB each)

  python thar-coal/download.py rail      (after rail_trace.py)
      For every pass in scenes_rail.csv: cross-sections every 100 m along the
      rail centreline, 600 m wide at 10 m spacing, of blue, green, red and SCL.
      Only boxes along the line are read, not the whole 110 km area.
      -> data/raw/rail/<date>_<kind>.npz  (~0.5 MB each)

Each cache records the scenes it came from and is re-fetched if they change.
"""
import csv
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import profiles, s2, sites  # noqa: E402

RAW = HERE / "data" / "raw"
RAIL_OFFSETS = np.arange(-300, 301, 10)
RAIL_STEP = 100


def mines_box():
    boxes = [s["bbox"] for s in sites.load("mine")]
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def cached(dst, prefixes):
    if not dst.exists():
        return False
    with np.load(dst) as old:
        return "prefixes" in old and str(old["prefixes"]) == prefixes


def fetch_mine(row):
    dst = RAW / "mines" / f"{row['date']}_{row['spacecraft']}.npz"
    if cached(dst, row["prefixes"]):
        return dst, "cached"
    b, tr, crs = s2.read_box(row["prefixes"].split(";"), ["B04", "B08", "SCL"], mines_box(), 10,
                             crs=profiles.CRS)
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, **{k: v for k, v in b.items()}, transform=np.array(tr)[:6], crs=crs,
                        prefixes=row["prefixes"])
    return dst, "new"


def fetch_rail(row, st):
    dst = RAW / "rail" / f"{row['date']}_{row['kind']}.npz"
    if cached(dst, row["prefixes"]):
        return dst, "cached"
    v = profiles.sample(row["prefixes"].split(";"), st, RAIL_OFFSETS, ["B02", "B03", "B04", "SCL"])
    dst.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(dst, **v, km=st["km"], offsets=RAIL_OFFSETS, prefixes=row["prefixes"])
    return dst, "new"


def main(what):
    if what == "mines":
        rows = list(csv.DictReader(open(HERE / "data" / "scenes_mines.csv")))
        job = fetch_mine
    elif what == "rail":
        rows = list(csv.DictReader(open(HERE / "data" / "scenes_rail.csv")))
        st = profiles.stations(sites.get("thar-rail-link")["centreline"], RAIL_STEP)
        job = lambda r: fetch_rail(r, st)  # noqa: E731
    else:
        raise SystemExit("usage: download.py mines|rail")
    with ThreadPoolExecutor(4) as ex:
        for i, (dst, how) in enumerate(ex.map(job, rows), 1):
            print(f"{what} {i}/{len(rows)} {dst.name} {how}", flush=True)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
