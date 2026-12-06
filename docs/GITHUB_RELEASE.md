# GitHub publication plan

## Current blockers

1. No Git remote is configured.
2. The project has no top-level licence.
3. Some raw maps, photographs and research files have unknown or restricted
   redistribution rights.
4. The working directory is about 2 GB and includes large rebuildable rasters,
   archived handoffs and many generated drafts.

Do not publish the whole working directory as one Git commit.

## Recommended public core

Commit:

- `README.md`, `AGENTS.md`, `AI_README.md` and `CONTRIBUTING.md`;
- `docs/`, `schemas/` and contribution templates;
- source and claim registers whose metadata may be redistributed;
- reviewed research packages;
- build, validation and camera scripts;
- small test fixtures and migration reports;
- the canonical historical catalogue and 1640 exchange snapshot if their
  mixed-source licensing is cleared;
- a small set of curated example maps and images under `docs/assets/`.

Do not commit by default:

- restricted archival scans;
- user photographs without publication permission (the registered Mount Mary
  calibration photograph has permission and may be included);
- raw downloaded DEM tiles;
- duplicate archived handoffs;
- every generated draft and QA image;
- caches, Blender working files and rebuildable high-resolution rasters.

## Large data

Use a GitHub Release, an archival data repository or Git LFS for required
rasters. Publish checksums and a download script. A fresh clone plus the declared
data package must pass `scripts/clean_room_test.py`.

## Licensing decision needed

The repository contains code, original documentation, derived databases and
third-party data with different rights. Choose and document licences separately,
for example:

- a permissive software licence for code;
- a documentation licence for original prose;
- per-dataset licences and attribution for derived geodata;
- no redistribution for restricted source scans.

OpenStreetMap-derived data must retain its required attribution and database
licence terms. Verify the FABDEM licence before distributing derived terrain.
Do not add a blanket licence that claims rights over third-party material.

## Before the first public push

1. Choose the GitHub owner and repository name.
2. Choose the code and documentation licences.
3. Review every source register's rights fields.
4. Create a public-data manifest with file size, checksum, provenance and
   licence.
5. Remove or release-package large files.
6. Run contribution, canonical, scene and clean-room checks.
7. Create a clean publication commit and inspect it before pushing.

