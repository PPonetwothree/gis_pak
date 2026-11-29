# Military facilities: testing a public claim with free imagery

Conclusions are in [FINDINGS.md](FINDINGS.md). Run from `D:\GIS_Pakistan`, in this order:

```
.venv\Scripts\python.exe military-facilities\may2025_berth.py
.venv\Scripts\python.exe military-facilities\may2025_quay_zoom.py
.venv\Scripts\python.exe military-facilities\may2025_compare.py
.venv\Scripts\python.exe military-facilities\may2025_alongside.py
```

## Why this study looks like this

Public sources name army formations at Gwadar but give no locations, so there was nothing to image there. The one dated, located military claim in the study window was a report of warships crowding Gwadar's main quay around 10 May 2025. So the study tests that claim.

## What each step does, simply

1. **A dense time series instead of quarterly snapshots (`may2025_berth.py`).** Sentinel-2 passes every 2 to 5 days. The script takes every scene from 15 Apr to 5 Jun 2025 already listed in `../scene-finder/gwadar_scenes.csv` and downloads a small 3 x 2.4 km box around the quay. It reuses the windowed download from `../scene-finder/download_clips.py`, and records the cloud over the box from the scene's classification layer (SCL).
2. **Look closely (`may2025_quay_zoom.py`, `may2025_compare.py`).** These zoom in on the quay face with the same colour stretch on every date. At 10 m a 140 m frigate is about 14 x 2 pixels: a small grey streak against the dark sea.
3. **Put a rough number on it (`may2025_alongside.py`).** On a clear date the script finds the quay edge, then takes the 4 pixels (40 m) of water in front of it. Water absorbs near-infrared light and a ship's hull and deck reflect it, so each date it counts strip pixels that are clearly brighter in near-infrared than the open sea that day. Comparing against that day's sea, not a fixed number, keeps muddy water from counting as ships.

## Outputs (`output/`)

| File | What it shows |
|---|---|
| `may2025_berth_all_dates.png` | The quay area on every date, with cloud % |
| `may2025_quay_zoom.png` | The quay face on every clear date |
| `may2025_quay_compare.png` | 28 Apr, 5 May, 13 May and 2 Jun, enlarged |
| `may2025_alongside.csv` | Bright share of the 40 m strip per date |
