"""Find the clearest Sentinel-2 L2A scenes over Gwadar for each target month.

Data source: Sentinel-2 Cloud-Optimised GeoTIFFs on AWS Open Data
(s3://sentinel-cogs, maintained by Element 84). We list the public bucket
directly, so no STAC API or login is needed.

Usage:  python src/find_scenes.py            -> writes data/processed/scenes.csv
"""
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pandas as pd
import requests

BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com"
TILE = "41/R/MH"  # MGRS tile 41RMH covers Gwadar city, port and new airport
# Months we sample: every ~6 months across the 2-year window, dry season preferred
MONTHS = ["2024/11", "2025/5", "2025/11", "2026/5", "2026/11"]
OUT = Path(__file__).resolve().parents[1] / "data/processed/scenes.csv"


def list_prefixes(prefix: str) -> list[str]:
    r = requests.get(f"{BUCKET}/?list-type=2&delimiter=/&prefix={prefix}", timeout=60)
    r.raise_for_status()
    return re.findall(r"<Prefix>([^<]+)</Prefix>", r.text)[1:]


def scene_meta(prefix: str) -> dict:
    sid = prefix.rstrip("/").split("/")[-1]
    d = requests.get(f"{BUCKET}/{prefix}{sid}.json", timeout=60).json()
    p = d["properties"]
    return {
        "scene_id": sid,
        "datetime": p["datetime"],
        "cloud_cover": p["eo:cloud_cover"],
        "nodata_pct": p["s2:nodata_pixel_percentage"],
        "prefix": prefix,
    }


def main() -> None:
    rows = []
    for month in MONTHS:
        prefixes = list_prefixes(f"sentinel-s2-l2a-cogs/{TILE}/{month}/")
        with ThreadPoolExecutor(8) as ex:
            metas = list(ex.map(scene_meta, prefixes))
        for m in metas:
            m["month"] = month
        rows.extend(metas)
        print(f"{month}: {len(metas)} scenes", file=sys.stderr)
    df = pd.DataFrame(rows).sort_values(["month", "cloud_cover"])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(OUT, index=False)
    # Clearest scene per month with near-complete coverage
    best = df[df.nodata_pct < 10].groupby("month").head(3)
    print(best[["month", "scene_id", "cloud_cover", "nodata_pct"]].to_string(index=False))


if __name__ == "__main__":
    main()
