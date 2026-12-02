"""Download only the Gwadar area of interest (AOI) from selected Sentinel-2 scenes.

Cloud-Optimised GeoTIFFs let GDAL read a small window over HTTP, so we pull a
few MB per band instead of the whole 110 km tile.

Bands kept (all resampled to a common 10 m grid):
  B02 blue, B03 green, B04 red, B08 NIR (10 m), B11 SWIR-1 (20 m), SCL scene class (20 m)

Usage:  python src/download_aoi.py
Output: data/raw/<date>.tif  (6-band stack, uint16, UTM 41N)
"""
import os
from pathlib import Path

import numpy as np
import rasterio
from rasterio.enums import Resampling
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
os.environ.setdefault("CPL_VSIL_CURL_ALLOWED_EXTENSIONS", ".tif")
if Path("/root/.ccr/ca-bundle.crt").exists():  # cloud sandbox proxy CA
    os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")

BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/41/R/MH"
# AOI: Gwadar peninsula, East & West Bay, Free Zone North, new airport
AOI_LONLAT = (62.22, 25.05, 62.62, 25.315)  # west, south, east, north
SCENES = {
    "2024-11-19": "2024/11/S2B_41RMH_20241119_0_L2A",
    "2025-05-23": "2025/5/S2C_41RMH_20250523_0_L2A",
    "2025-11-19": "2025/11/S2C_41RMH_20251119_0_L2A",
    "2026-05-03": "2026/5/S2B_41RMH_20260503_0_L2A",
    "2026-11-14": "2026/11/S2C_41RMH_20261114_0_L2A",
}
BANDS = ["B02", "B03", "B04", "B08", "B11", "SCL"]
OUT = Path(__file__).resolve().parents[1] / "data/raw"


def fetch(date: str, path: str) -> Path:
    dst = OUT / f"{date}.tif"
    if dst.exists():
        return dst
    ref = f"/vsicurl/{BUCKET}/{path}/B04.tif"
    with rasterio.open(ref) as src:
        bounds = transform_bounds("EPSG:4326", src.crs, *AOI_LONLAT)
        win = from_bounds(*bounds, src.transform).round_offsets().round_lengths()
        transform = src.window_transform(win)
        h, w, crs = int(win.height), int(win.width), src.crs
    stack = np.zeros((len(BANDS), h, w), dtype="uint16")
    for i, b in enumerate(BANDS):
        with rasterio.open(f"/vsicurl/{BUCKET}/{path}/{b}.tif") as src:
            bwin = from_bounds(*bounds, src.transform)
            stack[i] = src.read(1, window=bwin, out_shape=(h, w),
                                resampling=Resampling.nearest)
    profile = dict(driver="GTiff", height=h, width=w, count=len(BANDS), dtype="uint16",
                   crs=crs, transform=transform, compress="deflate")
    with rasterio.open(dst, "w", **profile) as out:
        out.write(stack)
        out.descriptions = tuple(BANDS)
    return dst


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for d, p in SCENES.items():
        f = fetch(d, p)
        print(d, f, f"{f.stat().st_size/1e6:.1f} MB")
