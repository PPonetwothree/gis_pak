# Two years of Pakistan's infrastructure, seen from free satellite imagery

*What 10-metre pixels and public reporting can honestly say about a port, two reservoirs, a coalfield, a new railway and two dams under construction, and what they can't.*

---

This project started with a simple question: if you have no budget, no special access and no commercial imagery, how much can you actually learn about a country's infrastructure from orbit?

The answer, after six studies covering November 2024 to November 2026, is more than I expected, but less than satellite pictures in the news suggest. Free imagery is good at **how much** and **when**: how much water a reservoir held on each clear day, how many hectares a mine opened up, which month earthworks reached a given kilometre of railway. It is poor at **what**: a 10 m pixel cannot tell a warship from a cargo ship, or a finished railway from a haul road.

Every study follows the same rules:

- **Free data only.** Copernicus Sentinel-2 imagery (10 m colour and near-infrared, 20 m shortwave infrared, a new picture every few days), the Copernicus 30 m terrain model, and public news and government reporting.
- **Say how sure you are.** Each finding is a *key judgement* with a confidence word. **High** means clear in several images and hard to explain any other way. **Moderate** means clearly real, but what it means is an inference. **Low** means it could be haze, light or an artefact. Interpretations the pixels can't support are marked *(guess)*.
- **Track change and activity, not weak points.** The studies measure construction, water and activity over time. They don't map vulnerabilities or try to locate sites that public sources leave unlocated (more on that below).

## How it works, in one paragraph

Sentinel-2 images sit in a public cloud bucket as *cloud-optimised GeoTIFFs*: files laid out so a program can read just the few hundred metres it needs over the internet, without downloading a 1 GB tile. Each study lists every pass over its site, reads small windows of the bands it needs, stitches neighbouring tiles from the same satellite pass, and masks cloud with the scene classification layer that comes with the data. Everything is a short Python script you can rerun; the code is on [GitHub](https://github.com/PPonetwothree/gis_pak).

## 1. Gwadar: a port that didn't grow, but got busier

Gwadar is the deep-water port at the heart of the China–Pakistan Economic Corridor, so it was the natural first test. Nine quarterly images, a water index and change-vector analysis gave a clear first answer: **the port's footprint did not grow**. No land was reclaimed and no new breakwater or pier appeared. Total water area wobbled by about 1 km² from date to date, which is tide and waves, not construction. *(High)*

What did change was **activity at the main quay**. From April 2026 objects line the whole quay face on every later date, and the yard behind it was resurfaced between April and September 2026. *(Moderate)*

![The main quay at Gwadar on every date. From April 2026 objects sit along the whole quay edge.](figures/port/09_site_A.png)

The lesson: "nothing big happened" is a finding worth stating, with its confidence. Small details are where 10 m pixels run out. A one-pixel-wide curved object appeared in the harbour in spring 2026. It is solid or floating, but whether it is a dredging pipeline or a silt curtain is a guess. [Read the Gwadar port study →](port.html)

The same method applied to the publicly reported naval sites along the coast, the Koh-e-Batil headland and Jiwani, found nothing large either. The jetty on the north side of the headland was resurfaced or widened in two stages, and ground was cleared in two places at Jiwani, which no source links to the navy. *(Moderate)* [Read the naval sites study →](naval.html)

## 2. Testing a news report: warships at the quay, May 2025

In August 2025 an article citing commercial Maxar imagery said that by 10 May 2025 "Gwadar's 600-meter berth" was "packed with warships". Can free imagery check a claim like that?

Partly. On 13 May 2025, the first clear Sentinel-2 image after that date, **three or four grey, ship-length objects** (about 100 to 150 m each) lined most of the quay face. On 28 April the face was almost empty. *(Moderate that ship-sized objects crowded the quay; Low on what they were.)*

![The quay face on 28 April, 5 May, 13 May and 2 June 2025, enlarged. Ship-length objects line the quay on 13 May.](figures/military/may2025_quay_compare.png)

The colour and length fit frigates *(guess)*, but at 10 m a frigate and a cargo ship look alike. Cloud hid 6 to 12 May. So free imagery can be **consistent with** a report like this. It cannot **confirm** one. [Read the military facilities study →](military.html)

## 3. Tarbela and Mangla: water you can measure

Reservoirs are where free imagery shines. Water is easy to separate from land with the right bands: green against shortwave infrared, which water absorbs almost completely. A reservoir is also big enough to measure in square kilometres, and passes come every few days. Over ~420 passes the two largest reservoirs in Pakistan gave a full two-year record.

![Water surface on every clear date at Tarbela and Mangla. Grey bands mark June to September.](figures/reservoirs/01_water_area.png)

The biggest signal was **spring 2025**. Mangla shrank to **45 km²** of water surface in March 2025, a seventh of its October peak, and Tarbela was about a third smaller than in spring 2026. Both also began winter 2026–27 with less water surface than a year earlier. *(High for the areas; Moderate for what that means for storage, because area is not volume.)*

The lesson came from a false alarm. With a fixed water threshold, Tarbela appeared to "lose" 30 km² in one week in September 2025. The water hadn't moved; haze had pushed the whole lake's index down. Choosing the threshold for each date separately (Otsu's method) fixed it. [Read the reservoirs study →](reservoirs.html)

## 4. Thar: a mine in a desert, and a railway nobody had mapped

The Thar coalfield in Sindh has two open-pit lignite mines feeding power plants, and a new 105 km railway being built to carry the coal to the main line.

**Mines.** In the dry season a mine dump and a sand dune look identical. The trick is the monsoon: from July to October the desert greens up and the mine doesn't. Ground that stayed bare through the whole monsoon is the mine. By that measure, **both mines grew by about a quarter in two years**, roughly 320 to 330 ha each. *(High)* The threshold follows each year's desert, because the 2026 monsoon was weak, and a fixed threshold would have read that as the mines tripling.

![Each mine in November 2024 and November 2026, with its bare outline after the 2024 (yellow), 2025 (cyan) and 2026 (red) monsoons.](figures/thar/02_mine_footprints.png)

**Railway.** There was no published route, so the line was traced from the imagery. In November 2026 the corridor is a thin bright stripe across the dunes, and a least-cost path follows it from the mines to Chhor. Cross-sections every 100 m on 42 monthly images then dated the earthworks. They covered about **19 km in November 2024** and **116 of 117 km by November 2026**. *(High)*

![Close-ups along the traced line: untouched dunes in November 2024 (top), a continuous formation in November 2026 (bottom).](figures/thar/07_rail_chips.png)

That is earthworks, not a finished railway: rails, sleepers and signals are far below 10 m. Public reports in July 2026 put the project at about 60%, which fits a formation that is further along than the track. [Read the Thar study →](thar.html)

## 5. Dams under construction: when light is the main signal

Diamer-Bhasha on the Indus and Mohmand on the Swat are two of the largest dams being built in Pakistan. A dam under construction has no lake to measure, so this study looked for **ground that changed** from one autumn to the next around each dam.

It turned out to be the hardest study, because of light. Diamer-Bhasha sits in a gorge with slopes rising 2 km above the river. Compare two images, even from the same week a year apart, and the mountains themselves seem to change: a hazier day lifts the shadows, and every shaded slope looks "brighter".

![One pair of Diamer-Bhasha images, compared three ways. Panel 1 is mostly light, not change. Panel 3 compares only pixels the sun strikes at the same angle.](figures/dams/06_diamer-bhasha_light.png)

The fix uses the free terrain model. From the slope, the direction it faces and the sun's position, work out how directly the sun strikes each pixel. Then compare pixels only with others lit at the same angle. A pixel counts as changed only if most of 9 to 10 image pairs agree. A ring of natural ground beside each site gets the same test, as a false-alarm check.

With that in place, **work went on at both dams in both years**. *(High)* At Mohmand, about 70 ha of ground changed in 2024–25 and 39 ha in 2025–26, at 11 to 16 times the rate on the natural ground nearby. The changes include a hillside cut open in 2025, a borrow area that grew, and fill in the valley near the dam axis. The Swat River's own channel across the dam site was dry in every autumn, which fits WAPDA's report that the river was diverted in August 2024.

![Mohmand: the four largest changed patches, the same autumn week in 2024, 2025 and 2026. A is a hillside cut opened in 2025.](figures/dams/05_mohmand_patches.png)

Less ground changed in the second year at both dams. That does **not** mean work slowed: a dam rising in place barely changes the view from above, and height is invisible in a flat image. [Read the dams study →](dams.html)

## What 10 metres can't see

The same limits came up in every study:

- **Identity.** A ship, a barge and a container stack; a railway and a haul road; a quarry and a landslide. 10 m tells you *something* is there and how big it is, rarely *what* it is.
- **Height.** Dams rising, buildings going up: nothing a flat image shows directly.
- **The days in between.** A clear image every few days is a lot. But cloud hid the key days in May 2025, and monsoon cloud hides most of July and August every year.
- **Area is not volume, earthworks are not progress.** The numbers are exact about what they measure. The step from them to "storage" or "percent complete" is an inference.

## What this project deliberately doesn't do

Some things were left out on purpose. Public sources name army formations at Gwadar but don't say where they are, so they were not searched for in imagery: finding them would go beyond what is publicly reported. The project also stays away from mapping "single points of failure" or chokepoints. It measures change and activity, such as construction progress, water levels and port activity, which is what open-source monitoring is good for.

## Try it yourself

Everything here is reproducible with free tools: Python, a few common libraries, and an internet connection. Each study folder has a README that explains every step in plain language, and adding a new site is mostly a matter of adding an entry to a config file.

- Code and reports: [github.com/PPonetwothree/gis_pak](https://github.com/PPonetwothree/gis_pak)
- The six studies: [Gwadar port](port.html) · [Naval sites](naval.html) · [Military facilities](military.html) · [Reservoirs](reservoirs.html) · [Thar coalfield](thar.html) · [Dams under construction](dams.html)

*Imagery: contains modified Copernicus Sentinel-2 data (2024–2026), from the AWS Open Data sentinel-cogs bucket (Element 84). Terrain: Copernicus DEM GLO-30. Prepared December 2026 as a self-learning exercise. Nothing was checked on the ground.*
