# Bandra 1600-1955: data readiness for a continuous aerial reconstruction

Written 13 December 2026 by Claude (Claude Code), the data and GIS agent. No image or video was produced. The data stays
geographically general and is not tied to one camera.

## 1. Summary

| Target date | Renderable? | Strongest evidence | Main weakness |
|---|---|---|---|
| 1600 | partial | 1640 base terrain and shore; Jesuit house, fort and St Andrew's | building forms class-level |
| 1640 | **yes** | reviewed 1640 foundation (settlement forms, landmarks, paths, shore corrections) | Mount Mary 1640 from the basilica site |
| 1739 | partial, low | abandonment 1737; Santa Ana and Mount Mary destroyed | no map; envelopes modelled |
| 1816 | partial, low | Salsette manuscript names; 1640 land | Bandra not on the 1812-16 survey |
| 1845 | **yes** | causeway era (accepted package); Mount Mary 1850 view | population modelled (8,000-12,000) |
| 1865 | partial | institutions dated 1852-1867; railway growth 1860-64 | no map 1850-1879; envelopes modelled |
| 1890 | partial | 1882 Gazetteer (institutions, population 1881, house forms); 1879 coastline | village extents modelled |
| 1915 | partial, low | Mount Mary 1904; St Stanislaus 1904 and 1913 | no map or census read for 1891-1931 |
| 1933 | **yes** | 1932 guide map: village blocks, zones, roads, landmarks, marsh, tidal flats | positions about 60-100 m |
| 1955 | partial | 1932 layout + 1938-1954 building phases | post-1932 reclamation undated; 1954 inset coarse |

"Partial" means the land, water and main landmarks can be drawn, but settlement extents or density are modelled,
not observed.

## 2. What the compiled model contains

The canonical model was rebuilt on 13 December from **reviewed and accepted packages only** (36 packages; 395
features, 1,132 claims, 593 states, 279 decisions). Included:

bandra-1640-1700-deep-research (accepted), bandra-1675-gap-research, bandra-evidence-1640, bandra-hill-terrain,
bandra-shore-1640, bombay-fort-defences-1665-1889, bridged-settlement-envelopes, dated-land-use-1932,
dated-map-reading-1812-16, dated-map-reading-1879, dated-map-reading-1933, dated-map-reading-1954,
dated-map-reading-salsette-c1810, dated-map-transport-links, dated-shorelines, dated-shorelines-1816,
dated-shorelines-1879, foundational-geology-soils, heritage-candidate-sites, historical-map-spine,
initial-bombay-1640-pilot (validated; legacy inputs), landmark-forms-1640, landmark-location-corrections,
mahim-causeway-era-c1850 (accepted), manor-constraints-1640, manor-gun-platform-1634, map-bracketed-presence,
marine-drive-back-bay-1640-1700 (accepted), period-sources-1640, regional-settlement-gazetteer, route-forms-1640,
santa-ana-form-1675, settlement-forms-1640, settlement-location-corrections, settlement-presence-review,
teixeira-bacaim-1600-1665.

Snapshots rebuilt: 1640, 1675, 1850, 1879, 1932 and a new 1954.

**None of the Bandra 1860-1955 packages is in the compiled model.** They are all draft and await owner review.

## 3. Bandra packages (all draft)

| Package | Claims | Geometries | New IDs | Content |
|---|---|---|---|---|
| bandra-1860-1955-gap-audit | 0 | 0 | 0 | coverage audit |
| bandra-landmark-gaps-1860-1955 | 41 | 1 | 7 | 1882 Gazetteer institutions; Mount Mary phases |
| bandra-settlement-growth-gaps-1860-1955 | 20 | 0 | 0 | 1881-82 communities, houses, municipality |
| bandra-transport-market-gaps-1860-1955 | 13 | 0 | 1 | causeway, station traffic, roads, port, market |
| bandra-institution-histories-1840-1955 | 55 | 0 | 7 | churches, schools, hospital, mosques to 1955 |
| bandra-st-andrews-school-1780-1955 | 8 | 0 | 2 | St Andrew's School; Khar Indian Christians' School |
| **bandra-landmark-geolocation-1860-1955** | 24 | 21 (9 map-derived, 12 modern-site) | 4 | 1932 positions; OSM modern sites |
| **bandra-reclamation-growth-1840-1955** | 10 | 33 (map-derived) | 6 | land-change envelopes; 1932 conditions; gap list |
| **bandra-settlement-envelopes-1600-1955** | 19 | 102 (18 map-derived, 84 modelled) | 7 | 1932 village blocks and zones; modelled envelopes; density model |
| **bandra-period-states-1600-1955** | 2 | 2 (map-derived) | 2 | 20 proposed landmark and route states |
| **bandra-visual-evidence-1860-1955** | 2 | 0 | 0 | visual register and search log |
| **bandra-dated-states-1600-1955** | 0 | 0 | 0 | structured per-date summary (`bandra_dated_states.csv`); generation script |

Bold: created in this pass. Every geometry has `preferred_for_model: false`.

## 4. Direct evidence versus modelled states

**Direct evidence** (documented claims from primary or official sources):
- 1882 Thana Gazetteer (institutions, 1881 population and composition, house forms, municipality, station traffic);
- 1932 guide map (village built-up blocks, zones, Hill Road, Perry and Turner Roads, St Joseph's, St Andrew's, the
  slaughter yard, a hospital, the station, the tank, the Parsi orphanage, the Khar dargah, Khar Market, the tidal flat
  and the marsh);
- parish and institutional histories (St Peter's, St Andrew's, St Stanislaus' 1963 centenary history, Holy Family,
  the Mount Mary basilica).

**Leads, not to be promoted without corroboration:** Mount Carmel 1891-94, St Stephen's, St Anne's, the Calvary chapel,
the St Roque shrine, the mosques, Bandra Talao's identity, Holy Family 1953, St Andrew's School 1780, the Khar
Indian Christians' School, both visual items. In total 29 lead claims.

**Modelled:**
- village envelopes for 1739, 1816, 1845, 1865, 1885, 1915 and 1954 (rule SEN-D002);
- population for c.1850 (MCE-C020);
- household and compound ranges (SEN-D001);
- allocation by 1932 block area (SEN-D003);
- land-change envelopes (map differences, timing unknown inside each interval).

**Recommended for owner review:** the documented claims in the landmark, settlement-growth, transport,
institution (32 documented), geolocation and settlement-envelope packages. Because these packages mix documented
claims with leads, the recommendation is to review them claim by claim, or to make a clean reviewed package holding
only the accepted claims. No package was promoted in this pass.

## 5. Weak periods and research gaps

- **1891-1955 population:** no census figure for Bandra or Khar could be read. The 1911 table was seen only in a
  machine summary of garbled OCR.
- **1883-1931 written record:** almost nothing between the 1882 Gazetteer and the 1932 map except institution
  histories.
- **Reclamation:** no written date for any Bandra fill, embankment or seawall. The 1932 map shows the tidal flat south
  of the town and the marsh east of the station still open. Bandstand and Carter Road are not on the 1932 map. Their
  construction dates are gaps.
- **Railway:** the date of the line and station at Bandra (MCE-C004 says 1852; traffic is recorded from 1873).
- **Unresolved identities:** St Anne's vs the Mala chapel; Bandra Talao vs the 1882 reservoir (supported by the 1932
  tank); St Stephen's vs the 1882 English church; the 1932 hospital; the Khar dargah.
- **Unlocated:** Readymoney dispensary, Mala chapel, Calvary chapel, St Roque shrine, St Andrew's School.
- **Visual sources:** major archives blocked or empty; two dealer-site items only.

## 6. Conflicts kept, not resolved

- St Andrew's 1864: rebuilt (Gazetteer) vs repairs (parish).
- Mount Mary road: 1848-52 vs 1854.
- Mahim causeway "1885" (basilica site, lead) vs 1843-45.
- Mount Mary destroyed 1738 vs Santa Ana 1737.
- St Stanislaus land 1855 vs 1885.
- Holy Family 10 vs 22 beds.
- **Map-derived "losses" of land** (1850-1879, 1932-1954) are method differences, not erosion.

## 7. Validation and tests (13 December 2026)

| Check | Result |
|---|---|
| Contribution validator, 12 Bandra packages | all OK |
| Canonical build (6 snapshots: 1640, 1675, 1850, 1879, 1932, 1954) | exit 0 |
| Research-coverage build | exit 0 (claims with own dates 1,021; from states 89; undated 22) |
| Duplicate claim, source and state IDs across all packages | none |
| New feature identities clashing with the model or other packages | none |
| Temporal intervals (valid_from <= valid_to), new packages | all valid |
| Geometry validity, 158 new geometries | all valid (one envelope repaired during the run) |
| Landmarks on land in every period of their proposed states (27 checks) | all on dry land |
| Reclamation envelopes start after their earlier map year | yes |
| Hill Road and Perry/Turner Road on 1932 land | 99.9% and 100% |
| 1932 village blocks on 1932 land | 10 of 12 fully; Naupada 89%, Danda 72% (edge digitising over the shore) |
| Automated test suite (`tests/`, QGIS Python, unittest) | 72 run, 71 pass, 1 fails (below) |

**The one failure:** `test_bombay_1850_surface_regression.test_1640_surface_schema_remains_compatible`.
The test expects the 1640 snapshot's `surface_1640` layer to have no `terrain_override_method` column. Since
`bandra-hill-terrain` (reviewed 11 December) raised Bandra hill for 1500-1700 with a `stretch_crest` terrain override,
the 1640 snapshot carries that column. So the test's expectation predates that import. None of the Bandra packages
in this pass are in the compiled model, so they cannot cause it. The test was not changed; updating it is for the
owner to decide.
