# Dated land use from the 1932 Bombay Guide Map

Land-use pass, step L2 (owner approved the class mapping on 2026-12-10).

## Legend to model classes

| Map legend | Model class | Area (dated dry land) |
|---|---|---|
| Buildings: others (pink), important (dark red-brown) | `built_up` | 7.1 km2 |
| Gardens, lawns, cultivation (light green) | `gardens_and_cultivation` | 5.1 km2 |
| Wooded areas (dark green) | `wooded` | 42.3 km2 |
| Marsh symbols (blue tufts) | `salt_marsh` | 6.7 km2 |
| Other open spaces (buff) and unclassified land | `open_ground` | 86.8 km2 |

`land_use_by_locality.csv` gives the hectares of each class in each modern
locality, for review.

## How the colours were read

On this palette-reduced scan:
- buildings are pink (210,124,116 and similar) or dark red-brown;
- the legend's two greens share colours: gardens, lawns and maidans are a solid
  neutral yellow-green (red equals green, 193,193,98), while woods are a
  greener screen tint (green above red, 184,193,98), speckled in Salsette and
  denser on hills, often mixed with brown relief shading. Gardens are taken
  where the neutral green is solid and outnumbers the greener tint; every other
  green tint is wooded;
- marsh uses the same blue-tuft rule as the 1932 coastline extraction.

Every class is clipped to the 1932 snapshot's dated dry land, so marks on the
water (grid lines, lettering) never become land use. Outlines are simplified to
4 m.

## How it enters the model

One feature per class (`landcover:1932-<class>`), each with a 1932-1953 state
carrying `landcover_override_class` and canopy, density, porosity and
seasonality. The builder's dated land-cover path (L1) replaces the base land
cover inside each area, on dry land only. One claim per class, dated 1932,
citing HMAP-S003.

## Status

Reviewed by the project owner on 2026-12-11 and imported. No generated image
was used as evidence.
