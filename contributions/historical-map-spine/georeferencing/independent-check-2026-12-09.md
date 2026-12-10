# Independent check of the georeferenced maps, 2026-12-09

Method: for each georeferenced raster, a tile was cut around stable sites whose
modern positions are in the canonical model (forts, churches, the Banganga tank),
with rings at 100, 200, 300 and 500 m around the true position. The offset to the
same site as drawn on the map was read by eye. Readings are in `../check_points.csv`.
They are approximate (about ±30 m), but they test the maps against sites that
were not used to fit them, which the internal RMS figures do not.

| Map | Internal RMS (reported) | Independent check | Verdict |
|---|---|---|---|
| Dickinson 1812-16 | 31 m (4 unnamed controls) | 50-130 m south of Worli and Parel; 360-400 m at Sion and Riwa | Usable south of about Worli-Parel. North of that, positions need about 400 m uncertainty. Bandra is not on the map. |
| Admiralty 2621, 1879 | 96 m (5 controls) | 60-270 m; features in the north drawn consistently west of their true site | Usable with about 300 m uncertainty. |
| Survey of India guide, 1923-1932 | 43.6 m (21 controls, Princeton scan) | 12-66 m leave-one-out; 32 m at a held-out check | Best-aligned map in the spine. Use as the geometric reference between the maps. (Revised 2026-12-09: the MapWarper copy first checked here at 30-60 m was replaced by the Princeton scan.) |
| AMS NE 43-1, 1954 | first fit 75.5 m (7 controls); refit 153 m (11 controls) | first fit 450-700 m (misplaced controls); refit 13-342 m leave-one-out, median 154 m | Re-georeferenced 2026-12-09. A generalised inset; positions carry about 250 m uncertainty. |

Consequences for existing work:

- `dated-map-transport-links` used the 1954 map only for labels (railways,
  Hornby Vellard, Mahim causeway), not for positions, so its claims stand.
  Its 1879 traces carry 200 m uncertainty, inside the 1879 check range; the
  Hornby Vellard trace is from the 1812-16 survey south of Worli, where that
  map checks at about 100 m.
- The research-coverage land mask uses the modern OSM coastline, not these maps.

Separate finding (not a spine issue): the model's `landmark:haji-ali-dargah`
point (pilot record LM12, 72.80904 E 18.97764 N) is about 570 m south of the
dargah (OpenStreetMap: 72.80899 E 18.98282 N), on land at Mahalakshmi rather
than on the islet.
