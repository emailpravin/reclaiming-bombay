"""Dated terrain override 'stretch_crest' and camera ground on corrected terrain.
Written before the code."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import geopandas as gpd
import numpy as np
from rasterio.io import MemoryFile
from rasterio.transform import from_origin
from shapely.geometry import Point, Polygon

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("camera", ROOT / "scripts" / "42_camera_space_guardrails.py")
camera = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(camera)

PROFILE = {"driver": "GTiff", "height": 5, "width": 5, "count": 1, "dtype": "float32",
           "crs": "EPSG:32643", "transform": from_origin(0, 150, 30, 30), "nodata": -9999.0}
HILL = np.array([
    [0, 5, 5, 5, 0],
    [5, 10, 20, 10, 5],
    [5, 20, 32, 20, 5],
    [5, 10, 20, 10, 5],
    [0, 5, 5, 5, 0],
], dtype="float32")


def surface(base=10.0, target=46.0):
    return gpd.GeoDataFrame(
        {"surface_id": ["hill"], "terrain_override_method": ["stretch_crest"],
         "z_low_m": [base], "z_best_m": [target],
         "geometry": [Polygon([(0, 0), (150, 0), (150, 150), (0, 150)])]},
        geometry="geometry", crs="EPSG:32643",
    )


class CrestStretchTest(unittest.TestCase):
    def run_override(self, frame):
        with MemoryFile() as memory:
            with memory.open(**PROFILE) as ds:
                ds.write(HILL, 1)
                return camera.apply_dated_terrain_overrides(ds, HILL.copy(), frame)

    def test_crest_reaches_target_and_base_is_unchanged(self):
        result, audit = self.run_override(surface())
        self.assertAlmostEqual(float(result.max()), 46.0, places=4)
        self.assertTrue(np.all(result[HILL <= 10] == HILL[HILL <= 10]), "ground at or below the base must not move")
        mid = (20 - 10) * (46 - 10) / (32 - 10) + 10
        self.assertAlmostEqual(float(result[1, 2]), mid, places=4)
        self.assertEqual(audit[-1]["method"], "stretch_crest")

    def test_never_lowers_a_crest(self):
        result, _ = self.run_override(surface(target=20.0))
        self.assertTrue(np.all(result >= HILL), "a target below the crest is ignored, not applied")

    def test_camera_ground_follows_corrected_terrain(self):
        result, _ = self.run_override(surface())
        with MemoryFile() as memory:
            with memory.open(**PROFILE) as ds:
                ds.write(HILL, 1)
                vp = {"origin": Point(75, 75), "ground_z": 32.0, "ground_method": camera.DEM_CELL_GROUND_METHOD}
                camera.ground_on_corrected_terrain(vp, ds, result)
        self.assertAlmostEqual(vp["ground_z"], 46.0, places=4)
        self.assertIn("dated terrain", vp["ground_method"])

    def test_explicit_or_water_ground_is_kept(self):
        result, _ = self.run_override(surface())
        with MemoryFile() as memory:
            with memory.open(**PROFILE) as ds:
                ds.write(HILL, 1)
                vp = {"origin": Point(75, 75), "ground_z": 0.0, "ground_method": "water surface (boat camera): mean sea level"}
                camera.ground_on_corrected_terrain(vp, ds, result)
        self.assertEqual(vp["ground_z"], 0.0)


if __name__ == "__main__":
    unittest.main()
