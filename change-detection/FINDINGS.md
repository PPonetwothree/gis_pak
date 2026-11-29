# Gwadar port: change assessment, Nov 2024 to Nov 2026

**Source:** 9 Sentinel-2 L2A images (10 m), one per quarter, 2024-11-12 to 2026-11-16. Area 12 x 9 km around the port, old town and Koh-e-Batil headland.
**Method:** automated change detection (water index, change vector analysis), then visual check of every flagged patch. Details in [README.md](README.md).
**Prepared:** 2026-11-29. Self-learning exercise from open data; not verified against other sources.

Confidence words used here: **High** = clear in several images and hard to explain any other way. **Moderate** = clearly real, but what it *is* is an inference. **Low** = could be an artefact of tide, light or haze. Anything marked *(guess)* is an interpretation not backed by the pixels alone.

## Key judgements

1. **The port's footprint did not grow.** No land reclamation and no new breakwater or pier large enough to see at 10 m (about 0.1 ha) happened in the two years. Only 0.5 ha of water turned persistently into land, and nearly all of it is the quay-edge objects in judgement 2. Total water area wobbles between about 81.4 and 82.4 km² from date to date, which is tide, waves and murky water, not new land. *(High)*
2. **Activity at the main quay rose from spring 2026.** From 2026-04-08 onward, red/maroon objects sit along the whole multipurpose quay on all three later dates; before that only a few dark crane-like shapes appear. *(Moderate that something changed; low on what it is.)* *(Guess:* vessels berthed alongside, or containers/equipment staged on the quay edge. 10 m pixels cannot tell a ship from a stack of containers.)*
3. **The port yard behind the quay was re-surfaced or built on between April and September 2026.** A bright white open area (about 1 ha) turned grey with a regular grid pattern, and neighbouring parts of the yard darkened. *(Moderate.)* *(Guess:* new paving, container stacks or low sheds.)*
4. **A thin curved object appeared in the harbour off the west end of the quay in spring 2026.** About 250 to 350 m long, one pixel wide, first seen 2026-04-08 and still there 2026-11-16. It is bright in near-infrared, so it is solid or floating, not a water colour effect. *(Moderate that it exists.)* *(Guess:* a floating dredging discharge pipeline or a silt curtain. Dredging would fit with more ship visits, but nothing here proves it.)*
5. **Small changes elsewhere are minor.** A jetty head at the eastern tip brightened (re-surfaced?) between Nov 2024 and Feb 2025, and ground was cleared on the hillside west of the town between Nov 2025 and Feb 2026. *(Low to moderate.)*

## Site details

See [output/08_key_sites_overview.png](output/08_key_sites_overview.png) for locations and `output/09_site_*.png` for every date of each site.

| Site | Location (lat, lon) | What changed | When (between images) | Confidence |
|---|---|---|---|---|
| A, quay front | 25.1121, 62.3411 | Objects along the quay edge read as "new land" (about 0.4 ha) | 2026-02-20 and 2026-04-08, then persistent | Moderate (change); Low (identity) |
| A, port yard | 25.1081, 62.3405 | White open surface turned grey, gridded; darker patches nearby (about 1.5 ha total) | 2026-04-08 and 2026-09-23 | Moderate |
| B, harbour | 25.1131, 62.3389 | New thin curved linear object in the water | 2026-02-20 and 2026-04-08 | Moderate (exists); Low (identity) |
| C, east-tip jetty | 25.1050, 62.3762 | Jetty head much brighter (reflectance 0.15 to 0.37) | 2024-11-12 and 2025-02-12 | Low to moderate |
| D, west hillside | 25.1079, 62.3097 | Patch of ground cleared/brightened (about 0.1 to 0.3 ha) | 2025-11-19 and 2026-02-20 | Low to moderate |
| E, reclaimed flat east of port | 25.1075, 62.3533 | White salt-like patches come and go; the flat wets and dries | Every quarter | High that it is **natural, not construction** |

## What the automatic method got wrong (and how this was handled)

- **The reclaimed flat (site E) dominates the raw change maps.** Its surface wets, dries and crusts with the seasons, so it shows up as "darker surface" in [03](output/03_change_map_first_vs_last.png) and lights up most quarter steps in [05](output/05_quarter_to_quarter.png). Checked by eye: its shape and edges did not move. Not reported as construction.
- **The shoreline flickers** with tide and waves. Flagged "new water" patches on the West Bay beach (top left of the map) are tide or beach change, not dredging. *(Moderate)*
- **Bright white roofs were read as water** in the first run. Fixed by also requiring water to be dark in near-infrared.
- **Thin objects slip through.** The pipeline-like line at site B was missed by the automatic patch filter (it drops patches under 8 pixels) and was found only by looking at the images.

## Limits

- **10 m pixels.** Anything narrower than about 20 m (a road, a crane, a small building) shows up only as a smudge or not at all. Ships, containers and structures cannot be told apart. Areas below about 0.1 ha were ignored.
- **Quarterly snapshots.** Each image is one moment. A ship at berth on one date says nothing about the days between. "When" in the table means "between these two images".
- **Tide and light.** Images were taken at different tide levels and sun angles. Brightness was normalised between dates, but shoreline pixels stay unreliable.
- **One hazy image.** 2025-09-05 has haze and some cloud. Changes that appear only on that date were discounted.
- **No shortwave infrared.** The clips have blue, green, red and near-infrared only, so no true built-up index (NDBI needs band B11). Bright soil and new concrete look alike.
- **Box size.** The clip covers the port and town, not the new airport, the East Bay expressway's full length or the free zone north of the town, so changes there are not assessed.

## Suggested next steps

1. Look at sites A and B in a higher-resolution source (Google Earth historical imagery, or a free Planet/Maxar sample) to identify the quay objects and the curved line.
2. Download band B11 (20 m) and compute NDBI to separate new concrete from bare ground.
3. Pull every clear image in March to May 2026 (not one per quarter) to date the quay and pipeline changes more tightly.
4. Use Sentinel-1 radar, which sees through haze and picks out ships and metal structures well, to test whether the quay objects are vessels.
