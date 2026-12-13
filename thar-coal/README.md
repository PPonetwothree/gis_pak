# Thar coalfield: mine growth and the coal rail link

Conclusions are in [FINDINGS.md](FINDINGS.md). Run everything from the repository root:

```
pip install rasterio numpy scipy matplotlib pandas requests shapely pillow scikit-image
python thar-coal/find_scenes.py      # monsoon passes over the mines, monthly clear passes along the rail
python thar-coal/download.py mines   # red, near-infrared and cloud mask over both mines (43 passes)
python thar-coal/download.py rail    # ~1,170 cross-sections along the line on 42 passes
python thar-coal/rail_trace.py       # only to redraw the line: traces the centreline into config/sites.json
python thar-coal/mine_footprint.py   # bare ground through each monsoon, per mine
python thar-coal/rail_progress.py    # when earthworks appeared along each kilometre
python thar-coal/make_figures.py     # figures in output/
```

Downloads (~650 MB) go to `thar-coal/data/raw/`, which is git-ignored. The sites are in
[`config/sites.json`](../config/sites.json): `"category": "mine"` (seed point and box for each pit)
and `"category": "railway"` (a rough hand-drawn `route` and the traced `centreline`).

## Two questions, two methods

### 1. How fast are the open-pit mines growing? (`mine_footprint.py`)

An open-pit lignite mine is a hole surrounded by dumps of overburden (the sand and clay dug off
the top of the coal), haul roads and coal yards. All of it is bare. The trick is to separate
bare *mine* ground from bare *desert*, which in the Thar is most of the landscape in the dry
season.

The answer is the monsoon. From July to October the dunes and fields green up; the mine does
not. So for each monsoon:

1. Take every pass over tile 42RXN from July to October (12–18 per year) and compute **NDVI**,
   (near-infrared − red) / (near-infrared + red), a standard measure of green vegetation.
   Cloud and shadow are masked with the scene classification layer.
2. For each pixel, take the **75th percentile** of its NDVI over the season: how green it got
   when it was greenest, without trusting one lucky or hazy day. (The maximum was tried first
   and was unstable.)
3. Call a pixel **bare** if that value is below **half of the season's desert median**. The
   threshold moves with the monsoon: 2026's monsoon was weak, and a fixed threshold would have
   called half the desert bare. Pixels whose median near-infrared is very dark (below 0.20
   reflectance) also count as bare: that is exposed coal and pit-bottom water, which have a
   noisy NDVI.
4. Clean up (remove specks, keep the patch nearest the mine's seed point, fill holes) and
   measure. Report each year's bare area, the **cumulative footprint** (ground bare in any year
   so far), land newly bare, and land that went from bare to green.

### 2. How far has the rail link been built? (`rail_trace.py`, `rail_progress.py`)

There was no published line geometry to start from, so the line was traced from the imagery:

1. **Trace** (`rail_trace.py`). A November 2026 brightness mosaic at 20 m shows the corridor
   as a thin bright stripe across the dunes. A rough route was drawn by hand from the mine to
   Chhor. A **least-cost path** then runs from end to end within 3 km of that route, where cost
   is low on pixels brighter than their surroundings. The result (117 km, simplified to 30 m)
   is saved as the site's `centreline`.
2. **Sample** (`download.py rail`). Every 100 m along the line, read a 600 m cross-section
   (10 m pixels) from one clear pass per month, east and west halves separately (the line
   crosses from tile 42RXN to 42RWP and no single pass covers it all clear).
3. **Contrast.** For each cross-section, brightness within 20 m of the centreline minus the
   median brightness 100–300 m out on both sides. Untouched desert scores about 0. A cleared
   strip, embankment or haul road scores 300–900. Each kilometre takes the median of its ten
   cross-sections.
4. **Built from.** A kilometre counts as built from the first date its contrast is above
   **250** and stays above it on at least 80% of later clear dates, so a single bright day
   does not count. 250 sits halfway between undisturbed desert (median 58 in Nov 2024 on the
   east half) and the finished corridor (median 530–630 in Nov 2026). The threshold matters for
   *when* each kilometre was built, so FINDINGS gives the results for 150 to 300.

What this sees is **earthworks**: ground cleared and banked into a formation. It cannot see
rails, sleepers, ballast, signals or stations at 10 m.

## Outputs (`output/`)

| File | What it shows |
|---|---|
| `01_overview.png` | The coalfield in November 2026: both mines and the traced line to Chhor |
| `02_mine_footprints.png` | Each mine in Nov 2024 and Nov 2026, with its bare outline after each monsoon |
| `03_mine_area.png` | Bare area each year and cumulative footprint, per mine |
| `04_monsoon_greenness.png` | NDVI through each monsoon: the mines stay bare, the desert greens (less in 2026) |
| `05_rail_map.png` | The traced line, coloured by when lasting earthworks first appeared |
| `06_rail_progress.png` | Kilometres with earthworks, month by month |
| `07_rail_chips.png` | Close-ups along the line, Nov 2024 above Nov 2026 |
| `mine_footprint.csv` | Per mine and year: passes, thresholds, bare, cumulative, new and greened hectares |
| `monsoon_greenness.csv` | Desert NDVI per monsoon |
| `mine_footprints.geojson` | The bare outlines, per mine and year |
| `rail_segments.csv` | Per km: position, contrast on every date, first date built |
| `rail_progress.csv` | Kilometres built, per month |

`data/scenes_mines.csv` and `data/scenes_rail.csv` list every pass used and the files it came from.

## Lessons learned along the way

- **Use the season that separates the classes.** In the dry season a mine dump and a sand dune
  look the same. Through the monsoon, one greens and the other doesn't.
- **Thresholds relative to the year.** The 2026 monsoon greened the desert much less than
  2024 or 2025 (desert NDVI 0.23 against 0.36). A fixed NDVI threshold would have read that
  as the mines tripling in size.
- **Dark things are bare too.** Coal faces and pit water have messy NDVI. Without the
  dark-pixel rule the floor of the Block II pit dropped out of the 2026 footprint.
- **Snapping to a rough line doesn't work; tracing does.** The first attempt slid each
  cross-section sideways to the brightest point near a hand-drawn route. The route was up to
  1 km off, and the drier 2026 desert was brighter all over, so the snap latched onto dunes.
  A least-cost path follows the corridor continuously and only needs the route as a fence.
- **A flaky fetch can silently drop a tile.** A metadata request that failed once was being
  treated as "no scene", so one Tarbela pass lost a tile. Requests now retry, and a fetch that
  still fails stops the run instead of skipping data. (The reservoir results were rerun; no
  number in their findings changed.)

## Next steps

- Higher-resolution imagery for the last 10 km into Chhor, where the town and fields confuse
  the trace.
- Sentinel-1 radar for the monsoon months, when this study has no clear rail passes.
- Watch for the first coal trains: once track is laid and in use, the corridor's look should
  settle, and the mine-end loading yards should grow.
