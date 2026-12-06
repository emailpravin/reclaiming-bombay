#!/usr/bin/env python3
"""Prepare the large v0.1 reconstruction inputs as separate release assets."""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

ASSETS = [
    {
        "source": "data/base/terrain/fabdem_raw_regional.tif",
        "asset": "fabdem_raw_regional.tif",
        "install": "data/base/terrain/fabdem_raw_regional.tif",
        "licence": "CC BY-NC-SA 4.0",
        "notes": "Regional FABDEM v1-2 reference; non-commercial terrain input.",
    },
    {
        "source": "data/base/terrain/terrain_1640_best_estimate.tif",
        "asset": "terrain_1640_best_estimate.tif",
        "install": "data/base/terrain/terrain_1640_best_estimate.tif",
        "licence": "CC BY-NC-SA 4.0; project modifications documented",
        "notes": "Best-estimate terrain used by visibility calculations.",
    },
    {
        "source": "contributions/initial-bombay-1640-pilot/data/stage1_model.gpkg",
        "asset": "stage1_model.gpkg",
        "install": "contributions/initial-bombay-1640-pilot/data/stage1_model.gpkg",
        "licence": "mixed by layer; see NOTICE.md and source register",
        "notes": "Migration fixture containing environmental and historical vector layers; OSM-derived layers retain ODbL terms.",
    },
    {
        "source": "contributions/initial-bombay-1640-pilot/data/detailed_pilot.gpkg",
        "asset": "detailed_pilot.gpkg",
        "install": "contributions/initial-bombay-1640-pilot/data/detailed_pilot.gpkg",
        "licence": "mixed by layer; see NOTICE.md and source register",
        "notes": "Detailed Bandra-Mahim landmark and settlement pilot.",
    },
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    destination = args.destination.expanduser().resolve()
    if destination.exists():
        raise SystemExit(f"Destination already exists: {destination}")
    destination.mkdir(parents=True)

    records = []
    for definition in ASSETS:
        source = ROOT / definition["source"]
        target = destination / definition["asset"]
        shutil.copy2(source, target)
        records.append({
            **definition,
            "size_bytes": target.stat().st_size,
            "sha256": sha256(target),
        })

    manifest = {
        "release": "bombay-1640-data-v0.1",
        "prepared": date.today().isoformat(),
        "purpose": "non-commercial historical reconstruction and reproducible benchmark",
        "assets": records,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    shutil.copy2(ROOT / "NOTICE.md", destination / "NOTICE.md")
    print(destination)


if __name__ == "__main__":
    main()
