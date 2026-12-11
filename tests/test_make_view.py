"""Plan step 5: one command per view.

Needs the built 1850 snapshot and data/build/research_coverage.gpkg.

Expected behaviour, written before the code:
- `make_view.py --at "Mount Mary church" --toward "Mahim Fort" --year 1850`
  resolves both places from the model, compiles, audits and gates the view,
  and writes a pack in outputs/views/<view-id>/;
- rerunning gives byte-identical manifest, audit, plates and legend;
- the pack's PASTE_INTO_CHATGPT.md lists the images to upload, says NOT READY
  when the gate fails, and has an evidence row for every feature in the
  manifest;
- an ambiguous place name stops with the candidates listed, never a guess
  ("Dongri": South Mumbai and Uttan);
- "lat,lon" and a numeric bearing are accepted;
- the default frame is 2:1 landscape (owner decision at Step 6 review).
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "make_view.py"
VIEW_ID = "test-make-view-mount-mary-mahim-1850"
PACK = ROOT / "outputs" / "views" / VIEW_ID
COMPARED = (
    "_camera_space_manifest.json", "_view_research_audit.json", "_geometry_control.png",
    "_natural_surface_control.png", "_dated_construction_control.png", "_combined_control.png",
    "_natural_surface_legend.json",
)


def make_view(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], cwd=ROOT, capture_output=True, text=True)


def digests() -> dict[str, str]:
    return {suffix: hashlib.sha256((PACK / f"{VIEW_ID}{suffix}").read_bytes()).hexdigest() for suffix in COMPARED}


class MakeViewTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        args = ("--at", "Mount Mary church", "--toward", "Mahim Fort", "--year", "1850", "--id", VIEW_ID)
        first = make_view(*args)
        assert first.returncode == 0, first.stderr[-2000:]
        cls.first = digests()
        second = make_view(*args)
        assert second.returncode == 0, second.stderr[-2000:]
        cls.second = digests()
        cls.paste = (PACK / "PASTE_INTO_CHATGPT.md").read_text()
        cls.manifest = json.loads((PACK / f"{VIEW_ID}_camera_space_manifest.json").read_text())
        cls.record = json.loads((PACK / f"{VIEW_ID}_render_record.json").read_text())

    def test_rerun_is_identical(self) -> None:
        self.assertEqual(self.first, self.second)

    def test_pack_contents(self) -> None:
        for name in ("geometry_control.png", "natural_surface_control.png", "dated_construction_control.png"):
            self.assertIn(f"{VIEW_ID}_{name}", self.paste)
        if not self.record["pre_generation_gate"]["ready_for_generation"]:
            self.assertIn("NOT READY", self.paste)
        for feature in self.manifest["camera_space_targets_left_to_right"] + self.manifest["dated_linear_features"]:
            self.assertIn(feature["name"], self.paste.split("## Evidence")[1])

    def test_default_frame_is_landscape(self) -> None:
        self.assertEqual(self.manifest["viewpoint"]["output_aspect_ratio"], "2:1 panoramic landscape")

    def test_camera_points_at_target(self) -> None:
        targets = {t["name"]: t for t in self.manifest["camera_space_targets_left_to_right"]}
        self.assertIn("Mahim Fort", targets)
        self.assertLess(abs(targets["Mahim Fort"]["offset_from_centre_deg"]), 0.5)

    def test_ambiguous_place_is_refused(self) -> None:
        result = make_view("--at", "Dongri", "--toward", "90", "--year", "1850", "--id", "test-ambiguous", "--dry-run")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("candidates", result.stderr + result.stdout)

    def test_feature_wins_over_same_name_locality(self) -> None:
        result = make_view("--at", "Ghatkopar", "--toward", "90", "--year", "1850", "--id", "test-ghatkopar", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr[-1000:])
        plan = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertEqual(plan["at"]["id"], "settlement:ghatkopar")

    def test_coordinates_and_bearing(self) -> None:
        result = make_view("--at", "19.0469307,72.8225061", "--toward", "102", "--year", "1850",
                           "--id", "test-coords", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr[-1000:])
        plan = json.loads(result.stdout.strip().splitlines()[-1])
        self.assertAlmostEqual(plan["camera"]["latitude"], 19.0469307, places=6)
        self.assertAlmostEqual(plan["camera"]["bearing_true_deg"], 102.0, places=6)


if __name__ == "__main__":
    unittest.main()
