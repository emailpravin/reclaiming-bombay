"""Topology check scope (owner decision 2026-12-10, plan step 6 review).

Expected behaviour, written before the code:
- a view's plan-space topology check covers only features in or near its
  frame (field of view plus a margin, or close to the camera): a broken
  causeway behind the camera does not fail the view, the same causeway in
  front of it does;
- the whole-map check still runs when a snapshot is built and is stored in
  the snapshot (`snapshot_topology_audit`), so nothing is lost;
- each view's gate reports whole-map problems outside its scope as a warning.
"""

from __future__ import annotations

import importlib.util
import json
import sqlite3
import subprocess
import sys
from pathlib import Path
import unittest

import geopandas as gpd
from shapely.geometry import LineString, Point, Polygon


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("camera_space_guardrails", ROOT / "scripts" / "42_camera_space_guardrails.py")
camera = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(camera)
CRS = "EPSG:32643"
SNAPSHOT_1850 = ROOT / "data" / "build" / "snapshots" / "bombay_1850.gpkg"


def synthetic():
    land = Polygon([(0, 0), (1000, 0), (1000, 1000), (0, 1000)])
    sea = Polygon([(-5000, -5000), (6000, -5000), (6000, 6000), (-5000, 6000)]).difference(land)
    surface = gpd.GeoDataFrame(
        {"surface_class": ["dry_land", "permanent_water"], "shore_type": ["unknown", None]},
        geometry=[land, sea], crs=CRS,
    )
    # A constructed causeway whose far end stops 400 m short of any land.
    causeway = gpd.GeoDataFrame(
        {"feature_id": ["route:test-causeway"], "surface_override_shore_type": ["constructed_embankment"],
         "surface_override_buffer_m": [7.0], "requires_wet_crossing": [False]},
        geometry=[LineString([(500, 900), (500, 1400)])], crs=CRS,
    )
    empty = gpd.GeoDataFrame({"feature_id": []}, geometry=[], crs=CRS)
    return surface, causeway, empty


def view(x: float, y: float, bearing: float) -> dict:
    return {"origin": Point(x, y), "bearing": bearing, "fov": 60.0, "max_distance_km": 60.0}


class TopologyScopeTests(unittest.TestCase):
    def test_whole_map_audit_fails_on_broken_causeway(self) -> None:
        surface, causeway, empty = synthetic()
        self.assertEqual(camera.plan_space_topology_audit(surface, empty, empty, causeway)["status"], "fail")

    def test_causeway_behind_camera_is_out_of_scope(self) -> None:
        surface, causeway, empty = synthetic()
        vp = view(500, -3000, 180.0)  # south of the land, looking further south
        scope = camera.view_scope_polygon(vp)
        audit = camera.plan_space_topology_audit(
            surface, camera.features_in_scope(empty, scope), camera.features_in_scope(empty, scope),
            camera.features_in_scope(causeway, scope),
        )
        self.assertEqual(audit["status"], "pass")

    def test_causeway_in_front_of_camera_is_checked(self) -> None:
        surface, causeway, empty = synthetic()
        vp = view(500, -3000, 0.0)  # looking north toward the causeway
        scope = camera.view_scope_polygon(vp)
        audit = camera.plan_space_topology_audit(
            surface, camera.features_in_scope(empty, scope), camera.features_in_scope(empty, scope),
            camera.features_in_scope(causeway, scope),
        )
        self.assertEqual(audit["status"], "fail")

    def test_snapshot_stores_whole_map_audit(self) -> None:
        with sqlite3.connect(SNAPSHOT_1850) as database:
            rows = database.execute("SELECT check_type, result FROM snapshot_topology_audit").fetchall()
        self.assertTrue(rows)
        self.assertIn(("summary", "pass"), rows)

    def test_gate_reports_whole_map_check(self) -> None:
        run_root = ROOT / "outputs" / "test-runs" / "topology-scope"
        view_id = "test-topology-mount-mary-1850"
        subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
             "--latitude", "19.0469307", "--longitude", "72.8225061", "--bearing", "102", "--fov", "62",
             "--year", "1850", "--snapshot", str(SNAPSHOT_1850), "--output-root", str(run_root.relative_to(ROOT)),
             "--id", view_id, "--name", view_id], check=True, cwd=ROOT, capture_output=True)
        manifest = json.loads(next((run_root / view_id).glob("*_camera_space_manifest.json")).read_text())
        self.assertIn("scope", manifest["plan_space_topology_audit"])
        subprocess.run([sys.executable, str(ROOT / "scripts" / "audit_view_coverage.py"), "--view-dir", str(run_root / view_id)],
                       check=True, cwd=ROOT, capture_output=True)
        subprocess.run([sys.executable, str(ROOT / "scripts" / "view_gate_record.py"), "--view-dir", str(run_root / view_id),
                        "--no-acceptances"], check=True, cwd=ROOT, capture_output=True)
        record = json.loads(next((run_root / view_id).glob("*_render_record.json")).read_text())
        check = next(c for c in record["pre_generation_gate"]["checks"] if c["check"].startswith("map-wide topology"))
        self.assertEqual(check["result"], "pass")


if __name__ == "__main__":
    unittest.main()
