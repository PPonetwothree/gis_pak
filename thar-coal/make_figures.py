"""Step 7 - figures for the Thar report.

  01_overview.png            the coalfield: both mines, their power plants and the rail corridor
  02_mine_footprints.png     each mine in Nov 2024 and Nov 2026, with footprint outlines per year
  03_mine_area.png           footprint area per monsoon, both mines
  04_monsoon_greenness.png   how green each pixel got in each monsoon (75th-percentile NDVI)
  05_rail_map.png            the rail centreline coloured by when earthworks appeared
  06_rail_progress.png       km of the line with visible earthworks, by month
  07_rail_chips.png          close-ups along the line, Nov 2024 and Nov 2026

Usage:   python thar-coal/make_figures.py [mines|rail]   (default: both)
"""
import csv
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from affine import Affine  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import profiles, s2, sites  # noqa: E402

import mine_footprint  # noqa: E402


def save_small(fig, path, dpi=100):
    """Photo-like figures: trim the margins and save as a 256-colour PNG (about a quarter of the size)."""
    from io import BytesIO
    from PIL import Image
    buf = BytesIO()
    fig.savefig(buf, dpi=dpi, format="png", bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)

OUT = HERE / "output"
RAIL = {r["date"] + r["kind"]: r for r in csv.DictReader(open(HERE / "data" / "scenes_rail.csv"))}
NOV24, NOV26 = "2024-11-05east", "2026-11-25east"
YEAR_COLORS = {2024: "#ffd400", 2025: "#00d5ff", 2026: "#ff3030"}


def rgb(key, bbox, res=10):
    b, tr, _ = s2.read_box(RAIL[key]["prefixes"].split(";"), ["B04", "B03", "B02"], bbox, res,
                           crs=profiles.CRS)
    im = np.dstack([b["B04"], b["B03"], b["B02"]]).astype("float32")
    return np.clip(im / 3800, 0, 1) ** 0.85, tr


def km_extent(tr, shape):
    w, n = tr.c, tr.f
    return (w / 1000, (w + tr.a * shape[1]) / 1000, (n + tr.e * shape[0]) / 1000, n / 1000)


def lonlat_km(lon, lat):
    x, y = profiles.warp_xy("EPSG:4326", profiles.CRS, list(np.atleast_1d(lon)), list(np.atleast_1d(lat)))
    return np.array(x) / 1000, np.array(y) / 1000


# --------------------------------------------------------------------------- mines
def fig_overview():
    rail = sites.get("thar-rail-link")
    lon, lat = zip(*rail["centreline"])
    bbox = (min(lon) - 0.03, 24.64, max(lon) + 0.06, max(lat) + 0.02)
    imgs = [rgb(k, bbox, 40) for k in ("2026-11-08west", NOV26)]
    im = np.where(imgs[1][0] > 0, imgs[1][0], imgs[0][0])
    tr = imgs[0][1]
    ext = km_extent(tr, im.shape[:2])
    rows = np.where(im.sum(axis=(1, 2)) > 0)[0]      # trim any strip with no data
    fig, ax = plt.subplots(figsize=(10, 12))
    ax.imshow(im, extent=ext)
    ax.set_ylim(ext[3] + tr.e * (rows[-1] + 1) / 1000, ext[3] + tr.e * rows[0] / 1000)
    x, y = lonlat_km(lon, lat)
    ax.plot(x, y, "-", color="#ff3030", lw=1.5, alpha=0.9, label="Rail corridor (traced, this study)")
    for s in sites.load("mine"):
        mx, my = lonlat_km(*s["seed"])
        ax.plot(mx, my, "s", ms=9, mfc="none", mec="white", mew=1.5)
        ax.annotate(s["name"].split(" (")[0], (mx[0], my[0]), xytext=(-10, -4), textcoords="offset points",
                    color="white", fontsize=9, fontweight="bold", ha="right")
    ex, ey = x[-1], y[-1]
    ax.annotate("Chhor end", (ex, ey), xytext=(8, 8), textcoords="offset points", color="white", fontsize=9)
    ax.set_xlabel("km east (UTM 42N)")
    ax.set_ylabel("km north")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_title("Thar coalfield, November 2026 (Sentinel-2, 40 m)", loc="left", fontsize=11)
    save_small(fig, OUT / "01_overview.png", dpi=90)


def fig_footprints():
    fp = np.load(HERE / "data" / "footprints.npz")
    ftr = Affine(*fp["transform"])
    fig, axs = plt.subplots(2, 2, figsize=(14, 14))
    for row, s in zip(axs, sites.load("mine")):
        for ax, key, label in zip(row, (NOV24, NOV26), ("Nov 2024", "Nov 2026")):
            im, tr = rgb(key, tuple(s["bbox"]))
            ax.imshow(im, extent=km_extent(tr, im.shape[:2]))
            for y, c in YEAR_COLORS.items():
                m = fp[f"{s['id']}_{y}"]
                ax.contour(m[::-1], [0.5], colors=c, linewidths=0.9,
                           extent=km_extent(ftr, m.shape), origin="lower")
            ax.set_xlim(km_extent(tr, im.shape[:2])[:2])
            ax.set_ylim(km_extent(tr, im.shape[:2])[2:])
            ax.set_xticks([]); ax.set_yticks([])
            ax.set_title(f"{s['name'].split(' (')[0]}, {label}", fontsize=10)
    handles = [plt.Line2D([], [], color=c, label=f"bare after {y} monsoon") for y, c in YEAR_COLORS.items()]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=10)
    fig.suptitle("Mine footprints: ground that stayed bare through each monsoon", x=0.02, ha="left")
    fig.tight_layout(rect=(0, 0.03, 1, 0.98))
    save_small(fig, OUT / "02_mine_footprints.png", dpi=90)


def fig_area():
    rows = list(csv.DictReader(open(OUT / "mine_footprint.csv")))
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, s in zip(axs, sites.load("mine")):
        r = [x for x in rows if x["site"] == s["id"]]
        yrs = [int(x["monsoon"]) for x in r]
        ax.bar(np.array(yrs) - 0.18, [int(x["bare_ha"]) for x in r], 0.36, color="#c9a46b", label="bare that year")
        ax.bar(np.array(yrs) + 0.18, [int(x["cumulative_ha"]) for x in r], 0.36, color="#7a4b1f",
               label="cumulative footprint")
        for x, v in zip(yrs, [int(x["cumulative_ha"]) for x in r]):
            ax.text(x + 0.18, v + 15, f"{v:,}", ha="center", fontsize=8)
        ax.set_xticks(yrs, [f"{y} monsoon" for y in yrs])
        ax.set_title(s["name"].split(" (")[0], loc="left", fontsize=11)
        ax.grid(axis="y", alpha=0.3)
    axs[0].set_ylabel("hectares")
    axs[0].legend(fontsize=8, loc="lower left")
    fig.tight_layout()
    fig.savefig(OUT / "03_mine_area.png", dpi=120)
    plt.close(fig)


def fig_greenness():
    fig, axs = plt.subplots(1, 3, figsize=(12, 5))
    for ax, y in zip(axs, mine_footprint.YEARS):
        p75, _, _, n, tr = mine_footprint.monsoon_stats(y)
        im = ax.imshow(p75, cmap="RdYlGn", vmin=0, vmax=0.5, extent=km_extent(tr, p75.shape))
        ax.set_title(f"Jul–Oct {y} ({n} passes)\ndesert median {np.nanmedian(p75):.2f}", fontsize=10)
        ax.set_xticks([]); ax.set_yticks([])
    cb = fig.colorbar(im, ax=axs, shrink=0.8)
    cb.set_label("NDVI, 75th percentile of the monsoon's clear passes")
    fig.suptitle("How green the ground got each monsoon. Mines stay red; the 2026 monsoon greened the desert far less.",
                 x=0.02, ha="left", fontsize=11)
    save_small(fig, OUT / "04_monsoon_greenness.png", dpi=85)


# --------------------------------------------------------------------------- rail
def segments():
    rows = list(csv.DictReader(open(OUT / "rail_segments.csv")))
    return rows


def fig_rail_map():
    seg = segments()
    z = np.load(HERE / "data" / "rail_mosaic_2026.npz")
    tr = Affine(*z["transform"])
    v = z["bright"]
    fig, ax = plt.subplots(figsize=(10, 12))
    ax.imshow(v, cmap="gray", vmin=np.nanpercentile(v, 2), vmax=np.nanpercentile(v, 99.5),
              extent=km_extent(tr, v.shape), alpha=0.8)
    dates = [s["built_from"] for s in seg if s["built_from"]]
    lo = np.datetime64(min(dates)) if dates else np.datetime64("2024-11-01")
    hi = np.datetime64("2026-11-30")
    cmap = plt.get_cmap("plasma")
    line = sites.get("thar-rail-link")["centreline"]
    st = profiles.stations(line, 100)
    for s in seg:
        k = int(s["km"])
        sel = (st["km"] >= k) & (st["km"] < k + 1)
        if not s["built_from"]:
            color = "#40c4ff"
        else:
            t = (np.datetime64(s["built_from"]) - lo) / max(hi - lo, np.timedelta64(1, "D"))
            color = cmap(float(t) * 0.9)
        ax.plot(st["x"][sel] / 1000, st["y"][sel] / 1000, "-", color=color, lw=3.5, solid_capstyle="butt")
    sm = plt.cm.ScalarMappable(cmap=cmap, norm=plt.Normalize(0, 0.9))
    cb = fig.colorbar(sm, ax=ax, shrink=0.6)
    ticks = np.linspace(0, 0.9, 4)
    cb.set_ticks(ticks, labels=[str(lo + (hi - lo) * (t / 0.9))[:7] for t in ticks])
    cb.set_label("First month with lasting earthworks")
    ax.plot([], [], "-", color="#40c4ff", lw=3.5, label="no lasting earthworks seen")
    ax.legend(loc="upper right", fontsize=8)
    ax.set_xlabel("km east (UTM 42N)")
    ax.set_ylabel("km north")
    ax.set_title("Thar coal rail link: when earthworks appeared along each kilometre", loc="left", fontsize=11)
    save_small(fig, OUT / "05_rail_map.png", dpi=90)


def fig_rail_progress():
    rows = list(csv.DictReader(open(OUT / "rail_progress.csv")))
    m = [np.datetime64(r["month"]) for r in rows]
    k = [int(r["km_with_earthworks"]) for r in rows]
    total = int(rows[0]["km_total"])
    fig, ax = plt.subplots(figsize=(10, 4))
    ax.step(m, k, where="post", color="#b5179e", lw=2)
    ax.axhline(total, color="0.5", ls="--", lw=1)
    ax.text(m[0], total + 1, f"whole traced line, {total} km", fontsize=8, color="0.4")
    ax.set_ylabel("km with lasting earthworks")
    ax.set_ylim(0, total * 1.12)
    ax.grid(alpha=0.3)
    ax.set_title("Thar coal rail link: length of line with visible earthworks", loc="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "06_rail_progress.png", dpi=120)
    plt.close(fig)


def fig_rail_chips(n=6):
    seg = segments()
    picks = np.linspace(3, len(seg) - 4, n).astype(int)
    fig, axs = plt.subplots(2, n, figsize=(3 * n, 6.4))
    for j, k in enumerate(picks):
        lon, lat = float(seg[k]["lon"]), float(seg[k]["lat"])
        bbox = (lon - 0.008, lat - 0.007, lon + 0.008, lat + 0.007)
        for i, key in enumerate((NOV24, NOV26)):
            im, _ = rgb(key, bbox)
            if (im.sum(axis=2) == 0).mean() > 0.3:          # outside the east pass: use the west one
                im, _ = rgb(key.replace("east", "west").replace("2024-11-05", "2024-11-03")
                            .replace("2026-11-25", "2026-11-08"), bbox)
            axs[i, j].imshow(im)
            axs[i, j].set_xticks([]); axs[i, j].set_yticks([])
            if i == 0:
                axs[i, j].set_title(f"km {k}", fontsize=10)
        axs[0, 0].set_ylabel("Nov 2024")
        axs[1, 0].set_ylabel("Nov 2026")
    fig.suptitle("Close-ups along the traced line (each ~1.6 km across, 10 m pixels). km 0 is the mine end.",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    save_small(fig, OUT / "07_rail_chips.png", dpi=100)


def main(what):
    if what in ("", "mines"):
        fig_overview()
        fig_footprints()
        fig_area()
        fig_greenness()
    if what in ("", "rail"):
        fig_rail_map()
        fig_rail_progress()
        fig_rail_chips()
    if what in globals() and what.startswith("fig_"):
        globals()[what]()
    print("figures in", OUT)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "")
