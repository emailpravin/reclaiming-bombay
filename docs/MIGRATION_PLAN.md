# Non-destructive migration plan

The canonical structure now reproduces the validated 1640 handoff and Bandra
pilot outputs. Their originals have been moved intact into `archive/legacy/`.
They are recovery material only: active builds do not read them. Existing
uncommitted work remains user-owned and is not rewritten by the migration.

## Classification

| Current location | New logical role | Initial treatment |
|---|---|---|
| `archive/legacy/Bombay_1640_handoff/` | Frozen release and recovery source | Preserve unchanged; never read by active builds |
| `archive/legacy/Bombay_1640_stage2_bandra_mahim/` | Frozen pilot and historical outputs | Preserve unchanged; never use old images as evidence |
| `archive/legacy/research/bandra_mahim_*` | Frozen source research | Migrated into the initial contribution package |
| `data/raw/` | External source material | Add source/licence metadata |
| `data/derived/` | Rebuildable outputs | Catalogue as build products |
| `scripts/30_*` through `43_*` | Build and scene compiler implementation | Generalize after regression tests |
| Root PNG files | Maps, diagnostics, or presentation | Classify into outputs |
| `bombay_seven_islands.qgz` | QGIS inspection project | Preserve, later move under `qgis/` |

## Milestones

1. Create the data model, contribution contract, templates, and validation CLI.
2. Inventory current files and classify authoritative versus generated artifacts.
3. Register the current Bandra/Bombay work as the first mixed contribution.
4. Introduce geography-neutral feature, claim, state, and geometry tables.
5. Compile a 1640 snapshot and compare it with the existing handoff.
6. Generalize the camera compiler so no neighbourhood pair is hard-coded.
7. Move files only after paths, checksums, layer counts, and benchmark views pass.
8. Publish a small contributor example and keep large data in releases or LFS.

Milestones 1–7 now have a passing implementation. Publication packaging remains
deferred until contribution licences are reviewed.

Authoritative migration inputs now live in the self-contained initial
contribution package, while terrain rasters and regression fixtures have
declared locations under `data/base/` and `tests/fixtures/`. The clean-room test
described in `migration/CLEAN_ROOM.md` verifies independence from the legacy
archive. The latest machine-readable result is
`migration/clean_room_report.json`.

## Compatibility gate

Migration is successful only when the new build preserves, or explicitly
documents an intentional change to:

- vector layer counts and extents;
- DEM coverage and correction lineage;
- benchmark terrain profiles;
- landmark visibility decisions;
- land/water order along benchmark rays;
- source and claim identifiers;
- existing scene manifests and their geographic guardrails.
