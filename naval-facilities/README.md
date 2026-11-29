# Naval and coast guard sites: change detection

Conclusions are in [FINDINGS.md](FINDINGS.md). Run everything from `D:\GIS_Pakistan`:

```
.venv\Scripts\python.exe naval-facilities\get_jiwani_clips.py
.venv\Scripts\python.exe naval-facilities\site_change.py
.venv\Scripts\python.exe naval-facilities\site_chips.py
```

## What each step does, simply

1. **Find the sites from public reporting first.** Wikipedia gives coordinates for PNS Akram (25.1009 N, 62.3729 E) on the Koh-e-Batil headland, inside the existing Gwadar clips. Jiwani's naval base has no published location, so the whole Jiwani headland is assessed.
2. **New imagery for Jiwani (`get_jiwani_clips.py`).** Sentinel-2 cuts the world into ~110 km tiles. Gwadar is in tile 41RMH; Jiwani, 60 km west, is in 41RLH. The script imports the search and download code from `../scene-finder` and only changes the box. It keeps a scene only if it covers the whole box and less than 5% of the box is cloud. 2025-Q3 had none.
3. **Change detection (`site_change.py`).** Same ideas as `../change-detection`:
   - water = NDWI above 0 and near-infrared below 0.12;
   - **change vector analysis** between the first and last date (both November), after matching overall brightness on stable land, with a threshold of median + 6 MAD;
   - a pixel counts only if the second-to-last clear date agrees (same direction), so one-day effects drop out;
   - water to land needs two early and two late dates to agree, so tide doesn't count.
4. **Bright objects on the water.** A coarse stand-in for "vessels present". On water that is water on every clear date (shrunk by 30 m from the shore), it counts groups of 2 to 60 pixels much brighter in near-infrared than the surrounding sea. A ship reflects near-infrared; calm water absorbs it. Waves and foam also reflect, so this only works on calm days.
5. **Look at it (`site_chips.py`).** Zoomed strips of each flagged place on every date, all with the same colour stretch so dates can be compared. Every judgement in FINDINGS.md comes from looking at these, not from the automatic map alone.

## Outputs (`output/`)

| File | What it shows |
|---|---|
| `<site>_01_all_dates.png` | The whole study box on every date |
| `<site>_02_change_map.png` | First date, last date, persistent change overlay with patch ids |
| `<site>_03_water_objects.png` | Bright objects on open water per date |
| `<site>_04_chip_*.png` | Zoomed every-date strips of the sites in FINDINGS.md |
| `<site>_changes.csv` | Every change patch: type, area, lat/lon, likely change window |
| `<site>_water_objects.csv` | Object count per date, with pixel positions |
