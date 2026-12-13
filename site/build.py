r"""
build.py - turn the three studies into a static website in _site/.

Each study keeps its own FINDINGS.md (the report) and README.md (the
method). This script renders those Markdown files to HTML, copies each
study's figures and tables next to them, and writes an overview page with a
map of every site. Nothing is written by hand twice, so the website always
matches the reports.

Run from the repository root:
    python site/build.py            # needs: pip install markdown
Then open _site/index.html, or serve it:
    python -m http.server -d _site 8000
GitHub Actions runs the same command and publishes _site/ to GitHub Pages
(.github/workflows/pages.yml).
"""
import html
import json
import re
import shutil
import time
from pathlib import Path

import markdown

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site"
OUT = ROOT / "_site"
BUILD_STAMP = str(int(time.time()))   # added to CSS/JS links so browsers fetch fresh copies after a rebuild

# ---------------------------------------------------------------------------
# The studies, in reading order. "gallery" lists the figures shown as
# pictures on the page (file name in the study's output/ folder, caption).
# ---------------------------------------------------------------------------
STUDIES = [
    dict(
        slug="port", folder="change-detection",
        title="Gwadar port",
        kicker="Study 1 · Port infrastructure",
        summary="Did the port grow between Nov 2024 and Nov 2026? Nine quarterly "
                "Sentinel-2 images, water and change-vector analysis.",
        gallery=[
            ("02_truecolour_first_vs_last.png", "True colour, first and last date, same stretch."),
            ("03_change_map_first_vs_last.png", "Persistent change, colour-coded by type, with patch numbers."),
            ("08_key_sites_overview.png", "Where sites A to E are."),
            ("09_site_A.png", "Site A, quay front and yard, on every date."),
            ("09_site_B.png", "Site B, thin curved object in the harbour, on every date."),
            ("05_quarter_to_quarter.png", "Change magnitude between each pair of consecutive images."),
            ("06_quarter_change_area.png", "Hectares above the change threshold per quarter step."),
        ],
    ),
    dict(
        slug="naval", folder="naval-facilities",
        title="Naval and coast guard sites",
        kicker="Study 2 · Naval facilities",
        summary="Openly visible change at the Koh-e-Batil headland (published "
                "location of PNS Akram) and at Jiwani, from public reporting and 10 m imagery.",
        gallery=[
            ("akram_02_change_map.png", "Koh-e-Batil: first date, last date and persistent change."),
            ("akram_04_chip_K1.png", "K1, the north jetty: resurfaced or widened in two stages."),
            ("akram_04_chip_K2.png", "K2, building west of the published point."),
            ("akram_04_chip_K3.png", "K3, around the published PNS Akram point: no large change."),
            ("akram_03_water_objects.png", "Bright objects on open water around the headland per date."),
            ("jiwani_02_change_map.png", "Jiwani: first date, last date and persistent change."),
            ("jiwani_04_chip_J1.png", "J1, south-west of the town: ground cleared, new tracks (2025)."),
            ("jiwani_04_chip_J4.png", "J4, Gwatar Bay shore: levelled pad from Feb 2026."),
            ("jiwani_04_chip_J3.png", "J3, inland: vegetation in a dry stream bed fading (natural)."),
            ("jiwani_04_chip_J5.png", "J5, town beach: small boats with wakes."),
        ],
    ),
    dict(
        slug="military", folder="military-facilities",
        title="Military facilities",
        kicker="Study 3 · Military facilities",
        summary="What open sources support, and a test of the reported warship "
                "concentration at Gwadar's main quay in May 2025.",
        gallery=[
            ("may2025_quay_compare.png", "The quay face on 28 Apr, 5 May, 13 May and 2 Jun 2025, enlarged."),
            ("may2025_quay_zoom.png", "The quay face on every clear date, Apr to Jun 2025."),
            ("may2025_berth_all_dates.png", "Wider view on every date, with cloud cover over the box."),
        ],
    ),
    dict(
        slug="reservoirs", folder="reservoirs",
        title="Tarbela and Mangla reservoirs",
        kicker="Study 4 · Water infrastructure",
        summary="How much water surface the two largest reservoirs held on every clear "
                "date, Nov 2024 to Nov 2026, from ~420 Sentinel-2 passes.",
        gallery=[
            ("01_water_area.png", "Water surface on every clear date. Grey bands: June to September."),
            ("02_monthly_compare.png", "Monthly median water surface, 2025 against 2026."),
            ("04_mangla_low_high.png", "Mangla on its lowest (Mar 2025) and highest (Oct 2025) clear date, with the measured waterline."),
            ("04_tarbela_low_high.png", "Tarbela on its lowest (Apr 2025) and a near-highest clear date. Sediment flats exposed upstream in April."),
            ("03_mangla_frequency.png", "Mangla: how often each pixel was water. The drawdown zone is large."),
            ("03_tarbela_frequency.png", "Tarbela: how often each pixel was water."),
        ],
    ),
    dict(
        slug="thar", folder="thar-coal",
        title="Thar coalfield and rail link",
        kicker="Study 5 · Energy infrastructure",
        summary="How fast the two open-pit lignite mines grew through three monsoons, "
                "and when earthworks appeared along each kilometre of the new coal railway.",
        gallery=[
            ("01_overview.png", "The coalfield in November 2026: both mines and the traced rail line to Chhor."),
            ("02_mine_footprints.png", "Each mine in Nov 2024 and Nov 2026, with the bare outline after each monsoon."),
            ("03_mine_area.png", "Bare area each year and cumulative footprint: about +25% at both mines."),
            ("07_rail_chips.png", "Close-ups along the line: untouched dunes in Nov 2024, a continuous formation in Nov 2026."),
            ("06_rail_progress.png", "Kilometres of line with lasting earthworks, month by month."),
            ("05_rail_map.png", "The traced line, coloured by when earthworks first appeared."),
            ("04_monsoon_greenness.png", "Greenness through each monsoon: the mines stay bare, and 2026 was dry."),
        ],
    ),
    dict(
        slug="dams", folder="dam-construction",
        title="Diamer-Bhasha and Mohmand dams",
        kicker="Study 6 · Dams under construction",
        summary="Where the ground changed around two dams under construction, autumn 2024 to "
                "autumn 2026, with shadows in steep valleys corrected using a terrain model.",
        gallery=[
            ("05_mohmand_patches.png", "Mohmand: the largest changed patches, the same autumn week in 2024, 2025 and 2026."),
            ("02_mohmand_change.png", "Mohmand: ground that got brighter (red) or darker (blue) each year."),
            ("04_mohmand_water.png", "Mohmand: the Swat's own channel across the dam site is dry every autumn."),
            ("05_diamer-bhasha_patches.png", "Diamer-Bhasha: the largest changed patches. A is beside the Indus at the dam axis."),
            ("02_diamer-bhasha_change.png", "Diamer-Bhasha: ground that changed each year."),
            ("03_change_area.png", "Hectares changed per year at both dams, with the threshold range."),
            ("01_diamer-bhasha_autumns.png", "Diamer-Bhasha: the same autumn week in three years."),
        ],
    ),
]

# Long-form articles (site/articles/*.md). Images point at figures/<study slug>/...,
# which the studies publish; links to other pages use their .html names.
ARTICLES = [
    dict(slug="article", file="two-years-from-orbit.md", nav="Article",
         kicker="Article · the whole project",
         summary="Six studies, two years, free 10 m imagery: what it could say about a port, "
                 "reservoirs, a coalfield, a railway and two dams, and what it couldn't."),
]

# ---------------------------------------------------------------------------
# Map content: study boxes and sites (lat, lon from each FINDINGS.md).
# ---------------------------------------------------------------------------
BOXES = [
    ("Gwadar clips (studies 1 and 2)", [62.28, 25.08, 62.40, 25.16], "port"),
    ("Jiwani clips (study 2)", [61.68, 25.00, 61.86, 25.11], "naval"),
    ("May 2025 quay series (study 3)", [62.325, 25.100, 62.355, 25.122], "military"),
    ("Tarbela reservoir (study 4)", [72.66, 34.00, 73.02, 34.52], "reservoir"),
    ("Mangla reservoir (study 4)", [73.48, 33.04, 73.92, 33.46], "reservoir"),
    ("Thar Block II mine (study 5)", [70.34, 24.72, 70.45, 24.84], "energy"),
    ("Thar Block I mine (study 5)", [70.25, 24.62, 70.37, 24.73], "energy"),
    ("Diamer-Bhasha works (study 6)", [73.66, 35.47, 73.82, 35.57], "damworks"),
    ("Mohmand works (study 6)", [71.48, 34.31, 71.59, 34.40], "damworks"),
]
LINES = [
    # label, site id in config/sites.json whose centreline to draw, study
    ("Thar coal rail link, traced (study 5)", "thar-rail-link", "energy"),
]
SITES = [
    # study, label, lat, lon, note
    ("port", "A · quay front", 25.1121, 62.3411, "Objects along the quay edge from Apr 2026. Moderate (change), Low (identity)."),
    ("port", "A · port yard", 25.1081, 62.3405, "White open surface turned grey and gridded, Apr to Sep 2026. Moderate."),
    ("port", "B · harbour", 25.1131, 62.3389, "Thin curved object in the water from Apr 2026. Moderate (exists)."),
    ("port", "C · east-tip jetty", 25.1050, 62.3762, "Jetty head brightened, Nov 2024 to Feb 2025. Low to moderate."),
    ("port", "D · west hillside", 25.1079, 62.3097, "Ground cleared, Nov 2025 to Feb 2026. Low to moderate."),
    ("port", "E · reclaimed flat", 25.1075, 62.3533, "Seasonal wetting and drying, natural. High."),
    ("naval", "K1 · Koh-e-Batil north jetty", 25.1050, 62.3763, "Resurfaced or widened in two stages. Moderate."),
    ("naval", "K2 · building", 25.1002, 62.3691, "Part of a white roof darkened. Low."),
    ("naval", "K3 · PNS Akram (published point)", 25.1009, 62.3729, "Wikipedia coordinates. No large change. Moderate."),
    ("naval", "J1 · Jiwani south-west", 25.0450, 61.7512, "Ground cleared, new tracks, 2025. Moderate."),
    ("naval", "J4 · Gwatar Bay shore", 25.0890, 61.7700, "Levelled pad from Feb 2026. Moderate."),
    ("naval", "J2 · inland stream bed", 25.0980, 61.8470, "Vegetation fading, natural. High."),
    ("naval", "J3 · inland stream bed", 25.0590, 61.8020, "Vegetation fading, natural. High."),
    ("naval", "J5 · town beach", 25.0520, 61.7420, "Small boats on several dates."),
    ("military", "Main quay, May 2025", 25.1118, 62.3420, "3 to 4 ship-length objects on 13 May 2025. Moderate."),
    ("reservoir", "Tarbela Dam", 34.090, 72.698, "Water surface 104 km² (Apr 2025) to 230 km² (Sep 2025). 167 km² on 25 Nov 2026, against 197 km² a year earlier. High."),
    ("reservoir", "Mangla Dam", 33.142, 73.640, "Water surface 45 km² (Mar 2025) to 308 km² (Oct 2025). 201 km² on 25 Nov 2026, against 282 km² a year earlier. High."),
    ("energy", "Thar Block II mine", 24.7756, 70.3982, "Cumulative footprint 1,322 ha (2024) to 1,640 ha (2026), +24%. Growing south-west. High."),
    ("energy", "Thar Block I mine (identification moderate)", 24.670, 70.315, "Cumulative footprint 1,284 ha (2024) to 1,618 ha (2026), +26%. Growing east and north-east. High."),
    ("energy", "Rail link, Chhor end", 25.535, 69.800, "117 km traced from the mines. Earthworks on 19 km in Nov 2024, 116 km by Nov 2026. Rails not visible at 10 m."),
    ("damworks", "Diamer-Bhasha Dam (under construction)", 35.5195, 73.7392, "About 38 ha of ground changed in 2024-25 and 15 ha in 2025-26 around the works; largest change beside the Indus at the dam axis. Height not visible at 10 m. High that work went on."),
    ("damworks", "Mohmand Dam (under construction)", 34.3532, 71.5330, "About 70 ha changed in 2024-25 and 39 ha in 2025-26: a new hillside cut, a growing borrow area, fill near the axis. The Swat's channel across the site is dry. High."),
]

BOTTOM_LINE = """
<ul class="judgements">
  <li><b>No large new construction</b> at the port, the Koh-e-Batil headland or Jiwani between Nov 2024 and Nov 2026. Nothing on the scale of a new pier, breakwater or reclaimed land appeared. <span class="conf high">High</span></li>
  <li><b>Activity at Gwadar's main quay rose from spring 2026.</b> Ship- or container-sized objects line the quay from April 2026, and the yard behind it was resurfaced. <span class="conf mod">Moderate</span></li>
  <li><b>Ship-sized objects crowded the main quay on 13 May 2025</b>, three days after public reports of warships sheltering there. They are consistent with that report, but 10 m pixels cannot say what the ships were. <span class="conf mod">Moderate</span></li>
  <li><b>Small works at naval sites:</b> the jetty on the north side of Koh-e-Batil was resurfaced or widened in two stages. At Jiwani, two areas of ground were cleared, but no source links them to the navy. <span class="conf mod">Moderate</span></li>
  <li><b>Army facilities at Gwadar are named in public sources but not located</b>, so they were deliberately not searched for in imagery.</li>
  <li><b>Tarbela and Mangla were far lower in spring 2025 than in spring 2026.</b> Mangla shrank to 45 km² of water surface in March 2025, a seventh of its October peak. <span class="conf high">High</span></li>
  <li><b>Both reservoirs began winter 2026–27 with less water surface than a year earlier</b> (25 Nov: Tarbela 167 against 197 km², Mangla 201 against 282 km²). Area is not volume, so what this means for storage is an inference. <span class="conf mod">Moderate</span></li>
  <li><b>Both Thar open-pit coal mines grew by about a quarter in two years</b>, each by roughly 320–330 ha of newly opened ground between the 2024 and 2026 monsoons. <span class="conf high">High</span></li>
  <li><b>The Thar coal rail link's earthworks now run its whole traced length</b> (116 of 117 km by Nov 2026, against about 19 km in Nov 2024). Whether track is laid cannot be seen at 10 m. <span class="conf high">High</span></li>
  <li><b>Work went on at both Diamer-Bhasha and Mohmand dams in 2025 and 2026.</b> Ground around the works changed at 3 (Bhasha) to 16 times the rate of the natural ground nearby, and the Swat's own channel across the Mohmand site stayed dry. Less ground changed in the second year at both, which may mean building up rather than digging. <span class="conf high">High</span></li>
</ul>
"""


# ---------------------------------------------------------------------------
# Page template
# ---------------------------------------------------------------------------
def page(title, body, active="", extra_head=""):
    nav = "".join(
        f'<a href="{s["slug"]}.html"{" aria-current=page" if s["slug"] == active else ""}>{html.escape(s["title"])}</a>'
        for s in STUDIES)
    nav = "".join(
        f'<a href="{a["slug"]}.html"{" aria-current=page" if a["slug"] == active else ""}>{html.escape(a["nav"])}</a>'
        for a in ARTICLES) + nav
    STAMP = BUILD_STAMP
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="Open-source satellite change assessment of critical infrastructure in Pakistan (Gwadar, Tarbela, Mangla, Thar, Diamer-Bhasha, Mohmand), Nov 2024 to Nov 2026, from free Sentinel-2 imagery.">
<link rel="stylesheet" href="static/style.css?v={STAMP}">
{extra_head}
</head>
<body>
<header class="top">
  <a class="brand" href="index.html">Pakistan infrastructure GEOINT</a>
  <nav>{nav}<a href="index.html#method"{" aria-current=page" if active == "method" else ""}>Method</a></nav>
</header>
<main>
{body}
</main>
<footer>
  <p>Self-learning project from open data. Not verified on the ground or in higher-resolution imagery.
  Contains modified Copernicus Sentinel data 2024–2026. Code MIT.
  <a href="https://github.com/PPonetwothree/gis_pak">Source on GitHub</a>.</p>
</footer>
</body>
</html>
"""


def render_md(text, study):
    """Markdown -> HTML, with links into the study folder rewritten."""
    # figures and tables live in figures/<slug>/ on the site
    text = re.sub(r"\]\(output/", f"](figures/{study['slug']}/", text)
    # README.md is rendered on the same page, under #method
    text = re.sub(r"\[[^\]]*\]\(README\.md\)", "[How it was done](#method)", text)
    text = text.replace("](FINDINGS.md)", "](#findings)")
    # links out of the study folder: another study's report -> its page, anything else -> GitHub
    for s in STUDIES:
        text = text.replace(f"](../{s['folder']}/FINDINGS.md)", f"]({s['slug']}.html)")
    text = re.sub(r"\]\(\.\./([^)]+)\)", r"](https://github.com/PPonetwothree/gis_pak/blob/main/\1)", text)
    out =markdown.markdown(text, extensions=["tables", "sane_lists", "fenced_code"])
    # confidence words -> small coloured tags (only inside parentheses/italics)
    out = re.sub(r"\((High|Moderate|Low)\)", lambda m: f'<span class="conf {m.group(1)[:4].lower()}">{m.group(1)}</span>', out)
    out = out.replace('class="conf mode"', 'class="conf mod"')
    # wrap tables so they scroll sideways on phones instead of the page
    out = out.replace("<table>", '<div class="tablewrap"><table>').replace("</table>", "</table></div>")
    return out


def strip_h1(text):
    """Drop the first '# ...' heading; the page shows its own title."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        if ln.startswith("# "):
            return lines[i][2:].strip(), "\n".join(lines[i + 1:])
    return "", text


def build_study(s):
    folder = ROOT / s["folder"]
    figs = OUT / "figures" / s["slug"]
    figs.mkdir(parents=True, exist_ok=True)
    for f in (folder / "output").glob("*"):
        if f.suffix.lower() in (".png", ".csv"):
            shutil.copy2(f, figs / f.name)

    report_title, findings = strip_h1((folder / "FINDINGS.md").read_text(encoding="utf-8"))
    _, method = strip_h1((folder / "README.md").read_text(encoding="utf-8"))

    gallery = "".join(
        f'<figure><a href="figures/{s["slug"]}/{fn}"><img loading="lazy" src="figures/{s["slug"]}/{fn}" alt="{html.escape(cap)}"></a>'
        f'<figcaption>{html.escape(cap)}</figcaption></figure>'
        for fn, cap in s["gallery"] if (folder / "output" / fn).exists())
    tables = "".join(
        f'<li><a href="figures/{s["slug"]}/{f.name}">{f.name}</a></li>'
        for f in sorted((folder / "output").glob("*.csv")))

    body = f"""
<article class="report">
  <p class="kicker">{html.escape(s['kicker'])}</p>
  <h1>{html.escape(report_title)}</h1>
  <section id="findings">{render_md(findings, s)}</section>
  <section id="figures">
    <h2>Figures</h2>
    <p class="muted">Click a figure for full size. All dates in each figure share one colour stretch, so colours can be compared between dates.</p>
    <div class="gallery">{gallery}</div>
    {"<h3>Tables</h3><ul>" + tables + "</ul>" if tables else ""}
  </section>
  <section id="method">
    <h2>How it was done</h2>
    {render_md(method, s)}
    <p class="muted">Code: <a href="https://github.com/PPonetwothree/gis_pak/tree/main/{s['folder']}">{s['folder']}/</a> on GitHub.</p>
  </section>
</article>"""
    (OUT / f"{s['slug']}.html").write_text(page(f"{s['title']} · Pakistan infrastructure GEOINT", body, s["slug"]), encoding="utf-8")


def build_article(a):
    """Markdown article -> page. A paragraph holding only an image becomes a figure
    whose caption is the image's alt text."""
    title, text = strip_h1((SRC / "articles" / a["file"]).read_text(encoding="utf-8"))
    for img in re.findall(r"\]\((figures/[^)]+)\)", text):
        if not (OUT / img).exists():
            raise SystemExit(f"{a['file']}: image {img} is not published by any study")
    out = markdown.markdown(text, extensions=["tables", "sane_lists"])
    out = re.sub(r'<p><img alt="([^"]*)" src="([^"]+)" ?/?></p>',
                 lambda m: f'<figure><a href="{m.group(2)}"><img loading="lazy" src="{m.group(2)}" alt="{m.group(1)}"></a>'
                           f'<figcaption>{m.group(1)}</figcaption></figure>', out)
    out = re.sub(r"\((High|Moderate|Low)\)", lambda m: f'<span class="conf {m.group(1)[:4].lower()}">{m.group(1)}</span>', out)
    out = out.replace('class="conf mode"', 'class="conf mod"')
    body = f"""
<article class="article report">
  <p class="kicker">{html.escape(a["kicker"])}</p>
  <h1>{html.escape(title)}</h1>
  {out}
</article>"""
    (OUT / f"{a['slug']}.html").write_text(page(title, body, a["slug"]), encoding="utf-8")


def build_index():
    cards = "".join(f"""
<a class="card" href="{s['slug']}.html">
  <span class="kicker">{html.escape(s['kicker'])}</span>
  <strong>{html.escape(s['title'])}</strong>
  <span>{html.escape(s['summary'])}</span>
</a>""" for s in STUDIES)

    geo = {"type": "FeatureCollection", "features": []}
    for name, (w, so, e, n), study in BOXES:
        geo["features"].append({"type": "Feature", "properties": {"name": name, "study": study, "kind": "box"},
                                "geometry": {"type": "Polygon", "coordinates": [[[w, so], [e, so], [e, n], [w, n], [w, so]]]}})
    for study, label, lat, lon, note in SITES:
        geo["features"].append({"type": "Feature", "properties": {"name": label, "study": study, "note": note, "kind": "site"},
                                "geometry": {"type": "Point", "coordinates": [lon, lat]}})
    cfg = {x["id"]: x for x in json.loads((ROOT / "config" / "sites.json").read_text(encoding="utf-8"))["sites"]}
    for name, site_id, study in LINES:
        geo["features"].append({"type": "Feature", "properties": {"name": name, "study": study, "kind": "line"},
                                "geometry": {"type": "LineString", "coordinates": cfg[site_id]["centreline"]}})
    (OUT / "sites.geojson").write_text(json.dumps(geo, indent=1), encoding="utf-8")

    VERSION = BUILD_STAMP
    leaflet = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">'
               '<script defer src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js"></script>'
               f'<script defer src="static/map.js?v={VERSION}"></script>')
    body = f"""
<section class="hero">
  <p class="kicker">Open-source change assessment · Nov 2024 to Nov 2026</p>
  <h1>Critical infrastructure in Pakistan</h1>
  <p class="lede">A self-learning GEOINT project: what free 10 m Sentinel-2 imagery and public reporting can honestly say about the port, naval sites and military activity on the Makran coast, about the water stored behind the Tarbela and Mangla dams, about the Thar coal mines and their new railway, and about two big dams under construction. Every judgement carries a confidence level, and guesses are marked.</p>
</section>

{"".join(f'''
<a class="card feature" href="{a['slug']}.html">
  <span class="kicker">{html.escape(a['kicker'])}</span>
  <strong>{html.escape(strip_h1((SRC / "articles" / a["file"]).read_text(encoding="utf-8"))[0])}</strong>
  <span>{html.escape(a['summary'])}</span>
</a>''' for a in ARTICLES)}

<section id="bottom-line">
  <h2>Bottom line</h2>
  {BOTTOM_LINE}
</section>

<section id="map-section">
  <h2>Where</h2>
  <div id="map" role="region" aria-label="Map of study areas and sites"></div>
  <p class="muted">Boxes are the image clips; dots are the sites discussed in the reports. Click a dot for its finding. Basemap: OpenStreetMap or Esri World Imagery (higher resolution than the 10 m data used here).</p>
</section>

<section id="studies">
  <h2>The studies</h2>
  <div class="cards">{cards}</div>
</section>

<section id="method">
  <h2>Method in brief</h2>
  <ol class="steps">
    <li><b>Sources first.</b> Sites come only from public reporting, with citations. Where a source gives no location, the site is not searched for.</li>
    <li><b>Free imagery.</b> Sentinel-2 Level-2A surface reflectance (10 m blue, green, red, near-infrared) from the Earth Search STAC catalogue. Only the small box around each site is downloaded, using windowed reads of cloud-optimised GeoTIFFs.</li>
    <li><b>Comparable dates.</b> One clear image per quarter (a denser series for May 2025). Cloud over each box is checked with the scene classification layer.</li>
    <li><b>Change detection.</b> A water index (NDWI) separates land and sea. Change vector analysis measures how far each pixel's four-band colour moved, and a robust threshold plus a persistence check keep only lasting change.</li>
    <li><b>Human check.</b> Every flagged patch is looked at on every date with a fixed colour stretch before it is reported.</li>
  </ol>
  <h3>Confidence</h3>
  <p><span class="conf high">High</span> clear in several images and hard to explain any other way. <span class="conf mod">Moderate</span> clearly real, but what it <em>is</em> is an inference. <span class="conf low">Low</span> could be tide, light or haze.</p>
  <h3>Limits that apply everywhere</h3>
  <p>10 m pixels cannot tell a ship from a barge, or a building from a container stack. Each image is one moment. The Gwadar studies use no shortwave infrared, so there new concrete and bright soil look alike (the reservoir study does use it, to map water). Nothing was checked on the ground.</p>
</section>"""
    (OUT / "index.html").write_text(page("Pakistan infrastructure GEOINT · open-source change assessment", body, "", leaflet), encoding="utf-8")


def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    shutil.copytree(SRC / "static", OUT / "static")
    for s in STUDIES:
        build_study(s)
    for a in ARTICLES:
        build_article(a)
    build_index()
    (OUT / ".nojekyll").write_text("")   # serve files as-is on GitHub Pages
    n = sum(1 for _ in OUT.rglob("*") if _.is_file())
    print(f"Built {n} files into {OUT}")


if __name__ == "__main__":
    main()
