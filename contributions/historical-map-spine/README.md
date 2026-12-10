# Dated historical map spine

This reviewed contribution (2026-12-09) registers the principal maps selected to anchor changes
in Bombay and Salsette between the early nineteenth century and the present.

The source scans are research inputs, not automatically trusted geometry. Each
map must pass three checks before it can support a dated surface:

1. source date, edition history, purpose and rights are recorded;
2. control points and transformation error are reviewed;
3. independent stable features are checked after warping.

Downloaded archival pixels live under `data/raw/historical/` and are ignored by
Git. Project-created metadata and control points live in this contribution.

## Status

- Bellin 1764: registered as the earliest regional relational anchor. It shows
  the major islands relatively separate, but is deliberately not treated as
  measured shoreline geometry.
- Dickinson 1812-16: provisional affine alignment, 31 m internal RMS. It is
  useful for topology; the later printed reproduction is not cadastral truth.
- Admiralty 2621: provisional affine alignment, 96 m internal RMS. Record the
  chart as surveyed by 1864 and corrected through the 1879 issue.
- Survey of India guide map (1923 base, additions to 1932, printed 1933): the
  Princeton high-resolution scan, georeferenced by the project on 2026-12-09 (21
  controls, affine, about 44 m RMS). It replaced the earlier MapWarper research copy. The scan is used for research and cited, but source
  pixels are not redistributed.
- AMS 1954: the two sheet versos contain substantially the same Bombay and
  Vicinity inset. NE 43-1 is the primary colour copy (76 m internal RMS) and
  NE 43-5 is a duplicate check, not a second half of a mosaic.
- Modern Sentinel-2: STAC item and preview frozen on 2026-12-07.
- Modern OSM coastline: frozen on 2026-12-07 (VK Maps Overpass, 102 ways).

## Independent check (2026-12-09)

Stable sites not used in the fits were measured on each warped map
(`check_points.csv`, `georeferencing/independent-check-2026-12-09.md`):

- Dickinson 1812-16: 50-130 m south of Worli-Parel; about 400 m at Sion and Riwa.
- Admiralty 1879: 60-270 m, with northern features drawn west of their sites.
- Survey of India guide map: 12-66 m leave-one-out at nine sites, 32 m at a held-out check (Princeton scan); the best-aligned map.
- AMS 1954: the first georeference failed (450-700 m, misplaced controls). Redone
  on 2026-12-09 with 11 controls on named features: about 150-250 m. The inset is
  a generalised drawing, so positions carry about 250 m uncertainty.

## Coverage conclusion

The spine is strong enough for Bandra, Mahim, Bombay Island and southern
Salsette shoreline/route comparisons. It is not equally strong for all of
Salsette. North of roughly Juhu-Andheri, terrain coverage continues but the
dated urban-map sequence becomes sparse. The research-coverage layer must
show that decline rather than extrapolate the southern evidence silently.

The acceptance target is historical topology: which land mass a feature sits
on, where water or marsh intervenes, which shore a route reaches, and the broad
direction and order of features. It is explicitly not metre-scale coastline
measurement.

Bellin has a narrower role within that topology: it may support an island's
identity and broad separation when corroborated, but later surveys and terrain
control its shape, bearing, scale and position.

No coastline, settlement or route claim is created merely by registering a
map. Those observations will be extracted only after geometric review.
