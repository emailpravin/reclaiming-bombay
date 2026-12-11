"""Dry ground under documented sites and on rocky shores the 1640 base drowned.

The 1640 environmental base splits land and water on a 30 m bare-earth model,
which cannot resolve small rocky headlands and puts some documented forts and
houses in tidal or creek water. This script reads two rule tables from a
contribution package and writes surface-override features for the builder:

* ``dry_site_rules.csv``: one row per documented feature whose point lies off
  dated dry land. It gets a platform of ``platform_radius_m`` around the point,
  joined to the nearest dry land when ``connect_to_dry_land`` is yes, and
  clipped to today's land when ``clip_to_modern_land`` is yes.
* ``rock_shore_rules.csv``: one row per region (a polygon in
  ``rock_shore_regions.geojson``). Base cells of the listed shore type that lie
  on today's land, outside mapped modern disturbance, become dry land when
  they touch base dry land and are larger than ``min_area_m2``.

Nothing in this script names a place: features, regions and thresholds are
package data. Run:
    sh scripts/qgis_python.sh scripts/build_documented_dry_sites.py --package contributions/<id>
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
from rasterio import features as rfeatures
from rasterio.transform import from_origin
from shapely.geometry import mapping, shape
from shapely.ops import nearest_points, unary_union

ROOT = Path(__file__).resolve().parents[1]
BASE_SNAPSHOT = ROOT / "data" / "build" / "snapshots" / "bombay_1640.gpkg"


def site_platform(site, radius_m, dry, connect=True, modern_land=None):
    """New dry ground for a documented site: a disc, joined to dry land, minus existing dry land."""
    if dry.buffer(1e-6).contains(site):
        return site.buffer(0).difference(site.buffer(0))  # empty
    disc = site.buffer(radius_m)
    platform = disc
    if connect and disc.distance(dry) > 0:
        _, on_dry = nearest_points(site, dry)
        corridor = disc.union(on_dry.buffer(radius_m)).convex_hull
        platform = platform.union(corridor)
    elif connect:
        platform = disc
    if modern_land is not None:
        platform = platform.intersection(modern_land)
        if not platform.buffer(1e-6).contains(site):
            raise ValueError("clipping to modern land removed the documented site")
    return platform.difference(dry)


def rock_shore_to_dry(rocky, modern_land, disturbance, dry, min_area_m2, touch_tolerance_m):
    """Rocky tidal cells on today's land (outside modern disturbance) that touch dry land."""
    candidate = rocky.intersection(modern_land)
    if disturbance is not None and not disturbance.is_empty:
        candidate = candidate.difference(disturbance)
    parts = getattr(candidate, "geoms", [candidate])
    keep = [
        part for part in parts
        if not part.is_empty
        and part.area >= min_area_m2
        and part.distance(dry) <= touch_tolerance_m
    ]
    return unary_union(keep) if keep else candidate.difference(candidate)


def modern_land_polygon(region, crs, resolution_m=5.0):
    """Today's land inside a region, from the OSM coastline (shared with the dated-shoreline script)."""
    spec = importlib.util.spec_from_file_location("dsl", ROOT / "scripts" / "build_dated_shorelines.py")
    dsl = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dsl)
    minx, miny, maxx, maxy = region.buffer(200).bounds
    width = int(np.ceil((maxx - minx) / resolution_m))
    height = int(np.ceil((maxy - miny) / resolution_m))
    transform = from_origin(minx, maxy, resolution_m, resolution_m)
    water = dsl.modern_water((height, width), transform, crs)
    land = (~water).astype(np.uint8)
    polys = [shape(g) for g, v in rfeatures.shapes(land, mask=land == 1, transform=transform) if v == 1]
    return unary_union(polys).intersection(region.buffer(200))


def read_csv(path):
    with open(path, newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def yes(value):
    return str(value).strip().lower() in {"yes", "true", "1"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--snapshot", type=Path, default=BASE_SNAPSHOT)
    args = parser.parse_args()
    package = args.package if args.package.is_absolute() else ROOT / args.package
    prefix = json.loads((package / "manifest.json").read_text())["contribution_id"]
    settings = {row["key"]: row["value"] for row in read_csv(package / "settings.csv")}
    id_prefix = settings["id_prefix"]

    surface = gpd.read_file(args.snapshot, layer="surface_1640")
    crs = surface.crs
    dry = surface.loc[surface.surface_class == "dry_land"].geometry.union_all()
    landmarks = gpd.read_file(args.snapshot, layer="render_landmarks").to_crs(crs)
    disturbance_frame = gpd.read_file(args.snapshot, layer="modern_disturbance").to_crs(crs)
    disturbance = disturbance_frame.geometry.union_all() if len(disturbance_frame) else None

    features_out, states, decisions = [], [], []
    n = 0

    for rule in read_csv(package / "dry_site_rules.csv"):
        row = landmarks.loc[landmarks.feature_id == rule["site_feature_id"]]
        if row.empty:
            raise SystemExit(f"site not in snapshot: {rule['site_feature_id']}")
        site = row.geometry.iloc[0]
        radius = float(rule["platform_radius_m"])
        modern = modern_land_polygon(site.buffer(radius * 6), crs) if yes(rule["clip_to_modern_land"]) else None
        new = site_platform(site, radius, dry, yes(rule["connect_to_dry_land"]), modern)
        if new.is_empty:
            print(f"{rule['site_feature_id']}: already on dry land; nothing added")
            continue
        n += 1
        features_out.append((rule, new, f"{id_prefix}-G{n:03d}"))

    regions = gpd.read_file(package / "rock_shore_regions.geojson").to_crs(crs)
    for rule in read_csv(package / "rock_shore_rules.csv"):
        region = regions.loc[regions.region_id == rule["region_id"]].geometry.union_all()
        rocky = surface.loc[surface.shore_type == rule["shore_type"]].geometry.union_all().intersection(region)
        modern = modern_land_polygon(region, crs)
        new = rock_shore_to_dry(
            rocky, modern, disturbance, dry,
            float(rule["min_area_m2"]), float(rule["touch_tolerance_m"]),
        )
        if new.is_empty:
            print(f"{rule['region_id']}: nothing to add")
            continue
        n += 1
        features_out.append((rule, new, f"{id_prefix}-G{n:03d}"))

    geo = []
    for rule, geom, gid in features_out:
        feature_id = rule["feature_id"]
        geom_wgs = gpd.GeoSeries([geom.buffer(0)], crs=crs).to_crs(4326).iloc[0]
        geo.append({
            "type": "Feature",
            "properties": {
                "feature_id": feature_id, "feature_type": "surface_correction",
                "canonical_name": rule["name"], "external_id": gid, "source_id": rule["source_id"],
                "geometry_role": "surface_override",
                "valid_from": int(rule["valid_from"]) if rule["valid_from"] else None,
                "valid_to": int(rule["valid_to"]) if rule["valid_to"] else None,
                "horizontal_uncertainty_m": float(rule["horizontal_uncertainty_m"]),
                "confidence": rule["confidence"], "preferred_for_model": True,
            },
            "geometry": mapping(geom_wgs),
        })
        attrs = {
            "exception_id": gid, "name": rule["name"],
            "surface_override_class": "dry_land",
            "surface_override_shore_type": rule["shore_type_after"],
            "surface_override_tide_relation": "above_high_water",
            "surface_override_substrate": rule["substrate"],
            "terrain_override_method": rule["terrain_method"],
            "evidence_ids": rule["evidence_ids"],
            "visual_description": rule["note"],
            "area_m2": round(geom.area, 1),
        }
        for key in ("z_low_m", "z_best_m", "z_high_m"):
            if rule.get(key):
                attrs[f"surface_override_{key}"] = float(rule[key])
        states.append({
            "state_id": f"{id_prefix}-ST{len(states)+1:03d}", "feature_id": feature_id,
            "valid_from": rule["valid_from"], "valid_to": rule["valid_to"],
            "description": rule["name"], "status": "present",
            "attributes_json": json.dumps(attrs, ensure_ascii=False),
            "evidence_class": rule["evidence_class"], "confidence": rule["confidence"],
            "model_priority": settings["model_priority"], "model_version": f"{prefix}-0.1",
        })
        print(f"{feature_id}: {geom.area:,.0f} m2 new dry land")

    (package / "features.geojson").write_text(
        json.dumps({"type": "FeatureCollection", "features": geo}, indent=1, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    with open(package / "states.csv", "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(states[0]))
        writer.writeheader()
        writer.writerows(states)


if __name__ == "__main__":
    main()
