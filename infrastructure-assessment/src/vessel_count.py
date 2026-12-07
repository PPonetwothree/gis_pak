"""Count vessels at Gwadar Port in every clear Sentinel-2 scene (Dec 2024 - Nov 2026).

Why: berth/anchorage occupancy is a classic open-source proxy for how busy a
port actually is - independent of official throughput claims.

Method:
  * Read a small window (port basin + approaches) of B03 (green), B08 (NIR), SCL.
  * Water mask = NDWI > 0.1 (shrunk 2 px so coastline/jetties are excluded).
  * Ships are bright in NIR against dark water: pixel NIR > 0.08 reflectance.
  * Connected blobs of 3-400 px (~300 m2 - 4 ha) are counted as vessels.
  * Scenes where clouds cover >5% of the window are skipped.
Each blob is attributed to a zone: BERTH (inside the port basin) or
ANCHORAGE/APPROACH (open water around it).

Limits: 10 m pixels -> small boats (<~20 m) are missed, adjacent ships merge,
wakes/whitecaps can add false positives. Treat counts as an index, not a census.

Usage: python src/vessel_count.py  -> data/processed/vessels.csv, vessels_points.csv
"""
import os
import pickle
import re
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
import rasterio
import requests
from rasterio.warp import transform, transform_bounds
from rasterio.windows import from_bounds
from scipy import ndimage

os.environ.setdefault("GDAL_DISABLE_READDIR_ON_OPEN", "EMPTY_DIR")
if Path("/root/.ccr/ca-bundle.crt").exists():
    os.environ.setdefault("CURL_CA_BUNDLE", "/root/.ccr/ca-bundle.crt")

ROOT = Path(__file__).resolve().parents[1]
BUCKET = "https://sentinel-cogs.s3.us-west-2.amazonaws.com"
TILE = "sentinel-s2-l2a-cogs/41/R/MH"
WINDOW = (62.30, 25.08, 62.45, 25.17)          # port + East Bay approaches
BERTH = (62.325, 25.105, 62.345, 25.125)       # port basin / berth pocket (lon/lat box)
MAX_CLOUD_TILE = 30
NIR_THR, MIN_PX, MAX_PX = 0.08, 4, 300
BERTH_MIN_LEN_M = 100
MIN_LEN_M = 60                     # ignore boats shorter than ~60 m (unreliable at 10 m)
LOCAL_WIN, LOCAL_DIFF = 21, 0.04   # ship must stand out from water within ~200 m
QC_BRIGHT_WATER = 0.005            # reject scene if >1% of water pixels are bright (haze/bloom)
EAST_BAY_MIN_LON = 62.322          # commercial port faces East Bay


def list_prefixes(prefix):
    r = requests.get(f"{BUCKET}/?list-type=2&delimiter=/&prefix={prefix}", timeout=60)
    return re.findall(r"<Prefix>([^<]+)</Prefix>", r.text)[1:]


def all_scenes():
    months = pd.period_range("2024-12", "2026-11", freq="M")
    out = []
    for m in months:
        out += list_prefixes(f"{TILE}/{m.year}/{m.month}/")
    return out


def process(prefix):
    sid = prefix.rstrip("/").split("/")[-1]
    try:
        meta = requests.get(f"{BUCKET}/{prefix}{sid}.json", timeout=60).json()["properties"]
        if meta["eo:cloud_cover"] > MAX_CLOUD_TILE:
            return None
        bands = {}
        for b in ("B03", "B08", "SCL"):
            with rasterio.open(f"/vsicurl/{BUCKET}/{prefix}{b}.tif") as s:
                if b == "B03":
                    bounds = transform_bounds("EPSG:4326", s.crs, *WINDOW)
                    win = from_bounds(*bounds, s.transform).round_offsets().round_lengths()
                    shape, tr, crs = (int(win.height), int(win.width)), s.window_transform(win), s.crs
                bands[b] = s.read(1, window=from_bounds(*bounds, s.transform),
                                  out_shape=shape).astype("float32")
        g, nir, scl = bands["B03"] / 1e4, bands["B08"] / 1e4, bands["SCL"]
        if (scl == 0).mean() > 0.2:
            return None
        cloud = np.isin(scl, [3, 8, 9, 10]).mean()
        if cloud > 0.05:
            return None
        return {"scene_id": sid, "date": meta["datetime"][:10], "cloud_window": round(float(cloud), 4),
                "g": bands["B03"].astype("uint16"), "nir": bands["B08"].astype("uint16"),
                "tr": tr, "crs": crs}
    except Exception as e:  # noqa: BLE001 - keep going on a bad scene
        print("skip", sid, e)
        return None


def detect(scenes):
    """Ships = transient NIR anomalies on pixels that are water in the median background."""
    g_med = np.median(np.stack([r["g"] for r in scenes]), 0) / 1e4
    nir_stack = np.stack([r["nir"] for r in scenes]) / 1e4
    nir_med = np.median(nir_stack, 0)
    water = (g_med - nir_med) / (g_med + nir_med + 1e-6) > 0.1
    water = ndimage.binary_opening(water, iterations=1)
    tr0 = scenes[0]["tr"]
    h, w = water.shape
    cols, rows = np.meshgrid(np.arange(w), np.arange(h))
    xs, ys = tr0.c + (cols + 0.5) * tr0.a, tr0.f + (rows + 0.5) * tr0.e
    lon, lat = transform(scenes[0]["crs"], "EPSG:4326", xs.ravel(), ys.ravel())
    lon, lat = np.array(lon).reshape(h, w), np.array(lat).reshape(h, w)
    in_berth = (lon >= BERTH[0]) & (lon <= BERTH[2]) & (lat >= BERTH[1]) & (lat <= BERTH[3])
    east_bay = lon > EAST_BAY_MIN_LON            # drop West Bay fishing grounds
    berth_water = water & in_berth                      # quay-side water, kept at full extent
    # open water: 50 m off any shoreline (surf, tidal edge), East Bay only, berths excluded
    open_water = ndimage.binary_erosion(water, iterations=5) & east_bay & ~in_berth
    tr, crs = scenes[0]["tr"], scenes[0]["crs"]
    rows, pts = [], []
    for r, nir in zip(scenes, nir_stack):
        valid = nir > 0
        ow = open_water & valid
        bright_water = ((nir > 0.04) & ow).sum() / max(ow.sum(), 1)
        if bright_water > QC_BRIGHT_WATER or ow.sum() < 0.7 * open_water.sum() \
                or (berth_water & valid).sum() < 0.95 * berth_water.sum():
            continue  # haze / plankton bloom / partial coverage -> unreliable scene
        # 1) berth: elongated hull (>=100 m) on quay-side water (near-quay water kept, 10 m buffer)
        local = ndimage.uniform_filter(nir, size=LOCAL_WIN)
        bw = ndimage.binary_erosion(berth_water, iterations=1) & valid
        bc = bw & (nir > NIR_THR) & (nir - nir_med > 0.05) & (nir - local > LOCAL_DIFF)
        bc = ndimage.binary_closing(bc, iterations=2) & bw
        blab, bn = ndimage.label(bc)
        berth_ships = []
        for i, sli in enumerate(ndimage.find_objects(blab) if bn else []):
            L = max(sli[0].stop - sli[0].start, sli[1].stop - sli[1].start) * 10
            sz = int((blab[sli] == i + 1).sum())
            if L >= BERTH_MIN_LEN_M and sz <= MAX_PX:
                berth_ships.append((i + 1, sz, L))
        if berth_ships:
            cents = ndimage.center_of_mass(bc, blab, [k for k, _, _ in berth_ships])
            bx = [tr.c + (c + 0.5) * tr.a for rr, c in cents]
            by = [tr.f + (rr + 0.5) * tr.e for rr, c in cents]
            for lon, lat, (k, sz, L) in zip(*transform(crs, "EPSG:4326", bx, by), berth_ships):
                pts.append({"scene_id": r["scene_id"], "date": r["date"], "lon": round(lon, 5),
                            "lat": round(lat, 5), "px": sz, "length_m": L, "zone": "berth"})
        # 2) large ships in the approaches/anchorage
        cand = ow & (nir > NIR_THR) & (nir - nir_med > 0.05) & (nir - local > LOCAL_DIFF)
        cand = ndimage.binary_closing(cand, iterations=2) & ow  # merge pieces of one hull
        lab, n = ndimage.label(cand)
        keep = []
        if n:
            sizes = ndimage.sum(cand, lab, range(1, n + 1))
            sl = ndimage.find_objects(lab)
            for i, (sz, sli) in enumerate(zip(sizes, sl)):
                length_m = max(sli[0].stop - sli[0].start, sli[1].stop - sli[1].start) * 10
                if MIN_PX <= sz <= MAX_PX and length_m >= MIN_LEN_M:
                    keep.append((i + 1, int(sz), length_m))
        if keep:
            cents = ndimage.center_of_mass(cand, lab, [k for k, _, _ in keep])
            xs = [tr.c + (c + 0.5) * tr.a for rr, c in cents]
            ys = [tr.f + (rr + 0.5) * tr.e for rr, c in cents]
            lons, lats = transform(crs, "EPSG:4326", xs, ys)
            for lon, lat, (k, sz, L) in zip(lons, lats, keep):
                pts.append({"scene_id": r["scene_id"], "date": r["date"], "lon": round(lon, 5),
                            "lat": round(lat, 5), "px": sz, "length_m": L, "zone": "approach"})
        rows.append({"scene_id": r["scene_id"], "date": r["date"],
                     "bright_water": round(float(bright_water), 4),
                     "ships_berth": len(berth_ships), "ships_approach": len(keep)})
    return pd.DataFrame(rows).sort_values("date"), pd.DataFrame(pts), berth_water | open_water, nir_med, tr, crs


def main():
    prefixes = all_scenes()
    print(len(prefixes), "scenes listed")
    cache = ROOT / "data/raw/port_windows.pkl"
    if cache.exists():  # re-use downloaded windows when tuning thresholds
        scenes = pickle.loads(cache.read_bytes())
    else:
        with ThreadPoolExecutor(8) as ex:
            scenes = [r for r in ex.map(process, prefixes) if r]
        cache.write_bytes(pickle.dumps(scenes))
    # same-date duplicates (two processing baselines) -> keep one
    seen, uniq = set(), []
    for r in sorted(scenes, key=lambda r: r["date"]):
        if r["date"] not in seen:
            seen.add(r["date"]); uniq.append(r)
    df, pts, water, nir_med, tr, crs = detect(uniq)
    out = ROOT / "data/processed"
    df.to_csv(out / "vessels.csv", index=False)
    pts.to_csv(out / "vessels_points.csv", index=False)
    np.savez_compressed(out / "port_background.npz", water=water, nir_med=nir_med,
                        transform=np.array(tr)[:6], crs=str(crs))
    print(len(df), "clear scenes")
    df["quarter"] = pd.PeriodIndex(df.date, freq="Q").astype(str)
    print(df.groupby("quarter")[["ships_berth", "ships_approach"]]
          .agg(["mean", "count"]).round(2).to_string())


if __name__ == "__main__":
    main()
