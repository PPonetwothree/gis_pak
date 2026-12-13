# Pakistan infrastructure GEOINT: open-source change assessment

A self-learning GIS project. It uses free Sentinel-2 imagery (10 m) and public reporting to assess how critical infrastructure in Pakistan changed between Nov 2024 and Nov 2026. It started with Gwadar and the Makran coast, and now also covers the Tarbela and Mangla reservoirs the Thar coalfield with its new rail link, and the Diamer-Bhasha and Mohmand dams under construction. The results are written up intelligence-report style: key judgements, confidence levels, guesses marked, limits stated.

The findings are published as a static website (see [Website](#website)).

## The studies

| Folder | Question | Report |
|---|---|---|
| [`scene-finder/`](scene-finder/) | Which Sentinel-2 scenes over Gwadar are clear enough to use? Downloads one small clip per quarter. | [README](scene-finder/README.md) |
| [`change-detection/`](change-detection/) | Did Gwadar port grow or change? | [FINDINGS](change-detection/FINDINGS.md) |
| [`naval-facilities/`](naval-facilities/) | What changed at publicly reported naval sites (Koh-e-Batil / PNS Akram, Jiwani)? | [FINDINGS](naval-facilities/FINDINGS.md) |
| [`military-facilities/`](military-facilities/) | What do open sources support about military facilities, and were warships at the main quay in May 2025? | [FINDINGS](military-facilities/FINDINGS.md) |
| [`reservoirs/`](reservoirs/) | How much water surface did Tarbela and Mangla hold on every clear date (~420 passes, two reservoirs, six tiles)? | [FINDINGS](reservoirs/FINDINGS.md) |
| [`thar-coal/`](thar-coal/) | How fast are the two Thar open-pit coal mines growing, and how much of the coal rail link to Chhor has been built? | [FINDINGS](thar-coal/FINDINGS.md) |
| [`dam-construction/`](dam-construction/) | Where did the ground change around the Diamer-Bhasha and Mohmand dams under construction, and where did the river run? | [FINDINGS](dam-construction/FINDINGS.md) |
| [`infrastructure-assessment/`](infrastructure-assessment/) | Did the port, airports and roads change, how busy is the port (vessel index over ~350 passes), and where are the chokepoints? | [Report](infrastructure-assessment/report/index.html) |

Each folder's README explains every step simply. Its FINDINGS.md is the report. An overview article for the whole project, with figures, is in [`site/articles/two-years-from-orbit.md`](site/articles/two-years-from-orbit.md) and on the site as `article.html`.

## Run it

Python 3.11 or later. From the repository root:

```
python -m venv .venv
.venv\Scripts\activate            # Windows; on Linux/macOS: source .venv/bin/activate
pip install rasterio numpy pillow scipy matplotlib markdown

python scene-finder\find_scenes.py
python scene-finder\download_clips.py
python change-detection\change_detection.py
python naval-facilities\get_jiwani_clips.py
python naval-facilities\site_change.py
python naval-facilities\site_chips.py
python military-facilities\may2025_berth.py
python military-facilities\may2025_quay_zoom.py
python military-facilities\may2025_compare.py
python military-facilities\may2025_alongside.py
```

The reservoir study has its own steps (it downloads about 1 GB); see [`reservoirs/README.md`](reservoirs/README.md). So do the Thar coal and dam-construction studies; see [`thar-coal/README.md`](thar-coal/README.md) and [`dam-construction/README.md`](dam-construction/README.md).

## Adding sites

New studies read their sites from [`config/sites.json`](config/sites.json): Sentinel-2 tiles, a lon/lat box, and for reservoirs a seed point on the lake and a zone below the dam to leave out; for mines a seed point in the pit; for a railway a rough route and the traced centreline; for a dam under construction the axis point and a works zone. The shared code in [`src/pakgeoint/`](src/pakgeoint/) lists scenes straight from the public AWS bucket and reads a box from one or several tiles onto a single grid, so a site that straddles tile edges works like any other. Adding another reservoir means adding an entry to the config, with no code changes. The Gwadar studies predate the config and keep their own settings.

No account or API key is needed. Imagery comes from the public Earth Search STAC catalogue on AWS. The downloaded GeoTIFFs are not committed; the scripts re-create them. The figures and tables in each `output/` folder are committed, so the website builds without downloading anything.

## Website

`site/build.py` turns each study's FINDINGS.md and README.md into a web page, copies its figures, and adds an overview page with a map of every site. The output goes to `_site/`.

```
pip install markdown
python site/build.py
python -m http.server -d _site 8000      # then open http://localhost:8000
```

**Deploying.** `.github/workflows/pages.yml` builds the site and publishes it to GitHub Pages on every push to `main`. It needs a one-time setting: Settings → Pages → Source: **GitHub Actions**. The site will then be at `https://pponetwothree.github.io/gis_pak/`. `_site/` is plain static HTML, so it can also be uploaded to Netlify, Cloudflare Pages or any web host.

## Scaffold for later notebook work

`data/` (with the area-of-interest polygon in `data/aoi/`), `notebooks/`, `reports/`, `src/gwadar/` and `environment.yml` are from the original project scaffold, kept for a planned notebook-based version.

## Ground rules

- Sites come only from public reporting, with citations. Where a source gives no location, the site is not searched for in imagery.
- Judgements stay within what 10 m pixels can show. Each one carries a confidence level (High, Moderate, Low), and interpretations beyond the pixels are marked *(guess)*.
- Nothing has been verified on the ground or in higher-resolution imagery.

## Licence

Code: MIT. Sentinel-2 data: Copernicus open data licence. Contains modified Copernicus Sentinel data 2024–2026.
