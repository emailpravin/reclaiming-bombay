# Mount Mary to Mahim, 1850 workflow test

Test date: 2026-12-06

This test applies [`MAKING_IMAGES.md`](../../MAKING_IMAGES.md) to a calibrated
ground-level view from the Mount Mary summit, facing 102° true toward Mahim in
1850 with a 62° rectilinear field of view.

## Normalized request

- Observer: 19.0469307° N, 72.8225061° E
- Historical ground elevation: 32.06 m
- Eye height: 1.65 m
- Bearing: 102° true
- Field of view: 62°
- Aspect ratio: 2:1
- Visibility limit: 60 km clear-day baseline
- Calibration: `CAL-MOUNT-MARY-BALMORAL-2010-01`, terrain and camera scale only
- Snapshot: `data/build/snapshots/bombay_1850.gpkg`

The named target sets the direction. Rays continue through Mahim to the visible
horizon, including Sion, Trombay, Antop Hill and the Gharapuri/Cannon Hill area.

## Deterministic results

- 1,440 camera rays were compiled, at one ray per control-image pixel or better.
- Earth curvature and standard refraction were applied.
- Mount Mary belongs to the reconstructed Salsette/Bandra dry-land component.
- The nearest dated wet/intertidal boundary is approximately 285 m west.
- The left edge of the frame now retains the broad Bandra landmass: the 71°
  ray remains on dated dry land for approximately 1.89 km, the 75° ray for
  approximately 1.35 km, and the 81° ray for approximately 630 m. The land
  narrows toward the east-southeast centre ray, which first reaches the creek
  at approximately 360 m. This is the expected oblique view of Bandra's
  southern margin, not a narrow peninsula aimed at Mount Mary.
- Six dated render targets are in frame: east/central Bandra settlement,
  Sion Fort, St Michael's Church, Mahim Fort, Mahim settlement and the Makhdoom
  Ali Mahimi mosque-and-shrine precinct.
- The 1845 causeway and the 1848–52 Mount Mary approach road are present.
- The causeway is projected from its ordered surveyed/modelled line vertices,
  joining the Bandra side near the eastern town/road approach. It is not
  replaced by a horizontal band or a picturesque arc across open water.
- The railway, Bandra station, later slaughterhouse and 1904 basilica are absent.

The generated test artifacts are under
`outputs/scenes/1850/mount-mary-mahim-1850-workflow-test/`.

## Defects found and corrected

### Dated output collision

`build_canonical_model.py --year 1850` previously wrote into
`bombay_1640.gpkg` unless a separate output path was supplied. The scene
compiler likewise defaulted to the 1640 snapshot and 1640 output directory.

The default snapshot and output paths now derive from the requested year. The
1640 snapshot was rebuilt and passed its migration validation before the 1850
snapshot was rebuilt separately.

### False shoreline distance

The compiler previously treated every boundary of the dry-land union as a
shoreline. A dated road overlay introduced an internal polygon boundary 16.9 m
from the observer, which was incorrectly reported as water.

Water-edge relationships now use boundaries of wet and intertidal surfaces.
A regression test protects this behavior.

### Missing skyline construction

Sion Fort was previously only a terrain label. Official gazetteer evidence and
the 1812–16 survey support its continued presence in 1850. It is now a dated
landmark at the registered hilltop site, constrained to a subvisual trace about
one pixel high at a 1080-pixel frame width.

### Observer-precinct ambiguity

The 1761 Mount Mary church is now explicitly evaluated as origin context. Its
registered site is approximately 38 m from the camera at a +62.9° offset, well
outside the right edge of this 62° frame. The church is therefore a calculated
exclusion in this view, not an omitted foreground invention.

### Incomplete control set and horizon record

The compiler now emits aligned physical-geometry, natural-surface,
dated-construction and combined camera plates. Compressed surface sequences are
retained to the complete ray limit rather than stopping after 15 km.

### Missing Bandra land and false causeway arc

The earlier compiler treated the 1954 coastline only as evidence for removing
modern fill. It did not allow positive historical evidence to restore terrain
that the coarse base reconstruction had classified as tidal or open water.
That erased much of the Mount Mary–Hill Road–station side of Bandra and made
the causeway appear to turn toward Mount Mary.

The 1850 contribution now contains two explicit, uncertainty-labelled positive
land envelopes: a conservative Bandra historic-core envelope supported by the
1840 harbour chart, nineteenth-century town/road descriptions and the later
survey geometry; and the mapped Mahim land core traced from the 1812–16
survey. Where these envelopes convert a wet base cell to dry land, the dated
terrain compiler restores the raw bare-earth elevation. Existing dry-land
vegetation is preserved. The constructed causeway height is then applied last,
so the embankment remains distinct from both shores.

The route projector formerly reduced a line to its minimum and maximum screen
positions and drew a horizontal strip. It now samples each ordered route every
25 m and projects every sample by bearing, distance and elevation angle. The
causeway and its Mount Mary approach road are separate projected features.

Before camera projection, a plan-space audit now confirms that both causeway
ends meet non-constructed dated dry land and that the route actually crosses a
wet/tidal zone. That audit passes for the corrected 1850 snapshot.

## Research-coverage audit

| Visible band | Existing support | Result | Reason |
|---|---|---|---|
| Origin and foreground | Calibrated terrain; 1761 Mount Mary church state and camera relationship | `pass` | The church is 38 m away but outside image-right; it must not appear in this frame. |
| Near Bandra slope and tidal margin | Terrain, surface, regional land-cover model, natural-surface control and 1850 settlement estimate | `pass_with_uncertainty` | Exact individual vegetation and domestic-building placement remains reconstructive. |
| Mahim and causeway | Causeway dates and dimensions, period lithograph, church/shrine/fort states, settlement brackets | `pass_with_uncertainty` | Individual domestic-building placement remains reconstructive; landmark scale and position are constrained. |
| Sion and Antop middle/far distance | Terrain anchors, official Sion history and 1812–16 mapped fort site | `pass_with_uncertainty` | Sion Fort is constrained to a tiny trace. No evidence-backed monumental Antop skyline feature was found for 1850, so Antop remains terrain only. |
| Trombay and harbour horizon | DEM terrain anchors and regional surface model | `reviewed_warning` | Terrain silhouette is supported; unresolved fine land cover must remain subdued and cannot carry invented landmarks. |
| Full horizon | Regional DEM and compressed surface sequences to the 60 km ray limit | `reviewed_warning` | Many skyline cells fall outside the detailed historical surface/land-cover model; only terrain silhouette and atmospheric low-detail treatment are permitted there. |

## Control-plate audit

Available:

- physical geometry control;
- natural-surface control;
- dated-construction control;
- combined control;
- annotated QA control;
- sky, water, intertidal, dry-land and landmass masks;
- structured landmark, settlement and route constraints.

Known limitation:

- Construction masses are camera-aligned and scale-constrained, but footprint
  orientation and complete three-dimensional mutual occlusion remain
  approximate.

## Outcome

**`pass_with_reviewed_warnings` — image generation may proceed.**

The deterministic pre-generation gate passes. The reviewed warnings permit
generic, low-detail terrain and vegetation only where the historical
surface/land-cover model is incomplete. They do not permit invented landmarks,
precise distant settlements or changes to the calculated skyline and topology.

The two pre-correction aquatint files retained in the scene folder are rejected
legacy outputs and must not be used as evidence, calibration or composition
references. This workflow test regenerated only deterministic control
artifacts; no replacement painting was generated.
