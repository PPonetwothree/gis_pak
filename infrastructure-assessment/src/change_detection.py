"""Bi-temporal change detection over Gwadar (Sentinel-2, 10 m).

Method (deliberately simple and explainable — good for learning):
 1. Mask clouds/shadows using the Scene Classification Layer (SCL).
 2. Compute spectral indices for each date:
       NDWI  = (G - NIR) / (G + NIR)       water
       NDBI  = (SWIR - NIR) / (SWIR + NIR) built-up / bare
       NDVI  = (NIR - R) / (NIR + R)       vegetation
 3. Change Vector Analysis: Euclidean distance between the two dates'
    normalised reflectance vectors (B,G,R,NIR,SWIR). Large distance = change.
 4. Threshold at mean + k*std, clean with morphology, polygonise, drop
    blobs under a minimum area.
 5. Separately, flag land<->water transitions (reclamation / dredging).

Usage: python src/change_detection.py 2024-11-19 2026-11-14
Output: data/processed/change_<t0>_<t1>.gpkg  (polygons with stats)
        data/processed/change_<t0>_<t1>.tif   (change magnitude raster)
"""
import sys
from pathlib import Path

import geopandas as gpd
import numpy as np
import rasterio
from rasterio import features
from scipy import ndimage
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
RAW, PROC = ROOT / "data/raw", ROOT / "data/processed"
BAD_SCL = {0, 1, 3, 8, 9, 10}  # nodata, saturated, shadow, cloud med/high, cirrus
K_STD = 3.0
MIN_AREA_HA = 1.0


def load(date):
    with rasterio.open(RAW / f"{date}.tif") as s:
        a = s.read().astype("float32")
        prof = s.profile
    b, g, r, nir, swir, scl = a
    refl = np.stack([b, g, r, nir, swir]) / 10000.0
    valid = ~np.isin(scl.astype(int), list(BAD_SCL))
    eps = 1e-6
    idx = {
        "ndwi": (g - nir) / (g + nir + eps),
        "ndbi": (swir - nir) / (swir + nir + eps),
        "ndvi": (nir - r) / (nir + r + eps),
    }
    return refl, idx, valid, prof


def run(t0, t1):
    r0, i0, v0, prof = load(t0)
    r1, i1, v1, _ = load(t1)
    valid = v0 & v1

    # Radiometric normalisation: match each band's mean/std on stable land pixels
    land = valid & (i0["ndwi"] < 0) & (i1["ndwi"] < 0)
    r1n = np.empty_like(r1)
    for k in range(r1.shape[0]):
        m0, s0 = r0[k][land].mean(), r0[k][land].std()
        m1, s1 = r1[k][land].mean(), r1[k][land].std()
        r1n[k] = (r1[k] - m1) / s1 * s0 + m0

    mag = np.sqrt(((r1n - r0) ** 2).sum(0))
    mag[~valid] = 0

    water0, water1 = i0["ndwi"] > 0.05, i1["ndwi"] > 0.05
    # Ignore open sea (turbidity/sun-glint changes are not infrastructure)
    both_water = water0 & water1
    stats_px = valid & ~both_water
    thr = mag[stats_px].mean() + K_STD * mag[stats_px].std()
    change = (mag > thr) & stats_px
    change = ndimage.binary_opening(change, iterations=1)
    change = ndimage.binary_closing(change, iterations=2)

    reclaimed = valid & water0 & ~water1   # sea -> land (reclamation, breakwater)
    flooded = valid & ~water0 & water1     # land -> water (dredging, ponds)
    reclaimed = ndimage.binary_opening(reclaimed, iterations=1)
    flooded = ndimage.binary_opening(flooded, iterations=1)

    d_ndbi = i1["ndbi"] - i0["ndbi"]
    d_ndvi = i1["ndvi"] - i0["ndvi"]
    px_ha = abs(prof["transform"].a * prof["transform"].e) / 1e4

    recs = []
    for label, mask in (("surface_change", change),
                        ("sea_to_land", reclaimed),
                        ("land_to_water", flooded)):
        lab, n = ndimage.label(mask)
        if n == 0:
            continue
        sizes = ndimage.sum(mask, lab, range(1, n + 1))
        keep = np.isin(lab, np.nonzero(sizes * px_ha >= MIN_AREA_HA)[0] + 1)
        lab = np.where(keep, lab, 0).astype("int32")
        for geom, val in features.shapes(lab, mask=lab > 0, transform=prof["transform"]):
            m = lab == val
            recs.append({
                "type": label,
                "area_ha": float(m.sum() * px_ha),
                "mean_mag": float(mag[m].mean()),
                "d_ndbi": float(d_ndbi[m].mean()),
                "d_ndvi": float(d_ndvi[m].mean()),
                "geometry": shape(geom),
            })

    gdf = gpd.GeoDataFrame(recs, crs=prof["crs"])
    # merge pieces that belong to the same blob (shapes can split one label)
    gdf = gdf.dissolve(by=["type", "area_ha", "mean_mag", "d_ndbi", "d_ndvi"]).reset_index()
    gdf = gdf.sort_values("area_ha", ascending=False).reset_index(drop=True)
    gdf["cid"] = [f"C{i+1:03d}" for i in range(len(gdf))]
    c = gdf.to_crs(4326).geometry.centroid
    gdf["lat"], gdf["lon"] = c.y.round(5), c.x.round(5)

    PROC.mkdir(parents=True, exist_ok=True)
    tag = f"{t0}_{t1}"
    gdf.to_file(PROC / f"change_{tag}.gpkg", driver="GPKG")
    p = prof.copy(); p.update(count=1, dtype="float32")
    with rasterio.open(PROC / f"change_{tag}.tif", "w", **p) as dst:
        dst.write(mag.astype("float32"), 1)

    print(f"threshold={thr:.4f}  valid={valid.mean():.1%}")
    print(gdf.groupby("type").area_ha.agg(["count", "sum"]).round(1))
    print(gdf.head(25)[["cid", "type", "area_ha", "d_ndbi", "d_ndvi", "lat", "lon"]]
          .to_string(index=False))
    return gdf


if __name__ == "__main__":
    run(*(sys.argv[1:3] if len(sys.argv) > 2 else ("2024-11-19", "2026-11-14")))
