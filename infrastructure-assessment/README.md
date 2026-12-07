# Gwadar GEOINT — critical infrastructure assessment (Nov 2024 – Nov 2026)

A self-learning, open-source geospatial intelligence (GEOINT) project. It looks at
Pakistan's Gwadar Port and the infrastructure around it, using only free Sentinel-2
satellite imagery plus published open-source reporting, and writes the result up
as an intelligence-style report (`report/index.html`).

**Everything here is open-source material.** It is a training exercise, not an
authoritative assessment.

## Questions asked

1. Did the physical infrastructure (port, reclaimed land, airports, roads) change
   in the past two years?
2. How busy is the port, judged from ships visible in imagery?
3. Where are the structural vulnerabilities (single points of failure)?

## Pipeline

| Step | Script | What it teaches |
|---|---|---|
| 1. Find imagery | `src/find_scenes.py` | MGRS tiles, reading a public S3 archive, cloud-cover metadata |
| 2. Download the area of interest | `src/download_aoi.py` | Cloud-Optimised GeoTIFF windowed reads; reprojecting lon/lat bounds to UTM |
| 3. Look at it | `src/quicklook.py` | True-colour composites, contrast stretch, lat/lon grids for orientation |
| 4. Change detection | `src/change_detection.py` | Spectral indices (NDWI/NDBI/NDVI), change-vector analysis, thresholding, polygonising |
| 5. Check by eye | `src/chips.py` | Before/after chips; why every automated hit needs verifying |
| 6. Vessel index | `src/vessel_count.py` | Time-series over ~350 scenes, median background, local contrast, scene QC |
| 7. Figures + gazetteer | `src/make_figures.py` | Cartographic output, `data/sites.geojson` |

```bash
pip install -r requirements.txt
python src/find_scenes.py
python src/download_aoi.py          # ~400 MB into data/raw (git-ignored)
python src/change_detection.py 2024-11-19 2026-11-14
python src/vessel_count.py          # reads ~350 scene windows, caches to data/raw
python src/make_figures.py
```

Data: Copernicus Sentinel-2 L2A, MGRS tile **41RMH**, from the `sentinel-cogs` AWS
Open Data bucket (Element 84). No account or API key needed.

## Lessons learned along the way

- **Naive change detection mostly finds noise.** Of the top ~25 candidates in the
  Nov 2024 → Nov 2026 comparison, nearly all were seasonal ponds drying out,
  vegetation changes or hill shadows that the water index mistook for sea. One
  apparent "new roundabout" turned out to be in the 2024 image too. Every hit got
  a visual check.
- **Ship detection at 10 m is hard.** The first version counted hundreds of
  "ships" per scene: plankton blooms, haze and surf. What fixed it:
  a per-pixel median background, a local-contrast test, a 50 m shoreline buffer,
  a minimum length of 60–100 m and a per-scene haze check. Even then, of
  20 large-hull detections only 4 were real vessels. The rest were 9 clouds,
  5 floating algae lines and 2 shoreline edges (`data/processed/vessels_verified.csv`).
- **Scene QC costs coverage.** Of ~350 passes, 79 were usable. Almost none from
  May–September (monsoon haze), and none in March–April 2026.
- **Ships at a quay merge with the quay** at 10 m resolution, so "no ship detected
  at berth" is weak evidence. The report says so.

## Next steps (blocked in the original environment)

- OpenStreetMap road network (Overpass API) → network analysis of access routes.
- GDELT / ACLED security events → threat layer.
- Sentinel-1 SAR → ship detection through haze and cloud (fills the monsoon gap).
- AIS vessel tracks to check the imagery-based vessel index.

## Outputs

- `report/index.html`: the assessment (figures in `report/figures/`)
- `data/sites.geojson`: located sites with basis and confidence
- `data/processed/change_*.gpkg`: change polygons
- `data/processed/vessels*.csv`: per-scene vessel index and analyst-verified detections
