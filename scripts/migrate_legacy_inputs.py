#!/usr/bin/env python3
"""Copy authoritative archived inputs into declared canonical locations.

This is a one-time, non-destructive migration helper. It never deletes or edits
the frozen source handoff and pilot directories under ``archive/legacy``.
"""

from __future__ import annotations

import hashlib
import json
import shutil
from datetime import date
from pathlib import Path

import geopandas as gpd


ROOT = Path(__file__).resolve().parents[1]
LEGACY_ARCHIVE = ROOT / "archive" / "legacy"
LEGACY_STAGE1 = LEGACY_ARCHIVE / "Bombay_1640_handoff"
LEGACY_STAGE2 = LEGACY_ARCHIVE / "Bombay_1640_stage2_bandra_mahim"
LEGACY_RESEARCH = LEGACY_ARCHIVE / "research"
PACKAGE = ROOT / "contributions" / "initial-bombay-1640-pilot"
PACKAGE_DATA = PACKAGE / "data"
TERRAIN = ROOT / "data" / "base" / "terrain"
FIXTURES = ROOT / "tests" / "fixtures"
CHECKSUM_REPORT = ROOT / "migration" / "declared_input_checksums.json"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def copy_verified(source: Path, destination: Path, records: list[dict]) -> None:
    if not source.exists():
        raise FileNotFoundError(source)
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    source_hash = sha256(source)
    destination_hash = sha256(destination)
    if source_hash != destination_hash:
        raise RuntimeError(f"Checksum mismatch copying {source} to {destination}")
    records.append({
        "source": str(source.relative_to(ROOT)),
        "declared_input": str(destination.relative_to(ROOT)),
        "size_bytes": destination.stat().st_size,
        "sha256": destination_hash,
    })


def main() -> int:
    records: list[dict] = []
    copy_verified(LEGACY_STAGE1 / "bombay_1640.gpkg", PACKAGE_DATA / "stage1_model.gpkg", records)
    copy_verified(LEGACY_STAGE1 / "sources.csv", PACKAGE / "sources.csv", records)
    copy_verified(LEGACY_STAGE2 / "bandra_mahim_stage2.gpkg", PACKAGE_DATA / "detailed_pilot.gpkg", records)
    copy_verified(LEGACY_RESEARCH / "bandra_mahim_1640_claims.csv", PACKAGE / "claims.csv", records)
    copy_verified(LEGACY_RESEARCH / "bandra_mahim_landmark_coordinates.csv", PACKAGE / "coordinates.csv", records)
    copy_verified(LEGACY_RESEARCH / "bandra_mahim_1640_dossier.md", PACKAGE / "research_dossier.md", records)
    copy_verified(LEGACY_STAGE1 / "fabdem_raw_regional.tif", TERRAIN / "fabdem_raw_regional.tif", records)
    copy_verified(LEGACY_STAGE1 / "terrain_1640_best_estimate.tif", TERRAIN / "terrain_1640_best_estimate.tif", records)

    fixture_manifests = FIXTURES / "legacy_scene_manifests"
    for viewpoint in ("vp01", "vp02", "vp03"):
        copy_verified(
            LEGACY_STAGE2 / "camera_space" / viewpoint / f"{viewpoint}_camera_space_manifest.json",
            fixture_manifests / f"{viewpoint}.json",
            records,
        )

    benchmark_output = FIXTURES / "benchmark_viewpoints.gpkg"
    benchmark_output.parent.mkdir(parents=True, exist_ok=True)
    benchmark_output.unlink(missing_ok=True)
    benchmarks = gpd.read_file(LEGACY_STAGE2 / "bandra_mahim_stage2.gpkg", layer="benchmark_viewpoints", engine="pyogrio")
    benchmarks.to_file(benchmark_output, layer="benchmark_viewpoints", driver="GPKG", engine="pyogrio")
    records.append({
        "source": "archive/legacy/Bombay_1640_stage2_bandra_mahim/bandra_mahim_stage2.gpkg:benchmark_viewpoints",
        "declared_input": str(benchmark_output.relative_to(ROOT)),
        "size_bytes": benchmark_output.stat().st_size,
        "sha256": sha256(benchmark_output),
    })

    report = {
        "migration_date": date.today().isoformat(),
        "status": "passed",
        "policy": "Frozen archive originals were read and copied; no source file was modified or deleted.",
        "inputs": records,
    }
    CHECKSUM_REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "passed", "copied_inputs": len(records)}, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
