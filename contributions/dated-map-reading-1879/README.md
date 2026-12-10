# Reading of Admiralty chart 2621 (corrected to 1879), all themes

Status: **reviewed** by the project owner on 2026-12-09 and imported; the questions below remain open.

Second pass of the map-by-theme phase. Every model feature on the chart
(HMAP-S002, `MAP-ADMIRALTY-2621-1879`) was checked, and every legible named
place, landmark, shore feature and land-use label was recorded. Each check is a
claim dated 1879. `map_observations.csv` lists every check, including skipped
and unreadable labels.

## Results

| Check | Count |
|---|---|
| Existing features shown | 57, plus 2 shown only as their site (Elephanta, the Worli New Sluice) |
| Existing features not legible | 24 (most Bandra landmarks, Girgaon, Chowpatty, several Trombay villages) |
| New labelled features | 28 |

The chart reaches beyond the 1812-16 survey: Bandra, Khar, Santacruz, Kalina,
Kurla, Chembur, Trombay and the harbour islands now have dated checks.

New features by theme:

- **Settlements:** Naupada (Bandra), Jambual (Trombay).
- **Landmarks:** Apollo Bunder, Masjid Bunder, Bori Bunder, Prince's Dock (basin
  drawn; it opened in 1880), Colaba Observatory, Government House at Parel, the
  Trombay custom house, and a "Church in ruin" on Trombay hill.
- **Coast and water:** Mahalakshmi Bay, Mody Bay, Bellasis Drain, the mudflats
  "dry at low water spring tides" east of Sewri and Mazagaon, Oyster Rock,
  Green Island, the Ghat River creek, Elephanta, Butcher and Hog (Nhava) islands.
- **Land use:** salt pans and paddy at Sewri, paddy between Matunga and Wadala,
  paddy and salt pans at Mahul, and mangroves in the Sion-Trombay creek and on
  north-east Trombay.
- **Hills:** Cumballa Hill (flagstaff 270 ft), Trombay Hill ("Salsette Hill
  1000", ruin on the summit).

Repeat observations confirm many 1812-16 features in 1879: the Worli pakhadis,
Nowa Pada, the Worli sluice, the Matunga salt pans, the central flats (now
"Swamp"), Byculla, Chinchpokli, the race course, the Mint, the Custom House and
Tank Bunder.

## Rules used

- A label dates a feature to 1879 only; new features get a state for 1879.
  Existing features get claims only.
- Absence or illegibility on a navigation chart is recorded but never ends or
  starts presence.
- New features sit at the label position with about 300 m uncertainty.
- Modern names, with the chart's spelling kept in `names.csv`.

## Questions for review

1. **"Panzua"**, a village mark between Chuim and Mala, is not matched to a
   gazetteer place. Sherli Rajan or Pali?
2. **"Cheeria"** west of Chembur, **"Gowane"** south of Matunga, and the area
   names **"Mingoot"** and **"Mandly"** on the central flats are unresolved.
3. **Jambual (Trombay)** and **Naupada (Bandra)**: confirm the modern names.
4. **Hog Island** is read as modern Nhava. It lies on the harbour's east side;
   keep it in the project area?
