"""First change-detection pass over the quarterly Gwadar Sentinel-2 clips.

Run with the project venv from D:\\GIS_Pakistan:
    .venv\\Scripts\\python.exe change-detection\\change_detection.py

Inputs : scene-finder/imagery/picks.csv and the 4-band GeoTIFFs it lists
         (B02 blue, B03 green, B04 red, B08 near-infrared; value/10000 = reflectance)
Outputs: change-detection/output/*.png, changes.csv, stats.csv

Each step is explained in README.md next to this file.
"""
from pathlib import Path
import csv

import numpy as np
import rasterio
from rasterio.warp import transform as warp_transform
from scipy import ndimage
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import ListedColormap

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "scene-finder" / "imagery"
OUT = Path(__file__).resolve().parent / "output"
OUT.mkdir(exist_ok=True)

WATER_NDWI = 0.0      # NDWI above this = water
MIN_BLOB_PX = 8       # ignore change patches smaller than 8 px (800 m2)
K_MAD = 6.0           # change threshold: median + K_MAD * robust spread
HAZY = {"2025-09-05"}  # dates with cloud/haze over the box (see picks.csv)

# ---------------------------------------------------------------- 1. load
picks = [p for p in csv.DictReader(open(IMG / "picks.csv"))]
dates = [p["date"] for p in picks]
stack = []
for p in picks:
    with rasterio.open(IMG / p["geotiff"]) as src:
        stack.append(src.read().astype("float32") / 10000.0)
        transform, crs = src.transform, src.crs
stack = np.stack(stack)                     # (date, band, row, col)
B, G, R, N = (stack[:, i] for i in range(4))
nd, H, W = len(dates), stack.shape[2], stack.shape[3]
PX_M2 = abs(transform.a * transform.e)      # 100 m2 per pixel


def nd_index(a, b):
    return (a - b) / (a + b + 1e-6)


# ---------------------------------------------------------------- 2. indices
NDVI = nd_index(N, R)          # vegetation: high for plants
NDWI = nd_index(G, N)          # water: positive for water (McFeeters 1996)
BRIGHT = stack.mean(axis=1)    # overall brightness: new concrete / cleared ground is bright
# Water: NDWI positive AND dark in near-infrared. The NIR test stops very bright
# white roofs (where green can exceed NIR) being mistaken for water.
water = (NDWI > WATER_NDWI) & (N < 0.12)

# Cloud / haze suspects: much brighter in blue than that pixel's usual (median) value
# (after removing each date's overall haze offset, so a uniformly hazy date isn't all "cloud")
dev = B - np.median(B, axis=0)
dev -= np.median(dev.reshape(nd, -1), axis=1)[:, None, None]
cloud = dev > 0.08
cloud = np.stack([ndimage.binary_dilation(ndimage.binary_opening(c), iterations=3) for c in cloud])

# ---------------------------------------------------------------- 3. per-date stats
with open(OUT / "stats.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "water_km2", "land_km2", "veg_px_ndvi_gt_0.2",
                "median_land_brightness", "cloud_suspect_pct"])
    for i, d in enumerate(dates):
        land = ~water[i]
        w.writerow([d, round(water[i].sum() * PX_M2 / 1e6, 3), round(land.sum() * PX_M2 / 1e6, 3),
                    int((NDVI[i] > 0.2).sum()), round(float(np.median(BRIGHT[i][land])), 4),
                    round(float(cloud[i].mean() * 100), 2)])


# ---------------------------------------------------------------- helpers
def true_colour(i, lo=0.0, hi=0.35):
    """Same fixed stretch for every date, so colours CAN be compared between dates."""
    rgb = np.dstack([R[i], G[i], B[i]])
    return np.clip((rgb - lo) / (hi - lo), 0, 1) ** 0.8


def grey(i):
    return np.clip(BRIGHT[i] / 0.35, 0, 1)


def to_lonlat(rows, cols):
    xs, ys = rasterio.transform.xy(transform, rows, cols)
    lon, lat = warp_transform(crs, "EPSG:4326", np.atleast_1d(xs), np.atleast_1d(ys))
    return np.array(lon), np.array(lat)


def normalise(src_i, ref_i, mask):
    """Relative radiometric normalisation: scale each band of date src_i so its
    stable-land median matches date ref_i (removes sun angle / haze differences)."""
    out = stack[src_i].copy()
    for b in range(4):
        out[b] *= np.median(stack[ref_i, b][mask]) / np.median(stack[src_i, b][mask])
    return out


def robust_threshold(x):
    med = np.median(x)
    mad = np.median(np.abs(x - med)) * 1.4826
    return med + K_MAD * mad


first, last = 0, nd - 1
early = [0, 1]                 # 2024-11, 2025-02
late = [nd - 2, nd - 1]        # 2026-09, 2026-11

# ---------------------------------------------------------------- 4. land / water change
# "persistent" = seen in BOTH early dates and BOTH late dates, which filters
# out one-off tide, wave and sun-glint effects.
new_land = water[early].all(0) & (~water[late]).all(0)
new_water = (~water[early]).all(0) & water[late].all(0)
new_land = ndimage.binary_opening(new_land, iterations=1)
new_water = ndimage.binary_opening(new_water, iterations=1)

# ---------------------------------------------------------------- 5. change on land (CVA)
# Change Vector Analysis: distance between the 4-band "colour" of a pixel on two dates.
stable_land = (~water).all(0) & ~cloud.any(0)
ref = normalise(first, first, stable_land)
cur = normalise(last, first, stable_land)
alt = normalise(nd - 2, first, stable_land)   # 2026-09, used to check persistence
cva = np.sqrt(((cur - ref) ** 2).sum(0))
cva_alt = np.sqrt(((alt - ref) ** 2).sum(0))
dbright = cur.mean(0) - ref.mean(0)
dbright_alt = alt.mean(0) - ref.mean(0)
land_any = (~water[[first, last]]).any(0)
thr = robust_threshold(cva[stable_land])
thr_alt = robust_threshold(cva_alt[stable_land])
surface = (land_any & (cva > thr) & (cva_alt > thr_alt)
           & (np.sign(dbright) == np.sign(dbright_alt)) & ~new_land & ~new_water)
surface = ndimage.binary_opening(surface, iterations=1)
brighter = surface & (dbright > 0)
darker = surface & (dbright <= 0)

# ---------------------------------------------------------------- 6. quarter-to-quarter
step_cva, step_counts = [], []
for i in range(1, nd):
    a = normalise(i - 1, first, stable_land)
    b = normalise(i, first, stable_land)
    m = np.sqrt(((b - a) ** 2).sum(0))
    lm = (~water[i - 1]) & (~water[i]) & ~cloud[i - 1] & ~cloud[i]
    step_cva.append(np.where(lm, m, np.nan))
    step_counts.append(int((m[lm] > thr).sum()))

# ---------------------------------------------------------------- 7. group into patches
classes = {"new land (water->land)": new_land,
           "new water (land->water)": new_water,
           "brighter surface": brighter,
           "darker surface": darker}
rows_out, labels_all = [], np.zeros((H, W), int)
nid = 0
for cname, mask in classes.items():
    lab, n = ndimage.label(mask, structure=np.ones((3, 3)))
    for k in range(1, n + 1):
        pix = lab == k
        if pix.sum() < MIN_BLOB_PX:
            continue
        nid += 1
        labels_all[pix] = nid
        rr, cc = np.nonzero(pix)
        lon, lat = to_lonlat([int(rr.mean())], [int(cc.mean())])
        # time series: mean brightness / water share of the patch per date
        tb = [float(BRIGHT[i][pix].mean()) for i in range(nd)]
        tw = [float(water[i][pix].mean()) for i in range(nd)]
        series = tw if "water" in cname or "land" in cname else tb
        jumps = np.abs(np.diff(series))
        # ignore steps into/out of a hazy date when picking the change window
        for j in range(nd - 1):
            if dates[j] in HAZY or dates[j + 1] in HAZY:
                jumps[j] *= 0.5
        j = int(np.argmax(jumps))
        rows_out.append({
            "id": nid, "type": cname, "area_m2": int(pix.sum() * PX_M2),
            "row": int(rr.mean()), "col": int(cc.mean()),
            "lat": round(float(lat[0]), 5), "lon": round(float(lon[0]), 5),
            "mean_cva": round(float(cva[pix].mean()), 3),
            "change_between": f"{dates[j]} and {dates[j + 1]}",
            "largest_step_share": round(float(jumps[j] / (jumps.sum() + 1e-9)), 2),
            "series": ";".join(f"{v:.3f}" for v in series),
        })
rows_out.sort(key=lambda r: -r["area_m2"])
with open(OUT / "changes.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows_out[0].keys()))
    w.writeheader()
    w.writerows(rows_out)

# ---------------------------------------------------------------- 8. figures
plt.rcParams.update({"font.size": 9, "figure.dpi": 130})
ext = None


def save(fig, name):
    fig.savefig(OUT / name, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# 8a. index panel, first vs last
fig, ax = plt.subplots(3, 2, figsize=(11, 12))
for c, i in enumerate([first, last]):
    for r, (arr, cmap, vmin, vmax, nm) in enumerate([
            (NDVI[i], "RdYlGn", -0.2, 0.5, "NDVI (vegetation)"),
            (NDWI[i], "RdBu", -0.6, 0.6, "NDWI (water)"),
            (BRIGHT[i], "gray", 0, 0.35, "Brightness (mean of 4 bands)")]):
        im = ax[r, c].imshow(arr, cmap=cmap, vmin=vmin, vmax=vmax)
        ax[r, c].set_title(f"{nm}  {dates[i]}")
        ax[r, c].axis("off")
        fig.colorbar(im, ax=ax[r, c], fraction=0.03)
save(fig, "01_indices_first_vs_last.png")

# 8b. same-stretch true colour, first vs last
fig, ax = plt.subplots(1, 2, figsize=(14, 5.5))
for a, i in zip(ax, [first, last]):
    a.imshow(true_colour(i)); a.set_title(f"{dates[i]} (fixed stretch, comparable)"); a.axis("off")
save(fig, "02_truecolour_first_vs_last.png")

# 8c. change map, first vs last
cmap = ListedColormap([(0, 0, 0, 0), (0.85, 0.1, 0.1, 1), (0.1, 0.4, 1, 1),
                       (1, 0.85, 0, 1), (0.7, 0, 0.9, 1)])
cls = np.zeros((H, W), int)
cls[new_land] = 1; cls[new_water] = 2; cls[brighter] = 3; cls[darker] = 4
fig, a = plt.subplots(figsize=(13, 10))
a.imshow(grey(last), cmap="gray", vmin=0, vmax=1.3)
a.imshow(cls, cmap=cmap, vmin=0, vmax=4, interpolation="nearest")
for r in rows_out[:25]:
    a.annotate(str(r["id"]), (r["col"], r["row"]), xytext=(6, -6), textcoords="offset points",
               color="white", fontsize=8, weight="bold",
               bbox=dict(boxstyle="round,pad=0.15", fc="black", alpha=0.6))
from matplotlib.patches import Patch
a.legend(handles=[Patch(color=cmap(1), label="New land (water to land)"),
                  Patch(color=cmap(2), label="New water (land to water)"),
                  Patch(color=cmap(3), label="Surface got brighter (e.g. clearing, concrete)"),
                  Patch(color=cmap(4), label="Surface got darker (e.g. stockpile, asphalt, roofs)")],
         loc="lower left", framealpha=0.9)
a.set_title(f"Persistent change {dates[first]} to {dates[last]} (confirmed also on {dates[nd-2]})")
a.axis("off")
save(fig, "03_change_map_first_vs_last.png")

# 8d. CVA magnitude
fig, a = plt.subplots(figsize=(13, 10))
im = a.imshow(np.where(land_any, cva, np.nan), cmap="magma", vmin=0, vmax=0.25)
fig.colorbar(im, ax=a, fraction=0.03, label="change magnitude (reflectance units)")
a.set_title(f"Change magnitude on land, {dates[first]} vs {dates[last]} (threshold {thr:.3f})")
a.axis("off")
save(fig, "04_change_magnitude.png")

# 8e. quarter-to-quarter small multiples
fig, ax = plt.subplots(2, 4, figsize=(18, 7.5))
for k, a in enumerate(ax.flat):
    a.imshow(step_cva[k], cmap="magma", vmin=0, vmax=0.25)
    hz = " (hazy date)" if dates[k] in HAZY or dates[k + 1] in HAZY else ""
    a.set_title(f"{dates[k]} to {dates[k+1]}{hz}", fontsize=8)
    a.axis("off")
fig.suptitle("Quarter-to-quarter change magnitude on land (brighter = more change)")
save(fig, "05_quarter_to_quarter.png")

fig, a = plt.subplots(figsize=(9, 3.5))
lbl = [f"{dates[k][2:7]}\nto {dates[k+1][2:7]}" for k in range(nd - 1)]
cols = ["#bbbbbb" if dates[k] in HAZY or dates[k + 1] in HAZY else "#2a6fdb" for k in range(nd - 1)]
a.bar(lbl, [c * PX_M2 / 1e4 for c in step_counts], color=cols)
a.set_ylabel("land area above threshold (ha)")
a.set_title("How much land changed each quarter (grey = step touches the hazy 2025-09-05 image)")
a.spines[["top", "right"]].set_visible(False)
save(fig, "06_quarter_change_area.png")

# 8f. before/after chips for the largest patches
top = rows_out[:8]
fig, ax = plt.subplots(len(top), 4, figsize=(12, 3 * len(top)))
pad = 30
for r_i, r in enumerate(top):
    r0, r1 = max(r["row"] - pad, 0), min(r["row"] + pad, H)
    c0, c1 = max(r["col"] - pad, 0), min(r["col"] + pad, W)
    for c_i, i in enumerate([first, 2, nd - 3, last]):
        ax[r_i, c_i].imshow(true_colour(i)[r0:r1, c0:c1])
        ax[r_i, c_i].contour((labels_all == r["id"])[r0:r1, c0:c1], levels=[0.5], colors="red", linewidths=0.7)
        ax[r_i, c_i].set_xticks([]); ax[r_i, c_i].set_yticks([])
        if r_i == 0:
            ax[r_i, c_i].set_title(dates[i])
    ax[r_i, 0].set_ylabel(f"#{r['id']} {r['type']}\n{r['area_m2']/1e4:.1f} ha", fontsize=8)
fig.suptitle("Largest change patches: 600 m x 600 m chips, same colour stretch on every date", y=1.0)
save(fig, "07_patch_chips.png")

# 8g. key sites picked by eye after reviewing the automatic patches (see FINDINGS.md)
# (row0, row1, col0, col1) windows in pixel coordinates of the clips
SITES = {
    "A  Port yard, centre-north": (500, 620, 540, 720),
    "B  Linear object off west end of quay": (505, 560, 560, 630),
    "C  East-tip jetty head": (585, 645, 935, 1005),
    "D  Ground clearing, west of town": (545, 615, 265, 340),
    "E  Reclaimed flat east of port (natural surface change)": (540, 640, 640, 840),
}
fig, a = plt.subplots(figsize=(13, 10))
a.imshow(true_colour(last))
for name, (r0, r1, c0, c1) in SITES.items():
    a.add_patch(plt.Rectangle((c0, r0), c1 - c0, r1 - r0, fill=False, ec="red", lw=1.5))
    a.text(c0, r0 - 6, name.split()[0], color="white", weight="bold", fontsize=11,
           bbox=dict(fc="red", ec="none", pad=1.5))
a.set_title(f"Key sites (background {dates[last]}, fixed stretch)")
a.axis("off")
save(fig, "08_key_sites_overview.png")
for name, (r0, r1, c0, c1) in SITES.items():
    fig, ax = plt.subplots(1, nd, figsize=(2.6 * nd, 2.6 * (r1 - r0) / (c1 - c0) + 0.6))
    for i in range(nd):
        ax[i].imshow(true_colour(i)[r0:r1, c0:c1])
        ax[i].set_title(dates[i] + (" (hazy)" if dates[i] in HAZY else ""), fontsize=8)
        ax[i].axis("off")
    fig.suptitle(f"Site {name}: every date, same colour stretch", y=1.02)
    save(fig, f"09_site_{name.split()[0]}.png")

print(f"dates: {dates}")
print(f"CVA threshold first-last: {thr:.4f}  (alt {thr_alt:.4f})")
print(f"new land {new_land.sum()*PX_M2/1e4:.2f} ha, new water {new_water.sum()*PX_M2/1e4:.2f} ha, "
      f"brighter {brighter.sum()*PX_M2/1e4:.2f} ha, darker {darker.sum()*PX_M2/1e4:.2f} ha")
print("quarter steps (ha):", [round(c * PX_M2 / 1e4, 1) for c in step_counts])
for r in rows_out[:20]:
    print(r["id"], r["type"], r["area_m2"], r["lat"], r["lon"], r["change_between"], r["largest_step_share"], r["series"])
