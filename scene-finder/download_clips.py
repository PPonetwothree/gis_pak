"""
download_clips.py - download one clear Sentinel-2 image per quarter, clipped
to Gwadar port, ready for change detection.

What this does, in plain words
------------------------------
1. Reads gwadar_scenes.csv (made by find_scenes.py) and picks ONE scene per
   calendar quarter: the least cloudy one.
2. For each pick, asks the Earth Search catalogue for that scene's full
   record, which lists a web link for every band (colour channel).
3. Opens four bands (blue, green, red, near-infrared) straight from the
   cloud and reads ONLY the small rectangle around the port, not the whole
   ~110 km tile. That is the "windowed read" trick.
4. Saves the four bands together as one GeoTIFF per date (keeps the map
   position, so it lines up in QGIS) plus a true-colour PNG to look at.
5. Writes imagery/picks.csv listing what was picked and the file names.

Files that already exist are skipped, so running it again is quick.

Run it (from the project's virtual environment, which has rasterio):
    D:\\GIS_Pakistan\\.venv\\Scripts\\python.exe download_clips.py
"""

import csv
import json
import urllib.request
from datetime import date
from pathlib import Path

import numpy as np
import rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import Window
from PIL import Image

# ---------------------------------------------------------------------------
# STEP 0: Settings.
#
# GDAL is the engine inside rasterio that actually reads the files. These
# options make reading over the internet fast and polite:
#  - AWS_NO_SIGN_REQUEST: the Sentinel-2 bucket is public, no login needed.
#  - GDAL_DISABLE_READDIR_ON_OPEN: don't list the whole folder on the server
#    before opening a file (that listing is slow and useless here).
#  - CPL_VSIL_CURL_ALLOWED_EXTENSIONS: only treat .tif links as files.
# ---------------------------------------------------------------------------
GDAL_OPTIONS = {
    "AWS_NO_SIGN_REQUEST": "YES",
    "GDAL_DISABLE_READDIR_ON_OPEN": "EMPTY_DIR",
    "CPL_VSIL_CURL_ALLOWED_EXTENSIONS": ".tif",
    "GDAL_HTTP_MAX_RETRY": "4",
    "GDAL_HTTP_RETRY_DELAY": "2",
}

ITEM_URL = ("https://earth-search.aws.element84.com/v1/collections/"
            "sentinel-2-l2a/items/{scene_id}")

# Same box as find_scenes.py: [west, south, east, north] in degrees.
GWADAR_BBOX = [62.28, 25.08, 62.40, 25.16]

# The four bands we keep, in the order they go into the output file.
# Left: the name Earth Search uses for the asset. Right: the official
# Sentinel-2 band number, which is what most tutorials call them.
BANDS = [("blue", "B02"), ("green", "B03"), ("red", "B04"), ("nir", "B08")]

# The quarters we want, as (year, quarter number). 2024-Q4 ... 2026-Q4.
QUARTERS = [(2024, 4)] + [(y, q) for y in (2025, 2026) for q in (1, 2, 3, 4)]

HERE = Path(__file__).resolve().parent          # the scene-finder folder
SCENES_CSV = HERE / "gwadar_scenes.csv"
OUT_DIR = HERE / "imagery"

# Scene Classification Layer (SCL) codes that mean "can't see the ground".
# SCL is an extra 20 m layer ESA ships with every L2A scene that labels each
# pixel: 3 = cloud shadow, 8 = medium cloud, 9 = thick cloud, 10 = thin
# cirrus. We use it to measure cloud over the PORT itself, because the
# cloud_pct in the CSV is for the whole 110 km tile.
SCL_CLOUDY = [3, 8, 9, 10]


# ---------------------------------------------------------------------------
# STEP 1: Pick one scene per quarter.
# ---------------------------------------------------------------------------
def quarter_of(d):
    """Return (year, quarter) for a date. Jan-Mar is Q1, Apr-Jun Q2, etc."""
    return d.year, (d.month - 1) // 3 + 1


def mid_quarter(year, q):
    """The middle day of a quarter, used to break ties between equally
    clear scenes: a date near the middle keeps the quarters evenly spaced,
    which makes change between them easier to compare."""
    start = date(year, 3 * q - 2, 1)
    end = date(year + 1, 1, 1) if q == 4 else date(year, 3 * q + 1, 1)
    return start + (end - start) / 2


def rank_scenes(csv_path):
    """Return {quarter label: that quarter's scenes, best first}.

    "Best" = lowest cloud_pct; if two are equally clear, the one closer to
    mid-quarter comes first. We keep the whole ranked list, not just the
    winner, because the winner can still turn out to be unusable (see
    STEP 1b) and then we fall back to the runner-up."""
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["_date"] = date.fromisoformat(r["date"])
        r["_cloud"] = float(r["cloud_pct"])

    ranked = {}
    for year, q in QUARTERS:
        mid = mid_quarter(year, q)
        in_q = [r for r in rows if quarter_of(r["_date"]) == (year, q)]
        # Sorting by a tuple sorts by the first value, then the second.
        in_q.sort(key=lambda r: (r["_cloud"], abs((r["_date"] - mid).days)))
        for r in in_q:
            r["_mid"] = mid
        ranked[f"{year}-Q{q}"] = in_q
    return ranked


def explain(chosen, ranked_list, rejected):
    """One line of plain English saying why this scene won."""
    ties = [r for r in ranked_list if r["_cloud"] == chosen["_cloud"]]
    if rejected:
        why = (f"best of the rest after skipping "
               f"{', '.join(rejected)} (port box mostly empty)")
    elif len(ties) > 1:
        why = (f"tied lowest cloud with {len(ties) - 1} other date(s); "
               f"nearest to mid-quarter {chosen['_mid']}")
    else:
        why = f"lowest cloud of {len(ranked_list)} scenes"
    return why


# ---------------------------------------------------------------------------
# STEP 2: Fetch the scene's catalogue record (a "STAC item").
#
# It is a JSON file. Its "assets" section has one entry per file belonging
# to the scene: each band, the thumbnail, metadata... each with an "href"
# (web link). Bands are stored as Cloud-Optimized GeoTIFFs on AWS S3.
# ---------------------------------------------------------------------------
def get_item(scene_id):
    req = urllib.request.Request(ITEM_URL.format(scene_id=scene_id),
                                 headers={"User-Agent": "gwadar-scene-finder/1.0"})
    with urllib.request.urlopen(req, timeout=60) as resp:
        return json.load(resp)


# ---------------------------------------------------------------------------
# STEP 3: Work out which pixels to read.
#
# Our box is in longitude/latitude, but the image is stored in UTM zone 41N
# (EPSG:32641), where positions are metres east/north. So we first convert
# the box's corners to UTM metres, then ask the file which pixel row/column
# those metres fall in. The result is a "window": a rectangle of pixels
# (start column, start row, width, height).
# ---------------------------------------------------------------------------
def window_for_bbox(src, bbox):
    left, bottom, right, top = transform_bounds("EPSG:4326", src.crs, *bbox)
    # src.index(x, y) -> (row, col) of the pixel containing that point.
    row_top, col_left = src.index(left, top)
    row_bottom, col_right = src.index(right, bottom)
    return Window(col_left, row_top, col_right - col_left, row_bottom - row_top)


def read_clip(href, bbox):
    """Open a band over the internet and read just our window.

    A Cloud-Optimized GeoTIFF is organised in small square tiles with an
    index at the start of the file. GDAL reads the index, works out which
    tiles cover our window and fetches only those bytes (HTTP "range
    requests"). So we download well under 1% of the ~100+ MB band file."""
    with rasterio.open(href) as src:
        win = window_for_bbox(src, bbox)
        data = src.read(1, window=win)
        # The window's own transform: the maths that turns pixel row/col
        # into map coordinates for the CLIPPED image. Without it, the saved
        # file would not know where on Earth it is.
        transform = src.window_transform(win)
        return data, transform, src.crs, src.nodata


# ---------------------------------------------------------------------------
# STEP 4: Save the results.
# ---------------------------------------------------------------------------
def save_geotiff(path, bands, transform, crs, nodata, item):
    """Write the four bands into one file, band 1 = B02 ... band 4 = B08."""
    stack = np.stack(bands)                          # shape: (4, rows, cols)
    profile = {
        "driver": "GTiff",
        "count": stack.shape[0],
        "height": stack.shape[1],
        "width": stack.shape[2],
        "dtype": stack.dtype,                        # uint16, like the source
        "crs": crs,
        "transform": transform,
        "nodata": nodata,                            # 0 = "no data here"
        "compress": "deflate",                       # lossless, smaller file
        "tiled": True,
    }
    with rasterio.open(path, "w", **profile) as dst:
        dst.write(stack)
        for i, (_, s2_name) in enumerate(BANDS, start=1):
            dst.set_band_description(i, s2_name)
        # Pixel values are whole numbers: reflectance x 10000 (reflectance
        # is the share of sunlight bounced back: 0 = black, 1 = all of it).
        # Since 2022 ESA adds +1000 to every value, but Earth Search
        # subtracts it again and says so with "boa_offset_applied". In that
        # case: reflectance = value / 10000, no offset. (The catalogue's
        # raster:bands still lists offset -0.1, which would subtract it a
        # second time, so we don't copy that number.)
        p = item["properties"]
        offset = 0.0 if p.get("earthsearch:boa_offset_applied") else -0.1
        dst.update_tags(scene_id=item["id"], datetime=p["datetime"],
                        reflectance_scale="0.0001",
                        reflectance_offset=str(offset))


def save_rgb_png(path, red, green, blue, nodata):
    """True-colour preview: red, green and blue bands into one picture.

    Raw values are mostly small (dark), so we stretch each band: the 2nd
    percentile becomes black and the 98th becomes white. Using percentiles
    rather than min/max stops a few very bright pixels (white roofs, glint
    on water) from making everything else look dark."""
    valid = red != nodata
    channels = []
    for band in (red, green, blue):
        lo, hi = np.percentile(band[valid], (2, 98)) if valid.any() else (0, 1)
        scaled = (band.astype("float32") - lo) / max(hi - lo, 1) * 255
        channels.append(np.clip(scaled, 0, 255).astype("uint8"))
    rgb = np.dstack(channels)                        # shape: (rows, cols, 3)
    rgb[~valid] = 0                                  # no-data shows as black
    Image.fromarray(rgb, "RGB").save(path)


# ---------------------------------------------------------------------------
# STEP 1b: Check the scene really covers the port.
#
# A satellite photographs a strip ~290 km wide as it flies over. A tile
# that sits on the edge of a strip is only partly imaged; the rest is
# "no data" (stored as 0). Such a scene can report 0% cloud simply because
# there is hardly any picture to have cloud in! So before downloading, we
# read the small SCL layer over our box and measure two things:
#   coverage  = % of the box that actually has image data
#   port cloud = % of the imaged part that is cloud or cloud shadow
# ---------------------------------------------------------------------------
MIN_COVERAGE_PCT = 99


def check_box(item, bbox):
    scl, _, _, nodata = read_clip(item["assets"]["scl"]["href"], bbox)
    valid = scl != (nodata if nodata is not None else 0)
    coverage = round(100 * valid.mean(), 1)
    cloud = round(100 * np.isin(scl[valid], SCL_CLOUDY).mean(), 1) if valid.any() else None
    return coverage, cloud


# ---------------------------------------------------------------------------
# Main: tie the steps together.
# ---------------------------------------------------------------------------
def main():
    OUT_DIR.mkdir(exist_ok=True)

    print("Picking one scene per quarter from", SCENES_CSV.name)
    ranked = rank_scenes(SCENES_CSV)

    out_rows = []
    with rasterio.Env(**GDAL_OPTIONS):
        # STEP 1 + 1b: walk down each quarter's ranking until a scene
        # actually covers the port box.
        picks = []
        for quarter, candidates in ranked.items():
            rejected = []
            for c in candidates:
                item = get_item(c["scene_id"])
                coverage, cloud = check_box(item, GWADAR_BBOX)
                if coverage >= MIN_COVERAGE_PCT:
                    c.update(quarter=quarter, item=item, coverage=coverage,
                             port_cloud=cloud,
                             why=explain(c, candidates, rejected))
                    picks.append(c)
                    break
                print(f"  {quarter}: {c['date']} covers only {coverage}% of "
                      f"the box, trying the next best")
                rejected.append(c["date"])
            else:
                print(f"  {quarter}: no scene covers the box, skipping")

        print(f"\n  {'quarter':8} {'date':10} {'tile%':>6} {'port%':>6}  "
              f"{'scene_id':26} why")
        for p in picks:
            print(f"  {p['quarter']:8} {p['date']:10} {p['_cloud']:6.2f} "
                  f"{p['port_cloud']:6.1f}  {p['scene_id']:26} {p['why']}")
        print("  (tile% = cloud over the whole tile; port% = cloud/shadow "
              "over our box, from SCL)\n")

        for p in picks:
            tif = OUT_DIR / f"gwadar_{p['date']}_B2348.tif"
            png = OUT_DIR / f"gwadar_{p['date']}_rgb.png"
            item = p["item"]

            if tif.exists() and png.exists():
                print(f"{p['date']}: already downloaded, skipping")
            else:
                print(f"{p['date']}: downloading {p['scene_id']} ...")
                bands, transform, crs, nodata = [], None, None, None
                for asset_key, s2_name in BANDS:
                    data, t, c, nd = read_clip(item["assets"][asset_key]["href"],
                                               GWADAR_BBOX)
                    # All four bands are 10 m on the same grid, so their
                    # windows must match exactly. Check rather than assume.
                    if transform is not None and (t != transform or
                                                  data.shape != bands[0].shape):
                        raise RuntimeError(f"{s2_name} grid differs from B02")
                    bands.append(data)
                    transform, crs, nodata = t, c, nd
                    print(f"    {s2_name} ({asset_key}): {data.shape[1]} x "
                          f"{data.shape[0]} px")
                save_geotiff(tif, bands, transform, crs, nodata, item)
                save_rgb_png(png, bands[2], bands[1], bands[0], nodata)

            out_rows.append({
                "date": p["date"], "scene_id": p["scene_id"],
                "cloud_pct": p["cloud_pct"], "port_cloud_pct": p["port_cloud"],
                "box_coverage_pct": p["coverage"],
                "quarter": p["quarter"], "why": p["why"],
                "geotiff": tif.name, "preview": png.name,
            })

    # STEP 5: a small index of what we made.
    picks_csv = OUT_DIR / "picks.csv"
    with open(picks_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out_rows[0]))
        w.writeheader()
        w.writerows(out_rows)
    print(f"\nDone: {len(out_rows)} dates. Index written to {picks_csv}")


if __name__ == "__main__":
    main()
