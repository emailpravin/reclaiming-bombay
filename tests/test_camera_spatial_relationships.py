"""Generic geometry tests for camera, target and water-edge relationships."""

from __future__ import annotations

import importlib.util
from pathlib import Path
import tempfile
import unittest

import geopandas as gpd
import numpy as np
import rasterio
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely.geometry import LineString, Polygon


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "camera_space_guardrails",
    ROOT / "scripts" / "42_camera_space_guardrails.py",
)
camera = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(camera)


class SpatialRelationshipTests(unittest.TestCase):
    def test_cardinal_direction_boundaries(self) -> None:
        self.assertEqual(camera.cardinal_direction(0), "N")
        self.assertEqual(camera.cardinal_direction(89.9), "E")
        self.assertEqual(camera.cardinal_direction(180), "S")
        self.assertEqual(camera.cardinal_direction(270), "W")
        self.assertEqual(camera.cardinal_direction(359.9), "N")

    def test_signed_camera_offset_wraps_at_north(self) -> None:
        self.assertAlmostEqual(camera.angular_offset(2, 358), 4.0)
        self.assertAlmostEqual(camera.angular_offset(358, 2), -4.0)

    def test_nearest_water_edge_distance_and_direction(self) -> None:
        observer = camera.ll(72.82, 19.05)
        south = camera.ll(72.83, 19.04)
        north = camera.ll(72.83, 19.06)
        edge = LineString([south, north])
        relationship = camera.shoreline_relationship(observer, edge)

        self.assertEqual(relationship["status"], "resolved")
        self.assertGreater(relationship["distance_m"], 900)
        self.assertLess(relationship["distance_m"], 1200)
        self.assertEqual(relationship["cardinal_direction"], "E")
        self.assertAlmostEqual(relationship["bearing_true_deg"], 90.0, delta=2.0)

    def test_point_on_water_edge_is_not_given_false_bearing(self) -> None:
        observer = camera.ll(72.82, 19.05)
        edge = LineString([
            camera.ll(72.82, 19.04),
            camera.ll(72.82, 19.06),
        ])
        relationship = camera.shoreline_relationship(observer, edge)
        self.assertEqual(relationship["status"], "at_water_edge")
        self.assertLessEqual(relationship["distance_m"], 0.5)
        self.assertIsNone(relationship["bearing_true_deg"])

    def test_dated_water_edge_ignores_internal_dry_land_boundaries(self) -> None:
        dry_west = Polygon([(0, 0), (40, 0), (40, 100), (0, 100)])
        dry_overlay = Polygon([(40, 0), (50, 0), (50, 100), (40, 100)])
        wet = Polygon([(100, 0), (200, 0), (200, 100), (100, 100)])
        surface = gpd.GeoDataFrame(
            {
                "surface_class": ["dry_land", "dry_land", "permanent_water"],
                "geometry": [dry_west, dry_overlay, wet],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        edge = camera.dated_water_edge(surface)
        observer = camera.Point(10, 50)
        self.assertAlmostEqual(observer.distance(edge), 90.0)

    def test_water_blocker_does_not_require_terrestrial_landcover(self) -> None:
        target = {
            "principal_blocker": {
                "surface_class": "river_or_creek",
                "landcover_class": "outside_historical_landcover_model",
            }
        }
        self.assertTrue(camera.blocker_environment_resolved(target))

    def test_dry_land_blocker_requires_landcover_context(self) -> None:
        target = {
            "principal_blocker": {
                "surface_class": "dry_land",
                "landcover_class": "outside_historical_landcover_model",
            }
        }
        self.assertFalse(camera.blocker_environment_resolved(target))

    def test_linear_feature_projection_retains_ordered_camera_path(self) -> None:
        origin = camera.ll(72.82, 19.05)
        route = LineString([
            camera.ll(72.835, 19.045),
            camera.ll(72.838, 19.050),
            camera.ll(72.840, 19.055),
        ])
        features = gpd.GeoDataFrame(
            {
                "feature_id": ["route:test"],
                "name": ["test route"],
                "render_category": ["route_context"],
                "surface_override_shore_type": ["constructed_track"],
                "surface_override_buffer_m": [7.0],
                "geometry": [route],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        transform = from_origin(origin.x - 5000, origin.y + 5000, 30, 30)
        terrain = np.full((400, 400), 8.0, dtype="float32")
        profile = {
            "driver": "GTiff",
            "height": terrain.shape[0],
            "width": terrain.shape[1],
            "count": 1,
            "dtype": "float32",
            "crs": "EPSG:32643",
            "transform": transform,
            "nodata": -9999.0,
        }
        viewpoint = {
            "origin": origin,
            "bearing": 90.0,
            "fov": 90.0,
            "ground_z": 20.0,
            "eye_height": 1.65,
        }
        with MemoryFile() as memory:
            with memory.open(**profile) as dataset:
                dataset.write(terrain, 1)
                records = camera.linear_feature_records(viewpoint, features, dataset, terrain)

        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["physical_width_m"], 14.0)
        self.assertEqual(record["surface_override_shore_type"], "constructed_track")
        self.assertGreater(len(record["camera_path"]), 3)
        self.assertNotEqual(
            record["camera_path"][0]["offset_from_centre_deg"],
            record["camera_path"][-1]["offset_from_centre_deg"],
        )
        self.assertTrue(all(
            "elevation_angle_deg" in sample and "distance_m" in sample
            for sample in record["camera_path"]
        ))

    def test_dated_terrain_overrides_restore_raw_land_then_apply_constant(self) -> None:
        transform = from_origin(0, 120, 30, 30)
        corrected = np.full((4, 4), -1.0, dtype="float32")
        raw = np.full((4, 4), 6.0, dtype="float32")
        profile = {
            "driver": "GTiff",
            "height": 4,
            "width": 4,
            "count": 1,
            "dtype": "float32",
            "crs": "EPSG:32643",
            "transform": transform,
            "nodata": -9999.0,
        }
        surface = gpd.GeoDataFrame(
            {
                "surface_id": ["raw-land", "embankment"],
                "terrain_override_method": ["raw_dem", "constant"],
                "z_best_m": [np.nan, 2.5],
                "geometry": [
                    Polygon([(0, 0), (120, 0), (120, 120), (0, 120)]),
                    Polygon([(60, 0), (120, 0), (120, 120), (60, 120)]),
                ],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        with tempfile.NamedTemporaryFile(suffix=".tif") as raw_file:
            with rasterio.open(raw_file.name, "w", **profile) as raw_dataset:
                raw_dataset.write(raw, 1)
            with MemoryFile() as memory:
                with memory.open(**profile) as dataset:
                    dataset.write(corrected, 1)
                    result, audit = camera.apply_dated_terrain_overrides(
                        dataset, corrected, surface, Path(raw_file.name)
                    )

        self.assertTrue(np.all(result[:, :2] == 6.0))
        self.assertTrue(np.all(result[:, 2:] == 2.5))
        self.assertEqual([item["method"] for item in audit], ["raw_dem", "constant"])

    def test_plan_topology_accepts_embankment_between_supported_shores(self) -> None:
        surface = gpd.GeoDataFrame(
            {
                "surface_class": ["dry_land", "river_or_creek", "dry_land"],
                "shore_type": ["natural", "tidal", "natural"],
                "geometry": [
                    Polygon([(0, 0), (100, 0), (100, 100), (0, 100)]),
                    Polygon([(100, 0), (200, 0), (200, 100), (100, 100)]),
                    Polygon([(200, 0), (300, 0), (300, 100), (200, 100)]),
                ],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        route = gpd.GeoDataFrame(
            {
                "feature_id": ["route:test-embankment"],
                "surface_override_shore_type": ["constructed_embankment"],
                "surface_override_buffer_m": [5.0],
                "requires_wet_crossing": [True],
                "geometry": [LineString([(90, 50), (210, 50)])],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        empty_points = gpd.GeoDataFrame(
            {"feature_id": [], "geometry": []}, geometry="geometry", crs="EPSG:32643"
        )
        empty_polygons = gpd.GeoDataFrame(
            {"feature_id": [], "geometry": []}, geometry="geometry", crs="EPSG:32643"
        )

        audit = camera.plan_space_topology_audit(surface, empty_points, empty_polygons, route)

        self.assertEqual(audit["status"], "pass")
        self.assertEqual(audit["route_checks"][0]["wet_crossing_result"], "pass")
        self.assertTrue(all(
            endpoint["result"] == "pass"
            for endpoint in audit["route_checks"][0]["endpoint_support"]
        ))

    def test_plan_topology_rejects_unsupported_embankment_endpoint(self) -> None:
        surface = gpd.GeoDataFrame(
            {
                "surface_class": ["dry_land", "river_or_creek"],
                "shore_type": ["natural", "tidal"],
                "geometry": [
                    Polygon([(0, 0), (100, 0), (100, 100), (0, 100)]),
                    Polygon([(100, 0), (300, 0), (300, 100), (100, 100)]),
                ],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        route = gpd.GeoDataFrame(
            {
                "feature_id": ["route:unsupported-embankment"],
                "surface_override_shore_type": ["constructed_embankment"],
                "surface_override_buffer_m": [5.0],
                "requires_wet_crossing": [True],
                "geometry": [LineString([(90, 50), (250, 50)])],
            },
            geometry="geometry",
            crs="EPSG:32643",
        )
        empty_points = gpd.GeoDataFrame(
            {"feature_id": [], "geometry": []}, geometry="geometry", crs="EPSG:32643"
        )
        empty_polygons = gpd.GeoDataFrame(
            {"feature_id": [], "geometry": []}, geometry="geometry", crs="EPSG:32643"
        )

        audit = camera.plan_space_topology_audit(surface, empty_points, empty_polygons, route)

        self.assertEqual(audit["status"], "fail")
        self.assertEqual(audit["route_checks"][0]["endpoint_support"][1]["result"], "fail")


if __name__ == "__main__":
    unittest.main()
