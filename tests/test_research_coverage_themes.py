"""Research coverage themes (fix 2026-12-10).

The coverage build crashed once a live feature had an ID prefix outside the
theme table (the dated coastlines, `shoreline:`). Expected, written before the
fix: dated coastlines count as coast and water; an unknown prefix is skipped,
never fatal; the build completes on the current model.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_research_coverage", ROOT / "scripts" / "build_research_coverage.py")
coverage = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(coverage)


class CoverageThemeTests(unittest.TestCase):
    def test_dated_coastlines_count_as_coast_and_water(self) -> None:
        self.assertEqual(coverage.theme_of("shoreline:mapped-land-1816"), "coast_water")

    def test_build_completes(self) -> None:
        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "build_research_coverage.py"),
             "--output", "data/build/test_research_coverage.gpkg",
             "--docs", "outputs/test-runs/research-coverage-docs"],
            cwd=ROOT, capture_output=True, text=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-1500:])


if __name__ == "__main__":
    unittest.main()
