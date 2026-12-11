#!/usr/bin/env python3
"""Regression checks for the canonical-model migration."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CONTRIBUTION = ROOT / "contributions" / "initial-bombay-1640-pilot"
STAGE1 = CONTRIBUTION / "data" / "stage1_model.gpkg"
STAGE2 = CONTRIBUTION / "data" / "detailed_pilot.gpkg"
MODEL = ROOT / "data" / "build" / "historical_model.gpkg"
SNAPSHOT = ROOT / "data" / "build" / "snapshots" / "bombay_1640.gpkg"
IDENTITY_MAP = ROOT / "migration" / "feature_identity_map.csv"
REPORT = ROOT / "migration" / "canonical_migration_report.json"

ENVIRONMENT_LAYERS = [
    "surface_1640", "landcover_1640", "hydrology_1640",
    "hydrology_1640_areas", "modern_disturbance", "terrain_corrections",
    "terrain_validation_points", "historical_areas_1640",
    "selectable_area", "dem_footprint",
]

GEOMETRY_IMPORTS = [
    (STAGE1, "landmark_model_1640", "landmark_id", "stage1_landmarks", "feature_point_geometry"),
    (STAGE1, "settlement_model_1640", "settlement_id", "stage1_settlements", "feature_point_geometry"),
    (STAGE2, "landmarks_stage2", "landmark_id", "stage2_landmarks", "feature_point_geometry"),
    (STAGE2, "settlement_zones_stage2", "settlement_id", "stage2_settlements", "feature_polygon_geometry"),
    (STAGE2, "routes_stage2", "route_id", "stage2_routes", "feature_line_geometry"),
    (STAGE2, "surface_exceptions_stage2", "exception_id", "stage2_surface_exceptions", "feature_polygon_geometry"),
]


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_layer(path: Path, layer: str) -> gpd.GeoDataFrame:
    return gpd.read_file(path, layer=layer, engine="pyogrio")


def normalized_value(value: Any) -> Any:
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float):
        return round(value, 8)
    return value


def row_signatures(frame: gpd.GeoDataFrame) -> Counter[str]:
    signatures: Counter[str] = Counter()
    attribute_columns = [column for column in frame.columns if column not in {"geometry", "fid"}]
    for _, row in frame.iterrows():
        payload = {column: normalized_value(row[column]) for column in attribute_columns}
        payload["geometry_wkb"] = row.geometry.wkb_hex if row.geometry is not None else None
        encoded = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str)
        signatures[hashlib.sha256(encoded.encode("utf-8")).hexdigest()] += 1
    return signatures


OVERRIDE_PREFIXES = {"surface_1640": ("surface_id", "OVERRIDE-"), "landcover_1640": ("cover_id", "COVER-")}


def same_value(a, b):
    """Equal, or equal as numbers: appending override rows can store a numeric column as text."""
    if a == b:
        return True
    try:
        return float(a) == float(b)
    except (TypeError, ValueError):
        return False


def base_matches_outside_overrides(source, copied, id_column, prefix, tolerance_m2=0.01):
    """Dated overrides may cut the 1640 base; every other base row must keep its
    attributes, and its geometry must equal the source minus the overrides."""
    is_override = copied[id_column].astype(str).str.startswith(prefix)
    overrides = copied.loc[is_override]
    base = copied.loc[~is_override].set_index(id_column)
    cut = overrides.geometry.union_all() if len(overrides) else None
    attribute_columns = [c for c in source.columns if c not in {"geometry", "fid", id_column}]
    changed, missing = [], []
    for _, row in source.iterrows():
        key = row[id_column]
        expected = row.geometry.difference(cut) if cut is not None else row.geometry
        if key not in base.index:
            if expected.area > tolerance_m2:
                missing.append(key)
            continue
        got = base.loc[key]
        same_attributes = all(same_value(normalized_value(row[c]), normalized_value(got[c])) for c in attribute_columns)
        same_geometry = got.geometry.symmetric_difference(expected).area <= tolerance_m2
        if not (same_attributes and same_geometry):
            changed.append(key)
    extra = sorted(set(base.index) - set(source[id_column]))
    details = {
        "override_rows": int(is_override.sum()),
        "changed_ids": changed, "missing_ids": missing, "extra_ids": extra,
    }
    return not (changed or missing or extra), details


def check(condition: bool, name: str, details: dict[str, Any], failures: list[str]) -> None:
    details["passed"] = bool(condition)
    if not condition:
        failures.append(name)


def single_part(geometry):
    """A GeoPackage layer holding any multi-part geometry stores every row as
    multi-part; unwrap one-part collections so storage type is not mistaken
    for a changed geometry. Coordinates are still compared exactly."""
    if geometry is not None and geometry.geom_type.startswith("Multi") and len(geometry.geoms) == 1:
        return geometry.geoms[0]
    return geometry


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=MODEL)
    parser.add_argument("--snapshot", type=Path, default=SNAPSHOT)
    parser.add_argument("--report", type=Path, default=REPORT)
    args = parser.parse_args()
    model = args.model if args.model.is_absolute() else ROOT / args.model
    snapshot = args.snapshot if args.snapshot.is_absolute() else ROOT / args.snapshot
    report_path = args.report if args.report.is_absolute() else ROOT / args.report

    failures: list[str] = []
    report: dict[str, Any] = {
        "status": "running",
        "original_file_sha256": {
            str(STAGE1.relative_to(ROOT)): sha256(STAGE1),
            str(STAGE2.relative_to(ROOT)): sha256(STAGE2),
        },
        "checks": {},
    }

    geometry_results: dict[str, Any] = {}
    for source_path, source_layer, id_field, dataset, model_layer in GEOMETRY_IMPORTS:
        source = read_layer(source_path, source_layer).set_index(id_field)
        imported = read_layer(model, model_layer)
        imported = imported[imported.source_dataset == dataset].set_index("external_id")
        missing = sorted(set(source.index) - set(imported.index))
        extra = sorted(set(imported.index) - set(source.index))
        changed = sorted(
            external_id for external_id in set(source.index) & set(imported.index)
            if not single_part(source.loc[external_id].geometry).equals_exact(single_part(imported.loc[external_id].geometry), 0)
        )
        details = {
            "source_count": len(source),
            "imported_count": len(imported),
            "missing_ids": missing,
            "extra_ids": extra,
            "changed_geometry_ids": changed,
        }
        check(not missing and not extra and not changed, f"geometry_import:{dataset}", details, failures)
        geometry_results[dataset] = details
    report["checks"]["geometry_imports"] = geometry_results

    environment_results: dict[str, Any] = {}
    for layer in ENVIRONMENT_LAYERS:
        source = read_layer(STAGE1, layer)
        copied = read_layer(snapshot, layer)
        same_crs = source.crs == copied.crs
        override_key = OVERRIDE_PREFIXES.get(layer)
        has_overrides = override_key is not None and override_key[0] in copied.columns and (
            copied[override_key[0]].astype(str).str.startswith(override_key[1]).any()
        )
        if has_overrides:
            # A dated surface correction valid in 1640 cuts the base; check the
            # rest of the base is the pilot's, row by row.
            ok, details = base_matches_outside_overrides(source, copied, *override_key)
            details.update({"source_count": len(source), "snapshot_count": len(copied), "same_crs": same_crs})
            check(ok and same_crs, f"environment_layer:{layer}", details, failures)
        else:
            same_columns = [column for column in source.columns if column != "fid"] == [
                column for column in copied.columns if column != "fid"
            ]
            same_rows = row_signatures(source) == row_signatures(copied)
            details = {
                "source_count": len(source),
                "snapshot_count": len(copied),
                "same_columns": same_columns,
                "same_rows_and_geometry": same_rows,
                "same_crs": same_crs,
            }
            check(
                len(source) == len(copied) and same_columns and same_rows and same_crs,
                f"environment_layer:{layer}", details, failures,
            )
        environment_results[layer] = details
    report["checks"]["environmental_compatibility"] = environment_results

    with sqlite3.connect(model) as database:
        database.row_factory = sqlite3.Row
        counts = {
            table: database.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
            for table in (
                "source", "feature", "feature_external_id", "feature_state",
                "claim", "claim_source", "model_decision", "geometry_registry",
            )
        }
        foreign_key_errors = [dict(row) for row in database.execute("PRAGMA foreign_key_check")]
        duplicate_external_ids = database.execute(
            """SELECT source_dataset, external_id, COUNT(*) count
               FROM feature_external_id GROUP BY source_dataset, external_id
               HAVING COUNT(*) > 1"""
        ).fetchall()
        # Match the snapshot builder's temporal and priority selection. A
        # feature may have an absent state in one era and a present state in
        # another, so testing every historical absent row produces false
        # failures once multiple dated contributions exist.
        absent_features = {
            row[0] for row in database.execute(
                """
                WITH ranked AS (
                  SELECT feature_id, status, ROW_NUMBER() OVER (
                    PARTITION BY feature_id
                    ORDER BY model_priority DESC, state_id DESC
                  ) AS rank_number
                  FROM feature_state
                  WHERE (valid_from IS NULL OR valid_from <= 1640)
                    AND (valid_to IS NULL OR valid_to >= 1640)
                )
                SELECT feature_id FROM ranked
                WHERE rank_number = 1 AND status LIKE 'absent%'
                """
            )
        }

    expected_external_count = sum(len(read_layer(path, layer)) for path, layer, *_ in GEOMETRY_IMPORTS)
    with (CONTRIBUTION / "claims.csv").open(newline="", encoding="utf-8-sig") as handle:
        expected_pilot_claims = sum(1 for _ in csv.DictReader(handle))
    expected_claim_count = (
        len(read_layer(STAGE1, "landmark_evidence"))
        + len(read_layer(STAGE1, "settlement_evidence"))
        + expected_pilot_claims
    )
    additional_contribution_counts: dict[str, dict[str, int]] = {}
    for manifest_path in sorted((ROOT / "contributions").glob("*/manifest.json")):
        if manifest_path.parent == CONTRIBUTION:
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("status") not in {"reviewed", "accepted"}:
            continue
        feature_path = manifest_path.parent / "features.geojson"
        claims_path = manifest_path.parent / "claims.csv"
        feature_count = len(gpd.read_file(feature_path, engine="pyogrio")) if feature_path.exists() else 0
        if claims_path.exists():
            with claims_path.open(newline="", encoding="utf-8-sig") as handle:
                claim_count = sum(1 for _ in csv.DictReader(handle))
        else:
            claim_count = 0
        expected_external_count += feature_count
        expected_claim_count += claim_count
        additional_contribution_counts[manifest["contribution_id"]] = {
            "features": feature_count,
            "claims": claim_count,
        }
    catalog_details = {
        "counts": counts,
        "expected_external_id_count": expected_external_count,
        "expected_claim_count": expected_claim_count,
        "additional_contributions": additional_contribution_counts,
        "foreign_key_errors": foreign_key_errors,
        "duplicate_external_ids": [tuple(row) for row in duplicate_external_ids],
    }
    check(
        counts["feature_external_id"] == expected_external_count
        and counts["geometry_registry"] == expected_external_count
        and counts["claim"] == expected_claim_count
        and not foreign_key_errors
        and not duplicate_external_ids,
        "canonical_catalog_integrity", catalog_details, failures,
    )
    report["checks"]["canonical_catalog"] = catalog_details

    with IDENTITY_MAP.open(newline="", encoding="utf-8-sig") as handle:
        expected_identity = {
            (row["source_dataset"], row["external_id"]): row["canonical_feature_id"]
            for row in csv.DictReader(handle)
        }
    with sqlite3.connect(model) as database:
        actual_identity = {
            (row[0], row[1]): row[2]
            for row in database.execute(
                "SELECT source_dataset, external_id, feature_id FROM feature_external_id"
            )
        }
    identity_mismatches = {
        f"{dataset}:{external_id}": {
            "expected": feature_id,
            "actual": actual_identity.get((dataset, external_id)),
        }
        for (dataset, external_id), feature_id in expected_identity.items()
        if actual_identity.get((dataset, external_id)) != feature_id
    }
    identity_details = {
        "registered_matches": len(expected_identity),
        "mismatches": identity_mismatches,
    }
    check(not identity_mismatches, "feature_identity_map", identity_details, failures)
    report["checks"]["feature_identity_map"] = identity_details

    snapshot_feature_ids: set[str] = set()
    snapshot_counts: dict[str, int] = {}
    for layer in ("historical_feature_points", "historical_feature_lines", "historical_feature_polygons"):
        frame = read_layer(snapshot, layer)
        snapshot_counts[layer] = len(frame)
        snapshot_feature_ids.update(frame.feature_id)
    present_absent = sorted(absent_features & snapshot_feature_ids)
    snapshot_details = {
        "layer_counts": snapshot_counts,
        "excluded_absent_feature_count": len(absent_features),
        "absent_features_in_snapshot": present_absent,
    }
    check(not present_absent, "snapshot_temporal_filter", snapshot_details, failures)
    report["checks"]["snapshot_temporal_filter"] = snapshot_details

    report["status"] = "passed" if not failures else "failed"
    report["failures"] = failures
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "failures": failures}, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
