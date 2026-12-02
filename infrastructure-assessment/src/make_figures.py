"""Produce report figures and the site gazetteer.

Usage: python src/make_figures.py -> report/figures/*.jpg, data/sites.geojson
"""
import json
import pickle
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd
import rasterio
from rasterio.warp import transform, transform_bounds
from rasterio.windows import from_bounds

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "report/figures"
FIG.mkdir(parents=True, exist_ok=True)
T0, T1 = "2024-11-19", "2026-11-14"

# Sites located on Sentinel-2 imagery in this project. "basis" says how the
# location was established; "confidence" is the analyst's confidence in the ID.
SITES = [
    ("Gwadar Port multipurpose terminal (wharf + yard)", 25.110, 62.338, "port",
     "Imagery: quay, cranes, container yard; matches published port location", "high"),
    ("Reclaimed land / port expansion area", 25.107, 62.352, "port",
     "Imagery: bright levelled fill east of terminal", "moderate"),
    ("Northern breakwater / jetty", 25.128, 62.3355, "port",
     "Imagery: curved structure north of terminal basin", "high"),
    ("Isthmus chokepoint (~1 km wide)", 25.131, 62.3235, "chokepoint",
     "Measured from NDWI water mask, 2026-11-14", "high"),
    ("Gwadar old town / Koh-e-Batil headland", 25.100, 62.300, "urban",
     "Imagery", "high"),
    ("Old Gwadar airport (OPGD)", 25.233, 62.329, "airport",
     "Imagery runway; published coordinates", "high"),
    ("Roundabout N of old airport (existing; resurfaced?)", 25.245, 62.327, "road",
     "Flagged by change detection C012; visual check shows it already existed in 2024", "low"),
    ("New Gwadar International Airport (NGIA)", 25.2975, 62.501, "airport",
     "Imagery runway 3.6-3.9 km; published coordinates 25°17'51\"N 62°30'03\"E", "high"),
    ("East Bay harbour settlement", 25.228, 62.462, "port",
     "Imagery: small harbour with breakwaters; name not confirmed (possibly Sur Bandar)", "low"),
]
COLORS = {"port": "#2f7fd8", "airport": "#d9822b", "road": "#c4c400", "chokepoint": "#e5484d",
          "urban": "#bbbbbb"}


def rgb(date, bbox, stretch=(1, 99.5)):
    with rasterio.open(ROOT / f"data/raw/{date}.tif") as s:
        b = transform_bounds("EPSG:4326", s.crs, *bbox)
        w = from_bounds(*b, s.transform)
        a = s.read([3, 2, 1], window=w, boundless=True).astype("float32")
        tr, crs = s.window_transform(w), s.crs
    lo, hi = np.percentile(a[a > 0], stretch[0]), np.percentile(a[a > 0], stretch[1])
    return np.moveaxis(np.clip((a - lo) / (hi - lo), 0, 1), 0, -1) ** 0.9, tr, crs


def to_px(tr, crs, lon, lat):
    X, Y = transform("EPSG:4326", crs, [lon], [lat])
    c, r = ~tr * (X[0], Y[0])
    return c, r


def save(fig, name):
    fig.savefig(FIG / name, dpi=110, bbox_inches="tight", pil_kwargs={"quality": 85})
    plt.close(fig)


def overview():
    bbox = (62.24, 25.06, 62.56, 25.315)
    img, tr, crs = rgb(T1, bbox)
    fig, ax = plt.subplots(figsize=(13, 13 * img.shape[0] / img.shape[1]))
    ax.imshow(img)
    for name, lat, lon, kind, *_ in SITES:
        c, r = to_px(tr, crs, lon, lat)
        ax.plot(c, r, "o", ms=9, mfc=COLORS[kind], mec="white", mew=1.5)
        ax.annotate(name, (c, r), xytext=(8, -4), textcoords="offset points", fontsize=8.5,
                    color="white", bbox=dict(boxstyle="round,pad=0.2", fc="black", alpha=0.55, lw=0))
    # scale bar 5 km
    c0, r0 = to_px(tr, crs, 62.26, 25.075)
    ax.plot([c0, c0 + 500], [r0, r0], "w-", lw=3)
    ax.text(c0 + 250, r0 - 12, "5 km", color="white", ha="center", fontsize=9)
    ax.text(0.99, 0.01, f"Sentinel-2 L2A true colour, {T1} (Copernicus/ESA via AWS Open Data)",
            transform=ax.transAxes, ha="right", va="bottom", color="white", fontsize=7)
    ax.set_axis_off()
    save(fig, "overview.jpg")


def compare(name, bbox, title, marks=()):
    fig, axs = plt.subplots(1, 2, figsize=(14, 7 * (bbox[3] - bbox[1]) / (bbox[2] - bbox[0]) * 1.1 + 0.6))
    for ax, d in zip(axs, (T0, T1)):
        img, tr, crs = rgb(d, bbox)
        ax.imshow(img)
        for lat, lon, label in marks:
            c, r = to_px(tr, crs, lon, lat)
            ax.add_patch(plt.Circle((c, r), 18, fill=False, ec="#ff3b30", lw=2))
            ax.annotate(label, (c, r), xytext=(22, -22), textcoords="offset points", color="white",
                        fontsize=8, bbox=dict(boxstyle="round,pad=0.2", fc="black", alpha=0.6, lw=0))
        ax.set_title(d, fontsize=11)
        ax.set_axis_off()
    fig.suptitle(title, fontsize=12)
    fig.tight_layout()
    save(fig, name)


def isthmus():
    bbox = (62.295, 25.10, 62.36, 25.16)
    img, tr, crs = rgb(T1, bbox)
    fig, ax = plt.subplots(figsize=(8, 8 * img.shape[0] / img.shape[1]))
    ax.imshow(img)
    # measured narrowest neck ~ 25.124-25.140 N, ~0.93-1.05 km
    # shoreline longitudes measured from the NDWI water mask (see README)
    for lat, w, e in ((25.128, 62.3187, 62.3279), (25.134, 62.3193, 62.3285)):
        (ca, ra), (cb, rb) = to_px(tr, crs, w, lat), to_px(tr, crs, e, lat)
        ax.annotate("", (cb, rb), (ca, ra), arrowprops=dict(arrowstyle="<->", color="#ff3b30", lw=2))
    c, r = to_px(tr, crs, 62.331, 25.131)
    ax.text(c + 8, r, "≈ 0.93–1.05 km\nland width", color="white", fontsize=9,
            bbox=dict(boxstyle="round,pad=0.2", fc="black", alpha=0.6, lw=0))
    ax.set_axis_off()
    save(fig, "isthmus.jpg")


def ship_gallery():
    sc = {r["scene_id"]: r for r in pickle.loads((ROOT / "data/raw/port_windows.pkl").read_bytes())}
    p = pd.read_csv(ROOT / "data/processed/vessels_verified.csv")
    fig, axs = plt.subplots(4, 5, figsize=(15, 12.5))
    for ax in axs.flat:
        ax.set_axis_off()
    for i, r in p.iterrows():
        s = sc[r.scene_id]
        tr = s["tr"]
        X, Y = transform("EPSG:4326", s["crs"], [r.lon], [r.lat])
        c, rr = int((X[0] - tr.c) / tr.a), int((Y[0] - tr.f) / tr.e)
        h = 35
        sl = (slice(max(rr - h, 0), rr + h), slice(max(c - h, 0), c + h))
        g, n = s["g"][sl] / 1e4, s["nir"][sl] / 1e4
        ax = axs.flat[i]
        ax.imshow(np.clip(np.dstack([n, g, g]) / 0.15, 0, 1))
        ok = r.verified_ship
        for side in ax.spines.values():
            side.set_visible(True); side.set_color("#2fbf71" if ok else "#888"); side.set_linewidth(4 if ok else 1)
        ax.set_title(f"{r.date}  {r.length_m} m\n{r.analyst_label.replace('_', ' ')}", fontsize=9,
                     color="#1a7f4b" if ok else "#555")
    fig.tight_layout()
    save(fig, "ship_gallery.jpg")


def pitfalls():
    import geopandas as gpd
    g = gpd.read_file(ROOT / f"data/processed/change_{T0}_{T1}.gpkg").set_index("cid")
    picks = [("C004", "False positive: hill shadow read as water"),
             ("C016", "False positive: seasonal pond dried out"),
             ("C012", "Looked new, but the roundabout is already there in 2024:\nthe flagged change is surface tone, not construction")]
    fig, axs = plt.subplots(len(picks), 2, figsize=(9, 4.4 * len(picks)))
    for row, (cid, label) in zip(axs, picks):
        lat, lon = g.loc[cid, "lat"], g.loc[cid, "lon"]
        bbox = (lon - 0.009, lat - 0.008, lon + 0.009, lat + 0.008)
        for ax, d in zip(row, (T0, T1)):
            img, *_ = rgb(d, bbox, (2, 98))
            ax.imshow(img); ax.set_axis_off(); ax.set_title(f"{cid} · {d}", fontsize=9)
        row[0].text(0, -0.08, label, transform=row[0].transAxes, fontsize=10, va="top")
    fig.tight_layout()
    save(fig, "change_pitfalls.jpg")


def gazetteer():
    feats = [{"type": "Feature", "geometry": {"type": "Point", "coordinates": [lon, lat]},
              "properties": {"name": n, "category": k, "basis": b, "confidence": c}}
             for n, lat, lon, k, b, c in SITES]
    (ROOT / "data/sites.geojson").write_text(json.dumps(
        {"type": "FeatureCollection", "features": feats}, indent=1))


if __name__ == "__main__":
    gazetteer()
    overview()
    compare("port_compare.jpg", (62.315, 25.098, 62.37, 25.135), "Gwadar Port terminal")
    compare("ngia_compare.jpg", (62.47, 25.275, 62.535, 25.315), "New Gwadar International Airport")
    compare("old_airport_compare.jpg", (62.30, 25.215, 62.36, 25.25), "Old airport area",
            marks=[(25.245, 62.327, "roundabout (present both dates)")])
    isthmus()
    ship_gallery()
    pitfalls()
    print(sorted(p.name for p in FIG.iterdir()))
