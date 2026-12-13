"""Sentinel-2 L2A access straight from the public AWS bucket (no account, no API key).

The bucket s3://sentinel-cogs (Element 84, AWS Open Data) stores every scene as
Cloud-Optimised GeoTIFFs, one file per band, under

    sentinel-s2-l2a-cogs/<zone>/<band>/<square>/<year>/<month>/<scene id>/<band>.tif

e.g. sentinel-s2-l2a-cogs/43/S/BT/2025/11/S2A_43SBT_20251102_0_L2A/B04.tif

Two things this module does:

1. list_scenes(tile, start, end): every scene of one MGRS tile in a date range,
   with its cloud cover, read from each scene's small JSON metadata file.
2. read_box(prefixes, bands, bbox, res): read only the pixels inside a lon/lat box,
   at a chosen resolution, from one or more tiles taken on the same pass, and
   stitch them onto one grid. A site that straddles a tile edge (Tarbela sits on
   four) then looks like a single image.
"""
from __future__ import annotations

import os
import re
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date

import numpy as np
import requests

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
os.environ.setdefault("GDAL_HTTP_MAX_RETRY", "4")
os.environ.setdefault("GDAL_HTTP_RETRY_DELAY", "2")
if os.path.exists("/root/.ccr/ca-bundle.crt"):  # cloud sandbox proxy CA
    os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")
    os.environ.setdefault("REQUESTS_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")

import rasterio  # noqa: E402  (after the GDAL settings above)
from rasterio.enums import Resampling  # noqa: E402
from rasterio.transform import from_origin  # noqa: E402
from rasterio.vrt import WarpedVRT  # noqa: E402
from rasterio.warp import transform_bounds  # noqa: E402

BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com"
ROOT = "sentinel-s2-l2a-cogs"

# Scene classification layer (SCL) classes, from the Sentinel-2 L2A product guide
SCL_NODATA, SCL_SATURATED, SCL_DARK, SCL_SHADOW = 0, 1, 2, 3
SCL_VEG, SCL_BARE, SCL_WATER, SCL_UNCLASSIFIED = 4, 5, 6, 7
SCL_CLOUD_MED, SCL_CLOUD_HIGH, SCL_CIRRUS, SCL_SNOW = 8, 9, 10, 11
SCL_BAD = (SCL_NODATA, SCL_SATURATED, SCL_SHADOW, SCL_CLOUD_MED, SCL_CLOUD_HIGH, SCL_CIRRUS)


def _months(start: date, end: date):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield y, m
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)


def _get(url: str, tries: int = 5) -> requests.Response:
    """GET with retries and back-off; raises after the last try."""
    for attempt in range(tries):
        try:
            r = requests.get(url, timeout=60)
            if r.status_code == 404 or r.ok:
                return r
            r.raise_for_status()
        except requests.RequestException as e:
            if attempt == tries - 1:
                raise RuntimeError(f"{url} failed {tries} times: {e}") from e
            time.sleep(2 ** attempt)


def _list_prefixes(prefix: str) -> list[str]:
    r = _get(f"{BUCKET}/?list-type=2&delimiter=/&prefix={prefix}")
    r.raise_for_status()
    return re.findall(r"<Prefix>([^<]+)</Prefix>", r.text)[1:]


def _meta(prefix: str) -> dict | None:
    """A scene's metadata. Network errors are retried, then raised: silently
    skipping a scene would quietly change which tiles a pass has."""
    sid = prefix.rstrip("/").split("/")[-1]
    r = _get(f"{BUCKET}/{prefix}{sid}.json")
    if r.status_code == 404:
        return None                  # listed folder without metadata: genuinely no scene
    p = r.json()["properties"]
    return {
        "scene_id": sid,
        "spacecraft": sid[:3],          # S2A, S2B or S2C
        "datetime": p["datetime"],
        "date": p["datetime"][:10],
        "cloud_cover": p.get("eo:cloud_cover"),
        "nodata_pct": p.get("s2:nodata_pixel_percentage"),
        "prefix": prefix,
    }


def list_scenes(tile: str, start: date, end: date, workers: int = 16) -> list[dict]:
    """All L2A scenes of an MGRS tile (e.g. '43SBT') between two dates."""
    path = f"{tile[:2]}/{tile[2]}/{tile[3:]}"
    prefixes = []
    for y, m in _months(start, end):
        prefixes += _list_prefixes(f"{ROOT}/{path}/{y}/{m}/")
    with ThreadPoolExecutor(workers) as ex:
        rows = [r for r in ex.map(_meta, prefixes) if r]
    rows = [dict(r, tile=tile) for r in rows if start.isoformat() <= r["date"] <= end.isoformat()]
    # A pass is sometimes processed twice (…_0_L2A and …_1_L2A): keep the latest.
    # Two satellites can image the same tile on the same day; those are separate
    # passes, so the spacecraft is part of the key.
    best = {}
    for r in sorted(rows, key=lambda r: r["scene_id"]):
        best[(r["tile"], r["date"], r["spacecraft"])] = r
    return sorted(best.values(), key=lambda r: r["date"])


def passes(tiles: list[str], start: date, end: date) -> list[dict]:
    """Group the scenes of several tiles into satellite passes.

    One pass = one spacecraft on one date; its tiles were imaged within seconds of
    each other and can be stitched. Scenes from different spacecraft are never
    put in the same pass, even on the same day. Returns, oldest first:
        {"date", "spacecraft", "scenes": {tile: scene}, "max_tile_cloud"}
    """
    out = {}
    for tile in tiles:
        for r in list_scenes(tile, start, end):
            out.setdefault((r["date"], r["spacecraft"]), {})[tile] = r
    return [{"date": d, "spacecraft": sc, "scenes": sc_tiles,
             "max_tile_cloud": max(t["cloud_cover"] for t in sc_tiles.values())}
            for (d, sc), sc_tiles in sorted(out.items())]


def grid_for(bbox: tuple, crs: str, res: float):
    """A north-up grid in `crs` covering a lon/lat box, snapped to `res` metres."""
    w, s, e, n = transform_bounds("EPSG:4326", crs, *bbox)
    w, s = np.floor(w / res) * res, np.floor(s / res) * res
    e, n = np.ceil(e / res) * res, np.ceil(n / res) * res
    width, height = int(round((e - w) / res)), int(round((n - s) / res))
    return from_origin(w, n, res, res), width, height


def read_box(prefixes: list[str], bands: list[str], bbox: tuple, res: float = 20,
             crs: str | None = None) -> tuple[dict, object, str]:
    """Read `bands` inside a lon/lat `bbox` from one or more scenes of the same pass.

    Every band is resampled (nearest neighbour) to one grid of `res` metres, in
    the CRS of the first scene unless `crs` is given. Where tiles overlap, the
    first scene with data wins. Returns ({band: 2-D array}, transform, crs).
    """
    if crs is None:
        with rasterio.open(f"/vsicurl/{BUCKET}/{prefixes[0]}{bands[0]}.tif") as src:
            crs = src.crs.to_string()
    transform, width, height = grid_for(bbox, crs, res)
    out = {}
    for b in bands:
        arr = np.zeros((height, width), dtype="uint16")
        for p in prefixes:
            with rasterio.open(f"/vsicurl/{BUCKET}/{p}{b}.tif") as src, \
                    WarpedVRT(src, crs=crs, transform=transform, width=width, height=height,
                              resampling=Resampling.nearest, nodata=0) as vrt:
                part = vrt.read(1)
            fill = (arr == 0) & (part != 0)
            arr[fill] = part[fill]
        out[b] = arr
    return out, transform, crs
