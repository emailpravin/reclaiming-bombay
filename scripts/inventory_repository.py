#!/usr/bin/env python3
"""Create a non-destructive inventory for the architecture migration."""

from __future__ import annotations

import argparse
import csv
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
EXCLUDED_PARTS = {".git", ".venv", "__pycache__"}
EXCLUDED_PATHS = {Path("migration/current_inventory.csv")}


def tracked_paths() -> set[str]:
    result = subprocess.run(
        ["git", "ls-files"], cwd=ROOT, check=True, text=True, capture_output=True
    )
    return set(result.stdout.splitlines())


def classify(path: Path) -> tuple[str, str]:
    relative = path.relative_to(ROOT)
    text = relative.as_posix()
    suffix = path.suffix.lower()
    if text.startswith("archive/legacy/"):
        return "legacy_archive", "frozen recovery material; excluded from active builds"
    if text.startswith("contributions/"):
        return "contribution", "portable evidence proposal or template"
    if text.startswith("research/"):
        return "evidence", "deprecated root location; migrate into a contribution package"
    if text.startswith("schemas/"):
        return "schema", "data contract"
    if text.startswith("docs/"):
        return "documentation", "method, architecture, or contributor guidance"
    if text.startswith("scripts/"):
        return "implementation", "build, validation, or migration code"
    if text.startswith("Bombay_1640_handoff/"):
        return "release_fixture", "preserved stage-1 handoff and regression reference"
    if text.startswith("Bombay_1640_stage2_bandra_mahim/"):
        if suffix in {".png", ".jpg", ".jpeg"}:
            return "output", "pilot image or diagnostic"
        if "scene_manifest" in text or "camera_space" in text or "prompt" in text or "brief" in text:
            return "scene_output", "derived scene contract, prompt, or summary"
        return "mixed_pilot", "requires separation into evidence, model, test, or output"
    if text.startswith("data/raw/"):
        return "source_candidate", "external input; licence and provenance review required"
    if text.startswith("data/derived/"):
        return "build_product", "generated or transformed data"
    if text.startswith("data/ecology/") or text.startswith("data/gazetteer/"):
        return "evidence_or_model", "requires record-level evidence/model classification"
    if suffix in {".png", ".jpg", ".jpeg"}:
        return "output", "map, validation image, or presentation asset"
    if suffix == ".qgz":
        return "qgis_project", "inspection and presentation project"
    return "unclassified", "manual review required"


def iter_files() -> list[Path]:
    files: list[Path] = []
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if any(part in EXCLUDED_PARTS for part in relative.parts):
            continue
        if relative in EXCLUDED_PATHS:
            continue
        files.append(path)
    return sorted(files)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path, default=ROOT / "migration" / "current_inventory.csv"
    )
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.parent.mkdir(parents=True, exist_ok=True)
    tracked = tracked_paths()
    rows = []
    for path in iter_files():
        relative = path.relative_to(ROOT).as_posix()
        role, note = classify(path)
        rows.append(
            {
                "path": relative,
                "size_bytes": path.stat().st_size,
                "suffix": path.suffix.lower(),
                "git_tracked": "yes" if relative in tracked else "no",
                "migration_role": role,
                "migration_note": note,
            }
        )
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} records to {output.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
