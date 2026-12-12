"""Step 4 - figures for the reservoir report.

  01_water_area.png            water surface on every clear date, both reservoirs
  02_monthly_compare.png       monthly median area, 2025 against 2026
  03_<site>_frequency.png      how often each pixel was water (the drawdown zone)
  04_<site>_low_high.png       true colour on the lowest and highest clear dates

Usage:   python reservoirs/make_figures.py      (after water_area.py)
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from affine import Affine  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from rasterio.warp import transform as warp_xy  # noqa: E402

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import s2, sites  # noqa: E402
import water_area  # noqa: E402

OUT = HERE / "output"
COLORS = {"tarbela": "#1f6fb4", "mangla": "#d1772b"}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def series(site_id):
    rows = list(csv.DictReader(open(OUT / f"water_area_{site_id}.csv")))
    return [(np.datetime64(r["date"]), float(r["water_km2"])) for r in rows if r["used"] == "1"]


def fig_timeseries(res):
    fig, axs = plt.subplots(len(res), 1, figsize=(11, 3.4 * len(res)), sharex=True)
    for ax, s in zip(np.atleast_1d(axs), res):
        d, a = zip(*series(s["id"]))
        for y in (2025, 2026):
            ax.axvspan(np.datetime64(f"{y}-06-01"), np.datetime64(f"{y}-10-01"), color="0.92", lw=0)
        ax.plot(d, a, "-", color=COLORS[s["id"]], lw=1, alpha=0.5)
        ax.plot(d, a, "o", color=COLORS[s["id"]], ms=3.5)
        ax.set_ylabel("Water surface (km²)")
        ax.set_title(f"{s['name']} — {len(d)} clear dates", loc="left", fontsize=11)
        ax.grid(alpha=0.3)
        ax.set_ylim(0, None)
    np.atleast_1d(axs)[0].text(np.datetime64("2025-06-05"), 0.03, "Jun–Sep: monsoon and snow-melt",
                               transform=np.atleast_1d(axs)[0].get_xaxis_transform(), fontsize=8, color="0.4")
    fig.tight_layout()
    fig.savefig(OUT / "01_water_area.png", dpi=120)
    plt.close(fig)


def monthly(site_id):
    by = defaultdict(list)
    for d, a in series(site_id):
        y, m = int(str(d)[:4]), int(str(d)[5:7])
        by[(y, m)].append(a)
    return {k: float(np.median(v)) for k, v in by.items()}


def fig_monthly(res):
    fig, axs = plt.subplots(1, len(res), figsize=(12, 4))
    for ax, s in zip(np.atleast_1d(axs), res):
        m = monthly(s["id"])
        for y, style in ((2025, "o--"), (2026, "s-")):
            xs = [k[1] for k in sorted(m) if k[0] == y]
            ax.plot(xs, [m[(y, x)] for x in xs], style, color=COLORS[s["id"]],
                    alpha=0.55 if y == 2025 else 1, label=str(y))
        if (2024, 11) in m:
            ax.plot([11], [m[(2024, 11)]], "^", color="k", label="Nov 2024")
        ax.set_xticks(range(1, 13), MONTHS, fontsize=8)
        ax.set_title(s["name"], loc="left", fontsize=11)
        ax.set_ylabel("Median water surface (km²)")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
        ax.set_ylim(0, None)
    fig.tight_layout()
    fig.savefig(OUT / "02_monthly_compare.png", dpi=120)
    plt.close(fig)


def extent(transform, shape):
    w, n = transform.c, transform.f
    e, s = w + transform.a * shape[1], n + transform.e * shape[0]
    return w / 1000, e / 1000, s / 1000, n / 1000   # km, UTM 43N


def dam_xy(site):
    xs, ys = warp_xy("EPSG:4326", "EPSG:32643", [site["dam"][0]], [site["dam"][1]])
    return xs[0] / 1000, ys[0] / 1000


def fig_frequency(site):
    f = np.load(HERE / "data" / f"frequency_{site['id']}.npz")
    tr = Affine(*f["transform"])
    fr = f["freq"] / max(int(f["n"]), 1)
    show = np.where(fr > 0, fr, np.nan)
    fig, ax = plt.subplots(figsize=(8, 8 * fr.shape[0] / fr.shape[1] + 0.6))
    ax.imshow(np.where(f["mask"], 0.15, 0.3), cmap="gray", vmin=0, vmax=1, extent=extent(tr, fr.shape))
    im = ax.imshow(show, cmap="viridis_r", vmin=0, vmax=1, extent=extent(tr, fr.shape))
    x, y = dam_xy(site)
    ax.plot(x, y, "r^", ms=9)
    ax.annotate("dam", (x, y), xytext=(6, -12), textcoords="offset points", color="r", fontsize=9)
    cb = fig.colorbar(im, ax=ax, shrink=0.7)
    cb.set_label(f"Share of {int(f['n'])} clear dates the pixel was water")
    ax.set_xlabel("km east (UTM 43N)")
    ax.set_ylabel("km north")
    ax.set_title(f"{site['name']}: dark = water on almost every date,\n"
                 "green to yellow = flooded only when the lake is high (the drawdown zone)", loc="left", fontsize=10)
    fig.tight_layout()
    fig.savefig(OUT / f"03_{site['id']}_frequency.png", dpi=110)
    plt.close(fig)


def rgb(site, day, res=40):
    rows = {r["date"]: r for r in csv.DictReader(open(HERE / "data" / f"scenes_{site['id']}.csv"))}
    b, tr, _ = s2.read_box(rows[day]["prefixes"].split(";"), ["B04", "B03", "B02"],
                           tuple(site["bbox"]), res, crs="EPSG:32643")
    return np.dstack([b["B04"], b["B03"], b["B02"]]).astype("float32"), tr


def clearest(site, days):
    """Of several dates, the one with the least cloud over the whole box (for display)."""
    def bad(d):
        z = np.load(HERE / "data" / "raw" / site["id"] / f"{d}.npz")
        return np.isin(z["scl"], s2.SCL_BAD).mean()
    return min(days, key=bad)


def waterline(site, day):
    z = np.load(HERE / "data" / "raw" / site["id"] / f"{day}.npz")
    f = np.load(HERE / "data" / f"frequency_{site['id']}.npz")
    rows = {r["date"]: r for r in csv.DictReader(open(OUT / f"water_area_{site['id']}.csv"))}
    t = int(round(float(rows[day]["threshold"]) * 100))
    return water_area.water_of(z["mndwi"], t) & f["mask"], f["mask"], Affine(*z["transform"])


def fig_low_high(site):
    ser = series(site["id"])
    lo = min(ser, key=lambda t: t[1])
    top = max(a for _, a in ser)
    hi_day = clearest(site, [str(d) for d, a in ser if a >= 0.98 * top])
    hi = next(t for t in ser if str(t[0]) == hi_day)
    imgs = [(str(d), a, *rgb(site, str(d))) for d, a in (lo, hi)]
    top = np.percentile(np.concatenate([i[2][i[2] > 0] for i in imgs]), 99)
    fig, axs = plt.subplots(1, 2, figsize=(13, 6.5 * imgs[0][2].shape[0] / imgs[0][2].shape[1] + 0.8))
    for ax, (d, a, im, tr) in zip(axs, imgs):
        ax.imshow(np.clip(im / top, 0, 1) ** 0.8, extent=extent(tr, im.shape[:2]))
        water, mask, wtr = waterline(site, d)
        ex = extent(wtr, water.shape)
        ax.contour(water[::-1], [0.5], colors="#ff3b3b", linewidths=0.6, extent=ex)
        ax.contour(mask[::-1], [0.5], colors="white", linewidths=0.6, linestyles="--", extent=ex)
        ax.set_title(f"{d}: {a:.0f} km² of water", fontsize=11)
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle(f"{site['name']}: lowest and highest clear date, same colour stretch. "
                 "Red: measured waterline. White dashes: analysis outline.", x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    save_small(fig, OUT / f"04_{site['id']}_low_high.png")


def save_small(fig, path, dpi=100):
    """Photo-like figures: save as a 256-colour PNG, about a quarter of the size."""
    from io import BytesIO
    from PIL import Image
    buf = BytesIO()
    fig.savefig(buf, dpi=dpi, format="png")
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)


def main():
    res = sites.load("reservoir")
    fig_timeseries(res)
    fig_monthly(res)
    for s in res:
        fig_frequency(s)
        fig_low_high(s)
    print("figures in", OUT)


if __name__ == "__main__":
    main()
