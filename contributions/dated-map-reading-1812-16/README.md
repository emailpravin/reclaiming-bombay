# Reading of the 1812-16 survey, all themes

Status: **reviewed** by the project owner on 2026-12-09 and imported. The map stays dated 1816, with later-looking items kept as leads; the questions below remain open.

First pass of the map-by-theme phase. Every model feature inside the Dickinson
survey (HMAP-S001, `MAP-DICKINSON-1812-16`) was checked on the georeferenced map,
and every legible named place, landmark, shore feature and land-use label was
recorded. Each check is a claim dated 1816. `map_observations.csv` lists every
check, including items skipped and labels that could not be read.

## Results

| Check | Count |
|---|---|
| Existing features shown | 29 (plus 2 shown only as the Castle site) |
| Existing features not shown | 3 (Our Lady of Hope, the Afghan Church, Haji Ali Dargah) |
| Existing features not legible | 16 (for example Mumbadevi, Dadar, St Michael's, Banganga) |
| Outside the surveyed area | 7 (all of Bandra, Vashi and Mahul) |
| New labelled features | 36 |

New features by theme:

- **Settlements and localities:** Sonapur, Kamathipura, Byculla, Chinchpokli,
  Ghodapdeo, Koil Poora (Colaba), Nowa Pada and three Worli pakhadis
  (Mhatar, Madli, Shambhu Mahadev).
- **Landmarks:** Mahalakshmi Temple, Bombay Dockyard, Old Custom House, Carnac
  Bunder, Tank Bunder, Mazagaon Docks, Mahim custom house and ferry, Colaba
  lighthouse, Byculla race course, two Back Bay burial grounds.
- **Coast and water:** Malabar Point (also "Shirgundi"), Breach Candy, Love
  Grove, Old Woman's Island, Cross Island, the Worli sluice and the New Sluice.
- **Land use:** the Esplanade, the central rice grounds, the central flats
  "inundated in the monsoon", and salt pans east of Matunga.
- **Hills:** Nowroji Hill, Golanji Hill.

## Rules used

- A label dates a feature to 1816 only. New features get a state for 1816; earlier
  or later presence needs other evidence.
- Existing features get claims only; their states are unchanged.
- Absence or illegibility on this map is recorded but never ends or starts presence.
- New features sit at the label position: about 150 m uncertainty in the south,
  400 m north of about Dadar, where this warp checks worst.
- Names use modern spellings, with the map's own spelling kept in `names.csv`.
- Barracks, bungalows ("The Beehive", "The Retreat"), magazines and similar
  minor labels were skipped (listed in `map_observations.csv`).

## Questions for review

1. **The reprint is not purely 1812-16.** "New Mint" appears in black ink, and the
   Mint was built about 1824-29; the "New Causeway" to Old Woman's Island and a
   Byculla "Church" may also be later. Both flagged items here get lead claims and
   no state. Should the map's content date be widened (for example 1812-c.1840)?
   That would also change the transport package, which dated this map to 1816.
2. **Koil Poora (Colaba)** at the south end of Colaba: is it the Colaba Kolis'
   quarter, and how does it relate to the existing Koli Nagar record?
3. **Three labels near Sion** could not be read with confidence ("Brahmanwadee",
   "Agarwadee", "Mussulmaun Dongree"). They are listed but not recorded as features.
4. **The Worli pakhadis and Nowa Pada:** modern equivalents were not confirmed.
