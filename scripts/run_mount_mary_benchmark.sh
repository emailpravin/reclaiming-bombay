#!/bin/sh
set -eu

python_bin="${PYTHON_BIN:-.venv/bin/python}"

"$python_bin" scripts/build_canonical_model.py
"$python_bin" scripts/validate_canonical_migration.py

"$python_bin" scripts/42_camera_space_guardrails.py \
  --latitude 19.0469307 \
  --longitude 72.8225061 \
  --bearing 102 \
  --fov 62 \
  --camera-ground-elevation-m 32.06 \
  --id mount-mary-summit-ese-calibrated62 \
  --name "Mount Mary summit looking east-southeast — photographically calibrated panorama" \
  --aspect-ratio "2:1 panoramic landscape" \
  --year 1640 \
  --calibration data/evidence/view_calibrations/mount-mary-balmoral-2010.json

echo "Benchmark scene compiled under outputs/scenes/1640/mount-mary-summit-ese-calibrated62/"
