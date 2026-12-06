# Clean-room independence test

Run:

```sh
.venv/bin/python scripts/clean_room_test.py
```

The test creates a temporary project containing only declared contribution
inputs, terrain rasters, schemas, regression fixtures, and active build scripts.
It deliberately excludes:

- all of `archive/legacy/`, including the former handoff, pilot, and research
  directories;
- all existing canonical build products;
- all prior generated scene outputs.

Inside that isolated project it validates the contribution, rebuilds the
canonical catalogue and 1640 snapshot, compiles all benchmark scenes, and runs
both data and scene regression checks. The result is written to
`clean_room_report.json`.

Passing this test means the active pipeline does not depend on the legacy
archive. The archived files remain a historical release and audit record.
