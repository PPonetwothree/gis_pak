# Diamer-Bhasha and Mohmand dams: construction, autumn 2024 to autumn 2026

**Sources:** free Sentinel-2 L2A imagery, the Copernicus 30 m terrain model, and public reporting (listed at the end). Diamer-Bhasha: 81 autumn passes over tile 43SCV, of which 37 were clear over the works. Mohmand: 86 passes over 42SYC and 42SYD, 37 clear. Only late September to mid-December of each year is used.
**Method:** passes from the same calendar week of two years, matched for haze within groups of pixels lit at the same angle, then compared. A pixel counts as changed only if most pairs agree. The same test on natural ground next to each site measures the false-alarm rate. Details in [README.md](README.md).
**Prepared:** 2026-12-13. Self-learning exercise from open data. Nothing here was checked on the ground or against WAPDA's records.

Confidence words: **High** = clear in several images and hard to explain any other way. **Moderate** = clearly real, but what it *means* is an inference. **Low** = could be light, haze or a measuring artefact. *(guess)* marks an interpretation the pixels alone do not support.

This study tracks **construction activity**: where the ground around each dam changed from one autumn to the next, and where the river ran. It does not assess the dams' design, safety or the progress percentages that WAPDA reports, and it cannot see height.

## Key judgements

1. **Work went on at both dams in both years.** In the works zone around each dam, ground changed at several times the rate seen on natural ground next to it ([03_change_area.png](output/03_change_area.png)). *(High.)*
    - Mohmand: about **70 ha** changed between autumn 2024 and autumn 2025, and **39 ha** between autumn 2025 and autumn 2026. That is 30 and 16 ha per 1,000 ha of the works zone, against 3 and 1 on the natural ground beside it.
    - Diamer-Bhasha: about **38 ha** and **15 ha**, or 20 and 8 per 1,000 ha, against 6 and 2 on natural ground. The steep gorge makes the method noisier here.
2. **The Swat River's own channel across the Mohmand dam site was dry in all three autumns.** Within 500 m of the dam axis there was 0.3 ha of water in autumn 2024 and none in 2025 or 2026; the river shows up again downstream ([04_mohmand_water.png](output/04_mohmand_water.png)). *(High that the channel is dry. Moderate that this is the diversion through tunnels, which WAPDA reported completed in August 2024.)*
3. **At Mohmand, new ground was opened for materials, and the valley floor near the axis was filled in** ([05_mohmand_patches.png](output/05_mohmand_patches.png)).
    - A: a hillside north-east of the dam was cut open in 2025, about 19 ha (34.365 N, 71.559 E). *(High that it was cut.)* *(Guess: a quarry for rockfill.)*
    - B: an existing borrow or quarry area to the west grew, about 14 ha. *(High.)*
    - D: excavated slopes and pit near the axis were covered with fresh, bright fill from 2025 (34.351 N, 71.525 E). *(Moderate.)* *(Guess: cofferdam or main dam fill. WAPDA reported main dam work began in May 2025.)*
    - C: the river bed below the works was reshaped: braided channels in 2024, a broad flat in 2025, wider water in 2026. *(High that it changed.)* *(Guess: outflow from the diversion tunnels and work on the downstream river bed.)*
4. **At Diamer-Bhasha, the largest change is beside the Indus at the published dam axis.** In about 12 ha on the left bank of the bend (patch A, 35.521 N, 73.738 E, [05_diamer-bhasha_patches.png](output/05_diamer-bhasha_patches.png)), a bright arc formed around a darker worked area between autumn 2024 and autumn 2025. By autumn 2026 a long new shadow fell from it towards the river, which means a tall vertical face: a deep cut or a structure. *(High that the ground there changed. Moderate that it was dug deeper.)* *(Guess: excavation for the left abutment and dam foundation, which WAPDA said in February 2026 was substantially complete. The river still flows alongside, so this is not a dried-out river bed.)* A bright spoil slope 2 km east also changed shape and grew (patch B). *(Moderate.)*
5. **At both dams, less ground changed in 2025–26 than in 2024–25** (Mohmand 39 against 70 ha; Diamer-Bhasha 15 against 38 ha). *(Moderate: the drop holds at every threshold tested.)* This does **not** mean work slowed. A dam body rising in place, or concrete placed in a pit already dug, barely changes the view from above. *(Guess: both projects moved from excavation towards building up.)*
6. **The Indus ran through the Diamer-Bhasha works in a continuous channel in all three autumns** ([04_diamer-bhasha_water.png](output/04_diamer-bhasha_water.png)). *(High that water ran through.)* Public reporting describes a diversion tunnel and an 860 m canal around the dam site, with the river partly diverted in December 2023. At 10 m the canal cannot be told apart from the natural course, so whether the river is fully diverted is not judged here. *(Low.)*

Changed ground, hectares in the works zone (3% threshold; range for 2% to 4%):

| | Diamer-Bhasha 2024→25 | Diamer-Bhasha 2025→26 | Mohmand 2024→25 | Mohmand 2025→26 |
|---|---|---|---|---|
| Brighter | 20 (14–32) | 7 (4–12) | 50 (34–74) | 30 (18–49) |
| Darker | 18 (12–29) | 8 (4–13) | 20 (10–47) | 9 (4–21) |
| Changed per 1,000 ha: works zone | 19.9 | 7.6 | 29.7 | 16.4 |
| Changed per 1,000 ha: natural ground nearby | 6.0 | 2.2 | 2.6 | 1.0 |
| Image pairs | 9 | 10 | 9 | 10 |

## Numbers

Every year's change, at all three thresholds, is in [change_diamer-bhasha.csv](output/change_diamer-bhasha.csv) and [change_mohmand.csv](output/change_mohmand.csv), with the dates of each pair. Every pass, and why it was or wasn't used, is in `passes_<site>.csv`.

| | Diamer-Bhasha | Mohmand |
|---|---|---|
| Works zone | 1,916 ha: within 4 km of the axis, below 1,400 m | 2,356 ha: within 3 km, below 720 m |
| Autumn passes / clear over the works | 81 / 37 | 86 / 37 |
| Water in the works zone, autumn 2024 / 2025 / 2026 | 116 / 110 / 112 ha | 37 / 35 / 47 ha |
| Water within 500 m of the axis | 6.4 / 5.9 / 7.2 ha | 0.3 / 0.0 / 0.0 ha |
| Public figures | Completion 2028–2030 (sources differ); main-dam concrete due to start in 2026 | ~57% physical progress by Sep 2026; completion 2026–27 or 2027–28 (sources differ) |

## Limits

- **Height is invisible.** Optical images at 10 m show the ground in plan. A dam rising in place, concrete poured into a pit already dug, or a cofferdam raised a few metres changes little or nothing from above. Changed area measures earthworks, not progress.
- **What a change is comes from looking.** The method says where the ground got brighter or darker. Calling a patch a quarry, a dump or a pit is reading the images (figure 05), and is marked as a guess where the pixels can't settle it.
- **Light still leaks through.** In the Diamer-Bhasha gorge the noise is three times higher than at Mohmand, and natural ground there "changed" at 2–6 per 1,000 ha. Small patches (under a few hectares) may be light, not work.
- **Positions.** The dam axes are Wikipedia's coordinates. The works zone is a circle and a height cap, not a surveyed boundary. Works higher than the cap (quarries, high access roads) are left out; Diamer-Bhasha's colonies and roads further along the Karakoram Highway are outside the box.
- **Autumn only.** One season a year, so the timing of a change is known only to within a year.
- **Not verified** on the ground, in higher-resolution imagery or against WAPDA's progress data.

## Sources

- Diamer-Bhasha: [Wikipedia, Diamer-Bhasha Dam](https://en.wikipedia.org/wiki/Diamer-Bhasha_Dam) (location); [WAPDA, Diamer Basha Dam](https://wapda.gov.pk/diamer-basha-dam/); [Dawn, Indus river diversion at Diamer dam site](https://dawn.com/news/1796803/indus-river-diversion-at-diamer-dam-site-to-be-completed-next-week) (December 2023); [The Nation, 16 February 2026](https://www.nation.com.pk/16-Feb-2026/rcc-works-main-dams-diamer-bhasha-dasu-commence-year) (excavation and concrete works)
- Mohmand: [Wikipedia, Mohmand Dam](https://en.wikipedia.org/wiki/Mohmand_Dam) (location); [WAPDA, Mohmand Dam Hydropower Project](https://wapda.gov.pk/?p=2097); [Business Recorder](https://www.brecorder.com/news/amp/40349836) (diversion in August 2024, main dam start); [Energy Update](https://www.energyupdate.com.pk/mohmand-dam-cost-soars-115-to-rs666-billion/) (about 57% by September 2026)
- Terrain: [Copernicus DEM GLO-30](https://registry.opendata.aws/copernicus-dem/), AWS Open Data
- Imagery: Copernicus Sentinel-2 L2A from the [sentinel-cogs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) AWS Open Data bucket (Element 84)
