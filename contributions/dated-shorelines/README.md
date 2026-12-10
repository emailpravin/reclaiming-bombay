# Dated land and water from colour-printed maps (1932, 1954)

Every dated snapshot starts from the 1640 shoreline. Until now only a few
local overrides (the Mahim causeway, the Bandra and Mahim c.1850 cores)
changed it, so a 1932 or 1954 view still showed the seven islands' tidal
flats. This package adds the land the dated maps show.

## What it adds

| Map | Valid | Land over 1640 water, tidal ground or creek | Confidence |
|---|---|---|---|
| 1932 Bombay Guide Map (HMAP-S003) | 1932–1953 | 97 areas, 40.9 km² | medium |
| same, outside the 1954 inset frame | 1954 onward | the Salsette part | low |
| 1954 AMS inset (HMAP-S004) | 1954 onward | 24 areas, 34.7 km² | low |

The largest areas are the reclaimed Flats between the old islands (21 km² in
1932), Colaba and the Back Bay reclamation, the docks and Port Trust east
shore, Mahim and the creek margins of Kurla and Trombay. `land_components.csv`
lists every area with a point, its size and what the 1640 base had there.

Each area becomes dry land through the builder's generic surface override
(`surface_override_class` = dry_land, shore type `mapped_shore`). Land cover
on converted ground is set to open ground; buildings, roads and docks come
only from the snapshot's own features. Ground already converted by another
dated override, such as the Mahim causeway, is left to it.

## How it is extracted

`scripts/build_dated_shorelines.py` classifies each map's pixels by the
map's own colours (rules in `shoreline_sources.csv`):

- **water**: the 1932 sea tint; the 1954 blue fill;
- **marsh**: on the 1932 map, the density of blue marsh tufts. Marsh is not
  dry land and stays as the base models it;
- **land**: everything else inside the printed frame.

Then it keeps land only where all of these hold:

- inside the map's frame and outside its printed panels
  (`sheet_masks.geojson`, fitted from the printed border lines);
- land today on the OSM coastline, so sheet margins over the sea drop out;
- at least 40 m wide and 5000 m², and touching 1640 dry land.

The 1954 inset shows no marsh. It converts base marsh only where the 1932 map
also shows land, and never ground the 1932 map shows as marsh or salt pans.
Back Bay, which was open sea in 1932, still counts.

## Not applied: water on base land

`water_on_base_land.csv` lists 40 places where a map shows water and the
1640 base has dry land: tanks, dock basins, salt pans and georeferencing
slivers. They are for review only.

## Not included: 1816 and 1879

The 1812–16 survey and the 1879 Admiralty chart draw the coast as an ink line
on paper of the same colour as the sea, and the 1879 scan is 10 m per pixel
with dense soundings. A sea flood-fill leaked through gaps in the line on
both. These need hand tracing. Until then, snapshots from 1816 to 1931 keep
the 1640 shoreline apart from the existing local overrides.

## Rerun

    sh scripts/qgis_python.sh scripts/build_dated_shorelines.py

Needs `data/build/snapshots/bombay_1640.gpkg` and the model. Edit
`shoreline_sources.csv` or `sheet_masks.geojson`, never the outputs.

## Status

Reviewed by the project owner on 2026-12-10 and imported. No generated image was
used as evidence.
