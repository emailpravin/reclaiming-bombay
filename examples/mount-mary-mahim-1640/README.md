# Benchmark: Mount Mary toward Mahim and Trombay, c. 1640

This is the first complete public benchmark for Reclaiming Bombay. It is a
ground-level historical view from the summit of Mount Mary, facing 102 degrees
true with a 62-degree rectilinear field of view.

The benchmark is meant to reproduce the **geography and composition**, not the
same AI pixels.

## What is fixed

- observer coordinate, ground elevation and eye height;
- true bearing, field of view and projection;
- reconstructed terrain, water and landmass topology;
- earth-curvature and refraction assumptions;
- landmark bearings, distances, visibility and apparent scale;
- the calibrated visual mass of the Trombay ridge;
- the boundary between calculated geography and artistic interpretation.

## Files

- `camera-space-manifest.json`: complete calculated scene contract;
- `camera-space-plate.png`: labelled verification view;
- `geometry-control.png`: unlabelled composition control;
- `geometry-control-annotated.png`: human QA version;
- `geometry_masks/`: semantic masks for land, water, intertidal ground and sky;
- `imagegen-prompt.md`: prompt record used for the reference reconstruction;
- `visual-generation-prompt.md`: prompt generated from the scene compiler;
- `render-guardrails.md`: constraints that the renderer must not violate;
- `reference-reconstruction.png`: project reference image;
- `skyline-qa.png` and `geometry-lock-report.json`: geometry comparison;
- `render-record.json`: provenance of the rendered example.

The modern calibration photograph and its measured camera record are in
`data/evidence/`.

## Rebuild requirements

Download the `bombay-1640-data-v0.1` release into the repository root, then run
the clean-room instructions in `docs/QUICKSTART.md`. The resulting reconstruction
may differ stylistically, but the geographic controls should agree within the
recorded tolerances.
