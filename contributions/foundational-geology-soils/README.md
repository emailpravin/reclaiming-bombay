# Foundational geology and broad soil associations

This reviewed contribution adds two different kinds of evidence for the Bombay
islands, Salsette, and their immediate mainland setting:

1. a reproducible spatial subset of the Geological Survey of India / National
   Geoscience Data Repository 1:50,000 lithology layer; and
2. official ICAR-NBSS&LUP descriptions and catalogue metadata for broad soil
   associations in Maharashtra and the Konkan coast.

The distinction matters. The geology source is available as CC0 geometry and
can be clipped into the repository. The NBSS 1:250,000 layer can be viewed by
WMS, but its WFS is disabled and the portal does not state permission to
redistribute its underlying vectors. Consequently this package records the
official soil evidence and the documented Konkan association, but does **not**
invent or trace local soil polygons.

## Geology layer

`data/gsi_ngdr_lithology_50k_bombay_salsette.geojson` contains 332 source
features clipped to WGS84 bounding box `72.68,18.84,73.10,19.40`. It preserves
the upstream age, supergroup, group, formation, member, lithology, stratigraphy,
toposheet, and identifier fields. The source is modern geological mapping, not
a 1640 land-surface reconstruction. It is suitable as stable substrate evidence
when combined with dated shorelines and modern-disturbance masks.

Regenerate it without downloading the national file:

```bash
python3 scripts/22_build_foundational_geology.py
```

The script requires DuckDB's `spatial` and `httpfs` extensions.

## Soil evidence

ICAR-NBSS&LUP describes Konkan coastal lands with residual hills as association
001: extremely shallow, somewhat excessively drained loamy soils on moderately
sloping residual hills, with severe erosion and strong stoniness, associated
with a corresponding gently sloping member. Both are classified as Lithic
Ustorthents. The official training manual also states that Maharashtra was
mapped at 1:250,000 and printed at 1:500,000, with family-association polygons
encoding depth, drainage, particle-size class, slope, erosion, and stoniness.

These are broad regional constraints. They do not prove that every lowland,
creek flat, reclaimed parcel, or basalt knoll in Bombay has the same soil. The
WMS source is registered for later licensed extraction; until then the local
soil geometry status remains `unresolved`.

## Modelling rules

- Geology is substrate evidence, not historical land cover.
- Soil association 001 may constrain residual Konkan hill terrain, subject to
  review against the official 1:250,000 polygon at the requested location.
- Tidal mud, beach sand, alluvium, mangrove sediment, and later reclamation fill
  must come from dated surface evidence, not be inferred from association 001.
- No soil or lithology polygon may change a historical coastline on its own.
- The CC0 geology subset is approved for local pipeline use. The NBSS soil
  evidence remains a broad regional constraint; converting the WMS into a local
  derivative still requires a separate rights and accuracy decision.
