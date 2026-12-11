"""Plan step 3: pre-generation gate (MAKING_IMAGES.md section 9) and output record.

Needs the built 1850 snapshot and data/build/research_coverage.gpkg.

Expected behaviour, written before the code:
- with no accepted warnings, a view whose audit has research_required items in
  significant areas fails the gate and is not ready for generation; the
  failing check counts exactly those items;
- when the owner has accepted every such item in writing (name, date, reason),
  the gate is `warning`, never `pass`, and ready for generation; each acceptance
  is copied into the record;
- an acceptance without a name or reason is ignored and reported;
- the record holds every field of MAKING_IMAGES.md "Required output record",
  and its checksums match the files; a record missing a field is rejected.
"""

from __future__ import annotations

import copy
import csv
import hashlib
import json
import subprocess
import sys
import tempfile
from pathlib import Path
import unittest


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"
RUN_ROOT = ROOT / "outputs" / "test-runs" / "view-gate"
VIEW_ID = "test-gate-mount-mary-1850"
VIEW_DIR = RUN_ROOT / VIEW_ID
SCRIPT = ROOT / "scripts" / "view_gate_record.py"
REQUIRED = [
    "request", "camera", "dated_snapshot", "source_and_model_versions",
    "research_audit", "spatial_tests", "scene_manifest", "control_plates",
    "masks", "generation_prompt", "unlocked_render", "geometry_locked_output",
    "qa_overlay", "human_review", "pre_generation_gate",
]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gate(acceptances: Path | None) -> tuple[dict, dict]:
    command = [sys.executable, str(SCRIPT), "--view-dir", str(VIEW_DIR), "--request", "Mount Mary toward Mahim, 1850 (test)"]
    command += ["--acceptances", str(acceptances)] if acceptances else ["--no-acceptances"]
    subprocess.run(command, check=True, cwd=ROOT, capture_output=True)
    record = json.loads(next(VIEW_DIR.glob("*_render_record.json")).read_text())
    return record["pre_generation_gate"], record


class ViewGateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        subprocess.run(
            [
                sys.executable, str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
                "--latitude", "19.0469307", "--longitude", "72.8225061", "--bearing", "102", "--fov", "62",
                "--year", "1850", "--snapshot", str(SNAPSHOT_1850),
                "--output-root", str(RUN_ROOT.relative_to(ROOT)), "--id", VIEW_ID, "--name", VIEW_ID,
            ],
            check=True, cwd=ROOT, capture_output=True,
        )
        subprocess.run([sys.executable, str(ROOT / "scripts" / "audit_view_coverage.py"), "--view-dir", str(VIEW_DIR)],
                       check=True, cwd=ROOT, capture_output=True)
        audit = json.loads(next(VIEW_DIR.glob("*_view_research_audit.json")).read_text())
        cls.required_items = [
            (a["locality"], a["band"], theme)
            for a in audit["areas"] if a["significant"]
            for theme, value in a["themes"].items() if value["result"] == "research_required"
        ]

    def write_acceptances(self, rows: list[dict]) -> Path:
        handle = tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False, newline="")
        writer = csv.DictWriter(handle, fieldnames=["locality", "band", "theme", "accepted_by", "accepted_on", "reason"])
        writer.writeheader()
        writer.writerows(rows)
        handle.close()
        return Path(handle.name)

    def test_unaccepted_research_fails(self) -> None:
        self.assertTrue(self.required_items)
        result, _ = gate(None)
        self.assertEqual(result["status"], "fail")
        self.assertFalse(result["ready_for_generation"])
        check = next(c for c in result["checks"] if c["check"].startswith("research coverage passes"))
        self.assertEqual(check["result"], "fail")
        self.assertEqual(check["unaccepted_count"], len(self.required_items))

    def test_accepted_warnings_allow_generation_but_never_pass(self) -> None:
        rows = [
            {"locality": loc, "band": band, "theme": theme, "accepted_by": "test owner",
             "accepted_on": "2026-12-10", "reason": "generic treatment acceptable for this test"}
            for loc, band, theme in self.required_items
        ]
        result, record = gate(self.write_acceptances(rows))
        self.assertEqual(result["status"], "warning")
        self.assertTrue(result["ready_for_generation"])
        self.assertEqual(len(record["research_audit"]["accepted_warnings"]), len(rows))
        self.assertTrue(all(a["accepted_by"] == "test owner" for a in record["research_audit"]["accepted_warnings"]))

    def test_incomplete_acceptance_is_ignored(self) -> None:
        loc, band, theme = self.required_items[0]
        rows = [{"locality": loc, "band": band, "theme": theme, "accepted_by": "", "accepted_on": "2026-12-10", "reason": ""}]
        result, record = gate(self.write_acceptances(rows))
        self.assertEqual(result["status"], "fail")
        self.assertEqual(len(record["research_audit"]["rejected_acceptances"]), 1)

    def test_record_complete_and_checksums_match(self) -> None:
        _, record = gate(None)
        for field in REQUIRED:
            self.assertIn(field, record)
        self.assertEqual(record["dated_snapshot"]["sha256"], sha256(SNAPSHOT_1850))
        self.assertEqual(record["scene_manifest"]["sha256"], sha256(ROOT / record["scene_manifest"]["path"]))
        for group in ("control_plates", "masks"):
            self.assertTrue(record[group])
            for item in record[group].values():
                self.assertEqual(item["sha256"], sha256(ROOT / item["path"]))
        self.assertIsNone(record["unlocked_render"]["sha256"])
        self.assertEqual(record["human_review"]["status"], "not_reviewed")

    def test_record_missing_field_is_rejected(self) -> None:
        _, record = gate(None)
        broken = copy.deepcopy(record)
        del broken["masks"]
        path = Path(tempfile.NamedTemporaryFile("w", suffix=".json", delete=False).name)
        path.write_text(json.dumps(broken))
        check = subprocess.run([sys.executable, str(SCRIPT), "--check-record", str(path)], cwd=ROOT, capture_output=True)
        self.assertNotEqual(check.returncode, 0)


if __name__ == "__main__":
    unittest.main()
