# Scene-compiler migration result

**Status: passed — all three preserved benchmark views are geographically
identical under the canonical model.**

| Viewpoint | Targets | Target calculations | Terrain/surface rays | Generation gate |
|---|---:|---|---|---|
| VP01 | 4 | Identical | Identical | Pass |
| VP02 | 5 | Identical | Identical | Pass |
| VP03 | 8 | Identical | Identical | Pass |

For every target, the following values match the legacy compiler output:

- bearing, distance, and signed image offset;
- screen zone and left-to-right ordering;
- apparent height and width;
- terrain visibility and robustness;
- land/water sequence between observer and target.

All 61 terrain and surface rays for each 60-degree view also match exactly.
Canonical target IDs intentionally replace pilot IDs; `legacy_target_id` retains
the audited crosswalk.

New scene outputs are written under `outputs/scenes/1640/`. The old pilot scene
files remain unchanged as regression fixtures.
