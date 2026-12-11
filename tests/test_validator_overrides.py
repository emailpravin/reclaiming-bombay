"""validate_canonical_migration: a dated override may cut the 1640 base, nothing else may change it.
Written before the validator change."""
from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path

import geopandas as gpd
from shapely.geometry import box

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("vcm", ROOT / "scripts" / "validate_canonical_migration.py")
vcm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(vcm)

SOURCE = gpd.GeoDataFrame(
    {"surface_id": ["A", "B"], "surface_class": ["dry_land", "intertidal"]},
    geometry=[box(0, 0, 10, 10), box(10, 0, 20, 10)], crs=32643,
)


def snapshot(base_b, extra_class="dry_land"):
    rows = gpd.GeoDataFrame(
        {"surface_id": ["A", "B", "OVERRIDE-1640-001"], "surface_class": ["dry_land", "intertidal", extra_class],
         "terrain_override_method": [None, None, "raw_dem"]},
        geometry=[box(0, 0, 10, 10), base_b, box(10, 0, 12, 10)], crs=32643,
    )
    return rows


class OverrideAwareComparison(unittest.TestCase):
    def test_base_cut_by_override_passes(self):
        ok, details = vcm.base_matches_outside_overrides(SOURCE, snapshot(box(12, 0, 20, 10)), "surface_id", "OVERRIDE-")
        self.assertTrue(ok, details)
        self.assertEqual(details["override_rows"], 1)

    def test_base_changed_elsewhere_fails(self):
        ok, details = vcm.base_matches_outside_overrides(SOURCE, snapshot(box(12, 0, 19, 10)), "surface_id", "OVERRIDE-")
        self.assertFalse(ok)
        self.assertIn("B", details["changed_ids"])

    def test_attribute_change_fails(self):
        snap = snapshot(box(12, 0, 20, 10))
        snap.loc[snap.surface_id == "A", "surface_class"] = "intertidal"
        ok, details = vcm.base_matches_outside_overrides(SOURCE, snap, "surface_id", "OVERRIDE-")
        self.assertFalse(ok)

    def test_numeric_column_stored_as_text_passes(self):
        source = SOURCE.assign(valid_to=[1700, 1700])
        snap = snapshot(box(12, 0, 20, 10)).assign(valid_to=["1700", "1700", None])
        ok, details = vcm.base_matches_outside_overrides(source, snap, "surface_id", "OVERRIDE-")
        self.assertTrue(ok, details)


if __name__ == "__main__":
    unittest.main()
