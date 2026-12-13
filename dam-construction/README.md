# Diamer-Bhasha and Mohmand dams: construction, autumn 2024 to autumn 2026

Conclusions are in [FINDINGS.md](FINDINGS.md). Run everything from the repository root:

```
pip install rasterio numpy scipy matplotlib requests pillow
python dam-construction/find_scenes.py   # autumn passes (late Sep to mid Dec) of 2024, 2025, 2026
python dam-construction/download.py      # each site out of ~85 passes (~750 MB, git-ignored) + terrain model
python dam-construction/change.py        # ground that changed each year in the works zone
python dam-construction/water.py         # where the river ran each autumn
python dam-construction/make_figures.py  # figures in output/
```

The sites are in [`config/sites.json`](../config/sites.json) with `"category": "dam-construction"`: a seed
point on the published dam axis, the tiles and box, and a `works` zone (a radius around the
axis and a height limit). Adding another dam under construction means adding an entry there.

## The question, and why it is harder than the reservoirs

A dam under construction has no lake to measure yet. What changes is the ground: slopes
cut back to rock for the abutments, quarries and borrow pits, spoil dumps, cofferdams,
concrete, and the river moved aside into tunnels. So this study looks for **ground that
changed between one autumn and the next** in the valley around each dam, and for **where
the river ran**.

The difficulty is light. Both dams sit in steep valleys (Diamer-Bhasha in a gorge with slopes
rising 2 km above the Indus). A slope in sun on one image and in shade on another looks like
"change" everywhere. A first try, comparing autumn composites, found thousands of hectares of
change that was really shadows moving. The method below is the fix.

## What each step does, simply

1. **Same weeks every year (`find_scenes.py`).** Only late September to mid-December: the
   air is clear after the monsoon, snow has not reached the valley floor, and the rivers are low.
   Comparing the same calendar weeks means the sun is at nearly the same height and direction.
2. **Cut out the sites (`download.py`).** Blue, green, red, near-infrared (10 m) and
   shortwave infrared (20 m) plus the scene classification layer, onto one 10 m grid per
   site. Also the free **Copernicus 30 m terrain model** (DEM) on the same grid.
3. **Works zone.** Within 4 km of the Diamer-Bhasha axis (3 km at Mohmand) and below 1,400 m
   (720 m) above sea level, so roughly 450 m (350 m) above the river. That is the valley floor
   and lower slopes, where the works are, and it leaves out high slopes that catch snow.
   A pass is used if the box has no gaps and cloud, shadow or snow cover at most 2% of the
   works zone.
4. **Compare like with like (`change.py`).**
   - Pair passes from two years that are at most 5 calendar days apart (9–10 pairs per year).
   - From the terrain model and the sun's position, compute **cos i**, how directly the sun
     strikes each pixel (1 = face-on, 0 = grazing).
   - Split the works zone into 12 groups of equal cos i. Within each group, stretch the later
     image so its brightness distribution matches the earlier one (**quantile matching**).
     Haze, which lifts shaded slopes more than sunlit ones, is removed this way.
   - What remains is local change. A pixel has **changed** if it is more than 3% reflectance
     brighter (or darker) in at least two-thirds of the pairs, and in at least two.
   - **False-alarm check.** The same test runs on a ring of natural ground just outside the works
     zone. Its rate of "change" per 1,000 ha is the noise floor.
5. **Where the river ran (`water.py`).** On every usable pass, a pixel is water if its water index
   (MNDWI, green against shortwave infrared) is above 0.1, it is dark in near-infrared, and it is
   not in deep shadow. A pixel is water for that autumn if it was water in at least half the passes.
6. **Look at it (`make_figures.py`).** The same week in three years, the change maps, the river
   maps, and close-ups of the largest changed patches, to say what each change *is*.

## Outputs (`output/`)

| File | What it shows |
|---|---|
| `01_<site>_autumns.png` | True colour on the same autumn week of 2024, 2025, 2026, with the works zone |
| `02_<site>_change.png` | Ground that got brighter (red) or darker (blue), each year |
| `03_change_area.png` | Hectares changed per year at both sites, with threshold range |
| `04_<site>_water.png` | How often each pixel was water, each autumn |
| `05_<site>_patches.png` | The four largest changed patches, same week each year |
| `06_diamer-bhasha_light.png` | One image pair compared three ways: why the terrain correction is needed |
| `change_<site>.csv` | Per year: image pairs, noise, hectares brighter/darker at 2%, 3%, 4%, and the false-alarm rate |
| `water_<site>.csv` | Per autumn: passes, water hectares in the works zone and within 500 m of the axis |
| `patches_<site>.csv` | Position and size of the patches in figure 05 |
| `passes_<site>.csv` | Every pass: gaps, cloud over the works, used or not, sun height |

`data/scenes_<site>.csv` lists every pass and the files it came from.

## Lessons learned along the way

- **In mountains, light is the main signal.** The first comparison, of seasonal median images,
  called thousands of hectares "changed" at Diamer-Bhasha. Matching dates helped; matching each
  pair within groups of equal illumination, from a terrain model, is what made it usable.
- **Measure the noise, don't guess it.** The control ring says how much "change" the method finds
  where nothing should happen. At Mohmand the works change at 11–16 times that rate; at
  Diamer-Bhasha about 3 times. Both are real, but Bhasha's numbers are less certain.
- **An image can be empty.** One Diamer-Bhasha pass listed with almost no missing data was
  blank over the site; the gap check catches that now.
- **Change in plan is not progress.** A dam rising in place, or concrete poured into a pit that was
  already dug, barely changes the view from above. Height needs stereo imagery or a newer terrain
  model; these 10 m images cannot see it.

## Next steps

- Sentinel-1 radar, which sees through cloud and responds to surface roughness, for a monthly
  series instead of autumn only.
- A newer elevation model (or stereo pairs) to measure the dam body's height.
- Dasu (downstream of Diamer-Bhasha) and Tarbela's 5th extension could be added through the config.
