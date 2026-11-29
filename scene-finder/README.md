# Gwadar Sentinel-2 scene finder

`find_scenes.py` lists every Sentinel-2 scene over Gwadar port between two dates that is clear enough to use, and saves them to `gwadar_scenes.csv`.

## Run it

```
python find_scenes.py
python find_scenes.py --max-cloud 10
python find_scenes.py --start 2025-01-01 --end 2025-12-31 --out 2025.csv
```

It needs only Python 3 and an internet connection. No account or API key.

## What each step teaches

1. **The catalogue (STAC).** Satellite archives publish a searchable index in a standard format called STAC. We use Earth Search, a free STAC API hosting Sentinel-2 on AWS. The same script works with other STAC APIs (such as Microsoft Planetary Computer) by changing `STAC_SEARCH_URL`.
2. **Level-2A.** We ask for `sentinel-2-l2a`, images already corrected for haze and atmosphere. That is the product to use for change detection.
3. **The area (bounding box).** `[west, south, east, north]` in degrees, longitude first. The default box covers the port, the peninsula and the East Bay expressway.
4. **Dates and cloud filter.** The server filters by `eo:cloud_cover`. That number is for the whole ~110 km tile, so a "15% cloudy" scene can still have a cloud right over the port, and a "40%" one can be clear there. Open the `preview` link to check.
5. **Paging.** Results come back 100 at a time, and the script follows the `next` link until it has them all.
6. **Tidying.** It keeps one scene per date and tile (the least cloudy), then writes a CSV with date, scene ID, cloud %, tile, satellite and a preview link.

## Downloading clipped imagery

`download_clips.py` takes `gwadar_scenes.csv`, picks one clear scene per quarter (2024-Q4 to 2026-Q4), and saves a small image of the port for each one in `imagery/`:

- `gwadar_<date>_B2348.tif`: a 4-band GeoTIFF (B02, B03, B04, B08), 1214 x 891 pixels at 10 m, in UTM zone 41N (EPSG:32641). It keeps its map position, so it lines up in QGIS.
- `gwadar_<date>_rgb.png`: a true-colour preview to look at.
- `picks.csv`: which scene was picked for each quarter and why.

It needs `rasterio`, `numpy` and `pillow`, which are installed in the project's virtual environment (`D:\GIS_Pakistan\.venv`, see `requirements.txt`). Run it with that Python:

```
D:\GIS_Pakistan\.venv\Scripts\python.exe download_clips.py
```

Files that already exist are skipped, so a rerun only downloads what is missing.

**What a band is.** A camera records red, green and blue. Sentinel-2 records 13 "colours" (bands), each a separate greyscale image of how much light came back in one slice of the spectrum. Some of those bands are invisible to us, such as near-infrared. A colour photo is just three bands shown together.

**Why B02, B03, B04 and B08.** B02 (blue), B03 (green) and B04 (red) together make a true-colour picture. B08 (near-infrared) is the most useful extra band. Healthy plants reflect a lot of near-infrared, and water absorbs almost all of it. That makes new land, reclaimed coastline, dredging and vegetation easy to tell apart, for example with NDVI = (B08 − B04) / (B08 + B04). All four are the sharpest bands (10 m pixels) and share the same pixel grid.

**Pixel values.** Pixels are stored as reflectance × 10000. Earth Search has already removed ESA's +1000 offset (`earthsearch:boa_offset_applied`), so reflectance = value / 10000. A value of 0 means "no data".

**Cloud-Optimized GeoTIFF (COG) and windowed reads.** Each band of a full tile is a ~110 km image of more than 100 MB. A COG stores the image in small tiles, with an index at the start of the file. A *windowed read* asks for only the pixel rectangle covering our box. GDAL (inside rasterio) reads the index and fetches just those bytes over the internet, so each date downloads a few MB instead of half a gigabyte.

**Why one per quarter.** Gwadar changes over months, not days (new berths, roads, land reclamation). Four evenly spaced images a year show that change without hundreds of near-identical files. Picking the clearest scene in each quarter, and the date nearest mid-quarter when two are equally clear, keeps the gaps between images similar.

**Two checks before downloading.** The script reads the small Scene Classification Layer (SCL) over the box first:
1. **Coverage.** A tile at the edge of the satellite's path can be mostly empty, so it reports 0% cloud because there is hardly any picture. Scenes covering less than 99% of the box are skipped in favour of the next best. This happened for 2025-01-28.
2. **Cloud over the port.** The script records the share of the box that SCL marks as cloud or cloud shadow (`port_cloud_pct` in `picks.csv`), because the CSV's cloud % is for the whole tile.

**Previews vs data.** Each PNG is stretched on its own (2nd–98th percentile) so it looks good, which means its colours are not comparable between dates. For change detection, use the GeoTIFF values, which are comparable.
