"""F1: settlement envelopes keep presence evidence and stay inside their window.

Checks the generated package contributions/settlement-forms-1640 against the
canonical model: every envelope state copies its presence state's evidence
class and confidence, lies within 1600-1700 and within the presence state's
years, labels its form plausible, and 'covered' places are not drawn.
"""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "contributions" / "settlement-forms-1640"
MODEL = ROOT / "data" / "build" / "historical_model.gpkg"


class SettlementEnvelopeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.states = list(csv.DictReader((PACKAGE / "states.csv").open()))
        cls.classes = {r["feature_id"]: r["render_class"] for r in csv.DictReader((PACKAGE / "render_classes.csv").open())}
        cls.db = sqlite3.connect(MODEL)

    def test_presence_evidence_is_kept(self) -> None:
        for state in self.states:
            presence_id = json.loads(state["attributes_json"])["presence_basis"].split(":")[0]
            evidence, confidence, vf, vt = self.db.execute(
                "SELECT evidence_class, confidence, valid_from, valid_to FROM feature_state WHERE state_id = ?",
                (presence_id,)).fetchone()
            with self.subTest(state=state["state_id"]):
                self.assertEqual(state["evidence_class"], evidence)
                self.assertEqual(state["confidence"], confidence)
                self.assertGreaterEqual(int(state["valid_from"]), max(1600, vf or 1600))
                self.assertLessEqual(int(state["valid_to"]), min(1700, vt or 1700))
                self.assertTrue(json.loads(state["attributes_json"])["form_evidence"].startswith("plausible"))

    def test_covered_places_are_not_drawn(self) -> None:
        drawn = {s["feature_id"] for s in self.states}
        covered = {f for f, c in self.classes.items() if c == "covered"}
        self.assertTrue(covered)
        self.assertFalse(drawn & covered)


if __name__ == "__main__":
    unittest.main()
