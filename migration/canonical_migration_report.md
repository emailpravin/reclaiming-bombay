# Canonical migration result

**Status: passed — no regression failures.**

The first geography-neutral catalog and its 1640 compatibility snapshot were
built from the existing Stage-1 handoff and detailed pilot without modifying
either source GeoPackage.

## Canonical catalog

| Record type | Count |
|---|---:|
| Registered sources | 41 |
| Canonical features | 127 |
| Retained external feature IDs | 127 |
| Time-varying feature states | 127 |
| Historical claims | 134 |
| Claim-to-source relationships | 154 |
| Imported model decisions | 30 |
| Registered geometry versions | 127 |

The 41 sources include the existing source catalogue and temporary legacy
citation records for pilot citations that have not yet been reconciled with a
full bibliographic entry. They are visibly marked and are not treated as fully
normalized sources.

## Geometry preservation

All imported geometries match their originals exactly:

| Imported collection | Records | Changed geometries |
|---|---:|---:|
| Stage-1 landmarks | 20 | 0 |
| Stage-1 settlements | 84 | 0 |
| Detailed pilot landmarks | 8 | 0 |
| Detailed settlement envelopes | 7 | 0 |
| Detailed routes | 7 | 0 |
| Surface exceptions | 1 | 0 |

Reviewed duplicate identities are preserved through external identifiers. For
example, Stage-1 `LM01` and pilot `BM_LM02` both resolve to the canonical feature
`landmark:castella-de-aguada`; neither legacy identifier is discarded.

## 1640 snapshot

The snapshot contains:

| Layer | Features |
|---|---:|
| Historical feature points | 97 |
| Historical feature lines | 7 |
| Historical feature polygons | 8 |

Six landmarks explicitly recorded as not yet built in 1640 are retained in the
catalogue but correctly excluded from the snapshot: Bombay Castle, Sion Fort,
Worli Fort, Sewri Fort, the Afghan Church, and St Thomas Cathedral.

All ten copied environmental layers retain identical attributes, geometries,
feature counts, and CRS:

- historical surface and land cover;
- line and polygon hydrology;
- modern disturbance and terrain corrections;
- terrain validation points and historical research areas;
- selectable area and DEM footprint.

The machine-readable details and original-file checksums are in
`canonical_migration_report.json`.

## Outputs

- Canonical catalogue: `data/build/historical_model.gpkg`
- Dated snapshot: `data/build/snapshots/bombay_1640.gpkg`
- Build summary: `migration/canonical_build_summary.json`
- Machine validation: `migration/canonical_migration_report.json`

The next migration step is to adapt the existing camera-space compiler to query
the canonical catalogue and dated snapshot instead of the pilot-specific
GeoPackage, then compare the resulting benchmark view manifests.
