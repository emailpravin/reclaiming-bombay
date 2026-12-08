# Reclaiming Bombay

Bombay was built by reclamation. This project reclaims its earlier landscapes
from maps, terrain, archives, ecology, photographs and community evidence.

The goal is an open, time-aware resource that can answer a question such as:

> Stand here in 1640, look east and show me the best view the evidence supports.

The system builds a dated geographic model, calculates the camera view and only
then asks an image model to render it. Generated images are interpretations,
never historical evidence.

Read the plain-language introduction: **[Reclaiming Bombay](docs/blog/reclaiming-bombay.md)**.

To try the repository, read **[Quick start](docs/QUICKSTART.md)**. Data rights
and large-file availability are explained in
**[Data availability](docs/DATA_AVAILABILITY.md)**.

## Use it with an AI assistant

Clone the repository, give your AI coding assistant access to it, and say:

> Read `AGENTS.md` and `AI_README.md` completely. Use the dated geographic model
> to compile a view from my chosen point, year and direction. Do not invent
> geography or treat an earlier generated image as evidence.

## Contribute evidence

You can contribute a source link, a historical claim, a photograph, a map or
structured GIS data. Start with **[CONTRIBUTING.md](CONTRIBUTING.md)**. AI can
help structure a contribution, but a person must review historical decisions.

## Current status

The first detailed pilot covers Bombay, Salsette and selected Bandra–Mahim and
south Bombay features around 1640. A second dated contribution reconstructs the
same Mount Mary view around 1850, after the Mahim Causeway opened but before the
railway reached Bandra. Each period needs its own dated evidence. These are
reconstructions, not surveys.

The regional foundation now also includes a draft GSI/NGDR 1:50,000 geology
subset and registered ICAR-NBSS&LUP soil-association evidence in
[`contributions/foundational-geology-soils/`](contributions/foundational-geology-soils/).
Geology supplies stable substrate context; it does not replace dated shoreline,
surface, vegetation, or land-use evidence.

The first reproducible example is
**[Mount Mary toward Mahim and Trombay, c. 1640](examples/mount-mary-mahim-1640/)**.
The matching later example is
**[the same view around 1850](examples/mount-mary-mahim-1850/)**.

This is an independent, non-commercial personal project, not a company or
organisation. See [notices and attribution](NOTICE.md) for the
separate terms governing code, original writing, terrain and
OpenStreetMap-derived data.

For the data model and implementation, see
[`docs/DATA_MODEL.md`](docs/DATA_MODEL.md) and
[`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

---

## Technical history and original mapping workflow

> **Canonical architecture active:** the project now uses a geography-neutral,
> time-aware historical landscape system. Superseded handoffs remain intact in
> `archive/legacy/` for recovery only; active builds do not read them.
> See [`docs/DATA_MODEL.md`](docs/DATA_MODEL.md),
> [`docs/CONTRIBUTING_DATA.md`](docs/CONTRIBUTING_DATA.md), and
> [`docs/MIGRATION_PLAN.md`](docs/MIGRATION_PLAN.md). A named pair such as
> “Bandra–Mahim” identifies an early research pilot only; it is not a database
> boundary or a special type of view.

The canonical migration and clean-room build pass their regression gates. The generated
catalogue is `data/build/historical_model.gpkg`; the dated exchange build is
`data/build/snapshots/bombay_1640.gpkg`. See
[`migration/canonical_migration_report.md`](migration/canonical_migration_report.md)
for record counts, geometry checks, and compatibility results.
See [`migration/CLEAN_ROOM.md`](migration/CLEAN_ROOM.md) for the isolation test.

Accepted post-migration research now includes Girgaum, Cavel, Chowpatty, Back
Bay, Walkeshwar and Malabar Hill for 1640–1700 in
[`contributions/marine-drive-back-bay-1640-1700/`](contributions/marine-drive-back-bay-1640-1700/).

AI agents and automated research workflows must read
[`AI_README.md`](AI_README.md) before changing evidence, models, snapshots,
scenes, or generated images.

For the current Stage 1 → Stage 2 → camera-space → AI-rendering system, see [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

Open **`bombay_seven_islands.qgz`** in QGIS (installed: `/Applications/QGIS-LTR.app`).
There are four print layouts in *Project → Layouts*. The two **"Before reclamation"** layouts show the islands as a natural landscape, with no modern features:
- **"Before reclamation – Salsette & the Seven Islands"**, exported as `natural_salsette.png`
- **"Before reclamation – Seven Islands"**, exported as `natural_seven_islands.png`

`natural_bandra.png` is a close-up of Bandra. The two thematic layouts, with habitat classes, contours and landmarks, are:
- **"Salsette & the Seven Islands"**: the whole area from Colaba to Vasai Creek, exported as `map_salsette.png`.
- **"Seven Islands"**: a close-up of the seven islands and Bandra, exported as `map_preview.png`.

This is a **first pass**. The island outlines and habitats come from modern elevation plus stated rules.
The next step is to correct them against georeferenced historical maps (see below).

## How it was built

| Step | Script | What it does |
|---|---|---|
| 1 | `scripts/01_get_dem.py` | Range-reads FABDEM v1-2 tiles N18E072 + N19E072 (30 m; buildings and trees removed) and clips them to 72.78–72.92°E, 18.88–19.08°N |
| 2 | `scripts/02_get_osm.py`, `02b_get_places.py`, `02c_get_natural.py` | Modern coastline, forts, temples, neighbourhoods and natural features from OpenStreetMap: hills, beaches, bays, capes, islets, rivers, mangroves, caves |
| 3 | `scripts/03_build_layers.py [shoreline_m]` | Islands, habitats, hillshade, exposure → `data/derived/` |
| 3b | `scripts/03b_topography_natural.py` | 10 m contours, rivers & creeks, natural features, surviving mangroves, modern reservoirs |
| 4 | `scripts/04_preview.py` | Quick matplotlib check image |
| 5 | `scripts/qgis_python.sh scripts/05_make_project.py --export` | Builds the styled `.qgz` and exports the layout |
| 6 | `scripts/qgis_python.sh scripts/07_georeference.py` | Georeferences the 1812–16 survey from the control-point CSV |
| 7 | `scripts/08_trace_1812.py` | Traces the 1812 shoreline from the survey (step 3 then clips the islands to it) |
| 8 | `scripts/09_georef_soviet_1954.py` | Finds the 15 printed km-grid intersections on the 1954 Soviet sheet → control-point CSV |
| 9 | `scripts/qgis_python.sh scripts/10_warp_soviet_1954.py -60 60` | Warps the sheet into UTM (with the measured 60 m datum correction) |
| 10 | `scripts/11_trace_1954.py` | Traces the 1954 land outline from the sheet's blue sea/tidal-flat tint |
| 16 | `scripts/22_sgnp_sample.py` | GBIF plant records in Sanjay Gandhi NP → woody-species ranking |
| 15 | `scripts/20_prehuman.py`, `scripts/12_natural_render.py --res 2.5 --prehuman`, `scripts/21_wales_views.py` | Before-people vegetation and render; Wales's views |
| 14 | `scripts/qgis_python.sh scripts/18_georef_1724.py`, `scripts/qgis_python.sh scripts/19_georef_1784.py` | Thin-plate-spline warps of the 1724 chart and the c.1784 Solminihac plan |
| 12 | `scripts/13_get_gazetteer_osm.py`, `scripts/14_build_gazetteer.py` | Historical gazetteer → `data/gazetteer/historical_features.csv` and layer `gazetteer` |
| 13 | `scripts/15_get_villages_plantnames.py`, `scripts/16_ecology.py` | Villages, tree place-names and plant communities → `data/derived/ecology.gpkg` |
| 11 | `scripts/12_natural_render.py` | Naturalistic 10 m render of the landscape before reclamation → `data/derived/natural_c1660.tif` |

Rebuild everything: `.venv/bin/python scripts/08_trace_1812.py && .venv/bin/python scripts/11_trace_1954.py && .venv/bin/python scripts/03_build_layers.py 5 && .venv/bin/python scripts/03b_topography_natural.py && .venv/bin/python scripts/17_water_names.py && .venv/bin/python scripts/12_natural_render.py --res 2.5 && .venv/bin/python scripts/16_ecology.py && scripts/qgis_python.sh scripts/05_make_project.py --export`
(add `--view Bandra` to open the project zoomed on Bandra)
(delete `data/derived/bombay_islands.gpkg` first so old layers don't linger)

### Rules (all are assumptions you can change in `03_build_layers.py`)

- **Island ground** is land at or above **5 m** today. The Flats were intertidal and were raised by fill, so most of them sit below that.
- **Elevation alone merges the islands**, because fill raised parts of the Flats to the height of the old island edges. So each island is grown (watershed) from landmarks recorded as lying on it:
  - **Colaba:** Afghan Church
  - **Old Woman's Island:** Colaba market area (*approximate*)
  - **Bombay Island:** Fort, Kalbadevi, Girgaon, Dongri, Mumbadevi, Walkeshwar, Malabar and Cumballa Hills
  - **Mazagaon:** Mazgaon
  - **Worli:** Worli Fort
  - **Mahim:** Mahim Fort
  - **Parel:** Parel, Sewri Fort, Antop Hill
- **Channels between islands** are 240 m wide and run along the **lowest ground between two islands' regions**. That the channels existed is documented; where each one runs comes from the elevation data.
- **Exposure** is the share of rays on bearings S→NW (the SW monsoon swell) that cross 8 km of water without hitting land.
  - **Mudflat & salt marsh** only on sheltered water (exposure < 0.2): enclosed creeks and the Flats, plus a fringe up to 600 m wide along the harbour shores that fades out by exposure 0.15. Open-sea coasts get no mud ring.
  - **Mangrove** only where the water is calm from *every* direction: mean fetch over 16 bearings (rays capped at 4 km) ≤ 1.3 km, exposure < 0.1, not the Flats, within 450 m of land. This fills the Mahim–Mithi basin between Bandra, Kurla and Sion, the Sion–Matunga creeks, the Chembur–Ghatkopar flats, and the Thane, Malad, Manori and Gorai creeks. It leaves the Bombay harbour front as mudflat: Wales (1791–92) shows no mangrove on the Belmont/Mazagaon shore.
  - **Open-sea shores** (exposure ≥ 0.2, within 150 m of land) are split by shape. The share of land within 1.5 km measures whether a shore is a headland or a bay. Headlands (land share < 0.42, or steep land behind) are **rocky basalt foreshore**: reef platforms that dry at low tide. Bays and straight coasts are **sandy beach & tidal sand**.
  - Named overrides:
    - Rock: Malabar Point, Worli, Bandstand, Colaba/Old Woman's.
    - Sand: Chowpatty, Dadar–Mahim, Juhu, Versova, Aksa–Marve, Gorai–Manori.
  - **Evidence:**
    - The 1954 Soviet sheet draws dotted drying rock off Malabar, Worli and south Trombay. It draws broad tidal marsh with salt pans in the Mahim–Kurla basin and on the Chembur–Ghatkopar flats.
    - Today's rocky intertidal shores are at Bandstand, Worli, Marine Drive, Breach Candy and Malabar.
    - Mumbai mangrove surveys list Mahim, Gorai, Versova, Sewri and Bandra.
    - The *Bombay Flora* (1861) records *Sonneratia* in the salt marshes at Sion Causeway.
  - **On the render,** tidal sand is shallow water with brown stipple, thickening toward the land, behind a thin dry berm. The tide covers it.
- **Land habitats:**
  - Hills (≥ 25 m or ≥ 8° slope): **hill forest & scrub**
  - Below 15 m and within 450 m of an exposed shore: **coconut & toddy palm groves**
  - Everything else: **rice fields & villages**

## Before people (potential natural vegetation)

`20_prehuman.py` and `12_natural_render.py --prehuman` show the islands as nature would have them, at **today's coastline**, before people changed the land. People have lived around Mumbai since the Stone Age (tool sites at Kandivali), and before that sea level was far lower and there were no islands. So this is a "natural vegetation" map, not a reconstruction of a single date.

What changes, compared with the c.1660s map:

| c.1660s (farmed) | Before people |
|---|---|
| Coconut & brab palm groves (oarts) on beach ridges | **Littoral strand forest:** undi, bhendi, karanj, kewda screw-pine thickets, wild figs |
| Rice lands & villages on low, flat, flood-prone ground (below 7 m with slope under 2°, or below 10 m within 400 m of tidal ground) | **Seasonal freshwater marsh & wet grassland:** monsoon grasses and sedges, pools, scattered wild date palms and swamp trees |
| Rice lands on better-drained ground | **Lowland mixed deciduous forest** |
| Hill scrub on the Bombay-island hills | **Closed dry deciduous hill forest.** The later scrub and grass came from cutting and grazing. |
| Salt pans, tanks, reservoirs | never existed |

Mangrove, salt marsh, mudflat, beach and rock stay as they are, and so do Salsette's forests.
- **Species:** `data/ecology/plant_communities_prehuman.csv`. Most are tagged **[regional]**, because nobody recorded this landscape.
- **In QGIS:** the group "Before people", with hover pop-ups for each plant community.
- **Layouts:** "Before people – Salsette & the Seven Islands" (`prehuman_salsette.png`) and "Before people – Seven Islands" (`prehuman_seven_islands.png`). They label only natural features: islands, hills, bays, capes, islets, rivers and creeks.

## Sampling Sanjay Gandhi National Park (Borivali)

The park is the largest surviving natural forest on Salsette, so it serves as the **reference ecosystem** for the forests, as Mannahatta used remnant sites.
- **The data:** `22_sgnp_sample.py` takes the park boundary from OSM (93 km²) and all **799 GBIF plant records** inside it, dated 1899–2026. They are mostly iNaturalist observations, plus 96 herbarium specimens.
- **The method:** each record is placed on the before-people community map. Native woody species are ranked with growth form and status taken from the regional flora, and herbs, climbers and introduced or planted species are excluded.
- **The result:** 247 records of 78 species, in `data/ecology/sgnp_woody_ranking.csv`.
  - Most recorded: *Breynia retusa*; *Helicteres isora* (marorphali); *Wrightia tinctoria* (kala kuda); pipal; *Sterculia urens* (karaya, the white-barked "ghost tree" of rocky slopes).
  - Next: palas, *Firmiana colorata*, silk-cotton, kusum, teak, *Mallotus*, *Holoptelea*, *Microcos*.
- **How it is used:**
  - The top species are added to the Salsette forest communities.
  - Species of the park's dry rocky slopes are added as the analogue for the Bombay-island hill forest. *Breynia* is also one of the 1861 *Flora*'s records from Malabar and Worli hills.
  - Lowland trees (vavla, kusum, haldu, mahua, kadam) are added to the before-people lowland forest.
- **Caveat:** counts reflect what observers record along trails, not tree density. No published plot (phytosociology) survey of the park was found.

**Other studies of original vegetation:**
- **Pollen cores** from west-coast mangrove deposits ([Nair et al., *Quaternary Research*](https://resolve.cambridge.org/core/journals/quaternary-research/article/stratigraphical-and-palynological-appraisal-of-the-late-quaternary-mangrove-deposits-of-the-west-coast-of-india/36DCF8068A955F66D4AD6C9E4FBB7CEC); the Hadi swamp in Maharashtra) show mangroves along this coast through the Holocene. No core from Thane Creek was found.
- **Floras:**
  - Santapau & Shah (1969), [*A Contribution to the Flora of Salsette Island: Malad–Madh area*](https://biostor.org/reference/149030), with specimens in the Blatter Herbarium.
  - Blatter & McCann, *Revision of the Flora of the Bombay Presidency* (1926–35).
  - Cooke, *Flora of the Presidency of Bombay*.

## Dalzell & Gibson, *The Bombay Flora* (1861)

[The Bombay Flora](https://upload.wikimedia.org/wikipedia/commons/a/ae/The_Bombay_Flora-_Or%2C_Short_Descriptions_of_All_the_Indigenous_Plants_..._%28IA_bombayfloraorsh01gibsgoog%29.pdf) (on [archive.org](https://archive.org/stream/bombayfloraorsh01gibsgoog/bombayfloraorsh01gibsgoog_djvu.txt)) is the first flora of the Presidency. Both plant tables now cite it, as **[Bombay/Salsette/Konkan: Flora 1861]**. Records that name these islands include:
- **Mangroves:** *Sonneratia* in the "salt marshes, Sion Causeway"; *Rhizophora mucronata* "common" in coastal salt marshes; *Aegiceras*, *Excoecaria*, *Kandelia*, *Bruguiera* and *Acanthus ilicifolius* in salt marshes.
- **Shore:** goat's-foot creeper "common on sandy beaches, where it serves to bind the sand"; kewda; *Clerodendrum inerme*; and karanj, "very common in the Concan".
- **Malabar and Worli hills:** *Flueggea virosa*, *Breynia*, *Ficus acutiloba*, *Mimosa rubricaulis* and *Heliotropium*. *Grewia tiliifolia* and *Ficus asperrima* are "common in Bombay", and *Euphorbia neriifolia* also grows on the island.
- **Salsette:** khair (*Acacia catechu*) and tamarind "common", *Buchanania*, *Oroxylum* in the "Salsette jungles", and epiphytic orchids. The **Mahim woods** are named as a collecting place.
- **Elephanta:** *Colubrina*, *Erythrina* and *Alangium*.

The book does not list *Avicennia*, although modern surveys find it dominant. Tamarind is treated there as common in Salsette, but it is an ancient introduction to India, so it is left out of the before-people map.

## James Wales's views (1791–92)

`21_wales_views.py` maps nine of the twelve plates of Wales's *Twelve Views of the Island of Bombay and its Vicinity* (London, 1800). Each has its viewpoint, sight line, and notes on vegetation and coast, from the plates in Macquarie University's [LEMA gallery](https://www.mq.edu.au/macquarie-archive/lema/gallery/india.html) (Peter Anker Collection, Oslo) and on Wikimedia Commons.

What the plates show:
- **Brab palms everywhere.** They stand scattered over the hill slopes and paddy fields at Mazagaon (plates 7–9). The c.1660s render now scatters brab palms across the hills and fields of the seven islands.
- **Coconut groves on the low beach ridges** of the harbour shore (8) and around Sion (10).
- **Paddy flats** below the hills (7).
- **Dense broad-leaved groves** across the Mahim–Parel lowland (11), and a great banyan at the Breach (5).
- **Hills:** Malabar Hill has a bare rock summit with open broad-leaved woodland (3), and Elephanta is still well wooded (12).
- **Coasts:** sandy, gently shelving harbour beaches with low-tide flats (8), tidal flats in Back Bay (3), the calm lagoon of the Breach with sandy shores (5, 6), and a lot of creek water and salt pans between the islands at Sion (10). There is no mangrove on the open beaches; mangrove belongs in the sheltered creeks.

Wales is now cited in both plant tables. In QGIS, the layer is "Wales's views, 1791-92" under Historical maps; hover a star to read the notes.

## Plant communities c.1660s (Mannahatta-style)

The habitat map is split into **12 plant communities**, each with a list of the plants that grew there. The table is `data/ecology/plant_communities.csv`, and the map layer is `plant_communities` in `data/derived/ecology.gpkg`.

**The communities:**
1. seaward mangrove fringe
2. inner mangrove forest
3. upper salt marsh
4. open tidal mudflat
5. beach and dune strand
6. rocky basalt foreshore
7. coconut and brab palm oarts
8. rice lands
9. village gardens and orchards (an irregular ~300 m band around each old village)
10. hill scrub and dry woodland on the Bombay-island hills
11. lower-slope mixed deciduous woodland on Salsette and Trombay
12. moist deciduous teak forest above ~80 m

**How sure each species is** (the tag after each name):
- **[Bombay] / [Salsette] / [Mumbai]:** documented here, from Sheppard's *Bombay Place-Names* (1917), the 1909 Gazetteer, TIFR, Mumbai mangrove surveys (Kantharajan et al. 2018; Gorai Creek), or the SGNP flora checklist.
- **[Maharashtra] / [India]:** documented in the region, from Maharashtra sand-dune flora (2022) and Indian salt-marsh studies.
- **[regional] / [general]:** typical of the habitat, assumed.
- Later introductions such as Casuarina are left out.

**Tree place-names:** `plant_names` holds 12 places Sheppard derives from trees: Chinchpokli (tamarind), Bhendi Bazaar (bhendi), Tadwadi and Tardeo (palms), Byculla (bhaya), Cumballa (kambal), Umarkhadi (umbar fig), Worli (banyan) and others. Disputed derivations are marked.

**In QGIS:**
- Turn on the group "Plant communities c.1660s (hover for species)".
- Switch on **View → Show Map Tips** and hover a colour to see its description, plants and sources.
- There are two layouts: "Plant communities – Salsette & the Seven Islands" (`plants_salsette.png`) and "Plant communities – Seven Islands" (`plants_seven_islands.png`).

## Water names (modern names)

`17_water_names.py` adds today's names for water features from OSM, keeping only those on Salsette, Trombay and the seven islands. The Navi Mumbai shore is dropped, and so are non-names such as pools, holding ponds, viewpoints and buildings.
- **Rivers and creeks** (Mithi, Oshiwara, Dahisar, Thane, Malad, Manori, Trombay, Danda and Bandh creeks): labelled along their courses at all scales.
- **Nalas** (Irla, Vakola, Mogra, Somaiya): shown when zoomed in.
- **Lakes:** the large ones are always labelled. Vihar, Tulsi and Powai carry their damming dates (1860, 1879, 1891), because in the 1660s they were river valleys.
- **Talaos, ponds and tanks** (Banganga Tank, Bandra Talao, Sion Talav, Dhobi Talao, Juhu Pond, Shivaji Talao, and others) and **marshes** (Danda Mangrove Reserved Forest): shown when zoomed in.

## Villages (zoom in to see)

The `villages` layer has 84 old villages on all the islands:
- 12 from the 1812 survey
- 4 Portuguese-era hamlets from Sheppard (Cavel, Kolbhat, Agripada, Dadar)
- 68 gaothans and koliwadas still recorded in OSM, mainland ones dropped. Their ages are not individually verified.

Names (10 pt, bold) show only at scales larger than 1:60,000, so they stay off the overview maps. See `bandra_villages_zoom.png`.

## Historical gazetteer (names from maps and texts)

`data/gazetteer/historical_features.csv` lists 46 named features. Each has a type, a source, how its position was obtained, and `exists_c1660` (yes / likely / uncertain / no). Only yes and likely are drawn on the natural map.

- **From Dickinson's 1812–16 survey** (positions read off the georeferenced sheet, ±75–300 m):
  - Shirgundi, the Malabar Point rock
  - Malabar Hill, marked "123 ft, highest point"
  - Naoroji (Dongri) Hill and Pulshachi Dongri
  - the Great Breach at Breach Candy
  - Chowpatty sands and Love Grove
  - the rice grounds of the Flats and the Wadala salt pans
  - the villages: the Mahim Koliwada, Mahim, Matunga, Sion, Dharavi, Wadala, Naigaon, Parel, Worli, Mazagaon, Girgaon and Walkeshwar
- **From texts** (positions at the modern place that keeps the name):
  - [TIFR Bombay pages](https://theory.tifr.res.in/bombay/history/reclamation.html): the Umarkhadi and Pydhonie creeks and the Flats
  - [Geography of Mumbai](https://en.wikipedia.org/wiki/Geography_of_Mumbai): the Mazagaon, Worli, Sion and Sewri hills; the Mahim, Malad, Manori, Thane, Vasai and Mahul creeks; the Mithi, Oshiwara, Dahisar and Poisar rivers; the Mahakali and Mandapeshwar caves
  - [Salsette Island](https://en.wikipedia.org/wiki/Salsette_Island) and [Live History India](https://livehistoryindia.com/story/cover-story/of-kings-coconuts-juhus-first-family): the sand-bar islands Juhu, Versova, Madh and Marve, and Trombay
  - The [1909 Gazetteer](https://deriv.nls.uk/dcn7/7444/74444640.7.txt), Ch. I, confirms the island's hills are "a little over 150 ft" and that it had no permanent streams.
- **Not placed** (no reliable location found): Golanji Hill and Salamati Hill.
- **New islands:** Juhu and Versova are now separate islands. Each is grown from its own landmark, with the channel on the lowest ground toward Vile Parle and Salsette, as the texts describe.
- **The Flats, fixed:** the texts say the Flats flooded at every tide up to the foot of Dongri and Malabar Hill. Most of the basin is below 5 m (Tardeo 3.3, the Flats centre 4.3, Mahalaxmi 3.8, Byculla 4.6), but its rim is just above it (Nagpada and Agripada 5.4, Kamathipura 6.3), so the basin had read as land.
  - `03_build_layers.py` now floods it, inside Bombay Island only, outward from the places the texts name as Flats, up to **6.8 m**.
  - That level was calibrated to reach Kamathipura while leaving dry every place the texts put on land: Girgaon (7.1–7.7 m), Kalbadevi, the Fort, Dongri, the Malabar–Cumballa ridge and the Back Bay shore. Above 7 m the flooding leaks out of the basin.
  - Result: 4.2 km² of tidal Flats; Bombay Island drops from 13.8 to 11.6 km². `flats_check.png` shows the new outline over the 1812 survey.
  - **Still approximate:** Umarkhadi and Pydhonie lie at 9.5 m today under the old town's built-up ground, so elevation can't recover their courses. They stay as approximate labels.
- **Hills read off the 1812 survey** are snapped to the highest ground within 300 m, because the survey's labels sit beside the hills.

## The "before reclamation" render

`12_natural_render.py` turns the habitat map into a picture of the land as it may have looked, with nothing modern on it:
- **Ground cover:** forest, mangrove, wet mudflat, sand, basalt foreshore, palm groves, and a patchwork of paddy, fallow and groves.
- **Water:** shades from silty shallows to deep blue with distance from shore. There is surf along shores exposed to the southwest swell.
- **Relief:** soft hillshade lit from several directions.
- **Smoothing:** class edges are blurred and roughened with noise at 10 m so coasts read as natural curves. Hill forest is redrawn from the 10 m terrain so it follows each hill.
- **Mudflats** come from natural shelter, not from the outline of modern fill: water enclosed by the land (bays, creeks, the Flats), plus a fringe that widens from 60 m on surf coasts to 700 m in still harbour water. This keeps dock and bund shapes off the map.
- **Labels:** the layouts show only island names, hills, bays, capes, islets and the old caves. Modern landmarks, the modern coastline and buildings after the 1660s are left out, for example Afghan Church (1847), St Thomas Cathedral (1718), and the Worli, Sewri and Sion forts (1670s–80s).
- **Resolution:** the whole area is rendered at **2.5 m** (10,344 × 19,620 px, 139 MB) by `12_natural_render.py --res 2.5`, in about 30 minutes of seamless tiles. `--res 5` gives a 5 m version in about 3.5 minutes. The source data is 30 m, so the extra resolution sharpens edges and textures; it adds no new mapped detail.
  - **Rivers and streams** (OSM courses) are drawn as water lines: rivers about 12 m wide, streams about 5 m. In the lowlands these are today's channelised courses.
  - Every texture is tied to the global grid (global noise lattices, a per-pixel hash of global row and column, and shading normalised to flat ground), so tile edges don't show.
  - Relief is exaggerated 3.2× below 60 m and 1.6× above it, so the low island hills read without overblowing the Salsette range.
  - Detail at this scale: a fine mosaic of paddy, fallow and grove plots; palm crowns in the groves and along the beach ridges; branching tidal channels traced downhill through the mud; and textured mangrove crowns.
  - Print layouts export at 220 dpi.
- **Caveat:** textures (field plots, canopy, palms, tidal channels, surf) are illustrative, with a fixed random seed. They are not mapped detail.

## Salsette, Trombay and Bandra

The area runs from Colaba to Vasai Creek (72.76–73.00°E, 18.88–19.32°N). The beyond-the-seven landmasses are grown from their own landmarks in the same way as the seven islands:
- **Salsette:** Bandra Fort, Pali Hill, Mount Mary, Khar, Juhu, Versova, Powai, Ghatkopar, Gilbert Hill, the Kanheri and Jogeshwari caves, Jambulmal, Mama Bhanja, Mulund Peak and Mount Poinsur
- **Trombay:** Chembur, Mahul and Neat's Tongue. Trombay was a separate island until the causeways.
- **Madh & Marve**
- **Gorai & Manori**
- **Sion Fort** now counts toward Parel, as on the 1812 survey.

**Topography.** The layers are 10 m contours (labelled every 50 m) and the hillshade. Named hills carry their FABDEM height, for example Jambulmal 480 m, Mama Bhanja 386 m, Mulund Peak 305 m, Neat's Tongue 300 m, Pali Hill 26 m and Mount Mary 22 m. The 30 m grid under-reads narrow summits: Gilbert Hill's basalt column reads only 19 m.

**Natural features:**
- beaches, from Girgaum Chowpatty to Aksa and Manori
- Back Bay, Haji Ali Bay and Mahim Bay
- Malabar Point and Land's End at Bandra
- islets: Oyster Rock, Middle Ground, Cross Island, Butcher Island, Elephanta, and others
- Gilbert Hill, a basalt outcrop
- rock-cut caves older than 1660: Kanheri, Jogeshwari and Elephanta
- rivers and creeks (Mithi, Dahisar, Oshiwara, Manori, Malad), drawn on their modern courses

**Habitat additions:**
- **Moist deciduous forest** covers ground above 80 m: the Salsette and Trombay ranges.
- **Mangrove** is also assigned where mangroves survive today (OSM), but only in calm water (fetch ≤ 2 km). Harbour-front stands such as Cuffe Parade grew up on silt trapped by reclamation, so they are left out.

**Not on the c.1660 map:** Vihar (dammed 1860), Tulsi (1879) and Powai (1891) are reservoirs, so they appear only in a reference layer, switched off. Tulsi isn't named in OSM, so it is missing from that layer.

## Georeferenced: Soviet 1:200,000 sheet E-43-VII, 1954 (Salsette, Trombay, Madh, Gorai)

- **Scan:** `data/raw/historical/salsette_soviet_1954.jpg`, from the Soviet General Staff. It is public domain, via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Salsette_Island_on_Soviet_topographic_map_E-43-VII._1954.jpg). The scan is the eastern part of the sheet, 72°40′–73°00′E, roughly 18°53′–19°20′N.
- **Why this map:** it is surveyed, so its geometry is reliable. Most fill outside the seven islands came after 1960 (Bandra–Kurla, Lokhandwala/Oshiwara, Gorai, Mankhurd), so the sheet still shows Salsette's creeks, tidal flats and coast.
- **Control points:** the 15 intersections of the printed kilometre grid, which is Pulkovo 1942 / Gauss–Krüger zone 13 (EPSG:28413). Eastings 260–280 km and northings 2090–2130 km are each fitted as a straight line from 30–52 samples.
  - The grid agrees with the sheet's own graticule (the 73°00′/19°20′ corner and the 72°45′ tick) to within 50–130 m.
  - An affine fit gives **RMS 48 m**, under two scan pixels.
- **Datum:** the sheet's content was compiled from Survey of India mapping. Matching its sea mask against today's sea gave a best shift of only **60 m** (dx −60, dy +60), which `10_warp_soviet_1954.py` applies.
- **1954 coast:** land is wherever the sheet has no blue sea or tidal-flat tint. Thin strokes over water (labels, roads, rail lines) are removed by an opening of about 100 m. Enclosed water is filled back in as land, so the Vihar, Tulsi and Powai reservoirs count as the valleys they were before damming.
- **How it changes the islands:** outside the seven islands and within the sheet, any ground the sheet shows as sea or tidal flat is not island.
  - Salsette: 328 → 319 km²
  - Trombay: 33 → 29 km²
  - Madh & Marve: 3.7 → 3.3 km²
  - Gorai & Manori: 22.7 → 21.7 km²

## Georeferenced: the 1724 chart (sketch)

- **Scan:** `data/raw/historical/bombay_1724.jpg`, *Map of the Port and Island of Bombay with the adjacent Islands, 1724*. It is a British Library scan via Wikimedia Commons, no restrictions, reprinted in 1894 from a tracing.
- **How it's drawn:** the chart has north to the right, it is a sketch, and it squeezes Salsette to about half its width. An affine fit through 20 named places leaves **2.9 km RMS** (5 km at Bassein).
- **How it's warped:** `scripts/18_georef_1724.py` uses a **thin-plate spline** through the 20 places (`bombay_1724_gcps.csv`). The output, `data/derived/bombay_1724_tps.tif`, lines up at those places and is only indicative between them.
- **What it confirms:**
  - "Iewe" (Juhu) and Versova are separate islands off Salsette, as in the reconstruction.
  - Mar (Marve), Darovy (Dharavi, by Manori) and Manori are separate.
  - Trombay is cut off by a creek, and "The Breach" is open water behind Malabar Hill.
  - Mahim Creek divides Bombay from Salsette.
- **What it can't do:** it is too schematic to reposition the inner channels. `georef_1724_check.png` shows the overlay.

## Georeferenced: Solminihac's plan, c. 1784 (French)

- **Scan:** `data/raw/historical/bombay_1784_solminihac.jpg`, *Plan de l'isle et fort de Bombay avec les isles de Salcette et Trombay* by the chevalier de la Mothe de Solminihac. It is a BnF scan via Wikimedia Commons, public domain, 9,972 × 7,846 px. The plan is drawn with north to the left and carries soundings and a lettered key.
- **Control points:** 11, in `bombay_1784_gcps.csv`:
  - the Sion, Mahim, Worli and Sewri forts
  - Mazagaon
  - the Governor's house at Parel
  - Fort George ("f, fort d'Ongrie": it sits against the town wall, where Fort George was built in 1769, not on Dongri hill)
  - Bombay Castle
  - Cross Island, Malabar Point and Oyster Rock
- **What was left out:** the harbour islands are not to scale ("I. Elephanta" is drawn far too small), so they were not used.
- **Fit:** an affine fit leaves **769 m RMS**. A second-order polynomial does no better on held-out points (about 1.2 km), so `scripts/19_georef_1784.py` uses a thin-plate spline. The output is `data/derived/bombay_1784_tps.tif`.
- **What it shows** (`georef_1784_check.png`):
  - The Great Breach is sealed by a walled line with batteries from Worli to Cumballa, which is the Hornby Vellard (1782–84). The plan therefore dates from just after the closure.
  - The Flats appear as a low basin ringed by the Malabar–Cumballa ridge and the Dongri, Mazagaon and Worli hills, with internal outlines of the former tidal ground. Its shape is similar to the reconstruction's Flats.
  - Colaba and Old Woman's Island are still separate.
- **Effect on the reconstruction:** none. The plan agrees with it, but at about 0.8 km accuracy it cannot reposition the inner channels.

## Known surveys of the islands (for further work)

**Portuguese:**
- **Bocarro and Resende, *Livro das Plantas de Todas as Fortalezas* (1635):** includes a plan of the islands of "Carania e Mombaim" (Karanja and Bombay). [BND Portugal](https://purl.pt/27184), [Wikipedia](https://en.wikipedia.org/wiki/Livro_das_Plantas_de_Todas_as_Fortalezas), [Commons](https://commons.wikimedia.org/wiki/Category:Livro_das_Plantas_de_Todas_as_Fortalezas).
- **António de Mariz Carneiro, *Descripçam … da India* (1639):** includes a map of Sashti (Salsette). On Commons as "Portuguese Map of Sashti, 1639".
- **Not found online:** the 16th-century Portuguese revenue registers (*tombos*) of Bombay and Salsette are cited in the literature, but I found no digitised maps from them.
- **Bocarro's plate, checked and not georeferenced:** it is a bird's-eye painting of Bombay (as one peninsula, with its fort, churches and houses) facing Karanja across the harbour. It shows no other islands, creeks or survey detail, and it could only be pinned at 2–3 points, so it can't inform the channels.
  - The full plate exists only inside BND's whole-atlas scan (https://purl.pt/27184/4, PDF, 143 MB). A small copy is at the [Museu da Língua Portuguesa](https://acervo.museudalinguaportuguesa.org.br/acervos/5809/planta-das-ilhas-de-carania-e-mombaim).
  - The British Library copy cited in *Marg* 48(4), 1997 ("Bombay. By Antonio Bocarro … Pavia, 1646") is the same work. It is Bocarro's *Livro do Estado da India Oriental* (BL Sloane MS 197, 1640–46), with plans by Pedro Barreto de Resende.
  - The India Office holds printed copies of the plans as [IOR/X/413/15-35](https://searcharchives.bl.uk/catalog/040-003454095): no. 24 is "Fortalezas de Mombaim e Ilha de Carania", and no. 19 is "Fortes de Sirgam e de Maim" (Shirgaon and Mahim).
  - The BL describes them as "pictorial plans of Portuguese forts … not drawn to scale", with no digitised image linked.
- **Davies' sketch of Bombay harbour (1626)** is on Commons ("Davies' sketch of Bombay harbour 1626.jpg"). It is a sketch, of the same kind as the 1724 chart.

**British (and French):**
- **Early charts:** John Thornton, *A New Map of the Island of Bombay and Sallset* (c. 1685); the 1724 chart; Barth, *Islands of Bombay and Salsette* (1737, published 1803); and Solminihac's French plan of Bombay, Salsette and Trombay (1784). All are on Commons.
- **Thomas Dickinson's survey (1812–16):** the first instrument survey of Bombay island, at 1 inch to 1,200 yards. It is already georeferenced here.
- **A Salsette survey (1821–28):** listed in the Thana Gazetteer. Col. Jervis's map of 1825 is cited for the west coast being broken into "eight large and four small islands".
- **Laughton's Bombay City (revenue) Survey (1865–72):** a detailed cadastral survey of the whole island. [bombaywiki](https://bombaywiki.with.camp/Laughton_Survey).
- **Survey of India sheets:** Bombay Island and Salsette (1893, 1896), and the *Bombay Guide Map including part of Salsette*, 1:25,000 (1933). [bombaywiki map list](https://bombaywiki.with.camp/Maps_1700_to_1950), [Geographicus](https://www.geographicus.com/P/AntiqueMap/bombay-surveyindia-1933).

## Georeferenced: Dickinson's survey, 1812–16

- **Scan:** `data/raw/historical/bombay_1812-16.jpg`. *The Island of Bombay, reduced from the original survey by Captain Thomas Dickinson, 1812–16*, photozincographed in 1891. It is a British Library scan via [Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Island_of_Bombay_Map_1812-16.jpg), public domain. Red lines on it mark reclamations made 1816–1890.
- **Warped output:** `data/derived/bombay_1812-16_georef.tif` (UTM 43N, 4 m pixels), built by `scripts/07_georeference.py` (run with `scripts/qgis_python.sh`).
- **Control points:** 7, listed in `data/raw/historical/bombay_1812-16_gcps.csv`:
  - Mahim, Sion, Worli and Sewri forts
  - Cross Island
  - Malabar Point
  - Bombay Castle
  - Mahalakshmi was left out because its modern position is only approximate.
- **Fit:** affine (polynomial-1), **RMS 74 m**, every point under 110 m. Scale is 3.66 × 3.73 m per scan pixel with 0.6° rotation, which agrees with the map's own note that its margins are parallel to the true meridian.
- **1812 shoreline:** traced by `scripts/08_trace_1812.py` into the `land_1812` layer of `data/derived/historical_maps.gpkg`. The tracing works like this:
  - Land on the survey is inked (hachures, fields, buildings) and the sea is bare paper, so land is wherever ink density is above 2%. Red reclamation lines are ignored.
  - The gaps are closed and the result is warped with the same affine fit as the scan.
  - It is clipped to modern land, because reclamation only added land, so the 1812 coast can't lie seaward of today's.
  - Protrusions over 1 ha but narrower than about 220 m are removed (labels printed just off the coast), unless a surviving landmark sits on them, as Worli Fort does.
  - Every landmass of 10 ha or more is kept. In 1812 Colaba was still a separate island; the causeway came in 1838.
  - The result: Bombay Island 51.7 km² and Colaba 1.5 km².
- **How it changes the islands:** `03_build_layers.py` removes any part of the seven islands that the survey shows as sea. That takes out post-1812 fill: Back Bay / Marine Drive, Navy Nagar and Cuffe Parade west of Colaba, and the eastern docks. The inner channels keep their elevation-based positions, because the Flats had already been drained by 1812. Salsette and Trombay are not clipped, since the survey doesn't cover them.

## Correcting it against historical maps

1. Download scans, for example:
   - Thomas Dickinson's survey (1812–16)
   - 17th–18th c. plans of Bombay in the British Library (India Office Records)
   - The David Rumsey Map Collection, Old Maps Online
2. Use *Layer → Georeferencer*. Pin each scan to the **Landmarks & control points** layer: Mahim, Worli, Sion and Sewri forts, Mumbadevi, Walkeshwar/Banganga, the Bombay Castle gate and St Thomas Cathedral all still exist. Use a polynomial-1 or thin-plate-spline transform, and save each result into the "Historical maps" group.
3. Toggle **Shoreline at 4 / 5 / 6 m** to see which elevation best matches each map.
4. Edit **Islands (edit me)** with the vertex tool wherever the maps disagree. Where a map and the elevation data conflict, go with the map. For a different shoreline elevation, rerun step 3 with it as the argument, e.g. `... 03_build_layers.py 4.5`.
5. Text sources for checking:
   - J. Gerson da Cunha, *The Origin of Bombay* (1900)
   - S.M. Edwardes, *The Rise of Bombay* (1902) and the *Bombay City Gazetteer* (1909–10)
   - Mariam Dossal, *Imperial Designs and Indian Realities*
   - Dwivedi & Mehrotra, *Bombay: The Cities Within*

## Known problems in this pass

- **Juhu and Versova** may have been separate sandbar islands before the 18th century. The 1954 sheet shows them joined to Salsette, so they are modelled that way; an 18th-century chart such as Solminihac's 1784 plan would be needed to check.
- **Salsette's coast is the 1954 coast.** Creek-margin fill from 1660–1954, such as salt pans and early bunds, is mostly below 5 m and so already counts as water. Anything filled higher than that before 1954 would survive as land.
- **Rivers** follow their modern, partly channelised courses. In the lowlands the Mithi and the others ran through mangrove and tidal creek.

- **Old Woman's Island** is anchored on the modern Colaba market area. Its exact extent needs a historical map.
- **Rice vs palm groves** is decided only by distance to an exposed shore. Records of the oarts (Mahim, Girgaum) and of the rice lands in the Flats should replace this.
- **Strip along the Fort–Dongri harbour shore** is land on the 1812 survey but below 5 m today, so it shows as mudflat rather than island.
- **Old Woman's Island** comes out at 0.24 km². In 1812 it was already joined to Bombay Island, so the survey can't show its original channels.
