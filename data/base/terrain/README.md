# Terrain inputs

The active pipeline expects two local rasters here:

- `fabdem_raw_regional.tif`: unmodified regional FABDEM reference;
- `terrain_1640_best_estimate.tif`: documented historical-terrain build used
  for visibility.

They are large and excluded from ordinary Git history. Their checksums and
legacy provenance are recorded in `migration/declared_input_checksums.json`.
For the current migration they are copied without modification by
`scripts/migrate_legacy_inputs.py`.

Future publication should place these rasters in a versioned data release or
rebuild them from the registered FABDEM source and correction layers.
