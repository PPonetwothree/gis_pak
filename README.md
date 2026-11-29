# Gwadar Port Infrastructure Assessment

A self-learning GIS project that uses free Sentinel-2 imagery to assess how critical infrastructure at Gwadar port, Pakistan, has changed over roughly the past two years (late 2024 to late 2026).

## Goals

1. Learn an end-to-end remote sensing workflow with open data and open-source Python tools.
2. Map the port's key infrastructure: berths and quays, breakwaters, container and storage yards, roads, the airport area and nearby industrial zones.
3. Detect and measure change over time, such as new construction, land reclamation, shoreline change and vegetation loss, using spectral indices (NDVI, NDWI, NDBI) and image differencing.
4. Write up findings as short reports with maps and figures.

## Data

- **Sentinel-2 L2A** surface reflectance (10 m), from the Copernicus Data Space Ecosystem or Microsoft Planetary Computer via STAC.
- **Area of interest** polygon in `data/aoi/` (GeoJSON).
- Optional context: OpenStreetMap features, Copernicus DEM.

Raw imagery is large and is not committed to git. See `.gitignore`.

## Folder structure

```
data/
  aoi/         Area-of-interest boundaries (committed)
  raw/         Downloaded scenes (not committed)
  interim/     Clipped, cloud-masked intermediates (not committed)
  processed/   Final rasters and vectors for analysis (not committed)
notebooks/     Numbered Jupyter notebooks, one step each
reports/       Write-ups; reports/figures/ for exported maps and charts
src/gwadar/    Reusable Python helpers used by the notebooks
```

## Getting started

```bash
conda env create -f environment.yml
conda activate gwadar-gis
jupyter lab
```

## Suggested notebook sequence

1. `01_define_aoi.ipynb`: draw and save the port AOI
2. `02_search_and_download.ipynb`: query Sentinel-2 scenes with low cloud cover
3. `03_preprocess.ipynb`: clip, cloud-mask and build seasonal composites
4. `04_indices.ipynb`: compute NDVI, NDWI and NDBI
5. `05_change_detection.ipynb`: compare composites across dates
6. `06_infrastructure_mapping.ipynb`: digitise and classify features

## Licence

Code: MIT. Sentinel-2 data: Copernicus open data licence (attribute "Contains modified Copernicus Sentinel data [year]").
