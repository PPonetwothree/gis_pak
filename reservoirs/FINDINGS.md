# Tarbela and Mangla reservoirs: water surface, Nov 2024 to Nov 2026

**Sources:** free Sentinel-2 L2A imagery (green and shortwave-infrared bands, used at 20 m) and public reporting (listed at the end). Tarbela: 201 passes over tiles 43SBT, 43SCT, 43SBU and 43SCU, of which 54 were clear over the reservoir. Mangla: 220 passes over 43SCS and 43SCT, 65 clear. Tiles are stitched only within one satellite pass.
**Method:** a water index (MNDWI) with a threshold fitted to each date, measured inside an outline of each reservoir drawn from the imagery itself. Details in [README.md](README.md).
**Prepared:** 2026-12-12. Self-learning exercise from open data. Nothing here was checked on the ground or against official reservoir levels.

Confidence words: **High** = clear in several images and hard to explain any other way. **Moderate** = clearly real, but what it *means* is an inference. **Low** = could be haze, light or a measuring artefact. *(guess)* marks an interpretation the pixels alone do not support.

This study measures **water surface area** only. Area is not volume: a reservoir's volume depends on its depth, which free imagery cannot see. The dam structures themselves were not assessed.

## Key judgements

1. **Both reservoirs followed the usual yearly cycle.** They were lowest in spring, filled from June with snow-melt and monsoon flow, were fullest from August to October, then drained steadily through winter. *(High.)*
2. **Spring 2025 was far lower than spring 2026 at both reservoirs.** Mangla shrank to **45 km²** on 2025-03-20, about a seventh of its largest extent seen (308 km²). Its lowest point in 2026 was 167 km² (2026-04-14). Tarbela measured **104 km²** on 2025-04-14 against 157 km² on the same date in 2026. *(High for the areas. Moderate that much less water was stored, since area is not volume.)* *(Guess: a dry winter in 2024–25 with little inflow. Not checked against rainfall or official level data.)* There is no clear Tarbela image from January to March 2025, so its true 2025 low may have been lower still.
3. **Peak extent was similar at Tarbela in both years but smaller at Mangla in 2026.** Tarbela reached 230 km² (2025-09-06) and 229 km² (2026-08-27). Mangla reached 308 km² (2025-10-21) but only 279 km² in 2026 (2026-09-16). *(High for the areas. Moderate that Mangla filled less in 2026.)*
4. **Both reservoirs started winter 2026–27 with less water surface than a year earlier.** On 25 November 2026 Tarbela held 167 km² against 197 km² a year before, and Mangla 201 km² against 282 km² (table below). Mangla's drawdown in 2026 also began about a month earlier, in mid-September rather than late October. *(High for the areas. Moderate for what this means for storage.)*
5. **At low water, wide flats of sediment are exposed in upper Tarbela.** In April 2025 the reservoir upstream of about 34.15 N was a grey plain with a narrow river channel across it ([04_tarbela_low_high.png](output/04_tarbela_low_high.png)). *(High that flats are exposed.)* This fits public accounts of a sediment delta advancing towards the dam. *(Guess: the flats are that delta. Its size or growth was not measured here.)*
6. **Mangla's level swings across a much larger area than Tarbela's.** Mangla has 243 km² that is flooded only sometimes, the **drawdown zone**, against 66 km² that is water on at least 95% of clear dates. Tarbela has 107 km² of drawdown zone and 125 km² that is almost always water. Mangla is a broad, shallow-sided basin, so a small change in level floods or bares a lot of land. *(High.)*

Water surface on the same day each year:

| | 2024-11-25 | 2025-11-25 | 2026-11-25 |
|---|---|---|---|
| Tarbela | 193 km² | 197 km² | 167 km² |
| Mangla | 174 km² | 282 km² | 201 km² |

## Numbers

Every clear date is in [water_area_tarbela.csv](output/water_area_tarbela.csv) and [water_area_mangla.csv](output/water_area_mangla.csv). The columns are: share of the outline hidden by cloud or no data (`bad_pct`), whether the date was used, the water threshold chosen, and water area.

| | Tarbela | Mangla |
|---|---|---|
| Passes / clear over the reservoir | 201 / 54 | 220 / 65 |
| Smallest water surface seen | 104 km² (2025-04-14) | 45 km² (2025-03-20) |
| Largest water surface seen | 230 km² (2025-09-06) | 308 km² (2025-10-21) |
| Water on ≥95% of clear dates | 125 km² | 66 km² |
| Drawdown zone (water on 5–95% of dates) | 107 km² | 243 km² |
| Months with no clear date | Jan–Mar 2025, Jul 2025, Mar 2026 | Jul–Aug 2025, Mar 2026, Jul 2026 |

## Limits

- **Area is not volume.** Converting area to stored water needs the reservoir's depth curve (bathymetry) or the official daily levels published by WAPDA. Neither was used. WAPDA's site could not be reached from the environment this was built in.
- **Gaps in the record.** A date is used only if cloud, shadow or missing data cover at most 1% of the reservoir outline. That removes most of July and August (monsoon), and some winter months. The lowest and highest points of each year may fall in a gap.
- **Edges of the study box.** The outline stops at the box edge. Tarbela's south-eastern arm is cut at 34.00 N and the Indus at 34.52 N. Mangla's western and northern arms are cut at 73.48 E and 33.46 N. These are narrow, and they are cut the same way on every date, so comparisons between dates hold. Absolute areas at the very highest levels are slightly too small.
- **Shoreline pixels.** At 20 m, a pixel on the shore is part water, part land. Very shallow water over mud can be read either way. Haze or sun glint lowers the water index over the whole lake. A fixed threshold under-read September 2025 at Tarbela by about 30 km², which is why each date gets its own threshold (between −0.17 and +0.25 here). Small date-to-date wiggles of a few km² are within this noise.
- **Not verified** on the ground, in higher-resolution imagery or against official level data.

## Sources

- Tarbela Dam, location, purpose and sedimentation: [Wikipedia, Tarbela Dam](https://en.wikipedia.org/wiki/Tarbela_Dam)
- Mangla Dam, location and purpose: [Wikipedia, Mangla Dam](https://en.wikipedia.org/wiki/Mangla_Dam)
- Operator and official daily reservoir levels: [WAPDA](https://www.wapda.gov.pk/) (not used, see Limits)
- Imagery: Copernicus Sentinel-2 L2A from the [sentinel-cogs](https://registry.opendata.aws/sentinel-2-l2a-cogs/) AWS Open Data bucket (Element 84)
