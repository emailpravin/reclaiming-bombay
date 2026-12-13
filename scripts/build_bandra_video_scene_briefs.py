"""Build fixed-camera Bandra video scene briefs from the draft working registries.

The registries remain reconstruction inputs rather than historical evidence.
This script selects only the phases active in a requested year, checks whether
located landmarks fall inside the locked camera, and writes a compact JSON and
Markdown brief for image generation.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
REGISTRY = ROOT / "contributions" / "bandra-continuous-growth-1600-1975"
DEFAULT_OUTPUT = ROOT / "outputs" / "video" / "bandra-annual-simulation-v2" / "scene-briefs"


def rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def active(record: dict[str, str], year: int) -> bool:
    return int(record["phase_start"]) <= year <= int(record["phase_end"])


def bearing_distance(lon1: float, lat1: float, lon2: float, lat2: float) -> tuple[float, float]:
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dlambda = math.radians(lon2 - lon1)
    y = math.sin(dlambda) * math.cos(phi2)
    x = math.cos(phi1) * math.sin(phi2) - math.sin(phi1) * math.cos(phi2) * math.cos(dlambda)
    bearing = math.degrees(math.atan2(y, x)) % 360.0
    a = math.sin((phi2 - phi1) / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    distance = 2 * 6_371_008.8 * math.asin(math.sqrt(a))
    return bearing, distance


def offset(bearing: float, centre: float) -> float:
    return (bearing - centre + 180.0) % 360.0 - 180.0


def landmark_records(records: list[dict[str, str]], year: int, viewpoint: dict) -> tuple[list[dict], list[dict]]:
    located, gaps = [], []
    for row in records:
        if not active(row, year):
            continue
        item = {key: row[key] for key in (
            "feature_id", "display_name", "feature_kind", "phase_status", "visual_state",
            "evidence_class", "confidence", "evidence_ids",
        )}
        if not row["longitude"] or not row["latitude"]:
            item["location_status"] = row["location_basis"]
            gaps.append(item)
            continue
        bearing, distance = bearing_distance(
            float(viewpoint["longitude"]), float(viewpoint["latitude"]),
            float(row["longitude"]), float(row["latitude"]),
        )
        angular_offset = offset(bearing, float(viewpoint["bearing_true_deg"]))
        item.update({
            "longitude": float(row["longitude"]),
            "latitude": float(row["latitude"]),
            "distance_m": round(distance, 1),
            "bearing_true_deg": round(bearing, 2),
            "offset_from_centre_deg": round(angular_offset, 2),
            "inside_frame": abs(angular_offset) <= float(viewpoint["horizontal_fov_deg"]) / 2,
            "location_basis": row["location_basis"],
            "location_uncertainty_m": float(row["location_uncertainty_m"]) if row["location_uncertainty_m"] else None,
        })
        if item["inside_frame"] and distance <= float(viewpoint["maximum_distance_km"]) * 1000:
            located.append(item)
    return sorted(located, key=lambda item: item["offset_from_centre_deg"]), gaps


def settlement_instruction(year: int, records: list[dict[str, str]]) -> dict:
    if year < 1845:
        return {
            "density_stage": "early_discontinuous_villages",
            "rule": "Keep small Koli shore clusters and agrarian compounds separated by rice fields, orchards and palm groves; do not render a continuous town.",
            "named_growth_estimates": [],
        }
    scale_key = "envelope_scale_1845" if year < 1885 else "envelope_scale_1885" if year < 1915 else "envelope_scale_1915"
    estimates = [{
        "settlement_name": row["settlement_name"],
        "feature_id": row["feature_id"],
        "community_character": row["community_character"],
        "envelope_scale_relative_to_1932": float(row[scale_key]),
        "confidence": row["confidence"],
    } for row in records]
    if year >= 1932:
        for item in estimates:
            item["envelope_scale_relative_to_1932"] = 1.0
    return {
        "density_stage": "post_causeway_village_growth" if year < 1900 else "low_rise_suburban_infill",
        "rule": "Grow outward from the named village nuclei and transport corridors while keeping village cores legible; ordinary houses stay small and irregular.",
        "named_growth_estimates": estimates,
    }


def markdown(brief: dict) -> str:
    year = brief["year"]
    lines = [f"# Bandra fixed-camera approval frame: {year}", "", brief["settlements"]["rule"], "", "## Located landmarks"]
    for item in brief["located_landmarks"]:
        lines.append(f"- {item['display_name']}: {item['visual_state']} ({item['offset_from_centre_deg']:+.1f}° from centre)")
    lines += ["", "## Dated routes"]
    for item in brief["active_routes"]:
        lines.append(f"- {item['display_name']}: {item['visual_rule']}")
    if brief["unlocated_landmarks"]:
        lines += ["", "## Research gaps — do not place by guess"]
        for item in brief["unlocated_landmarks"]:
            lines.append(f"- {item['display_name']}: {item['location_status']}")
    lines += ["", "## Image rule", "", brief["image_rule"], ""]
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", action="append", type=int, required=True)
    parser.add_argument("--controls-root", type=Path, default=ROOT / "outputs/video/bandra-annual-simulation-v2/controls")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    controls_root = args.controls_root if args.controls_root.is_absolute() else ROOT / args.controls_root
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.mkdir(parents=True, exist_ok=True)
    landmarks = rows(REGISTRY / "landmark_lifecycle_registry.csv")
    settlements = rows(REGISTRY / "settlement_growth_registry.csv")
    routes = rows(REGISTRY / "route_lifecycle_registry.csv")
    camera_signature = None
    for year in args.year:
        manifest_path = controls_root / str(year) / f"bandra-aerial-{year}" / f"bandra-aerial-{year}_camera_space_manifest.json"
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        viewpoint = manifest["viewpoint"]
        signature = {key: viewpoint[key] for key in (
            "longitude", "latitude", "observer_elevation_m", "bearing_true_deg", "pitch_deg",
            "horizontal_fov_deg", "maximum_distance_km", "output_aspect_ratio",
        )}
        if camera_signature is None:
            camera_signature = signature
        elif signature != camera_signature:
            raise SystemExit(f"Camera drift detected in {year}: {signature} != {camera_signature}")
        located, gaps = landmark_records(landmarks, year, viewpoint)
        active_routes = [row for row in routes if active(row, year)]
        brief = {
            "schema_version": "1.0-bandra-video-brief",
            "year": year,
            "camera": signature,
            "geometry_control": str(manifest_path.parent / f"bandra-aerial-{year}_combined_control.png"),
            "located_landmarks": located,
            "unlocated_landmarks": gaps,
            "active_routes": active_routes,
            "settlements": settlement_instruction(year, settlements),
            "image_rule": "Create one realistic oblique aerial historical view from the supplied geometry control. Preserve camera, coastline, hill positions, creek, islands and horizon exactly. No labels. Do not add an unregistered landmark or place an unlocated landmark by visual guesswork.",
        }
        (output / f"bandra-{year}-scene-brief.json").write_text(json.dumps(brief, indent=2) + "\n", encoding="utf-8")
        (output / f"bandra-{year}-scene-brief.md").write_text(markdown(brief), encoding="utf-8")
        print(json.dumps({"year": year, "located_landmarks": len(located), "unlocated_landmarks": len(gaps), "routes": len(active_routes)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
