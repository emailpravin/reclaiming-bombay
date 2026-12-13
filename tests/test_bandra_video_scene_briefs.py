from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("bandra_video", ROOT / "scripts/build_bandra_video_scene_briefs.py")
video = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(video)


class BandraVideoSceneBriefTests(unittest.TestCase):
    def test_phase_selection_is_inclusive(self) -> None:
        row = {"phase_start": "1843", "phase_end": "1845"}
        self.assertTrue(video.active(row, 1843))
        self.assertTrue(video.active(row, 1845))
        self.assertFalse(video.active(row, 1846))

    def test_early_scene_does_not_back_project_named_growth_estimates(self) -> None:
        result = video.settlement_instruction(1640, [])
        self.assertEqual(result["named_growth_estimates"], [])
        self.assertEqual(result["density_stage"], "early_discontinuous_villages")

    def test_camera_offset_wraps_across_north(self) -> None:
        self.assertAlmostEqual(video.offset(2.0, 358.0), 4.0)


if __name__ == "__main__":
    unittest.main()
