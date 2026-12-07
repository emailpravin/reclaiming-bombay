# Making Images

This is the authoritative workflow for producing a geographically constrained
historical image from this repository. It applies to every supported
geography, including places without historical names.

The essential rule is:

```text
evidence -> dated geographic scene -> full-horizon visibility -> research coverage -> control plates -> generated image -> review
```

A generated image is an interpretation. It is never evidence and must never be
used to correct the geographic or historical model.

## Quick instruction for an AI assistant

Give an AI coding assistant access to this repository and say:

> Read `AGENTS.md` and `MAKING_IMAGES.md` completely. Generate a historical
> view for my requested observer location, year, direction and field of view.
> Calculate the complete visible scene to the human horizon. Use every accepted
> contribution that intersects the view. Audit research coverage before image
> generation; if a visually significant area is unsupported, stop and prepare
> a research contribution instead of inventing it. Use deterministic
> camera-space control plates for geography and dated construction. Treat the
> image model as a renderer, not a source of geographic truth.

## 1. Normalize the request

Convert natural language into explicit inputs:

- observer latitude and longitude;
- requested year or date interval;
- historical ground elevation and eye height;
- true bearing;
- rectilinear horizontal field of view;
- pitch and aspect ratio;
- atmospheric-visibility assumption;
- requested visual medium.

A named destination determines direction. It does **not** define the end of
the scene. “Mount Mary looking toward Mahim” means centre the view on Mahim and
continue every sight line through and beyond Mahim to the visible horizon.

Modern place names may be used as lookup labels. They do not prove that the
same name, boundary or settlement existed in the requested year.

## 2. Load accepted evidence

Build the historical model from every contribution package marked `reviewed`
or `accepted`. Do not read historical truth directly from a previous painting,
an old prompt or an unreviewed AI summary.

The authority order is:

1. registered sources;
2. atomic claims;
3. reviewed identities, dated states, geometries and model decisions;
4. canonical historical catalogue;
5. dated snapshot;
6. compiled scene contract;
7. control plates and prompt;
8. generated image.

Lower levels cannot silently revise higher levels.

## 3. Build the dated geographic scene

### 3.1 Base terrain and water

Load the underlying physical geography:

- terrain elevation;
- islands and connected landmasses;
- rivers, creeks and channels;
- coastline and water bodies;
- permanent water, intertidal ground and dry land;
- natural ridges, hills and valleys;
- substrate, soil or wetness where available.

Record the terrain source, CRS, resolution, vertical datum, uncertainty,
coverage and known modern disturbance.

### 3.2 Dated physical modifications

Apply evidence-backed changes that existed by the requested date:

- reclamation and landfill;
- causeways, embankments and seawalls;
- excavations, quarries and reservoirs;
- roads and substantial engineered routes;
- forts, ramparts and major buildings;
- settlement masses when their extent and height are supported;
- vegetation capable of screening a view.

These modifications must remain separate from the base terrain record while
participating in the dated visibility calculation. Free-form image-model
invention must never enter this layer.

The dated surface compiler may also apply an evidence-backed positive-land
correction when a coarse base reconstruction wrongly classifies documented
historical land as water or tidal ground. Such a correction must be a dated,
uncertainty-labelled feature with sources and a model decision. It must not
silently edit the base layer. Restore terrain from a registered bare-earth
source or another declared method, then apply constructed heights such as
embankments after the land correction.

### 3.3 Natural surface

Add dated or best-estimate natural cover:

- soil and substrate;
- hydrology and seasonal wetness;
- crops and cultivated fields;
- vegetation community;
- canopy or crop height;
- vegetation density and porosity;
- shoreline material.

Record uncertainty when a regional ecological analogue is used instead of a
site-specific source.

## 4. Calculate the complete human-visible scene

Cast deterministic camera rays across the full image plane. Continue each ray
until it reaches:

- the terrain horizon;
- the Earth-curvature horizon;
- the limit imposed by atmospheric visibility;
- or the edge of the registered terrain coverage.

Apply Earth curvature and the declared refraction model. Do not truncate the
scene at the named destination or at an arbitrary administrative boundary.

For every ray, preserve:

- true bearing and signed image offset;
- terrain skyline angle and distance;
- sequence of dry land, tidal ground and water;
- connected-landmass identity;
- dated constructed surfaces and occluders;
- natural-cover class;
- the feature responsible for the visible horizon.

Divide the scene into immediate foreground, near ground, middle distance, far
distance and horizon. These bands are calculated from distance and apparent
scale, not from picturesque composition.

## 5. Run spatial relationship tests

Before interpreting the scene, check at minimum:

- observer distance and bearing to the nearest reconstructed water edge;
- landmark distance and bearing to the nearest water edge;
- target distance and true bearing from the observer;
- reverse direction from the target back to the observer;
- N/E/S/W and finer compass direction;
- agreement between bearing, signed screen offset and left/centre/right
  placement;
- agreement between the requested year, snapshot metadata, snapshot filename
  and scene-output directory;
- connected-landmass identity at observer and target;
- intervening water between different landmasses;
- terrain, constructed-feature and vegetation occlusion;
- apparent angular and pixel size;
- full-horizon coverage in every camera column.

Run a north-up plan-space topology audit before camera projection. This audit
is a mandatory preprocessing check, not a composition reference. At minimum:

- a causeway or embankment must retain its ordered line geometry;
- both ends must meet dated non-constructed dry land within the declared
  positional tolerance;
- a feature declared to cross water must intersect dated wet or tidal ground;
- landmarks must be checked against dated dry land;
- settlement envelopes must report their dated dry-land fraction.

Water-edge distance must be measured against dated wet or intertidal surfaces,
not every boundary of a dry-land polygon. Tiling seams, road overlays and model
gaps are not shorelines.

A failed directional, shoreline or topology test blocks image generation.

## 6. Audit research coverage

Identify every geographic area that is visibly significant at the:

- origin;
- foreground;
- named directional target;
- middle and far distance;
- horizon;
- intervening land and water.

Modern names may be attached as convenient search labels. Each area still
needs a stable geometry and dated historical states.

For every visible area, audit whether the requested date has adequate evidence
for:

- terrain and shoreline;
- land, water and tidal state;
- vegetation, crops and land use;
- dated physical modifications;
- settlement presence, extent and density;
- important landmarks and architecture;
- routes and transport;
- occupations and visible human activity.

Required research depth depends on apparent scale:

- **foreground:** detailed land use, structures, paths and vegetation;
- **middle distance:** settlement texture, major land use and landmarks;
- **far distance:** broad settlement pattern and large structures;
- **horizon:** terrain silhouette and skyline-changing construction.

The audit outcome is:

- `pass` — evidence is adequate at the required visual scale;
- `warning` — generic or explicitly uncertain treatment is acceptable;
- `research_required` — a significant visible area is unsupported.

If research is required, do not generate the final image. Create a research
contribution, validate and review it, rebuild the dated snapshot and repeat the
audit. “Not registered” must never be treated automatically as “did not
exist.”

## 7. Project dated human features

After the full geographic scene is known, project every registered feature:

- buildings and landmarks;
- settlements;
- roads, causeways and ferry routes;
- fields, gardens and working landscapes;
- fishing, trade, worship, farming and other activity zones.

For each landmark, calculate:

- camera bearing and distance;
- signed image position;
- apparent width and height;
- distance to water and landmass identity;
- visibility against terrain, dated construction and vegetation;
- coordinate, height and form uncertainty;
- permissible visual-detail class.

An occluded feature stays recorded but hidden. Historical importance does not
permit enlargement, relocation or duplication.

## 8. Produce camera-space control plates

Control plates supplied to the image model must use the camera perspective,
not a north-up map. North-up dated maps are nevertheless required upstream for
surface compilation and plan-topology QA; they must not be used by the image
model as the final perspective or composition reference.

The desired control set is:

1. **Physical geometry plate** — terrain, hills, land, water, tidal ground,
   shoreline and connected landmasses.
2. **Natural surface plate** — soil, substrate, wetness, crops, vegetation
   class, height and density.
3. **Dated construction plate** — reclamation, embankments, roads, buildings
   and other supported occluders as simplified geometry.
4. **Combined plate** — the complete dated scene geometry seen by the camera.
5. **QA plate** — labelled version for human inspection only.
6. **Masks** — sky, water, intertidal, dry land, landmass IDs and important
   dated features.

The plates control position, dimensions, topology and occlusion. Structured
text controls identity, materials, historical form and uncertainty.

Linear features must be projected from ordered, regularly sampled route
vertices. Do not collapse a route to a left/right screen extent or render it as
a generic horizontal strip.

## 9. Run the pre-generation gate

Do not generate when any mandatory check fails. The gate must confirm:

- camera inputs are explicit;
- full-horizon rays compiled at the required density;
- land-water topology is resolved;
- spatial relationship tests pass;
- research coverage passes or reviewed warnings are accepted;
- every visible landmark has coordinate provenance and scale limits;
- dated construction is present only where supported;
- forbidden later features are excluded;
- control plates and masks exist and match the scene manifest.

## 10. Generate the image

Give the image model:

- the unlabelled camera-space control plates;
- the structured scene manifest;
- the closed landmark inventory;
- settlement and activity-zone constraints;
- architectural and material descriptions;
- negative constraints;
- the requested visual style.

The image model may choose texture, clouds, minor foliage variation, figures
and everyday detail inside permitted zones. It may not decide geography,
topology, landmark position, scale, visibility or the existence of a
monumental structure.

The first render is an unlocked texture source, not a final reconstruction.

## 11. Lock and review the result

Apply deterministic geometry masks and the skyline compositor. Then review:

- terrain silhouette and horizon;
- shorelines and water gaps;
- landmass separation;
- dated construction;
- landmark presence, scale and architecture;
- settlement density;
- natural cover and activity;
- forbidden modern or later features;
- visual quality and uncertainty.

Preserve the manifest, coverage audit, control plates, masks, prompt, unlocked
render checksum, locked image, QA overlay and human-review status.

## 12. Current implementation status

The current compiler already provides:

- dense rectilinear terrain and surface rays;
- a default 60 km terrain search distance;
- Earth curvature and standard refraction;
- terrain skyline and connected-landmass topology;
- land, water and intertidal masks;
- landmark and settlement projection;
- terrain and porous-vegetation visibility;
- apparent scale and closed landmark inventory;
- observer/target compass relationships and water-edge distance tests;
- geometry control, prompt, guardrails and skyline locking.

The following are required by this specification but remain partial or manual:

- complete land-water and natural-layer description to the full horizon;
- a separate pixel-aligned natural-surface plate;
- a separate dated-construction plate;
- buildings and settlement masses as comprehensive three-dimensional
  occluders;
- automatic research-coverage intersection and scoring;
- automatic detection of an important but entirely unregistered feature;
- automatic semantic recognition of misplaced structures in a generated
  image.

Until those checks are automated, an AI agent must perform and record them
explicitly. It must not describe a manual judgement as a passed deterministic
test.

## Required output record

Every publishable reconstruction should retain:

```text
request
camera parameters
dated snapshot identifier
source and model versions
visible-area research audit
spatial test results
scene manifest
control plates and masks
exact generation prompt
unlocked render checksum
geometry-locked output
QA overlay
human review status and notes
```

The same inputs and model version should reproduce the same calculated scene.
The generated pixels may differ, but the geography, visibility, scale limits
and permitted historical content should not.
