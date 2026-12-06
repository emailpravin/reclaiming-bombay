#!/usr/bin/env python3
"""Validate a portable historical-landscape contribution package.

The validator deliberately uses only the Python standard library. If the
optional `jsonschema` package is installed it also evaluates the complete JSON
Schema; otherwise the same essential safety checks still run.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
SCHEMA_PATH = ROOT / "schemas" / "contribution.schema.json"
STATUSES = {
    "draft", "submitted", "validated", "reviewed", "accepted",
    "disputed", "rejected", "superseded",
}
EVIDENCE_CLASSES = {
    "documented", "strongly_inferred", "plausible", "speculative", "lead",
}
LEGACY_EVIDENCE_ALIASES = {
    "scholarly reconstruction": "plausible",
}
CONFIDENCE_VALUES = {"high", "medium", "low", "unknown"}


def load_json(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as handle:
        value = json.load(handle)
    if not isinstance(value, dict):
        raise ValueError(f"{path}: top-level JSON value must be an object")
    return value


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def validate_csv(path: Path, role: str, errors: list[str]) -> None:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        headers = set(reader.fieldnames or [])
        required = {"source_id"} if role == "sources" else {"claim_id"}
        missing = required - headers
        if missing:
            errors.append(f"{path}: missing CSV columns: {sorted(missing)}")
            return
        seen: set[str] = set()
        key = next(iter(required))
        for line_number, row in enumerate(reader, start=2):
            identifier = (row.get(key) or "").strip()
            if not identifier:
                errors.append(f"{path}:{line_number}: empty {key}")
            elif identifier in seen:
                errors.append(f"{path}:{line_number}: duplicate {key} {identifier!r}")
            seen.add(identifier)
            if role == "claims":
                evidence = (row.get("evidence_class") or "").strip()
                confidence = (row.get("confidence") or "").strip()
                if evidence in LEGACY_EVIDENCE_ALIASES:
                    evidence = LEGACY_EVIDENCE_ALIASES[evidence]
                if evidence and evidence not in EVIDENCE_CLASSES:
                    errors.append(f"{path}:{line_number}: invalid evidence_class {evidence!r}")
                if confidence and confidence not in CONFIDENCE_VALUES:
                    errors.append(f"{path}:{line_number}: invalid confidence {confidence!r}")


def validate_manifest(manifest_path: Path) -> list[str]:
    errors: list[str] = []
    manifest = load_json(manifest_path)

    required = {
        "schema_version", "contribution_id", "title", "status",
        "contributors", "created_at", "licence", "files",
    }
    for key in sorted(required - manifest.keys()):
        errors.append(f"{manifest_path}: missing required property {key!r}")

    if manifest.get("schema_version") != "1.0":
        errors.append(f"{manifest_path}: schema_version must be '1.0'")
    if manifest.get("status") not in STATUSES:
        errors.append(f"{manifest_path}: invalid status {manifest.get('status')!r}")

    period = manifest.get("represented_period") or {}
    start, end = period.get("valid_from"), period.get("valid_to")
    if isinstance(start, int) and isinstance(end, int) and end < start:
        errors.append(f"{manifest_path}: represented_period valid_to precedes valid_from")

    scope = manifest.get("geographic_scope") or {}
    bbox = scope.get("bbox_wgs84")
    if bbox is not None:
        if not isinstance(bbox, list) or len(bbox) != 4:
            errors.append(f"{manifest_path}: bbox_wgs84 must contain four numbers")
        elif not (-180 <= bbox[0] <= bbox[2] <= 180 and -90 <= bbox[1] <= bbox[3] <= 90):
            errors.append(f"{manifest_path}: bbox_wgs84 is invalid or reversed")

    package_dir = manifest_path.parent
    for index, entry in enumerate(manifest.get("files") or []):
        if not isinstance(entry, dict):
            errors.append(f"{manifest_path}: files[{index}] must be an object")
            continue
        relative = entry.get("path")
        if not relative:
            errors.append(f"{manifest_path}: files[{index}] has no path")
            continue
        candidate = (package_dir / relative).resolve()
        if not candidate.exists():
            errors.append(f"{manifest_path}: referenced file does not exist: {relative}")
            continue
        expected_hash = entry.get("sha256")
        if expected_hash and candidate.is_file() and sha256(candidate) != expected_hash.lower():
            errors.append(f"{manifest_path}: checksum mismatch: {relative}")
        role = entry.get("role")
        if candidate.suffix.lower() == ".csv" and role in {"sources", "claims"}:
            validate_csv(candidate, role, errors)

    try:
        import jsonschema  # type: ignore
    except ImportError:
        pass
    else:
        schema = load_json(SCHEMA_PATH)
        validator = jsonschema.Draft202012Validator(schema)
        for issue in sorted(validator.iter_errors(manifest), key=lambda item: list(item.path)):
            location = ".".join(map(str, issue.path)) or "<root>"
            errors.append(f"{manifest_path}:{location}: {issue.message}")

    return errors


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("package", type=Path, help="Contribution directory or manifest.json")
    args = parser.parse_args()
    manifest_path = args.package / "manifest.json" if args.package.is_dir() else args.package
    if not manifest_path.exists():
        print(f"ERROR: no manifest found at {manifest_path}", file=sys.stderr)
        return 2

    errors = validate_manifest(manifest_path.resolve())
    if errors:
        for error in errors:
            print(f"ERROR: {error}")
        return 1
    print(f"OK: {manifest_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
