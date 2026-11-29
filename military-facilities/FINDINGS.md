# Military facilities around Gwadar: what open sources support, Nov 2024 to Nov 2026

**Sources:** public reporting (listed at the end) and free Sentinel-2 L2A imagery at 10 m (tile 41RMH).
**Prepared:** 2026-11-29. Self-learning exercise from open data. Not checked on the ground or in higher-resolution imagery.

Confidence words as in the port and naval studies: **High**, **Moderate**, **Low**. *(guess)* marks an interpretation the pixels alone do not support.

## Key judgements

1. **Public sources name army formations at Gwadar but give no locations, so none were imaged.** A 2005 Dawn report says the province agreed to transfer about 1,407 acres for an army cantonment at Gwadar. A 2019 ThePrint report, citing Indian defence sources, says a 44 Light Infantry Division headquarters was being raised at Gwadar. The Special Security Division (2016) protects CPEC projects there. None of these sources gives a site, and a later report places a revived cantonment plan at Ormara instead. Finding these sites myself from imagery would go beyond "publicly reported", so this study does not do it.
2. **Sentinel-2 supports the public report of warships at Gwadar's main quay in May 2025, as far as 10 m pixels can.** An August 2025 article citing Maxar imagery says that by 10 May 2025 "Gwadar's 600-meter berth" was "packed with warships". On 2025-05-13, the first clear Sentinel-2 image after that date, three or four grey, ship-length objects (each about 100 to 150 m long and 2 pixels wide) lined most of the quay face. On 2025-04-28 the face was almost empty, and 2025-05-05 had one or two. *(Moderate that ship-sized objects crowded the quay; Low on what they were.)* 10 m imagery cannot tell a frigate from a cargo ship. The colour (grey) and length fit frigates *(guess)*.
3. **The quay stayed busier than before into June 2025.** The share of the 40 m strip of water in front of the quay showing a bright object went from 7 to 22% on clear April dates to 41% on 13 May, and stayed at 28 to 42% through 2 June. *(Moderate.)* This number is rough: it also rises with waves and muddy water.
4. **Cloud hid the key days.** Images on 6 and 8 May had 29% cloud over the box, and 18 May had 72%, so there is no clean view from 6 to 12 May.

## The May 2025 test, step by step

| Date | Clear? | Objects alongside the quay face (by eye) | Bright share of the 40 m strip |
|---|---|---|---|
| 2025-04-15 | yes | few | 22% |
| 2025-04-18 | yes | few | 7% |
| 2025-04-23 | yes | few | 16% |
| 2025-04-28 | yes | almost none | 9% |
| 2025-05-03 | yes | few | 11% |
| 2025-05-05 | yes | 1 to 2 grey objects | 17% |
| 2025-05-06, 05-08 | cloud | n/a | n/a |
| **2025-05-13** | yes | **3 to 4 grey ship-length objects, most of the face** | **41%** |
| 2025-05-18 | cloud | n/a | n/a |
| 2025-05-23, 05-25 | yes | 2 to 3 | 28%, 33% |
| 2025-05-28, 06-02 | yes | 3 or more | 40%, 42% |

Pictures: [may2025_quay_compare.png](output/may2025_quay_compare.png) (before, during, after, enlarged), [may2025_quay_zoom.png](output/may2025_quay_zoom.png) (every clear date), [may2025_berth_all_dates.png](output/may2025_berth_all_dates.png) (wider view, every date).

The report lists seven ships (four frigates, one older frigate, two patrol vessels). Seeing only three or four does not contradict it: ships can be moored side by side or at the berth's ends, and one pixel cannot separate them.

## Limits

- **No published locations** for the cantonment, the division headquarters or the SSD at Gwadar, so they are not assessed.
- **10 m pixels** show a ship as a 2-pixel-wide streak. Ship type, flag and number moored side by side cannot be read.
- **Snapshots**, 2 to 5 days apart, at about 11:30 local time. Anything that came and went between passes is missed.
- **The bright-strip number** is sensitive to waves, mud and the exact quay edge. Read it as a trend, not a count.
- **The claim's source** is commentary by an Indian analyst during a conflict. This test checks only that ship-sized objects were at the quay, not who they belonged to or why they were there.

## Sources

- Cantonment land: [Dawn, 27 Apr 2005, "Land in Gwadar for cantonment"](https://www.dawn.com/news/402797); Ormara revival: [Express Tribune](https://tribune.com.pk/story/1042439/entertainment)
- Division HQ: [ThePrint, 14 Oct 2019](https://theprint.in/world/pakistan-raise-division-hq-gwadar-protect-60-bn-economic-corridor-china/304585)
- Special Security Division: [Express Tribune](https://tribune.com.pk/story/1303428/special-security-division-established-secure-cpec?amp=1); [Wikipedia, 34th Light Infantry Division](https://en.wikipedia.org/wiki/34th_Light_Infantry_Division)
- May 2025 warships at the berth: [The Defense News, 18 Aug 2025](https://www.thedefensenews.com/Gwadar-and-Karachi-Under-Watch-Satellite-Imagery-Reveals-Pakistan-Navys-Retreat-During-Operation-Sindoor/)
- Background on the security of the port area: [The Week, 3 Jun 2020](https://www.theweek.in/news/world/2020/06/03/work-progressing-on-possible-chinese-naval-base-in-pakistan.html)
