"""Plan step 1: evidence class and confidence reach the snapshot and the scene manifest.

Needs the built 1850 snapshot (data/build/snapshots/bombay_1850.gpkg).
Expected values were written from the reviewed packages before the code change:
- every render feature carries its selected state's evidence class;
- bridged village envelopes are `plausible`;
- dated surface overrides keep their state's class (the 1816 coastline is
  `documented`, the Bandra c.1850 core `strongly_inferred`), not a blanket
  `plausible`;
- the Mount Mary to Mahim 1850 manifest gives every feature an evidence class
  and its gate reports the new check as passing.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
import unittest

import geopandas as gpd


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"
SNAPSHOT_1640 = ROOT / "data" / "build" / "snapshots" / "bombay_1640.gpkg"
EVIDENCE_CLASSES = {"documented", "strongly_inferred", "plausible", "speculative", "lead"}
CONFIDENCE = {"high", "medium", "low"}
RUN_ROOT = ROOT / "outputs" / "test-runs" / "manifest-evidence"
VIEW_ID = "test-mount-mary-mahim-1850"


def read_layer(layer: str) -> gpd.GeoDataFrame:
    return gpd.read_file(SNAPSHOT_1850, layer=layer, engine="pyogrio")


class SnapshotEvidenceTests(unittest.TestCase):
    def test_render_layers_carry_state_evidence(self) -> None:
        for layer in ("render_landmarks", "render_settlements", "render_linear_features"):
            frame = read_layer(layer)
            with self.subTest(layer=layer):
                for column in ("evidence_class", "confidence", "state_id", "contribution_id"):
                    self.assertIn(column, frame.columns)
                self.assertTrue(set(frame.evidence_class).issubset(EVIDENCE_CLASSES), set(frame.evidence_class))
                self.assertTrue(set(frame.confidence).issubset(CONFIDENCE), set(frame.confidence))

    def test_bridged_envelopes_are_plausible(self) -> None:
        settlements = read_layer("render_settlements")
        envelopes = settlements[settlements.contribution_id == "bridged-settlement-envelopes"]
        self.assertEqual(len(envelopes), 15)
        self.assertEqual(set(envelopes.evidence_class), {"plausible"})

    def test_surface_overrides_keep_state_evidence_class(self) -> None:
        surface = read_layer("surface_1640")
        overrides = surface[surface.surface_id.astype(str).str.startswith("OVERRIDE")]
        by_shore = overrides.groupby("shore_type").evidence_class.agg(set).to_dict()
        self.assertEqual(by_shore["mapped_shore"], {"documented"})
        self.assertEqual(by_shore["uncertain_historical_land_margin"], {"strongly_inferred"})

    def test_selected_activity_state_inherits_only_missing_render_form(self) -> None:
        settlements = gpd.read_file(SNAPSHOT_1640, layer="render_settlements", engine="pyogrio")
        row = settlements[
            settlements.feature_id == "settlement-zone:santa-ana-bandra-landing"
        ].iloc[0]
        self.assertEqual(row.state_id, "BANDRA-ST004")
        self.assertEqual(row.evidence_class, "documented")
        self.assertEqual(row.confidence, "high")
        self.assertEqual(row.typical_height_m, 4.2)
        self.assertEqual(row.maximum_height_m, 6.5)
        donors = json.loads(row.render_attribute_sources)
        self.assertEqual(donors[0]["state_id"], "state:stage2_settlements:BM_ST01")
        self.assertEqual(donors[0]["evidence_class"], "plausible")


class ManifestEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Camera of the calibrated Mount Mary to Mahim example (examples/mount-mary-mahim-1850).
        subprocess.run(
            [
                sys.executable, str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
                "--latitude", "19.0469307", "--longitude", "72.8225061",
                "--bearing", "102", "--fov", "62", "--year", "1850",
                "--snapshot", str(SNAPSHOT_1850),
                "--output-root", str(RUN_ROOT.relative_to(ROOT)),
                "--id", VIEW_ID, "--name", "Test Mount Mary to Mahim 1850",
            ],
            check=True, cwd=ROOT, capture_output=True,
        )
        manifest = next((RUN_ROOT / VIEW_ID).glob("*camera_space_manifest.json"))
        cls.manifest = json.loads(manifest.read_text())

    def test_every_feature_has_evidence(self) -> None:
        features = (
            self.manifest["camera_space_targets_left_to_right"]
            + self.manifest["dated_linear_features"]
        )
        self.assertTrue(features)
        for feature in features:
            with self.subTest(feature=feature.get("name")):
                self.assertIn(feature["evidence_class"], EVIDENCE_CLASSES)
                self.assertIn(feature["confidence"], CONFIDENCE)
                self.assertIn("evidence_ids", feature)
                self.assertIn("state_id", feature)

    def test_gate_reports_evidence_check(self) -> None:
        checks = {c["check"]: c["result"] for c in self.manifest["pre_generation_gate"]["checks"]}
        self.assertEqual(checks.get("every in-frame feature carries an evidence class"), "pass")


if __name__ == "__main__":
    unittest.main()
