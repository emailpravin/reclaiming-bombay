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
| Walkeshwar (`ST0012`, envelope `SF16-G030`) | 72.78768 E, 18.94425 N, about 600 m out to sea west of Malabar Hill | 72.79341 E, 18.94556 N, between the Banganga tank and the Walkeshwar temple | the model's documented tank and temple points; uncertainty 250 m |
| Manori (`ST0029`, envelope `SF16-G009`) | 72.78501 E, 19.20679 N (today's village, at the neck by the creek mouth, where the 1640 creek is drawn wider) | 72.7838 E, 19.2075 N | nearest 1640 dry land on the Manori side, moved inland by the 100 m envelope radius; uncertainty 200 m |

The old point came from the 1812-16 survey label, whose georeference is 100-400 m off. The new
point is today's locality centre. It is used for the 1640 village with an uncertainty of 400 m, and
the 150 m class envelope (F1) is redrawn around it.

Share of each envelope on 1640 dry land after the correction:
- Girgaon 90%;
- Walkeshwar 74% (the tank sits near the rocky shore);
- Manori 96%.

## Status

Imported on the owner's instruction (2026-12-11: "fix Girgaon", then "fix Manori and Walkeshwar
too"). No generated image was used as
evidence.
