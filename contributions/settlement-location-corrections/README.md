# Settlement location corrections

This package corrects the points of settlements whose inherited points were misplaced. It uses the
same method as `landmark-location-corrections`:
- A correction reuses the earlier record's external ID and is marked preferred.
- The builder then demotes the old geometry, and the dated states that name the record resolve to
  the corrected geometry.
- Nothing earlier is deleted or edited by hand.

| Feature | Old point | Corrected point | Basis |
|---|---|---|---|
| Girgaon (`ST0011`, envelope `SF16-G017`) | 72.80897 E, 18.9519 N, about 200 m out in Back Bay | 72.81791 E, 18.95432 N, about 250 m behind the beach | OpenStreetMap node 1640184992; checked on the 1932 Guide Map |

The old point came from the 1812-16 survey label, whose georeference is 100-400 m off. The new
point is today's locality centre. It is used for the 1640 village with an uncertainty of 400 m, and
the 150 m class envelope (F1) is redrawn around it.

## Status

Imported on the owner's instruction (2026-12-11, "fix Girgaon"). No generated image was used as
evidence.
