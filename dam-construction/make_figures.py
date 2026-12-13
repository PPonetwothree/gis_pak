"""Step 5 - figures.

  01_<site>_autumns.png     true colour on the same autumn week of 2024, 2025 and 2026
  02_<site>_change.png      ground that got brighter (red) or darker (blue), each year
  03_change_area.png        hectares changed per year, both sites, at three thresholds
  04_<site>_water.png       how often each pixel was water, each autumn
  05_<site>_patches.png     close-ups of the largest changed patches (positions in patches_<site>.csv)
  06_diamer-bhasha_light.png  one image pair compared three ways: why the terrain correction is needed

Usage:   python dam-construction/make_figures.py     (after change.py and water.py)
"""
import csv
from datetime import date

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.colors import ListedColormap  # noqa: E402
from affine import Affine  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402
from rasterio.warp import transform as warp_xy  # noqa: E402

import common  # noqa: E402
from common import OUT, sites  # noqa: E402
from change import THRESHOLD, SENSITIVITY  # noqa: E402

YEARS = (2024, 2025, 2026)
plt.rcParams.update({"font.size": 10, "axes.titlesize": 10})


def save_small(fig, path, dpi=100):
    """Photo-like figures: trim the margins and save as a 256-colour PNG (about a quarter of the size)."""
    from io import BytesIO
    from PIL import Image
    buf = BytesIO()
    fig.savefig(buf, dpi=dpi, format="png", bbox_inches="tight", pad_inches=0.15)
    plt.close(fig)
    Image.open(buf).convert("RGB").quantize(256, method=Image.Quantize.MEDIANCUT).save(path, optimize=True)


def crop(works, margin=40):
    r, c = np.where(works)
    return (slice(max(r.min() - margin, 0), r.max() + margin), slice(max(c.min() - margin, 0), c.max() + margin))


def rgb(row, sl):
    b = common.load(row)
    im = np.dstack([b["B04"][sl], b["B03"][sl], b["B02"][sl]]).astype("float32")
    return np.clip(im / 3000, 0, 1) ** 0.8


def same_week(rows):
    """One usable pass per year, at most 5 calendar days apart, as near early November
    as possible (clear air after the monsoon, sun still high enough for the valley floor)."""
    doy = lambda r: date.fromisoformat(r["date"]).timetuple().tm_yday  # noqa: E731
    by_year = {y: [r for r in rows if r["usable"] and r["date"].startswith(str(y))] for y in YEARS}
    best = None
    for t in by_year[YEARS[-1]]:
        pick = [min(by_year[y], key=lambda r: abs(doy(r) - doy(t))) for y in YEARS]
        spread = max(doy(r) for r in pick) - min(doy(r) for r in pick)
        score = (spread > 5, abs(doy(t) - 310), spread)
        if best is None or score < best[0]:
            best = (score, pick)
    return best[1]


def outline(ax, works, sl):
    ax.contour(works[sl].astype(float), levels=[0.5], colors="white", linewidths=0.8, linestyles="--")


def km_axes(ax, sl):
    h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    ax.set_xticks([]); ax.set_yticks([])
    ax.plot([w * 0.05, w * 0.05 + 100], [h * 0.95, h * 0.95], color="white", lw=3)
    ax.text(w * 0.05 + 50, h * 0.93, "1 km", color="white", ha="center", fontsize=9)


def fig_autumns(site, rows, works):
    sl = crop(works)
    pick = same_week(rows)
    fig, axs = plt.subplots(1, 3, figsize=(18, 6.5))
    for ax, r in zip(axs, pick):
        ax.imshow(rgb(r, sl))
        outline(ax, works, sl)
        km_axes(ax, sl)
        ax.set_title(f"{r['date']}  (Sentinel-2{r['spacecraft'][-1]}, sun {r['sun_el']:.0f}° up)")
    fig.suptitle(f"{site['name']}: the same autumn week in three years. Dashed line: the works zone analysed.",
                 x=0.01, ha="left", fontsize=11)
    save_small(fig, OUT / f"01_{site['id']}_autumns.png", dpi=90)
    return pick


def fig_change(site, rows, works, pick):
    z = np.load(common.DATA / f"change_{site['id']}.npz")
    sl = crop(works)
    steps = [(2024, 2025), (2025, 2026)]
    fig, axs = plt.subplots(1, 2, figsize=(14, 6.5))
    over = ListedColormap(["#ff2a2a", "#2a7fff"])
    for ax, (y0, y1), later in zip(axs, steps, pick[1:]):
        ax.imshow(0.35 + 0.65 * rgb(later, sl).mean(axis=2), cmap="gray", vmin=0, vmax=1)
        lab = np.full(works.shape, np.nan)
        lab[z[f"brighter_{y0}_{y1}"]] = 0
        lab[z[f"darker_{y0}_{y1}"]] = 1
        ax.imshow(lab[sl], cmap=over, vmin=0, vmax=1, interpolation="nearest")
        outline(ax, works, sl)
        km_axes(ax, sl)
        ax.set_title(f"Autumn {y0} to autumn {y1}  (on {later['date']})")
    fig.legend(handles=[Patch(color="#ff2a2a", label="brighter: cut, cleared, dumped, concreted, or dried out"),
                        Patch(color="#2a7fff", label="darker: water, wet ground, regrowth, or new shadow")],
               loc="lower center", ncol=2, fontsize=10, frameon=False)
    fig.suptitle(f"{site['name']}: ground that changed in most same-week pairs of images "
                 f"(more than {THRESHOLD / 100:.0f}% reflectance)", x=0.01, ha="left", fontsize=11)
    save_small(fig, OUT / f"02_{site['id']}_change.png", dpi=90)


def fig_area():
    fig, axs = plt.subplots(1, 2, figsize=(12, 4.2), sharey=True)
    for ax, site in zip(axs, sites.load("dam-construction")):
        with open(OUT / f"change_{site['id']}.csv") as f:
            rows = [r for r in csv.DictReader(f) if r["step"] != "2024-2026"]
        x = np.arange(len(rows))
        for k, (kind, col) in enumerate((("brighter", "#d62728"), ("darker", "#1f77b4"))):
            mid = [float(r[f"{kind}_ha_t{THRESHOLD}"]) for r in rows]
            lo = [float(r[f"{kind}_ha_t{max(SENSITIVITY)}"]) for r in rows]
            hi = [float(r[f"{kind}_ha_t{min(SENSITIVITY)}"]) for r in rows]
            ax.bar(x + (k - 0.5) * 0.36, mid, 0.36, color=col, label=kind,
                   yerr=[np.subtract(mid, lo), np.subtract(hi, mid)], capsize=4, error_kw={"lw": 1})
            for xi, v in zip(x, mid):
                ax.text(xi + (k - 0.5) * 0.36, v / 2, f"{v:.0f}", ha="center", va="center",
                        fontsize=9, color="white", fontweight="bold")
        ax.set_xticks(x, [f"autumn {r['step'].replace('-', ' to ')}\n({r['pairs']} image pairs)" for r in rows])
        ax.set_title(site["name"], loc="left")
        ax.grid(axis="y", alpha=0.3)
    axs[0].set_ylabel("hectares in the works zone")
    axs[0].legend(fontsize=9)
    fig.suptitle(f"Ground that changed each year. Bars: threshold {THRESHOLD / 100:.0f}% reflectance; "
                 f"whiskers: {min(SENSITIVITY) / 100:.0f}% to {max(SENSITIVITY) / 100:.0f}%.",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    fig.savefig(OUT / "03_change_area.png", dpi=120)
    plt.close(fig)


def fig_water(site, rows, works, pick):
    z = np.load(common.DATA / f"water_{site['id']}.npz")
    sl = crop(works)
    with open(OUT / f"water_{site['id']}.csv") as f:
        n = {int(r["autumn"]): r["passes"] for r in csv.DictReader(f)}
    fig, axs = plt.subplots(1, 3, figsize=(18, 6.5))
    for ax, y, r in zip(axs, YEARS, pick):
        ax.imshow(0.35 + 0.65 * rgb(r, sl).mean(axis=2), cmap="gray", vmin=0, vmax=1)
        f = z[f"freq_{y}"][sl]
        im = ax.imshow(np.where(f > 0.1, f, np.nan), cmap="Blues", vmin=0, vmax=1, interpolation="nearest")
        outline(ax, works, sl)
        km_axes(ax, sl)
        ax.set_title(f"Autumn {y} ({n[y]} passes)")
    cb = fig.colorbar(im, ax=axs, shrink=0.7)
    cb.set_label("share of passes the pixel was water")
    fig.suptitle(f"{site['name']}: where the river ran each autumn", x=0.01, ha="left", fontsize=11)
    save_small(fig, OUT / f"04_{site['id']}_water.png", dpi=90)


def fig_chips(site, works, pick, n=4):
    """Close-ups of the largest patches that changed between autumn 2024 and autumn 2026."""
    from scipy import ndimage
    z = np.load(common.DATA / f"change_{site['id']}.npz")
    changed = z["brighter_2024_2026"] | z["darker_2024_2026"] | z["brighter_2024_2025"] | z["brighter_2025_2026"]
    lab, k = ndimage.label(ndimage.binary_closing(changed, iterations=3))
    sizes = ndimage.sum(changed, lab, range(1, k + 1))
    order = np.argsort(sizes)[::-1][:n]
    cents = ndimage.center_of_mass(changed, lab, [i + 1 for i in order])
    half = 60                                   # 1.2 km windows
    fig, axs = plt.subplots(3, n, figsize=(3.6 * n, 11))
    rows_out = []
    for j, (cy, cx) in enumerate(cents):
        cy, cx = int(cy), int(cx)
        sl = (slice(max(cy - half, 0), cy + half), slice(max(cx - half, 0), cx + half))
        for i, r in enumerate(pick):
            axs[i, j].imshow(rgb(r, sl))
            axs[i, j].set_xticks([]); axs[i, j].set_yticks([])
            if j == 0:
                axs[i, j].set_ylabel(r["date"])
        letter = "ABCDEFGH"[j]
        axs[0, j].set_title(f"{letter}: {sizes[order[j]] * 0.01:.1f} ha changed", fontsize=10)
        tr = Affine(*np.load(common.DATA / f"dem_{site['id']}.npz")["transform"])
        x, y = tr * (cx + 0.5, cy + 0.5)
        lon, lat = warp_xy(f"EPSG:326{site['tiles'][0][:2]}", "EPSG:4326", [x], [y])
        rows_out.append({"patch": letter, "changed_ha": round(sizes[order[j]] * 0.01, 1),
                         "lon": round(lon[0], 5), "lat": round(lat[0], 5)})
    fig.suptitle(f"{site['name']}: the largest changed patches, same autumn week each year (each 1.2 km across)",
                 x=0.01, ha="left", fontsize=11)
    fig.tight_layout()
    save_small(fig, OUT / f"05_{site['id']}_patches.png", dpi=90)
    with open(OUT / f"patches_{site['id']}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows_out[0]))
        w.writeheader()
        w.writerows(rows_out)


def fig_light(site, rows):
    """Why the terrain correction matters: one pair of images, compared three ways."""
    import change
    pairs = change.match_pairs(rows, 2024, 2025)
    a, b = min(pairs, key=lambda p: abs(date.fromisoformat(p[0]["date"]).timetuple().tm_yday - 324))
    allzone = np.ones_like(common.works_zone(site))
    elev, _ = common.dem(site)
    ba, bb = change.brightness(common.load(a)), change.brightness(common.load(b))
    q = np.linspace(1, 99, 99)
    plain = bb - ba
    glob_ = np.interp(bb, np.percentile(bb, q), np.percentile(ba, q)) - ba
    lit = change.residual(a, b, elev, allzone)
    fig, axs = plt.subplots(1, 3, figsize=(18, 5.2))
    for ax, img, title in zip(axs, (plain, glob_, lit), (
            "1. Straight difference", "2. Whole image matched for haze", "3. Matched within groups lit at the same angle")):
        ax.imshow(img, cmap="RdBu_r", vmin=-600, vmax=600)
        ax.set_title(f"{title}\nspread of differences: {np.nanstd(img) / 100:.1f}% reflectance")
        ax.set_xticks([]); ax.set_yticks([])
    fig.suptitle(f"{site['name']}: {a['date']} against {b['date']}, same week of the year. Red = brighter, blue = darker. "
                 "Most of panel 1 is light, not change.", x=0.01, ha="left", fontsize=11)
    save_small(fig, OUT / f"06_{site['id']}_light.png", dpi=80)


def main():
    for site in sites.load("dam-construction"):
        works = common.works_zone(site)
        rows = common.sun(site, common.quality(site, common.passes(site), works))
        pick = fig_autumns(site, rows, works)
        fig_change(site, rows, works, pick)
        fig_water(site, rows, works, pick)
        fig_chips(site, works, pick)
        if site["id"] == "diamer-bhasha":
            fig_light(site, rows)
    fig_area()
    print("figures in", OUT)


if __name__ == "__main__":
    main()
