"""Regression checks for the compiled 1850 Bandra–Mahim surface."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import geopandas as gpd


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_1640 = ROOT / "data" / "build" / "snapshots" / "bombay_1640.gpkg"
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"
SPEC = importlib.util.spec_from_file_location(
    "camera_space_guardrails",
    ROOT / "scripts" / "42_camera_space_guardrails.py",
)
camera = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(camera)


def read_layer(path: Path, layer: str) -> gpd.GeoDataFrame:
    return gpd.read_file(path, layer=layer, engine="pyogrio")


class Bombay1850SurfaceRegressionTests(unittest.TestCase):
    def test_1640_surface_schema_remains_compatible(self) -> None:
        surface = read_layer(SNAPSHOT_1640, "surface_1640")
        self.assertNotIn("terrain_override_method", surface.columns)

    def test_1640_landmarks_survive_later_preferred_geometry(self) -> None:
        landmarks = read_layer(SNAPSHOT_1640, "render_landmarks")
        legacy_ids = set(landmarks["legacy_target_id"].dropna())
        self.assertTrue({"BM_LM05", "BM_LM06", "BM_LM07"}.issubset(legacy_ids))

    def test_1850_snapshot_carries_both_land_and_construction_terrain_methods(self) -> None:
        surface = read_layer(SNAPSHOT_1850, "surface_1640")
        methods = set(surface["terrain_override_method"].dropna())
        self.assertEqual(methods, {"raw_dem", "constant"})

    def test_mahim_causeway_passes_compiled_plan_topology(self) -> None:
        surface = read_layer(SNAPSHOT_1850, "surface_1640")
        landmarks = read_layer(SNAPSHOT_1850, "render_landmarks")
        settlements = read_layer(SNAPSHOT_1850, "render_settlements")
        routes = read_layer(SNAPSHOT_1850, "render_linear_features")

        audit = camera.plan_space_topology_audit(
            surface, landmarks, settlements, routes
        )

        causeway = next(
            item for item in audit["route_checks"]
            if item["feature_id"] == "route:mahim-causeway"
        )
        self.assertEqual(audit["status"], "pass")
        self.assertEqual(causeway["wet_crossing_result"], "pass")
        self.assertTrue(all(
            endpoint["result"] == "pass"
            for endpoint in causeway["endpoint_support"]
        ))


if __name__ == "__main__":
    unittest.main()
