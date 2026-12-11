"""Plan step 2: research audit for each view (MAKING_IMAGES.md section 6).

Needs the built 1850 snapshot and data/build/research_coverage.gpkg.

Expected outcomes were written from the coverage data before the audit code
(period 1850-1899):
- Mount Mary to Mahim: Mahim is visually significant in the middle band;
  its settlements, landmarks and coast pass (corroborated) and its land use is
  research_required (no claims). Bandra West, the observer's own locality, is
  in the foreground: settlements pass, land use research_required.
- Malabar Hill across Back Bay: Malabar Hill is in the foreground; its land use
  and transport are research_required (no claims).
Open water (owner decision 2026-12-10): sea, bay and creek count only toward
coast_water; land themes are judged on the land an area shows.
And invariants for every view:
- every theme result equals the rules applied to the locality's coverage level,
  re-read here independently;
- frame shares are consistent (sky + ground = 1; areas sum to ground);
- research_required is never phrased as absence.
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path
import unittest

import geopandas as gpd


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"
COVERAGE = ROOT / "data" / "build" / "research_coverage.gpkg"
RULES = ROOT / "config" / "view_audit_rules.csv"
RUN_ROOT = ROOT / "outputs" / "test-runs" / "view-audit"
LEVELS = ["none", "speculative", "plausible", "single_source", "corroborated"]
VIEWS = {
    "test-audit-mount-mary-1850": ("19.0469307", "72.8225061", "102", "62"),
    "test-audit-malabar-hill-1850": ("18.9535", "72.8040", "100", "60"),
}


def run_view(view_id: str) -> dict:
    lat, lon, bearing, fov = VIEWS[view_id]
    subprocess.run(
        [
            sys.executable, str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
            "--latitude", lat, "--longitude", lon, "--bearing", bearing, "--fov", fov,
            "--year", "1850", "--snapshot", str(SNAPSHOT_1850),
            "--output-root", str(RUN_ROOT.relative_to(ROOT)), "--id", view_id, "--name", view_id,
        ],
        check=True, cwd=ROOT, capture_output=True,
    )
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "audit_view_coverage.py"), "--view-dir", str(RUN_ROOT / view_id)],
        check=True, cwd=ROOT, capture_output=True,
    )
    return json.loads(next((RUN_ROOT / view_id).glob("*view_research_audit.json")).read_text())


def area(audit: dict, locality: str, band: str) -> dict | None:
    return next((a for a in audit["areas"] if a["locality"] == locality and a["band"] == band), None)


class ViewAuditTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.audits = {view_id: run_view(view_id) for view_id in VIEWS}
        coverage = gpd.read_file(COVERAGE, layer="research_coverage", engine="pyogrio")
        cls.levels = {
            (r.locality, r.theme, r.period): r.coverage_level
            for r in coverage.itertuples() if r.period == "p4_1850_1899"
        }
        cls.rules = {r["band"]: r for r in csv.DictReader(RULES.open())}

    def test_mount_mary_mahim_expectations(self) -> None:
        audit = self.audits["test-audit-mount-mary-1850"]
        mahim = area(audit, "Mahim", "middle")
        self.assertIsNotNone(mahim)
        self.assertTrue(mahim["significant"])
        for theme in ("settlements", "landmarks", "coast_water"):
            self.assertEqual(mahim["themes"][theme]["result"], "pass", theme)
        self.assertEqual(mahim["themes"]["land_use"]["result"], "research_required")
        bandra = area(audit, "Bandra West", "foreground")
        self.assertIsNotNone(bandra)
        self.assertEqual(bandra["themes"]["settlements"]["result"], "pass")
        self.assertEqual(bandra["themes"]["land_use"]["result"], "research_required")

    def test_malabar_hill_expectations(self) -> None:
        audit = self.audits["test-audit-malabar-hill-1850"]
        malabar = area(audit, "Malabar Hill", "foreground")
        self.assertIsNotNone(malabar)
        self.assertEqual(malabar["themes"]["land_use"]["result"], "research_required")
        self.assertEqual(malabar["themes"]["transport"]["result"], "research_required")

    def test_results_follow_rules_and_coverage(self) -> None:
        for view_id, audit in self.audits.items():
            self.assertEqual(audit["period"], "p4_1850_1899")
            for item in audit["areas"]:
                rule = self.rules[item["band"]]
                # Land themes appear only for land an area shows; no theme outside
                # the band's rule is added (owner decision 2026-12-10).
                self.assertTrue(set(item["themes"]) <= set(rule["required_themes"].split(";")))
                for theme, result in item["themes"].items():
                    level = self.levels.get((item["locality"], theme, "p4_1850_1899"), "none")
                    rank = LEVELS.index(level)
                    expected = (
                        "pass" if rank >= LEVELS.index(rule["pass_at_least"])
                        else "warning" if rank >= LEVELS.index(rule["warning_at_least"])
                        else "research_required"
                    )
                    with self.subTest(view=view_id, locality=item["locality"], band=item["band"], theme=theme):
                        self.assertEqual(result["coverage_level"], level)
                        self.assertEqual(result["result"], expected)

    def test_frame_shares_are_consistent(self) -> None:
        for audit in self.audits.values():
            frame = audit["frame"]
            self.assertAlmostEqual(frame["sky_share"] + frame["ground_share"], 1.0, places=6)
            areas = sum(a["frame_share"] for a in audit["areas"]) + frame["outside_localities_share"]
            self.assertAlmostEqual(areas, frame["ground_share"], places=6)

    def test_open_water_never_asks_for_land_evidence(self) -> None:
        land_themes = {"settlements", "land_use", "transport", "landmarks"}
        for audit in self.audits.values():
            for item in audit["areas"]:
                with self.subTest(locality=item["locality"], band=item["band"]):
                    self.assertIn("land_share", item)
                    self.assertIn("water_share", item)
                    if not item["land_significant"]:
                        self.assertFalse(set(item["themes"]) & land_themes)

    def test_status_and_wording(self) -> None:
        for audit in self.audits.values():
            significant = [a["result"] for a in audit["areas"] if a["significant"]]
            worst = ("research_required" if "research_required" in significant
                     else "warning" if "warning" in significant else "pass")
            self.assertEqual(audit["status"], worst)
            self.assertIn("does not mean", " ".join(audit["notes"]))


if __name__ == "__main__":
    unittest.main()
