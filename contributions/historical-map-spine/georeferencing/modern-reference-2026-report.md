# Modern reference snapshot, 2026-12-07

## Sentinel-2

- STAC service: Element 84 Earth Search
- Item: `S2B_43QBB_20261207_0_L2A`
- Acquisition: 2026-12-07T05:53:43.549Z
- Reported tile cloud cover: 0.00136%
- Frozen locally: complete STAC item metadata and preview image

This scene is a visual check on the modern shore. Tide, suspended sediment,
cloud metadata and wave state prevent treating a single optical image as an
exact legal coastline.

## OpenStreetMap coastline

After transient failures on other public instances, VK Maps Overpass returned
the regional extract on 2026-12-07. It contains 102 coastline ways and was
converted to `data/derived/modern_osm_coastline.gpkg` in EPSG:32643. Raw JSON
and the derived GeoPackage are local/rebuildable; source metadata and the build
script are committed.
