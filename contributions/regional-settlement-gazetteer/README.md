# Regional settlement gazetteer

This package brings every settlement record already in the repository into one
continuous regional gazetteer of 104 identities. It keeps three things apart:

- **the source record**: what one source says, with its own name, date,
  coordinates, CRS and uncertainty;
- **the stable identity**: the place, labelled by its modern name and modern
  area;
- **the interpretation**: matches, quarters, same-name places, and the rule that
  later coordinates are not historical positions.

Status is `validated`. The canonical builder imports only `reviewed` or
`accepted` packages, so nothing here changes the current model or any snapshot.

## Rules applied (owner review, 2026-12-08)

- **Modern names.** Each identity's main label is its present-day name. Source
  spellings and older forms ('Matoonga', Bandora, Sanvar) are kept in
  `names.csv`.
- **Same-name places.** These are separate identities with a locality
  qualifier:
  - Versova (Andheri West) and Varsova (Ghodbunder);
  - Dongri (South Mumbai) and Dongri (Uttan);
  - Vashi (Mahul);
  - Diva (Airoli).
- **Quarters.** A Koliwada is the fishermen's quarter of the village it is
  named after, and Mora Gaon is the Koli village within Juhu. Each quarter has
  `part_of` its village; the generic Koliwada record is the one in Sion.
- **Colaba.** Kolbhat (Kola-bhat) is recorded as the historical name of Colaba,
  linked to the Koli settlements and estates of the southern islands. Koli Nagar,
  near Cusrow Baug, is `part_of` Colaba.
- **Bandra.** Bandra is one broad area identity. It contains:
  - the Santa Ana college and landing;
  - the villages Pali, Chimbai, Ranwar, Mala, Sherly Rajan, Chuim and Danda;
  - landmarks such as Bandra Fort, St Andrew's Church and Mount Mary.

  The two earlier Bandra groupings map to it.
- **Areas.** Every identity has a modern `area`. `historical_area` keeps a
  grouping such as Bandra where the modern area differs (Chuim and Danda are in
  Khar West today). Views select settlements by location, never by area.
- **Points for named places.** Places named in sources but lacking a point get a
  modern OpenStreetMap point dated 2026: Danda, Mala, Sherly Rajan, Sewri,
  Mahul, Malvani and Dongri (South Mumbai). Trombay, Versova (Andheri West),
  Vitawa, Gavanpada, Chendani and Bandra have no separate point.

## Files

| File | Contents |
|---|---|
| `settlements.csv` | One row per identity: modern name, area, historical area, `part_of`, linked points, notes |
| `features.geojson` | 91 attestation points: 84 pilot records with original EPSG:32643 coordinates, and 7 modern OSM points with element IDs |
| `sources.csv` | The three pilot sources, Teixeira's concordance (lead), the owner's review, and the December 2026 OSM lookups |
| `claims.csv` | Name-and-location attestations, concordance leads, the owner's statements and OSM checks of the same-name points |
| `names.csv` | Modern names, source spellings, alternate names and historical-form leads |
| `identity_crosswalk.csv` | Every existing record mapped from its current canonical ID to its proposed identity |
| `candidate_matches.csv` | Matches with their status: resolved by review, still proposed, or a concordance lead |
| `population_evidence_index.csv` | Existing population, household and density records by kind; no new values |
| `model_decisions.csv` | Policies for later points, name matching, project-assigned points, modern names, areas and the Bandra merge |

## Geometry roles and uncertainty

| Source | Role | Valid | Uncertainty |
|---|---|---|---|
| 1812-16 survey | `survey_label_point_1812_16` | 1812-1816 | 150 m |
| Pilot OSM extract | `modern_village_core_proxy` | 2025-2026 | 50 m |
| Sheppard 1917 | `project_assigned_approximate_point` | 1917 | 1,000 m |
| OSM lookups, 2026 | locality, neighbourhood, street-name or area-label proxy | 2026 | 150-300 m |

None of these points is evidence of where a settlement stood, or how large it
was, before its source date. All have `preferred_for_model: false`.

## Proposed identity changes

When this package is reviewed, these canonical IDs change:

- `settlement:versova` becomes `settlement:varsova-ghodbunder`;
- `settlement:dongri` becomes `settlement:dongri-uttan`;
- `settlement:kolbhat-colaba-koli-hamlet` becomes `settlement:colaba`;
- `settlement:bandra-settlement-system` and `settlement:bandra-villages` both
  become `settlement:bandra`.

New identities: Bandra, Danda, Mala, Sherly Rajan, Trombay, Versova (Andheri
West), Sewri, Mahul, Malvani, Vitawa, Gavanpada, Chendani and Dongri (South
Mumbai).

## Still open

- Whether Trombay village and Trombay Koliwada are the same core.
- All 32 Teixeira concordance leads, which need checking against the page
  images.
- Historical presence before each attestation date for most places.

## Canonical-model issues found, not changed here

1. `scripts/build_canonical_model.py` passes `settlement_id` as the type field
   for `settlement_model_1640`, so 81 settlements have `feature_type` values
   such as `ST0001`. Chuim, Pali and Ranwar carry Stage-2 pattern text instead.
2. All 84 pilot points get a default validity of 1600-1700 and enter
   `bombay_1640.gpkg`, although their sources date from 1812 to 2026.
3. The builder does not yet read `settlements.csv`, `names.csv`,
   `identity_crosswalk.csv` or `candidate_matches.csv`.
