# Dated land from the 1879 Admiralty chart (hand trace)

Adds the land inside the Bombay island outline of Admiralty Chart 2621,
Bombay Harbour (HMAP-S002; surveyed 1864, corrected to 1879), valid from
1879 until the 1932 map takes over. It replaces the 1816 land from 1879.

## How it was traced

The chart's coast is a fine line among soundings and stipple on a 10 m
scan, and a sea flood-fill leaked through it, so the coast was traced by
hand on the raw scan (`traces/admiralty-2621-1879_coast.csv`, in scan
pixels).

The spine's five-point georeference is 60-270 m off, so the trace is placed
by its own affine fit to nine identified sites
(`traces/admiralty-2621-1879_controls.csv`): Sion, Mahim, Worli and Sewri
forts, Mahalakshmi temple, Banganga tank, Malabar Point, Cross Island and
Bombay Castle. Fit error 61 m RMS; leave-one-out median 96 m. Riwa was left
out: a windmill symbol beside the promontory makes the fort position
ambiguous. The spine's georeferenced raster is not changed.

The trace started from the 1816 outline projected through both fits. It
fell on the 1879 coast almost everywhere, an independent check on both
fits. It was then redrawn where the chart differs:

- the Mazagaon and Elphinstone estate reclamation with Prince's Dock quays
  and the Carnac basin (built out about 150-250 m beyond the 1816 shore);
- Mody Bay and the Fort shore;
- the pier blocks at Old Woman's Island.

Salt pans behind the Sion-Sewri embankment are left outside as tidal
ground.

Traced island: 51.5 km² (1816: 49.3 km²).

### Bandra shore at the Mahim causeway (added 2026-12-10)

The island outline left the causeway's Bandra end about 108 m from dated land
in 1879: the c.1850 Bandra package ends in 1852 and the 1640 base puts the
Bandra shore further north. A second outline from the same chart
(`traces/admiralty-2621-1879_bandra.csv`) traces the Bandra shore from Land's
End along the north side of Mahim Bay, past the causeway landing and up the
creek bank, closed inland where the base is already dry. It adds a strip about
100 m wide (0.34 km²) and brings the causeway's Bandra end to 7 m from land.
Nothing places that shore between 1853 and 1878 (the 1816 survey does not
cover Bandra), so snapshots in those years still report the causeway in their
whole-map topology audit.

## What it adds

27 areas, 19.0 km², where the 1640 base has water, tidal ground or creek,
as dry land (shore type `mapped_shore`) from 1879 to 1931, with open ground
as cover. Compared with 1816, 1.6 km² is new, almost all the east-shore
reclamation; 0.1 km² of 1816 land is not in the 1879 outline (fit
differences along Colaba). `land_components.csv` lists each area.
`water_on_base_land.csv` lists 26 places where the 1640 base has land
outside the outline, for review only.

## Rerun

    sh scripts/qgis_python.sh scripts/build_dated_shorelines.py --package contributions/dated-shorelines-1879 --prefix DSL79

## Status

Reviewed by the project owner on 2026-12-10 and imported. No generated image
was used as evidence.
