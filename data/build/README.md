# Build products

Generated GeoPackages, rasters, indexes, and dated snapshots belong here. Build
products must be reproducible from registered evidence, model decisions, and
versioned rules. Existing files in `data/derived/` remain untouched during the
compatibility migration.

Current generated products:

- `historical_model.gpkg`: canonical sources, claims, feature identities,
  time-varying states, geometry versions, model decisions, and raster catalogue;
- `snapshots/bombay_1640.gpkg`: dated exchange snapshot with the validated
  environmental layers and temporally selected historical features.
