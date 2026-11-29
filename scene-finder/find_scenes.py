"""
find_scenes.py - list usable Sentinel-2 scenes over Gwadar port.

What this does, in plain words
------------------------------
1. Describes the area we care about (a small box around Gwadar port).
2. Asks a free, public Sentinel-2 catalogue (Earth Search, run by Element 84
   on AWS) for every scene touching that box between two dates.
3. Keeps only scenes whose cloud cover is below a limit you choose.
4. Writes the survivors to a CSV file (date, scene ID, cloud %, tile, link).

No account, API key or extra packages are needed: it uses only the Python
standard library, so `python find_scenes.py` works on a fresh install.

Run it
------
    python find_scenes.py                      # defaults below
    python find_scenes.py --max-cloud 10       # stricter cloud limit
    python find_scenes.py --start 2025-01-01 --end 2025-12-31 --out 2025.csv
"""

import argparse
import csv
import json
import urllib.request
from datetime import datetime

# ---------------------------------------------------------------------------
# STEP 1: Where the catalogue lives.
#
# STAC ("SpatioTemporal Asset Catalog") is a common standard for describing
# satellite images. Any STAC API has a /search endpoint you can send a
# "where + when + filters" question to, and it answers with matching scenes.
# Earth Search hosts Sentinel-2 for free. "sentinel-2-l2a" is the Level-2A
# product: already corrected for the atmosphere (surface reflectance), which
# is what you want for analysis.
# ---------------------------------------------------------------------------
STAC_SEARCH_URL = "https://earth-search.aws.element84.com/v1/search"
COLLECTION = "sentinel-2-l2a"

# ---------------------------------------------------------------------------
# STEP 2: Where on Earth.
#
# A bounding box is [west, south, east, north] in longitude/latitude degrees.
# This box covers Gwadar port, the hammerhead peninsula and the East Bay
# expressway area. Widen it if you want the whole city or new airport.
# Longitude comes first in GIS (x, y), which trips up almost everyone once.
# ---------------------------------------------------------------------------
GWADAR_BBOX = [62.28, 25.08, 62.40, 25.16]

# STEP 3: When, and how cloudy is too cloudy (defaults; override on the
# command line). Cloud cover here is the percentage for the WHOLE scene
# (a ~110 km tile), not just our small box, so treat it as a rough guide.
DEFAULT_START = "2024-10-01"
DEFAULT_END = "2026-11-30"
DEFAULT_MAX_CLOUD = 20


def search_page(url, body):
    """Send one search request and return the decoded JSON answer.

    STAC search accepts a POST with a JSON body. The answer is a GeoJSON
    "FeatureCollection": each feature is one scene, with its footprint
    (geometry) and metadata (properties)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method="POST" if data else "GET",
        headers={"Content-Type": "application/json",
                 "User-Agent": "gwadar-scene-finder/1.0"},
    )
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


def find_scenes(bbox, start, end, max_cloud):
    """STEP 4: Ask the catalogue, following page links until done.

    Results come back in pages (here up to 100 scenes each). When there are
    more, the answer contains a link with rel="next"; we keep following it.
    """
    body = {
        "collections": [COLLECTION],
        "bbox": bbox,
        # An ISO-8601 interval: "start/end". The Z means UTC.
        "datetime": f"{start}T00:00:00Z/{end}T23:59:59Z",
        # The server does the cloud filtering for us, so we download less.
        "query": {"eo:cloud_cover": {"lt": max_cloud}},
        "limit": 100,
    }
    url, scenes = STAC_SEARCH_URL, []
    while True:
        page = search_page(url, body)
        scenes.extend(page.get("features", []))
        nxt = next((l for l in page.get("links", []) if l.get("rel") == "next"), None)
        if not nxt:
            break
        # The next link tells us exactly what to send for the following page.
        url = nxt["href"]
        body = nxt.get("body", body) if nxt.get("method", "GET") == "POST" else None
    return scenes


def tidy(scenes):
    """STEP 5: Turn raw catalogue records into simple rows.

    Sentinel-2 is two satellites (2A, 2B, and since 2025 also 2C) passing
    every ~5 days. Gwadar can sit in more than one tile, so the same date may
    appear twice; we keep the least cloudy scene per date and tile.
    """
    best = {}
    for s in scenes:
        p = s["properties"]
        tile = p.get("grid:code", "").replace("MGRS-", "") or p.get("s2:mgrs_tile", "")
        key = (p["datetime"][:10], tile)
        row = {
            "date": p["datetime"][:10],
            "time_utc": p["datetime"][11:19],
            "scene_id": s["id"],
            "cloud_pct": round(p.get("eo:cloud_cover", -1), 2),
            "tile": tile,
            "satellite": p.get("platform", ""),
            "product_id": p.get("s2:product_uri", ""),
            # A small preview image you can open in a browser to eyeball it.
            "preview": s.get("assets", {}).get("thumbnail", {}).get("href", ""),
        }
        if key not in best or row["cloud_pct"] < best[key]["cloud_pct"]:
            best[key] = row
    return sorted(best.values(), key=lambda r: (r["date"], r["tile"]))


def main():
    ap = argparse.ArgumentParser(description="Find Sentinel-2 scenes over Gwadar port.")
    ap.add_argument("--start", default=DEFAULT_START, help="YYYY-MM-DD")
    ap.add_argument("--end", default=DEFAULT_END, help="YYYY-MM-DD")
    ap.add_argument("--max-cloud", type=float, default=DEFAULT_MAX_CLOUD,
                    help="keep scenes with cloud cover below this %%")
    ap.add_argument("--out", default="gwadar_scenes.csv", help="CSV file to write")
    a = ap.parse_args()
    # Fail early, with a clear error, if a date is typed wrongly.
    for d in (a.start, a.end):
        datetime.strptime(d, "%Y-%m-%d")

    print(f"Searching {COLLECTION} over {GWADAR_BBOX}, {a.start} to {a.end}, "
          f"cloud < {a.max_cloud}% ...")
    rows = tidy(find_scenes(GWADAR_BBOX, a.start, a.end, a.max_cloud))

    # STEP 6: Save the list. CSV opens in Excel, QGIS or pandas.
    fields = ["date", "time_utc", "scene_id", "cloud_pct", "tile",
              "satellite", "product_id", "preview"]
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)

    # A quick summary so you can sanity-check without opening the file.
    print(f"Found {len(rows)} usable scenes across "
          f"{len({r['date'] for r in rows})} dates. Saved to {a.out}")
    per_month = {}
    for r in rows:
        per_month[r["date"][:7]] = per_month.get(r["date"][:7], 0) + 1
    for m in sorted(per_month):
        print(f"  {m}: {'#' * per_month[m]} {per_month[m]}")


if __name__ == "__main__":
    main()
