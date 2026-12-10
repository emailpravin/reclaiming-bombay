# Research checkpoint

Checkpoint date: 2026-12-09

## Completed foundation work

1. Registered the dated historical-map spine and its georeferencing metadata.
   Reviewed and imported as sources on 2026-12-09 after an independent check
   against stable sites (`contributions/historical-map-spine/check_points.csv`):
   Dickinson 1812-16 about 100 m south of Worli-Parel and about 400 m at Sion
   and Riwa; Admiralty 1879 60-270 m; Survey of India 1933 30-60 m (the
   geometric reference); AMS 1954 failed (450-700 m, misplaced controls), so
   its labels may be read but its positions must not be used.
2. Added a reproducible GSI/NGDR 1:50,000 geology subset for Bombay-Salsette.
3. Registered official ICAR-NBSS&LUP Maharashtra and Konkan soil evidence without
   inventing local polygons where the official vector service is unavailable.
4. Consolidated the settlement records into the reviewed
   `regional-settlement-gazetteer` package: 104 identities labelled by modern
   name and area, koliwadas as quarters of their villages, Bandra as one area,
   same-name places separated by locality, and later points used only as
   location proxies. Settlement presence in a snapshot now comes only from
   dated, evidence-backed states.
5. Reviewed 1640 settlement presence (`settlement-presence-review`): 34
   settlements now have dated presence states from independent sources
   (eyewitness accounts, landmarks, Gazetteer histories, and Teixeira's
   1535-1550 revenue tables and concordance); 61 places with only later
   records stay out of 1640.
6. Imported heritage and archaeological candidate sites
   (`heritage-candidate-sites`): 30 listed sites that exist today (10 ASI
   national monuments checked against the April 2025 ASI list, 8 state
   protected, plus Portuguese-heritage, railway, Gandhi and World Heritage
   designations) and 9 lost or altered sites from the registered Gazetteer
   narratives. Candidates carry modern locations only and enter no snapshot
   until their dates have evidence.
7. Imported major transport links (`dated-map-transport-links`, reviewed
   2026-12-09): five roads as schematic node-to-node links; the Sion
   Causeway, Hornby Vellard and Colaba Causeway traced; the Central and
   Western Railway lines traced on the 1879 chart; plus map attestations for
   the Mahim causeway and the Bandra-Mahim ferry. Each link is present only
   between the first and last dated map that shows it.

## Resume here

Map-by-theme phase, in progress. Done: the 1812-16 survey
(`dated-map-reading-1812-16`, reviewed 2026-12-09): 86 claims dated 1816 on
existing features and 36 new labelled features (localities, landmarks, shore
features, land use, hills), each with a 1816-only state. Also done: the Admiralty
1879 chart (`dated-map-reading-1879`, reviewed 2026-12-09): 111 claims dated
1879, 28 new labelled features, and first dated checks for Bandra, Khar,
Santacruz, Kalina, Kurla, Chembur and Trombay. Also done: the Survey of India
guide map (`dated-map-reading-1933`, reviewed 2026-12-09), read on the
high-resolution Princeton scan j9602243j, which the project georeferenced (21
controls, affine, about 44 m RMS) and which replaced the MapWarper copy in the
spine. The sheet is the 1923 Development Department map with additions to 1932,
so its claims are dated 1932 (spine and transport package updated): 193 claims
and 74 new features. Also done: the AMS 1954 inset
(`dated-map-reading-1954`, reviewed 2026-12-09), after re-georeferencing it in the
spine (11 controls, affine, about 150 m typical error; a generalised drawing, so
positions carry about 250 m): 40 claims dated 1954. The map-by-theme phase is
complete for all four georeferenced maps.
Also done: a schematic manuscript map of Salsette, c.1805-1820
(`dated-map-reading-salsette-c1810`, reviewed 2026-12-10), used only for names,
church crosses, forts and island connectivity: 37 existing places, 35 new places
(mostly north Salsette and Thane, without points) and 6 connectivity claims.
Open: its provenance, and 11 unresolved labels (Mundy, Cosbey, Boorbol, Gorah
Hall, Wenda, Werdwan, Wolwa, Funidad, Char, Little Dandar, a church cross
between Mahim and Sion).

Open map-reading items: the 1893 reprint of the 1812-16 survey carries later
black-ink additions (the Mint, c.1824-29; possibly the "New Causeway" and a
Byculla church), so its content date may need widening to about 1840, which
would also affect the transport package; Koil Poora (Colaba) and Koli Nagar;
three illegible labels near Sion; modern names for the Worli pakhadis. From
the 1879 chart: "Panzua" between Chuim and Mala, "Cheeria", "Gowane",
"Mingoot" and "Mandly" unresolved; modern names for Jambual (Trombay) and
Naupada (Bandra); whether Hog Island (Nhava) stays in the project area.
Resolved 2026-12-09: Kolivery is recorded as part of Kalina; Kurmuri is probably
Kurla Christian Village and Halpada probably Hall Village, Kurla. From the 1932
map: Fort George's 1932 label by the Castle conflicts with the
1812-16 and 1879 positions at the St George's Hospital site (both kept).

Open map items:
re-point the transport package's duplicate map sources (TML-S001 to S004) to
the spine's HMAP-S001 to S004; the pilot's Haji Ali Dargah point (LM12) was
corrected to the islet on 2026-12-09 (`landmark-location-corrections`); its
1640 state still records a 10.3 m base elevation read at the old point.

Reviewed 2026-12-09: the first theme-by-period research-coverage map
(`scripts/build_research_coverage.py`, report and grids in
`docs/research_coverage/`). It scores 152 modern localities (OpenStreetMap
suburb, quarter, village and town points, frozen 2026-12-09 by
`scripts/50_get_modern_localities.py`) for six themes across eight periods,
from the claims in the canonical model. It also lists features drawn in the
1640 and 1850 snapshots whose locality has no documented evidence for that
period.

Open heritage items: import the MCGM graded heritage list (about 948 entries)
once a current official copy is found; check state-protected IDs against the
Maharashtra Directorate of Archaeology list; locate the eight lost sites that
have no point; register construction and loss dates for all candidates.

Open transport items: the "New Causeway" segment on the 1812-16 survey
(predates the cited 1838 Colaba Causeway); written construction dates for
the causeways, vellard and railways; checking the roads on the 1933 and 1954
maps.

Open settlement questions: whether Trombay village and Trombay Koliwada are one
core; which column (date) each of the 34 Teixeira concordance names comes from;
whether 'Siva' (1548) is Sion or Sewri and 'Maula' is Mahul; and gazetteer
identities for villages named in the 1548 tables, such as Malad and Borivali.

The geology/soil contribution is reviewed and active locally: its CC0 geology
layer enters the canonical model, the dated snapshot, and scene prompts as
substrate context. Its NBSS soil claims remain broad non-spatial constraints.
The historical-map-spine contribution is reviewed and imported as sources; it
adds no claims, so it does not change the coverage map until the maps are read
theme by theme.
