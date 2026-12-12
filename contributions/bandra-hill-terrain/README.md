# Bandra hill raised to its recorded height

| Source | Height of Bandra hill (Mount Mary) | Used |
|---|---|---|
| Thana Gazetteer (1882), p. 15 | "rises about 150 feet" (46 m) | **yes** |
| Bare-earth model (FABDEM, 30 m) | 32.1 m at the crest | replaced above 10 m |
| Wikipedia (basilica page) | "about 80 metres", uncited | no (recorded as a lead) |
| OpenStreetMap, Wikidata | no height | - |

On the owner's instruction to use the higher height, the hill above 10 m (47.7 ha around the crest)
is stretched linearly so its crest reaches 46 m:
- ground at or below 10 m does not move;
- the hill keeps its shape and footprint;
- the correction applies for 1500-1700 only. Later years keep the bare-earth hill, so the Mount
  Mary 1850 baseline view, which is matched to the reference reconstruction, keeps its calibrated
  33.7 m camera (owner, 2026-12-11).

It uses the new dated-terrain method `stretch_crest` in `42_camera_space_guardrails.py`. A camera
whose ground height comes from the elevation model now stands on the corrected terrain.

The Mount Mary chapel's base rises with the ground, from 29 to 41.0 m for 1570-1700. Its c.1850
state is unchanged.

## Status

Imported on the owner's instruction (2026-12-11). No generated image was used as evidence.
