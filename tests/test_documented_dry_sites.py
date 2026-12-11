"""Tests for scripts/build_documented_dry_sites.py (written before the code).

Synthetic geometry in metres. Dry land is the square x 0-100; sea lies east.
"""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

from shapely.geometry import Point, box

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "dry_sites", ROOT / "scripts" / "build_documented_dry_sites.py"
)
dry_sites = importlib.util.module_from_spec(spec)
spec.loader.exec_module(dry_sites)

DRY = box(0, 0, 100, 100)


class SitePlatformTest(unittest.TestCase):
    def test_site_offshore_gets_connected_platform(self):
        site = Point(160, 50)
        new = dry_sites.site_platform(site, radius_m=20, dry=DRY, connect=True, modern_land=None)
        self.assertTrue(new.buffer(1e-6).contains(site))
        self.assertLess(new.distance(DRY), 1e-6, "platform must touch existing dry land")
        self.assertAlmostEqual(new.intersection(DRY).area, 0.0, places=6, msg="only new land is returned")

    def test_platform_is_clipped_to_modern_land(self):
        site = Point(160, 50)
        modern_land = box(0, 0, 170, 100)
        new = dry_sites.site_platform(site, radius_m=20, dry=DRY, connect=True, modern_land=modern_land)
        self.assertLessEqual(new.bounds[2], 170 + 1e-6)
        self.assertTrue(new.buffer(1e-6).contains(site))

    def test_site_already_on_land_adds_nothing(self):
        new = dry_sites.site_platform(Point(50, 50), radius_m=20, dry=DRY, connect=True, modern_land=None)
        self.assertTrue(new.is_empty)

    def test_clip_that_removes_the_site_is_an_error(self):
        with self.assertRaises(ValueError):
            dry_sites.site_platform(Point(160, 50), radius_m=20, dry=DRY, connect=True, modern_land=box(0, 0, 120, 100))


class RockShoreTest(unittest.TestCase):
    def test_rock_on_modern_land_becomes_dry_except_disturbance_and_islands(self):
        rocky = box(100, 0, 140, 100).union(box(200, 0, 240, 100))  # touching strip, detached reef
        modern_land = box(0, 0, 250, 100)
        disturbance = box(100, 80, 140, 100)  # modern fill: excluded
        new = dry_sites.rock_shore_to_dry(
            rocky, modern_land, disturbance, dry=DRY, min_area_m2=100, touch_tolerance_m=1
        )
        self.assertAlmostEqual(new.area, 40 * 80, delta=1)
        self.assertTrue(new.intersection(box(200, 0, 240, 100)).is_empty, "parts not touching dry land are dropped")
        self.assertTrue(new.intersection(disturbance).area < 1e-6)

    def test_slivers_are_dropped(self):
        rocky = box(100, 0, 101, 100)  # 100 m2
        new = dry_sites.rock_shore_to_dry(
            rocky, box(0, 0, 250, 100), None, dry=DRY, min_area_m2=500, touch_tolerance_m=1
        )
        self.assertTrue(new.is_empty)


if __name__ == "__main__":
    unittest.main()
