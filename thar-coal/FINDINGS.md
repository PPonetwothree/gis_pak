# Thar coalfield: mine growth and the coal rail link, 2024 to 2026

**Sources:** free Sentinel-2 L2A imagery and public reporting (listed at the end). Mines: 43 passes over tile 42RXN in the July–October monsoons of 2024, 2025 and 2026 (red and near-infrared, 10 m). Rail: 42 clear passes from November 2024 to November 2026, one per month for each half of the line (blue, green, red, 10 m; tiles 42RXN, 42RWN, 42RWP and 42RXP).
**Method:** bare ground that stayed bare through each monsoon, for the mines; brightness of the line against the desert beside it, for the rail. Details in [README.md](README.md).
**Prepared:** 2026-12-12. Self-learning exercise from open data. Nothing here was checked on the ground or against company or government records.

Confidence words: **High** = clear in several images and hard to explain any other way. **Moderate** = clearly real, but what it *means* is an inference. **Low** = could be haze, season or a measuring artefact. *(guess)* marks an interpretation the pixels alone do not support.

This study tracks **construction and land use over time**: how much ground the mines have opened up and how much of the rail corridor has been formed. It does not measure coal output, assess the power plants, or judge the line's condition.

## Key judgements

1. **Both open-pit mines grew by about a quarter in two years.** The cumulative footprint (ground bare after any monsoon so far) went from **1,322 to 1,640 ha** at Block II and **1,284 to 1,618 ha** at Block I between the 2024 and 2026 monsoons: about +320 ha (+24%) and +330 ha (+26%). Changing the bare threshold from 40% to 60% of the desert's greenness moves the totals but not the growth: +300 to +330 ha at Block II, +320 to +330 ha at Block I. *(High.)*
2. **Block II grows to the south-west, Block I to the east and north-east.** In [02_mine_footprints.png](output/02_mine_footprints.png) each year's outline sits outside the one before it on those sides. *(High.)* *(Guess: these are the directions the pits are being advanced, with overburden dumped behind; the mine plans were not checked.)*
3. **Part of Block II went green again in 2026.** About 285 ha that was bare after the 2025 monsoon greened in 2026, mostly a strip between the pit and the eastern dumps, so the bare area that year (1,328 ha) was barely above 2024's. *(Low: the 2026 bare area at Block II ranges from 900 to 1,470 ha across the thresholds tested, far more than at any other site or year.)* *(Guess: old dumps backfilled and replanted or naturally revegetating.)*
4. **The rail corridor was formed along its whole traced length by November 2026.** A cleared strip runs **117 km** from the Block II mine area to Chhor, and 116 of the 117 kilometres carry lasting earthworks. The close-ups in [07_rail_chips.png](output/07_rail_chips.png) show untouched dunes in November 2024 and a continuous formation in November 2026. *(High for earthworks. This is not evidence that track is laid; 10 m pixels cannot see rails.)*
5. **Most of the formation was built in 2025, with a second push before the end of 2026.** With the central threshold, about **19 km** had lasting earthworks in November 2024, **78 km** by November 2025 and **116 km** by November 2026, with the largest single jumps around September–October 2025 and September 2026 ([06_rail_progress.png](output/06_rail_progress.png)). *(High that most of the work came after November 2024. Moderate for the month-by-month shape, which depends on the threshold; see the table.)*
6. **Work had started at scattered points before November 2024.** Near km 60, 84 and 96 the November 2024 images already show cleared strips and borrow pits on the line, and near km 100–108 a track already ran along it. *(High that disturbance was there. Moderate that it was rail works rather than older tracks.)*
7. **The imagery is consistent with public reports of a line near completion.** Reporting in July 2026 put the project at about 60% complete, with track work including cutting and filling at 58.8%, and a target of December 2026. The earthworks seen here run further ahead than those figures, which is expected if the percentages count track, bridges and stations as well as earthworks. *(Moderate; the reports do not say what their percentages measure.)*
8. **The 2026 monsoon was weak over the coalfield.** The desert's greenness through July–October fell from 0.36 (2024) and 0.35 (2025) to **0.23** in 2026 ([04_monsoon_greenness.png](output/04_monsoon_greenness.png)). *(High that the desert greened less. Moderate that this means less rain.)* This fits the smaller 2026 fill at Mangla in the [reservoirs study](../reservoirs/FINDINGS.md). *(Guess: the same weak monsoon; one is in the Thar, the other in the Jhelum catchment.)*

Mine footprints after each monsoon (threshold: 50% of the desert's greenness):

| | 2024 | 2025 | 2026 |
|---|---|---|---|
| Block II, bare that year | 1,322 ha | 1,480 ha | 1,328 ha |
| Block II, cumulative | 1,322 ha | 1,509 ha | **1,640 ha** |
| Block I, bare that year | 1,284 ha | 1,412 ha | 1,478 ha |
| Block I, cumulative | 1,284 ha | 1,446 ha | **1,618 ha** |

Rail kilometres with lasting earthworks, by threshold (250 is used above):

| Threshold | Nov 2024 | Jun 2025 | Nov 2025 | Jul 2026 | Nov 2026 |
|---|---|---|---|---|---|
| 150 | 30 | 87 | 106 | 108 | 116 |
| 200 | 24 | 69 | 93 | 99 | 116 |
| **250** | **19** | **46** | **78** | **89** | **116** |
| 300 | 16 | 35 | 62 | 80 | 110 |

## Numbers

Every mine and year is in [mine_footprint.csv](output/mine_footprint.csv), with the number of passes, the desert's greenness, the threshold, and new and greened hectares. Every kilometre of the line and its contrast on every date is in [rail_segments.csv](output/rail_segments.csv). The outlines are in [mine_footprints.geojson](output/mine_footprints.geojson), and the traced centreline is in [`config/sites.json`](../config/sites.json).

| | |
|---|---|
| Monsoon passes (Jul–Oct) | 12 in 2024, 13 in 2025, 18 in 2026 |
| Block II, new bare land | +187 ha (2025), +133 ha (2026) |
| Block I, new bare land | +161 ha (2025), +176 ha (2026) |
| Traced line | 117 km, mine to Chhor; 105 km reported to New Chhor station |
| Line contrast, Nov 2024 (east half, median) | 58 |
| Line contrast, Nov 2026 (median, east / west half) | 533 / 631 |
| Months with no clear rail pass | Jul–Aug 2025, Aug 2026 |

## Limits

- **Which pit is Block I.** Block II's pit matches a published point (Global Energy Monitor). Block I's has no published point here. It is the pit with its own power plant at the eastern edge of the published Block I survey area, so the name is **moderate** confidence. The measurements hold whatever it is called.
- **The footprint is everything bare and joined to the pit:** the pit, overburden dumps, haul roads and coal yards that touch it. Separate stockpiles, the power plants and ash ponds are left out unless they touch it.
- **Earthworks are not a finished railway.** A formation, a haul road for building it, and a finished line all look alike at 10 m. Rails, bridges, stations and signals were not assessed.
- **The trace is not a survey.** It is 117 km against the reported 105 km. Some of the difference is the zig-zags of a path that follows pixels. In the last ~10 km, through Chhor's fields and streets, the trace may follow existing roads rather than the new line (see km 112 and 116 in the close-ups). Positions are good to a few tens of metres in open desert.
- **Construction timing depends on the threshold** (table above) and on clear passes: none in the monsoon months, so work done in July–August shows up in September.
- **Not verified** on the ground, in higher-resolution imagery, or against the operators' or Pakistan Railways' records.

## Sources

- Thar coalfield and its blocks: [Wikipedia, Thar coalfield](https://en.wikipedia.org/wiki/Thar_coalfield); [Sindh Coal Authority, Thar coalfield blocks](https://sca.sindh.gov.pk/thar-coalfield-blocks)
- Block II mine: [Global Energy Monitor, Thar Block II Coal Mine](https://gem.wiki/Thar_Block_II_Coal_Mine); [Wikipedia, Sindh Engro Coal Mining Company](https://en.wikipedia.org/wiki/Sindh_Engro_Coal_Mining_Company); [Wikipedia, Thar Engro Coal Power Project](https://en.wikipedia.org/wiki/Thar_Engro_Coal_Power_Project)
- Rail link progress and length: [ProPakistani, 24 July 2026](https://propakistani.pk/2026/07/24/thar-coal-rail-link-project-nears-completion/); [Express Tribune](https://tribune.com.pk/story/2619940/thar-coal-rail-link-nears-completion); [Sindh Chief Minister's office](https://cm.sindh.gov.pk/news/sindh-energy-secretary-reviews-progress-on-strategic-thar-coal-railway-project)
- Imagery: Copernicus Sentinel-2 L2A from the [sentinel-cogs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) AWS Open Data bucket (Element 84)
