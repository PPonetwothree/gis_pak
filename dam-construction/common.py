"""Shared helpers for the dam-construction scripts: reading the cached passes,
the works zone, sun angles and terrain illumination."""
import csv
import sys
from pathlib import Path

import numpy as np
from affine import Affine
from scipy import ndimage

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402
from rasterio.warp import transform as warp_xy  # noqa: E402

DATA, OUT = HERE / "data", HERE / "output"
BAD = s2.SCL_BAD + (11,)          # cloud, shadow, no data ... plus snow
MAX_NODATA = 0.01                 # share of the box with no data
MAX_BAD_WORKS = 0.02              # share of the works zone hidden by cloud, shadow or snow


def dem(site):
    z = np.load(DATA / f"dem_{site['id']}.npz")
    return z["elev"], Affine(*z["transform"])


def works_zone(site):
    """The valley floor and lower slopes around the dam axis (see config 'works')."""
    elev, tr = dem(site)
    crs = f"EPSG:326{site['tiles'][0][:2]}"
    x, y = warp_xy("EPSG:4326", crs, [site["seed"][0]], [site["seed"][1]])
    rows, cols = np.indices(elev.shape)
    px, py = tr * (cols + 0.5, rows + 0.5)
    near = np.hypot(px - x[0], py - y[0]) <= site["works"]["radius_m"]
    return near & (elev <= site["works"]["max_elev_m"])


def passes(site):
    """Every cached pass with its quality numbers, oldest first."""
    with open(DATA / f"scenes_{site['id']}.csv") as f:
        rows = list(csv.DictReader(f))
    for r in rows:
        r["file"] = DATA / "raw" / site["id"] / f"{r['date']}_{r['spacecraft']}.npz"
    return rows


def load(row):
    z = np.load(row["file"])
    return {k: z[k] for k in ("B02", "B03", "B04", "B08", "B11", "SCL")}


def quality(site, rows, works):
    """Add nodata share (whole box) and bad share (works zone) to each row; mark usable ones."""
    for r in rows:
        b = load(r)
        r["nodata"] = float((b["B04"] == 0).mean())
        r["bad_works"] = float(np.isin(b["SCL"][works], BAD).mean())
        r["usable"] = r["nodata"] <= MAX_NODATA and r["bad_works"] <= MAX_BAD_WORKS
    return rows


def sun(site, rows):
    """Sun elevation and azimuth of each pass, from the scene metadata (cached in data/)."""
    path = DATA / f"sun_{site['id']}.csv"
    known = {}
    if path.exists():
        with open(path) as f:
            known = {r["prefixes"]: (float(r["el"]), float(r["az"])) for r in csv.DictReader(f)}
    for r in rows:
        if r["prefixes"] not in known:
            pre = r["prefixes"].split(";")[0]
            sid = pre.rstrip("/").split("/")[-1]
            p = s2._get(f"{s2.BUCKET}/{pre}{sid}.json").json()["properties"]
            known[r["prefixes"]] = (p["view:sun_elevation"], p["view:sun_azimuth"])
        r["sun_el"], r["sun_az"] = known[r["prefixes"]]
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["prefixes", "el", "az"])
        for k, (el, az) in known.items():
            w.writerow([k, el, az])
    return rows


def cos_incidence(elev, el, az, res=10):
    """How directly the sun strikes each pixel: 1 = face-on, 0 = grazing, <0 = facing away."""
    z = ndimage.uniform_filter(elev, 3)
    dzdx = np.gradient(z, axis=1) / res
    dzdy = -np.gradient(z, axis=0) / res                 # rows run south, so flip to north-positive
    slope = np.arctan(np.hypot(dzdx, dzdy))
    aspect = np.arctan2(-dzdx, -dzdy)                    # direction the slope faces, clockwise from north
    el, az = np.radians(el), np.radians(az)
    return np.cos(slope) * np.sin(el) + np.sin(slope) * np.cos(el) * np.cos(az - aspect)
