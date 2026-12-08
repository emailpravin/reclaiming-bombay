# Bombay 1640 view-generation architecture

> [`MAKING_IMAGES.md`](../MAKING_IMAGES.md) is the normative, geography-neutral
> image-making workflow. This document describes the current implementation and
> its archived pilot lineage; where implementation is incomplete, the workflow
> specification governs.

> **Migration status:** the geography-neutral, time-aware architecture is now
> active. “Bandra–Mahim” is only the name of the initial research contribution,
> not a database boundary or camera type. New work must follow
> [`DATA_MODEL.md`](DATA_MODEL.md), [`CONTRIBUTING_DATA.md`](CONTRIBUTING_DATA.md),
> and [`MIGRATION_PLAN.md`](MIGRATION_PLAN.md). Stage 1/Stage 2 below describe
> the archived pilot lineage and compatibility mapping only.

The first migration milestone now passes. `scripts/build_canonical_model.py`
produces the canonical catalogue and 1640 snapshot, and the camera compiler uses
that snapshot by default. The clean-room test proves that active builds do not
read `archive/legacy/`. See the reports under `migration/`.

## 1. System purpose

The project converts a chosen historical viewpoint into a geographically constrained reconstruction of Bombay around 1640.

The user supplies:

- an observer longitude and latitude;
- a true-north bearing;
- a horizontal field of view;
- optionally, eye height, camera-ground elevation, maximum distance and output aspect ratio.

The system then separates the work into two fundamentally different operations:

1. **Deterministic geospatial compilation:** calculate what lies in the frame, in what left-to-right order, at what distance and scale, and whether terrain or vegetation screens it.
2. **Generative rendering:** ask an image model to express that compiled scene as an aquatint, painting or photorealistic reconstruction without changing its geography.

The current implementation is a research pipeline and command-line scene compiler, not yet an interactive application or database service.

## 2. Architectural overview

```mermaid
flowchart LR
    A[Historical sources and modern reference data] --> B[Research and reconstruction build]
    B --> C[(Stage 1 GeoPackage)]
    B --> D[Corrected 1640 DEM]
    B --> E[Source register]
    F[Area-specific research claims] --> G[(Stage 2 GeoPackage)]
    H[Landmark coordinate registry] --> G
    C --> G
    D --> I[Camera-space compiler]
    C --> I
    G --> I
    J[Viewpoint, bearing and FOV] --> I
    I --> K[Camera manifest]
    I --> L[Render guardrails]
    I --> M[Controlled visual prompt]
    I --> N[Verification plate]
    I --> Q[Perspective geometry control]
    M --> O[Image-generation model]
    K --> O
    Q --> O
    O --> R[Unlocked texture render]
    Q --> S[Geometry-locked compositor]
    R --> S
    S --> P[Painting or photographic reconstruction]
    P -. future automated visual QA .-> K
```

The authoritative path runs left to right. Generated paintings never flow back into the geographic databases and are explicitly forbidden as composition references for later views.

## 3. What is pre-stored

### 3.1 Stage 1: regional geographic model

Archived original: `archive/legacy/Bombay_1640_handoff/`

Active migrated inputs: `contributions/initial-bombay-1640-pilot/data/` and
`data/base/terrain/`. Canonical output: `data/build/historical_model.gpkg`.

The reviewed `contributions/foundational-geology-soils/` package adds a
reproducible GSI/NGDR 1:50,000 lithology subset and registered NBSS regional
soil-association evidence. These are foundational substrate constraints, not
dated historical surface states; they enter a snapshot only after review and an
explicit model decision.

Stage 1 is the reusable regional model. It is intended to answer questions that do not depend on a particular camera:

- reconstructed 1640 land, water, intertidal ground and shore character;
- bare-earth elevation;
- vegetation and crop communities;
- rivers, creeks and tidal channels;
- evidence points for settlements and landmarks;
- modern disturbances and historical terrain corrections;
- validation points and reference profiles.

Primary files:

| File | Role |
|---|---|
| `bombay_1640.gpkg` | Vector database in EPSG:32643 |
| `terrain_1640_best_estimate.tif` | Corrected 30 m terrain used for visibility |
| `fabdem_raw_regional.tif` | Uncorrected regional FABDEM reference |
| `sources.csv` | Source and provenance register |
| `bombay_1640.qgz` | QGIS presentation and inspection project |

Stage 1 is not a literal survey of 1640. It is a documented reconstruction made from elevation, later surveys, historical evidence and explicit modelling rules. Evidence and inference are stored separately through `source_id`, `evidence_class` and `confidence` fields.

### 3.2 Stage 2: Bandra–Mahim historical model

Archived original: `archive/legacy/Bombay_1640_stage2_bandra_mahim/`

Active migrated inputs: `contributions/initial-bombay-1640-pilot/`. Dated
compiled output: `data/build/snapshots/bombay_1640.gpkg`.

Stage 2 adds the details needed to render Bandra–Mahim scenes:

- landmark dimensions, materials, roof forms and negative constraints;
- site elevations and coordinate provenance;
- settlement uncertainty envelopes and household-compound ranges;
- schematic historical paths and ferry connections;
- benchmark viewpoints and view fans;
- a documented surface exception at Santa Ana.

Primary files:

| File | Role |
|---|---|
| `bandra_mahim_stage2.gpkg` | Area-specific vector database |
| `bandra_mahim_1640_claims.csv` | Historical claim register copied into the handoff |
| `bandra_mahim_landmark_coordinates.csv` | Portable copy of coordinate sources and uncertainties |
| `validation_report.json` | Geometry and record-count checks |

The migrated coordinate register is
`contributions/initial-bombay-1640-pilot/coordinates.csv`. Landmark coordinates
are not embedded in Python. The build requires every landmark ID to have one
unique registered coordinate, a source URI and a positive uncertainty.

### 3.3 Pre-stored semantic instructions

The databases contain more than geometry. They also store instructions used by the renderer:

- `visual_description`: historically appropriate visual form;
- `negative_constraints`: architectural forms that must not appear;
- `height_low_m`, `height_best_m`, `height_high_m`: uncertainty envelope;
- `footprint_length_m`, `footprint_width_m`: scale calculation;
- `valid_from`, `valid_to`: temporal filtering;
- vegetation height, density and porosity;
- settlement counts, materials, occupations and roof forms;
- coordinate source, uncertainty and verification status.

These fields are pre-stored research conclusions. They are not improvised again for every image.

## 4. Database architecture

There is currently no Postgres or cloud database. Each GeoPackage is a portable SQLite spatial database, while elevation is stored as GeoTIFF rasters.

### 4.1 Stage 1 GeoPackage

| Logical group | Layers | Purpose |
|---|---|---|
| Historical surface | `surface_1640`, `hydrology_1640`, `hydrology_1640_areas` | Land/water sequence, shores, creeks and tidal ground |
| Ecology | `landcover_1640` | Vegetation, crops, canopy and porous screening |
| Human evidence | `settlement_evidence`, `settlement_model_1640`, `landmark_evidence`, `landmark_model_1640` | Regional names, presence claims and temporal status |
| Terrain integrity | `modern_disturbance`, `terrain_corrections`, `terrain_validation_points` | Corrections and limitations of modern elevation data |
| Operations | `test_viewpoints`, `historical_areas_1640`, `selectable_area`, `dem_footprint` | Supported area and benchmark inputs |
| QA | `validation_profiles` | Precomputed diagnostic sight lines |

### 4.2 Stage 2 GeoPackage

| Layer | Key | Important relationships |
|---|---|---|
| `landmarks_stage2` | `landmark_id` | `evidence_ids` → claim register; coordinate fields → coordinate register |
| `settlement_zones_stage2` | `settlement_id` | `evidence_ids` → claim register |
| `routes_stage2` | `route_id` | `evidence_ids` → claim register |
| `surface_exceptions_stage2` | `exception_id` | Corrects a documented Stage 1 site conflict without altering Stage 1 |
| `benchmark_viewpoints` | `viewpoint_id` | Input cameras |
| `benchmark_view_fans` | `viewpoint_id` | Plan-space camera footprints |
| `benchmark_target_visibility` | `viewpoint_id`, `target_id` | Coarse precomputed benchmark results |

The logical relationships are enforced by build-time validation rather than SQLite foreign-key constraints. Source CSVs remain important because GeoPackage is the compiled spatial product, not the only research record.

### 4.3 Raster data

`terrain_1640_best_estimate.tif` is the visibility surface. It has an effective resolution of approximately 30 m. Water and historically intertidal modern fill are replaced by nominal historical surface heights; documented correction polygons explain every changed region.

The DEM does not contain earth-curvature corrections. Curvature and the 7/6 effective-earth-radius refraction model are applied during each camera calculation.

### 4.4 Generated per-view documents

Each compiled view receives a folder under `outputs/scenes/<year>/<scene-id>/`
containing:

| Artifact | Authority |
|---|---|
| `*_camera_space_manifest.json` | Machine-readable geographic contract |
| `*_render_guardrails.md` | Human-readable rejection checklist |
| `*_visual_generation_prompt.md` | Deterministically generated prompt with a closed landmark inventory |
| `*_camera_space_plate.png` | Diagnostic view of land/water rays, skyline and target order |
| `*_geometry_control.png` | Unlabelled perspective surface and landmass-topology control supplied to image generation |
| `*_geometry_control_annotated.png` | Labelled QA version of the same deterministic projection |
| `*_geometry_masks/` | Pixel-accurate sky, water, intertidal, dry-land and landmass-index masks |
| `*-geometry-locked*.png` | Post-generation image whose skyline is clipped to the deterministic GIS mask |
| `*-skyline-qa.png` | QA overlay showing the locked terrain boundary |
| `*_build_summary.json` | Output locations and gate status |

These are derived artifacts. If source data changes, they must be regenerated.

## 5. What is analysed on the fly

`scripts/42_camera_space_guardrails.py` performs the following deterministic analysis for every new viewpoint:

1. Convert the input longitude and latitude into EPSG:32643.
2. Determine camera elevation from the DEM or an explicit surveyed override.
3. Apply dated terrain overrides: restore registered positive-land corrections
   from raw bare-earth terrain, then apply explicit constructed heights.
4. Run a north-up plan-space topology audit. Constructed embankments must join
   dated non-constructed dry land at both ends and, when declared, cross a
   dated wet/tidal zone.
5. Convert the true bearing and field of view into signed image offsets: negative is image-left and positive is image-right.
6. Cast terrain, surface and connected-landmass rays through the frame at an adaptive horizontal interval: at least one geographic ray per control-image pixel and never coarser than the requested maximum (0.25 degrees by default), with approximately 30 m samples along each ray.
7. Apply earth curvature and standard refraction.
8. Find the terrain skyline and the sequence of dry land, intertidal ground and open water along every ray.
9. Calculate bearing, distance and screen position for every in-frame landmark and settlement zone.
10. Project dated linear features from ordered samples along their actual line
    geometry; do not replace them with screen-wide bands.
11. Compare each landmark's low/best/high height range with intervening terrain to classify it as robustly visible, marginal or occluded.
12. Apply vegetation as porous screening using stored landcover height and porosity. Vegetation is not treated as an opaque terrain wall.
13. Calculate apparent angular height and width, plus approximate pixel size for a 1080-pixel-wide frame.
14. Sort all targets into locked left-to-right order.
15. Generate the JSON contract, checklist, prompt and verification plate.
16. Render unlabelled and annotated perspective geometry controls from the dense ray fan; the unlabelled control is the normative image-generation reference.
17. Run a pre-generation gate. Missing target scale, visibility analysis, coordinate provenance, dense-ray coverage, plan topology or landmass topology causes failure.

No language model is required for these steps. Re-running the compiler with the same data and inputs should produce the same result.

The camera manifest also classifies rectilinear views by perceptual intent.
A 45–65° field is a normal photographic view; 66–90° is a wide view;
91–110° is a broad panorama; and a field wider than 110° is a survey panorama.
The latter is geographically valid but visibly miniaturizes distant terrain on
a flat display, so it must not be substituted for a natural-scale human view.
Rectilinear screen positions are calculated with the tangent projection in both
axes. Ray bearings are therefore non-uniform in angle but uniformly spaced on
the image plane; apparent landmark dimensions use the same focal length.
Registered modern photographs may calibrate immutable terrain and camera
parameters, but never historical shoreline, architecture or land cover. Their
source locator, crop, camera uncertainty, tie points and solved parameter ranges
live under `data/evidence/view_calibrations/` and are referenced from the scene
manifest.

## 6. What AI generates

### 6.1 During research development

AI can help locate sources, summarize historical evidence, suggest confidence classifications and draft visual descriptions. Those suggestions do not become runtime truth automatically. Accepted conclusions are written into a source register, claim register, coordinate register or GeoPackage field, where they become inspectable and reproducible.

Therefore, some stored interpretations may be **AI-assisted research judgements**, but they are persisted and labelled before view generation. Their uncertainty is represented by evidence class, confidence, ranges and notes.

### 6.2 During a view request

The controlled prompt is produced by a Python template, not composed freely by AI. It contains:

- camera direction and field of view;
- representative left, centre and right water/land intervals before any
  architectural description;
- a dense camera-space surface projection that distinguishes connected dry-land components and intervening water;
- exact left-to-right landmark inventory;
- calculated screen fraction, distance and apparent size;
- a visual-scale class and maximum render envelope for every landmark;
- terrain and vegetation visibility rules;
- settlement constraints;
- automatic rejection conditions.

The landmark inventory is closed but non-destructive: every registered
in-frame structure remains present in the manifest. A visible feature may be a
recognizable form, simplified silhouette, tiny accent or near-subvisual trace.
An occluded feature remains recorded as hidden. Historical importance never
authorizes enlargement, movement or omission, and tiny features may not receive
legible architectural detail.

The image model generates an unlocked texture render: texture, foliage, figures,
clouds, architectural appearance within the supplied ranges, and the requested
artistic medium. It is not publishable until the deterministic compositor has
locked it to the GIS skyline. Optional class-specific texture plates allow the
same compositor to lock water, intertidal and dry-land boundaries exactly.

The model is **not authorised to decide**:

- which landmark exists;
- where it appears horizontally;
- how large it is;
- whether a distant structure should be enlarged merely to make it readable;
- whether it is behind terrain;
- whether water separates two land masses;
- whether an additional church, fort, mosque or tower would look picturesque.

### 6.3 Post-generation enforcement and remaining review

The skyline boundary is now enforced deterministically by
`scripts/44_geometry_locked_compositor.py`, and the compiler emits masks for all
principal surface classes. A human still checks landmark presence, duplication,
architecture and semantic texture. Automatic recognition of misplaced or
duplicate landmark-like structures remains future work.

## 7. Source-of-truth hierarchy

When two artifacts disagree, use this order:

1. Source documents and registered evidence.
2. Source and coordinate CSV registers.
3. Stage 1 and Stage 2 GeoPackage layers plus the corrected DEM.
4. Camera-space manifest generated from those databases.
5. Render guardrails and controlled prompt.
6. Generated painting or photograph.

The image is always the least authoritative artifact. It is an interpretation of the model, never evidence for the next image.

## 8. Failure prevention

The architecture now addresses the earlier St Michael error in several places:

- landmark coordinates live in a separate source-backed registry;
- every coordinate has uncertainty and verification status;
- exact registry coverage and uniqueness are checked at build time;
- coordinate provenance travels into every camera manifest;
- target order is calculated from signed bearings rather than inferred visually from a plan map;
- prompts use a closed landmark inventory;
- each landmark may be depicted at most once;
- generic settlement buildings may not acquire religious, military or monumental silhouettes;
- old photographs, previous paintings and north-up maps are forbidden as composition references.

## 9. Current limitations

- Terrain resolution is 30 m, so small summits, ridges and fort platforms can be smoothed or shifted.
- Several historical coordinates are current-site proxies or provisional interpretations rather than surveyed seventeenth-century footprints.
- Polygon-level settlement detail remains strongest in Bandra–Mahim. Accepted
  contribution packages now add source-backed landmark and contextual human
  geography elsewhere; the first such package covers Girgaum, Back Bay and
  Malabar Hill for 1640–1700.
- Settlement polygons are uncertainty envelopes, not cadastral boundaries.
- Historical vegetation is community-level modelling rather than individual-tree placement.
- Rivers outside reconstructed tidal areas often follow modern courses.
- The reconstruction is fixed to approximately 1640; temporal interpolation is not implemented.
- The image model can still disobey spatial instructions, which is why human review remains required.

## 10. Recommended internal application architecture

For the proposed private application, the smallest clean architecture is:

1. **Map interface:** choose a point, drag a bearing arrow, set field of view and visual style.
2. **View compiler service:** invoke the existing deterministic camera compiler and refuse rendering unless the pre-generation gate passes.
3. **Manifest viewer:** show the calculated skyline, water bands, landmark order and uncertainties before spending an image-generation request.
4. **Image-generation adapter:** send only the controlled prompt and permitted style references to the OpenAI image model.
5. **Artifact store:** retain the input parameters, data version, manifest, prompt, output image and review status together.
6. **Review step:** approve, reject or regenerate without editing geographic facts inside the prompt.

For a single-user local application, GeoPackage plus GeoTIFF remains sufficient. PostGIS and cloud-optimised rasters would become useful only if multiple concurrent users, remote deployment or versioned regional expansion were required.

## 11. Rebuild path

The principal build sequence is:

```text
Stage 1 source preparation
    → scripts/30_handoff_dem.py
    → scripts/31_get_disturbance_osm.py
    → scripts/32_handoff_build.py
    → scripts/33_handoff_qgis.py
    → scripts/34_handoff_qa.py

Bandra–Mahim research and coordinates
    → scripts/40_stage2_bandra_mahim.py

Any viewpoint
    → scripts/42_camera_space_guardrails.py
    → camera manifest + guardrails + prompt + control plate + masks
    → image generation as unlocked texture
    → scripts/44_geometry_locked_compositor.py
    → human geographic review
```

The build scripts are the implementation; the GeoPackages and rasters are compiled data; the camera manifest is the contract; and the generated image is the final, non-authoritative presentation layer.
