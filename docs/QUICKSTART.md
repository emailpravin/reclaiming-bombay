# Quick start

This guide is for someone who wants to inspect the evidence, add a source or
compile a historical view with an AI coding assistant.

## 1. Install the core tools

Python 3.12 is the tested version.

```sh
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

QGIS is optional for opening and editing the map projects. Blender is optional
for experimental 3D rendering. Neither is needed to contribute a written
source.

## 2. Tell your AI assistant what to read

Use this instruction:

> Read `AGENTS.md` and `AI_README.md` completely. Keep sources, claims,
> interpretations, dated maps, scenes and generated images separate. Do not
> treat a generated image as evidence.

## 3. Add one historical source

Copy the templates:

```sh
cp -R contributions/templates contributions/my-contribution
```

Add source metadata to `sources.csv` and one proposition per row to
`claims.csv`. Then validate it:

```sh
.venv/bin/python scripts/validate_contribution.py \
  contributions/my-contribution
```

Structural validation does not prove that a claim is historically correct.
The package must still be reviewed.

## 4. Rebuild the dated model

Accepted and reviewed contribution packages are imported by the canonical
builder:

```sh
.venv/bin/python scripts/build_canonical_model.py
.venv/bin/python scripts/validate_canonical_migration.py
.venv/bin/python scripts/validate_scene_migration.py
```

The build creates the canonical catalogue at
`data/build/historical_model.gpkg` and dated exchange snapshots under
`data/build/snapshots/`.

## 5. Compile a view before generating an image

A natural-language request must be resolved to explicit camera inputs:

- observer latitude and longitude;
- observer ground elevation and eye height;
- target year;
- true bearing;
- horizontal field of view;
- aspect ratio and visibility distance.

The scene compiler calculates distance, apparent size, terrain occlusion and
camera placement. Inspect its control plate and manifest before asking an image
model to render the view. See `AI_README.md` for the full workflow.

## 6. Install the v0.1 data release

The large reconstruction inputs are GitHub Release assets rather than ordinary
Git files. With the GitHub command-line tool installed:

```sh
mkdir -p ../bombay-1640-data-v0.1
gh release download data-v0.1 \
  --repo emailpravin/reclaiming-bombay \
  --dir ../bombay-1640-data-v0.1
.venv/bin/python scripts/install_data_release.py \
  ../bombay-1640-data-v0.1
```

The installer verifies every checksum before placing the terrain and geographic
fixtures in their expected paths. Do not substitute an unregistered raster or
GeoPackage silently.

The FABDEM-derived terrain is licensed for non-commercial use under CC
BY-NC-SA 4.0. Other layers retain the terms recorded in `NOTICE.md` and their
source registers.

## 7. Rebuild the Mount Mary benchmark

```sh
scripts/run_mount_mary_benchmark.sh
```

Compare the newly generated geometry control with
`examples/mount-mary-mahim-1640/geometry-control.png`. The controlled geography
should match even though a newly generated painting will not be pixel-identical.
