# Historical landscape data model

This project separates historical evidence from reconstructed geography and from
generated scenes. A map, story, photograph, GIS layer, or scholarly assertion is
first registered as a source. Claims extracted from it remain attributable to
that source. A dated geographic model is then built from accepted claims.

```text
source -> claim -> feature/state/geometry -> dated snapshot -> scene -> image
```

The generated image is never evidence for another reconstruction.

## Stable identities and changing states

A `feature` is the stable identity of something such as St Andrew's Church,
Mahim village, a creek, a route, or a cultivation area. Names, form, status, and
geometry may change independently through time.

The canonical logical entities are:

| Entity | Purpose |
|---|---|
| `source` | Bibliographic, archival, oral, cartographic, photographic, or digital source |
| `claim` | One attributable assertion extracted from a source |
| `feature` | Stable identity of a place, object, route, settlement, or natural feature |
| `feature_name` | A name and the period, language, and authority for which it applies |
| `feature_state` | Time-varying description, status, form, dimensions, or population |
| `geometry_version` | Time-varying point, line, polygon, or uncertainty envelope |
| `model_decision` | The project's current interpretation of one or more claims |
| `raster_dataset` | A gridded variable such as elevation, land cover, or canopy height |
| `research_coverage` | Where research is complete or incomplete by theme and period |
| `scene` | A reproducible query using observer, year, bearing, and field of view |

Feature types do not define research regions. Bandra, Mahim, Worli, and Trombay
features coexist in one continuous model. A camera view dynamically selects the
features that intersect its view cone.

## Historical and database time

Records distinguish two kinds of time:

- `valid_from` and `valid_to`: when the assertion or state applies historically;
- `recorded_at` and `superseded_at`: when it was part of this database.

Approximate or disputed dates must retain their qualifiers. A traditional date
of 1640 is not converted into a false exact date.

## Uncertainty

Uncertainty is multidimensional and must not be collapsed prematurely into one
score. Where applicable, records carry:

- source reliability;
- temporal precision;
- horizontal and vertical positional uncertainty;
- confidence that the feature existed in the target period;
- confidence in reconstructed form or dimensions;
- whether the conclusion is documented, inferred, plausible, or speculative.

## Vector and raster roles

Discrete objects and boundaries use vectors. Continuous or densely sampled
surfaces use rasters.

| Data | Preferred form |
|---|---|
| Landmarks, settlements, routes, rivers | Vector |
| Shoreline and land/water areas | Vector, optionally compiled to raster |
| Known fields and vegetation boundaries | Vector |
| Elevation, slope, canopy height | Raster |
| Modelled land cover or settlement density | Raster or vector, depending on evidence |
| Sources and claims | Relational tables |

A 10 m or 30 m historical grid is a compiled snapshot, not the authoritative
research record. It can be regenerated from accepted feature states and model
rules for a requested year.

## Evidence is not the same as reconstruction

Conflicting claims are retained. A model decision records which interpretation
is currently used and why; it does not erase alternatives.

```text
claim A: chapel founded in 1640
claim B: chapel restored in 1640
model decision: probably present by 1640; form uncertain
```

GIS data is also evidence rather than automatic truth. Its CRS, scale,
resolution, date, georeferencing error, transformations, and licence must be
recorded.

## Scene compilation

A scene is defined by inputs, not by presumed destinations:

```text
observer coordinate
target year
true bearing
field of view
observer height
maximum visibility distance
atmospheric assumptions
```

The compiler queries all temporally valid features intersecting the view cone,
samples terrain and environmental rasters, calculates occlusion and apparent
scale, and emits a human-readable verification package before image generation.

## Storage implementation

The current single-user implementation uses:

- GeoPackage/SQLite for relational and vector data;
- GeoTIFF for gridded surfaces;
- JSON for contribution manifests and scene contracts;
- CSV for simple, reviewable source and claim exchange;
- QGIS for inspection and research.

The logical model is deliberately portable to PostGIS if multi-user editing or
server deployment later requires it.
