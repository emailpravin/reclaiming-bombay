#!/usr/bin/env python3
"""Export a clean public repository without legacy history or large data assets."""

from __future__ import annotations

import argparse
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ROOT_FILES = [
    ".gitignore",
    "AGENTS.md",
    "AI_README.md",
    "CONTRIBUTING.md",
    "LICENSE",
    "NOTICE.md",
    "README.md",
    "requirements.txt",
]

DIRECTORIES = [
    ".github",
    "contributions",
    "data/evidence",
    "data/model",
    "data/source",
    "docs",
    "examples",
    "migration",
    "qgis",
    "schemas",
    "scripts",
    "tests",
]

SINGLE_FILES = [
    "data/base/terrain/README.md",
    "data/build/README.md",
]

EXCLUDED_PARTS = {
    ".DS_Store",
    "__pycache__",
    ".pytest_cache",
}

EXCLUDED_RELATIVE_PREFIXES = {
    "contributions/initial-bombay-1640-pilot/data",
}

EXCLUDED_RELATIVE_FILES = {
    "migration/clean_room_report.json",
    "migration/current_inventory.csv",
    "scripts/24_prep_bandra_scene.py",
    "scripts/25_blender_bandra.py",
    "scripts/create_malabar_comparison.py",
}


def excluded(relative: Path) -> bool:
    value = relative.as_posix()
    if value in EXCLUDED_RELATIVE_FILES:
        return True
    if any(part in EXCLUDED_PARTS for part in relative.parts):
        return True
    return any(value == prefix or value.startswith(prefix + "/") for prefix in EXCLUDED_RELATIVE_PREFIXES)


def copy_file(relative: Path, destination: Path) -> None:
    if excluded(relative):
        return
    target = destination / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(ROOT / relative, target)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    destination = args.destination.expanduser().resolve()
    if destination.exists():
        raise SystemExit(f"Destination already exists: {destination}")
    destination.mkdir(parents=True)

    for item in ROOT_FILES + SINGLE_FILES:
        copy_file(Path(item), destination)
    for directory_name in DIRECTORIES:
        directory = ROOT / directory_name
        for source in sorted(directory.rglob("*")):
            if source.is_file():
                copy_file(source.relative_to(ROOT), destination)

    print(destination)


if __name__ == "__main__":
    main()
