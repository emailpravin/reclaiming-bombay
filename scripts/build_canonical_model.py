#!/usr/bin/env python3
"""Build the geography-neutral historical catalog and a dated snapshot.

The builder imports the existing Stage-1 handoff and detailed pilot without
modifying either. Every legacy identifier is retained in `feature_external_id`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
import math
import re
import shutil
import sqlite3
from collections import defaultdict
from datetime import date
from pathlib import Path
from typing import Any, Iterable

import geopandas as gpd
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
CONTRIBUTION = ROOT / "contributions" / "initial-bombay-1640-pilot"
STAGE1 = CONTRIBUTION / "data" / "stage1_model.gpkg"
STAGE1_SOURCES = CONTRIBUTION / "sources.csv"
STAGE2 = CONTRIBUTION / "data" / "detailed_pilot.gpkg"
BM_CLAIMS = CONTRIBUTION / "claims.csv"
BENCHMARK_VIEWPOINTS = ROOT / "tests" / "fixtures" / "benchmark_viewpoints.gpkg"
IDENTITY_MAP = ROOT / "migration" / "feature_identity_map.csv"
CORE_SCHEMA = ROOT / "schemas" / "core.sql"
DEFAULT_MODEL = ROOT / "data" / "build" / "historical_model.gpkg"
DEFAULT_SNAPSHOT_DIRECTORY = ROOT / "data" / "build" / "snapshots"
CONTRIBUTION_ID = "initial-bombay-1640-pilot"
MODEL_VERSION = "migration-0.1"
RECORDED_AT = date.today().isoformat()
CRS = "EPSG:32643"
ACCEPTED_CONTRIBUTION_STATUSES = {"reviewed", "accepted"}

BASE_SNAPSHOT_LAYERS = [
    "surface_1640",
    "landcover_1640",
    "hydrology_1640",
    "hydrology_1640_areas",
    "modern_disturbance",
    "terrain_corrections",
    "terrain_validation_points",
    "historical_areas_1640",
    "selectable_area",
    "dem_footprint",
]

EVIDENCE_ALIASES = {
    "scholarly reconstruction": "plausible",
    "documented_and_strongly_inferred": "strongly_inferred",
    "plausible_range_model": "plausible",
    "documented_connection_approximate_geometry": "strongly_inferred",
    "plausible_route": "plausible",
}

CONFIDENCE_ALIASES = {
    "medium_high": "medium",
    "low_medium": "low",
    "unresearched": "unknown",
    "": "unknown",
}


def clean(value: Any) -> Any:
    if value is None:
        return None
    try:
        if pd.isna(value):
            return None
    except (TypeError, ValueError):
        pass
    if hasattr(value, "item"):
        value = value.item()
    return value


def text(value: Any) -> str | None:
    value = clean(value)
    if value is None:
        return None
    value = str(value).strip()
    return value or None


def slug(value: str) -> str:
    normalized = value.lower().replace("'", "").replace("’", "")
    normalized = re.sub(r"[^a-z0-9]+", "-", normalized).strip("-")
    return normalized or "unnamed"


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower().replace("’", "").replace("'", ""))


def normalize_evidence(value: Any) -> str:
    raw = (text(value) or "speculative").lower()
    raw = EVIDENCE_ALIASES.get(raw, raw)
    if raw in {"documented", "strongly_inferred", "plausible", "speculative"}:
        return raw
    if raw.startswith("documented"):
        return "documented"
    if "strong" in raw or "approximate_geometry" in raw:
        return "strongly_inferred"
    if "plausible" in raw or "model" in raw or "reconstruction" in raw:
        return "plausible"
    return "speculative"


def normalize_confidence(value: Any) -> str:
    raw = (text(value) or "").lower()
    raw = CONFIDENCE_ALIASES.get(raw, raw)
    return raw if raw in {"high", "medium", "low", "unknown"} else "unknown"


def year_range(value: Any) -> tuple[int | None, int | None, str | None, str]:
    original = text(value)
    if original is None:
        return None, None, None, "unknown"
    years = [int(item) for item in re.findall(r"(?<!\d)(1[0-9]{3}|20[0-9]{2})(?!\d)", original)]
    if len(years) >= 2:
        return min(years), max(years), original, "range"
    if len(years) == 1:
        precision = "approximate" if any(word in original.lower() for word in ("about", "around", "circa", "c.")) else "year"
        return years[0], years[0], original, precision
    return None, None, original, "unknown"


def attributes_json(row: pd.Series, excluded: Iterable[str] = ()) -> str:
    excluded_set = {"fid", "geom", "geometry", *excluded}
    values = {key: clean(value) for key, value in row.items() if key not in excluded_set}
    return json.dumps(values, ensure_ascii=False, sort_keys=True)


def integer_or_none(value: Any) -> int | None:
    value = clean(value)
    if value in (None, ""):
        return None
    return int(float(value))


def float_or_none(value: Any) -> float | None:
    value = clean(value)
    if value in (None, ""):
        return None
    return float(value)


def truthy(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value or "").strip().lower() in {"1", "true", "yes", "y"}


def accepted_contribution_packages() -> list[tuple[Path, dict[str, Any]]]:
    """Return reviewed packages other than the special migration fixture."""
    packages: list[tuple[Path, dict[str, Any]]] = []
    for manifest_path in sorted((ROOT / "contributions").glob("*/manifest.json")):
        package = manifest_path.parent
        if package == CONTRIBUTION:
            continue
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest.get("status") in ACCEPTED_CONTRIBUTION_STATUSES:
            packages.append((package, manifest))
    return packages


def synthetic_source_id(citation: str) -> str:
    return "LEGACY-" + hashlib.sha1(citation.encode("utf-8")).hexdigest()[:12].upper()


def load_identity_map() -> tuple[dict[tuple[str, str], dict[str, str]], set[str]]:
    rows: dict[tuple[str, str], dict[str, str]] = {}
    detailed: set[str] = set()
    with IDENTITY_MAP.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            key = (row["source_dataset"], row["external_id"])
            rows[key] = row
            if row["source_dataset"].startswith("stage2_"):
                detailed.add(row["canonical_feature_id"])
    return rows, detailed


def default_feature_id(dataset: str, name: str, feature_type: str) -> str:
    if "settlement" in dataset:
        prefix = "settlement" if dataset == "stage1_settlements" else "settlement-zone"
    elif "route" in dataset:
        prefix = "route"
    elif "surface" in dataset:
        prefix = "surface-exception"
    elif "landmark" in dataset:
        prefix = "landmark"
    else:
        prefix = slug(feature_type or "feature")
    return f"{prefix}:{slug(name)}"


def type_from_feature_id(feature_id: str) -> str:
    """Derive a feature type from a canonical ID prefix, e.g. 'settlement-zone:x' -> 'settlement_zone'."""
    return feature_id.split(":", 1)[0].replace("-", "_")


def first_year(value: Any) -> int | None:
    match = re.search(r"\d{4}", str(value or ""))
    return int(match.group()) if match else None


def read_layer(path: Path, layer: str) -> gpd.GeoDataFrame:
    return gpd.read_file(path, layer=layer, engine="pyogrio")


def build_model(output: Path) -> dict[str, Any]:
    identity_map, detailed_canonicals = load_identity_map()
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_output = output.with_name(output.stem + ".tmp.gpkg")
    temp_output.unlink(missing_ok=True)

    sources: dict[str, dict[str, Any]] = {}
    features: dict[str, dict[str, Any]] = {}
    feature_priority: dict[str, int] = {}
    external_ids: list[dict[str, Any]] = []
    names: list[dict[str, Any]] = []
    states: list[dict[str, Any]] = []
    claims: list[dict[str, Any]] = []
    claim_sources: list[tuple[str, str, str]] = []
    decisions: list[dict[str, Any]] = []
    decision_claims: list[tuple[str, str, str]] = []
    geometry_rows: dict[str, list[dict[str, Any]]] = defaultdict(list)
    relations: list[dict[str, Any]] = []
    feature_aliases: dict[str, str] = {}
    evidence_vector_layers: dict[str, gpd.GeoDataFrame] = {}
    contribution_records: dict[str, dict[str, Any]] = {
        CONTRIBUTION_ID: {
            "contribution_id": CONTRIBUTION_ID,
            "title": "Existing Bombay 1640 reconstruction and Bandra pilot research",
            "description": "Initial non-destructive migration fixture",
            "status": "validated",
            "manifest_path": "contributions/initial-bombay-1640-pilot/manifest.json",
        }
    }

    with STAGE1_SOURCES.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            source_id = row["source_id"]
            sources[source_id] = {
                "source_id": source_id,
                "source_type": row["source_type"],
                "author_or_creator": row["author_or_creator"],
                "title": row["title"],
                "publication_date": row["publication_date"],
                "archive_or_publisher": row["archive_or_publisher"],
                "locator": row["URL_or_file"],
                "citation": row["citation"],
                "licence_status": "not yet assessed",
                "redistribution_allowed": 0,
                "limitations": row["limitations"],
                "contribution_id": CONTRIBUTION_ID,
            }

    def source_for_citation(citation: str | None) -> str:
        citation = citation or "Unspecified legacy citation"
        source_id = synthetic_source_id(citation)
        if source_id not in sources:
            sources[source_id] = {
                "source_id": source_id,
                "source_type": "legacy_citation",
                "author_or_creator": None,
                "title": citation,
                "publication_date": None,
                "archive_or_publisher": None,
                "locator": None,
                "citation": citation,
                "licence_status": "metadata only; source not yet normalized",
                "redistribution_allowed": 0,
                "limitations": "Imported verbatim from the pilot claim register; must be reconciled with the source catalogue.",
                "contribution_id": CONTRIBUTION_ID,
            }
        return source_id

    def feature_id_for(dataset: str, external_id: str, name: str, feature_type: str) -> tuple[str, str, str]:
        mapped = identity_map.get((dataset, external_id))
        if mapped:
            return mapped["canonical_feature_id"], mapped["match_basis"], mapped["review_status"]
        return default_feature_id(dataset, name, feature_type), "deterministic migration ID; no cross-dataset match asserted", "generated"

    def add_feature(
        feature_id: str,
        feature_type: str,
        name: str,
        priority: int,
        contribution_id: str = CONTRIBUTION_ID,
    ) -> None:
        if feature_id not in features or priority > feature_priority[feature_id]:
            features[feature_id] = {
                "feature_id": feature_id,
                "feature_type": feature_type,
                "canonical_name": name,
                "contribution_id": contribution_id,
            }
            feature_priority[feature_id] = priority

    def add_spatial_records(
        path: Path,
        layer: str,
        dataset: str,
        external_field: str,
        name_field: str,
        type_field: str,
        geometry_role: str,
        default_valid: tuple[int | None, int | None],
        priority: int,
        state_status_field: str | None,
        evidence_field: str,
        confidence_field: str,
        uncertainty_field: str | None = None,
        state_valid_by_id: dict[str, tuple[int | None, int | None]] | None = None,
        geometry_valid_open: bool = False,
    ) -> None:
        # type_field may be a column name, or None to derive the type from the
        # canonical ID prefix (e.g. settlement / settlement_zone).
        # state_valid_by_id overrides the default state interval per record,
        # e.g. from the date a source attests the record. geometry_valid_open
        # keeps a point usable as a location proxy whenever a dated state
        # makes the feature present; presence itself comes from states only.
        frame = read_layer(path, layer)
        geometry_kind = frame.geometry.geom_type.iloc[0].lower()
        target_kind = "point" if "point" in geometry_kind else "line" if "line" in geometry_kind else "polygon"
        for _, row in frame.iterrows():
            external_id = str(row[external_field])
            name = str(row[name_field])
            feature_type = str(row[type_field]) if type_field else dataset
            feature_id, match_basis, review_status = feature_id_for(dataset, external_id, name, feature_type)
            if not type_field:
                feature_type = type_from_feature_id(feature_id)
            add_feature(feature_id, feature_type, name, priority)
            external_ids.append({
                "feature_id": feature_id,
                "source_dataset": dataset,
                "external_id": external_id,
                "match_basis": match_basis,
                "review_status": review_status,
            })
            names.append({
                "feature_name_id": f"name:{dataset}:{external_id}",
                "feature_id": feature_id,
                "name": name,
                "language": None,
                "name_type": "source_or_model_name",
                "valid_from": None,
                "valid_to": None,
                "source_id": None,
            })
            valid_from = clean(row.get("valid_from")) if "valid_from" in row else None
            valid_to = clean(row.get("valid_to")) if "valid_to" in row else None
            valid_from = int(valid_from) if valid_from not in (None, "") and str(valid_from).replace(".0", "").isdigit() else default_valid[0]
            valid_to = int(valid_to) if valid_to not in (None, "") and str(valid_to).replace(".0", "").isdigit() else default_valid[1]
            if state_valid_by_id is not None and external_id in state_valid_by_id:
                valid_from, valid_to = state_valid_by_id[external_id]
            geometry_valid_from, geometry_valid_to = (None, None) if geometry_valid_open else (valid_from, valid_to)
            evidence = normalize_evidence(row.get(evidence_field))
            confidence = normalize_confidence(row.get(confidence_field))
            status = text(row.get(state_status_field)) if state_status_field else "modelled"
            states.append({
                "state_id": f"state:{dataset}:{external_id}",
                "feature_id": feature_id,
                "valid_from": valid_from,
                "valid_to": valid_to,
                "description": text(row.get("visual_description")) or text(row.get("visual_notes")) or name,
                "status": status,
                "attributes_json": attributes_json(row),
                "evidence_class": evidence,
                "confidence": confidence,
                "model_priority": priority,
                "model_version": MODEL_VERSION,
                "contribution_id": CONTRIBUTION_ID,
            })
            preferred = not (dataset.startswith("stage1_") and feature_id in detailed_canonicals)
            uncertainty = clean(row.get(uncertainty_field)) if uncertainty_field else None
            geometry_id = f"geom:{dataset}:{external_id}"
            geometry_rows[target_kind].append({
                "geometry_id": geometry_id,
                "feature_id": feature_id,
                "source_dataset": dataset,
                "external_id": external_id,
                "geometry_role": geometry_role,
                "valid_from": geometry_valid_from,
                "valid_to": geometry_valid_to,
                "horizontal_uncertainty_m": float(uncertainty) if uncertainty is not None else None,
                "confidence": confidence,
                "preferred_for_model": 1 if preferred else 0,
                "geometry": row.geometry,
            })

    add_spatial_records(
        STAGE1, "landmark_model_1640", "stage1_landmarks", "landmark_id", "name", "landmark_type",
        "site_point", (1600, 1700), 10, "status_in_1640", "evidence_class", "confidence",
    )
    # Stage-1 settlement points come from sources dated 1812 onwards and their
    # 1640 presence is unresearched. A record's state therefore starts at the
    # date its source attests it (the evidence year, else the source's
    # publication year); earlier presence must come from other dated states.
    # The point stays available as a location proxy for any year in which a
    # dated state makes the settlement present.
    settlement_attestation: dict[str, tuple[int | None, int | None]] = {}
    for _, evidence_row in read_layer(STAGE1, "settlement_evidence").iterrows():
        attested = first_year(clean(evidence_row.earliest_record_in_package))
        if attested is None:
            source_ids = [part for part in (text(evidence_row.source_id) or "").split(";") if part]
            attested = next((first_year(sources[sid]["publication_date"]) for sid in source_ids if sid in sources), None)
        settlement_attestation[str(evidence_row.settlement_id)] = (attested, None)
    add_spatial_records(
        STAGE1, "settlement_model_1640", "stage1_settlements", "settlement_id", "name", None,
        "settlement_reference_point", (1600, 1700), 10, "model_status", "evidence_class", "confidence",
        state_valid_by_id=settlement_attestation, geometry_valid_open=True,
    )
    add_spatial_records(
        STAGE2, "landmarks_stage2", "stage2_landmarks", "landmark_id", "name", "landmark_type",
        "site_point", (1600, 1700), 20, "status_in_1640", "evidence_class", "confidence", "coordinate_uncertainty_m",
    )
    add_spatial_records(
        STAGE2, "settlement_zones_stage2", "stage2_settlements", "settlement_id", "name", None,
        "settlement_uncertainty_envelope", (1600, 1700), 20, "boundary_status", "evidence_class", "confidence",
    )
    add_spatial_records(
        STAGE2, "routes_stage2", "stage2_routes", "route_id", "name", "route_type",
        "schematic_route", (1600, 1700), 20, "geometry_status", "evidence_class", "confidence",
    )
    add_spatial_records(
        STAGE2, "surface_exceptions_stage2", "stage2_surface_exceptions", "exception_id", "name", "exception_type",
        "surface_override", (1600, 1700), 20, "exception_type", "evidence_class", "confidence",
    )

    # The upper lookout is a separately renderable component of the fort.
    relations.append({
        "subject_feature_id": "landmark:bandra-upper-lookout-tower",
        "relationship": "part_of",
        "object_feature_id": "landmark:castella-de-aguada",
        "valid_from": 1600,
        "valid_to": 1700,
        "confidence": "high",
        "notes": "Pilot evidence models the lookout as a linked but separately visible component.",
    })

    # Build a name index after all spatial features have been registered.
    name_index: dict[str, set[str]] = defaultdict(set)
    for item in names:
        name_index[normalize_name(item["name"])].add(item["feature_id"])

    def resolve_feature_name(name: str, feature_type: str) -> str:
        candidates = name_index.get(normalize_name(name), set())
        if len(candidates) == 1:
            return next(iter(candidates))
        feature_id = f"{slug(feature_type or 'concept')}:{slug(name)}"
        add_feature(feature_id, feature_type or "concept", name, 5)
        name_index[normalize_name(name)].add(feature_id)
        return feature_id

    # Stage-1 evidence tables become source-backed claims.
    landmark_evidence = read_layer(STAGE1, "landmark_evidence")
    for _, row in landmark_evidence.iterrows():
        feature_id, _, _ = feature_id_for("stage1_landmarks", str(row.landmark_id), str(row["name"]), "landmark")
        claim_id = str(row.evidence_id)
        source_ids = [part for part in (text(row.source_id) or "").split(";") if part]
        claims.append({
            "claim_id": claim_id,
            "feature_id": feature_id,
            "source_id": source_ids[0] if source_ids else None,
            "property_name": "historical_evidence",
            "claimed_value": str(row.claim),
            "source_locator": None,
            "date_text": None,
            "valid_from": None,
            "valid_to": None,
            "temporal_precision": "unknown",
            "evidence_class": normalize_evidence(row.evidence_class),
            "confidence": normalize_confidence(row.confidence),
            "interpretation_notes": text(row.notes),
            "contribution_id": CONTRIBUTION_ID,
        })
        claim_sources.extend((claim_id, sid, "supports") for sid in source_ids if sid in sources)

    settlement_evidence = read_layer(STAGE1, "settlement_evidence")
    for _, row in settlement_evidence.iterrows():
        feature_id, _, _ = feature_id_for("stage1_settlements", str(row.settlement_id), str(row["name"]), "settlement")
        claim_id = str(row.evidence_id)
        source_ids = [part for part in (text(row.source_id) or "").split(";") if part]
        observed_year = clean(row.earliest_record_in_package)
        observed_year = int(observed_year) if observed_year is not None else None
        claims.append({
            "claim_id": claim_id,
            "feature_id": feature_id,
            "source_id": source_ids[0] if source_ids else None,
            "property_name": "recorded_settlement",
            "claimed_value": str(row.what_source_establishes),
            "source_locator": None,
            "date_text": str(observed_year) if observed_year else None,
            "valid_from": observed_year,
            "valid_to": observed_year,
            "temporal_precision": "year" if observed_year else "unknown",
            "evidence_class": normalize_evidence(row.evidence_class),
            "confidence": normalize_confidence(row.confidence),
            "interpretation_notes": text(row.notes),
            "contribution_id": CONTRIBUTION_ID,
        })
        claim_sources.extend((claim_id, sid, "supports") for sid in source_ids if sid in sources)

    with BM_CLAIMS.open(newline="", encoding="utf-8-sig") as handle:
        for row in csv.DictReader(handle):
            feature_id = resolve_feature_name(row["feature_name"], row["feature_type"])
            source_id = source_for_citation(row.get("source"))
            valid_from, valid_to, date_text, temporal_precision = year_range(row.get("year_or_range"))
            claim_id = row["claim_id"]
            claims.append({
                "claim_id": claim_id,
                "feature_id": feature_id,
                "source_id": source_id,
                "property_name": "historical_evidence",
                "claimed_value": row["claim"],
                "source_locator": row.get("source"),
                "date_text": date_text,
                "valid_from": valid_from,
                "valid_to": valid_to,
                "temporal_precision": temporal_precision,
                "evidence_class": normalize_evidence(row["evidence_class"]),
                "confidence": normalize_confidence(row["confidence"]),
                "interpretation_notes": None,
                "contribution_id": CONTRIBUTION_ID,
            })
            claim_sources.append((claim_id, source_id, "supports"))
            if row.get("model_action"):
                decision_id = f"decision:{claim_id}"
                decisions.append({
                    "decision_id": decision_id,
                    "feature_id": feature_id,
                    "decision_type": "legacy_model_action",
                    "decision_text": row["model_action"],
                    "valid_from": valid_from,
                    "valid_to": valid_to,
                    "confidence": normalize_confidence(row["confidence"]),
                    "rationale": "Imported from the Bandra pilot claim register; requires review during canonical migration.",
                    "model_version": MODEL_VERSION,
                    "contribution_id": CONTRIBUTION_ID,
                })
                decision_claims.append((decision_id, claim_id, "supports"))

    # Import reviewed geography-neutral contribution packages. The initial
    # migration fixture remains bespoke above because it preserves legacy IDs;
    # all subsequent research follows the portable package contract.
    for package, manifest in accepted_contribution_packages():
        package_id = manifest["contribution_id"]
        contribution_records[package_id] = {
            "contribution_id": package_id,
            "title": manifest["title"],
            "description": manifest.get("description"),
            "status": manifest["status"],
            "manifest_path": str((package / "manifest.json").relative_to(ROOT)),
        }

        source_path = package / "sources.csv"
        if source_path.exists():
            with source_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    source_id = row["source_id"]
                    if source_id in sources:
                        raise ValueError(f"Duplicate source ID across contributions: {source_id}")
                    sources[source_id] = {
                        "source_id": source_id,
                        "source_type": row["source_type"],
                        "author_or_creator": text(row.get("author_or_creator")),
                        "title": row["title"],
                        "publication_date": text(row.get("publication_date")),
                        "archive_or_publisher": text(row.get("archive_or_publisher")),
                        "locator": text(row.get("locator")),
                        "citation": text(row.get("citation")),
                        "licence_status": text(row.get("licence_status")),
                        "redistribution_allowed": 1 if truthy(row.get("redistribution_allowed")) else 0,
                        "limitations": text(row.get("limitations")),
                        "contribution_id": package_id,
                    }

        # Preserve reviewed spatial evidence that is not a feature catalogue
        # (for example geology, soil or survey polygons) as an attributed
        # evidence layer. Attributes remain intact for downstream scene
        # compilation; the layer does not become a dated historical surface.
        for file_index, file_entry in enumerate(manifest.get("files", [])):
            if file_entry.get("role") != "features" or file_entry.get("path") == "features.geojson":
                continue
            evidence_path = package / file_entry["path"]
            frame = gpd.read_file(evidence_path, engine="pyogrio").to_crs(CRS)
            frame["source_contribution_id"] = package_id
            frame["source_relative_path"] = file_entry["path"]
            layer_name = f"evidence_{slug(package_id)[:40]}_{file_index:02d}"
            evidence_vector_layers[layer_name] = frame

        feature_path = package / "features.geojson"
        if feature_path.exists():
            frame = gpd.read_file(feature_path, engine="pyogrio").to_crs(CRS)
            for _, row in frame.iterrows():
                feature_id = str(row.feature_id)
                feature_type = str(row.feature_type)
                canonical_name = str(row.canonical_name)
                add_feature(feature_id, feature_type, canonical_name, 30, package_id)
                external_id = str(row.external_id)
                external_ids.append({
                    "feature_id": feature_id,
                    "source_dataset": package_id,
                    "external_id": external_id,
                    "match_basis": "reviewed contribution feature identity",
                    "review_status": manifest["status"],
                })
                name_id = f"name:{package_id}:{external_id}"
                if not any(item["feature_name_id"] == name_id for item in names):
                    names.append({
                        "feature_name_id": name_id,
                        "feature_id": feature_id,
                        "name": canonical_name,
                        "language": None,
                        "name_type": "canonical_contribution_name",
                        "valid_from": integer_or_none(row.get("valid_from")),
                        "valid_to": integer_or_none(row.get("valid_to")),
                        "source_id": text(row.get("source_id")),
                    })
                geom_type = row.geometry.geom_type.lower()
                target_kind = "point" if "point" in geom_type else "line" if "line" in geom_type else "polygon"
                if truthy(row.get("preferred_for_model")):
                    for existing_geometry in geometry_rows[target_kind]:
                        if existing_geometry["feature_id"] == feature_id:
                            existing_geometry["preferred_for_model"] = 0
                geometry_rows[target_kind].append({
                    "geometry_id": f"geom:{package_id}:{external_id}",
                    "feature_id": feature_id,
                    "source_dataset": package_id,
                    "external_id": external_id,
                    "geometry_role": str(row.geometry_role),
                    "valid_from": integer_or_none(row.get("valid_from")),
                    "valid_to": integer_or_none(row.get("valid_to")),
                    "horizontal_uncertainty_m": float_or_none(row.get("horizontal_uncertainty_m")),
                    "confidence": normalize_confidence(row.get("confidence")),
                    "preferred_for_model": 1 if truthy(row.get("preferred_for_model")) else 0,
                    "source_id": text(row.get("source_id")),
                    "contribution_id": package_id,
                    "geometry": row.geometry,
                })

        claims_path = package / "claims.csv"
        if claims_path.exists():
            with claims_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    claim_id = row["claim_id"]
                    feature_id = text(row.get("feature_id"))
                    if feature_id and feature_id not in features:
                        add_feature(
                            feature_id,
                            "concept",
                            feature_id.split(":", 1)[-1].replace("-", " ").title(),
                            1,
                            package_id,
                        )
                    source_id = text(row.get("source_id"))
                    claims.append({
                        "claim_id": claim_id,
                        "feature_id": feature_id,
                        "source_id": source_id,
                        "property_name": row["property_name"],
                        "claimed_value": row["claimed_value"],
                        "source_locator": text(row.get("source_locator")),
                        "date_text": None,
                        "valid_from": integer_or_none(row.get("valid_from")),
                        "valid_to": integer_or_none(row.get("valid_to")),
                        "temporal_precision": text(row.get("temporal_precision")) or "unknown",
                        "evidence_class": normalize_evidence(row.get("evidence_class")),
                        "confidence": normalize_confidence(row.get("confidence")),
                        "interpretation_notes": text(row.get("interpretation_notes")),
                        "contribution_id": package_id,
                    })
                    if source_id:
                        claim_sources.append((claim_id, source_id, "supports"))

        states_path = package / "states.csv"
        if states_path.exists():
            with states_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    states.append({
                        "state_id": row["state_id"],
                        "feature_id": row["feature_id"],
                        "valid_from": integer_or_none(row.get("valid_from")),
                        "valid_to": integer_or_none(row.get("valid_to")),
                        "description": text(row.get("description")),
                        "status": text(row.get("status")),
                        "attributes_json": row.get("attributes_json") or "{}",
                        "evidence_class": normalize_evidence(row.get("evidence_class")),
                        "confidence": normalize_confidence(row.get("confidence")),
                        "model_priority": integer_or_none(row.get("model_priority")) or 0,
                        "model_version": row.get("model_version") or MODEL_VERSION,
                        "contribution_id": package_id,
                    })

        decisions_path = package / "model_decisions.csv"
        if decisions_path.exists():
            with decisions_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    decision_id = row["decision_id"]
                    decisions.append({
                        "decision_id": decision_id,
                        "feature_id": text(row.get("feature_id")),
                        "decision_type": row["decision_type"],
                        "decision_text": row["decision_text"],
                        "valid_from": integer_or_none(row.get("valid_from")),
                        "valid_to": integer_or_none(row.get("valid_to")),
                        "confidence": normalize_confidence(row.get("confidence")),
                        "rationale": row["rationale"],
                        "model_version": row.get("model_version") or MODEL_VERSION,
                        "contribution_id": package_id,
                    })
                    for claim_id in (row.get("supporting_claim_ids") or "").split(";"):
                        if claim_id.strip():
                            decision_claims.append((decision_id, claim_id.strip(), "supports"))

        # Optional gazetteer files. feature_identities.csv sets a feature's
        # current label and modern/historical area and records part_of
        # relations; names.csv adds alternate, source and historical names;
        # feature_aliases.csv retires an ID in favour of another.
        identities_path = package / "feature_identities.csv"
        if identities_path.exists():
            with identities_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    feature_id = row["feature_id"]
                    label = text(row.get("modern_name")) or feature_id
                    if feature_id not in features:
                        add_feature(feature_id, type_from_feature_id(feature_id), label, 30, package_id)
                    features[feature_id]["canonical_name"] = label
                    if features[feature_id]["feature_type"] == "concept":
                        # Claims can register a placeholder before the identity row is read.
                        features[feature_id]["feature_type"] = type_from_feature_id(feature_id)
                    features[feature_id]["modern_area"] = text(row.get("area"))
                    features[feature_id]["historical_area"] = text(row.get("historical_area"))
                    parent = text(row.get("part_of"))
                    if parent:
                        relations.append({
                            "subject_feature_id": feature_id,
                            "relationship": "part_of",
                            "object_feature_id": parent,
                            "valid_from": None,
                            "valid_to": None,
                            "confidence": "medium",
                            "notes": f"{package_id}: {text(row.get('notes')) or 'part_of from feature_identities.csv'}",
                        })
        names_path = package / "names.csv"
        if names_path.exists():
            with names_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    if not text(row.get("feature_id")):
                        continue
                    names.append({
                        "feature_name_id": f"name:{package_id}:{row['name_id']}",
                        "feature_id": row["feature_id"],
                        "name": row["name"],
                        "language": text(row.get("language")),
                        "name_type": text(row.get("name_type")) or "alternate_name",
                        "valid_from": integer_or_none(row.get("valid_from")),
                        "valid_to": integer_or_none(row.get("valid_to")),
                        "source_id": text(row.get("source_id")),
                    })
        aliases_path = package / "feature_aliases.csv"
        if aliases_path.exists():
            with aliases_path.open(newline="", encoding="utf-8-sig") as handle:
                for row in csv.DictReader(handle):
                    feature_aliases[row["from_feature_id"]] = row["to_feature_id"]

    # Resolve retired feature IDs to their replacements everywhere, so claims
    # and states written against an old ID attach to the reviewed identity.
    if feature_aliases:
        def resolve(feature_id: str | None) -> str | None:
            seen = set()
            while feature_id in feature_aliases and feature_id not in seen:
                seen.add(feature_id)
                feature_id = feature_aliases[feature_id]
            return feature_id
        for old_id in list(features):
            new_id = resolve(old_id)
            if new_id != old_id:
                retired = features.pop(old_id)
                if new_id not in features:
                    features[new_id] = dict(retired, feature_id=new_id, feature_type=type_from_feature_id(new_id))
        for collection in (external_ids, names, states, claims, decisions, *geometry_rows.values()):
            for item in collection:
                item["feature_id"] = resolve(item.get("feature_id"))
        for item in relations:
            item["subject_feature_id"] = resolve(item["subject_feature_id"])
            item["object_feature_id"] = resolve(item["object_feature_id"])

    # Write spatial geometry tables first so the output is a valid GeoPackage.
    layer_names = {
        "point": "feature_point_geometry",
        "line": "feature_line_geometry",
        "polygon": "feature_polygon_geometry",
    }
    for kind in ("point", "line", "polygon"):
        frame = gpd.GeoDataFrame(geometry_rows[kind], geometry="geometry", crs=CRS)
        frame.to_file(temp_output, layer=layer_names[kind], driver="GPKG", engine="pyogrio")
    for layer_name, frame in evidence_vector_layers.items():
        frame.to_file(temp_output, layer=layer_name, driver="GPKG", engine="pyogrio")

    with sqlite3.connect(temp_output) as database:
        database.executescript(CORE_SCHEMA.read_text(encoding="utf-8"))
        database.executemany(
            """INSERT INTO contribution
            (contribution_id, title, description, status, manifest_path,
             recorded_at, superseded_at)
            VALUES (:contribution_id, :title, :description, :status,
                    :manifest_path, :recorded_at, NULL)""",
            [dict(item, recorded_at=RECORDED_AT) for item in contribution_records.values()],
        )

        database.executemany(
            """INSERT INTO source
            (source_id, source_type, author_or_creator, title, publication_date,
             archive_or_publisher, locator, citation, licence_status,
             redistribution_allowed, limitations, contribution_id, recorded_at, superseded_at)
            VALUES (:source_id, :source_type, :author_or_creator, :title,
                    :publication_date, :archive_or_publisher, :locator, :citation,
                    :licence_status, :redistribution_allowed, :limitations,
                    :contribution_id, :recorded_at, NULL)""",
            [dict(item, recorded_at=RECORDED_AT) for item in sources.values()],
        )
        database.executemany(
            """INSERT INTO feature
            (feature_id, feature_type, canonical_name, modern_area, historical_area,
             contribution_id, recorded_at, superseded_at)
            VALUES (:feature_id, :feature_type, :canonical_name, :modern_area,
                    :historical_area, :contribution_id, :recorded_at, NULL)""",
            [dict({"modern_area": None, "historical_area": None}, **item, recorded_at=RECORDED_AT) for item in features.values()],
        )
        database.executemany(
            """INSERT INTO feature_external_id
            (feature_id, source_dataset, external_id, match_basis, review_status)
            VALUES (:feature_id, :source_dataset, :external_id, :match_basis, :review_status)""",
            external_ids,
        )
        database.executemany(
            """INSERT INTO feature_name
            (feature_name_id, feature_id, name, language, name_type, valid_from,
             valid_to, source_id, recorded_at, superseded_at)
            VALUES (:feature_name_id, :feature_id, :name, :language, :name_type,
                    :valid_from, :valid_to, :source_id, :recorded_at, NULL)""",
            [dict(item, recorded_at=RECORDED_AT) for item in names],
        )
        database.executemany(
            """INSERT INTO feature_state
            (state_id, feature_id, valid_from, valid_to, description, status,
             attributes_json, evidence_class, confidence, model_priority,
             model_version, contribution_id, recorded_at, superseded_at)
            VALUES (:state_id, :feature_id, :valid_from, :valid_to, :description,
                    :status, :attributes_json, :evidence_class, :confidence,
                    :model_priority, :model_version, :contribution_id,
                    :recorded_at, NULL)""",
            [dict(item, recorded_at=RECORDED_AT) for item in states],
        )
        database.executemany(
            """INSERT INTO claim
            (claim_id, feature_id, source_id, property_name, claimed_value,
             source_locator, date_text, valid_from, valid_to, temporal_precision,
             evidence_class, confidence, interpretation_notes, contribution_id,
             recorded_at, superseded_at)
            VALUES (:claim_id, :feature_id, :source_id, :property_name,
                    :claimed_value, :source_locator, :date_text, :valid_from,
                    :valid_to, :temporal_precision, :evidence_class, :confidence,
                    :interpretation_notes, :contribution_id, :recorded_at, NULL)""",
            [dict(item, recorded_at=RECORDED_AT) for item in claims],
        )
        database.executemany(
            "INSERT OR IGNORE INTO claim_source VALUES (?, ?, ?)", claim_sources,
        )
        database.executemany(
            """INSERT INTO model_decision
            (decision_id, feature_id, decision_type, decision_text, valid_from,
             valid_to, confidence, rationale, model_version, contribution_id,
             recorded_at, superseded_at)
            VALUES (:decision_id, :feature_id, :decision_type, :decision_text,
                    :valid_from, :valid_to, :confidence, :rationale,
                    :model_version, :contribution_id, :recorded_at, NULL)""",
            [dict(item, recorded_at=RECORDED_AT) for item in decisions],
        )
        database.executemany(
            "INSERT INTO model_decision_claim VALUES (?, ?, ?)", decision_claims,
        )
        database.executemany(
            """INSERT INTO feature_relation
            (subject_feature_id, relationship, object_feature_id, valid_from,
             valid_to, confidence, notes)
            VALUES (:subject_feature_id, :relationship, :object_feature_id,
                    :valid_from, :valid_to, :confidence, :notes)""",
            relations,
        )

        for kind, layer_name in layer_names.items():
            fid_by_geometry = dict(database.execute(f'SELECT geometry_id, fid FROM "{layer_name}"'))
            for item in geometry_rows[kind]:
                database.execute(
                    """INSERT INTO geometry_registry
                    (geometry_id, feature_id, layer_name, feature_row_id,
                     geometry_type, crs, valid_from, valid_to,
                     horizontal_uncertainty_m, vertical_uncertainty_m, source_id,
                     confidence, preferred_for_model, source_dataset, external_id,
                     contribution_id, recorded_at, superseded_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?, ?, ?, ?, ?, ?, ?, NULL)""",
                    (item["geometry_id"], item["feature_id"], layer_name,
                     fid_by_geometry[item["geometry_id"]], kind, CRS,
                     item["valid_from"], item["valid_to"],
                     item["horizontal_uncertainty_m"], item.get("source_id"), item["confidence"],
                     item["preferred_for_model"], item["source_dataset"],
                     item["external_id"], item.get("contribution_id", CONTRIBUTION_ID), RECORDED_AT),
                )

        raster_rows = [
            ("raster:fabdem-regional", "bare_earth_elevation", "data/base/terrain/fabdem_raw_regional.tif", CRS, 30.0, None, None, "S01", None, "documented", "medium"),
            ("raster:terrain-1640-best-estimate", "historical_terrain_elevation", "data/base/terrain/terrain_1640_best_estimate.tif", CRS, 30.0, 1600, 1700, "S11", MODEL_VERSION, "strongly_inferred", "medium"),
        ]
        database.executemany(
            """INSERT INTO raster_dataset
            (raster_id, variable, path, crs, resolution_m, valid_from, valid_to,
             source_id, model_version, evidence_class, confidence,
             contribution_id, recorded_at, superseded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)""",
            [row + (CONTRIBUTION_ID, RECORDED_AT) for row in raster_rows],
        )
        database.commit()

    temp_output.replace(output)
    return {
        "model": str(output.relative_to(ROOT)),
        "sources": len(sources),
        "features": len(features),
        "feature_states": len(states),
        "claims": len(claims),
        "model_decisions": len(decisions),
        "geometry_counts": {kind: len(rows) for kind, rows in geometry_rows.items()},
        "evidence_vector_layers": {name: len(frame) for name, frame in evidence_vector_layers.items()},
    }


LANDCOVER_DEFAULTS = {
    "canopy_mean_m": 0.0, "canopy_max_m": 0.0, "vegetation_density": "none",
    "porosity": "open", "seasonality": "none",
}


def apply_dated_landcover(landcover, surface, polygons, state_by_feature, year):
    """Dated land cover without a ground change.

    A polygon state with landcover_override_class and no surface_override_class
    replaces the land cover inside it, on dated dry land only (water and tidal
    ground keep their cover). Canopy, density, porosity and seasonality come
    from landcover_override_* attributes, with conservative defaults. States
    with surface_override_class use the ground-change path instead.
    """
    dry = surface.loc[surface.surface_class == "dry_land"]
    if dry.empty or polygons.empty:
        return landcover
    dry_union = dry.geometry.union_all()
    records = []
    for _, row in polygons.iterrows():
        state = state_by_feature.get(row.feature_id)
        if not state:
            continue
        attrs = state["attributes"]
        cover_class = attrs.get("landcover_override_class")
        if not cover_class or attrs.get("surface_override_class"):
            continue
        geom = row.geometry.intersection(dry_union)
        if geom.is_empty:
            continue
        landcover = landcover.copy()
        landcover["geometry"] = landcover.geometry.difference(geom)
        landcover = landcover.loc[~landcover.geometry.is_empty].copy()
        record = {column: None for column in landcover.columns if column != "geometry"}
        record.update({
            "cover_id": f"COVER-DATED-{year}-{len(records) + 1:03d}",
            "primary_class": cover_class,
            "secondary_class": attrs.get("landcover_override_secondary_class"),
            **{key: attrs.get(f"landcover_override_{key}", default) for key, default in LANDCOVER_DEFAULTS.items()},
            "valid_from": attrs.get("valid_from", year),
            "valid_to": attrs.get("valid_to"),
            "source_id": attrs.get("evidence_ids"),
            "evidence_class": state.get("evidence_class", "plausible"),
            "confidence": state.get("confidence") or attrs.get("confidence", "medium"),
            "visual_notes": attrs.get("visual_description", "Dated land cover."),
            "geometry": geom,
        })
        records.append(record)
    if not records:
        return landcover
    return gpd.GeoDataFrame(
        pd.concat([landcover, gpd.GeoDataFrame(records, geometry="geometry", crs=landcover.crs)], ignore_index=True),
        geometry="geometry", crs=landcover.crs,
    )


def whole_map_topology_audit(surface, landmarks, settlements, linear_features) -> dict[str, Any]:
    """The camera compiler's plan-space topology check, over the whole snapshot."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("camera_space_guardrails", ROOT / "scripts" / "42_camera_space_guardrails.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.plan_space_topology_audit(surface, landmarks, settlements, linear_features)


def build_snapshot(model: Path, output: Path, year: int) -> dict[str, Any]:
    output.parent.mkdir(parents=True, exist_ok=True)
    temp_output = output.with_name(output.stem + ".tmp.gpkg")
    temp_output.unlink(missing_ok=True)

    # Start from the validated environmental base. Dated, evidence-backed
    # infrastructure may then override surface/cover through generic state
    # attributes; the builder never names a particular road or place.
    environmental_frames = {layer: read_layer(STAGE1, layer) for layer in BASE_SNAPSHOT_LAYERS}

    with sqlite3.connect(model) as database:
        evidence_layer_names = [
            row[0] for row in database.execute(
                "SELECT table_name FROM gpkg_contents WHERE data_type = 'features' AND table_name LIKE 'evidence_%' ORDER BY table_name"
            )
        ]
    evidence_frames = {layer: read_layer(model, layer) for layer in evidence_layer_names}

    with sqlite3.connect(model) as database:
        active_state_rows = database.execute(
            """
            SELECT feature_id, status, attributes_json, state_id, evidence_class,
                   confidence, contribution_id, model_priority
            FROM feature_state
            WHERE (valid_from IS NULL OR valid_from <= ?)
              AND (valid_to IS NULL OR valid_to >= ?)
            ORDER BY feature_id, model_priority DESC, state_id DESC
            """,
            (year, year),
        ).fetchall()
        stage2_landmark_ids = dict(database.execute(
            """SELECT feature_id, external_id FROM feature_external_id
               WHERE source_dataset = 'stage2_landmarks'"""
        ).fetchall())
    active_states_by_feature: dict[str, list[dict[str, Any]]] = {}
    for feature_id, status, attributes_json, state_id, evidence_class, confidence, contribution_id, model_priority in active_state_rows:
        active_states_by_feature.setdefault(feature_id, []).append({
            "status": status,
            "attributes": json.loads(attributes_json),
            "state_id": state_id,
            "evidence_class": evidence_class,
            "confidence": confidence,
            "contribution_id": contribution_id,
            "model_priority": model_priority,
        })
    state_by_feature = {
        feature_id: states[0]
        for feature_id, states in active_states_by_feature.items()
    }

    # A high-priority state may document presence or activity without repeating
    # the lower-priority form attributes required by the camera compiler.  Keep
    # the selected state authoritative, but fill only missing render attributes
    # from concurrent states and record exactly where those values came from.
    # This avoids both NaN projection failures and silent hard-coded defaults.
    render_attribute_fields = {
        "name", "height_low_m", "height_best_m", "height_high_m",
        "typical_height_m", "maximum_height_m", "footprint_length_m",
        "footprint_width_m", "base_elevation_model_m", "visual_description",
        "visual_notes", "negative_constraints", "roof_form", "roof_material",
        "wall_material", "colour_or_finish", "orientation_deg",
        "boundary_status", "building_density", "community", "compound_low",
        "compound_central", "compound_high", "primary_material",
        "secondary_material", "principal_occupations", "settlement_pattern",
        "visible_roof_forms_low", "visible_roof_forms_central",
        "visible_roof_forms_high", "activities", "render_category",
        "form_evidence", "constraint_basis", "landmark_subtype",
    }

    def with_state_evidence(feature_id: str) -> dict[str, Any]:
        """Attributes of the selected state plus that state's identity and evidence.

        The state's own evidence class and confidence win over any copy kept in
        its attributes; a differing attribute value is kept as
        attribute_confidence so nothing is lost.
        """
        state = state_by_feature[feature_id]
        attributes = dict(state["attributes"])
        inherited_from = []
        inherited_keys = []
        for donor in active_states_by_feature.get(feature_id, [])[1:]:
            donor_keys = []
            for key, value in donor["attributes"].items():
                if key not in render_attribute_fields or key in attributes or value is None:
                    continue
                if isinstance(value, float) and math.isnan(value):
                    continue
                attributes[key] = value
                donor_keys.append(key)
                inherited_keys.append(key)
            if donor_keys:
                inherited_from.append({
                    "state_id": donor["state_id"],
                    "evidence_class": donor["evidence_class"],
                    "confidence": donor["confidence"],
                    "fields": sorted(donor_keys),
                })
        if inherited_from:
            attributes["render_attribute_sources"] = json.dumps(inherited_from, sort_keys=True)
            attributes["render_attribute_inherited_fields"] = ";".join(sorted(inherited_keys))
            attributes.setdefault(
                "form_evidence",
                "Render-only attributes inherited from concurrent dated states; "
                "see render_attribute_sources. Presence, activity and selected-state "
                "evidence remain those of the authoritative state.",
            )
            donor_confidences = [item["confidence"] for item in inherited_from if item["confidence"]]
            if donor_confidences:
                attributes.setdefault("attribute_confidence", donor_confidences[0])
        if attributes.get("confidence") not in (None, state["confidence"]):
            attributes["attribute_confidence"] = attributes["confidence"]
        attributes.update({
            "state_id": state["state_id"],
            "state_status": state["status"],
            "evidence_class": state["evidence_class"],
            "confidence": state["confidence"],
            "contribution_id": state["contribution_id"],
        })
        return attributes
    included_features = {
        feature_id for feature_id, state in state_by_feature.items()
        for status in [state["status"]]
        if not (status or "").startswith("absent")
    }

    output_layers = {}
    selected_geometry: dict[str, gpd.GeoDataFrame] = {}
    for kind, source_layer, target_layer in (
        ("point", "feature_point_geometry", "historical_feature_points"),
        ("line", "feature_line_geometry", "historical_feature_lines"),
        ("polygon", "feature_polygon_geometry", "historical_feature_polygons"),
    ):
        frame = read_layer(model, source_layer)
        eligible = frame[
            frame.feature_id.isin(included_features)
            & (frame.valid_from.isna() | (frame.valid_from <= year))
            & (frame.valid_to.isna() | (frame.valid_to >= year))
        ].copy()
        state_geometry_id = {
            feature_id: next(
                (
                    attributes.get(key)
                    for key in ("landmark_id", "settlement_id", "route_id", "exception_id")
                    if attributes.get(key)
                ),
                None,
            )
            for feature_id, state in state_by_feature.items()
            for attributes in [state["attributes"]]
        }
        eligible["_state_geometry_match"] = eligible.apply(
            lambda row: int(
                state_geometry_id.get(row.feature_id) is not None
                and row.external_id == state_geometry_id[row.feature_id]
            ),
            axis=1,
        )
        # `preferred_for_model` is global catalogue preference, not permission
        # to erase a feature from earlier snapshots when that preferred
        # geometry only becomes valid later. First match the geometry explicitly
        # named by the selected dated state, then rank the remaining geometries
        # that are valid in this snapshot and fall back to the best predecessor.
        selected = (
            eligible.sort_values(
                ["feature_id", "_state_geometry_match", "preferred_for_model"],
                ascending=[True, False, False],
                kind="stable",
            )
            .drop_duplicates("feature_id", keep="first")
            .drop(columns=["_state_geometry_match"])
            .copy()
        )
        selected["snapshot_year"] = year
        selected.to_file(temp_output, layer=target_layer, driver="GPKG", engine="pyogrio")
        selected_geometry[kind] = selected
        output_layers[target_layer] = len(selected)

    # Generic temporal environmental overrides. A line or polygon state can
    # declare surface_override_class and a buffer in metres. This supports
    # causeways, canals, embankments, roads and later reclamations without
    # hard-coding any geography in the application.
    surface = environmental_frames["surface_1640"].copy()
    if "terrain_override_method" not in surface.columns:
        surface["terrain_override_method"] = None
    landcover = environmental_frames["landcover_1640"].copy()
    base_dry_land = surface.loc[surface.surface_class == "dry_land"].geometry.union_all()
    override_records = []
    for kind in ("line", "polygon"):
        for _, geometry_row in selected_geometry[kind].iterrows():
            attrs = state_by_feature.get(geometry_row.feature_id, {}).get("attributes", {})
            override_class = attrs.get("surface_override_class")
            if not override_class:
                continue
            buffer_m = float(attrs.get("surface_override_buffer_m", 0.0))
            geom = geometry_row.geometry.buffer(buffer_m) if kind == "line" else geometry_row.geometry
            if geom.is_empty:
                continue
            surface["geometry"] = surface.geometry.difference(geom)
            surface = surface.loc[~surface.geometry.is_empty].copy()
            template = {column: None for column in surface.columns if column != "geometry"}
            template.update({
                "surface_id": f"OVERRIDE-{year}-{len(override_records)+1:03d}",
                "surface_class": override_class,
                "shore_type": attrs.get("surface_override_shore_type", "constructed"),
                "tide_relation": attrs.get("surface_override_tide_relation", "above_high_water"),
                "substrate": attrs.get("surface_override_substrate", "earth and stone construction"),
                "valid_from": attrs.get("valid_from", year),
                "valid_to": attrs.get("valid_to"),
                "source_id": attrs.get("evidence_ids"),
                "evidence_class": state_by_feature[geometry_row.feature_id].get("evidence_class", "plausible"),
                "confidence": state_by_feature[geometry_row.feature_id].get("confidence") or attrs.get("confidence", "medium"),
                "notes": attrs.get("visual_description", "Dated environmental override from canonical feature state."),
                "model_class": 90,
                "terrain_override_method": attrs.get("terrain_override_method"),
                "z_low_m": attrs.get("surface_override_z_low_m"),
                "z_best_m": attrs.get("surface_override_z_best_m"),
                "z_high_m": attrs.get("surface_override_z_high_m"),
                "geometry": geom,
            })
            override_records.append(template)

            cover_class = attrs.get("landcover_override_class")
            if cover_class:
                cover_geom = geom
                if attrs.get("landcover_override_scope") == "converted_surface_only":
                    # A positive-land correction may overlap valid older dry
                    # land whose established cover must survive. Replace cover
                    # only where this state converts the environmental base
                    # from wet/tidal to dry, and never erase a dated constructed
                    # surface already applied by another feature.
                    cover_geom = cover_geom.difference(base_dry_land)
                    constructed = landcover.loc[
                        landcover.primary_class == "constructed_surface"
                    ]
                    if not constructed.empty:
                        cover_geom = cover_geom.difference(constructed.geometry.union_all())
                if cover_geom.is_empty:
                    continue
                landcover["geometry"] = landcover.geometry.difference(cover_geom)
                landcover = landcover.loc[~landcover.geometry.is_empty].copy()
                cover = {column: None for column in landcover.columns if column != "geometry"}
                cover.update({
                    "cover_id": f"COVER-OVERRIDE-{year}-{len(override_records):03d}",
                    "primary_class": cover_class,
                    "secondary_class": attrs.get("landcover_override_secondary_class", "constructed_route"),
                    "soil_or_substrate": attrs.get("surface_override_substrate", "earth and stone construction"),
                    "canopy_mean_m": 0.0,
                    "canopy_max_m": 0.0,
                    "vegetation_density": "none",
                    "porosity": "open",
                    "seasonality": "none",
                    "valid_from": attrs.get("valid_from", year),
                    "valid_to": attrs.get("valid_to"),
                    "source_id": attrs.get("evidence_ids"),
                    "evidence_class": state_by_feature[geometry_row.feature_id].get("evidence_class", "plausible"),
                    "confidence": state_by_feature[geometry_row.feature_id].get("confidence") or attrs.get("confidence", "medium"),
                    "visual_notes": attrs.get("visual_description", "Constructed route."),
                    "geometry": cover_geom,
                })
                landcover = gpd.GeoDataFrame(
                    pd.concat([landcover, gpd.GeoDataFrame([cover], geometry="geometry", crs=landcover.crs)], ignore_index=True),
                    geometry="geometry", crs=landcover.crs,
                )
    if override_records:
        surface = gpd.GeoDataFrame(
            pd.concat([surface, gpd.GeoDataFrame(override_records, geometry="geometry", crs=surface.crs)], ignore_index=True),
            geometry="geometry", crs=surface.crs,
        )
    elif surface["terrain_override_method"].isna().all():
        # Keep an era with no dated terrain overrides byte-for-byte compatible
        # at the layer-schema level with the imported environmental source.
        # The column is an implementation detail needed only in snapshots that
        # actually contain a dated override.
        surface = surface.drop(columns=["terrain_override_method"])
    environmental_frames["surface_1640"] = surface
    landcover = apply_dated_landcover(landcover, surface, selected_geometry["polygon"], state_by_feature, year)
    environmental_frames["landcover_1640"] = landcover
    for layer, frame in environmental_frames.items():
        frame.to_file(temp_output, layer=layer, driver="GPKG", engine="pyogrio")

    # Render adapters are derived views over the canonical state and geometry.
    # They preserve the established camera compiler's typed columns while the
    # authoritative records remain normalized in the catalogue.
    render_landmark_rows = []
    points = selected_geometry["point"]
    for _, geometry_row in points.iterrows():
        attributes = with_state_evidence(geometry_row.feature_id)
        legacy_landmark_id = stage2_landmark_ids.get(geometry_row.feature_id)
        if (
            legacy_landmark_id is None
            and attributes.get("render_category") != "landmark"
        ):
            continue
        attributes["feature_id"] = geometry_row.feature_id
        attributes.setdefault(
            "landmark_id", legacy_landmark_id or geometry_row.feature_id
        )
        attributes["legacy_target_id"] = (
            legacy_landmark_id or attributes.get("landmark_id")
        )
        attributes["snapshot_year"] = year
        attributes["geometry"] = geometry_row.geometry
        render_landmark_rows.append(attributes)
    render_landmarks = gpd.GeoDataFrame(
        render_landmark_rows if render_landmark_rows else {"geometry": []},
        geometry="geometry", crs=CRS,
    )
    render_landmarks.to_file(temp_output, layer="render_landmarks", driver="GPKG", engine="pyogrio")
    output_layers["render_landmarks"] = len(render_landmarks)

    render_settlement_rows = []
    polygons = selected_geometry["polygon"]
    for _, geometry_row in polygons.iterrows():
        attributes = with_state_evidence(geometry_row.feature_id)
        if (
            geometry_row.source_dataset != "stage2_settlements"
            and attributes.get("render_category") != "settlement_context"
        ):
            continue
        attributes["feature_id"] = geometry_row.feature_id
        attributes["legacy_target_id"] = attributes.get("settlement_id")
        attributes["snapshot_year"] = year
        attributes["geometry"] = geometry_row.geometry
        render_settlement_rows.append(attributes)
    render_settlements = gpd.GeoDataFrame(
        render_settlement_rows if render_settlement_rows else {"geometry": []},
        geometry="geometry", crs=CRS,
    )
    render_settlements.to_file(temp_output, layer="render_settlements", driver="GPKG", engine="pyogrio")
    output_layers["render_settlements"] = len(render_settlements)

    render_linear_rows = []
    for _, geometry_row in selected_geometry["line"].iterrows():
        attributes = with_state_evidence(geometry_row.feature_id)
        if attributes.get("render_category") not in {"route_context", "waterway_context", "linear_context"}:
            continue
        attributes["feature_id"] = geometry_row.feature_id
        attributes["snapshot_year"] = year
        attributes["geometry"] = geometry_row.geometry
        render_linear_rows.append(attributes)
    render_linear = gpd.GeoDataFrame(
        render_linear_rows if render_linear_rows else {"geometry": []},
        geometry="geometry", crs=CRS,
    )
    render_linear.to_file(temp_output, layer="render_linear_features", driver="GPKG", engine="pyogrio")
    output_layers["render_linear_features"] = len(render_linear)

    benchmark_viewpoints = read_layer(BENCHMARK_VIEWPOINTS, "benchmark_viewpoints")
    benchmark_viewpoints.to_file(temp_output, layer="benchmark_viewpoints", driver="GPKG", engine="pyogrio")
    output_layers["benchmark_viewpoints"] = len(benchmark_viewpoints)

    for layer_name, frame in evidence_frames.items():
        frame.to_file(temp_output, layer=layer_name, driver="GPKG", engine="pyogrio")
        output_layers[layer_name] = len(frame)

    # Whole-map plan-space topology audit, run once per snapshot with the same
    # check each view uses on its own scope. Failures are printed and stored;
    # each view's gate reports them.
    topology = whole_map_topology_audit(
        environmental_frames["surface_1640"], render_landmarks, render_settlements, render_linear
    )
    if topology["status"] != "pass":
        print(f"WARNING: {year} snapshot whole-map topology audit: {topology['status']}: "
              + "; ".join(topology["failures"] + topology["warnings"]), file=sys.stderr)
    topology_rows = [("summary", None, topology["status"], json.dumps({
        "failures": topology["failures"], "warnings": topology["warnings"]}))]
    topology_rows += [("constructed_embankment", c["feature_id"], c["result"], json.dumps(c)) for c in topology["route_checks"]]
    topology_rows += [("landmark_on_dry_land", c["feature_id"], "pass" if c["on_dated_dry_land"] else "warning", json.dumps(c))
                      for c in topology["landmark_checks"]]
    topology_rows += [("settlement_dry_land", c["feature_id"], c["result"], json.dumps(c)) for c in topology["settlement_checks"]]
    output_layers["snapshot_topology_audit"] = topology["status"]

    # Copy canonical non-spatial tables into the dated exchange snapshot.
    core_tables = [
        "contribution", "source", "feature", "feature_external_id",
        "feature_relation", "feature_name", "claim", "claim_source",
        "feature_state", "model_decision", "model_decision_claim",
        "geometry_registry", "raster_dataset",
    ]
    with sqlite3.connect(temp_output) as database:
        database.execute("ATTACH DATABASE ? AS model", (str(model),))
        for table in core_tables:
            database.execute(f'CREATE TABLE "{table}" AS SELECT * FROM model."{table}"')
        database.execute("CREATE TABLE snapshot_metadata (snapshot_year INTEGER NOT NULL, model_version TEXT NOT NULL)")
        database.execute("INSERT INTO snapshot_metadata VALUES (?, ?)", (year, MODEL_VERSION))
        database.execute("CREATE TABLE snapshot_topology_audit (check_type TEXT NOT NULL, feature_id TEXT, result TEXT NOT NULL, detail TEXT)")
        database.executemany("INSERT INTO snapshot_topology_audit VALUES (?, ?, ?, ?)", topology_rows)
        database.commit()
    temp_output.replace(output)
    return {
        "snapshot": str(output.relative_to(ROOT)),
        "year": year,
        "layers": output_layers,
        "environmental_layers": BASE_SNAPSHOT_LAYERS,
    }


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", type=Path, default=DEFAULT_MODEL)
    parser.add_argument(
        "--snapshot",
        type=Path,
        help="output GeoPackage; defaults to data/build/snapshots/bombay_<year>.gpkg",
    )
    parser.add_argument("--year", type=int, default=1640)
    args = parser.parse_args()
    model = args.model if args.model.is_absolute() else ROOT / args.model
    if args.snapshot is None:
        snapshot = DEFAULT_SNAPSHOT_DIRECTORY / f"bombay_{args.year}.gpkg"
    else:
        snapshot = args.snapshot if args.snapshot.is_absolute() else ROOT / args.snapshot
    summary = {
        "model_build": build_model(model),
        "snapshot_build": build_snapshot(model, snapshot, args.year),
    }
    summary_path = ROOT / "migration" / "canonical_build_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
