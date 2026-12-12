"""Step 6 - when did earthworks appear along each kilometre of the rail link?

For every pass, at every station (every 100 m along the centreline):

1. Brightness = mean of blue, green and red. Cloud, shadow and no data are masked.
2. Contrast = brightness on the line (within 20 m of the centreline) minus the
   median brightness of the desert on both sides (100 to 300 m out). Fresh
   embankment, cuttings and the service road are bare and bright: positive
   contrast. Untouched scrub-covered dunes: about zero.
3. Each 1 km segment takes the median of its stations (at least 5 clear).

A segment counts as built from the first date on which its contrast is above
the threshold *and stays above it* on at least 80% of later clear dates, so a
single bright day (dust, a dry spell) does not count.

What this can see: bare earthworks a few tens of metres wide. It cannot see
whether rails and sleepers have been laid, signals, or stations.

Usage:   python thar-coal/rail_progress.py     (after download.py rail)
Output:  output/rail_segments.csv     one row per km: position, contrast on
                                      every date, first date built
         output/rail_progress.csv     km with earthworks, by month
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "src"))
from pakgeoint import profiles, s2, sites  # noqa: E402

CORE_M, FLANK_M = 20, (100, 300)
THRESHOLD = 250            # brightness units (reflectance x 10000): halfway between undisturbed desert (~0-60) and built line (~500-650); see README
PERSIST = 0.8
MIN_STATIONS = 5
OUT = HERE / "output"


def contrast(f):
    z = np.load(f)
    b = (z["B02"].astype("float32") + z["B03"] + z["B04"]) / 3
    b[(z["B04"] == 0) | np.isin(z["SCL"], s2.SCL_BAD)] = np.nan
    off = np.abs(z["offsets"])
    core = np.nanmean(np.where(off <= CORE_M, b, np.nan), axis=1)
    flank_px = (off >= FLANK_M[0]) & (off <= FLANK_M[1])
    flank_vals = b[:, flank_px]
    flank = np.nanmedian(flank_vals, axis=1)
    enough = np.mean(~np.isnan(flank_vals), axis=1) >= 0.5
    c = core - flank
    c[~enough] = np.nan
    return c, z["km"]


def main():
    files = sorted((HERE / "data" / "raw" / "rail").glob("*.npz"))
    per_date = {}              # date -> per-km contrast (east and west of one month kept separate)
    km = None
    for f in files:
        c, km_st = contrast(f)
        seg = np.floor(km_st).astype(int)
        n_seg = seg.max() + 1
        vals = np.full(n_seg, np.nan)
        for s in range(n_seg):
            v = c[seg == s]
            v = v[~np.isnan(v)]
            if len(v) >= MIN_STATIONS:
                vals[s] = np.median(v)
        per_date[f.stem] = vals
        km = n_seg
    dates = sorted(per_date, key=lambda k: k[:10])
    mat = np.array([per_date[d] for d in dates])          # (dates, segments)
    built_from = []
    for s in range(km):
        col = mat[:, s]
        first = ""
        for i, d in enumerate(dates):
            if np.isnan(col[i]) or col[i] <= THRESHOLD:
                continue
            later = col[i:][~np.isnan(col[i:])]
            if np.mean(later > THRESHOLD) >= PERSIST:
                first = d[:10]
                break
        built_from.append(first)

    st = profiles.stations(sites.get("thar-rail-link")["centreline"], 1000)
    lon, lat = profiles.to_lonlat(st["x"], st["y"])
    with open(OUT / "rail_segments.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["km", "lon", "lat", "built_from"] + [d for d in dates])
        for s in range(km):
            w.writerow([s, round(lon[min(s, len(lon) - 1)], 5), round(lat[min(s, len(lat) - 1)], 5),
                        built_from[s]] + ["" if np.isnan(v) else int(round(v)) for v in mat[:, s]])
    months = sorted({d[:7] for d in dates})
    covered = defaultdict(int)
    with open(OUT / "rail_progress.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["month", "km_with_earthworks", "km_total"])
        for m in months:
            n = sum(1 for b in built_from if b and b[:7] <= m)
            covered[m] = n
            w.writerow([m, n, km])
    print(f"{km} km; earthworks visible: Nov 2024 {covered[months[0]]} km, "
          f"{months[-1]} {covered[months[-1]]} km; never: {sum(1 for b in built_from if not b)} km")


if __name__ == "__main__":
    main()
