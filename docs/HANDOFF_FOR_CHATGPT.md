# Reclaiming Bombay: handoff for ChatGPT

Work from about 8:30 pm on 8 December 2026 to the afternoon of 11 December
2026, done by Claude (Claude Code), with the project owner reviewing every
import until 11 December. On 11 December the owner said "no need to keep
asking permissions" for the Bandra work and the Girgaon fix, which were
imported without a separate review stop.

Updated on 11 December:
- sections 5.12-5.17 and the later rows of section 4 cover the image
  pipeline, the land-use pass and the 1640 foundation;
- sections 5.18-5.20 cover Bandra 1640, the Girgaon, Walkeshwar and Manori
  corrections, and the Bandra hill height;
- section 5.13 covers the final Saturday packs, what is passed to ChatGPT, and
  where the packs are in git.

Updated on 12 December:
- section 11 lists the work done after the eighth push: the local Flux test,
  the timeline maps and site key, the two videos, and the model gaps they
  showed;
- the four Saturday packs were re-checked: all READY, snapshots current, and
  unchanged. Their prompts are the ones to use.

This file is kept in two places with the same content:
`/Users/pravin/projects/bombay_handoff_for_chatgpt_2026-12-10.md` and the
repository copy `docs/HANDOFF_FOR_CHATGPT.md`.

## 1. Where the work is

- Worktree: `/Users/pravin/.codex/worktrees/surface-route-topology/bombay-islands`
- Branch: `feat/regional-settlement-gazetteer`
- **Pushes:** the owner approved nine pushes of this branch, and nothing has
  been merged.
  - The eighth push (11 December) adds this handoff file as
    `docs/HANDOFF_FOR_CHATGPT.md` and the four Saturday view packs under
    `outputs/views/`. For the exact commit, see
    `git log -- docs/HANDOFF_FOR_CHATGPT.md`.
  - The ninth push (12 December) updates this file only (section 11).
  - Before that the branch was at `fa0fd68`.
  - GitHub `origin/main` is still `c8d3bb2`.
- **The working plan** is `docs/PLAN_IMAGE_PIPELINE.md`. It has the steps,
  status table, "Resume here" line, Backlog and Parking lot. Start from it.
- Python for everything: `sh scripts/qgis_python.sh <script>` (QGIS-LTR
  Python). Do not install or replace the geospatial environment.

## 2. The brief this work came from

Codex (ChatGPT) prepared a six-step plan for the project on 8 December:

1. **Map spine.** Codex did this before the period covered here (`51740d0`,
   8 Dec 07:47, "Add historical map and substrate foundations").
2. **Geology and soils.** Codex did this too (`7404a0b`, 8 Dec 07:55,
   "Activate foundational geology in scene pipeline"). Git shows the author
   as Pravin, with no Claude trailer.
3. **Settlement gazetteer.** Claude.
4. **Heritage candidate sites.** Claude.
5. **Transport links.** Claude.
6. **Research-coverage map.** Claude.

After step 6, the owner asked for more: review and import of the map spine,
reading each dated map theme by theme, presence between map sightings,
drawable village envelopes, and dated coastlines.

From the evening of 10 December the owner asked for three more pieces of work:
- **The image-pipeline plan:** seven steps to ready-to-paste view packs for
  the owner's image test on Saturday 12 December (5.12, 5.13).
- **A land-use pass on the dated maps** (5.15).
- **The "1640 foundation":** drawable forms and period sources for the
  earliest snapshot (5.16, 5.17).

The owner put more support for older views on hold in favour of this work.

### Rules from the brief and the owner (still in force)

- Use the existing worktree only. Do not merge into main. Do not push or
  merge without explicit instruction. The owner wants the work kept local so
  ChatGPT can test making images from it.
- Do not manually edit generated GeoPackages. Do not hard-code places,
  viewpoints or ID lists in code.
- Generated images are never evidence.
- Packages move from draft to submitted to validated. Stop for owner review
  before importing; only packages marked `reviewed` or `accepted` are
  imported by the builder.
- Use modern place names. Qualify same-name places by locality (for example
  Dongri, South Mumbai versus Dongri, Uttan).
- A koliwada is part of its village. Bandra is one broad area.
- Views select by location.
- Any place mentioned in a request or visible in a sightline gets a research
  audit (`MAKING_IMAGES.md` §6).
- The Princeton 1932 scan is in copyright: never redistribute its pixels.
- When the owner is "just having a discussion", take no action.
- A view request for a place triggers research into that place's evidence
  gaps.
- Downloading any file needs the owner's explicit permission. Raw scans go
  in `data/raw/historical/`; only files at the top level of that folder are
  ignored by git.
- Teixeira's thesis (2010) has not had its rights reviewed. Use facts and
  page references only, and never store or redistribute the PDF.
- **Research-gap acceptances** live in `config/view_acceptances/<view-id>.csv`.
  - Only the owner writes them, or Claude on the owner's explicit
    instruction.
  - Each file applies to its own view only.
- **Plan rules** (`docs/PLAN_IMAGE_PIPELINE.md`):
  - one step at a time;
  - tests are written before the code they check;
  - thresholds live in data files;
  - plan changes are agreed and logged;
  - the status table and "Resume here" line are updated every session;
  - new findings go to the Parking lot.

## 3. How the project fits together

- **Evidence chain:** source, then claim, then reviewed model decision, then
  dated snapshot, then scene, then image.
- **Contribution packages** live in `contributions/<id>/`: `manifest.json`,
  `sources.csv`, `claims.csv`, `features.geojson`, `states.csv`,
  `model_decisions.csv`, optional `feature_identities.csv`, `names.csv`,
  `README.md`. Validate with `scripts/validate_contribution.py <package>`.
- **Builder:** `scripts/build_canonical_model.py` writes
  `data/build/historical_model.gpkg` and a dated snapshot in
  `data/build/snapshots/bombay_<year>.gpkg`. Build the other years first
  (`--year 1675`, `1850`, `1879`, `1932`, each with `--snapshot`), then the
  default (1640) last.
- **Dated land cover:** polygon states that carry `landcover_override_class`
  and no ground change replace the land cover on dated dry land for their
  years (`apply_dated_landcover`).
- **Evidence in every render layer:** the selected state's ID, status,
  evidence class, confidence and contribution reach every render layer and
  the view manifest.
- **State selection:** a snapshot takes, for each feature, the state with the
  highest `model_priority` valid in that year (ties broken by state ID). A
  status starting "absent" removes the feature.
- **Surface:** every snapshot starts from the 1640 environmental base
  (`surface_1640`: dry land, intertidal, permanent water, creek). Dated
  polygon or line states that carry `surface_override_class` change it for
  their years. The dated coastlines below use this mechanism.
- **Render layers in each snapshot:**
  - `render_landmarks`: landmark points with height and footprint fields.
  - `render_settlements`: settlement polygons with typical and maximum
    height, visual notes and negative constraints.
  - `render_linear_features`: routes, waterways and other lines.
- **Camera plates for images:** `scripts/42_camera_space_guardrails.py
  --latitude --longitude --bearing --fov --year --snapshot` writes geometry,
  construction and combined control plates, masks for each class, and a
  manifest of what is in and out of frame for any position and year.
- **One command per view:** `scripts/make_view.py --at <place> --toward
  <place or bearing> --year <year> [--fov] [--aspect-ratio] [--from-water]
  [--id] [--request]`. It:
  1. resolves place names, refusing an ambiguous one;
  2. rebuilds a stale snapshot;
  3. runs the guardrails, the research audit (`audit_view_coverage.py`) and
     the gate (`view_gate_record.py`);
  4. writes `outputs/views/<view-id>/` with `PASTE_INTO_CHATGPT.md`.

  `outputs/` is ignored by git, so the packs exist only on this machine.
- **After every import:** run these checks.
  - `validate_canonical_migration.py`
  - `validate_scene_migration.py`
  - `clean_room_test.py`
  - `build_research_coverage.py`
- **Tracked summaries:** the builder overwrites them in `migration/`. After
  trial builds, run `git checkout -- migration/`.
- **Trial imports:**
  1. Set the manifest status to reviewed.
  2. Build into `data/build/trial/`.
  3. Inspect the result.
  4. Set the status back.
  5. Delete `data/build/trial`.

## 4. Commits, in order

All on the branch above; all author "Pravin" (local git identity), most with
a Claude co-author trailer.

| Commit | Time | What |
|---|---|---|
| `906e8db` | 8 Dec 21:56 | Settlement gazetteer added (validated, not imported) |
| `d2651e9` | 8 Dec 22:03 | Gazetteer reviewed and imported; settlement presence made evidence-based (builder change) |
| `12476e5` | 8 Dec 22:20 | 1640 settlement presence states |
| `e619b94` | 8 Dec 22:44 | Heritage and archaeological candidate sites |
| `8d3bf29` | 9 Dec 07:34 | Transport links dated by maps |
| `176bc57` | 9 Dec 08:11 | Research-coverage map |
| `c686d63` | 9 Dec 19:31 | Map spine reviewed and imported, with an independent accuracy check |
| `660fa7e` | 9 Dec 19:52 | Haji Ali Dargah moved to its islet |
| `959a79c` | 9 Dec 20:17 | Reading of the 1812-16 survey |
| `c9bb732` | 9 Dec 20:35 | Reading of the 1879 Admiralty chart |
| `6cfa5cb` | 9 Dec 21:18 | Reading of the 1932 guide map (Princeton scan, re-georeferenced) |
| `8e76572` | 9 Dec 21:37 | 1954 AMS inset re-georeferenced and read |
| `86823b3` | 9 Dec 21:45 | Kolivery, Kurmuri and Halpada identified |
| `af31d4d` | 10 Dec 07:14 | Reading of the Salsette manuscript map (c.1805-1820) |
| `1fd20a4` | 10 Dec 07:36 | Presence between dated map sightings |
| `02ff687` | 10 Dec 18:27 | Village envelopes; coastlines from the 1932 and 1954 maps |
| `291b46f` | 10 Dec 18:44 | Hand-traced 1816 coastline |
| `c6c8660` | 10 Dec 19:08 | Hand-traced 1879 coastline; 1816 land ends 1878 (first push) |
| `5c03401` | 10 Dec 19:46 | Image-pipeline plan |
| `0378e8a` | 10 Dec 19:51 | Plan step 1: evidence class and confidence in snapshots and view manifests |
| `bea232e` | 10 Dec 20:04 | Plan step 2: research audit for each view |
| `415e268` | 10 Dec 20:15 | Plan step 3: pre-generation gate and output record |
| `a106d17` | 10 Dec 20:27 | Plan step 4: natural-surface plate (fixed palette, masks, legend) |
| `04a0b5e` | 10 Dec 20:47 | Plan step 5: `make_view.py`, one command per view |
| `125d4ba` | 10 Dec 20:59 | 2:1 frames; Mount Mary 1850 acceptances |
| `90c9283` | 10 Dec 21:02 | Bandra East far-band gaps accepted for Mount Mary 1850 only |
| `f5e249e` | 10 Dec 21:28 | Topology check scoped to each view's frame; whole map audited at build |
| `a84f1d2` | 10 Dec 21:31 | Bandra shore added to the 1879 coastline at the Mahim causeway |
| `da5660d` | 10 Dec 21:34 | Plan: Bandra shore 1853-1878 inference in the backlog |
| `31c5b3b` | 10 Dec 21:41 | Plan: Malabar Hill camera moved to the east brow |
| `279d0b0` | 10 Dec 22:12 | Santa Ana 1675-1700 form imported; boat camera (`--from-water`) |
| `59d2ea7` | 10 Dec 22:34 | Audit: open water never asks for land evidence; coverage counts dated coastlines (fixes a crash) |
| `aa6ecc7` | 10 Dec 22:48 | Step 6 done: Bandra 1661-1700 research imported; four Saturday packs READY (second push) |
| `98e8f42` | 11 Dec 05:43 | Land-use pass L1-L2: dated land cover in the builder; colour extraction script |
| `b2b2937` | 11 Dec 05:51 | 1932 land use imported |
| `169d675` | 11 Dec 06:05 | F1: general settlement-envelope script |
| `216e86a` | 11 Dec 06:09 | F1: drawable forms for 1600-1700 settlements |
| `a595363` | 11 Dec 06:35 | F2: landmark forms for 1600-1700; Bombaim manor duplicate merged |
| `138475b` | 11 Dec 06:56 | F3: drawable 1600-1700 paths (Bandra routes) |
| `b2486d4` | 11 Dec 07:17 | F4: period sources for 1640 (Bocarro 1634, 1626 raid, 1639 map) |
| `0fa2f7f` | 11 Dec 07:39 | Teixeira 1575-1665 evidence; manor gun platform; no-fortress constraint |
| `bb53186` | 11 Dec 07:43 | Plan: F4 follow-ups and the missing code-review item (third push) |
| `01d41d9` | 11 Dec | Bandra 1640: rock shore and documented sites corrected; dated village, shore and terrain evidence (fourth push) |
| `bb26a58` | 11 Dec | Girgaon point and envelope moved out of Back Bay (fifth push) |
| `a6adbec` | 11 Dec | Walkeshwar and Manori points and envelopes moved onto dry land (sixth push) |
| `60eeb3e` | 11 Dec | Bandra hill raised to 150 ft (1500-1700); cameras on corrected terrain (seventh push) |
| `fa0fd68` | 11 Dec | Hill correction limited to 1500-1700; Mount Mary 1850 keeps 33.7 m (seventh push) |

## 5. What each piece did

### 5.1 Settlement gazetteer (`regional-settlement-gazetteer`)

- 104 settlement identities from the 84 pilot records and later packages.
  Each identity has a modern name and a modern area.
- Source names, dates, coordinates and uncertainty are kept. Later and modern
  points are dated attestations and are never preferred for earlier
  snapshots.
- Koliwadas and Mora Gaon are `part_of` their villages. Bandra is one area.
  Kolbhat is recorded as the historical name of Colaba.
- Same-name places are separated by locality (Versova/Varsova, Dongri, Vashi,
  Diva), checked against OpenStreetMap.

**Builder change** (`scripts/build_canonical_model.py`):
- Pilot settlement states start at the date their source attests, not a
  default 1600-1700. A settlement appears in a snapshot only through a dated
  state; its point remains usable as a location.
- The builder reads `feature_identities.csv`, `names.csv` and
  `feature_aliases.csv`.

### 5.2 1640 settlement presence (`settlement-presence-review`)

- 34 settlements have dated 1640 presence, from eyewitness accounts,
  landmarks, Gazetteer histories and Teixeira's 1535-1550 revenue tables and
  concordance.
- Strongly inferred: Mahim and Mazagaon (high); Parel, Worli, Chembur, Anik,
  Deonar, Trombay, Marol, Kurla and Manori (medium).
- Plausible: Sion and Versova (medium); 16 places from the Portuguese-period
  concordance (low).
- 61 places known only from 1812 or modern records stay out of 1640.

### 5.3 Heritage candidates (`heritage-candidate-sites`)

- 39 candidates:
  - 30 listed sites that exist today: 10 ASI national monuments checked
    against the April 2025 ASI list, 8 state-protected, plus
    Portuguese-heritage, railway, Gandhi and World Heritage designations.
  - 9 lost or altered sites from Gazetteer narratives, for example the
    Esperança church, the Juma mosques demolished 1750-70, Raghunathrao's
    tower and the Mulgaon Buddhist cistern.
- Modern locations only; candidates enter no snapshot until their dates have
  evidence.

### 5.4 Transport links (`dated-map-transport-links`)

- 10 links on Bombay island, each present only between the first and last
  dated map that shows it:
  - five roads, drawn schematically from node to node;
  - the Sion Causeway, Hornby Vellard and Colaba Causeway, traced;
  - the Central and Western Railway lines, traced on the 1879 chart.
- Map attestations for the Mahim causeway and an 1816 state for the
  Bandra-Mahim ferry.

### 5.5 Research-coverage map

- New scripts:
  - `scripts/build_research_coverage.py`: the coverage map.
  - `scripts/50_get_modern_localities.py`: freezes the OSM locality points
    used as cells (2026-12-09).
- It scores 152 modern localities for six themes across eight periods.
- Output: `docs/research_coverage/` (report and two grid images).
- It also lists features drawn in the 1640 and 1850 snapshots whose locality
  has no documented evidence for that period.
- Later change: features bracketed by two dated map sightings are not listed
  as weak.

### 5.6 Map spine reviewed, and the maps' accuracy

| Map | Source | Placement accuracy |
|---|---|---|
| Dickinson survey, 1812-16 (1893 reprint) | HMAP-S001 | Spine: about 100 m south, about 400 m north |
| Admiralty chart 2621 (1864, corrected to 1879) | HMAP-S002 | Spine: 60-270 m |
| Survey of India Bombay Guide Map (Princeton scan j9602243j; content 1923 with additions to 1932) | HMAP-S003 | Re-fitted by Claude: 21 controls, 44 m RMS |
| AMS NE43-1 Bombay and Vicinity inset, 1954 | HMAP-S004 | First fit failed (450-700 m). Re-fitted by Claude: 11 controls, about 153 m; generalised drawing, so about 250 m |

- Georeferenced rasters: `data/derived/bombay_1812-16_georef.tif`,
  `bombay_harbour_admiralty_1879_georef.tif`,
  `bombay_guide_1933_princeton_georef.tif` (north-up, 1.6 m) and
  `ams_ne43-1_bombay_vicinity_1954_georef.tif` (5 m). The failed 1954 file is
  kept as `..._georef_failed_2026-12-07.tif`.
- Control and check points: `contributions/historical-map-spine/control_points/`
  and `check_points.csv`.

### 5.7 Haji Ali correction (`landmark-location-corrections`)

The dargah point moves to its islet (OSM node 674769829, confirmed on the
1932 map). The old pilot point, about 570 m south, is kept as non-preferred.

### 5.8 Map readings (one package per map)

Every model feature on each map was checked and recorded as a claim dated to
that map. Each check is shown, shown as its site, not shown, not legible, or
outside the map. New labelled features get a state for that map year only.

| Package | Claims | New features |
|---|---|---|
| `dated-map-reading-1812-16` (dated 1816) | 86 | 36 |
| `dated-map-reading-1879` | 111 | 28 |
| `dated-map-reading-1933` (dated 1932) | 193 | 74 |
| `dated-map-reading-1954` | 40 | Mahim Bay |
| `dated-map-reading-salsette-c1810` | 37 places observed, 6 connectivity claims | 35 places, no points |

Notes on individual maps:
- **1879:** first dated checks for Bandra, Khar, Santacruz, Kalina, Kurla,
  Chembur and Trombay.
- **Salsette manuscript (c.1805-1820):** this is the owner's copy, the only
  one, with unknown provenance. It is used only for names, church crosses,
  forts and island connectivity. Owner instruction: do not use it for
  coastlines or positions. Its 35 new places are mostly in north Salsette and
  Thane.

**Owner decisions during the readings:**
- Koley Kullian / Kole Kalyan is Kalina.
- Use the 1932 labels.
- Keep the 1932 Fort George label alongside the earlier map positions.
- Man Budruk and Mankhurd stay separate.
- Kolivery is part of Kalina.
- Kurmuri is probably Kurla Christian Village, and Halpada probably Hall
  Village, Kurla.

### 5.9 Presence between map sightings (`map-bracketed-presence`)

- New script: `scripts/build_map_presence_bridges.py`.
- **How it bridges:**
  - A feature seen on two dated maps is taken as present between them
    (status `present_inferred`, evidence class `strongly_inferred`, priority
    10).
  - It fills only years that have no existing state.
  - A bridge breaks where a map in between records the feature as not shown,
    or where an absence state overlaps.
- **Result:**
  - 170 pairs: 123 bridged, 43 already covered, 4 with no gap.
  - 124 states on 92 features.
  - The 1850 snapshot's located features rose from 35 to 79.
- Output: `states.csv`, `model_decisions.csv` and `bridges.csv`.
- Rerun after any change to a map reading.

### 5.10 Village envelopes for bridged settlements (`bridged-settlement-envelopes`)

- New script: `scripts/build_bridged_settlement_envelopes.py`. Its owner
  table is `render_classes.csv`.
- **15 rural villages** get a 150 m circle around the village point:
  - Borla, Ghatkopar, Juhu, Kalina, Kirol (Ghatkopar), Mandala, Maravli,
    Saki, Vile Parle, Wadavli, Sion Koliwada, Madli, Mhatar and Shambhu
    Mahadev Pakhadis, and Nowa Pada (Worli).
  - Form: low tiled and thatched roofs among palms and fields; typical height
    3.5 m, maximum 7 m.
  - Copied at class level from the reviewed c.1850 Bandra and Mahim
    envelopes.
  - Evidence class plausible, confidence low.
- **Not drawn:**
  - Bombay town, Byculla, Chinchpokli, Ghorupdeo and Kamathipura
    (urbanising, so a village form would misrepresent them).
  - The bridged landmarks: Back Bay burial grounds, the Castle, manor house
    sites, the dockyard, the old Byculla race course, Carnac Bunder, the
    Colaba lighthouse, the Custom House, Fort George, Mahalakshmi temple,
    Mazagaon docks, Riwa, Sewri and Worli forts, St Thomas Cathedral, Tank
    Bunder and the Trombay church.
  - These need research into their form first.
- Result: drawable settlements in 1850 rose from 2 to 17.

### 5.11 Dated coastlines

New script: `scripts/build_dated_shorelines.py`. It has two methods.

**Colour method (1932 and 1954).** It classifies map pixels as water, marsh
or land by the map's own colours. The rules are in `shoreline_sources.csv`.
- **1932:** the sea tint, plus a marsh rule (density of blue tufts).
- **1954:** the blue fill.
- Printed frames and panels are masked (`sheet_masks.geojson`). Frames are
  fitted from the printed border lines.

**Traced method (1816 and 1879).** It reads a hand trace in raw-scan pixels
and the map's own identified control points, and places the trace by an
affine fit.

**Filters for both methods:**
- Ground must still be land today. Land is taken to be the left side of the
  OSM coastline, `data/derived/modern_osm_coastline.gpkg`.
- Areas must be at least 40 m wide and 5000 m², and must touch base land.
- Marsh stays marsh.
- A map without a marsh rule (1954) converts marsh or salt pans only where
  the 1932 map shows land.
- Another package's override is left alone only if it lasts the whole period.
- Land from an earlier dated map is never treated as protected.

**Output:**
- One feature per map, with shore type `mapped_shore`.
- `land_components.csv`.
- `water_on_base_land.csv`: places where a map shows water on 1640 land. For
  review only; not applied.

| Package | Valid | Land added over the 1640 base | Placement |
|---|---|---|---|
| `dated-shorelines-1816` (prefix DSL16) | 1816-1878 | 25 areas, 17.2 km², mostly the Flats ("Rice Grounds", rice-field cover) | 10 controls, 81 m RMS, leave-one-out 106 m |
| `dated-shorelines-1879` (DSL79) | 1879-1931 | 25 areas, 18.7 km²; +1.6 km² on 1816 (Mazagaon-Elphinstone reclamation, Prince's Dock, Mody Bay, Old Woman's Island piers) | 9 controls, 61 m RMS, leave-one-out 96 m |
| `dated-shorelines` (DSL), 1932 | 1932-1953, and outside the 1954 frame after that | 97 areas, 40.9 km² (the Flats, Colaba, Back Bay strip, docks, Port Trust shore, Mahim, creek edges at Kurla and Trombay) | 44 m |
| `dated-shorelines` (DSL), 1954 | 1954 onward | 24 areas, 34.7 km², including Back Bay "Under Reclamation" | about 160 m |

- **1816 check:** the traced island is 49.3 km². The survey's own note says
  "Area 20 square miles", which is 51.8 km².
- **1879 trace:** made by projecting the 1816 outline through both fits. It
  landed on the 1879 coast almost everywhere, which independently checks both
  fits. It was then redrawn only where the chart differs.
- **Control sites:**
  - 1816: Riwa, Sion, Mahim, Worli and Sewri forts, Fort George, St Thomas
    Cathedral, Mahalakshmi temple, Malabar Point and Cross Island.
  - 1879: Sion, Mahim, Worli and Sewri forts, Mahalakshmi temple, Banganga
    tank, Malabar Point, Cross Island and Bombay Castle.
  - Riwa was dropped on 1879 because a windmill symbol beside it makes the
    fort ambiguous.
- **Validator fix:** `scripts/validate_canonical_migration.py` now unwraps
  single-part multi-geometries before its exact comparison, because one
  multi-part polygon makes GeoPackage store the whole layer as multi-part.

**Result:** Bombay island now has a dated coastline for every period: the
1640 base, then 1816, 1879, 1932 and 1954. North Salsette (Borivali, Gorai,
north Thane creek) still uses the 1640 base in all years, except within the
1932 map's frame.

Later fix (`a84f1d2`, owner-approved): a second 1879 outline traces the
Bandra shore along the north side of Mahim Bay (+0.34 km²). It brings the
causeway's Bandra end to within 7 m of dated land, so the 1879 whole-map
topology audit passes. 1853-1878 still has no source for that shore; an
inference is in the Backlog.

### 5.12 The image-pipeline plan, Steps 1-5 (`docs/PLAN_IMAGE_PIPELINE.md`)

These steps close the gaps that `MAKING_IMAGES.md` lists for making images.
Each step's test was written before its code, and all the tests pass.

1. **Evidence in the manifest.** Every camera target and dated line carries
   its evidence class, confidence, state ID, contribution and form evidence.
   The gate fails a view if an in-frame feature has no evidence class.
2. **Research audit for each view** (`audit_view_coverage.py`).
   - It takes each pixel's ground, then its distance band and modern
     locality, then that locality's coverage for the period.
   - Each locality, band and theme gets `pass`, `warning` or
     `research_required`. The rules are in `config/view_audit_rules.csv`.
   - Open water asks only for coast evidence (owner decision).
3. **Gate and output record** (`view_gate_record.py`).
   - `research_required` in a significant area fails the view unless the
     owner accepts it in writing; an accepted gap gives `warning`.
   - It writes `render_record.json` with every field of the "Required output
     record" (`MAKING_IMAGES.md` §9).
4. **Natural-surface plate.** Fixed colours from
   `config/natural_surface_palette.csv`, cover shown on tidal ground, a mask
   per cover class, and a legend.
5. **`make_view.py`.** One command from place, direction and year to a pack
   (section 3).

Later changes:
- The default frame is 2:1 panoramic (owner).
- Each view's topology check covers only its frame (±10°) and 1 km around
  the camera. The whole map is audited at build, stored in
  `snapshot_topology_audit`, and reported by the gate as a warning.
- A camera may be deliberately on water (`--from-water`).
- A NOT READY paste file names the checks that failed.

### 5.13 Saturday view packs (Step 6, done; Step 7 is the owner's test)

All four are READY with gate `warning`. Every open research gap is accepted
in writing for its own view. All four were last rebuilt on 11 December from
the current snapshots, and each `render_record.json` records the snapshot
checksum and git commit it was built from. Since 11 December the packs are
also in git: they were force-added under `outputs/views/<view-id>/` (the
rest of `outputs/` stays ignored).

| View ID | Camera (lon, lat, bearing, FOV) | Observer height | Open gaps (all accepted) |
|---|---|---|---|
| `mount-mary-mahim-1850` | 72.82251, 19.04693; 102°; 62° | 33.7 m | 14 |
| `santa-ana-from-creek-1675` | 72.84045, 19.05126; 308°; 66° (boat) | 1.65 m | none |
| `malabar-hill-brow-across-back-bay-1640` | 72.80593, 18.95612; 116.8°; 60° | 48.3 m | 28 |
| `ghatkopar-to-trombay-hill-1850` | 72.901, 19.0843; 173.85°; 60° | 14.2 m | 21 |

To rebuild a pack, run `make_view.py` with these values, for example
`sh scripts/qgis_python.sh scripts/make_view.py --at 19.0469307,72.8225061
--toward 102 --year 1850 --fov 62 --id mount-mary-mahim-1850 --request
"..."` (add `--from-water` for Santa Ana).

**What a pack gives ChatGPT:**
- **Three control images, in this order:**
  1. Geometry control: land, water, tidal ground, landmasses, skyline.
  2. Natural surface: land cover in fixed colours.
  3. Dated construction: roads, paths, causeways, registered structures.

  The combined and annotated images are for checking only.
- **One prompt** (`PASTE_INTO_CHATGPT.md`, about 13 KB) containing:
  - the camera;
  - the order to build the scene in (geography first);
  - water and land distances at left, centre and right;
  - a closed landmark list, each landmark with its screen position,
    distance, pixel-size limit and detail level;
  - settlement rules;
  - rejection rules;
  - an evidence table;
  - the land-cover legend.

  A final section lists the accepted gaps; it is for the owner, not
  ChatGPT.
- **After ChatGPT:** its picture is an unlocked texture source. It should
  then go through `scripts/44_geometry_locked_compositor.py` before review.

**Known weakness** (discussed 11 December; the owner said "not now"):
- ChatGPT's image model treats control images as loose references and acts
  on only part of a long prompt.
- Options for later:
  - depth and segmentation conditioning with an open model (ControlNet),
    using the pack's existing `ground_distance_m.png` and class masks;
  - a 3D render restyled by AI;
  - a short prompt with one combined guide image, compared against the long
    pack on one view.

- **Skipped:**
  - Sewri Fort 1932: the Port Trust docks aren't modelled.
  - Malabar Hill 1879: the town across the bay hasn't been researched.
- **Kept until after Saturday:** the audit thresholds, and one acceptance row
  per locality, band and theme.
- **Step 7:** the owner pastes each `PASTE_INTO_CHATGPT.md` into ChatGPT,
  with its images in the listed order. The owner then records the unlocked
  and geometry-locked renders and their review in `render_record.json`.
- **Packs rebuilt after later imports, still READY:**
  - All four rebuilt on 11 December after the Bandra, Girgaon, Walkeshwar,
    Manori and Bandra hill changes. Mount Mary's gaps fell from 17 to 14,
    and Malabar Hill's from 29 to 28.
  - Santa Ana 1675 after F3: five Bandra paths in view.
  - Malabar Hill 1640 after F1, F2 and the gun platform: it now shows
    Girgaon, Cavel and Bombay town; the stone elephant of Elephanta is
    recorded but hidden by terrain, and the gun platform is a sub-visual
    trace at 4.4 km.

### 5.14 Santa Ana and Bandra 1661-1700

- **`santa-ana-form-1675`:**
  - Santa Ana's form comes from a 1718 pen-and-ink sketch by Diogo de Matos
    (the owner's photograph of a printed reproduction; the book isn't
    identified), used where Fryer's 1675 account agrees (strongly inferred).
  - The two towers and the baroque front are plausible only.
  - A 1675-1700 landing state adds building heights.
- **`bandra-1675-gap-research`:** Thornton's 1685 chart, downloaded with the
  owner's permission, read at the Bandra landing:
  - a walled, battlemented "Bandura";
  - 3-4.5 fathoms by the Bandra bank;
  - Mahim fort and palms.

  The 1660s evidence for Bandra's agriculture and houses is credited to
  Bandra.

### 5.15 Land-use pass (L1-L2 done; L3 deferred)

- **L1:** the builder applies dated land cover, and the palette gains
  built_up, wooded, gardens_and_cultivation and open_ground.
- **L2, `dated-land-use-1932`:** `build_dated_land_use.py` classifies the
  1932 Guide Map by its legend colours. The rules, precedence, dominance and
  clipping to dated dry land are package data.

  | Class | Area |
  |---|---|
  | built-up | 7.1 km² |
  | gardens and cultivation | 5.1 km² |
  | wooded | 42.3 km² |
  | marsh | 6.7 km² |
  | open ground | 86.8 km² |

  Valid 1932-1953. Localities with no 1900-1954 land-use evidence fell from
  138 to 74.
- **Rule for older years (L6, owner):** never copy later land use backwards.
  Bridge between two dated sources, and use the 1640 base and written
  evidence before the earliest map.
- **Deferred by the owner:** L3 (1954 built-up), L4 (1879 and 1816 by hand)
  and L6.

### 5.16 The 1640 foundation, F1-F3 (drawable forms)

- **F1, `settlement-forms-1640`:** `build_settlement_envelopes.py` draws
  class-level envelopes for settlements known only as points. Presence keeps
  its own evidence; the form is plausible.

  | Class | Radius | Count |
  |---|---|---|
  | small town (Bombay town, Mahim) | 300 m | 2 |
  | village | 150 m | 21 |
  | koliwada | 100 m | 7 |

  The 1640 snapshot draws 37 settlement areas instead of 7.
- **F2, `landmark-forms-1640`:** Elephanta Great Cave, a new stone elephant
  of Elephanta, and the Kanheri and Jogeshwari caves, drawn for 1600-1700.
  - Sources: the 1882 Thana Gazetteer and Fergusson & Burgess (1880), with
    the period accounts they translate.
  - Garcia da Orta's manor is merged into the Bombaim manor (same building,
    53 m apart).
  - Not drawn: Haji Ali, Mumbadevi, the Walkeshwar customs post.
  - The 1640 snapshot draws 16 landmarks.
- **F3, `route-forms-1640`:** the six Bandra pilot routes drawn as earth
  tracks.
  - The Land's End to Mount Mary garrison track is 2 m wide, strongly
    inferred.
  - The five field and shore paths are 1.5 m wide, plausible.
  - The Bandra-Mahim ferry isn't drawn as a line (it would read as a
    causeway).

### 5.17 The 1640 foundation, F4 (period sources) and follow-ups

- **`period-sources-1640`** (evidence only):
  - Bocarro (1634), read through da Cunha's *Origin of Bombay* (1900):
    - Bombay had 11 casados and 70 musketeers;
    - a two-gun shore platform stood beside the manor, without a garrison;
    - the islet Candil (Colaba) and an 8-fathom channel.
  - The English journals of the 1626 raid: the Great House was a warehouse,
    priory and fort, and was burnt.
  - The 1618 hurricane.
  - Linhares on Jesuit Bandora.
  - The 1639 Carneiro map of Salsette: BANDORA, plus two unverified leads.
- **`teixeira-bacaim-1600-1665`** (evidence only; the owner's copy of the
  thesis and its annexes):
  - the 1626 raid from the Portuguese side;
  - from 1588 the leaseholder, not the Crown, manned Bombay's defence;
  - the 1632-36 plans to fortify the harbour mouth were abandoned;
  - Bandra's fort (10-12 soldiers in 1575, about 20 in 1613-15);
  - the Franciscan churches at Mazagaon (1585-95) and Dadar (1603-10);
  - the Mahim custom house still working in the 1630s.
- **`manor-gun-platform-1634`:** the platform drawn for 1600-1660, 8 m with
  two iron guns. It is placed on the 1640 shore nearest the manor, with an
  uncertainty of 150 m. The 1640 snapshot draws 17 landmarks.
- **`manor-constraints-1640`:** the manor's 1640-1660 state now excludes any
  harbour fortress, bar batteries or bastioned sea walls.
- **Bandra is the opposite case.** It was fortified in 1640: the fort next to
  the Jesuit house, Santa Ana's bastions, and the Castella de Aguada
  (inscription dated 1640).

### 5.18 Bandra 1640: shoreline, villages, land use, shore and terrain

- **`bandra-shore-1640`** is made by the new
  `scripts/build_documented_dry_sites.py`, whose rule tables are package
  data. The 1640 base's 30 m grid had put four documented sites in the
  water:
  - the Castella de Aguada, 64 m into the reef;
  - the upper lookout tower, 23 m;
  - Mahim fort, 20 m;
  - Santa Ana, 108 m into the creek.

  It adds 10.2 ha of dry ground:
  - rock under the two forts and the tower;
  - the Bandra basalt shore that is land today, outside modern fill;
  - a platform joining Santa Ana to the Bandra shore (1600-1852).
- **Silent bug found:** the pilot's own Santa Ana correction (BM_SF01) never
  applied. It stores `surface_class`, and the builder reads only
  `surface_override_class`.
- **Validator change:** `validate_canonical_migration.py` used to require
  the 1640 ground to match the pilot exactly. It now allows dated
  corrections and checks every other base row against the pilot (test
  written first).
- **`bandra-evidence-1640`:**
  - **Teixeira's annex, read from the page images.** A name spanning
    several columns appears in each of those sources.
    - Pali and Chimbai (as "Sanvarpale") were leased in 1554, 1557 and
      1571, and both appear in the 1727-30 Tombo. Pali is upgraded to
      strongly inferred.
    - Ranwar and Danda appear only in the Tombo and stay plausible.
  - **The 1882 Thana Gazetteer (Bandra, pp. 15-28):**
    - Bandra's ten villages; Khar, Waroda, Kantwadi, Mala, Sherly-Rajan and
      Naupada have no earlier record and are not drawn in 1640;
    - Jesuit farms about 1620;
    - St Andrew's 1575, St Anne's college about 1620, Mount Mary and the
      Agoada about 1640;
    - Bandra Point rocks, and a hill of about 150 ft.
  - **Shore check:** the 1932 map's rocks, sand and mangrove agree with the
    1640 shore types.
  - **Base heights corrected:** the Castella from 0 to 4.9 m, Mahim fort
    from -1 to 7.7 m.
  - **Recorded, not applied:** the 1882 "rocky, rather bare" western slope.
    The hill height was applied later (5.20).
- **Packs:** Santa Ana 1675, Malabar Hill 1640 and Mount Mary 1850 were
  rebuilt and are still READY. Mount Mary now has 14 gaps instead of 17.

### 5.19 Girgaon, Walkeshwar and Manori corrections (`settlement-location-corrections`)

- **The problem:** Girgaon's inherited point (72.80897 E, 18.9519 N) came
  from the 1812-16 survey label, whose georeference is 100-400 m off. It lay
  about 200 m out in Back Bay, so the 1640 envelope was entirely in the
  water.
- **The fix:** the point and the F1 envelope move to the OpenStreetMap
  Girgaon centre (72.81791 E, 18.95432 N; uncertainty 400 m), which the
  1932 map confirms is on land.
- **Method:** the same as the Haji Ali correction. The correction reuses
  the old external IDs (ST0011, SF16-G017) and is marked preferred, so the
  builder demotes the old geometries.
- **Result:** the envelope is 90% on 1640 dry land, and the topology
  warning is cleared.
- **Walkeshwar** (same package, later commit):
  - The point was copied from the 1812-16 survey and lay about 600 m out
    to sea west of Malabar Hill.
  - It now sits between the Banganga tank and the Walkeshwar temple
    (uncertainty 250 m). 74% of its envelope is on 1640 dry land.
- **Manori** (same package, later commit):
  - The point is today's OSM village, at a narrow neck where the 1640 base
    draws the creek mouth wider, so its 100 m circle fell in the water.
  - It is now centred on the nearest 1640 dry land on the Manori side,
    moved inland by the radius (149 m from the OSM point; uncertainty
    200 m). 96% of its envelope is on dry land.
- **Result:** the 1640 and 1675 whole-map topology audits pass with no
  warnings.

### 5.20 Bandra hill height (`bandra-hill-terrain`)

- **Sources:**
  - The 1882 Gazetteer gives about 150 ft (46 m).
  - The bare-earth model gives 32.1 m at the Mount Mary crest.
  - Wikipedia gives "about 80 metres", uncited, so it is recorded as a lead
    and not used.
  - OpenStreetMap and Wikidata have no height.
- **Decision (owner):** use the higher, recorded height.
- **The correction:**
  - The hill above 10 m (47.7 ha) is stretched linearly so its crest reaches
    46 m for 1500-1700. Ground at or below 10 m does not move. Later years
    keep the bare-earth hill, so the Mount Mary 1850 baseline view keeps its
    calibrated 33.7 m camera (owner).
  - This uses the new dated-terrain method `stretch_crest` in
    `42_camera_space_guardrails.py` (test written first).
  - A camera whose ground height comes from the elevation model now stands
    on the corrected terrain.
  - The Mount Mary chapel's base rises to 41.0 m for 1570-1700. Its c.1850
    base is unchanged.
- **Effect on the Saturday packs:** none in the end.
  - With the hill raised in every year, the Mount Mary 1850 camera rose to
    47.7 m and saw two new far gaps (Anushakti Nagar).
  - The owner then chose to keep that view at 33.7 m, so the correction was
    limited to 1500-1700.
  - All four packs are READY.

## 6. Scripts written or changed in the repository

| Script | Status | Purpose |
|---|---|---|
| `scripts/build_canonical_model.py` | changed (`d2651e9`) | Evidence-dated settlement states; reads identity, name and alias files |
| `scripts/build_research_coverage.py` | new (`176bc57`), changed (`1fd20a4`) | Coverage map; skips bridged features |
| `scripts/50_get_modern_localities.py` | new | Freezes OSM locality points |
| `scripts/build_map_presence_bridges.py` | new | Presence between dated map sightings |
| `scripts/build_bridged_settlement_envelopes.py` | new | Plausible village envelopes from `render_classes.csv` |
| `scripts/build_dated_shorelines.py` | new, changed twice | Dated coastlines: colour and traced methods; `--package` and `--prefix` |
| `scripts/validate_canonical_migration.py` | changed | Single-part geometry comparison |
| `scripts/build_canonical_model.py` | changed again | Evidence fields on render layers; whole-map topology audit; dated land cover |
| `scripts/42_camera_space_guardrails.py` | changed | Evidence in the manifest; ground-distance image; natural-surface plate; topology scoped to the frame; boat camera; aspect ratio; `stretch_crest` terrain method; camera ground on corrected terrain |
| `scripts/audit_view_coverage.py` | new | Research audit for each view |
| `scripts/view_gate_record.py` | new | Gate and render record |
| `scripts/make_view.py` | new | One command per view |
| `scripts/build_dated_land_use.py` | new | Land use from a map's legend colours |
| `scripts/build_settlement_envelopes.py` | new | Class-level envelopes for point-only settlements |
| `scripts/build_dated_shorelines.py` | changed | Several traced outlines per map; colour rule expressions |
| `scripts/build_research_coverage.py` | changed | Counts `shoreline:`; skips unknown prefixes |
| `scripts/build_documented_dry_sites.py` | new | Dry ground under documented sites and drowned rock shores, from package rule tables |
| `scripts/validate_canonical_migration.py` | changed again | 1640 base may be cut by dated overrides; every other row still checked |

**New configuration:** `config/view_audit_rules.csv`,
`config/natural_surface_palette.csv`, `config/view_acceptances/`.

**New tests:**
- `test_manifest_evidence`, `test_view_audit`, `test_view_gate`
- `test_natural_surface_plate`, `test_make_view`, `test_topology_scope`
- `test_boat_camera`, `test_research_coverage_themes`
- `test_dated_land_cover`, `test_settlement_envelopes`
- `test_documented_dry_sites`, `test_validator_overrides`, `test_terrain_crest_stretch`

Run them with `sh scripts/qgis_python.sh -m unittest tests.<name>`.

**Rerun commands:**

    sh scripts/qgis_python.sh scripts/build_map_presence_bridges.py
    sh scripts/qgis_python.sh scripts/build_bridged_settlement_envelopes.py
    sh scripts/qgis_python.sh scripts/build_dated_shorelines.py --package contributions/dated-shorelines --prefix DSL
    sh scripts/qgis_python.sh scripts/build_dated_shorelines.py --package contributions/dated-shorelines-1816 --prefix DSL16
    sh scripts/qgis_python.sh scripts/build_dated_shorelines.py --package contributions/dated-shorelines-1879 --prefix DSL79
    sh scripts/qgis_python.sh scripts/build_canonical_model.py --year 1850
    sh scripts/qgis_python.sh scripts/build_canonical_model.py

Later packages are rebuilt by their own scripts. The arguments and data
files are listed in each package's README:

    sh scripts/qgis_python.sh scripts/build_dated_land_use.py ...
    sh scripts/qgis_python.sh scripts/build_settlement_envelopes.py ...
    sh scripts/qgis_python.sh scripts/make_view.py --at <place> --toward <place|bearing> --year <year>

## 7. Working tools outside the repository

These are in Claude's session scratch folder,
`/private/tmp/claude-501/s/979957104908/scratchpad/`. They are temporary and
may be cleared. Everything needed to reproduce the results is in the
repository; these generated the package files and did the map work.

- **Package generators:**
  - `make_gazetteer.py`, `make_gazetteer_v1.py`, `refine_gazetteer.py`
  - `make_presence.py`, `make_heritage.py`, `make_transport.py`
  - map readings: `make_d1812.py`, `make_a1879.py`, `make_g1933.py`,
    `make_p1933.py`, `make_u1954.py`
  - `make_salsette.py`, `make_dsl_masks.py`
- **Reading notes:** `obs1812.txt`, `obs1879.txt`, `obs1933.txt`,
  `obs1933p.txt`, `obs1954.txt`, `teixeira.txt`, `anexos.txt`, `dias.csv`.
- **Lookups:**
  - OSM and Nominatim: `nom_search.py`, `nom_rev.py`, `osmq.py` to
    `osmq6.py`.
  - Wikidata heritage: `wd.py`, `sites.py`, `ha.py`, `hajichk.py`.
  - Outputs: `nom_*.json`, `osm_controls*.json`, `wd_heritage.json`,
    `heritage_keep.json`, `sites.json`.
- **Georeferencing:**
  - 1932: `fit1933.py`, `fit1933b.py`.
  - 1954: `ams_fit.py`, `ams_crops*.py`, `amscheck.py`, `write_ams.py`.
  - Shared: `write_georef.py`, `warp_northup.py`, `ctl_crops*.py`,
    `px2ll.py`, `project.py`.
  - 1816 and 1879 coast traces: `d16_fit.py`, `a79_fit.py`.
  - Control and fit files: `*_gcps.json`, `*_fit_o1.json`, `*_fit_o2.json`.
- **Map viewing and checks:** `render_map.py`, `render_map_pal.py`,
  `checktiles*.py`, `hicrop.py`, `sal_crops.py`, `inspect_tif.py`,
  `overview.py`, `overlay.py`, `ov_jpg.py`, `footprint*.py`, `check_lin.py`,
  `check_pkg.py`, `bycontrib.py`, `dump_*.py`, `pts.py`.
- **Coastline work:**
  - Colour tests: `coast_lib.py`, `coast_probe.py`, `coast_thumb.py`,
    `coast_sample.py`, `coast_blue.py`, `coast_px.py`.
  - 1932 prototype: `c1932_*.py`. 1954 tests: `c1954_*.py`.
  - Modern land and water: `modern_land.py`, `modern_water.py`.
  - Failed flood-fill: `flood_test.py`.
  - Gridded crops and trace overlays: `rawcrop.py`, `collage.py`,
    `crop_ll.py`, `overlay16.py`, `overlay79.py`.
  - Result plots: `dsl_view.py`, `v16.py`, `v79.py`.
  - Trace drafts: `trace16.csv`, `trace79.csv`. The final traces are in the
    packages.
- **Earlier exploration** (not re-checked here): `proto_land*.py`,
  `render_1640_*.py`, `islands.py`, `surf.py`, `rs.py`, `bleed.py`.
- **11 December:**
  - Teixeira text extracted from the owner's PDFs: `teixeira/thesis.txt` and
    `teixeira/anexos.txt`.
  - `manor_shore.py`, which found the 1640 shore nearest the manor.
  - `dem.py`, which sampled the 1640 terrain.
  - The PDFs themselves stay in the owner's Downloads folder.

## 8. Problems met and how they were solved

- **Rotated rasters:** they were misread by bounds-based crops. Fixed by
  warping north-up.
- **Wrong 1954 control picks:** "Regal" was really Flora Fountain, the Sion
  crossing was on the wrong line, and one St Andrew's pick was 311 m off.
  All were corrected or dropped.
- **First 1816 control picks:** Riwa and Sion were mis-picked. Correcting
  them halved the error.
- **1932 colour extraction:** marsh symbols, a blue pipeline line and the
  sheet margins all gave false land. Fixed by:
  - a tighter marsh colour rule;
  - dropping marsh patches narrower than 120 m;
  - fitting the frame from the printed border;
  - the "land today" filter.
- **OSM coastline not closed:** polygonising it failed. Modern water is now
  assigned by the nearest coastline side.
- **1954 inset:** it shows no marsh, so it drew salt pans and mangroves as
  land. Fixed by requiring 1932 confirmation over marsh and enclosed water.
- **Flood-fill on the monochrome maps:** it leaked on 1816 and 1879. Both
  were hand-traced instead.
- **IDs renumbered:** adding 1816 to the reviewed package renumbered existing
  IDs. Fixed: IDs now follow row order, and 1816 became its own package so the
  reviewed one wasn't reopened.
- **1879 gains too small:** the first run gave only 1.8 km² because the 1816
  land counted as protected. Fixed: earlier map land is never protected.
- **Gap in 1853-1878:** the Mahim 1812 core ends in 1852, and the 1816 land
  had left that ground to it, so it would have reverted to creek. Fixed by
  the whole-period rule.
- **Canonical validator:** it failed after multi-part shoreline polygons were
  added. Fixed with the single-part comparison.
- **Evidence labels:** dated ground overrides were labelled plausible
  whatever their state said, because the selected-state record held no
  evidence class. Fixed in Step 1.
- **Natural-surface plate:** colours came from an index, which made rice
  fields look like creek water. Fixed with a fixed palette.
- **Mahim causeway, 1879:** the causeway's Bandra end was 108 m off dated
  land and blocked the Malabar Hill 1879 gate. Fixed by the Bandra shore
  outline, and by scoping each view's topology check to its own frame.
- **Research coverage:** the build had failed since the 1816 coastline import
  without being noticed, on an unknown ID prefix. Fixed in `59d2ea7`.
- **1932 land-use colours:**
  - The pink rule first caught the orange hill shading.
  - The two greens were first swapped; the solid one is gardens and the
    speckled one is woods.
  - A colour-only split lost Salsette's woods (fixed with a dominance rule).
  - Sea speckle became "open ground" (fixed by clipping to dated dry land).
  - A geometry precision error was fixed by repairing geometries first.
  - The file shrank from 11 MB to 4.8 MB by simplifying at 4 m.
- **F2 gate:** the stone elephant and cave states lacked coordinate
  provenance, which failed the Malabar Hill 1640 gate. Fixed with metadata
  only.
- **Process slip:** the settlement-envelope script was written before its
  test. The test was added afterwards, and the owner was told.
- **Blocked source:** Teixeira's repository is behind a bot check. It was not
  bypassed; the owner supplied the PDFs.

## 9. Open items

- **1812-16 survey:**
  - The 1893 reprint has later black-ink additions (the Mint c.1824-29;
    possibly the "New Causeway" and a Byculla church), so its content date
    may need widening to about 1840. That would also affect the transport
    package.
  - Three illegible labels near Sion.
  - Koil Poora (Colaba) and Koli Nagar.
  - Modern names for the Worli pakhadis.
- **1879 chart:**
  - Unresolved names: "Panzua", "Cheeria", "Gowane", "Mingoot", "Mandly".
  - Modern names for Jambual (Trombay) and Naupada (Bandra).
  - Whether Hog Island (Nhava) stays in the project area.
- **Salsette manuscript:** its provenance, and 11 unresolved labels.
- **Heritage:**
  - Import the MCGM graded heritage list (about 948 entries) once an
    official copy is found.
  - Check state-protected IDs.
  - Locate 8 lost sites that have no point.
  - Add construction and loss dates.
- **Transport:**
  - Re-point the duplicate map sources TML-S001 to S004 to HMAP-S001 to S004.
  - Written construction dates for the causeways, the vellard and the
    railways.
- **Settlements:**
  - Whether Trombay village and Trombay Koliwada are one core.
  - The Teixeira column dates. The Annex I legend now gives each column's
    source: ACF 1616, TSB 1554, BP 1935, TOMBO 1727-30, and the Goa lease
    codices. Each name still needs checking against the page image.
  - Whether "Siva" is Sion or Sewri, and whether "Maula" is Mahul.
- **Form research before drawing:** Bombay town, Byculla, Chinchpokli,
  Ghorupdeo, Kamathipura and the 19 bridged landmarks listed in 5.10.
- **Land use:** rules for land-use end dates.
- **Haji Ali:** the 1640 state still has a 10.3 m base elevation read at the
  old point.
- **Added 11 December** (the full list is in the plan's Backlog and Parking
  lot):
  - **1640 topology:** all fixed (5.18, 5.19). The whole-map audits for
    1640 and 1675 pass.
  - **Manor position:** the Bombaim manor proxy is 190 m from the 1640 shore,
    but the sources put the gun platform against the house.
  - **Annex IV expense line:** "soldiers and constable of the fort of Bombay"
    may fall under 1629/35, which would contradict Bocarro. Check it against
    the page image.
  - **Bombay defences 1637-1660:** not yet sourced.
  - **Mazagaon and Dadar churches:** not drawn.
  - **Elephanta watch tower and Karanja fort:** no feature for either.
  - **1639 map leads:** two still unverified.
  - **Land use:** 1954, 1879 and 1816, and older years.
  - **Bandra shore 1853-1878:** the inference is planned for after Saturday.
  - **Bandra villages:** those first recorded in 1882 need 17th-century
    sources. Kantwadi has no feature in the model.
  - **Code improvements** (from the 10 December review):
    - a broader package validator;
    - CI;
    - thresholds moved into data files;
    - checksums for raw scans;
    - layer renames;
    - splitting the builder;
    - a `rebuild_all` script;
    - coverage images generated only at release.

## 10. Using this for images

- **Build packs with `scripts/make_view.py`.** It calls the guardrails, the
  audit and the gate, and writes a ready-to-paste pack. Only a READY pack
  should go to ChatGPT. The four Saturday packs are listed in 5.13.
- **Reliable:**
  - terrain, hills and skyline;
  - coastline on Bombay island for all periods, and in south Salsette from
    1932;
  - in 1640: 37 settlement areas, 17 landmarks and 6 Bandra paths, each
    labelled with its evidence class, on a Bandra shore corrected under its
    documented forts;
  - 1932 land use.
- **Thin:**
  - Town districts and most later landmarks have no drawn form, so city
    views after about 1850 would be largely invented.
  - North Salsette's coastline is the 1640 reconstruction.
  - Land cover before 1932 has no dated record of change.
  - 1640 forms are mostly class-level ("plausible"). The manifest and the
    paste file say which features are documented.
- **Distant features:** for a feature too far away to show detail, the paste
  file leaves out its form and constraints. Its full constraints stay in the
  manifest.
- Every place in a view needs the §6 research audit, and a generated image is
  never evidence.

## 11. Updates after the eighth push (11 December evening to 12 December)

Nothing in the model, the packages or the packs changed. All of the work
below is outside the repository and was made from the dated snapshots. None
of it is evidence.

### 11.1 Saturday packs: confirmed ready, unchanged

| Pack | Gaps accepted | Camera height |
|---|---|---|
| `mount-mary-mahim-1850` | 14 | 33.71 m |
| `santa-ana-from-creek-1675` | none open | 1.65 m (boat) |
| `malabar-hill-brow-across-back-bay-1640` | 28 | 48.29 m |
| `ghatkopar-to-trombay-hill-1850` | 21 | 14.15 m |

- Use each pack's `PASTE_INTO_CHATGPT.md` as it stands, in
  `outputs/views/<pack>/`.
- After the test, commit the owner's `render_record.json` results before any
  rebuild, so a rebuild cannot overwrite them.
- `outputs/views/mount-mary-mahim-1640/` is a local test pack. Its gate fails;
  it is not for ChatGPT and is not in git.

### 11.2 Local image model (Flux): tried and shelved

- Flux dev (quantised) was run locally in ComfyUI, with a depth LoRA, using
  the depth and plate images from a view pack.
- Views tried: Mount Mary to Mahim 1640, then a layered version (downhill,
  rice fields, villages, the Bandra shore, the creek, Mahim).
- **Result:** poor. It got the coastline, the distances and the buildings
  wrong, added modern boats, and drew a church that looked American. The owner
  judged it far below ChatGPT.
- **Decision:** ChatGPT stays the image maker. The packs and their prompts are
  kept as they are.
- The tools stay at `/Users/pravin/projects/comfyui/bombay_tools/`. They are
  not part of the project.

### 11.3 Timeline maps and site key

- In `/Users/pravin/projects/bombay_maps/`:
  - top-down maps of terrain, soil and cultivation for 1550 and 1650;
  - numbered maps for 1550, 1650, 1750, 1850 and 1950, an overview, and a site
    key of 91 numbered sites (`timeline/bombay_sites_key.{png,csv,md}`).
- The maps are illustrations from the snapshots, not new evidence.

### 11.4 Videos (illustrative, not evidence)

- **Bombay 1550-1950:** a 54-second top-down animation of the islands being
  joined and settlements growing (`bombay_maps/video/bombay_1550_1950.mp4`).
  It ends at 1950 because there is no land use for 1954.
- **Bandra 1550-1950 drone shot:** a 64-second, 1920x1080 Blender render
  (`bombay_maps/bandra3d/bandra_1550_1950.mp4`).
  - It shows Bandra fort, Mount Mary, St Andrew's, Santa Ana built and
    destroyed, Mahim across the creek, and the Mahim causeway being built.
  - The owner asked for it to be "quasi historical". Terrain and shore come
    from the snapshots; houses, trees and timings are illustrative.
  - Known faults: sun glare in some shots, mangrove patches, and the model
    edge faintly visible.
- **Route:** a data-driven 3D render gets the geography right; an AI model
  would be used only for the finish. This is a proposal, not planned work.

### 11.5 Model gaps the maps and videos showed (added to open items)

- **Bombay town** has no settlement area between 1700 and 1932.
- **`settlement:bandra`** has no point.
- **Land cover** is the same from 1500 to 1816, because it comes from one
  rule-based reconstruction.
- **1750** has little evidence.

