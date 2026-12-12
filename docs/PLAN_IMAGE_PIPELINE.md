# Plan: image-ready views by Saturday 12 December 2026

Owner: project owner. Executor: Claude (or Codex). Created 2026-12-10.
Branch: `feat/regional-settlement-gazetteer` (pushed; never merge or push
without the owner's instruction).

## Goal

The owner gets ChatGPT image credits back on Saturday 12 December. By then:

- any view (place, direction, year) can be turned into a ready-to-paste
  **view pack** by one command;
- the pack says, per visible area, what is documented, what is plausible
  and what ChatGPT would have to invent;
- four packs are prepared and reviewed by the owner.

Saturday is spent only on generating and judging images, not on building.

## Rules for working on this plan

1. **One step at a time, in order.** A step is done only when its
   acceptance test passes and is recorded in the status table below.
2. **One commit per step**, with the status table updated in the same commit.
   Commit locally; push only when the owner says so.
3. **No new research or data packages until Step 7 is finished.** Ideas,
   map findings and research questions go into the Parking lot, not into the
   current step.
4. **Tests are written before the code they check**, and their expected
   outcomes are written from the data as it is now, so the code cannot be
   tuned to pass them.
5. **Thresholds live in data files**, not in code (project rule: no
   hard-coded places, viewpoints or ID lists).
6. **Stop points** (marked STOP) need the owner's go-ahead before continuing.
7. **Plan changes** need the owner's agreement and are logged at the bottom.
8. **End of every session:** update the status table and the "Resume here"
   line, so the next session (Claude or Codex) starts from the file, not
   from memory.
9. Existing project rules stay in force: generated images are never
   evidence; trial builds go to `data/build/trial/` and `migration/` is
   restored afterwards; every place in a view gets the MAKING_IMAGES.md §6
   audit.

## Steps

### Step 1. Evidence in the scene manifest

- **Change:** `scripts/42_camera_space_guardrails.py` copies each feature's
  `evidence_class`, `confidence`, `evidence_ids` and, where present,
  `form_evidence` into every camera target, settlement and linear feature
  in the manifest. New gate check: "every in-frame feature carries an
  evidence class".
- **Acceptance test** (`tests/test_manifest_evidence.py`): a view from Mount
  Mary toward Mahim in 1850 lists an evidence class for every in-frame
  feature; the bridged village envelopes show `plausible`;
  `validate_scene_migration.py` still passes.
- Status: done 2026-12-10. The evidence comes from the builder: render
  layers now carry the selected state's `state_id`, `state_status`,
  `evidence_class`, `confidence` and `contribution_id`. Fixed on the way: the
  builder's selected-state record held no evidence class, so every dated
  surface override was labelled `plausible`; overrides now keep their
  state's class and confidence.

### Step 2. Research audit for each view (MAKING_IMAGES.md §6)

- **Change:** new `scripts/audit_view_coverage.py`. It takes the view's
  visible ground samples from the manifest's rays, sorts them into distance
  bands (foreground, middle, far, horizon), intersects them with the
  localities in `data/build/research_coverage.gpkg`, and looks up the
  coverage level for the view's period. Each band requires different themes
  (foreground: land use, structures, paths, vegetation; middle: settlement
  texture, land use, landmarks; far: settlement pattern, large structures;
  horizon: terrain and skyline construction). Band distances and required
  themes live in `config/view_audit_rules.csv`.
- **Output:** `view_research_audit.json` with `pass`, `warning` or
  `research_required` per locality, band and theme, plus the claim IDs
  behind each result.
- **Acceptance test** (`tests/test_view_audit.py`): expected outcomes are
  written first from the current coverage data for Mount Mary to Mahim 1850
  and Malabar Hill across Back Bay 1879. "Not registered" must never become
  "did not exist".
- Status: done 2026-12-10. The guardrails now save an occlusion-aware
  `ground_distance_m.png` (metres per pixel, 0 = sky) in each view's masks;
  `scripts/audit_view_coverage.py` turns it into ground points, bands and
  localities. An area is visually significant by share of frame area or of
  frame width (a distant area is a thin strip but can span the view); both
  thresholds are in `config/view_audit_rules.csv` and are a first setting for
  the owner to review at Step 6. Deviation: the second test view is Malabar
  Hill in 1850, not 1879, because building a 1879 snapshot inside a test
  would overwrite the tracked `migration/` summaries. First results: Mount
  Mary to Mahim 1850 and Malabar Hill 1850 are both `research_required`,
  chiefly because no locality has dated land-use claims and many have no
  settlement claims for 1850-1899.

### Step 3. Gate and output record (§9 and "Required output record")

- **Change:** the gate also reads the research audit: `research_required`
  in a visually significant band fails the gate unless the owner accepts a
  warning in writing (recorded in the pack). The pack gets a
  `render-record.json` with every field MAKING_IMAGES.md requires: request,
  camera, snapshot identifier and checksum, git commit of the model,
  audit, spatial tests, manifest, plates and masks, exact prompt, and empty
  fields for the unlocked render checksum, locked output and human review.
- **Acceptance test:** a record missing any required field fails; a view
  with an unaccepted `research_required` band is marked not ready.
- Status: done 2026-12-10. `scripts/view_gate_record.py` writes
  `<view-id>_render_record.json` with the gate inside it. Owner acceptances
  live in `config/view_acceptances/<view-id>.csv` (format in that folder's
  README); rows without a name or reason are ignored and reported. The
  "later features excluded" check is recorded as true by construction (the
  snapshot holds only states valid in its year), not re-tested. First result:
  Mount Mary to Mahim 1850 fails only on research coverage, with 26
  unaccepted items.

### Step 4. Natural-surface plate (§8.2)

- **Change:** render the land cover already sampled in the rays (class,
  canopy height, density) as its own pixel-aligned plate and mask set.
- **Acceptance test:** the plate's dry-land pixels match the geometry
  plate's dry-land mask exactly; every land-cover class in view appears in
  the legend file.
- Status: done 2026-12-10. A natural-surface plate already existed but its
  colours were generated from class index numbers with no legend (in Mount
  Mary 1850 the foreground rice fields came out almost the colour of creek
  water), and tidal cover (mangrove, salt marsh, mudflat) was hidden under
  the intertidal colour. Now: fixed colours per class from
  `config/natural_surface_palette.csv`; cover painted on dry and tidal
  ground; a mask per cover class; `<view-id>_natural_surface_legend.json`
  with colour, meaning, frame share and vegetation attributes; a gate
  warning for any class missing from the palette. The acceptance test was
  refined accordingly (`tests/test_natural_surface_plate.py`): water and sky
  pixel-identical to the geometry plate, cover masks partition the cover
  pixels.

### Step 5. One command per view

- **Change:** new `scripts/make_view.py --at <place or lat,lon> --toward
  <place or bearing> --year <year> [--fov 60]`. Places resolve from model
  features and localities (no hard-coded list). It builds the year's
  snapshot if missing (restoring `migration/` afterwards), runs the
  guardrails, the audit and the gate, and writes
  `outputs/views/<view-id>/` with the plates, masks, manifest, audit,
  record, and a `PASTE_INTO_CHATGPT.md` holding the exact prompt and the
  list of files to upload.
- **Acceptance test:** the command runs end to end for the four views in
  Step 6; rerunning it gives identical manifests, audits and plates.
- Status: done 2026-12-10. `tests/test_make_view.py`: byte-identical rerun,
  pack contents, camera centred on the target, ambiguous names refused,
  coordinates and bearings accepted. Name rule settled while testing: a
  feature wins over the modern locality of the same name; a name shared by
  several places, exactly or as "<name> (locality)", is refused with the
  candidates (the refusal test uses "Dongri", the owner's example, after a
  bare "Dongri" was found to resolve silently to Dongri (Uttan) through an
  alias). All four Step 6 packs built in `outputs/views/` (building the 1879
  and 1932 snapshots; `migration/` restored); every gate is NOT READY until
  the owner accepts or researches the gaps.

### Step 6. Saturday view packs — STOP for owner review

Build four packs with `make_view.py`:

| View | Why |
|---|---|
| Mount Mary toward Mahim, 1850 | Baseline: matches the existing reference in `examples/mount-mary-mahim-1850` |
| Malabar Hill across Back Bay, 1879 | Tests the 1879 coastline and the town edge |
| Sewri Fort over the harbour, 1932 | Tests the 1932 reclamation and docks |
| Ghatkopar, 1850 | Tests open country and the bridged village envelopes |

- **Deliverable:** each pack's audit summary in plain words: what is
  documented, what is plausible, what ChatGPT would invent.
- **STOP:** the owner reviews the four packs before Saturday.
- Status: done 2026-12-10 (owner decisions A-F). Saturday set, all READY
  (gate `warning`, every research gap accepted in writing for its own view):
  `mount-mary-mahim-1850` (17), `santa-ana-from-creek-1675` (4),
  `malabar-hill-brow-across-back-bay-1640` (29),
  `ghatkopar-to-trombay-hill-1850` (21). Skipped (D): Sewri Fort 1932, whose
  1932 Port Trust land has railways but no docks or warehouses in the model.
  Not used: Malabar Hill 1879 (town across the bay unresearched). Kept for
  Saturday (F): audit thresholds and one acceptance row per locality, band
  and theme; review after Step 7. Imported (A): `bandra-1675-gap-research`
  (Thornton's 1685 chart at the Bandra landing; 1660s Bandra evidence
  located), which closed 3 of Santa Ana's gaps.
  - Mount Mary to Mahim 1850 reviewed 2026-12-10. Owner decisions: frames
    are 2:1 landscape (`make_view.py --aspect-ratio`, new default; the 4:5
    portrait default left half the frame sky); the research gaps are
    accepted for the Saturday test with the owner's reasons, written by
    Claude on the owner's instruction in
    `config/view_acceptances/mount-mary-mahim-1850.csv` (22 rows). At 2:1
    the audit gives 24 gaps: Bandra East moved from the middle to the far
    band; the owner accepted its two far-band rows for this view only
    (24 rows). Gate: READY (warning).
  - Acceptances apply only to the view they are written for; the same place
    in another view needs its own decision (owner, 2026-12-10).
  - Malabar Hill across Back Bay: packs built for 1879 and 1640 (owner
    asked for 1640 too). Review found the 1879 gate blocked by the Mahim
    causeway's Bandra end, 108 m from dated land. Owner lifted the "no data
    changes before Saturday" rule for this fix and approved both:
    (a) each view's topology check covers only its frame; the whole map is
    audited at snapshot build and reported by the gate as a warning;
    (b) the 1879 coastline package gains the Bandra shore from the same
    chart (causeway end now 7 m from land). Camera (owner): east edge near
    Hanging Gardens, toward Fort George. The model's Hanging Gardens point
    sits behind the crest (the bay is hidden), so the camera is on the brow
    found from the terrain model along that bearing, 240 m on, at
    18.95612 N, 72.80593 E (`malabar-hill-brow-across-back-bay-<year>`).
    Open: the research gaps (28 in 1879, 30 in 1640).
  - Sewri Fort 1932, Ghatkopar 1850: not yet reviewed; rebuild each at 2:1
    at its review.
  - New view requested by the owner: a close-up of Santa Ana (Jesuit college
    and church, Bandra landing) looking toward St Andrew's, set in 1675
    (Fryer). Owner-supplied 1718 drawing (Diogo de Matos; book not
    identified). Package `santa-ana-form-1675` validated, awaiting review:
    Santa Ana's form from the drawing where Fryer agrees (strongly
    inferred), towers and baroque front plausible; plus a 1675-1700 landing
    state with building heights (the existing one had none). Trial: camera
    in a boat 300 m south-east of the landing works (Santa Ana right, St
    Andrew's visible left) but fails the landmass check, which assumes the
    camera stands on land.

### Step 7. Saturday: generate and judge (owner)

- The owner pastes each pack into ChatGPT. For each image, record in the
  pack's `render-record.json`: the unlocked render, then the geometry-locked
  result, and the owner's review (horizon, shoreline, landmarks, settlement
  density, forbidden later features, quality).
- **Deliverable:** a short findings note: where ChatGPT followed the plates,
  where it invented, and which gaps hurt most.
- Status: not started.

### After Step 7 (ordered by what Saturday shows)

Chosen from the backlog below once the Saturday findings are in.

## Land-use pass (started 2026-12-10 on the owner's instruction)

Dated land use from the four georeferenced maps, so views stop using the 1640
land cover for every year and the research audit's commonest gap (land use)
can be closed with evidence.

- **L1. Builder:** dated land-cover states without a surface change (today a
  land-cover change rides only on a coastline or ground change); palette
  classes for built-up ground and for gardens and cultivation.
- **L2. 1932 Guide Map:** colour extraction by its legend (buildings pink or
  dark red-brown; wooded areas dark green; gardens, lawns and cultivation light
  green; other open spaces buff; marsh tufts), giving land use and the built-up
  extent of the town.
- **L3. 1954 AMS inset:** built-up extent (grey) against other land.
- **L4. 1879 chart and 1812-16 survey:** read by hand: built-up blocks, palm
  groves and gardens, rice grounds, salt pans, marsh.
- **L5. Checks:** coverage credits each locality a map covers; plates and audits
  of the four Saturday views rebuilt.

- **L6. Older years (owner question, 2026-12-11):** do not copy later land
  use backwards. Use land use seen on two dated sources as present between
  them (as for map-bracketed presence), the 1640 base and written evidence
  before the earliest map, and mark each with its evidence class.

Each map's result is its own package for owner review before import. Status:
L1 done (builder `apply_dated_landcover`, four palette classes); L2 package
`dated-land-use-1932` reviewed and imported 2026-12-11 (localities with no
1900-1954 land-use evidence: 138 to 74). Next: L3 (1954 built-up extent).

## 1640 foundation (owner, 2026-12-11)

- **F1, drawable 1600-1700 settlements:** done 2026-12-11. Package
  `settlement-forms-1640` imported: 30 point-only settlements drawn as
  class-level envelopes (small town, village, koliwada); the 1640 snapshot
  draws 37 settlement areas instead of 7. The Malabar Hill 1640 pack is rebuilt
  (now shows Girgaon, Cavel and Bombay town).
- **F2, landmark forms:** done 2026-12-11. Package `landmark-forms-1640`
  imported: Elephanta Great Cave, the stone elephant of Elephanta (new),
  Kanheri and Jogeshwari caves drawn for 1600-1700 from the 1880-82 surveys and
  the period accounts they translate; Garcia da Orta's manor merged into the
  Bombaim manor. Not drawn: Haji Ali, Mumbadevi, Walkeshwar customs post. The
  1640 snapshot draws 16 landmarks instead of 12.
- **F3, drawable paths:** done 2026-12-11. Package `route-forms-1640`
  imported: the six Bandra pilot land routes drawn as earth tracks for
  1600-1700 (Land's End-Mount Mary garrison track 2 m, strongly inferred; five
  field and shore paths 1.5 m, plausible). The Bandra-Mahim ferry is not drawn
  as a line. The 1640 and 1675 snapshots draw 6 paths instead of none. The
  Santa Ana 1675 pack is rebuilt (five paths in view; still READY). From Mount
  Mary the garrison track runs beside the camera and reads as a broad
  foreground band.
- **F4, period sources:** done 2026-12-11. Package `period-sources-1640`
  imported, evidence only (no state changes): Bocarro 1634 via da Cunha 1900
  (11 casados and 70 musketeers; a two-gun shore bastion beside the manor;
  Candil islet and the 8-fathom channel), the English journals of the 1626
  raid (Great House as warehouse, priory and fort, burnt; town houses burnt;
  two frigates building), the 1618 hurricane, Linhares on Jesuit Bandora, and
  the 1639 Carneiro map (BANDORA; leads for the walled compound and BALVARTE
  DO RIO). Teixeira's tables not reached (repository bot check, not bypassed);
  needs the owner's copy of the annex. Open decision: draw the 1634 shore
  bastion beside the manor in 1640 views.
- **F4 follow-ups:** done 2026-12-11, using the owner's copy of Teixeira (2010).
  - `teixeira-bacaim-1600-1665` adds 10 claims, evidence only: the 1626 raid
    from the Portuguese side; the leaseholder manning Bombay's defence; the
    1632-36 fortification plans abandoned; Bandra's fort (1575-1615); the
    Mazagaon (1585-95) and Dadar (1603-10) churches; the Mahim custom house in
    the 1630s.
  - `manor-gun-platform-1634` draws the two-gun shore platform for 1600-1660,
    so the 1640 snapshot draws 17 landmarks.
  - `manor-constraints-1640` adds "no harbour fortress" to the manor's
    1640-1660 negative constraints.
  - The Malabar Hill 1640 pack is rebuilt: the platform is a sub-visual trace
    at 4.4 km and the pack is still READY.
  - Not done: re-dating the RSG concordance leads from Annex I's column
    legend, which needs checking against the page image.
- **Bandra 1640 (owner, 2026-12-11, "no need to keep asking permissions"):**
  - **`bandra-shore-1640`**, made by the new
    `scripts/build_documented_dry_sites.py`, puts dry ground under the
    Castella de Aguada, the upper lookout tower and Mahim fort, along the
    Bandra basalt shore that is land today outside modern fill, and adds a
    platform joining Santa Ana to the Bandra shore (1600-1852). The 1640 and
    1675 landmark topology warnings at Bandra are cleared.
  - The pilot's Santa Ana correction (BM_SF01) had never applied, because it
    used `surface_class` instead of `surface_override_class`.
  - `validate_canonical_migration.py` now allows dated corrections in 1640
    and checks every other base row against the pilot.
  - **`bandra-evidence-1640`:**
    - Teixeira's annex, read from the page images: Pali and Chimbai were
      leased in 1554-71 and appear in the 1727-30 Tombo.
    - The 1882 Thana Gazetteer: Bandra's ten villages, Jesuit farms c.1620,
      St Andrew's 1575, St Anne c.1620, Mount Mary and the Agoada c.1640,
      Bandra Point rocks, and a hill of about 150 ft.
    - The 1932 shore symbols agree with the 1640 shore types.
    - Pali is upgraded to strongly inferred.
    - The bases of the Castella (0 to 4.9 m) and Mahim fort (-1 to 7.7 m)
      are corrected.
- **Girgaon (owner, 2026-12-11):** the inherited point was about 200 m out
  in Back Bay; `settlement-location-corrections` moves the point and the
  F1 envelope to the OSM Girgaon centre (uncertainty 400 m). The envelope is
  90% on 1640 dry land. The Malabar Hill 1640 pack was rebuilt and is still
  READY.
- **Walkeshwar and Manori (owner, 2026-12-11):** same package.
  - Walkeshwar's point was about 600 m out to sea; it now sits between the
    Banganga tank and the temple.
  - Manori's circle fell in the creek mouth, which the 1640 base draws
    wider; it now sits on the nearest 1640 dry land, moved inland by its
    radius.
  - The 1640 and 1675 whole-map topology audits now pass with no warnings.
- **Bandra hill height (owner, 2026-12-11, "use higher height"):**
  - The only other figure is Wikipedia's uncited "about 80 metres", so the
    1882 Gazetteer's 150 ft (46 m) is used.
  - `bandra-hill-terrain` stretches the hill above 10 m so its crest
    reaches 46 m for 1500-1700, using the new terrain method
    `stretch_crest`.
  - Cameras whose ground height comes from the elevation model now stand on
    the corrected terrain.
  - The Mount Mary chapel's base rises with the ground.
  - Owner, same day: Mount Mary 1850 keeps its calibrated 33.7 m camera
    (the baseline against the reference reconstruction), so the hill
    correction is limited to 1500-1700 and later years keep the bare-earth
    hill. All four Saturday packs are READY.
- Next for 1640: the follow-ups listed in the Backlog.
- Land-use pass L3 (1954) deferred by the owner in favour of this work.

## Backlog (not started until Step 7 is done)

- Bandra shore at the Mahim causeway, 1853-1878 (owner, 2026-12-10): add
  the ground that is dry land both in the c.1850 Bandra package (to 1852)
  and in the 1879 Bandra shore outline, valid 1853-1878, as
  `strongly_inferred` (land at both ends, as with map-bracketed presence).
  Done when the 1860 snapshot's whole-map topology audit passes. Better
  evidence stays on the research list: the 1864 first edition of Chart
  2621, or a dated 1853-1878 map that covers Bandra.
- Broaden `validate_contribution.py`: states, decisions and features;
  links (claim to source, state to feature, evidence IDs to claims);
  `attributes_json` keys per render category; date ranges; status
  vocabulary; ID collisions across packages.
- GitHub Actions: validate every package and run fixture-based tests.
- Round and simplify the coastline GeoJSON (changes reviewed files: owner
  approval needed).
- Move thresholds in `build_dated_shorelines.py` and
  `build_bridged_settlement_envelopes.py` into their package CSVs; map-keyed
  IDs for new shoreline packages; cache the modern-water raster.
- Checksum check of raw scans used by traced coastlines.
- Rename snapshot layers `surface_1640` and `landcover_1640` to `surface`
  and `landcover` (touches guardrails, tests, validators).
- Split `build_model` into stages; treat the pilot as an ordinary package.
- One `rebuild_all` script in dependency order.
- Generate the research-coverage images only at release, not in every
  commit (each is about 850 KB and is rewritten by most imports). From the
  code review of 2026-12-10, item 12; items 1-5 of that review became Steps
  1-5, and the others are listed above.
- 1640 evidence follow-ups (found in F4, 2026-12-11):
  - Re-date the Teixeira concordance leads (RSG-C085 to C118) with the
    Annex I column legend (ACF 1616, TSB 1554, BP 1935, TOMBO 1727-30,
    AFORAMENTOS); check each name's column against the page image.
  - Check the Annex IV line "soldados e condestável do forte de Bombaim"
    against the page image: if it falls under 1629/35, it contradicts
    Bocarro's ungarrisoned platform.
  - Bombay defences 1637-1660: no source read yet; the no-fortress
    constraint rests on the 1636 decision and the 1665 "four brass guns".
  - Draw the Mazagaon (1585-95) and Dadar (1603-10) Franciscan churches
    (class-level form, wide uncertainty), or wait for positions.
  - Features for Elephanta's 1634 watch tower and the Karanja fort
    (Bocarro; Teixeira p. 136).
  - The 1639 map's leads: the walled compound by BANDORA and the BALVARTE
    DO RIO islet tower.
- Research: town form (Bombay town, Byculla, Girgaon, Kamathipura), form of
  the 19 bridged landmarks, north Salsette coastline and settlements, dated
  land cover. Priority set by Saturday's findings.

## Parking lot

New ideas and findings that come up while working. Each is reviewed after
Step 7, never acted on mid-step.

- (Resolved 2026-12-10: coverage counts the `shoreline:` prefix as coast
  evidence) Research coverage: the `coast_water` theme does not count `shoreline:`
  features, so the dated coastlines (1816, 1879, 1932, 1954) do not register
  as coastline evidence; and a feature is placed in one locality, so an
  island-wide shoreline would credit only one cell. (Found in Step 2.)
- (Resolved in Step 4) The guardrails already wrote a natural-surface plate;
  Step 4 fixed its colours, tidal cover, masks and legend.
- Acceptances are one row per locality, band and theme: Mount Mary 1850
  needs 26. Decide at Step 6 whether the owner may accept by theme and band
  (for example all far-band land use) in one row. (Found in Step 3.)
- (Resolved at Step 6) The Mahim causeway's Bandra end was off dated land
  in 1879; fixed by the Bandra shore outline. The 1853-1878 gap is now in
  the Backlog (owner chose the inference option for after Saturday).
- `shore:chowpatty-sands` (marine-drive-back-bay-1640-1700 package) is a
  shore reference point on Malabar Hill's eastern foot, about 1 km west of
  today's Chowpatty; check whether it marks the 1640 shore deliberately.
  (Found in Step 6.)
- The camera compiler crashes on a target with no height instead of
  failing the gate with a message. (Found in Step 6, Santa Ana trial.)
- The Santa Ana landing zone has no building heights in 1640-1674.
  (Found in Step 6.)
- 1640 whole-map topology warnings: (Bandra part resolved 2026-12-11 by
  `bandra-shore-1640`; Girgaon resolved 2026-12-11 by
  `settlement-location-corrections`: its point was in Back Bay; Walkeshwar
  (point at sea) and Manori (creek mouth drawn wider) resolved the same day;
  the 1640 and 1675 whole-map audits now pass) Bandra lookout tower, Land's End fort,
  Mahim fort and Santa Ana points are not on 1640 dated dry land, and the
  Girgaon, Manori and Walkeshwar envelopes are mostly off it: the 1640 base
  shoreline or the points need checking. (Found in F2.)
- Bombaim manor proxy point is 190 m from the 1640 shore, but Bocarro and Teixeira put
  the gun platform against the house: either the proxy (Bombay Castle compound) or the
  1640 shore there is misplaced. (Found 2026-12-11.)
- (Height resolved 2026-12-11 by `bandra-hill-terrain`: the owner chose the
  higher, recorded height; crest stretched to 46 m for 1500-1700; Mount Mary 1850 keeps 33.7 m) Bandra hill: the 1882
  Gazetteer gives about 150 ft (46 m); the terrain
  model's highest point on the hill is 32 m. It also calls the western slope
  rocky and rather bare, where the 1640 base has palms, some rice and
  woodland. Neither is applied on one approximate source; check with a
  second height source (OSM `ele`, a survey sheet). (Found 2026-12-11.)
- Bandra villages first recorded in 1882 (Khar, Waroda, Kantwadi, Mala,
  Sherly-Rajan, Naupada) have no 1600-1700 record; Kantwadi has no
  feature. Ranwar and Danda have only the 1727-30 Tombo. (Found 2026-12-11.)
- (Partly resolved 2026-12-11: the 1932 land-use import cut localities with no
  1900-1954 land-use evidence from 138 to 74; earlier years still have none)
  Land use has no dated claims in any locality, so every view's middle and
  foreground bands need land-use research or an accepted warning.
  (Found in Step 2.)

## Status

| Step | Status | Commit | Date |
|---|---|---|---|
| 0. Push branch | done | `c6c8660` on `origin/feat/regional-settlement-gazetteer` | 2026-12-10 |
| 1. Evidence in manifest | done | Step 1 commit (see git log) | 2026-12-10 |
| 2. Research audit | done | Step 2 commit (see git log) | 2026-12-10 |
| 3. Gate and record | done | Step 3 commit (see git log) | 2026-12-10 |
| 4. Natural-surface plate | done | Step 4 commit (see git log) | 2026-12-10 |
| 5. One command per view | done | Step 5 commit (see git log) | 2026-12-10 |
| 6. View packs (STOP) | done | see git log | 2026-12-10 |
| 7. Saturday test | not started | | |

**Resume here:** Step 7, Saturday 12 December: the owner pastes the four READY packs in `outputs/views/` into ChatGPT and records the results. Foundation work: F1-F4 done. The four Saturday packs were rebuilt on 11 December and are tracked in git under `outputs/views/<view-id>/` (force-added); the handoff for ChatGPT and Codex is `docs/HANDOFF_FOR_CHATGPT.md`.

## Plan changes

- 2026-12-10: plan created.
- 2026-12-10: Step 2 second test view moved to 1850 (no 1879 snapshot is
  built; building one in a test overwrites tracked `migration/` files).
  Step 4 acceptance test refined to cover tidal ground.
- 2026-12-10: Step 5 ambiguity test uses "Dongri" instead of "Mahim"
  ("Mahim" names one feature; "Dongri" names two places).
- 2026-12-10 (owner): view packs default to a 2:1 landscape frame.
- 2026-12-10 (owner): rule 3 lifted for one data fix, the Bandra shore in
  the 1879 coastline package; topology checks scoped per view with a
  whole-map audit at snapshot build.
- 2026-12-10 (owner): rule 3 lifted for Santa Ana form research (new
  Santa Ana close-up view), then for the Santa Ana view's research gaps
  (Thornton 1685 chart downloaded with the owner's permission).
- 2026-12-10 (owner): open water counts only toward coast evidence in the
  audit; Saturday set fixed by decisions A-F.
- 2026-12-11 (owner): 1640 foundation F1-F4 and the Teixeira follow-ups
  done; the plan updated with F4's follow-ups, the missing code-review item,
  and two Parking-lot items marked resolved.
- 2026-12-11 (owner): Bandra 1640 shoreline, villages, land use, shore and
  terrain checks done without stopping for review ("no need to keep asking
  permissions").
