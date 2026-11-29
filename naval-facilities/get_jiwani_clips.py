r"""
get_jiwani_clips.py - find and download quarterly Sentinel-2 clips over
Jiwani, reusing the Gwadar scene-finder code with a different box.

Why a separate script: Jiwani is ~60 km west of Gwadar and falls in a
different Sentinel-2 tile, so the Gwadar clips (tile 41RMH) don't cover it.
Everything else (catalogue search, quarter picking, cloud/coverage check,
windowed download) is the same code, imported from ../scene-finder.

Run from D:\GIS_Pakistan:
    .venv\Scripts\python.exe naval-facilities\get_jiwani_clips.py
"""
import csv
import sys
from pathlib import Path

import rasterio

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "scene-finder"))
import find_scenes as fs          # noqa: E402  (catalogue search)
import download_clips as dc       # noqa: E402  (picking + windowed download)

# [west, south, east, north]: Jiwani town, its harbour, the headland south
# of it and the airport to the north-east (~18 x 12 km).
JIWANI_BBOX = [61.68, 25.00, 61.86, 25.11]
OUT_DIR = HERE / "imagery"
SCENES_CSV = HERE / "jiwani_scenes.csv"


def main():
    OUT_DIR.mkdir(exist_ok=True)

    # STEP 1: search the catalogue (same as find_scenes.py, new box).
    rows = fs.tidy(fs.find_scenes(JIWANI_BBOX, "2024-10-01", "2026-11-30", 20))
    print("tiles found:", sorted({r["tile"] for r in rows}))
    with open(SCENES_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    # STEP 2: pick one scene per quarter, skipping scenes that don't fully
    # cover the box (same rule as for Gwadar).
    ranked = dc.rank_scenes(SCENES_CSV)
    picks = []
    with rasterio.Env(**dc.GDAL_OPTIONS):
        for quarter, cands in ranked.items():
            for c in cands:
                item = dc.get_item(c["scene_id"])
                cov, cloud = dc.check_box(item, JIWANI_BBOX)
                if cov >= dc.MIN_COVERAGE_PCT and cloud is not None and cloud < 5:
                    picks.append((quarter, c, item, cov, cloud))
                    break
            else:
                print(f"{quarter}: no clear full-coverage scene")

        # STEP 3: windowed download of B02, B03, B04, B08.
        out = []
        for quarter, c, item, cov, cloud in picks:
            tif = OUT_DIR / f"jiwani_{c['date']}_B2348.tif"
            png = OUT_DIR / f"jiwani_{c['date']}_rgb.png"
            if not tif.exists():
                bands = []
                for key, _ in dc.BANDS:
                    data, t, crs, nd = dc.read_clip(item["assets"][key]["href"], JIWANI_BBOX)
                    bands.append(data)
                dc.save_geotiff(tif, bands, t, crs, nd, item)
                dc.save_rgb_png(png, bands[2], bands[1], bands[0], nd)
            print(f"{quarter} {c['date']} {c['scene_id']} cover={cov}% cloud={cloud}%")
            out.append({"quarter": quarter, "date": c["date"], "scene_id": c["scene_id"],
                        "tile": c["tile"], "box_coverage_pct": cov,
                        "box_cloud_pct": cloud, "geotiff": tif.name})
    with open(OUT_DIR / "picks.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]))
        w.writeheader()
        w.writerows(out)


if __name__ == "__main__":
    main()
