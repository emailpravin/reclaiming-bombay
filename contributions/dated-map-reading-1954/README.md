# Reading of the AMS Bombay and Vicinity inset (1954), all themes

Status: **reviewed** by the project owner on 2026-12-09 and imported.

Last pass of the map-by-theme phase. Every model feature on the US Army Map
Service NE 43-1 "Bombay and Vicinity" inset (HMAP-S004, `MAP-AMS-NE43-1-1954`) was
checked on the re-georeferenced map. Each check is a claim dated 1954.
`map_observations.csv` lists every check.

## Re-georeference (in `historical-map-spine`)

The first georeference failed (450-700 m; four of seven controls misplaced). It was
redone on 2026-12-09 with 11 controls on named features: affine, fit RMS 153 m,
leave-one-out median 154 m. The inset is a generalised drawing with internal
distortion, so no single transform fits it much better; positions carry about
250 m uncertainty. See `historical-map-spine/georeferencing/ams-1954-report.md`.

## Dating

The sheet's compilation note reads that it was compiled in 1954 from Survey of
India maps of 1925-34 and charts of 1914-1939, with planimetric detail revised by
photographic methods. Claims are dated 1954, but some detail may be older.

## Results

| Check | Count |
|---|---|
| Existing features shown | 23, plus 7 shown only as their site |
| Not shown | 3 |
| Not legible | 6 |
| New features | 1 (Mahim Bay) |

What the 1954 inset adds:

- **Presence in 1954** for the docks (Prince's, Victoria, Alexandra), the Mint, the
  Mahalaxmi race track, Raj Bhavan, the Colaba Observatory, Worli, Bandra, Dharavi,
  Sewri, Santacruz, Kurla and Kurmuri, and the Mahim and Mahul creeks.
- **Change by 1954:** the Back Bay reclamation is labelled "Under Reclamation" off
  Colaba and complete along Marine Drive; the tidal mud north-east of Sewri is drawn
  as reclaimed ground; no islet is drawn at Haji Ali or Cross Island.
- **Kurmuri** is labelled north of Kurla, so it was still a named place in 1954.

## Owner decisions (2026-12-09)

1. Haji Ali and Cross Island stay recorded as "not shown"; on a generalised inset
   this never ends their presence.
2. The 1954 "Fort George" label by the Castle matches the 1932 map; both are kept
   alongside the earlier map positions (see dated-map-reading-1933, GMR-D002).
