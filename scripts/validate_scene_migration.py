#!/usr/bin/env python3
"""Compare canonical scene compilation with the preserved pilot benchmarks."""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LEGACY_ROOT = ROOT / "tests" / "fixtures" / "legacy_scene_manifests"
CANONICAL_ROOT = ROOT / "outputs" / "scenes" / "1640"
REPORT = ROOT / "migration" / "scene_migration_report.json"
MODEL = ROOT / "data" / "build" / "historical_model.gpkg"
VIEWPOINTS = ("vp01", "vp02", "vp03")
TARGET_FIELDS = (
    "bearing_true_deg",
    "distance_m",
    "offset_from_centre_deg",
    "screen_zone",
    "apparent_height_deg",
    "apparent_width_deg",
    "visibility_robustness",
    "terrain_visibility",
    "surface_sequence_camera_to_target",
)

# Explicitly reviewed model changes may alter a legacy benchmark without being
# migration regressions. Keep this list narrow and auditable.
ACCEPTED_INTENTIONAL_DIFFERENCES = {
    ("vp01", "BM_LM05", "apparent_height_deg"): (
        "BM031 replaced the generic 5 m Mahim-site best height with a 3 m "
        "minimal-rampart model while retaining the legacy coordinate."
    ),
}


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def project_to_legacy_shape(reference, candidate):
    """Compare old benchmark content while allowing additive canonical fields."""
    if isinstance(reference, dict) and isinstance(candidate, dict):
        return {
            key: project_to_legacy_shape(value, candidate.get(key))
            for key, value in reference.items()
        }
    if isinstance(reference, list) and isinstance(candidate, list):
        return [
            project_to_legacy_shape(value, candidate[index])
            for index, value in enumerate(reference)
            if index < len(candidate)
        ]
    return candidate


def dense_rays_preserve_legacy_profile(
    legacy_rays: list[dict],
    canonical_rays: list[dict],
    control_pixel_step_deg: float,
) -> bool:
    """Require the adaptive fan to preserve the old visual/topological profile.

    The former benchmark used one ray per whole degree. The production fan is
    aligned to control-image pixels, so an exact whole-degree offset will not
    generally be present. Compare the nearest sub-pixel ray instead. Terrain
    skyline angle and the land/water sequence are the stable rendering
    invariants; skyline distance can legitimately jump between two nearly
    equal peaks after a very small bearing change.
    """
    maximum_offset_delta = control_pixel_step_deg / 2.0 + 0.006
    for legacy_ray in legacy_rays:
        legacy_offset = float(legacy_ray["offset_from_centre_deg"])
        canonical_ray = min(
            canonical_rays,
            key=lambda ray: abs(float(ray["offset_from_centre_deg"]) - legacy_offset),
        )
        if abs(float(canonical_ray["offset_from_centre_deg"]) - legacy_offset) > maximum_offset_delta:
            return False
        if abs(
            float(canonical_ray["skyline_elevation_angle_deg"])
            - float(legacy_ray["skyline_elevation_angle_deg"])
        ) > 0.05:
            return False
        if (
            canonical_ray.get("surface_sequence_0_15km")
            != legacy_ray.get("surface_sequence_0_15km")
        ):
            return False
    return True


def main() -> int:
    results = {}
    failures = []
    with sqlite3.connect(MODEL) as database:
        reviewed_render_targets = {
            feature_id
            for feature_id, attributes_json in database.execute(
                """
                SELECT fs.feature_id, fs.attributes_json
                FROM feature_state fs
                JOIN contribution c ON c.contribution_id = fs.contribution_id
                WHERE c.status IN ('reviewed', 'accepted')
                  AND (fs.valid_from IS NULL OR fs.valid_from <= 1640)
                  AND (fs.valid_to IS NULL OR fs.valid_to >= 1640)
                  AND fs.status NOT LIKE 'absent%'
                """
            )
            if json.loads(attributes_json or "{}").get("render_category") == "landmark"
        }
    for viewpoint in VIEWPOINTS:
        legacy_path = LEGACY_ROOT / f"{viewpoint}.json"
        canonical_path = CANONICAL_ROOT / viewpoint / f"{viewpoint}_camera_space_manifest.json"
        legacy = load(legacy_path)
        canonical = load(canonical_path)
        old_targets = {row["target_id"]: row for row in legacy["camera_space_targets_left_to_right"]}
        new_targets = {row["legacy_target_id"]: row for row in canonical["camera_space_targets_left_to_right"]}
        target_ids_match = set(old_targets) == set(new_targets)
        missing_legacy_targets = sorted(set(old_targets) - set(new_targets))
        added_targets = sorted(set(new_targets) - set(old_targets))
        accepted_added_targets = sorted(
            target_id for target_id in added_targets
            if new_targets[target_id]["target_id"] in reviewed_render_targets
        )
        unreviewed_added_targets = sorted(set(added_targets) - set(accepted_added_targets))
        differences = []
        accepted_differences = []
        for target_id in sorted(set(old_targets) & set(new_targets)):
            for field in TARGET_FIELDS:
                if old_targets[target_id][field] != new_targets[target_id][field]:
                    difference = {
                        "target_id": target_id,
                        "field": field,
                        "legacy": old_targets[target_id][field],
                        "canonical": new_targets[target_id][field],
                    }
                    accepted_reason = ACCEPTED_INTENTIONAL_DIFFERENCES.get(
                        (viewpoint, target_id, field)
                    )
                    if accepted_reason:
                        difference["reason"] = accepted_reason
                        accepted_differences.append(difference)
                    else:
                        differences.append(difference)
        control_pixel_step = canonical.get("viewpoint", {}).get(
            "control_pixel_angular_width_deg", -1
        )
        rays_match = dense_rays_preserve_legacy_profile(
            legacy["horizon_and_surface_rays"],
            canonical["horizon_and_surface_rays"],
            control_pixel_step,
        )
        geometry_control = canonical.get("geometry_control", {})
        control_files_exist = all(
            (ROOT / geometry_control.get(key, "__missing__")).exists()
            for key in ("unlabelled_file", "annotated_file")
        )
        required_mask_names = {
            "sky", "permanent_water", "river_or_creek", "intertidal",
            "dry_land", "landmass_index",
        }
        geometry_masks = geometry_control.get("masks", {})
        mask_files_exist = required_mask_names.issubset(geometry_masks) and all(
            (ROOT / geometry_masks[name]).exists() for name in required_mask_names
        )
        geometry_control_files_exist = control_files_exist and mask_files_exist
        viewpoint_contract = canonical.get("viewpoint", {})
        actual_ray_step = viewpoint_contract.get("ray_angle_step_deg", 999)
        control_pixel_step = viewpoint_contract.get("control_pixel_angular_width_deg", -1)
        topology_control_valid = (
            canonical.get("schema_version") == "2.1-camera-space-topology"
            and 0 < actual_ray_step <= 0.25
            and control_pixel_step > 0
            and actual_ray_step <= control_pixel_step + 1e-9
            and bool(canonical.get("derived_landmass_topology", {}).get("observer_component_id"))
            and geometry_control_files_exist
        )
        viewpoint_match = all(
            legacy["viewpoint"][field] == canonical["viewpoint"][field]
            for field in (
                "longitude", "latitude", "camera_ground_elevation_m",
                "bearing_true_deg", "horizontal_fov_deg", "maximum_distance_km",
            )
        )
        passed = (
            not missing_legacy_targets
            and not unreviewed_added_targets
            and not differences
            and rays_match
            and viewpoint_match
            and topology_control_valid
        )
        if not passed:
            failures.append(viewpoint.upper())
        results[viewpoint.upper()] = {
            "passed": passed,
            "legacy_target_count": len(old_targets),
            "canonical_target_count": len(new_targets),
            "target_ids_match": target_ids_match,
            "missing_legacy_targets": missing_legacy_targets,
            "accepted_new_targets": accepted_added_targets,
            "unreviewed_new_targets": unreviewed_added_targets,
            "target_field_differences": differences,
            "accepted_intentional_differences": accepted_differences,
            "terrain_and_surface_profile_match": rays_match,
            "viewpoint_inputs_match": viewpoint_match,
            "topology_control_valid": topology_control_valid,
            "geometry_control_files_exist": geometry_control_files_exist,
            "geometry_mask_files_exist": mask_files_exist,
            "canonical_pre_generation_gate": canonical["pre_generation_gate"]["status"],
        }
    report = {
        "status": "passed" if not failures else "failed",
        "failures": failures,
        "viewpoints": results,
        "comparison_note": "Canonical target IDs intentionally differ; legacy_target_id provides the audited crosswalk. Reviewed model changes are reported separately from regressions.",
    }
    REPORT.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": report["status"], "failures": failures}, indent=2))
    return 0 if not failures else 1


if __name__ == "__main__":
    raise SystemExit(main())
