# Change detection on the Gwadar clips

`change_detection.py` compares the 9 quarterly Sentinel-2 clips from `../scene-finder/imagery/` and writes change maps and tables to `output/`. The conclusions are in [FINDINGS.md](FINDINGS.md).

## Run it

From `D:\GIS_Pakistan`:

```
.venv\Scripts\python.exe change-detection\change_detection.py
```

It needs `rasterio`, `numpy`, `scipy` and `matplotlib` in the project venv (`scipy` and `matplotlib` were added for this step). It takes under a minute.

## What each step does, simply

1. **Load the stack.** Each GeoTIFF is read and divided by 10000 to get reflectance (0 = black, 1 = all light reflected). All dates share the same pixel grid, so pixel (row 500, col 600) is the same patch of ground in every image. 2025-01-28 is not used: its clip is 99% empty.

2. **Indices.** An index combines two bands into one number that highlights one kind of surface:
   - **NDVI** = (NIR − Red) / (NIR + Red). Plants reflect lots of near-infrared, so high NDVI = vegetation. Gwadar has very little, so NDVI is not very useful here.
   - **NDWI** = (Green − NIR) / (Green + NIR). Water absorbs near-infrared, so NDWI above 0 = water. We also require NIR below 0.12, because very white roofs can fool NDWI.
   - **Brightness** = the average of the 4 bands. New concrete, cleared ground and white roofs are bright; asphalt, stockpiles and wet ground are dark.
   - A true built-up index (NDBI) needs a shortwave-infrared band (B11), which these clips don't have.

3. **Cloud check.** A pixel much bluer-brighter than its usual value (after removing that date's overall haze) is marked as possible cloud and left out of the statistics.

4. **Land and water change.** A pixel counts as **new land** only if it is water on both early dates (2024-11, 2025-02) and land on both late dates (2026-09, 2026-11). Asking for two dates at each end throws out one-off effects like a high tide or a passing ship.

5. **Change on land: change vector analysis (CVA).** Think of each pixel's 4 band values as a point in 4-D space. If the surface changes, the point moves. CVA measures how far it moved between 2024-11-12 and 2026-11-16. Both are November images, chosen so the sun angle and season match (an "anniversary pair").
   - **Normalisation first.** One image can be slightly brighter overall because of haze or sun angle. Each band of the later image is scaled so the median of stable land matches the first image.
   - **Threshold.** A pixel is "changed" if it moved more than the median + 6 robust standard deviations (MAD) of all land pixels. MAD is used instead of the ordinary standard deviation because it isn't thrown off by the few real changes.
   - **Persistence check.** It must also be changed in 2026-09-23 compared with 2024-11, in the same direction (brighter or darker). This removes things that were only there on one day.

6. **Quarter to quarter.** The same CVA between each pair of consecutive images, to see *when* things changed. Steps touching the hazy 2025-09-05 image are greyed out.

7. **Patches.** Neighbouring changed pixels are grouped into patches (connected components). Patches under 8 pixels (800 m²) are dropped as noise. For each patch the script records its size, its centre in latitude/longitude, and which pair of images shows the biggest jump (the likely change window). These go to `output/changes.csv`.

8. **Look at it.** Automatic maps flag candidates; a human decides what they are. `07_patch_chips.png` and the `09_site_*.png` strips show the same place on every date with **one fixed colour stretch** (reflectance 0 to 0.35), so colours *can* be compared across dates, unlike the preview PNGs. The five sites in FINDINGS.md were picked from this review and are hard-coded in the `SITES` list at the end of the script.

## Outputs

| File | What it shows |
|---|---|
| `01_indices_first_vs_last.png` | NDVI, NDWI and brightness for the first and last date |
| `02_truecolour_first_vs_last.png` | True colour, first and last date, same stretch |
| `03_change_map_first_vs_last.png` | Persistent change, colour-coded by type, with patch numbers from `changes.csv` |
| `04_change_magnitude.png` | Raw CVA change magnitude on land |
| `05_quarter_to_quarter.png` | Change magnitude for each consecutive pair |
| `06_quarter_change_area.png` | Hectares above the threshold per quarter step |
| `07_patch_chips.png` | The 8 largest patches on 4 dates |
| `08_key_sites_overview.png` | Where sites A to E are |
| `09_site_A.png` to `09_site_E.png` | Each site on all 9 dates |
| `changes.csv` | Every patch: type, area, lat/lon, change window, time series |
| `stats.csv` | Per date: water and land area, vegetation pixels, brightness, cloud share |

## Tuning knobs (top of the script)

`WATER_NDWI` (water threshold), `MIN_BLOB_PX` (smallest patch kept), `K_MAD` (how strict the change threshold is; lower finds more, with more false alarms), `HAZY` (dates to trust less).
