"""Land-use pass L1: dated land cover without a ground change.

Expected behaviour, written before the code:
- a polygon state with landcover_override_class and no surface_override_class
  replaces the land cover inside it, on dry land only;
- water and tidal ground under the polygon keep their cover;
- canopy, density, porosity and seasonality come from the state's attributes,
  with conservative defaults;
- a state with surface_override_class is left to the existing ground-change
  path, and a state without landcover_override_class changes nothing.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest

import geopandas as gpd
from shapely.geometry import box


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_canonical_model", ROOT / "scripts" / "build_canonical_model.py")
builder = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(builder)
CRS = "EPSG:32643"


def frames():
    surface = gpd.GeoDataFrame(
        {"surface_class": ["dry_land", "permanent_water"]},
        geometry=[box(0, 0, 100, 100), box(100, 0, 200, 100)], crs=CRS,
    )
    landcover = gpd.GeoDataFrame(
        {"cover_id": ["C1", "C2"], "primary_class": ["scrub", "mudflat"], "secondary_class": [None, None]},
        geometry=[box(0, 0, 100, 100), box(100, 0, 200, 100)], crs=CRS,
    )
    return surface, landcover


def polygon(feature_id: str):
    # Straddles the dry land (0-100) and the water (100-200).
    return gpd.GeoDataFrame({"feature_id": [feature_id]}, geometry=[box(50, 0, 150, 100)], crs=CRS)


class DatedLandCoverTests(unittest.TestCase):
    def test_replaces_cover_on_dry_land_only(self) -> None:
        surface, landcover = frames()
        states = {"landcover:test": {"attributes": {
            "landcover_override_class": "built_up", "landcover_override_canopy_mean_m": 0.0,
            "landcover_override_vegetation_density": "none", "evidence_ids": "T-C1"},
            "evidence_class": "documented", "confidence": "medium"}}
        out = builder.apply_dated_landcover(landcover, surface, polygon("landcover:test"), states, 1932)
        built = out[out.primary_class == "built_up"]
        self.assertAlmostEqual(built.area.sum(), 50 * 100, places=3)
        self.assertAlmostEqual(out[out.primary_class == "scrub"].area.sum(), 50 * 100, places=3)
        self.assertAlmostEqual(out[out.primary_class == "mudflat"].area.sum(), 100 * 100, places=3)
        row = built.iloc[0]
        self.assertEqual(row.evidence_class, "documented")
        self.assertEqual(row.vegetation_density, "none")

    def test_ignores_surface_and_plain_states(self) -> None:
        surface, landcover = frames()
        states = {
            "landcover:test": {"attributes": {"surface_override_class": "dry_land", "landcover_override_class": "built_up"},
                               "evidence_class": "documented", "confidence": "medium"},
        }
        out = builder.apply_dated_landcover(landcover, surface, polygon("landcover:test"), states, 1932)
        self.assertEqual(set(out.primary_class), {"scrub", "mudflat"})
        states = {"landcover:test": {"attributes": {"render_category": "landcover_context"},
                                     "evidence_class": "documented", "confidence": "medium"}}
        out = builder.apply_dated_landcover(landcover, surface, polygon("landcover:test"), states, 1932)
        self.assertEqual(set(out.primary_class), {"scrub", "mudflat"})


if __name__ == "__main__":
    unittest.main()
