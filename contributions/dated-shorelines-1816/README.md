# Dated land from the 1812-16 survey (hand trace)

Snapshots from 1816 to 1931 used the 1640 shoreline, so an 1850 view still
showed the Flats between the old islands as tidal channels. This package adds
the land inside the island outline of the 1812-16 Dickinson survey
(HMAP-S001), valid from 1816 until the 1879 chart takes over.

## How it was traced

The survey draws its coast as an ink line on paper of the same colour as the
sea, so the colour extraction used for 1932 and 1954 cannot work, and a sea
flood-fill leaked through gaps in the line. The coast was traced by hand on
the raw scan (`traces/dickinson-1812-16_coast.csv`, 145 vertices in scan
pixels), following the black shoreline and ignoring the red lines the 1893
reprint added for reclamations from 1816 to 1890.

The spine's four-point georeference of this map is 100-400 m off, so the
trace is placed by its own affine fit to ten identified sites
(`traces/dickinson-1812-16_controls.csv`): Riwa, Sion, Mahim, Worli and Sewri
forts, Fort George, St Thomas Cathedral, Mahalakshmi temple, Malabar Point
and Cross Island. Fit error 81 m RMS; leave-one-out median 106 m. The spine's
georeferenced raster is not changed.

Check: the traced island is 49.3 km². The survey's own note gives
"Area 20 square miles", 51.8 km².

## What it adds

25 areas, 17.2 km², where the 1640 base has water, tidal ground or creek, as
dry land (shore type `mapped_shore`) from 1816 to 1878. Most of it is the
Flats behind the Hornby Vellard, which the survey shows as fields labelled
Rice Grounds; land cover there is set to rice field. The same filters as the
1932 and 1954 extraction apply: land today, at least 40 m wide and 5000 m²,
touching base land, and dated overrides that last the whole period left
alone. (The Mahim 1812 core ends in 1852, so this package covers that ground
too, or it would revert to creek from 1853.) `land_components.csv` lists each area.

The outline includes the bunded fields and salt pans north of Sewri, which
the survey draws inside the island edge.

## Not applied: base land outside the outline

`water_on_base_land.csv` lists 26 places within 300 m of the traced coast
where the 1640 base has land and the survey shows sea, chiefly Colaba's west
shore and parts of the Fort and Mazagaon shore. Most are within the fit
error. They are for review only.

## Superseded from 1879

The 1879 Admiralty chart trace (`dated-shorelines-1879`) takes over from 1879.

## Rerun

    sh scripts/qgis_python.sh scripts/build_dated_shorelines.py --package contributions/dated-shorelines-1816 --prefix DSL16

Edit the trace or controls, never the outputs.

## Status

Reviewed by the project owner on 2026-12-10 and imported. No generated image
was used as evidence.
