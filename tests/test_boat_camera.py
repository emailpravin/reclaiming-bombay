"""Boat camera (owner decision 2026-12-10, Santa Ana view).

Expected behaviour, written before the code:
- without --observer-on-water, a camera on water fails the landmass check, as
  before (no accidental water cameras);
- with --observer-on-water on water, the check passes, the viewpoint records
  the boat camera, and the eye height is measured from the water surface (0 m);
- with --observer-on-water on land, the check fails.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"
RUN_ROOT = ROOT / "outputs" / "test-runs" / "boat-camera"
WATER = ("19.0375", "72.8300")     # Mahim Bay, permanent water in 1850
LAND = ("19.0469307", "72.8225061")  # Mount Mary summit


def compile_view(view_id: str, point: tuple[str, str], on_water: bool) -> dict:
    command = [
        sys.executable, str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
        "--latitude", point[0], "--longitude", point[1], "--bearing", "80", "--fov", "60",
        "--year", "1850", "--snapshot", str(SNAPSHOT_1850),
        "--output-root", str(RUN_ROOT.relative_to(ROOT)), "--id", view_id, "--name", view_id,
    ] + (["--observer-on-water"] if on_water else [])
    subprocess.run(command, check=True, cwd=ROOT, capture_output=True)
    return json.loads(next((RUN_ROOT / view_id).glob("*_camera_space_manifest.json")).read_text())


def landmass_check(manifest: dict) -> str:
    return next(c["result"] for c in manifest["pre_generation_gate"]["checks"] if c["check"] == "landmass topology resolved")


class BoatCameraTests(unittest.TestCase):
    def test_water_camera_without_option_fails(self) -> None:
        self.assertEqual(landmass_check(compile_view("test-boat-off", WATER, False)), "fail")

    def test_water_camera_with_option_passes(self) -> None:
        manifest = compile_view("test-boat-on", WATER, True)
        self.assertEqual(landmass_check(manifest), "pass")
        self.assertTrue(manifest["viewpoint"]["observer_on_water"])
        self.assertEqual(manifest["viewpoint"]["camera_ground_elevation_m"], 0.0)

    def test_land_camera_with_option_fails(self) -> None:
        self.assertEqual(landmass_check(compile_view("test-boat-land", LAND, True)), "fail")


if __name__ == "__main__":
    unittest.main()
