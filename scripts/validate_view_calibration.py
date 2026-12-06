#!/usr/bin/env python3
"""Validate a registered terrain/camera calibration without external packages."""

from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path


def fail(message: str) -> None:
    raise SystemExit(f"calibration validation failed: {message}")


def main() -> None:
    if len(sys.argv) != 2:
        fail("usage: validate_view_calibration.py <calibration.json>")
    path = Path(sys.argv[1]).resolve()
    data = json.loads(path.read_text(encoding="utf-8"))
    for key in (
        "schema_version", "calibration_id", "status", "source", "image",
        "camera_site", "terrain_observations", "solved_camera", "use_policy",
    ):
        if key not in data:
            fail(f"missing {key}")
    if data["schema_version"] != "1.0":
        fail("unsupported schema_version")
    lon = float(data["camera_site"]["longitude"])
    lat = float(data["camera_site"]["latitude"])
    if not (-180 <= lon <= 180 and -90 <= lat <= 90):
        fail("camera coordinate outside valid longitude/latitude range")
    low_fov, high_fov = map(float, data["solved_camera"]["horizontal_fov_deg_range"])
    if not (0 < low_fov <= high_fov < 180):
        fail("invalid horizontal_fov_deg_range")
    if not data["terrain_observations"]:
        fail("at least one immutable terrain observation is required")
    if data["use_policy"].get("terrain_and_camera_only") is not True:
        fail("modern photographic calibration must be restricted to terrain and camera")
    locator = Path(data["source"].get("local_locator", ""))
    checksum_status = "not_checked"
    if locator.is_file():
        observed = hashlib.sha256(locator.read_bytes()).hexdigest()
        expected = data["source"].get("sha256")
        if expected and observed != expected:
            fail("source checksum mismatch")
        checksum_status = "matched"
    print(json.dumps({
        "status": "passed",
        "calibration_id": data["calibration_id"],
        "terrain_observation_count": len(data["terrain_observations"]),
        "source_checksum": checksum_status,
    }, indent=2))


if __name__ == "__main__":
    main()

