# Major transport links from the dated maps

Status: **reviewed** by the project owner on 2026-12-09 and imported. The open questions below remain open.

## What this adds

Ten new links on Bombay island, plus map attestations for two existing routes.

| Link | Kind | Geometry | Shown on | Modelled as present |
|---|---|---|---|---|
| Fort–Byculla–Parel road | road | schematic | 1812–16, 1879 | 1816–1879 |
| Parel–Naigaon–Matunga–Sion road | road | schematic | 1812–16, 1879 | 1816–1879 |
| Mahim–Dharavi–Sion road | road | schematic | 1812–16, 1879 | 1816–1879 |
| Parel–Dadar–Mahim road | road | schematic | 1879 (1812–16 not checked) | 1879 |
| Girgaon–Walkeshwar road | road | schematic | 1812–16 | 1816 |
| Sion Causeway (Duncan's Causeway) | causeway | traced on 1879 | 1812–16, 1879 | 1816–1879 |
| Hornby Vellard | causeway | traced on 1812–16 | 1812–16, 1879, 1954 | 1816–1954 |
| Colaba Causeway | causeway | traced on 1879 | 1879 (partial segment on 1812–16) | 1879 |
| Central Railway main line (GIPR) | railway | traced on 1879 | 1879, 1933, 1954 | 1879–1954 |
| Western Railway line (BB&CI) | railway | traced on 1879 | 1879, 1933, 1954 | 1879–1954 |
| Mahim causeway (existing) | attestations only | — | 1879, 1954; not on 1812–16 | existing state kept (1845–) |
| Bandra–Mahim ferry (existing) | new dated state | — | 1812–16 | 1816 |

`map_observations.csv` lists every map-and-link pair checked: `observed`, `partial`, `not_shown` or `not_checked`.

## Rules used

- **A map dates a link only to the map's own date.** A link is present between the first and last map that shows it. Earlier or later presence needs other evidence. So the 1640 snapshot gets none of these links, and the 1850 snapshot gets the roads, the Sion Causeway and Hornby Vellard, but not the railways or the Colaba Causeway.
- **Map dates:** Dickinson survey = 1816 (survey 1812–16), Admiralty 2621 = 1879 (corrected issue), Survey of India guide = 1932 (1923 base with additions to 1932; revised 2026-12-09), AMS NE 43-1 = 1954.
- **Roads are schematic.** Each is a straight line through the model's own point for each named node (`via_nodes`), read from the canonical model at build time. Tracing roads off the scans would carry 100–250 m of error and add nothing to a view.
- **Engineered structures are traced.** Causeways, the vellard and the railways have vertices read off the georeferenced map crops. The map used is in `traced_on`; uncertainty is set at 200 m (georeferencing RMS plus reading error).
- **The Dickinson scan's red overprint is excluded.** It marks 1816–1890 reclamations added to the 1893 reprint.
- **Points stay location proxies.** Geometry carries no validity dates; presence comes from the dated states only.

## Open questions for review

1. **Colaba Causeway on the 1812–16 survey.** A short black segment labelled "New Causeway" joins the Fort shore to Old Woman's Island. The commonly cited completion date for the Colaba Causeway is 1838. Either the black linework includes later updates, or an earlier causeway existed. It is recorded as `partial` and not used for dating.
2. **Construction dates.** The Sion Causeway, Hornby Vellard, Colaba Causeway and the two railways all have well-known construction dates, but none is yet backed by a written source in this repository. Adding those sources would extend each link back to its opening year.
3. **Hornby Vellard position.** The 1812–16 and 1879 georeferences place it about 400 m apart. The 1812–16 reading is used.
4. **Not yet checked:** the Parel–Dadar–Mahim road on 1812–16; most roads on 1933 and 1954; the Girgaon–Walkeshwar road after 1816.
5. **The 1879 BB&CI line** runs along the Back Bay shore to Colaba. Later maps end it at Churchgate after reclamation. One traced line covers the 1879 route only.

## Sources

The four maps registered in `historical-map-spine` (HMAP-S001 to S004), re-registered here as TML-S001 to S004 because that package is still a draft and is not imported. The 1933 guide map scan may not be redistributed.
