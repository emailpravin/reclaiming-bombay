# AMS Bombay and Vicinity 1954 report

- Product: U.S. Army Map Service, NE 43-1 Kalyan, Bombay and Vicinity verso inset
- Nominal scale: "1:50,000 (Approx)"
- Primary scan: NE 43-1 colour verso (5,000 x 3,778 px; the inset occupies about
  2,000 x 3,200 px, about 7.5 m per pixel)
- Corroborating scan: NE 43-5 grayscale verso (duplicate; not georeferenced)

## First georeference (2026-12-07): failed

Seven controls, affine, 75.5 m internal RMS. An independent check on 2026-12-09
found 450-700 m errors: four of the seven control pixels were not on the features
they named (Bandra Point, Gateway, Colaba Point and Sewri fell in water or on the
map border). The internal RMS was low only because the misplaced points were
consistent with one another.

## Second georeference (2026-12-09)

- Controls: 11 named features picked on full-resolution crops
  (`../control_points/ams-bombay-vicinity-1954.csv`): the Bandra and Worli headland
  tips, the Victoria Terminus, Churchgate and Mumbai Central station buildings, the
  Mahalaxmi race track, Flora Fountain circle, the Gateway of India, the Government
  House buildings on Malabar Point, the Santa Cruz rail crossing and the Kurla
  junction. Modern coordinates from OpenStreetMap (Raj Bhavan from the georeferenced
  1932 guide map).
- Transform: first-order affine to EPSG:32643; output resampled north-up at 5 m.
- Fit RMS 153 m; leave-one-out RMS 205 m, median 154 m (13 m at Mumbai Central,
  342 m at the Worli headland). A second-order fit was rejected (worse leave-one-out).
- Neighbouring controls err in opposite directions (Churchgate and Flora Fountain,
  500 m apart), so the inset is distorted internally: it is a generalised drawing,
  not a survey. No global transform fits it much better.
- Visual checks on sites not used as controls (Mahim Fort, Banganga, Sewri, St
  Thomas Cathedral) fall within about 100-150 m.

## Use

Positions carry about 250 m uncertainty. The map is adequate for whether a road,
causeway or railway reaches a place, for the broad mid-century shoreline, and for
labels as presence evidence. It is not adequate for local coastal change.
