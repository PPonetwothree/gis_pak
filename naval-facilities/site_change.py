r"""
site_change.py - openly visible change at two publicly reported naval sites:

  akram  : the Koh-e-Batil headland, Gwadar, around the coordinates Wikipedia
           gives for PNS Akram (25.1009 N, 62.3729 E). Uses the Gwadar clips.
  jiwani : Jiwani town and coast. Public sources say there is a "small naval
           base" here but give no location, so the whole clip is assessed.

For each site it makes:
  1. a strip of every date with ONE fixed colour stretch (comparable colours)
  2. a persistent change map (change vector analysis, first vs last date,
     confirmed against the second-to-last date) + changes_<site>.csv
  3. water<->land change (needs two early and two late dates to agree)
  4. a coarse "bright objects on the water" count per date (a vessel proxy)

Same methods as ../change-detection, explained in README.md. Run from
D:\GIS_Pakistan:
    .venv\Scripts\python.exe naval-facilities\site_change.py
"""
import csv
import glob
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from rasterio.warp import transform
from scipy import ndimage

HERE = Path(__file__).resolve().parent
OUT = HERE / "output"
OUT.mkdir(exist_ok=True)

WATER_NDWI = 0.0     # NDWI above this, AND NIR below WATER_NIR, = water
WATER_NIR = 0.12
K_MAD = 6.0          # change threshold: median + K_MAD x robust spread
MIN_BLOB_PX = 8      # smallest change patch kept (800 m2)
STRETCH = 0.35       # fixed reflectance stretch for every picture

SITES = {
    "akram": dict(
        files=sorted(glob.glob(str(HERE.parent / "scene-finder/imagery/gwadar_*_B2348.tif"))),
        skip={"2025-01-28"},           # clip 99% empty
        hazy={"2025-09-05"},
        centre=(25.1009, 62.3729),     # Wikipedia coordinates for PNS Akram
        half_px=150,                   # 3 x 3 km box
    ),
    "jiwani": dict(
        files=sorted(glob.glob(str(HERE / "imagery/jiwani_*_B2348.tif"))),
        skip=set(), hazy=set(),
        centre=None, half_px=None,     # whole clip
    ),
}


def load(site):
    """Read every date, cut to the site box, convert to reflectance."""
    cfg = SITES[site]
    dates, cubes = [], []
    for f in cfg["files"]:
        d = Path(f).name.split("_")[1]
        if d in cfg["skip"]:
            continue
        with rasterio.open(f) as s:
            a = s.read().astype("float32") / 10000.0      # value/10000 = reflectance
            crs, tr = s.crs, s.transform
            if cfg["centre"]:
                lat, lon = cfg["centre"]
                x, y = transform("EPSG:4326", crs, [lon], [lat])
                r, c = s.index(x[0], y[0])
                h = cfg["half_px"]
                a = a[:, r - h:r + h, c - h:c + h]
                tr = s.window_transform(((r - h, r + h), (c - h, c + h)))
        dates.append(d)
        cubes.append(a)
    return dates, np.stack(cubes), crs, tr      # stack: (date, band, row, col)


def nd(a, b):
    return (a - b) / np.maximum(a + b, 1e-6)


def to_lonlat(crs, tr, rows, cols):
    xs, ys = rasterio.transform.xy(tr, rows, cols)
    lon, lat = transform(crs, "EPSG:4326", np.atleast_1d(xs), np.atleast_1d(ys))
    return np.array(lat), np.array(lon)


def rgb(cube):
    return np.clip(np.dstack([cube[2], cube[1], cube[0]]) / STRETCH, 0, 1)


def normalise(img, ref, mask):
    """Scale each band so stable land's median matches the reference date
    (removes overall haze / sun-angle brightness differences)."""
    out = img.copy()
    for b in range(img.shape[0]):
        out[b] *= np.median(ref[b][mask]) / max(np.median(img[b][mask]), 1e-6)
    return out


def cva(a, b):
    """Change vector analysis: distance each pixel moved in 4-band space."""
    return np.sqrt(((a - b) ** 2).sum(axis=0))


def robust_threshold(x):
    med = np.median(x)
    mad = 1.4826 * np.median(np.abs(x - med))
    return med + K_MAD * mad


def run(site):
    dates, S, crs, tr = load(site)
    hazy = SITES[site]["hazy"]
    n = len(dates)
    B, G, R, N = S[:, 0], S[:, 1], S[:, 2], S[:, 3]
    water = (nd(G, N) > WATER_NDWI) & (N < WATER_NIR)          # (date, row, col)
    valid = S.min(axis=1) > 0

    # ---- 1. strip of every date ------------------------------------------
    cols = min(n, 5)
    rows_ = int(np.ceil(n / cols))
    fig, ax = plt.subplots(rows_, cols, figsize=(4 * cols, 4 * rows_))
    for a in ax.flat:
        a.axis("off")
    for i, a in enumerate(ax.flat[:n]):
        a.imshow(rgb(S[i]))
        a.set_title(dates[i] + (" (hazy)" if dates[i] in hazy else ""))
        if SITES[site]["centre"]:
            h = SITES[site]["half_px"]
            a.plot(h, h, "r+", ms=14, mew=2)
    fig.suptitle(f"{site}: every date, fixed stretch 0 to {STRETCH} reflectance"
                 + (" (red + = published coordinates)" if SITES[site]["centre"] else ""))
    fig.tight_layout()
    fig.savefig(OUT / f"{site}_01_all_dates.png", dpi=90)
    plt.close(fig)

    # ---- 2. persistent land change (first vs last, confirmed) ------------
    first, last = 0, n - 1
    confirm = n - 2 if dates[n - 2] not in hazy else n - 3
    land = (~water[first]) & (~water[last]) & (~water[confirm]) & valid.all(axis=0)
    ref = S[first]
    lastn = normalise(S[last], ref, land)
    confn = normalise(S[confirm], ref, land)
    mag = cva(lastn, ref)
    mag_c = cva(confn, ref)
    thr = robust_threshold(mag[land])
    dbright = lastn.mean(0) - ref.mean(0)
    dbright_c = confn.mean(0) - ref.mean(0)
    changed = land & (mag > thr) & (mag_c > thr) & (np.sign(dbright) == np.sign(dbright_c))

    # ---- 3. water <-> land (two early AND two late dates must agree) -----
    early = [0, 1]
    late = [i for i in range(n - 1, -1, -1) if dates[i] not in hazy][:2]
    new_land = water[early].all(0) & (~water[late]).any(0) & (~water[late]).all(0)
    new_water = (~water[early]).all(0) & water[late].all(0)

    # patches
    recs = []
    for label, m in (("brighter surface", changed & (dbright > 0)),
                     ("darker surface", changed & (dbright < 0)),
                     ("new land (water->land)", new_land),
                     ("new water (land->water)", new_water)):
        lab, k = ndimage.label(m, structure=np.ones((3, 3)))
        for j in range(1, k + 1):
            rr, cc = np.nonzero(lab == j)
            if rr.size < MIN_BLOB_PX:
                continue
            r0, c0 = int(rr.mean()), int(cc.mean())
            lat, lon = to_lonlat(crs, tr, [r0], [c0])
            # when: which consecutive step has the biggest brightness jump
            series = S[:, :, rr, cc].mean(axis=(1, 2))           # (date,)
            steps = np.abs(np.diff(series))
            for i in range(len(steps)):
                if dates[i] in hazy or dates[i + 1] in hazy:
                    steps[i] *= 0.5                                # trust hazy steps less
            s = int(np.argmax(steps))
            recs.append(dict(site=site, type=label, area_m2=rr.size * 100,
                             row=r0, col=c0, lat=round(lat[0], 5), lon=round(lon[0], 5),
                             change_between=f"{dates[s]} and {dates[s + 1]}",
                             brightness_series=";".join(f"{v:.3f}" for v in series)))
    recs.sort(key=lambda r: -r["area_m2"])
    for i, r in enumerate(recs, 1):
        r["id"] = i
    with open(OUT / f"{site}_changes.csv", "w", newline="", encoding="utf-8") as f:
        fields = ["id", "site", "type", "area_m2", "lat", "lon", "row", "col",
                  "change_between", "brightness_series"]
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(recs)

    fig, ax = plt.subplots(1, 3, figsize=(18, 6.5))
    ax[0].imshow(rgb(S[first])); ax[0].set_title(f"{dates[first]}")
    ax[1].imshow(rgb(S[last])); ax[1].set_title(f"{dates[last]}")
    ax[2].imshow(rgb(S[last]) * 0.5)
    ov = np.zeros(changed.shape + (4,))
    ov[changed & (dbright > 0)] = (1, 1, 0, 1)
    ov[changed & (dbright < 0)] = (1, 0, 1, 1)
    ov[new_land] = (1, 0.3, 0, 1)
    ov[new_water] = (0, 0.6, 1, 1)
    ax[2].imshow(ov)
    for r in recs[:15]:
        ax[2].text(r["col"] + 4, r["row"], str(r["id"]), color="w", fontsize=9)
    ax[2].set_title("persistent change: yellow brighter, magenta darker,\n"
                    "orange new land, blue new water (numbers = csv id)")
    for a in ax:
        a.axis("off")
    fig.tight_layout()
    fig.savefig(OUT / f"{site}_02_change_map.png", dpi=90)
    plt.close(fig)

    # ---- 4. bright objects on the water (coarse vessel proxy) ------------
    # "Open water" = water on every non-hazy date, then shrunk by 3 pixels
    # (30 m) so beach, surf and moored-at-the-shore boats are not counted.
    good = [i for i in range(n) if dates[i] not in hazy]
    open_w = ndimage.binary_erosion(water[good].all(0), iterations=3)
    counts = []
    for i in range(n):
        nir = N[i]
        bg = np.median(nir[open_w])
        spread = 1.4826 * np.median(np.abs(nir[open_w] - bg))
        hit = open_w & (nir > bg + max(8 * spread, 0.03))          # much brighter than the sea
        lab, k = ndimage.label(hit, structure=np.ones((3, 3)))
        sizes = ndimage.sum(hit, lab, range(1, k + 1))
        # 2 to 60 pixels: ~20 m to a few hundred m long. 1-pixel hits are
        # mostly whitecaps or noise; bigger blobs are foam or sediment plumes.
        keep = [(j + 1) for j, s in enumerate(sizes) if 2 <= s <= 60]
        cents = ndimage.center_of_mass(hit, lab, keep) if keep else []
        counts.append(dict(date=dates[i], objects=len(keep), hazy=dates[i] in hazy,
                           water_px=int(open_w.sum()),
                           sea_nir=round(float(bg), 4),
                           centroids=";".join(f"{int(r)}/{int(c)}" for r, c in cents)))
    with open(OUT / f"{site}_water_objects.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(counts[0]))
        w.writeheader()
        w.writerows(counts)

    fig, ax = plt.subplots(figsize=(9, 3.5))
    ax.bar(range(n), [c["objects"] for c in counts],
           color=["#bbb" if c["hazy"] else "#3b6ea8" for c in counts])
    ax.set_xticks(range(n), dates, rotation=45, ha="right")
    ax.set_ylabel("bright objects on open water")
    ax.set_title(f"{site}: objects 20 m to ~300 m on open water, one snapshot per date (grey = hazy)")
    fig.tight_layout()
    fig.savefig(OUT / f"{site}_03_water_objects.png", dpi=90)
    plt.close(fig)

    print(f"\n== {site}: {n} dates {dates[0]}..{dates[-1]}, box {S.shape[2]}x{S.shape[3]} px")
    print(f"   land pixels {land.sum()}, CVA threshold {thr:.3f}, changed px {changed.sum()}, "
          f"new land px {new_land.sum()}, new water px {new_water.sum()}")
    for r in recs[:15]:
        print(f"   #{r['id']:<3} {r['type']:24} {r['area_m2']:>6} m2  "
              f"{r['lat']},{r['lon']}  {r['change_between']}")
    print("   water objects:", [(c["date"], c["objects"]) for c in counts])
    return dates, S, recs, counts


if __name__ == "__main__":
    for s in SITES:
        run(s)
