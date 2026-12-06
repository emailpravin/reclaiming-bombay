# Guide for AI contributors

This repository reconstructs the historical landscape of Bombay/Mumbai from
source evidence and generates geographically constrained views. AI agents may
research, structure data, run geospatial builds, compile scenes, and generate
images, but must preserve the distinction between evidence, interpretation, and
presentation.

Read these files before changing data:

1. `docs/DATA_MODEL.md`
2. `docs/CONTRIBUTING_DATA.md`
3. `docs/ARCHITECTURE.md`
4. `docs/MIGRATION_PLAN.md`
5. `schemas/VOCABULARIES.md`

## Non-negotiable principles

```text
source -> claim -> reviewed model decision -> dated snapshot -> scene -> image
```

- A generated image is never historical evidence.
- A source statement and the project's interpretation of it are different
  records.
- Do not overwrite conflicting claims. Preserve both and update the model
  decision.
- Do not hard-code a camera pair such as “Bandra–Mahim” into the data model.
  Features belong to one continuous geography.
- Do not infer precise coordinates, dates, dimensions, or populations from
  vague prose without recording the inference and its uncertainty.
- GIS data is not automatically true. Record its date, CRS, resolution, scale,
  transformations, error, provenance, and licence.
- Preserve legacy identifiers through `feature_external_id` and
  `migration/feature_identity_map.csv`.
- Never modify generated GeoPackages manually. Change registered evidence or
  model inputs and rebuild them.
- Never silently introduce an architectural landmark because it looks
  picturesque.

## Repository authority hierarchy

When records disagree, use this order:

1. Original registered sources.
2. Source and claim records.
3. Reviewed feature identities, states, geometries, and model decisions.
4. Canonical catalogue: `data/build/historical_model.gpkg`.
5. Dated snapshot: `data/build/snapshots/bombay_1640.gpkg`.
6. Camera-space scene manifest.
7. Prompt, verification plate, and generated image.

Lower items cannot be used to correct higher items without independent evidence.

## Before starting work

1. Inspect `git status`. Existing changes belong to the user unless explicitly
   identified otherwise.
2. Identify whether the request is:
   - research only;
   - a proposed contribution;
   - a model correction;
   - a dated snapshot build;
   - a scene request;
   - image generation.
3. Find the canonical feature before creating a new one. Search both canonical
   IDs and external IDs.
4. Check whether the requested change is supported by evidence or is a modelling
   hypothesis.
5. Work non-destructively. Do not delete or relocate source files during ordinary
   contribution work.

## Adding a descriptive or textual source

Examples include parish histories, travellers' accounts, archival documents,
oral histories, gazetteers, archaeological reports, and descriptive ecology.

1. Create or copy a package under `contributions/<contribution-id>/` using
   `contributions/templates/`.
2. Register the source in `sources.csv` with:
   - author or responsible organisation;
   - title;
   - publication date;
   - source type;
   - archive, publisher, URL, or stable locator;
   - exact page, folio, plate, timestamp, or section where possible;
   - rights and redistribution status;
   - limitations.
3. Record atomic claims in `claims.csv`. One row should assert one proposition.
4. Quote only what is necessary. Prefer paraphrase plus an exact locator.
5. Use `lead` for unverified AI-discovered information. Do not promote it to
   `documented` until the source itself has been opened and checked.
6. If a passage mentions a relative location, preserve the prose. Put any
   proposed coordinate or geometry in a separate interpretation record.
7. Validate the package:

```sh
python3 scripts/validate_contribution.py contributions/<contribution-id>
```

Validation confirms structure, not historical truth.

## Adding GIS, maps, or coordinates

Preserve the original file when redistribution is permitted. Otherwise register
its metadata and archive location without committing the restricted file.

For every spatial source, record:

- original CRS;
- represented date or interval;
- scale or pixel resolution;
- geographic extent;
- horizontal and vertical accuracy;
- georeferencing method and residual error;
- transformations applied;
- tide state or shoreline definition where relevant;
- licence and redistribution permission.

Never replace a historical geometry merely because a modern GIS layer is more
precise. The modern geometry may represent a different object or period.

Geometry uncertainty belongs in the geometry record. Historical confidence
belongs in the claim or state record. Do not combine them into one number.

## Matching features

Before assigning a new feature ID:

1. Search `feature`, `feature_name`, and `feature_external_id` in
   `data/build/historical_model.gpkg`.
2. Check alternate names, language variants, current-site proxies, and component
   relationships.
3. If two external records represent the same enduring feature, add a reviewed
   mapping to `migration/feature_identity_map.csv`.
4. If one is a component of another—such as the Bandra upper lookout and the
   coastal battery—keep separate feature IDs and use `feature_relation`.
5. If identity is uncertain, do not merge. Record a proposed relationship and
   uncertainty for review.

Do not use name equality alone as proof of identity.

## Changing a place such as Worli

A place correction should update only the supported components. Possible
components include:

- terrain elevation;
- island or shoreline geometry;
- shore type;
- vegetation or cultivation;
- settlement state and extent;
- route or landing geometry;
- landmark presence, absence, form, or dimensions;
- validity interval.

Required workflow:

1. Add the source and claims.
2. Identify the affected canonical features.
3. Add a new geometry version or feature state; do not erase the prior version.
4. Create or revise a model decision explaining which claims support or
   contradict the selected reconstruction.
5. Preserve spatial, temporal, and form uncertainty.
6. Rebuild the canonical catalogue and snapshot.
7. Run migration and scene regression checks.
8. Mark existing scene outputs based on the prior model version as stale.
9. Regenerate verification plates before regenerating paintings.

A shoreline correction must not automatically change population, buildings, or
vegetation unless the evidence supports those changes too.

## Rebuilding the canonical model

The canonical builder imports the established migration fixture plus every
contribution package whose manifest status is `reviewed` or `accepted`:

```sh
.venv/bin/python scripts/build_canonical_model.py
.venv/bin/python scripts/validate_canonical_migration.py
.venv/bin/python scripts/validate_scene_migration.py
```

Expected outputs:

- `data/build/historical_model.gpkg`
- `data/build/snapshots/bombay_1640.gpkg`
- `migration/canonical_build_summary.json`
- `migration/canonical_migration_report.json`
- `migration/scene_migration_report.json`

All validation commands must pass before treating a build as usable.

To prove that the active build has no hidden dependency on the old handoff,
pilot, research folders, or previous outputs, run:

```sh
.venv/bin/python scripts/clean_room_test.py
```

Package validation alone still does not import draft or submitted work. For a
reviewed or accepted package, the builder imports `sources.csv`, `claims.csv`,
optional `features.geojson`, `states.csv`, and `model_decisions.csv`; always
rebuild and query the canonical catalogue to confirm the resulting rows.

## Compiling a natural-language view request

Translate the request into explicit inputs:

- observer coordinate;
- observer ground elevation and eye height;
- target year;
- true bearing;
- horizontal field of view;
- maximum visibility distance;
- output aspect ratio and visual style.

Resolve phrases such as “toward Worli” by calculating the bearing to the relevant
canonical feature. Do not substitute a cardinal direction by intuition.

Example:

```sh
.venv/bin/python scripts/42_camera_space_guardrails.py \
  --latitude 19.0466 \
  --longitude 72.8226 \
  --bearing 193.4866 \
  --fov 60 \
  --camera-ground-elevation-m 32.1 \
  --id mount-mary-south-worli \
  --name "Mount Mary Hill looking south-southwest toward Worli"
```

Before image generation, inspect:

- `*_camera_space_manifest.json`;
- `*_camera_space_plate.png`;
- `*_geometry_control.png` and `*_geometry_control_annotated.png`;
- the grayscale files under `*_geometry_masks/`;
- `*_render_guardrails.md`;
- `pre_generation_gate` status.

Do not generate an image when the gate fails. A warning requires explicit review
of its consequences.

## Image generation

Generate only from the approved scene manifest and guardrails. Do not use prior
AI paintings or modern photographs as geographic evidence or composition
references unless the user explicitly requests a controlled comparison.

The image model may decide texture, atmospheric treatment, foliage variation,
figures, and permitted vernacular detail. It may not decide:

- which landmarks exist;
- where a landmark appears;
- whether land is connected across water;
- whether terrain blocks a feature;
- landmark scale;
- whether to add a picturesque church, tower, or fort.

Every registered landmark that falls inside the camera frustum must remain in
the scene inventory. Do not silently remove a structure because its calculated
size is inconvenient. The compiler assigns each landmark a visual-scale class:

- `recognizable_form`: its broad architecture may be shown;
- `simplified_silhouette`: show only its major massing;
- `tiny_accent`: retain it as a tiny roofline or architectural accent, without
  readable doors, windows or ornament;
- `near_subvisual_trace`: retain only the calculated trace or pixel-scale mark;
- `occluded_recorded`: keep it in the manifest but hide it behind the blocking
  terrain or vegetation. Never substitute another structure for it.

Prompts must describe relief and water/land intervals before naming structures.
This prevents the image model from pulling a historically important but distant
landmark forward and compressing the bay or intervening ground around it.

The compiler also emits a flat-colour perspective geometry control from a dense
ray fan. Its dry-land component colours encode topology, not appearance. Supply
the unlabelled control to the image model as the normative shoreline and terrain
reference; use the annotated version only for QA. Never ask the image model to
infer the gaps between a few prose sightlines.

An image-model render is an **unlocked texture source**, not a publishable final.
Run `scripts/44_geometry_locked_compositor.py` with its scene manifest and render
before review. The compositor deterministically removes invented terrain above
the GIS skyline and fills the immediate surface band below it. For strict water,
intertidal and dry-land boundaries, generate separate full-frame texture plates
and pass them through `--water-texture`, `--intertidal-texture` and
`--dry-land-texture`; the compositor clips them to the GIS masks. Never repair
geography by asking the image model to move a hill in prose.

Save project images under `outputs/scenes/<year>/<scene-id>/`. Preserve:

- scene manifest;
- verification plate;
- unlabelled and annotated perspective geometry controls;
- grayscale surface masks and landmass-index mask;
- geometry-locked composite and skyline QA overlay;
- exact final prompt;
- image file;
- render record with model version, checksum, and review status.

Generated images begin with `human_review_status: unreviewed`.

### Camera language and field of view

Translate natural-language framing into an explicit rectilinear horizontal
field of view before compiling geometry. A registered camera calibration takes
precedence over generic language:

- **normal photographic view:** 45–65°;
- **wide view:** 66–90°;
- **broad panorama:** 91–110°;
- **survey panorama:** over 110°, intended for large-format analytical viewing.

Do not silently use a 120° survey panorama for an ordinary human-scale view.
On a flat image it strongly miniaturizes distant terrain even when all GIS
distances and skyline angles are correct. The compiler writes this
classification and any scale warning into `viewpoint.camera_scale`.
When a modern photograph is used for calibration, immutable terrain may inform
bearing, pitch, field of view and DEM residuals. Modern buildings, reclamation,
shoreline and vegetation must not enter the historical snapshot. Register the
observation under `data/evidence/view_calibrations/` and pass it with
`--calibration`; never paste its visual contents into the historical model.
An unlocked image-model render cannot be promoted beyond rejected or unreviewed.

## Tests required after data changes

At minimum run:

```sh
python3 scripts/validate_contribution.py contributions/<contribution-id>
.venv/bin/python scripts/build_canonical_model.py
.venv/bin/python scripts/validate_canonical_migration.py
.venv/bin/python scripts/42_camera_space_guardrails.py --all
.venv/bin/python scripts/44_geometry_locked_compositor.py --manifest <manifest> --render <render> --output <locked-output>
.venv/bin/python scripts/validate_scene_migration.py
git diff --check
```

Also test the changed feature from multiple observer positions and directions.
Regression views prove consistency, not historical correctness.

## Source and licensing safety

- Do not commit copyrighted scans, restricted GIS data, or commercial imagery
  merely because an AI can access them.
- Record links and metadata for restricted material.
- Separate permission to read a source from permission to redistribute it.
- Never invent a licence.
- Mark uncertain rights as restricted until reviewed.
- Keep quotations within applicable limits and preserve source locators.

## Communicating results to the user

The user does not plan to inspect code. Report outcomes in terms of:

- what changed geographically or historically;
- which evidence supports it;
- what remains uncertain;
- which snapshots and scenes were affected;
- whether validation passed;
- links to maps, verification plates, reports, and images.

Do not use successful tests as evidence that the historical interpretation is
correct. Tests establish internal consistency and reproducibility.

## Prohibited shortcuts

AI agents must not:

- infer geography from a generated painting;
- edit the compiled GeoPackage as the only copy of a correction;
- hard-code a landmark into one prompt instead of updating the model;
- delete an inconvenient contradictory claim;
- turn an approximate traditional date into an exact date;
- treat a current building footprint as the proven historical footprint;
- create dense settlements from population guesses without documenting the
  household and compound assumptions;
- render a later fort, church, road, causeway, or reclamation in an earlier
  snapshot;
- silently move a feature until it “looks right” in the image;
- claim a contribution is integrated when only its manifest has been validated.

When evidence is insufficient, preserve the gap and say so.
