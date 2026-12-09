# Regional settlement gazetteer

This package brings every settlement record already in the repository into one
continuous regional gazetteer of 104 identities. It keeps three things apart:

- **the source record**: what one source says, with its own name, date,
  coordinates, CRS and uncertainty;
- **the stable identity**: the place, labelled by its modern name and modern
  area;
- **the interpretation**: matches, quarters, same-name places, and the rule that
  later coordinates are not historical positions.

Status is `reviewed` (project owner, 2026-12-08), so the canonical builder
imports it: claims, attestation points, identity labels and areas, part_of
relations, names, and the Bandra ID aliases.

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
| `feature_identities.csv` | One row per identity: modern name, area, historical area, `part_of`, linked points, notes |
| `features.geojson` | 91 attestation points: 84 pilot records with original EPSG:32643 coordinates, and 7 modern OSM points with element IDs |
| `sources.csv` | The three pilot sources, Teixeira's concordance (lead), the owner's review, and the December 2026 OSM lookups |
| `claims.csv` | Name-and-location attestations, concordance leads, the owner's statements and OSM checks of the same-name points |
| `names.csv` | Modern names, source spellings, alternate names and historical-form leads |
| `feature_aliases.csv` | Retired IDs and their replacement (the two Bandra groupings to `settlement:bandra`) |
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

The attestation interval is kept as `attested_from`/`attested_to`; the
geometry itself is undated. A point can therefore place a settlement in a view
for any year in which a dated state makes the settlement present. It is never
evidence of presence, historical position or extent. All points have
`preferred_for_model: false`.

## Identity changes applied

- `settlement:versova` became `settlement:varsova-ghodbunder` (pilot ST0044);
- `settlement:dongri` became `settlement:dongri-uttan` (pilot ST0022);
- `settlement:kolbhat-colaba-koli-hamlet` became `settlement:colaba` (pilot ST0015);
- `settlement:bandra-settlement-system` and `settlement:bandra-villages` became
  `settlement:bandra` through `feature_aliases.csv`.

The pilot changes are recorded in `migration/feature_identity_map.csv`.

New identities: Bandra, Danda, Mala, Sherly Rajan, Trombay, Versova (Andheri
West), Sewri, Mahul, Malvani, Vitawa, Gavanpada, Chendani and Dongri (South
Mumbai).

## Still open

- Whether Trombay village and Trombay Koliwada are the same core.
- All 34 Teixeira concordance leads, which need checking against the page
  images.
- Historical presence before each attestation date for most places.

## Builder changes made with this review

1. Settlement feature types now come from the canonical ID prefix (`settlement`
   or `settlement_zone`) instead of the pilot record ID or pattern text.
2. Pilot settlement states start at the date their source attests them (1812,
   1917, or the OSM extract's 2025), not a default 1600-1700. A settlement is
   present in an earlier snapshot only through another dated, evidence-backed
   state; its point remains usable as a location proxy. The 1640 snapshot now
   holds 8 settlement points (Bombay town, Cavel, Chimbai, Chuim, Girgaon,
   Pali, Ranwar, Walkeshwar) instead of 84. Rendered landmarks and settlement
   zones are unchanged.
3. The builder reads three optional package files: `feature_identities.csv`,
   `names.csv` and `feature_aliases.csv`. The feature table gains
   `modern_area` and `historical_area`.
