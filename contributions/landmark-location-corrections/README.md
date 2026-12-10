# Landmark location corrections

Status: **reviewed** (owner instruction, 2026-12-09).

Corrected site points for landmarks whose earlier points were misplaced. A
correction reuses the earlier record's external ID (for example `LM12`) and is
marked preferred, so the builder demotes the old point and the dated state that
names the record resolves to the corrected point. The old point stays in the
model as a non-preferred geometry; nothing earlier is deleted or hand-edited.

| Feature | Old point | Corrected point | Basis |
|---|---|---|---|
| Haji Ali Dargah (`LM12`) | 72.80904 E, 18.97764 N, on land at Mahalakshmi | 72.80899 E, 18.98282 N, on the offshore islet | OpenStreetMap node 674769829 (Wikidata Q542756), confirmed on the Survey of India 1933 guide map |

Unchanged: the pilot's 1640 state (`uncertain_1640`, plausible, low
confidence; "not the present white dargah and causeway").

Open item: that state records a base elevation of 10.3 m, read at the old
point on land. On the islet the ground is a few metres above high water at
most. It matters only if a view draws the dargah in 1640.
