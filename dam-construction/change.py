"""Step 3 - where did the ground change in the works zone from one autumn to the next?

The problem: in a steep valley, most of the difference between two images is
light, not change. A slope in full sun one year and half-shaded the next, or
a hazier day that lifts the shadows, looks like "change" all over the mountain.
Three steps take most of that out:

1. Pair passes from the *same weeks* of two years (no more than 5 days apart in
   the calendar), so the sun stands at nearly the same height and direction.
2. Compare like with like. From the terrain model, work out how directly the
   sun strikes each pixel (cos i). Split the works zone into 12 groups by cos i,
   and within each group stretch the later image's brightness so that its
   distribution matches the earlier one (quantile matching). Haze that lifts
   shadowed slopes more than sunlit ones is removed this way.
3. What is left is local change. A pixel counts as changed if, after matching,
   it is more than THRESHOLD brighter (or darker) in at least two-thirds of the
   pairs, and in at least two pairs. Specks are removed (morphological opening).

A false-alarm check runs alongside: the same test on a ring of natural ground
just outside the works zone (from 500 m to 3 km beyond it, same height limit),
where little should change. Its rate, in hectares per 1,000 ha, is the noise
level the works zone is compared against.

Brighter = ground newly cut, cleared, dumped or concreted, or a dry river bed.
Darker = new water, wet ground, plants growing back, or new shadow cast by a
new structure. Which it is comes from looking at the images, not from this step.

Usage:   python dam-construction/change.py      (after download.py)
Output:  output/passes_<site>.csv    every pass: nodata, cloud over the works, used or not
         output/change_<site>.csv    per step: pairs used, hectares brighter and darker,
                                     and changed hectares per 1,000 ha in the works zone and in
                                     the natural control ring
         data/change_<site>.npz      maps for the figures (git-ignored)
"""
import csv
from datetime import date

import numpy as np
from scipy import ndimage

import common
from common import OUT, sites

STEPS = [(2024, 2025), (2025, 2026), (2024, 2026)]
MAX_DAYS_APART = 5           # in day of year
MIN_PAIRS = 2
AGREE = 2 / 3
THRESHOLD = 300              # brightness, reflectance x 10000
SENSITIVITY = (200, 300, 400)
BINS = 12
PIXEL_HA = 0.01              # 10 m x 10 m


def doy(d):
    return date.fromisoformat(d).timetuple().tm_yday


def brightness(b):
    return (b["B02"].astype("float32") + b["B03"] + b["B04"]) / 3


def match_pairs(rows, y0, y1):
    """One-to-one pairs (earlier year, later year), closest calendar days first."""
    a = [r for r in rows if r["usable"] and r["date"].startswith(str(y0))]
    b = [r for r in rows if r["usable"] and r["date"].startswith(str(y1))]
    cand = sorted((abs(doy(p["date"]) - doy(q["date"])), i, j)
                  for i, p in enumerate(a) for j, q in enumerate(b))
    used_a, used_b, pairs = set(), set(), []
    for gap, i, j in cand:
        if gap <= MAX_DAYS_APART and i not in used_a and j not in used_b:
            used_a.add(i), used_b.add(j)
            pairs.append((a[i], b[j]))
    return sorted(pairs, key=lambda p: p[0]["date"])


def residual(ra, rb, elev, works):
    """Later minus earlier brightness, after matching within groups of equal illumination."""
    ba, bb = common.load(ra), common.load(rb)
    a, b = brightness(ba), brightness(bb)
    ok = works & ~np.isin(ba["SCL"], common.BAD) & ~np.isin(bb["SCL"], common.BAD)
    ci = common.cos_incidence(elev, (ra["sun_el"] + rb["sun_el"]) / 2, (ra["sun_az"] + rb["sun_az"]) / 2)
    edges = np.quantile(ci[ok], np.linspace(0, 1, BINS + 1))
    group = np.clip(np.digitize(ci, edges[1:-1]), 0, BINS - 1)
    q = np.linspace(1, 99, 99)
    out = np.full(a.shape, np.nan, dtype="float32")
    for g in range(BINS):
        m = ok & (group == g)
        if m.sum() < 500:
            continue
        out[m] = np.interp(b[m], np.percentile(b[m], q), np.percentile(a[m], q)) - a[m]
    return out


def vote(res, threshold):
    valid = np.sum(~np.isnan(res), axis=0)
    up = np.sum(res > threshold, axis=0)
    down = np.sum(res < -threshold, axis=0)
    enough = valid >= MIN_PAIRS
    brighter = ndimage.binary_opening(enough & (up >= AGREE * valid))
    darker = ndimage.binary_opening(enough & (down >= AGREE * valid))
    return brighter, darker


def control_ring(site):
    """Natural ground from 500 m to 3 km outside the works zone, same height limit."""
    def zone(extra):
        return common.works_zone(dict(site, works=dict(site["works"], radius_m=site["works"]["radius_m"] + extra)))
    return zone(3000) & ~zone(500)


def main():
    OUT.mkdir(exist_ok=True)
    for site in sites.load("dam-construction"):
        works = common.works_zone(site)
        ctrl = control_ring(site)
        elev, _ = common.dem(site)
        rows = common.sun(site, common.quality(site, common.passes(site), works))
        with open(OUT / f"passes_{site['id']}.csv", "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["date", "spacecraft", "nodata_pct", "bad_in_works_pct", "used", "sun_elevation"])
            for r in rows:
                w.writerow([r["date"], r["spacecraft"], round(100 * r["nodata"], 1),
                            round(100 * r["bad_works"], 1), int(r["usable"]), round(r["sun_el"], 1)])
        print(f"{site['id']}: {sum(r['usable'] for r in rows)} of {len(rows)} passes usable; "
              f"works zone {works.sum() * PIXEL_HA:.0f} ha")

        maps, table = {"works": works}, []
        for y0, y1 in STEPS:
            pairs = match_pairs(rows, y0, y1)
            if len(pairs) < MIN_PAIRS:
                print(f"  {y0}->{y1}: only {len(pairs)} pairs, skipped")
                continue
            res = np.array([residual(a, b, elev, works) for a, b in pairs])
            row = {"step": f"{y0}-{y1}", "pairs": len(pairs),
                   "pair_dates": " ".join(f"{a['date']}/{b['date']}" for a, b in pairs),
                   "noise_sd": round(float(np.nanstd(res)), 0)}
            for t in SENSITIVITY:
                up, down = vote(res, t)
                row[f"brighter_ha_t{t}"] = round(up.sum() * PIXEL_HA, 1)
                row[f"darker_ha_t{t}"] = round(down.sum() * PIXEL_HA, 1)
                if t == THRESHOLD:
                    maps[f"brighter_{y0}_{y1}"], maps[f"darker_{y0}_{y1}"] = up, down
            maps[f"median_{y0}_{y1}"] = np.nanmedian(res, axis=0).astype("float32")
            changed = row[f"brighter_ha_t{THRESHOLD}"] + row[f"darker_ha_t{THRESHOLD}"]
            row["works_per_1000ha"] = round(1000 * changed / (works.sum() * PIXEL_HA), 1)
            cres = np.array([residual(a, b, elev, ctrl) for a, b in pairs])
            cup, cdown = vote(cres, THRESHOLD)
            row["control_per_1000ha"] = round(1000 * (cup.sum() + cdown.sum()) / ctrl.sum(), 1)
            table.append(row)
            print(f"  {y0}->{y1}: {len(pairs)} pairs, noise sd {row['noise_sd']:.0f}; "
                  f"brighter {row[f'brighter_ha_t{THRESHOLD}']} ha, darker {row[f'darker_ha_t{THRESHOLD}']} ha; "
                  f"changed per 1000 ha: works {row['works_per_1000ha']}, control {row['control_per_1000ha']}")
        with open(OUT / f"change_{site['id']}.csv", "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(table[0]))
            w.writeheader()
            w.writerows(table)
        np.savez_compressed(common.DATA / f"change_{site['id']}.npz", **maps)


if __name__ == "__main__":
    main()
