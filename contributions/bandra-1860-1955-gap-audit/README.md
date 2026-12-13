# Bandra 1860-1955: gap audit

Audit only. It adds no claims, states or geometry. Counts come from the compiled model
(`data/build/historical_model.gpkg`, built 2026-12-12).

## Files

- `coverage_by_feature.csv`: 56 Bandra-area features with claim counts by period and the source and
  contribution IDs behind them.
- `existing_sources_bandra.csv`: the 77 sources already cited by those features.
- `duplicate_risks.csv`: identities and sources that new work must reuse, not recreate.
- `proposed_additions.csv`: the gaps to research and the package each belongs to.

## Coverage (claims overlapping each period, all Bandra-area features)

| 1860-1879 | 1880-1900 | 1901-1920 | 1921-1933 | 1934-1955 |
|---|---|---|---|---|
| 20 | 18 | **0** | 19 | 7 |

- **1860-1900:** almost all from the 1882 Thana Gazetteer (registered four times: BV-S001, BH-S001,
  LF-S001, MCE-S001) and the 1879 chart. The Gazetteer's Bandra entry has been read for the village
  list, the 1881 total (14,996), land use and Santa Ana, but not for its institutions or the
  village-by-village figures.
- **1901-1920:** nothing.
- **1921-1955:** map readings (1932 guide map, 1954 AMS inset) and the dated shorelines; no written
  sources.
- **Landmarks:** only St Andrew, Mount Mary, Mount Carmel (one 1932 map claim), Castella de Aguada,
  Santa Ana and the station building (modern claims only). Mount Mary's dated phases stop at 1868.

## Reuse (no new identities for these)

`settlement:bandra` (one area, owner rule RSG-D006), `settlement:pali`, `ranwar`, `chimbai`, `chuim`,
`danda`, `khar`, `khar-danda-koliwada`, `mala`, `sherly-rajan`, `naupada-bandra`, `waroda-bandra`,
`landmark:st-andrews-church-bandra`, `landmark:mount-mary-chapel` (later basilica phases go here),
`landmark:mount-carmel-church-bandra`, `landmark:bandra-railway-station-building`, `route:bbci-line`,
`route:mahim-causeway`, `route:mahim-causeway-mount-mary-road`, `landmark:santa-ana-fortified-residence`.

## Checkpoint (2026-12-13)

- **Already covered, not to repeat:** the 1640-1700 Bandra record, the c.1850 causeway-era states, the
  1881 total population, the 1932 and 1954 map readings and shorelines.
- **Would duplicate:** re-extracting the 1882 village list or the 1881 total; registering the 1882
  Gazetteer, the basilica history or the 1932/1954 maps as new sources.
- **Genuine gaps to research:** Bandra institutions and their dated phases (1860-1955); 1881
  village-by-village figures; 1901-1951 populations; written reclamation dates; station and road dates;
  dated visual sources.
- **Note:** `docs/RESEARCH_CHECKPOINT.md` says no new research packages until Step 7 of the image
  plan is done. This research was started on the owner's instruction of 2026-12-13; all packages stay
  draft.

## Outcome of the gap research (2026-12-13)

| Package | Claims | New features | Main source |
|---|---|---|---|
| `bandra-landmark-gaps-1860-1955` | 41 | 6 + 1 unresolved candidate | 1882 Thana Gazetteer; Mount Mary basilica site |
| `bandra-settlement-growth-gaps-1860-1955` | 20 | 0 | 1882 Thana Gazetteer |
| `bandra-transport-market-gaps-1860-1955` | 13 | 1 | 1882 Thana Gazetteer; basilica site |

**Not created, no evidence found:**
- `bandra-reclamation-gaps-1860-1955`: no written reclamation, embankment or seawall dates were found.
- `bandra-visual-evidence-gaps-1860-1955`: no dated 1860-1955 image whose archive page could be opened.
  Wikimedia Commons Bandra categories hold only modern photographs; the British Library, Royal Collection,
  Library of Congress picture search and Stanford returned 403/404.

**Sources tried and not readable:** Imperial Gazetteer of India 1908 (DSAL page images, no text layer);
Census of India 1901, 1911, 1921 (archive.org OCR; Bandra not found in the parts read; a 1911 row seen only
in a machine summary was not used); 1891, 1931, 1941, 1951 not read; Maharashtra State Gazetteers site (did
not resolve).

**Still open:** 1883-1955 for almost every theme; 1881 village table; census populations; railway and
station dates; Hill Road and Turner Road; Khar suburban scheme; Bandstand and Carter Road reclamation;
mosques, temples and cemeteries; Mount Carmel and St Andrew after 1882.
