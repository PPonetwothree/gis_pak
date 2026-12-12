# Tarbela and Mangla reservoirs: water surface over two years

Conclusions are in [FINDINGS.md](FINDINGS.md). Run everything from the repository root:

```
pip install rasterio numpy scipy matplotlib pandas requests shapely pillow
python reservoirs/find_scenes.py      # ~2 min: list every pass, Nov 2024 - Nov 2026
python reservoirs/download.py         # ~60 min: cut each reservoir out of ~420 passes (~1 GB, git-ignored)
python reservoirs/make_outline.py     # draw each reservoir's outline into config/sites.json
python reservoirs/water_area.py       # water area on every clear date
python reservoirs/make_figures.py     # figures in output/
```

The sites (tiles, box, a seed point on the lake, the zone below the dam to leave
out) are in [`config/sites.json`](../config/sites.json). The scripts loop over every
site with `"category": "reservoir"`, so adding another reservoir means adding an entry
there, with no code changes.

## What each step does, simply

1. **Which tiles? (`find_scenes.py`).** Sentinel-2 cuts the world into ~110 km
   tiles. Tarbela happens to sit where four tiles meet (43SBT, 43SCT, 43SBU,
   43SCU); Mangla needs two. The script lists every scene of each tile on the public
   AWS bucket and groups them by date, since one satellite pass images
   neighbouring tiles together.
2. **Cut out the reservoir (`download.py`).** For each date it reads only the
   pixels inside the site's box from each tile (cloud-optimised GeoTIFFs allow
   this over HTTP) and stitches the tiles onto one 20 m grid
   (`src/pakgeoint/s2.py`). It keeps three things:
   - green (B03) and shortwave infrared (B11), combined into the **Modified
     Normalised Difference Water Index**, MNDWI = (green − SWIR) / (green + SWIR).
     Water absorbs SWIR almost completely, so MNDWI is high over water and low over
     land, including muddy water and dark hillsides, which fool the simpler NDWI;
   - the **scene classification layer** (SCL), ESA's per-pixel label of cloud,
     cloud shadow, water, vegetation and so on.
3. **What counts as the reservoir? (`make_outline.py`).** The box also holds the
   river below the dam, canals, ponds and hill shadows. Using dates where the whole
   box is clear, it counts how often each pixel is water, grows a region outward from a
   seed point on the lake through pixels that are water at least 5% of the time,
   cuts off a hand-drawn zone below the dam, and widens the result by 500 m. That
   polygon is saved in the config, so anyone can see exactly what was measured.
4. **Measure (`water_area.py`).** For each date:
   - skip it if more than 1% of the outline is cloud, shadow or missing data (a
     hidden bit of lake would read as dry land);
   - pick the water threshold for that date with **Otsu's method**, which finds the cut
     that best splits the pixels into two groups (water and shore). A fixed
     threshold of 0 failed on hazy days, when the whole lake's index sinks;
   - count water pixels (dropping specks under 1 ha) × 400 m².
5. **Look at it (`make_figures.py`).** The time series, a month-by-month comparison
   of 2025 and 2026, a map of how often each pixel was water, and true-colour images
   of the lowest and highest dates with the measured waterline drawn on, to check
   by eye that the line follows the shore.

## Outputs (`output/`)

| File | What it shows |
|---|---|
| `01_water_area.png` | Water surface on every clear date, both reservoirs |
| `02_monthly_compare.png` | Monthly median water surface, 2025 against 2026 (and Nov 2024) |
| `03_<site>_frequency.png` | Share of clear dates each pixel was water: the permanent lake and the drawdown zone |
| `04_<site>_low_high.png` | True colour on the lowest and highest clear date, with waterline and outline |
| `water_area_<site>.csv` | Every pass: cloud share over the outline, used or not, threshold, water km² |

`data/scenes_<site>.csv` lists every pass and the files it came from.

## Lessons learned along the way

- **A site on a tile corner needs stitching.** Tarbela's eastern arm is cut off
  in any single tile. Some passes cover only part of the site (the edge of the orbit's
  swath); they are rejected by the "at most 1% missing" rule rather than up front.
- **Stitch tiles from one pass only.** Two satellites can image neighbouring
  tiles on the same day, at different times and under different cloud. The first
  version grouped tiles by date alone and stitched 15 such mixed pairs at Mangla
  (none passed the cloud check, so no result changed). Tiles are now grouped by
  date and spacecraft; unmixing them recovered 10 more clear Mangla dates.
- **Check cloud over the thing you measure, not the whole tile.** Tile cloud cover
  of 40% can still mean a perfectly clear lake, and 5% can sit right on it.
- **Fixed thresholds break on hazy days.** The first version showed Tarbela
  "losing" 30 km² in a week in September 2025. The water hadn't moved; haze had
  pushed the whole lake's index towards zero.
- **Area ≠ storage.** The obvious next step is to pair the areas with official
  daily levels to build an area–level curve.

## Next steps

- WAPDA daily levels to turn areas into volumes, and to check the satellite series.
- Sentinel-1 radar to fill the monsoon gap: radar sees water through cloud.
- More reservoirs: Diamer-Bhasha and Mohmand (both under construction) could be
  tracked for construction progress rather than water.
