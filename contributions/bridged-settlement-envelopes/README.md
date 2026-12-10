# Plausible village envelopes for bridged settlements

`map-bracketed-presence` says these places existed between two dated map
sightings. It does not say what they looked like, so the image pipeline
could not draw them. This package gives the rural villages among them a
class-level form that the renderer can use, labelled **plausible**.

## What it adds

- 15 village envelopes (17 states; Kalina, Maravli and the Worli
  pakhadis are split at 1879, which the map reading already covers).
- Each envelope: a 150 m circle around the settlement point
  (`geometry_role` = `plausible_render_envelope`), `render_category`
  `settlement_context`, typical roof height 3.5 m, maximum 7 m.
- Visual notes: a loose cluster of low tiled and thatched roofs among
  palms, gardens and fields. Negative constraints: no modern buildings,
  no dense town, no railway unless the snapshot has one.
- Evidence class `plausible`, confidence low, priority 12, so any
  documented state will replace it.

The form is copied from the reviewed c.1850 Bandra and Mahim envelopes.
No source documents the form of these villages in these years.

## Which places, and why (`render_classes.csv`)

| Class | Places | Treatment |
|---|---|---|
| village | Borla, Ghatkopar, Juhu, Kalina, Kirol (Ghatkopar), Mandala, Maravli, Saki, Vile Parle, Wadavli, Sion Koliwada, Madli, Mhatar and Shambhu Mahadev Pakhadis, Nowa Pada (Worli) | Drawn as plausible envelopes |
| research | Bombay town, Byculla, Chinchpokli, Ghorupdeo, Kamathipura | Not drawn: urban or urbanising by 1850; a village envelope would misrepresent them |
| covered | Bandra | Already drawn by the c.1850 Bandra envelopes |

To change a place's class, edit `render_classes.csv` and rerun:

    sh scripts/qgis_python.sh scripts/build_bridged_settlement_envelopes.py

## Not drawn: needs form research

Landmarks bridged into the 1850 snapshot have presence but no dimensions.
They stay undrawn until sources give their form: the Back Bay burial
grounds, the Castle, the manor house sites, the dockyard, the old Byculla
race course, Carnac Bunder, the Colaba lighthouse, the Custom House,
Fort George, Mahalakshmi temple, Mazagaon docks, Riwa, Sewri and Worli
forts, St Thomas Cathedral, Tank Bunder and the Trombay church.

## Status

Reviewed by the project owner on 2026-12-10 and imported. No generated image was
used as evidence.
