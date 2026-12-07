#!/usr/bin/env python3
"""Rebuild and validate the active pipeline without any legacy directories."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PYTHON = Path(sys.executable)
REPORT = ROOT / "migration" / "clean_room_report.json"
BANNED_DIRECTORIES = (
    "Bombay_1640_handoff",
    "Bombay_1640_stage2_bandra_mahim",
    "research",
)
COPY_PATHS = (
    "contributions/initial-bombay-1640-pilot",
    "data/base/terrain",
    "tests/fixtures",
    "schemas/core.sql",
    "schemas/contribution.schema.json",
    "schemas/VOCABULARIES.md",
    "migration/feature_identity_map.csv",
    "scripts/build_canonical_model.py",
    "scripts/validate_canonical_migration.py",
    "scripts/validate_scene_migration.py",
    "scripts/validate_contribution.py",
    "scripts/42_camera_space_guardrails.py",
    "scripts/44_geometry_locked_compositor.py",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_item(relative: str, destination_root: Path) -> None:
    source = ROOT / relative
    destination = destination_root / relative
    if source.is_dir():
        shutil.copytree(source, destination)
    else:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, destination)


def run(command: list[str], cwd: Path) -> dict:
    result = subprocess.run(command, cwd=cwd, text=True, capture_output=True)
    def portable(text: str) -> str:
        return (
            text.replace(str(cwd), "<clean-room>")
            .replace(str(ROOT), "<project-root>")
            .replace(str(PYTHON), ".venv/bin/python")
        )

    displayed_command = [
        ".venv/bin/python" if argument == str(PYTHON) else portable(argument)
        for argument in command
    ]
    return {
        "command": displayed_command,
        "returncode": result.returncode,
        "stdout_tail": portable(result.stdout[-4000:]),
        "stderr_tail": portable(result.stderr[-4000:]),
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--keep", action="store_true", help="preserve the temporary clean-room directory")
    args = parser.parse_args()
    if not PYTHON.exists():
        raise FileNotFoundError(PYTHON)

    temporary = Path(tempfile.mkdtemp(prefix="bombay-history-clean-room-"))
    for relative in COPY_PATHS:
        copy_item(relative, temporary)

    banned_present = [name for name in BANNED_DIRECTORIES if (temporary / name).exists()]
    commands = [
        [str(PYTHON), "scripts/validate_contribution.py", "contributions/initial-bombay-1640-pilot"],
        [str(PYTHON), "scripts/build_canonical_model.py"],
        [str(PYTHON), "scripts/validate_canonical_migration.py"],
        [str(PYTHON), "scripts/42_camera_space_guardrails.py", "--all"],
        [
            str(PYTHON), "scripts/44_geometry_locked_compositor.py",
            "--manifest", "outputs/scenes/1640/vp01/vp01_camera_space_manifest.json",
            "--render", "outputs/scenes/1640/vp01/vp01_geometry_control.png",
            "--output", "outputs/scenes/1640/vp01/vp01_geometry_lock_smoke.png",
        ],
        [str(PYTHON), "scripts/validate_scene_migration.py"],
    ]
    results = []
    for command in commands:
        result = run(command, temporary)
        results.append(result)
        if result["returncode"] != 0:
            break

    expected_outputs = [
        temporary / "data/build/historical_model.gpkg",
        temporary / "data/build/snapshots/bombay_1640.gpkg",
        temporary / "outputs/scenes/1640/vp01/vp01_camera_space_manifest.json",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_control.png",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_control_annotated.png",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_masks/sky.png",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_masks/dry_land.png",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_lock_smoke.png",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_lock_smoke-skyline-qa.png",
        temporary / "outputs/scenes/1640/vp01/vp01_geometry_lock_smoke-geometry-lock-report.json",
        temporary / "outputs/scenes/1640/vp02/vp02_camera_space_manifest.json",
        temporary / "outputs/scenes/1640/vp02/vp02_geometry_control.png",
        temporary / "outputs/scenes/1640/vp02/vp02_geometry_control_annotated.png",
        temporary / "outputs/scenes/1640/vp02/vp02_geometry_masks/sky.png",
        temporary / "outputs/scenes/1640/vp02/vp02_geometry_masks/dry_land.png",
        temporary / "outputs/scenes/1640/vp03/vp03_camera_space_manifest.json",
        temporary / "outputs/scenes/1640/vp03/vp03_geometry_control.png",
        temporary / "outputs/scenes/1640/vp03/vp03_geometry_control_annotated.png",
        temporary / "outputs/scenes/1640/vp03/vp03_geometry_masks/sky.png",
        temporary / "outputs/scenes/1640/vp03/vp03_geometry_masks/dry_land.png",
        temporary / "migration/canonical_migration_report.json",
        temporary / "migration/scene_migration_report.json",
    ]
    missing_outputs = [str(path.relative_to(temporary)) for path in expected_outputs if not path.exists()]
    passed = not banned_present and not missing_outputs and len(results) == len(commands) and all(
        result["returncode"] == 0 for result in results
    )
    output_hashes = {
        str(path.relative_to(temporary)): sha256(path)
        for path in expected_outputs if path.exists()
    }
    report = {
        "test_date": date.today().isoformat(),
        "status": "passed" if passed else "failed",
        "clean_room_path": str(temporary) if args.keep else "deleted after test",
        "legacy_directories_deliberately_absent": list(BANNED_DIRECTORIES),
        "unexpected_legacy_directories": banned_present,
        "copied_declared_inputs": list(COPY_PATHS),
        "commands": results,
        "missing_outputs": missing_outputs,
        "output_sha256": output_hashes,
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "status": report["status"],
        "unexpected_legacy_directories": banned_present,
        "missing_outputs": missing_outputs,
        "commands_passed": sum(item["returncode"] == 0 for item in results),
        "commands_expected": len(commands),
        "clean_room_path": str(temporary) if args.keep else "deleted after test",
    }, indent=2))
    if not args.keep:
        shutil.rmtree(temporary)
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
