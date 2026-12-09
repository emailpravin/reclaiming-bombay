# Heritage and archaeological candidate sites

This package proposes candidate landmarks for the regional model, from two
directions:

- **sites that exist today**, from official and recognised heritage lists;
- **sites that no longer exist, or survive only in altered form**, recorded in
  narrative sources already registered in the repository.

Status is `reviewed` (project owner, 2026-12-08); the canonical builder imports
it. A candidate carries only a modern location. It enters a dated
snapshot only when its construction, use and loss dates have their own
evidence.

## Sources

| Source | Use |
|---|---|
| ASI, List of Centrally Protected Monuments (PDF dated 8 April 2025) | Checked directly: 10 national monuments in the area (Mumbai Circle nos. 5-12, 64, 65) |
| Wikidata (CC0, queried 2026-12-08) | Site points, official IDs, and state-protected, Portuguese-heritage, railway, Gandhi and World Heritage designations |
| Greater Bombay Gazetteer, Places chapter (MCE-S005) | Lost and altered sites |
| Thana Gazetteer, Bandra entry (MCE-S001) | Site of Santa Ana in 1882 |
| MCGM graded heritage list | Registered as a lead only; not imported |

## Candidates (39)

**Exist today (30)**

| Group | Sites |
|---|---|
| National monuments (ASI) | Parel relief (Baradeva), Sion Fort, Kanheri Caves, Mahakali Caves (Kondivite), Jogeshwari Caves, Mandapeshwar Caves, Mandapeshwar Portuguese churches and watch tower, Mandapeshwar Portuguese monastery and watch tower, Elephanta Caves, Elephanta brick stupa |
| State protected | Riwa Fort, Fort George, Mahim Fort, Bandra Fort (Castella de Aguada), Sewri Fort, Gateway of India, Banganga Tank, Gowalia Tank |
| Portuguese-heritage inventory | St Andrew's Church, St Michael's Church, Madh Fort, Dongri Fort (Uttan), Church of Our Lady of Bethlehem (Uttan), St John the Baptist Church (Thane) |
| Other designations | Chhatrapati Shivaji Maharaj Terminus, Bandra railway station building, railway hospital building (Bhayandar), Mani Bhavan, Rajabai Clock Tower, Victorian Gothic and Art Deco Ensembles of Mumbai |

Thirteen of these match landmarks already in the model; their match is recorded
on the existing feature ID.

**Lost or altered (9)**

| Site | Record |
|---|---|
| Church of Our Lady of Hope (Esperança) | On the Esplanade; demolished, re-erected at Kalbadevi in 1760, demolished again; an old cross gave its name to Cross Maidan |
| Santa Ana, Bandra | Site about 100 yards south-west of Bandra station, under slaughter-houses in 1882 (destroyed 1737, already recorded) |
| Bombay manor house / Bombay Castle | Upper part of the Fort House to be pulled down, 1757 |
| Original Juma mosque, Dongri (South Mumbai) | Near the Dongri Fort reservoir; demolished 1750-60 |
| Juma mosque on the Esplanade | Built after that; dismantled 1770 |
| Raghunathrao's tower, Malabar Point | Stood about 1774; in ruins by 1813 |
| Ruined temple near Goregaon | Eleventh or twelfth century; traces 300 yards north of Goregaon temple |
| Portuguese church at Devalacha Talav (Kondivita) | Ruins beside the Church pond |
| Buddhist cistern at Mulgaon pond | Ruins of an underground cistern, A.D. 100-500 |

Only the Esperança site has a point, an approximate marker at Cross Maidan. The
others still need locating.

## Also proposed

`feature_aliases.csv` merges three duplicate landmark IDs created by the pilot
import: two for Mahim Fort, two for the Makhdoom Ali Mahimi shrine and two for
St Andrew's Church.

## Not yet covered

- The MCGM graded heritage list, about 948 buildings and precincts in 2012.
- The other 96 component buildings of the Victorian Gothic and Art Deco World
  Heritage ensemble.
- A check of the state-protected IDs against the Maharashtra Directorate of
  Archaeology's own list.
- Lost sites in sources not yet registered, such as parish histories, Fryer's
  full text and early English records.
