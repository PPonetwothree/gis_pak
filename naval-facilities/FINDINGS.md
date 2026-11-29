# Naval and coast guard sites around Gwadar: openly visible change, Nov 2024 to Nov 2026

**Sources:** public reporting (listed at the end) and free Sentinel-2 L2A imagery at 10 m. Gwadar: 9 quarterly images, tile 41RMH (the clips from `../scene-finder`). Jiwani: 8 quarterly images, tile 41RLH (new clips, `imagery/`).
**Method:** the same change detection as the port study (water index, change vector analysis, persistence check), then a visual check of every flagged patch on all dates. Details in [README.md](README.md).
**Prepared:** 2026-11-29. Self-learning exercise from open data. Nothing here was checked on the ground or in higher-resolution imagery.

Confidence words: **High** = clear in several images and hard to explain any other way. **Moderate** = clearly real, but what it *is* is an inference. **Low** = could be tide, light or haze. *(guess)* marks an interpretation the pixels alone do not support.

## Key judgements

1. **No large new naval construction is visible at either site.** At 10 m nothing on the scale of a new pier, breakwater, basin, hangar or reclaimed land (roughly 0.1 ha or more) appeared at the Koh-e-Batil headland (published location of PNS Akram) or along the Jiwani coast between Nov 2024 and Nov 2026. *(High for "nothing large"; small works would not show.)*
2. **The small jetty on the north side of Koh-e-Batil was resurfaced or widened in stages.** Its head turned from tan to bright white between 2024-11-12 and 2025-02-12, and the white area grew again between 2026-04-08 and 2026-09-23. This is about 500 m north-east of the published PNS Akram point. *(Moderate that it changed.)* *(Guess:* new concrete deck or an extended platform. Who uses the jetty is not stated in the sources found.)*
3. **No large vessel was seen at the Koh-e-Batil jetty on any of the 9 dates.** Open water around the headland held 0 to 2 bright objects per date (10 on the hazy 2025-09-05 image, discounted). *(Moderate.)* Nine snapshots say nothing about the days in between.
4. **Around the published PNS Akram point itself, change is minor.** A white-roofed building ~400 m west lost part of its white area between Nov 2024 and Feb 2025, and a small green-roofed (or green) object of 1 to 2 pixels appears on the east edge from Feb 2025. *(Low.)*
5. **Jiwani: two areas of ground clearing, neither linked to the navy by any source.** (a) In the south-west of the town (25.045 N, 61.751 E) a dark patch was cleared and new straight tracks were laid between Apr and Nov 2025, about 2.7 ha. (b) On the Gwatar Bay shore north of the town (25.089 N, 61.770 E) dark ground was cleared through 2025 and a levelled, straight-edged pad appeared from Feb 2026 and grew by Sep 2026. *(Moderate that ground was cleared; purpose unknown.)*
6. **Jiwani's naval base could not be located from public sources,** so it is not pointed to here. Sources say only that the town "hosts a small naval base". The assessment covers the whole Jiwani headland instead.

## Site details

Locations: [akram_02_change_map.png](output/akram_02_change_map.png), [jiwani_02_change_map.png](output/jiwani_02_change_map.png). Each row has an every-date strip in `output/*_04_chip_*.png`.

| Ref | Location (lat, lon) | What changed | When (between images) | Confidence |
|---|---|---|---|---|
| K1, Koh-e-Batil north jetty | 25.1050, 62.3763 | Jetty head brightened to white; white area larger again later | 2024-11-12 and 2025-02-12; again 2026-04-08 and 2026-09-23 | Moderate |
| K2, building W of published point | 25.1002, 62.3691 | Part of a white roof/surface darkened (~0.2 ha) | 2024-11-12 and 2025-02-12 | Low |
| K3, published PNS Akram point | 25.1009, 62.3729 | Nothing larger than 1 to 2 pixels | n/a | Moderate (no large change) |
| J1, Jiwani town south-west | 25.0450, 61.7512 | Dark patch cleared, new straight tracks (~2.7 ha) | 2025-04-06 and 2025-11-12 | Moderate |
| J4, Gwatar Bay shore N of town | 25.0890, 61.7700 | Dark ground cleared; levelled straight-edged pad | Through 2025; pad from 2026-02-20, larger by 2026-09-23 | Moderate |
| J2, J3, inland Jiwani | 25.098, 61.847 and 25.059, 61.802 | Dark vegetation in dry stream beds faded | 2025 | High that it is **natural** (drying vegetation), not construction |
| J5, town beach and anchorage | 25.052, 61.742 | Small boats with wakes on several dates | Every date | High that boats are present; counts not reliable |

## Sites from public reporting that were not imaged

- **PNS Ahsan.** One Wikipedia list places it at Gwadar, but its own article and other sources place it near Ormara. Left out until a clear source fixes its location.
- **Pakistan Maritime Security Agency (PMSA).** Reports describe PMSA patrol boats delivered to Gwadar, but no source found gives a fixed PMSA base there.
- **Pakistan Coast Guards posts at Jiwani.** Reported only through news of attacks on checkposts (for example in the Panwan area, March 2026). They are small, their exact positions are not published, and they are below what 10 m imagery can show, so they were not assessed.

## Limits

- **10 m pixels.** A patrol boat, a small building or a fence is one pixel or less. Ships cannot be told from barges, pontoons or foam. Only areas above ~0.1 ha were assessed.
- **Published coordinates are approximate.** Wikipedia's point for PNS Akram is a single point, not a boundary; it is used only to centre the study box.
- **Snapshots.** One image per quarter (Jiwani has none for 2025-Q3: no clear scene). Vessel presence is for that moment only.
- **The water-object count is a rough proxy.** It counts bright 2 to 60 pixel objects on open water. On rough or glinting days (Jiwani 2026-09-23: 325 objects) it counts waves. It is useful only around Koh-e-Batil, where the sea was calm on most dates.
- **No shortwave infrared, tide and haze** as in the port study: no NDBI, shoreline pixels unreliable, 2025-09-05 (Gwadar) hazy and discounted.

## Sources

- PNS Akram, coordinates and role: [Wikipedia, PNS Akram](https://en.wikipedia.org/wiki/PNS_Akram); [Wikipedia, Pakistan Navy Western Command](https://en.wikipedia.org/wiki/Pakistan_Navy_Western_Command)
- Navy surveillance stations at Gwadar and Jiwani, Task Force-88, Navy responsibility for the peninsula and Koh-i-Batil: [Dawn, 15 March 2017, "Naval network providing security to Gwadar port"](https://www.dawn.com/news/1320631); [The News, "PN Task Force-88's task of defending Gwadar"](https://thenews.com.pk/print/731485)
- Jiwani "small naval base", town coordinates: [Wikipedia, Jiwani](https://en.wikipedia.org/wiki/Jiwani); airport: [Wikipedia, Jiwani Airport](https://en.wikipedia.org/wiki/Jiwani_Airport)
- PNS Ahsan location conflict: [List of Pakistan Navy bases](https://en.wikipedia.org/wiki/List_of_Pakistan_Navy_bases) vs [Wikipedia, PNS Ahsan](https://en.wikipedia.org/wiki/PNS_Ahsan)
- PMSA boats at Gwadar: [Maritime Executive](https://maritime-executive.com/article/pakistan-boosts-maritime-security-at-gwadar-port)
- Coast Guards at Jiwani: [Dawn, "Two Coast Guards martyred in Jiwani attack"](https://www.dawn.com/news/1982511/two-coast-guards-martyred-in-jiwani-attack)
