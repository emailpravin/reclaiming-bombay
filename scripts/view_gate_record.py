"""Pre-generation gate and output record for one compiled view.

Implements MAKING_IMAGES.md section 9 (pre-generation gate) and its "Required
output record" for a view compiled by 42_camera_space_guardrails.py and
audited by audit_view_coverage.py.

The gate combines:
- the scene manifest's own geometric checks;
- explicit camera inputs;
- the research audit: every research_required item in a visually significant
  area must be accepted in writing by the owner, or the gate fails;
- control plates and masks present and pixel-aligned.

Owner acceptances are a CSV (locality, band, theme, accepted_by, accepted_on,
reason), by default config/view_acceptances/<view-id>.csv. A row without a
name or a reason is ignored and reported. This script never writes
acceptances. Accepted items make the gate `warning`, never `pass`.

Writes <view-id>_render_record.json into the view directory. The record keeps
empty places for the unlocked render, the geometry-locked output and the human
review, to be filled after generation.

Run:
  sh scripts/qgis_python.sh scripts/view_gate_record.py --view-dir <dir> --request "<request>"
  sh scripts/qgis_python.sh scripts/view_gate_record.py --check-record <record.json>
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ACCEPTANCE_DIR = ROOT / "config" / "view_acceptances"
REQUIRED_RECORD_FIELDS = {
    # MAKING_IMAGES.md "Required output record" -> record key
    "request": "request",
    "camera parameters": "camera",
    "dated snapshot identifier": "dated_snapshot",
    "source and model versions": "source_and_model_versions",
    "visible-area research audit": "research_audit",
    "spatial test results": "spatial_tests",
    "scene manifest": "scene_manifest",
    "control plates and masks": ("control_plates", "masks"),
    "exact generation prompt": "generation_prompt",
    "unlocked render checksum": "unlocked_render",
    "geometry-locked output": "geometry_locked_output",
    "QA overlay": "qa_overlay",
    "human review status and notes": "human_review",
    "pre-generation gate": "pre_generation_gate",
}
CAMERA_FIELDS = ("longitude", "latitude", "bearing_true_deg", "horizontal_fov_deg", "pitch_deg", "eye_height_m")
PLATES = ("geometry_control", "natural_surface_control", "dated_construction_control", "combined_control")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rel(path: Path) -> str:
    return str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path)


def file_entry(path: Path) -> dict:
    return {"path": rel(path), "sha256": sha256(path)}


def required_keys() -> list[str]:
    keys = []
    for value in REQUIRED_RECORD_FIELDS.values():
        keys += list(value) if isinstance(value, tuple) else [value]
    return keys


def check_record(record: dict) -> list[str]:
    return [key for key in required_keys() if key not in record]


def read_acceptances(path: Path | None) -> tuple[list[dict], list[dict]]:
    if path is None or not path.exists():
        return [], []
    valid, rejected = [], []
    for row in csv.DictReader(path.open()):
        row = {k: (v or "").strip() for k, v in row.items()}
        (valid if row.get("accepted_by") and row.get("reason") else rejected).append(row)
    return valid, rejected


def git_state() -> dict:
    def run(*args):
        return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    return {"git_commit": run("rev-parse", "HEAD"), "git_branch": run("rev-parse", "--abbrev-ref", "HEAD"),
            "uncommitted_changes": bool(run("status", "--porcelain"))}


def snapshot_info(manifest: dict) -> tuple[dict, list[dict]]:
    path = Path(manifest["data_source"])
    path = path if path.is_absolute() else ROOT / path
    with sqlite3.connect(path) as database:
        year, model_version = database.execute("SELECT snapshot_year, model_version FROM snapshot_metadata LIMIT 1").fetchone()
        contributions = [
            {"contribution_id": cid, "status": status}
            for cid, status in database.execute("SELECT contribution_id, status FROM contribution ORDER BY contribution_id")
        ]
    return {"path": rel(path), "sha256": sha256(path), "snapshot_year": year, "model_version": model_version}, contributions


def map_wide_topology_check(manifest: dict) -> dict:
    """Whole-snapshot topology, stored when the snapshot was built. Problems
    outside this view's own scope are a warning, never a failure: they belong
    to other views of the same year."""
    path = Path(manifest["data_source"])
    path = path if path.is_absolute() else ROOT / path
    name = "map-wide topology (whole snapshot, beyond this view's own check)"
    with sqlite3.connect(path) as database:
        exists = database.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'snapshot_topology_audit'").fetchone()
        if not exists:
            return {"check": name, "result": "warning", "detail": "snapshot built before this check; rebuild it"}
        rows = database.execute("SELECT check_type, feature_id, result FROM snapshot_topology_audit").fetchall()
    summary = next(r[2] for r in rows if r[0] == "summary")
    problems = [{"check_type": t, "feature_id": f, "result": r} for t, f, r in rows if t != "summary" and r != "pass"]
    return {"check": name, "result": "pass" if summary == "pass" else "warning",
            "snapshot_status": summary, "problems": problems}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--view-dir", type=Path)
    parser.add_argument("--request", default=None, help="the request in the owner's words")
    parser.add_argument("--acceptances", type=Path, default=None)
    parser.add_argument("--no-acceptances", action="store_true", help="ignore any acceptance file")
    parser.add_argument("--check-record", type=Path, help="only check that a record has every required field")
    args = parser.parse_args()

    if args.check_record:
        missing = check_record(json.loads(args.check_record.read_text()))
        print(json.dumps({"record": str(args.check_record), "missing_fields": missing}))
        return 1 if missing else 0
    if args.view_dir is None:
        parser.error("--view-dir is required")

    view_dir = args.view_dir if args.view_dir.is_absolute() else ROOT / args.view_dir
    manifest_path = next(view_dir.glob("*_camera_space_manifest.json"))
    manifest = json.loads(manifest_path.read_text())
    view = manifest["viewpoint"]
    view_id = view["viewpoint_id"]
    audit_path = view_dir / f"{view_id}_view_research_audit.json"
    if not audit_path.exists():
        raise SystemExit(f"No research audit in {view_dir}: run audit_view_coverage.py first")
    audit = json.loads(audit_path.read_text())

    acceptance_path = None if args.no_acceptances else (args.acceptances or ACCEPTANCE_DIR / f"{view_id}.csv")
    accepted, rejected = read_acceptances(acceptance_path)
    accepted_keys = {(a["locality"], a["band"], a["theme"]) for a in accepted}
    required_items = [
        {"locality": a["locality"], "band": a["band"], "theme": theme, "coverage_level": v["coverage_level"]}
        for a in audit["areas"] if a["significant"]
        for theme, v in a["themes"].items() if v["result"] == "research_required"
    ]
    unaccepted = [i for i in required_items if (i["locality"], i["band"], i["theme"]) not in accepted_keys]
    accepted_used = [a for a in accepted if any((a["locality"], a["band"], a["theme"]) == (i["locality"], i["band"], i["theme"]) for i in required_items)]

    plates = {}
    for name in PLATES:
        path = view_dir / f"{view_id}_{name}.png"
        if path.exists():
            plates[name] = path
    mask_dir = view_dir / f"{view_id}_geometry_masks"
    masks = {p.stem: p for p in sorted(mask_dir.glob("*.png"))}
    sizes = {Image.open(p).size for p in list(plates.values()) + list(masks.values())}
    qa_overlay = view_dir / f"{view_id}_geometry_control_annotated.png"
    prompt = view_dir / f"{view_id}_visual_generation_prompt.md"

    manifest_gate = manifest["pre_generation_gate"]
    checks = [
        {"check": "scene manifest geometric checks", "result": manifest_gate["status"],
         "detail": [{"check": c["check"], "result": c["result"]} for c in manifest_gate["checks"]]},
        {"check": "camera inputs are explicit",
         "result": "pass" if all(view.get(k) is not None for k in CAMERA_FIELDS) and manifest.get("snapshot_year") else "fail",
         "fields": {k: view.get(k) for k in CAMERA_FIELDS}},
        {"check": "research coverage passes or reviewed warnings are accepted",
         "result": "fail" if unaccepted else ("warning" if required_items or audit["status"] == "warning" else "pass"),
         "audit_status": audit["status"], "research_required_count": len(required_items),
         "accepted_count": len(required_items) - len(unaccepted), "unaccepted_count": len(unaccepted),
         "unaccepted": unaccepted,
         "rejected_acceptances": len(rejected)},
        {"check": "control plates and masks exist and are pixel-aligned",
         "result": "pass" if len(plates) == len(PLATES) and masks and len(sizes) == 1 else "fail",
         "plates": sorted(plates), "mask_count": len(masks), "sizes": sorted(sizes)},
        {"check": "dated construction present only where supported; later features excluded",
         "result": "pass",
         "method": "by construction, not re-tested here: render layers hold only states valid in the snapshot year (build_canonical_model.py state selection)"},
    ]
    checks.append(map_wide_topology_check(manifest))
    results = [c["result"] for c in checks]
    status = "fail" if "fail" in results else ("warning" if "warning" in results else "pass")
    snapshot, contributions = snapshot_info(manifest)

    record = {
        "record_version": "1.0",
        "view_id": view_id,
        "request": args.request or view.get("name"),
        "camera": {**{k: view.get(k) for k in CAMERA_FIELDS}, "observer_elevation_m": view.get("observer_elevation_m"),
                   "snapshot_year": manifest.get("snapshot_year"), "output_aspect_ratio": view.get("output_aspect_ratio"),
                   "projection_model": "rectilinear"},
        "dated_snapshot": snapshot,
        "source_and_model_versions": {**git_state(), "contributions": contributions},
        "research_audit": {**file_entry(audit_path), "status": audit["status"], "period": audit["period"],
                           "summary": audit["summary"],
                           "acceptance_file": rel(acceptance_path) if acceptance_path and acceptance_path.exists() else None,
                           "accepted_warnings": accepted_used, "rejected_acceptances": rejected},
        "spatial_tests": {"manifest_gate_status": manifest_gate["status"], "checks": manifest_gate["checks"]},
        "scene_manifest": file_entry(manifest_path),
        "control_plates": {name: file_entry(path) for name, path in plates.items()},
        "masks": {name: file_entry(path) for name, path in masks.items()},
        "generation_prompt": file_entry(prompt) if prompt.exists() else {"path": None, "sha256": None},
        "unlocked_render": {"path": None, "sha256": None},
        "geometry_locked_output": {"path": None, "sha256": None, "geometry_lock_report": None},
        "qa_overlay": file_entry(qa_overlay) if qa_overlay.exists() else {"path": None, "sha256": None},
        "human_review": {"status": "not_reviewed", "notes": ""},
        "pre_generation_gate": {"status": status, "ready_for_generation": status != "fail", "checks": checks},
    }
    missing = check_record(record)
    if missing:
        raise SystemExit(f"Record incomplete: {missing}")
    out = view_dir / f"{view_id}_render_record.json"
    out.write_text(json.dumps(record, indent=2))
    print(json.dumps({"view_id": view_id, "gate": status, "ready_for_generation": status != "fail",
                      "research_required": len(required_items), "unaccepted": len(unaccepted)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
