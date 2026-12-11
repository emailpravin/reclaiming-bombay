# Drawable forms for settlements present in 1600-1700

Foundation work F1 (owner, 2026-12-11). The 1640 snapshot knew 34 settlements
only as points, so no view could draw them. This package gives each a
class-level envelope the renderer can draw.

## Classes (`render_classes.csv`, for owner review)

| Class | Envelope | Places |
|---|---|---|
| small town | 300 m circle | Bombay Town, Mahim |
| village | 150 m circle | Airoli, Anik, Bhandup, Charkop, Chembur, Chena, Deonar, Girgaon, Kurla, Marol, Matunga, Mazagaon, Naigaon, Parel, Sahar, Sewri, Sion, Tunga, Vikhroli, Wadala, Walkeshwar |
| koliwada | 100 m circle | Cavel Koli Hamlet, Worli, Colaba, Danda, Dongri South Mumbai, Mahul, Manori |
| covered (not drawn here) | - | Chuim, Pali, Ranwar, Chimbai |

## Forms (`class_forms.csv`)

All taken from the reviewed c.1640 Bandra pilot zones:
- **small town:** dense tiled compounds, a few lime-plastered masonry houses,
  narrow lanes, palms; typical height 4.5 m, maximum 8 m;
- **village:** irregular compounds under palms and trees, open fields between,
  mixed thatch and tile; 4.2 m typical, 6.5 m maximum;
- **koliwada:** a tight cluster of low huts by the shore, boats, nets and
  fish-drying racks; 3.8 m typical, 5.5 m maximum.

Every form forbids modern buildings, fixed house counts, precise boundaries,
and any church, temple, fort or manor not registered separately as a landmark.

## Evidence

Each envelope state copies its presence state's status, evidence class and
confidence (so Mahim stays strongly inferred), and labels the form
`plausible` in `form_evidence`. States run only within 1600-1700 and within
the presence state's own years (Bombay town: 1640-1664 Portuguese and
1665-1700 English, two states). Priority 35: above the presence states (15)
and the Back Bay package (30), below the Bandra deep research (40).

Settlement points are mostly modern area points used as location proxies, so
an envelope may be offset from the historical core.

## Status

Reviewed by the project owner on 2026-12-11 and imported. No generated image
was used as evidence.
