"""Compile camera-space guardrails for any Bombay 1640 viewpoint.

This is the mandatory bridge between geographic/map space and an image prompt.
It deliberately does not draw a north-up plan.  Instead it writes:

* a machine-readable camera-space contract;
* a render/rejection checklist; and
* a view-oriented verification plate showing left/right, distance, water/land
  transitions, skyline, target order and apparent scale.

Examples
--------
Compile all benchmark views::

    scripts/qgis_python.sh scripts/42_camera_space_guardrails.py --all

Compile a saved benchmark by its data-layer identifier::

    scripts/qgis_python.sh scripts/42_camera_space_guardrails.py --viewpoint-id VIEWPOINT_ID

Compile an arbitrary point and direction::

    scripts/qgis_python.sh scripts/42_camera_space_guardrails.py \
      --id CUSTOM01 --name "Bandra test" \
      --latitude 19.0600 --longitude 72.8300 --bearing 210 --fov 60

The canonical dated snapshot is the default input. The legacy Stage-1 handoff
and Stage-2 overlay remain available only for migration regression checks.
"""

from __future__ import annotations

import argparse
import csv
from collections import Counter
import colorsys
import json
import math
import re
import sqlite3
import textwrap
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.colors import BoundaryNorm, ListedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import rasterio
from pyproj import Geod, Transformer
from rasterio.features import rasterize
from rasterio.transform import rowcol
from shapely.geometry import Point
from shapely.ops import nearest_points


ROOT = Path(__file__).resolve().parents[1]
CONTRIBUTION = ROOT / "contributions" / "initial-bombay-1640-pilot"
STAGE1_GPKG = CONTRIBUTION / "data" / "stage1_model.gpkg"
STAGE2_GPKG = CONTRIBUTION / "data" / "detailed_pilot.gpkg"
CANONICAL_SNAPSHOT_DIRECTORY = ROOT / "data" / "build" / "snapshots"
DEM_PATH = ROOT / "data" / "base" / "terrain" / "terrain_1640_best_estimate.tif"
RAW_DEM_PATH = ROOT / "data" / "base" / "terrain" / "fabdem_raw_regional.tif"
CANONICAL_OUT_DIRECTORY = ROOT / "outputs" / "scenes"
LEGACY_OUT_ROOT = ROOT / "outputs" / "regression" / "legacy-scene-compiler"
CRS = "EPSG:32643"
GEOD = Geod(ellps="WGS84")
TO_UTM = Transformer.from_crs(4326, 32643, always_xy=True)
TO_LL = Transformer.from_crs(32643, 4326, always_xy=True)
R_EARTH = 6_371_008.8
REFRACTION_EFFECTIVE_RADIUS = 7.0 / 6.0
WATER_CLASSES = {"permanent_water", "river_or_creek"}
INTERTIDAL_CLASSES = {"intertidal"}
LAND_CLASSES = {"dry_land"}


def foundational_context_at_point(
    origin: Point, evidence_layers: dict[str, gpd.GeoDataFrame]
) -> list[dict]:
    """Return reviewed foundational evidence intersecting the camera origin."""
    context = []
    for layer_name, frame in evidence_layers.items():
        if frame.empty:
            continue
        matches = frame.loc[frame.geometry.intersects(origin)]
        relationship = "intersects observer"
        distance_m = 0.0
        if matches.empty:
            distances = frame.geometry.distance(origin)
            nearest_index = distances.idxmin()
            distance_m = float(distances.loc[nearest_index])
            if distance_m > 1000.0:
                continue
            matches = frame.loc[[nearest_index]]
            relationship = "nearest mapped unit"
        row = matches.iloc[0]
        attributes = {
            key: row.get(key)
            for key in ("lithologic", "age", "supergroup", "group_name", "formation", "stratigraphy_new")
            if key in row.index and row.get(key) not in (None, "")
        }
        context.append({
            "layer": layer_name,
            "relationship": relationship,
            "distance_m": round(distance_m, 1),
            "attributes": attributes,
            "source_contribution_id": row.get("source_contribution_id"),
            "rule": "substrate context only; it cannot change dated coastline, land cover or construction",
        })
    return context


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser(description=__doc__)
    selection = p.add_mutually_exclusive_group(required=True)
    selection.add_argument("--all", action="store_true", help="compile every saved benchmark viewpoint")
    selection.add_argument("--viewpoint-id", help="saved benchmark viewpoint ID from the input layer")
    selection.add_argument("--latitude", type=float, help="custom camera latitude")
    p.add_argument("--longitude", type=float, help="custom camera longitude")
    p.add_argument("--bearing", type=float, help="true bearing clockwise from true north")
    p.add_argument("--fov", type=float, default=60.0, help="horizontal field of view in degrees")
    p.add_argument("--pitch", type=float, default=0.0, help="camera pitch in degrees")
    p.add_argument("--max-distance-km", type=float, default=60.0)
    p.add_argument("--id", dest="custom_id", default="CUSTOM01")
    p.add_argument("--name", default="Custom Bombay 1640 viewpoint")
    p.add_argument("--eye-height-m", type=float, default=1.65)
    p.add_argument("--observer-on-water", action="store_true",
                   help="deliberate camera on water (from a boat): eye height is above the water surface (0 m) "
                        "and the landmass check requires the camera to be on water")
    p.add_argument("--camera-ground-elevation-m", type=float)
    p.add_argument("--aspect-ratio", default="4:5 portrait")
    p.add_argument(
        "--ray-angle-step-deg",
        type=float,
        default=0.25,
        help="maximum horizontal angular spacing; the compiler increases density to at least one ray per control-image pixel",
    )
    p.add_argument("--year", type=int, default=1640, help="historical snapshot year")
    p.add_argument(
        "--snapshot",
        type=Path,
        help="canonical dated GeoPackage; defaults to data/build/snapshots/bombay_<year>.gpkg",
    )
    p.add_argument(
        "--calibration",
        type=Path,
        help="optional registered photographic/terrain camera-calibration JSON; recorded as scene provenance",
    )
    p.add_argument("--output-root", type=Path, help="override scene output directory")
    p.add_argument("--legacy-data", action="store_true", help="use the old Stage-1/Stage-2 inputs for regression only")
    p.add_argument(
        "--dem-uncertainty-m",
        type=float,
        default=3.0,
        help="generic vertical uncertainty applied symmetrically to terrain (metres)",
    )
    p.add_argument(
        "--angular-tolerance-deg",
        type=float,
        default=0.05,
        help="generic angular clearance tolerance used for robust visibility classes",
    )
    return p.parse_args()


def safe_slug(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-") or "view"


def display_label(value: str, maximum: int = 24) -> str:
    compact = re.sub(r"\s+", " ", str(value)).strip()
    return compact if len(compact) <= maximum else compact[: maximum - 1].rstrip() + "…"


def optional_text(value, fallback: str = "") -> str:
    """Return clean source text without leaking pandas/GeoPackage NaN values."""
    if value is None:
        return fallback
    if isinstance(value, (float, np.floating)) and math.isnan(float(value)):
        return fallback
    compact = re.sub(r"\s+", " ", str(value)).strip()
    return fallback if not compact or compact.lower() in {"nan", "none", "null"} else compact


def optional_float(value, fallback: float | None = None) -> float | None:
    """Return a finite number without treating an absent measurement as evidence."""
    if value is None:
        return fallback
    try:
        numeric = float(value)
    except (TypeError, ValueError):
        return fallback
    return numeric if math.isfinite(numeric) else fallback


def aspect_ratio_numbers(value: str) -> tuple[float, float]:
    match = re.search(r"(\d+(?:\.\d+)?)\s*:\s*(\d+(?:\.\d+)?)", str(value))
    if not match:
        return 4.0, 3.0
    width, height = float(match.group(1)), float(match.group(2))
    if width <= 0 or height <= 0:
        return 4.0, 3.0
    return width, height


def control_dimensions(aspect_ratio: str) -> tuple[int, int]:
    ratio_w, ratio_h = aspect_ratio_numbers(aspect_ratio)
    if ratio_w >= ratio_h:
        width = 1440
        height = int(round(width * ratio_h / ratio_w))
    else:
        width = 1080
        height = int(round(width * ratio_h / ratio_w))
    return width, height


def derived_landmass_components(dry_land: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Build deterministic connected dry-land components for a dated snapshot.

    These IDs describe topology in the compiled snapshot.  They are deliberately
    neutral and are not substitutes for researched place identities.
    """
    merged = dry_land.geometry.union_all()
    polygons = list(merged.geoms) if hasattr(merged, "geoms") else [merged]
    polygons = [geom for geom in polygons if not geom.is_empty and geom.area > 0]
    polygons.sort(key=lambda geom: (-geom.area, round(geom.centroid.x, 3), round(geom.centroid.y, 3)))
    records = []
    for code, geom in enumerate(polygons, start=1):
        records.append({
            "component_code": code,
            "component_id": f"derived-landmass-{code:03d}",
            "area_km2": round(float(geom.area) / 1_000_000.0, 4),
            "centroid_x": round(float(geom.centroid.x), 2),
            "centroid_y": round(float(geom.centroid.y), 2),
            "geometry": geom,
        })
    return gpd.GeoDataFrame(records, geometry="geometry", crs=dry_land.crs)


def ll(lon: float, lat: float) -> Point:
    return Point(*TO_UTM.transform(lon, lat))


def lonlat(point: Point) -> tuple[float, float]:
    return TO_LL.transform(point.x, point.y)


def bearing_distance(a: Point, b: Point) -> tuple[float, float]:
    lon1, lat1 = lonlat(a)
    lon2, lat2 = lonlat(b)
    az, _, distance = GEOD.inv(lon1, lat1, lon2, lat2)
    return az % 360.0, distance


def angular_offset(bearing: float, centre: float) -> float:
    return ((bearing - centre + 180.0) % 360.0) - 180.0


def cardinal_direction(bearing: float) -> str:
    """Return the principal N/E/S/W direction for a true bearing."""
    names = ("N", "E", "S", "W")
    return names[int(((bearing % 360.0) + 45.0) // 90.0) % 4]


def shoreline_relationship(point: Point, shoreline) -> dict:
    """Measure a point against the nearest reconstructed land-water edge."""
    if shoreline is None or shoreline.is_empty:
        return {
            "status": "unresolved",
            "distance_m": None,
            "bearing_true_deg": None,
            "compass_direction": None,
            "cardinal_direction": None,
            "nearest_edge_longitude": None,
            "nearest_edge_latitude": None,
        }
    edge_point = nearest_points(point, shoreline)[1]
    bearing, distance = bearing_distance(point, edge_point)
    lon, lat = lonlat(edge_point)
    at_edge = distance <= 0.5
    return {
        "status": "at_water_edge" if at_edge else "resolved",
        "distance_m": round(float(distance), 1),
        "bearing_true_deg": None if at_edge else round(float(bearing), 3),
        "compass_direction": "at edge" if at_edge else compass_name(bearing),
        "cardinal_direction": "at edge" if at_edge else cardinal_direction(bearing),
        "nearest_edge_longitude": round(float(lon), 7),
        "nearest_edge_latitude": round(float(lat), 7),
    }


def dated_water_edge(surface: gpd.GeoDataFrame):
    """Return only boundaries belonging to dated wet or intertidal surfaces.

    Dry-land boundaries may also encode tile seams, overlay edges and model
    gaps. Treating all of them as shoreline creates false water distances.
    """
    wet_or_tidal = surface.loc[
        surface.surface_class.isin(WATER_CLASSES | INTERTIDAL_CLASSES)
    ]
    return wet_or_tidal.geometry.union_all().boundary if not wet_or_tidal.empty else None


def apply_dated_terrain_overrides(
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface: gpd.GeoDataFrame,
    raw_dem_path: Path = RAW_DEM_PATH,
) -> tuple[np.ndarray, list[dict]]:
    """Apply dated surface states to the visibility terrain.

    Positive historical land restores raw bare-earth elevation where the base
    historical DEM had previously substituted a water level. Engineered
    surfaces may instead supply an explicit constant height. Constants are
    applied after raw land so a causeway remains above any broader land
    correction. ``stretch_crest`` raises a hill whose recorded height exceeds
    the bare-earth model: ground above ``z_low_m`` is stretched linearly so the
    crest reaches ``z_best_m``; ground at or below the base is not moved and a
    crest is never lowered.
    """
    result = terrain.copy()
    audit = []
    if "terrain_override_method" not in surface.columns:
        return result, audit
    overrides = surface.loc[surface.terrain_override_method.notna()].copy()
    if overrides.empty:
        return result, audit

    raw = None
    if (overrides.terrain_override_method == "raw_dem").any():
        with rasterio.open(raw_dem_path) as raw_ds:
            if raw_ds.shape != ds.shape or raw_ds.transform != ds.transform or raw_ds.crs != ds.crs:
                raise ValueError("Raw DEM is not aligned with the visibility DEM")
            raw = raw_ds.read(1)
            raw_nodata = raw_ds.nodata
        raw_rows = overrides.loc[overrides.terrain_override_method == "raw_dem"]
        mask = rasterize(
            ((geom, 1) for geom in raw_rows.geometry),
            out_shape=result.shape,
            transform=ds.transform,
            fill=0,
            dtype="uint8",
        ).astype(bool)
        valid = mask & np.isfinite(raw)
        if raw_nodata is not None:
            valid &= raw != raw_nodata
        result[valid] = raw[valid]
        audit.append({
            "method": "raw_dem",
            "feature_count": int(len(raw_rows)),
            "cell_count": int(valid.sum()),
        })

    constant_rows = overrides.loc[overrides.terrain_override_method == "constant"]
    for _, row in constant_rows.iterrows():
        if row.get("z_best_m") is None or not math.isfinite(float(row.get("z_best_m"))):
            raise ValueError(f"Constant terrain override lacks z_best_m: {row.get('surface_id')}")
        mask = rasterize(
            [(row.geometry, 1)],
            out_shape=result.shape,
            transform=ds.transform,
            fill=0,
            dtype="uint8",
            all_touched=True,
        ).astype(bool)
        result[mask] = float(row.z_best_m)
        audit.append({
            "method": "constant",
            "surface_id": row.get("surface_id"),
            "z_best_m": float(row.z_best_m),
            "cell_count": int(mask.sum()),
        })
    stretch_rows = overrides.loc[overrides.terrain_override_method == "stretch_crest"]
    for _, row in stretch_rows.iterrows():
        base = float(row.get("z_low_m"))
        target = float(row.get("z_best_m"))
        mask = rasterize(
            [(row.geometry, 1)], out_shape=result.shape, transform=ds.transform,
            fill=0, dtype="uint8",
        ).astype(bool) & np.isfinite(result)
        if not mask.any():
            continue
        crest = float(result[mask].max())
        if crest <= base or target <= crest:
            audit.append({"method": "stretch_crest", "surface_id": row.get("surface_id"),
                          "applied": False, "crest_before_m": crest, "target_m": target})
            continue
        above = mask & (result > base)
        result[above] = base + (result[above] - base) * (target - base) / (crest - base)
        audit.append({"method": "stretch_crest", "surface_id": row.get("surface_id"), "applied": True,
                      "base_m": base, "crest_before_m": crest, "target_m": target,
                      "cell_count": int(above.sum())})
    return result, audit


def plan_space_topology_audit(
    surface: gpd.GeoDataFrame,
    landmarks: gpd.GeoDataFrame,
    settlements: gpd.GeoDataFrame,
    linear_features: gpd.GeoDataFrame,
) -> dict:
    """Check dated plan-space relationships before perspective projection.

    This is deliberately geography-neutral. Features state the relationships
    they require; the audit checks those requirements against the compiled
    dated surface. A north-up map may inform this stage, but never substitutes
    for the later camera-space projection.
    """
    dry = surface.loc[surface.surface_class == "dry_land"]
    wet = surface.loc[surface.surface_class.isin(WATER_CLASSES | INTERTIDAL_CLASSES)]
    if "shore_type" in dry:
        constructed_mask = dry.shore_type.fillna("").astype(str).str.startswith("constructed")
    else:
        constructed_mask = np.zeros(len(dry), dtype=bool)
    nonconstructed_dry = dry.loc[~constructed_mask]
    dry_union = dry.geometry.union_all() if not dry.empty else None
    natural_dry_union = nonconstructed_dry.geometry.union_all() if not nonconstructed_dry.empty else None
    wet_union = wet.geometry.union_all() if not wet.empty else None

    route_checks = []
    hard_failures = []
    for _, row in linear_features.iterrows():
        if row.geometry.is_empty:
            continue
        shore_type = optional_text(row.get("surface_override_shore_type"))
        if shore_type != "constructed_embankment":
            continue
        coords = list(row.geometry.coords)
        endpoint_rows = []
        tolerance = max(30.0, float(row.get("surface_override_buffer_m", 0.0)) * 2.0 + 15.0)
        for label, coord in (("start", coords[0]), ("end", coords[-1])):
            point = Point(coord)
            distance = float(point.distance(natural_dry_union)) if natural_dry_union is not None else float("inf")
            endpoint_rows.append({
                "endpoint": label,
                "distance_to_nonconstructed_dry_land_m": round(distance, 2),
                "tolerance_m": round(tolerance, 2),
                "result": "pass" if distance <= tolerance else "fail",
            })
        requires_wet_crossing = bool(row.get("requires_wet_crossing", False))
        crossing_result = "not_required"
        if requires_wet_crossing:
            crossing_zone = row.geometry.buffer(max(30.0, tolerance))
            wet_area = 0.0 if wet_union is None else float(crossing_zone.intersection(wet_union).area)
            crossing_result = "pass" if wet_area > 0.0 else "fail"
        result = "pass" if all(item["result"] == "pass" for item in endpoint_rows) and crossing_result != "fail" else "fail"
        check = {
            "feature_id": row.get("feature_id"),
            "endpoint_support": endpoint_rows,
            "requires_wet_crossing": requires_wet_crossing,
            "wet_crossing_result": crossing_result,
            "result": result,
        }
        route_checks.append(check)
        if result == "fail":
            hard_failures.append(f"unsupported constructed embankment endpoints or crossing: {row.get('feature_id')}")

    landmark_checks = []
    for _, row in landmarks.iterrows():
        on_dry = bool(dry_union is not None and dry_union.covers(row.geometry))
        landmark_checks.append({"feature_id": row.get("feature_id"), "on_dated_dry_land": on_dry})

    settlement_checks = []
    for _, row in settlements.iterrows():
        dry_fraction = 0.0 if dry_union is None or row.geometry.area <= 0 else float(row.geometry.intersection(dry_union).area / row.geometry.area)
        settlement_checks.append({
            "feature_id": row.get("feature_id"),
            "dry_land_fraction": round(dry_fraction, 4),
            "result": "warning" if dry_fraction < 0.25 else "pass",
        })

    warnings = [
        f"settlement envelope has less than 25% dated dry land: {item['feature_id']}"
        for item in settlement_checks if item["result"] == "warning"
    ]
    return {
        "method": "north-up dated-surface topology QA before camera projection",
        "route_checks": route_checks,
        "landmark_checks": landmark_checks,
        "settlement_checks": settlement_checks,
        "failures": hard_failures,
        "warnings": warnings,
        "status": "fail" if hard_failures else ("warning" if warnings else "pass"),
    }


VIEW_SCOPE_MARGIN_DEG = 10.0
VIEW_SCOPE_NEAR_RADIUS_M = 1000.0


def view_scope_polygon(vp: dict, margin_deg: float = VIEW_SCOPE_MARGIN_DEG,
                       near_radius_m: float = VIEW_SCOPE_NEAR_RADIUS_M):
    """Ground a view can show: its field of view widened by a margin, out to
    the maximum distance, plus a disc round the camera."""
    from shapely.geometry import Polygon as ShapelyPolygon

    origin = vp["origin"]
    radius = float(vp["max_distance_km"]) * 1000.0
    half = float(vp["fov"]) / 2.0 + margin_deg
    bearings = np.linspace(vp["bearing"] - half, vp["bearing"] + half, 64)
    arc = [(origin.x + radius * math.sin(math.radians(b)), origin.y + radius * math.cos(math.radians(b))) for b in bearings]
    return ShapelyPolygon([(origin.x, origin.y), *arc]).union(origin.buffer(near_radius_m))


def features_in_scope(frame: gpd.GeoDataFrame, scope) -> gpd.GeoDataFrame:
    if frame.empty:
        return frame
    return frame.loc[frame.geometry.intersects(scope)]


def screen_zone(offset: float, fov: float) -> str:
    third = fov / 6.0
    if offset < -third:
        return "left"
    if offset > third:
        return "right"
    return "centre"


def visual_scale_budget(width_px: float, height_px: float, terrain_visibility: str) -> dict:
    """Translate angular size into a generic prompt-level detail budget.

    Every in-frame structure remains in the inventory.  The budget controls how
    much architectural information the image model may make legible; it never
    promotes historical importance into visual size.
    """
    if terrain_visibility == "terrain_occluded":
        scale_class = "occluded_recorded"
        instruction = (
            "Keep this structure in the scene inventory but fully hidden behind the calculated terrain; "
            "do not relocate it or create a visible substitute."
        )
    elif height_px < 1.5:
        scale_class = "near_subvisual_trace"
        instruction = (
            "Do not omit it: represent it only as a one-pixel-scale tonal or roofline trace at the locked position; "
            "no readable architectural detail."
        )
    elif height_px < 5.0:
        scale_class = "tiny_accent"
        instruction = (
            "Render it as a tiny distant accent or thin roofline only; no readable doorway, window, façade, tower detail or individual roof tiles."
        )
    elif height_px < 12.0:
        scale_class = "simplified_silhouette"
        instruction = (
            "Render only the simplified period silhouette and dominant light/dark mass; suppress small façade and roof details."
        )
    else:
        scale_class = "recognizable_form"
        instruction = (
            "The period form may be recognizable, but it must remain within the calculated apparent dimensions and may not be enlarged for legibility."
        )
    return {
        "class": scale_class,
        "reference_frame_width_px": 1080,
        "expected_width_px": round(width_px, 2),
        "expected_height_px": round(height_px, 2),
        "maximum_width_px_with_25pct_tolerance": round(max(1.0, width_px * 1.25), 2),
        "maximum_height_px_with_25pct_tolerance": round(max(1.0, height_px * 1.25), 2),
        "instruction": instruction,
    }


def compass_name(bearing: float) -> str:
    names = ["north", "north-northeast", "northeast", "east-northeast", "east", "east-southeast", "southeast", "south-southeast", "south", "south-southwest", "southwest", "west-southwest", "west", "west-northwest", "northwest", "north-northwest"]
    return names[int((bearing % 360.0 + 11.25) // 22.5) % 16]


DEM_CELL_GROUND_METHOD = "exact 30 m Stage-1 DEM cell; supply --camera-ground-elevation-m for a surveyed or corrected summit height"


def ground_on_corrected_terrain(vp: dict, ds: rasterio.DatasetReader, terrain: np.ndarray) -> None:
    """A camera whose ground came from the base DEM cell stands on the dated, corrected terrain."""
    if vp.get("ground_method") != DEM_CELL_GROUND_METHOD:
        return
    r, c = ds.index(vp["origin"].x, vp["origin"].y)
    if not (0 <= r < terrain.shape[0] and 0 <= c < terrain.shape[1]):
        return
    corrected = float(terrain[r, c])
    if np.isfinite(corrected) and corrected != vp["ground_z"]:
        vp["ground_z"] = corrected
        vp["ground_method"] = DEM_CELL_GROUND_METHOD + "; dated terrain overrides applied"


def sample_raster(ds: rasterio.DatasetReader, point: Point) -> float:
    r, c = ds.index(point.x, point.y)
    if not (0 <= r < ds.height and 0 <= c < ds.width):
        return float("nan")
    return float(ds.read(1, window=((r, r + 1), (c, c + 1)))[0, 0])


def ray_samples(
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface_grid: np.ndarray,
    cover_grid: np.ndarray,
    origin: Point,
    bearing: float,
    maximum_distance_m: float,
    step_m: float = 30.0,
) -> dict[str, np.ndarray]:
    distances = np.arange(0.0, maximum_distance_m + step_m, step_m, dtype="float64")
    lon0, lat0 = lonlat(origin)
    lons, lats, _ = GEOD.fwd(
        np.full(distances.shape, lon0),
        np.full(distances.shape, lat0),
        np.full(distances.shape, bearing),
        distances,
    )
    xs, ys = TO_UTM.transform(lons, lats)
    rows, cols = rowcol(ds.transform, xs, ys)
    rows = np.asarray(rows, dtype=int)
    cols = np.asarray(cols, dtype=int)
    valid = (rows >= 0) & (rows < ds.height) & (cols >= 0) & (cols < ds.width)
    z = np.full(distances.shape, np.nan, dtype="float64")
    surf = np.zeros(distances.shape, dtype="int16")
    cover = np.zeros(distances.shape, dtype="int16")
    z[valid] = terrain[rows[valid], cols[valid]]
    surf[valid] = surface_grid[rows[valid], cols[valid]]
    cover[valid] = cover_grid[rows[valid], cols[valid]]
    valid &= z != ds.nodata
    return {
        "distance": distances[valid],
        "x": np.asarray(xs)[valid],
        "y": np.asarray(ys)[valid],
        "z": z[valid],
        "surface": surf[valid],
        "cover": cover[valid],
    }


def collapse_segments(distances: np.ndarray, values: np.ndarray, labels: dict[int, str], max_segments: int = 40) -> list[dict]:
    if not len(values):
        return []
    raw = []
    start = 0
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != values[start]:
            raw.append({
                "from_m": round(float(distances[start]), 1),
                "to_m": round(float(distances[i - 1]), 1),
                "class": labels.get(int(values[start]), "outside_model"),
                "cells": i - start,
            })
            start = i

    # Merge isolated one-cell speckles into a matching neighbour where possible.
    cleaned = []
    for seg in raw:
        if seg["cells"] == 1 and cleaned and cleaned[-1]["class"] == seg["class"]:
            cleaned[-1]["to_m"] = seg["to_m"]
            cleaned[-1]["cells"] += 1
        else:
            cleaned.append(seg)
    for seg in cleaned:
        seg.pop("cells", None)
    return cleaned[:max_segments]


def collapse_surface_landmass_segments(
    distances: np.ndarray,
    surface_values: np.ndarray,
    landmass_values: np.ndarray,
    surface_labels: dict[int, str],
    landmass_labels: dict[int, str],
    max_segments: int = 60,
) -> list[dict]:
    """Collapse a ray while preserving both surface class and dry-land identity."""
    if not len(surface_values):
        return []
    keys = []
    for surface_code, landmass_code in zip(surface_values, landmass_values):
        surface_class = surface_labels.get(int(surface_code), "outside_model")
        component_id = landmass_labels.get(int(landmass_code)) if surface_class == "dry_land" else None
        keys.append((surface_class, component_id))
    output = []
    start = 0
    for i in range(1, len(keys) + 1):
        if i == len(keys) or keys[i] != keys[start]:
            output.append({
                "from_m": round(float(distances[start]), 1),
                "to_m": round(float(distances[i - 1]), 1),
                "class": keys[start][0],
                "landmass_component_id": keys[start][1],
            })
            start = i
    return output[:max_segments]


def landcover_profiles(landcover: gpd.GeoDataFrame) -> dict[str, dict]:
    """Derive vegetation attributes from the supplied landcover records."""
    profiles = {}
    for class_name, rows in landcover.groupby("primary_class", dropna=False):
        porosity_values = [str(x) for x in rows.porosity.dropna() if str(x).strip()]
        density_values = [str(x) for x in rows.vegetation_density.dropna() if str(x).strip()]
        profiles[str(class_name)] = {
            "canopy_mean_m": round(float(rows.canopy_mean_m.dropna().median()), 2) if rows.canopy_mean_m.notna().any() else None,
            "canopy_max_m": round(float(rows.canopy_max_m.dropna().median()), 2) if rows.canopy_max_m.notna().any() else None,
            "porosity": Counter(porosity_values).most_common(1)[0][0] if porosity_values else None,
            "vegetation_density": Counter(density_values).most_common(1)[0][0] if density_values else None,
            "record_count": int(len(rows)),
        }
    return profiles


def blocker_context(
    point: Point,
    surface_class: str,
    cover_class: str,
    ground_z: float,
    local_relief_m: float,
    shoreline,
    historical_areas: gpd.GeoDataFrame,
) -> dict:
    """Describe an occluder only from spatial relationships in supplied layers."""
    shoreline_distance = float(point.distance(shoreline)) if shoreline is not None and not shoreline.is_empty else None
    containing = historical_areas.loc[historical_areas.geometry.covers(point)]
    area = None
    if not containing.empty:
        row = containing.sort_values("area_id").iloc[0]
        area = {
            "area_id": row.area_id,
            "area_name": row.area_name,
            "attribution": "containing research-area polygon; not a landform identification",
        }
    parts = [surface_class.replace("_", " "), f"{cover_class.replace('_', ' ')} cover"]
    if shoreline_distance is not None:
        parts.append(f"{shoreline_distance:.0f} m from the reconstructed dry-land boundary")
    parts.append(f"ground elevation {ground_z:.1f} m")
    parts.append(f"local along-ray relief {local_relief_m:.1f} m")
    if area:
        parts.append(f"inside research area {area['area_name']}")
    return {
        "neutral_description": ", ".join(parts),
        "distance_to_reconstructed_dry_land_boundary_m": round(shoreline_distance, 1) if shoreline_distance is not None else None,
        "research_area": area,
    }


def terrain_visibility(
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface_grid: np.ndarray,
    cover_grid: np.ndarray,
    origin: Point,
    observer_z: float,
    point: Point,
    height_low_m: float,
    height_best_m: float,
    height_high_m: float,
    base_override_m: float | None,
    surface_labels: dict[int, str],
    cover_labels: dict[int, str],
    cover_profiles: dict[str, dict],
    shoreline,
    historical_areas: gpd.GeoDataFrame,
    dem_uncertainty_m: float,
    angular_tolerance_deg: float,
) -> dict:
    bearing, distance = bearing_distance(origin, point)
    ray = ray_samples(ds, terrain, surface_grid, cover_grid, origin, bearing, distance)
    d = ray["distance"]
    z = ray["z"]
    use = (d >= 150.0) & (d <= max(distance - 30.0, 150.0))
    blocker_index = None
    if use.any():
        curvature = d[use] ** 2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        angles = np.degrees(np.arctan2(z[use] - observer_z - curvature, d[use]))
        i = int(np.nanargmax(angles))
        blocker_index = int(np.flatnonzero(use)[i])
        blocker_angle = float(angles[i])
        blocker_distance = float(d[blocker_index])
        blocker_z = float(z[blocker_index])
        blocker_point = Point(float(ray["x"][blocker_index]), float(ray["y"][blocker_index]))
        blocker_surface = surface_labels.get(int(ray["surface"][blocker_index]), "outside_historical_surface_model")
        blocker_cover = cover_labels.get(int(ray["cover"][blocker_index]), "outside_historical_landcover_model")
        lo = max(0, blocker_index - 2)
        hi = min(len(z), blocker_index + 3)
        local_relief = float(np.nanmax(z[lo:hi]) - np.nanmin(z[lo:hi]))
    else:
        blocker_angle = -90.0
        blocker_distance = 0.0
        blocker_z = float("nan")
        blocker_point = None
        blocker_surface = "none"
        blocker_cover = "none"
        local_relief = 0.0
    target_base = sample_raster(ds, point) if base_override_m is None else float(base_override_m)
    curvature_target = distance**2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
    base_angle = math.degrees(math.atan2(target_base - observer_z - curvature_target, max(distance, 1.0)))
    low_top_angle = math.degrees(math.atan2(target_base + height_low_m - observer_z - curvature_target, max(distance, 1.0)))
    best_top_angle = math.degrees(math.atan2(target_base + height_best_m - observer_z - curvature_target, max(distance, 1.0)))
    high_top_angle = math.degrees(math.atan2(target_base + height_high_m - observer_z - curvature_target, max(distance, 1.0)))
    if blocker_index is None or distance < 150.0:
        optimistic_clearance = pessimistic_clearance = best_clearance = 90.0
        robustness = "robustly_visible"
    else:
        curvature_blocker = blocker_distance**2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        optimistic_blocker_angle = math.degrees(math.atan2(blocker_z - dem_uncertainty_m - observer_z - curvature_blocker, blocker_distance))
        pessimistic_blocker_angle = math.degrees(math.atan2(blocker_z + dem_uncertainty_m - observer_z - curvature_blocker, blocker_distance))
        best_clearance = best_top_angle - blocker_angle
        optimistic_clearance = high_top_angle - optimistic_blocker_angle
        pessimistic_clearance = low_top_angle - pessimistic_blocker_angle
        if optimistic_clearance < -angular_tolerance_deg:
            robustness = "robustly_hidden"
        elif pessimistic_clearance > angular_tolerance_deg:
            robustness = "robustly_visible"
        else:
            robustness = "uncertain_or_marginal"

    profile = cover_profiles.get(blocker_cover, {})
    canopy_mean = profile.get("canopy_mean_m")
    canopy_max = profile.get("canopy_max_m")
    vegetation_screening = "not_assessed_no_intervening_blocker"
    canopy_mean_angle = canopy_max_angle = None
    if blocker_index is not None and canopy_mean is not None:
        curvature_blocker = blocker_distance**2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        canopy_mean_angle = math.degrees(math.atan2(blocker_z + canopy_mean - observer_z - curvature_blocker, blocker_distance))
        canopy_max_angle = math.degrees(math.atan2(blocker_z + (canopy_max or canopy_mean) - observer_z - curvature_blocker, blocker_distance))
        if best_top_angle < canopy_mean_angle:
            vegetation_screening = "likely_porous_screening"
        elif best_top_angle < canopy_max_angle:
            vegetation_screening = "possible_porous_screening"
        else:
            vegetation_screening = "below_target_sightline"

    if robustness == "robustly_hidden":
        render_rule = "must not render the full target; at most show an independently justified fragment above the calculated blocker"
    elif robustness == "uncertain_or_marginal":
        render_rule = "may render only a partial or marginal target within the calculated scale envelope"
    elif vegetation_screening in {"likely_porous_screening", "possible_porous_screening"}:
        render_rule = "may render within calculated scale, but filtered or partly interrupted by porous vegetation"
    else:
        render_rule = "may render within the calculated apparent-scale envelope"

    blocker = None
    if blocker_point is not None:
        blocker_lon, blocker_lat = lonlat(blocker_point)
        blocker = {
            "distance_m": round(blocker_distance, 1),
            "longitude": round(blocker_lon, 7),
            "latitude": round(blocker_lat, 7),
            "ground_elevation_m": round(blocker_z, 2),
            "elevation_angle_deg": round(blocker_angle, 4),
            "surface_class": blocker_surface,
            "landcover_class": blocker_cover,
            "landcover_profile_derived_from_class_records": profile or None,
            **blocker_context(blocker_point, blocker_surface, blocker_cover, blocker_z, local_relief, shoreline, historical_areas),
        }
    surface_sequence = collapse_segments(d, ray["surface"], surface_labels)
    surface_transitions = [
        {"distance_m": seg["from_m"], "class": seg["class"]}
        for seg in surface_sequence[1:]
    ]
    shoreline_or_water_transitions = [
        transition for transition in surface_transitions
        if transition["class"] in WATER_CLASSES | INTERTIDAL_CLASSES | LAND_CLASSES
    ]
    return {
        "bearing_true_deg": round(bearing, 3),
        "distance_m": round(distance, 1),
        "target_base_angle_deg": round(base_angle, 4),
        "target_top_angle_deg": round(best_top_angle, 4),
        "target_top_angle_low_deg": round(low_top_angle, 4),
        "target_top_angle_high_deg": round(high_top_angle, 4),
        "maximum_intervening_terrain_angle_deg": round(blocker_angle, 4),
        "principal_blocker_distance_m": round(blocker_distance, 1),
        "principal_blocker": blocker,
        "surface_sequence_camera_to_target": surface_sequence,
        "surface_transition_count": len(surface_transitions),
        "surface_transitions": surface_transitions,
        "shoreline_or_water_transition_count": len(shoreline_or_water_transitions),
        "shoreline_or_water_transitions": shoreline_or_water_transitions,
        "clearance_angles_deg": {
            "best_estimate": round(best_clearance, 4),
            "optimistic": round(optimistic_clearance, 4),
            "pessimistic": round(pessimistic_clearance, 4),
        },
        "visibility_robustness": robustness,
        "terrain_visibility": {
            "robustly_visible": "terrain_visible",
            "uncertain_or_marginal": "terrain_marginal",
            "robustly_hidden": "terrain_occluded",
        }[robustness],
        "vegetation_screening": {
            "status": vegetation_screening,
            "mean_canopy_angle_deg": round(canopy_mean_angle, 4) if canopy_mean_angle is not None else None,
            "maximum_canopy_angle_deg": round(canopy_max_angle, 4) if canopy_max_angle is not None else None,
            "porosity": profile.get("porosity"),
        },
        "render_visibility_rule": render_rule,
    }


def first_water_contract(segments: list[dict]) -> dict:
    first_water = next((s for s in segments if s["class"] in WATER_CLASSES), None)
    first_intertidal = next((s for s in segments if s["class"] in INTERTIDAL_CLASSES), None)
    land_after_water = None
    if first_water:
        land_after_water = next(
            (s for s in segments if s["from_m"] > first_water["to_m"] and s["class"] in LAND_CLASSES),
            None,
        )
    return {
        "first_open_water_from_m": first_water["from_m"] if first_water else None,
        "first_open_water_to_m": first_water["to_m"] if first_water else None,
        "first_intertidal_from_m": first_intertidal["from_m"] if first_intertidal else None,
        "first_land_beyond_water_from_m": land_after_water["from_m"] if land_after_water else None,
    }


def blocker_environment_resolved(target: dict) -> bool:
    """Water and tidal blockers do not require a terrestrial land-cover code."""
    blocker = target.get("principal_blocker")
    if blocker is None:
        return True
    surface_class = blocker.get("surface_class", "outside_historical_surface_model")
    cover_class = blocker.get("landcover_class", "outside_historical_landcover_model")
    if surface_class.startswith("outside_"):
        return False
    if surface_class in WATER_CLASSES | INTERTIDAL_CLASSES:
        return True
    return not cover_class.startswith("outside_")


def camera_scale_contract(horizontal_fov_deg: float) -> dict:
    """Describe the perceptual scale implied by a rectilinear camera."""
    if horizontal_fov_deg <= 65.0:
        intent = "normal_photographic_view"
        warning = None
    elif horizontal_fov_deg <= 90.0:
        intent = "wide_view"
        warning = None
    elif horizontal_fov_deg <= 110.0:
        intent = "broad_panorama"
        warning = "Distant angular features are visibly reduced; review on a large display."
    else:
        intent = "survey_panorama"
        warning = "A flat rectilinear rendering strongly miniaturizes distant terrain; do not use for a natural-scale human view."
    return {
        "projection_model": "rectilinear",
        "perceptual_intent": intent,
        "distant_scale_warning": warning,
        "natural_language_policy": {
            "normal photographic view": "45-65 degrees horizontal unless a registered calibration supersedes it",
            "wide view": "66-90 degrees horizontal",
            "broad panorama": "91-110 degrees horizontal",
            "survey panorama": "greater than 110 degrees horizontal; large-format analytical use",
        },
    }


def rectilinear_screen_x_fraction(offset_deg: float, horizontal_fov_deg: float) -> float:
    """Project a signed bearing offset onto a rectilinear image plane."""
    tangent_half_fov = math.tan(math.radians(horizontal_fov_deg / 2.0))
    return 0.5 + math.tan(math.radians(offset_deg)) / (2.0 * tangent_half_fov)


def rectilinear_ray_offsets(horizontal_fov_deg: float, count: int) -> np.ndarray:
    """Return bearing offsets for equally spaced rectilinear image columns."""
    tangent_half_fov = math.tan(math.radians(horizontal_fov_deg / 2.0))
    image_plane_x = np.linspace(-tangent_half_fov, tangent_half_fov, count)
    return np.degrees(np.arctan(image_plane_x))


def load_viewpoints(args: argparse.Namespace, saved: gpd.GeoDataFrame, ds: rasterio.DatasetReader) -> list[dict]:
    if args.all:
        rows = []
        for _, vp in saved.iterrows():
            rows.append({
                "id": vp.viewpoint_id,
                "name": vp["name"],
                "origin": vp.geometry,
                "bearing": float(vp.bearing_deg),
                "fov": float(vp.horizontal_fov_deg),
                "pitch": float(vp.pitch_deg),
                "max_distance_km": float(vp.maximum_distance_km),
                "ground_z": float(vp.camera_ground_elevation_m),
                "ground_method": vp.camera_ground_method,
                "eye_height": float(vp.eye_height_m),
                "aspect_ratio": vp.output_aspect_ratio,
                "ray_angle_step_deg": args.ray_angle_step_deg,
            })
        return rows
    if args.viewpoint_id:
        hit = saved.loc[saved.viewpoint_id.str.upper() == args.viewpoint_id.upper()]
        if hit.empty:
            raise SystemExit(f"Unknown viewpoint ID: {args.viewpoint_id}")
        vp = hit.iloc[0]
        return [{
            "id": vp.viewpoint_id,
            "name": vp["name"],
            "origin": vp.geometry,
            "bearing": float(vp.bearing_deg),
            "fov": float(vp.horizontal_fov_deg),
            "pitch": float(vp.pitch_deg),
            "max_distance_km": float(vp.maximum_distance_km),
            "ground_z": float(vp.camera_ground_elevation_m),
            "ground_method": vp.camera_ground_method,
            "eye_height": float(vp.eye_height_m),
            "aspect_ratio": vp.output_aspect_ratio,
            "ray_angle_step_deg": args.ray_angle_step_deg,
        }]

    if args.longitude is None or args.bearing is None:
        raise SystemExit("Custom viewpoints require --latitude, --longitude and --bearing")
    calibration = None
    if args.calibration:
        calibration_path = args.calibration if args.calibration.is_absolute() else ROOT / args.calibration
        calibration = json.loads(calibration_path.read_text(encoding="utf-8"))
        calibration = {
            "calibration_id": calibration["calibration_id"],
            "schema_version": calibration["schema_version"],
            "record_path": str(calibration_path.relative_to(ROOT)) if calibration_path.is_relative_to(ROOT) else str(calibration_path),
            "status": calibration["status"],
            "terrain_only_use": calibration["use_policy"]["terrain_and_camera_only"],
        }
    origin = ll(args.longitude, args.latitude)
    ground = args.camera_ground_elevation_m
    method = "explicit command-line override"
    if ground is None and args.observer_on_water:
        ground = 0.0
        method = "water surface (boat camera): mean sea level"
    elif ground is None:
        ground = sample_raster(ds, origin)
        method = DEM_CELL_GROUND_METHOD
    return [{
        "id": args.custom_id,
        "name": args.name,
        "origin": origin,
        "bearing": args.bearing % 360.0,
        "fov": args.fov,
        "pitch": args.pitch,
        "max_distance_km": args.max_distance_km,
        "ground_z": float(ground),
        "ground_method": method,
        "eye_height": args.eye_height_m,
        "observer_on_water": bool(args.observer_on_water),
        "aspect_ratio": args.aspect_ratio,
        "ray_angle_step_deg": args.ray_angle_step_deg,
        "camera_calibration": calibration,
    }]


def target_records(
    vp: dict,
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface_grid: np.ndarray,
    cover_grid: np.ndarray,
    landmass_grid: np.ndarray,
    landmass_components: gpd.GeoDataFrame,
    landmarks: gpd.GeoDataFrame,
    settlements: gpd.GeoDataFrame,
    surface_labels: dict[int, str],
    cover_labels: dict[int, str],
    landmass_labels: dict[int, str],
    cover_profiles: dict[str, dict],
    shoreline,
    historical_areas: gpd.GeoDataFrame,
    dem_uncertainty_m: float,
    angular_tolerance_deg: float,
) -> tuple[list[dict], list[dict]]:
    origin = vp["origin"]
    centre = vp["bearing"]
    fov = vp["fov"]
    max_distance = vp["max_distance_km"] * 1000.0
    observer_z = vp["ground_z"] + vp["eye_height"]
    visible = []
    outside_near_frame = []

    for kind, frame in (("landmark", landmarks), ("settlement_zone", settlements)):
        for _, row in frame.iterrows():
            point = row.geometry if kind == "landmark" else row.geometry.representative_point()
            bearing, distance = bearing_distance(origin, point)
            off = angular_offset(bearing, centre)
            minimum_distance = 20.0 if kind == "landmark" else 100.0
            if distance < minimum_distance or distance > max_distance:
                continue
            if abs(off) > fov / 2.0:
                if abs(off) <= fov / 2.0 + 12.0:
                    fallback_name = optional_text(row.get("render_category"), str(row.get("feature_id", "unnamed target"))).replace("_", " ")
                    outside_near_frame.append({"name": optional_text(row.get("name"), fallback_name), "offset_deg": round(off, 2)})
                continue

            if kind == "landmark":
                supplied_dimensions = all(optional_float(row.get(key)) is not None for key in (
                    "height_low_m", "height_best_m", "height_high_m",
                    "footprint_length_m", "footprint_width_m",
                ))
                # Zero is a neutral projection trace, not an invented building
                # dimension. The landmark remains in the inventory while its
                # form is explicitly withheld pending research.
                height_low = optional_float(row.get("height_low_m"), 0.0)
                height_best = optional_float(row.get("height_best_m"), height_low)
                height_high = optional_float(row.get("height_high_m"), height_best)
            else:
                supplied_dimensions = all(optional_float(row.get(key)) is not None for key in (
                    "typical_height_m", "maximum_height_m",
                ))
                height_low = optional_float(row.get("typical_height_m"), 0.0)
                height_best = optional_float(row.get("maximum_height_m"), height_low)
                height_high = height_best
            if kind == "landmark":
                footprint_length = optional_float(row.get("footprint_length_m"), 0.0)
                footprint_width = optional_float(row.get("footprint_width_m"), 0.0)
                width = max(footprint_length, footprint_width)
            else:
                width = 2.0 * math.sqrt(float(row.geometry.area) / math.pi)
            base_override = optional_float(row.get("base_elevation_model_m")) if kind == "landmark" else None
            vis = terrain_visibility(
                ds, terrain, surface_grid, cover_grid, origin, observer_z, point,
                height_low, height_best, height_high, base_override,
                surface_labels, cover_labels, cover_profiles, shoreline,
                historical_areas, dem_uncertainty_m, angular_tolerance_deg,
            )
            target_id = row.get("feature_id") or (row.landmark_id if kind == "landmark" else row.settlement_id)
            if kind == "landmark":
                target_name = optional_text(row.get("name"), str(target_id))
                target_description = optional_text(row.get("visual_description"), "No visual description supplied.")
                negative_constraints = optional_text(row.get("negative_constraints"), "No additional negative constraint supplied.")
            else:
                fallback_name = optional_text(row.get("render_category"), str(target_id)).replace("_", " ")
                target_name = optional_text(row.get("name"), fallback_name)
                target_description = optional_text(
                    row.get("visual_notes"),
                    optional_text(row.get("activities"), "No settlement or activity-zone description supplied."),
                )
                negative_constraints = optional_text(
                    row.get("negative_constraints"),
                    "Do not fill the uncertainty envelope uniformly; keep fields and trees between irregular compounds.",
                )
            rec = {
                "target_type": kind,
                "target_id": target_id,
                "dimension_status": "supplied" if supplied_dimensions else "unknown_retained_as_zero_scale_trace",
                "legacy_target_id": row.get("legacy_target_id") or (
                    row.get("landmark_id", target_id) if kind == "landmark" else row.get("settlement_id", target_id)
                ),
                "name": target_name,
                "target_landmass_component_id": None,
                "target_landmass_assignment": None,
                **vis,
                "offset_from_centre_deg": round(off, 3),
                "direction_from_viewpoint": {
                    "bearing_true_deg": round(bearing, 3),
                    "compass": compass_name(bearing),
                    "cardinal": cardinal_direction(bearing),
                },
                "direction_back_to_viewpoint": {
                    "bearing_true_deg": round((bearing + 180.0) % 360.0, 3),
                    "compass": compass_name((bearing + 180.0) % 360.0),
                    "cardinal": cardinal_direction((bearing + 180.0) % 360.0),
                },
                "nearest_water_edge": shoreline_relationship(point, shoreline),
                "screen_zone": screen_zone(off, fov),
                "height_range_m": {"low": height_low, "best": height_best, "high": height_high},
                "apparent_height_deg": round(math.degrees(math.atan2(height_best, max(distance, 1.0))), 4),
                "apparent_width_deg": round(math.degrees(2.0 * math.atan2(width / 2.0, max(distance, 1.0))), 4),
                "description": target_description,
                "negative_constraints": negative_constraints,
                "evidence_ids": row.evidence_ids,
                **evidence_fields(row),
            }
            target_row, target_col = ds.index(point.x, point.y)
            if 0 <= target_row < ds.height and 0 <= target_col < ds.width:
                target_component = landmass_labels.get(int(landmass_grid[target_row, target_col]))
                if target_component:
                    rec["target_landmass_component_id"] = target_component
                    rec["target_landmass_assignment"] = {
                        "method": "containing 30 m dry-land component cell",
                        "distance_to_component_m": 0.0,
                    }
            if rec["target_landmass_component_id"] is None and not landmass_components.empty:
                component_distances = landmass_components.geometry.distance(point)
                nearest_index = component_distances.idxmin()
                nearest_distance = float(component_distances.loc[nearest_index])
                uncertainty = row.get("coordinate_uncertainty_m") if kind == "landmark" else None
                try:
                    uncertainty = float(uncertainty)
                except (TypeError, ValueError):
                    uncertainty = 0.0
                if not math.isfinite(uncertainty):
                    uncertainty = 0.0
                # A shoreline proxy may sit just outside a 30 m reconstructed
                # dry-land cell.  Permit three DEM cells or 2.5 times the
                # registered coordinate uncertainty, whichever is larger, and
                # retain the measured distance in the manifest.
                assignment_tolerance = max(90.0, 2.5 * uncertainty)
                if nearest_distance <= assignment_tolerance:
                    nearest_component = landmass_components.loc[nearest_index]
                    rec["target_landmass_component_id"] = nearest_component.component_id
                    rec["target_landmass_assignment"] = {
                        "method": "nearest dry-land component for a shore or boundary target",
                        "distance_to_component_m": round(nearest_distance, 1),
                        "assignment_tolerance_m": round(assignment_tolerance, 1),
                    }
            rec["expected_screen_x_fraction"] = round(
                rectilinear_screen_x_fraction(off, fov), 4
            )
            reference_focal_px = 1080.0 / (
                2.0 * math.tan(math.radians(fov / 2.0))
            )
            rec["expected_height_pixels_at_1080px_frame_width"] = round(
                2.0 * reference_focal_px
                * math.tan(math.radians(rec["apparent_height_deg"] / 2.0)),
                2,
            )
            rec["expected_width_pixels_at_1080px_frame_width"] = round(
                2.0 * reference_focal_px
                * math.tan(math.radians(rec["apparent_width_deg"] / 2.0)),
                2,
            )
            rec["scale_tolerance"] = "keep apparent linear dimensions within approximately ±20%; never enlarge for legibility"
            if kind == "landmark":
                rec["visual_scale_budget"] = visual_scale_budget(
                    rec["expected_width_pixels_at_1080px_frame_width"],
                    rec["expected_height_pixels_at_1080px_frame_width"],
                    rec["terrain_visibility"],
                )
                rec["coordinate_provenance"] = {
                    "basis": optional_text(row.get("coordinate_basis"), "registered historical-site proxy"),
                    "source_uri": optional_text(row.get("coordinate_source_uri"), "canonical contribution geometry"),
                    "retrieved_on": optional_text(row.get("coordinate_retrieved_on"), "not supplied"),
                    "uncertainty_m": float(row.get("coordinate_uncertainty_m", 100.0)),
                    "verification_status": optional_text(row.get("coordinate_verification_status"), "registered with stated uncertainty"),
                    "notes": optional_text(row.get("coordinate_notes"), "No additional coordinate note supplied."),
                }
            if kind == "settlement_zone":
                # Compound counts are optional evidence, not a required geometry
                # attribute.  A reviewed historical state may deliberately retire an
                # unsupported numeric prior while retaining the settlement envelope.
                # In that case, omit count_range rather than converting NaN to an int
                # or silently reintroducing a hard-coded population estimate.
                count_range = {}
                for key in ("compound_low", "compound_central", "compound_high"):
                    value = row.get(key)
                    try:
                        numeric = float(value)
                    except (TypeError, ValueError):
                        continue
                    if math.isfinite(numeric):
                        count_range[key] = int(numeric)
                if count_range:
                    rec["count_range"] = count_range
            visible.append(rec)
    visible.sort(key=lambda r: (r["offset_from_centre_deg"], r["distance_m"]))
    outside_near_frame.sort(key=lambda r: r["offset_deg"])
    return visible, outside_near_frame


EVIDENCE_CLASSES = {"documented", "strongly_inferred", "plausible", "speculative", "lead"}
NATURAL_SURFACE_PALETTE = ROOT / "config" / "natural_surface_palette.csv"


def natural_surface_palette() -> dict[str, dict]:
    """Fixed land-cover colours and meanings, one row per class."""
    if not NATURAL_SURFACE_PALETTE.exists():
        return {}
    with NATURAL_SURFACE_PALETTE.open() as handle:
        return {row["class"]: {"colour": row["colour"].lower(), "meaning": row["meaning"]} for row in csv.DictReader(handle)}


def hex_of(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*[int(v) for v in rgb])


def evidence_fields(row) -> dict:
    """The selected state's evidence, as the dated snapshot records it.

    Missing values stay missing (None) rather than defaulting, so the gate can
    report a feature whose evidence is unknown instead of hiding it.
    """
    def value(name):
        item = row.get(name) if hasattr(row, "get") else getattr(row, name, None)
        if item is None or (isinstance(item, float) and math.isnan(item)):
            return None
        return item

    return {
        "evidence_class": value("evidence_class"),
        "confidence": value("confidence"),
        "state_id": value("state_id"),
        "contribution_id": value("contribution_id"),
        "form_evidence": value("form_evidence"),
    }


def origin_context_records(vp: dict, landmarks: gpd.GeoDataFrame, radius_m: float = 250.0) -> list[dict]:
    """Account for dated landmarks near the observer, including behind-camera ones."""
    records = []
    for _, row in landmarks.iterrows():
        bearing, distance = bearing_distance(vp["origin"], row.geometry)
        if distance > radius_m:
            continue
        offset = angular_offset(bearing, vp["bearing"])
        records.append({
            "feature_id": row.get("feature_id"),
            "name": optional_text(row.get("name"), str(row.get("feature_id", "nearby landmark"))),
            "distance_m": round(distance, 1),
            "bearing_true_deg": round(bearing, 3),
            "offset_from_centre_deg": round(offset, 3),
            "inside_horizontal_frame": abs(offset) <= vp["fov"] / 2.0,
            "frame_relationship": (
                "inside frame"
                if abs(offset) <= vp["fov"] / 2.0
                else ("outside image-left" if offset < 0 else "outside image-right")
            ),
            "description": optional_text(row.get("visual_description"), "No visual description supplied."),
            "negative_constraints": optional_text(row.get("negative_constraints"), "No additional constraint supplied."),
            "coordinate_uncertainty_m": float(row.get("coordinate_uncertainty_m", 100.0)),
        })
    records.sort(key=lambda item: (item["distance_m"], item["offset_from_centre_deg"]))
    return records


def terrain_anchor_records(vp: dict, terrain_anchors: gpd.GeoDataFrame) -> list[dict]:
    """Project supplied terrain-validation points into camera space unchanged."""
    output = []
    for _, row in terrain_anchors.iterrows():
        bearing, distance = bearing_distance(vp["origin"], row.geometry)
        off = angular_offset(bearing, vp["bearing"])
        if distance < 100.0 or distance > vp["max_distance_km"] * 1000.0 or abs(off) > vp["fov"] / 2.0:
            continue
        output.append({
            "anchor_id": row.point_id,
            "name": row["name"],
            "source_label": row["name"],
            "bearing_true_deg": round(bearing, 3),
            "distance_m": round(distance, 1),
            "offset_from_centre_deg": round(off, 3),
            "screen_zone": screen_zone(off, vp["fov"]),
            "best_estimate_ground_z_m": round(float(row.best_estimate_z_m), 2),
            "render_instruction": "terrain-reference point only; render its calculated position and elevation without adding unsupported structures",
        })
    output.sort(key=lambda r: (r["offset_from_centre_deg"], r["distance_m"]))
    return output


def linear_feature_records(
    vp: dict,
    linear_features: gpd.GeoDataFrame,
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
) -> list[dict]:
    """Project complete dated route geometry into camera space.

    Retaining only a route's minimum and maximum horizontal offsets destroys
    its orientation and curvature. Preserve ordered, terrain-height-aware
    samples so the control renderer can draw the actual projected polyline.
    """
    output = []
    for _, row in linear_features.iterrows():
        if row.geometry.is_empty:
            coords = []
        else:
            sample_count = max(2, int(math.ceil(row.geometry.length / 25.0)) + 1)
            coords = [
                row.geometry.interpolate(distance, normalized=True).coords[0]
                for distance in np.linspace(0.0, 1.0, sample_count)
            ]
        samples = []
        for coord in coords:
            point = Point(coord)
            bearing, distance = bearing_distance(vp["origin"], point)
            offset = angular_offset(bearing, vp["bearing"])
            raster_row, raster_col = ds.index(point.x, point.y)
            ground_z = float("nan")
            if 0 <= raster_row < ds.height and 0 <= raster_col < ds.width:
                ground_z = float(terrain[raster_row, raster_col])
                if ds.nodata is not None and ground_z == ds.nodata:
                    ground_z = float("nan")
            curvature = distance**2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
            elevation_angle = (
                math.degrees(math.atan2(
                    ground_z - (vp["ground_z"] + vp["eye_height"]) - curvature,
                    max(distance, 1.0),
                ))
                if math.isfinite(ground_z)
                else None
            )
            samples.append({
                "offset_from_centre_deg": round(offset, 4),
                "bearing_true_deg": round(bearing, 4),
                "distance_m": round(distance, 2),
                "ground_z_m": None if not math.isfinite(ground_z) else round(ground_z, 3),
                "elevation_angle_deg": None if elevation_angle is None else round(elevation_angle, 5),
                "inside_horizontal_frame": abs(offset) <= vp["fov"] / 2.0,
            })
        visible_segments = [
            (left, right)
            for left, right in zip(samples, samples[1:])
            if min(left["offset_from_centre_deg"], right["offset_from_centre_deg"]) <= vp["fov"] / 2.0
            and max(left["offset_from_centre_deg"], right["offset_from_centre_deg"]) >= -vp["fov"] / 2.0
            and left["elevation_angle_deg"] is not None
            and right["elevation_angle_deg"] is not None
        ]
        if not visible_segments:
            continue
        in_frame = [sample for sample in samples if sample["inside_horizontal_frame"]]
        relevant = in_frame or [sample for segment in visible_segments for sample in segment]
        output.append({
            "feature_id": row.get("feature_id"),
            "render_category": optional_text(row.get("render_category"), "linear context"),
            "name": optional_text(row.get("name"), str(row.get("feature_id", "dated linear feature"))),
            "screen_offset_min_deg": round(min(x["offset_from_centre_deg"] for x in relevant), 3),
            "screen_offset_max_deg": round(max(x["offset_from_centre_deg"] for x in relevant), 3),
            "distance_min_m": round(min(x["distance_m"] for x in relevant), 1),
            "distance_max_m": round(max(x["distance_m"] for x in relevant), 1),
            "physical_width_m": round(float(row.get("surface_override_buffer_m", 0.5)) * 2.0, 2),
            "surface_override_shore_type": optional_text(
                row.get("surface_override_shore_type"), "constructed_route"
            ),
            "camera_path": samples,
            "description": optional_text(row.get("visual_description"), "Dated linear landscape feature."),
            "negative_constraints": optional_text(row.get("negative_constraints"), "Do not modernize or widen."),
            "evidence_ids": optional_text(row.get("evidence_ids")),
            **evidence_fields(row),
        })
    output.sort(key=lambda item: (item["screen_offset_min_deg"], item["distance_min_m"]))
    return output


def build_contract(
    vp: dict,
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface_grid: np.ndarray,
    cover_grid: np.ndarray,
    landmass_grid: np.ndarray,
    landmass_components: gpd.GeoDataFrame,
    surface_labels: dict[int, str],
    cover_labels: dict[int, str],
    landmass_labels: dict[int, str],
    landmass_metadata: dict[int, dict],
    landmarks: gpd.GeoDataFrame,
    settlements: gpd.GeoDataFrame,
    linear_features: gpd.GeoDataFrame,
    terrain_anchors: gpd.GeoDataFrame,
    cover_profiles: dict[str, dict],
    shoreline,
    historical_areas: gpd.GeoDataFrame,
    plan_topology_audit: dict,
    dem_uncertainty_m: float,
    angular_tolerance_deg: float,
) -> tuple[dict, dict[str, np.ndarray]]:
    origin = vp["origin"]
    centre = vp["bearing"]
    fov = vp["fov"]
    observer_z = vp["ground_z"] + vp["eye_height"]
    maximum_distance_m = vp["max_distance_km"] * 1000.0
    requested_angular_step = float(vp["ray_angle_step_deg"])
    control_width, _ = control_dimensions(vp["aspect_ratio"])
    control_offsets = rectilinear_ray_offsets(fov, control_width)
    one_pixel_angular_step = float(np.max(np.diff(control_offsets)))
    # Equal image-plane spacing produces variable angular intervals.  Choose
    # enough columns that even the widest central interval stays below the
    # requested maximum, while retaining at least one ray per control pixel.
    tangent_half_fov = math.tan(math.radians(fov / 2.0))
    required_for_requested_step = int(math.ceil(
        2.0 * tangent_half_fov / math.tan(math.radians(requested_angular_step))
    )) + 1
    ray_count = max(control_width, required_for_requested_step)
    offsets = rectilinear_ray_offsets(fov, ray_count)
    angular_step = float(np.max(np.diff(offsets)))
    projection_distances = np.arange(0.0, maximum_distance_m + 30.0, 30.0)
    surface_matrix = np.zeros((len(projection_distances), len(offsets)), dtype=np.int16)
    cover_matrix = np.zeros_like(surface_matrix, dtype=np.int16)
    landmass_matrix = np.zeros_like(surface_matrix, dtype=np.int16)
    elevation_angle_matrix = np.full(surface_matrix.shape, np.nan, dtype="float32")
    horizon_rows = []

    for col, off in enumerate(offsets):
        bearing = (centre + off) % 360.0
        ray = ray_samples(ds, terrain, surface_grid, cover_grid, origin, bearing, maximum_distance_m)
        d = ray["distance"]
        z = ray["z"]
        # All grids use the same 30 m sampling; assign by distance index for safety.
        indices = np.rint(d / 30.0).astype(int)
        good = (indices >= 0) & (indices < len(projection_distances))
        surface_matrix[indices[good], col] = ray["surface"][good]
        rows, cols = rowcol(ds.transform, ray["x"], ray["y"])
        rows = np.asarray(rows, dtype=int)
        cols = np.asarray(cols, dtype=int)
        raster_good = good & (rows >= 0) & (rows < ds.height) & (cols >= 0) & (cols < ds.width)
        cover_matrix[indices[raster_good], col] = cover_grid[rows[raster_good], cols[raster_good]]
        landmass_matrix[indices[raster_good], col] = landmass_grid[rows[raster_good], cols[raster_good]]
        angular_use = good & (d >= 30.0)
        curvature_all = d[angular_use] ** 2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        elevation_angle_matrix[indices[angular_use], col] = np.degrees(
            np.arctan2(z[angular_use] - observer_z - curvature_all, d[angular_use])
        )

        use = d >= 150.0
        curvature = d[use] ** 2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        angles = np.degrees(np.arctan2(z[use] - observer_z - curvature, d[use]))
        i = int(np.nanargmax(angles))
        absolute_i = np.flatnonzero(use)[i]
        near = d <= 15_000.0
        near_indices = np.rint(d[near] / 30.0).astype(int)
        ray_landmasses = landmass_matrix[near_indices, col]
        segments = collapse_surface_landmass_segments(
            d[near], ray["surface"][near], ray_landmasses,
            surface_labels, landmass_labels,
        )
        all_indices = np.rint(d / 30.0).astype(int)
        all_landmasses = landmass_matrix[all_indices, col]
        all_segments = collapse_surface_landmass_segments(
            d, ray["surface"], all_landmasses,
            surface_labels, landmass_labels,
        )
        horizon_rows.append({
            "offset_from_centre_deg": round(float(off), 2),
            "bearing_true_deg": round(float(bearing), 2),
            "skyline_elevation_angle_deg": round(float(angles[i]), 4),
            "skyline_distance_m": round(float(d[absolute_i]), 1),
            "skyline_ground_z_m": round(float(z[absolute_i]), 2),
            "skyline_surface_class": surface_labels.get(int(ray["surface"][absolute_i]), "outside_model"),
            "skyline_landcover_class": cover_labels.get(int(ray["cover"][absolute_i]), "outside_model"),
            "surface_sequence_first_15km": segments,
            "surface_sequence_to_horizon": all_segments,
            "water_contract": first_water_contract(segments),
        })

    targets, near_outside = target_records(
        vp, ds, terrain, surface_grid, cover_grid, landmass_grid, landmass_components, landmarks, settlements,
        surface_labels, cover_labels, landmass_labels, cover_profiles, shoreline, historical_areas,
        dem_uncertainty_m, angular_tolerance_deg,
    )
    anchors = terrain_anchor_records(vp, terrain_anchors)
    dated_linear_features = linear_feature_records(vp, linear_features, ds, terrain)
    origin_context = origin_context_records(vp, landmarks)
    order_constraints = []
    for left, right in zip(targets, targets[1:]):
        if right["offset_from_centre_deg"] - left["offset_from_centre_deg"] >= 0.2:
            order_constraints.append({
                "left_of": left["name"],
                "right_of": right["name"],
                "minimum_angular_separation_deg": round(right["offset_from_centre_deg"] - left["offset_from_centre_deg"], 2),
            })

    representative_rays = {}
    for label, wanted in (("left", -fov / 3.0), ("centre", 0.0), ("right", fov / 3.0)):
        ray = min(horizon_rows, key=lambda r: abs(r["offset_from_centre_deg"] - wanted))
        representative_rays[label] = {
            "screen_offset_deg": ray["offset_from_centre_deg"],
            "bearing_true_deg": ray["bearing_true_deg"],
            "surface_sequence_first_15km": ray["surface_sequence_first_15km"],
            "water_contract": ray["water_contract"],
        }
    snapshot_year = int(vp.get("snapshot_year", 1640))
    must_exclude = [
        f"No buildings, routes, railways, bridges, causeways, seawalls, reclamation or landfill unless the dated {snapshot_year} snapshot explicitly includes them.",
        "No structure or architectural phase whose supplied validity interval begins after the snapshot year.",
        "No church, chapel, mosque, shrine, fort, tower, bastion, monumental gate or other landmark-like structure unless it appears as target_type=landmark in camera_space_targets_left_to_right.",
        "Do not duplicate a named landmark: each target may have at most one architectural depiction at its calculated screen position.",
        "Generic settlement compounds must remain low vernacular domestic or working buildings and must not acquire religious, military or monumental silhouettes.",
        "No uniformly scattered carpet of identical houses.",
        "No opaque wall of vegetation that erases the calculated geography.",
        "No landmark larger than its apparent-angle range permits.",
        "No readable doorway, window, façade or tower detail on a landmark classified as tiny_accent or near_subvisual_trace.",
    ]
    must_exclude.extend([f"Do not pull {x['name']} into the frame; calculated offset is {x['offset_deg']:+.1f}°." for x in near_outside])
    must_exclude.extend([
        f"Do not show nearby origin feature {feature['name']}; it is {feature['frame_relationship']} "
        f"at offset {feature['offset_from_centre_deg']:+.1f}°."
        for feature in origin_context
        if not feature["inside_horizontal_frame"]
    ])

    lon, lat = lonlat(origin)
    origin_row, origin_col = ds.index(origin.x, origin.y)
    observer_landmass_code = int(landmass_grid[origin_row, origin_col]) if (
        0 <= origin_row < ds.height and 0 <= origin_col < ds.width
    ) else 0
    encountered_landmass_codes = sorted(int(code) for code in np.unique(landmass_matrix) if int(code) > 0)
    viewpoint_water_edge = shoreline_relationship(origin, shoreline)
    contract = {
        "schema_version": "2.1-camera-space-topology",
        "snapshot_year": snapshot_year,
        "purpose": "mandatory pre-render geography contract; never substitute a north-up map as the composition reference",
        "viewpoint": {
            "viewpoint_id": vp["id"],
            "name": vp["name"],
            "longitude": round(lon, 7),
            "latitude": round(lat, 7),
            "camera_ground_elevation_m": round(vp["ground_z"], 2),
            "observer_on_water": bool(vp.get("observer_on_water", False)),
            "ground_elevation_method": vp["ground_method"],
            "eye_height_m": round(vp["eye_height"], 2),
            "observer_elevation_m": round(observer_z, 2),
            "bearing_true_deg": round(centre, 2),
            "facing": compass_name(centre),
            "pitch_deg": round(float(vp["pitch"]), 2),
            "horizontal_fov_deg": round(fov, 2),
            "left_edge_true_bearing_deg": round((centre - fov / 2.0) % 360.0, 2),
            "right_edge_true_bearing_deg": round((centre + fov / 2.0) % 360.0, 2),
            "screen_coordinate_rule": "negative offset is image-left; positive offset is image-right",
            "maximum_distance_km": vp["max_distance_km"],
            "output_aspect_ratio": vp["aspect_ratio"],
            "ray_angle_step_deg": angular_step,
            "requested_maximum_ray_angle_step_deg": requested_angular_step,
            "control_pixel_angular_width_deg": one_pixel_angular_step,
            "ray_count": ray_count,
            "camera_scale": camera_scale_contract(fov),
            "camera_calibration": vp.get("camera_calibration"),
        },
        "visibility_model": {
            "terrain": "terrain_1640_best_estimate.tif; 30 m effective resolution",
            "earth_curvature": "applied",
            "refraction": "7/6 effective-earth radius",
            "atmosphere": "constant clear-day baseline; no modern pollution; gradual contrast loss with distance",
            "vegetation": "porous screening; never inserted as a solid DEM wall",
            "dem_vertical_uncertainty_m": dem_uncertainty_m,
            "angular_tolerance_deg": angular_tolerance_deg,
            "classification_method": "target low/best/high height envelope compared with the maximum intervening terrain angle under symmetric DEM uncertainty",
        },
        "viewpoint_spatial_context": {
            "surface_position": "observer point evaluated against the dated surface model",
            "nearest_water_edge": viewpoint_water_edge,
            "camera_bearing": {
                "bearing_true_deg": round(centre, 3),
                "compass": compass_name(centre),
                "cardinal": cardinal_direction(centre),
            },
        },
        "camera_space_targets_left_to_right": targets,
        "origin_context_features": origin_context,
        "dated_linear_features": dated_linear_features,
        "terrain_anchors_left_to_right": anchors,
        "relative_order_constraints": order_constraints,
        "features_just_outside_frame": near_outside,
        "derived_landmass_topology": {
            "method": "connected components of the dated dry_land surface; neutral compiled IDs, not researched place names",
            "observer_component_id": landmass_labels.get(observer_landmass_code),
            "components_encountered_in_view": [landmass_metadata[code] for code in encountered_landmass_codes],
            "rule": "a change of component ID across water is a mandatory topological separation in the rendered view",
        },
        "representative_screen_rays": representative_rays,
        "horizon_and_surface_rays": horizon_rows,
        "full_horizon_coverage": {
            "ray_count": len(horizon_rows),
            "maximum_distance_km": vp["max_distance_km"],
            "surface_sequence_recorded_to_ray_limit": True,
            "skyline_outside_surface_model_count": sum(
                1 for row in horizon_rows
                if row["skyline_surface_class"].startswith("outside")
            ),
            "skyline_outside_landcover_model_count": sum(
                1 for row in horizon_rows
                if row["skyline_landcover_class"].startswith("outside")
            ),
        },
        "render_contract": {
            "must_preserve": [
                "left/right positions are determined only by signed angular offsets",
                "water and land bands follow the per-ray camera-space surface sequences",
                "dry-land component IDs remain separated wherever the dense ray fan records intervening water or intertidal surface",
                "terrain-visible, marginal and occluded targets retain those statuses",
                "apparent landmark scale follows calculated angular height and width",
                "every in-frame landmark remains in the inventory; terrain-visible tiny landmarks remain as tiny accents or traces rather than being omitted or enlarged",
                "dated routes and waterways retain their calculated screen span and historical material character",
                "distant terrain follows the calculated skyline rather than picturesque invention",
            ],
            "must_exclude": must_exclude,
            "reference_policy": {
                "allowed": [
                    "north-up dated source and reconstruction maps for preprocessing and topology QA only",
                    "this camera-space contract, its unlabelled perspective geometry control and its annotated verification plates",
                    "the canonical dated snapshot and its registered historical claims",
                    "historical research claims and textual architectural constraints",
                    "James Wales historical aquatints solely for medium and engraving language",
                ],
                "forbidden": [
                    "north-up plan maps as final image-composition or perspective references",
                    "old or modern photographs previously supplied in the project",
                    "all previous AI paintings and generated reconstructions",
                ],
            },
            "post_generation_policy": {
                "geometry_lock_required": True,
                "compositor": "scripts/44_geometry_locked_compositor.py",
                "minimum_enforcement": "lock every output column to the deterministic GIS skyline",
                "strict_surface_enforcement": "supply dedicated sky, water, intertidal and dry-land texture plates and clip them through the emitted masks",
                "unlocked_render_status": "unreviewed texture source; never publish as the final reconstruction",
            },
        },
        "pre_generation_gate": {
            "checks": [
                {"check": "screen axes resolved", "result": "pass"},
                {"check": "pixel-density rectilinear terrain/surface ray fan compiled", "result": "pass" if len(horizon_rows) == ray_count and angular_step <= requested_angular_step + 1e-9 and ray_count >= control_width else "fail", "expected_minimum": control_width, "observed": len(horizon_rows), "maximum_angular_step_deg": angular_step, "maximum_control_pixel_angular_width_deg": one_pixel_angular_step},
                {"check": "landmass topology resolved",
                 "result": ("pass" if encountered_landmass_codes and (
                     observer_landmass_code == 0 if vp.get("observer_on_water") else observer_landmass_code > 0
                 ) else "fail"),
                 "observer_component_id": landmass_labels.get(observer_landmass_code),
                 "observer_on_water": bool(vp.get("observer_on_water", False)),
                 "observed_component_count": len(encountered_landmass_codes)},
                {"check": "viewpoint distance and direction to nearest water edge resolved", "result": "pass" if viewpoint_water_edge["status"] != "unresolved" and viewpoint_water_edge["distance_m"] is not None else "fail", "relationship": viewpoint_water_edge},
                {"check": "targets converted to signed screen offsets", "result": "pass" if targets else "warning", "observed": len(targets)},
                {"check": "target bearings, compass directions and signed screen offsets agree", "result": "pass" if all(abs(angular_offset(float(x["direction_from_viewpoint"]["bearing_true_deg"]), centre) - float(x["offset_from_centre_deg"])) <= 0.01 for x in targets) else "fail"},
                {"check": "every target has a measured relationship to the nearest water edge", "result": "pass" if all(x["nearest_water_edge"]["status"] != "unresolved" and x["nearest_water_edge"]["distance_m"] is not None for x in targets) else "fail"},
                {"check": "every in-frame target has apparent scale and uncertainty-based visibility", "result": "pass" if all("apparent_height_deg" in x and "visibility_robustness" in x and "clearance_angles_deg" in x for x in targets) else "fail"},
                {"check": "every in-frame landmark carries coordinate provenance", "result": "pass" if all(x["target_type"] != "landmark" or (x.get("coordinate_provenance", {}).get("source_uri") and x.get("coordinate_provenance", {}).get("uncertainty_m", 0) > 0) for x in targets) else "fail"},
                {"check": "every in-frame landmark has a visual scale budget", "result": "pass" if all(x["target_type"] != "landmark" or x.get("visual_scale_budget", {}).get("class") for x in targets) else "fail"},
                {"check": "nearby origin landmarks are explicitly classified inside or outside the frame", "result": "pass", "observed": len(origin_context)},
                {"check": "every intervening blocker has resolved environmental context", "result": "pass" if all(blocker_environment_resolved(x) for x in targets) else "warning"},
                {"check": "earth curvature and refraction applied", "result": "pass"},
                {"check": "plan-space topology audit completed before camera projection", "result": plan_topology_audit["status"], "audit": plan_topology_audit},
                {"check": "dated linear features retain ordered projected paths", "result": "pass" if all(len(x.get("camera_path", [])) >= 2 for x in dated_linear_features) else "fail", "observed": len(dated_linear_features)},
                {"check": "north-up plan limited to preprocessing and topology QA", "result": "pass"},
                {"check": "every in-frame feature carries an evidence class", "result": "pass" if all(x.get("evidence_class") in EVIDENCE_CLASSES for x in targets + dated_linear_features) else "fail", "observed": sorted({str(x.get("evidence_class")) for x in targets + dated_linear_features})},
            ],
        },
    }
    contract["plan_space_topology_audit"] = plan_topology_audit
    gate_results = [x["result"] for x in contract["pre_generation_gate"]["checks"]]
    contract["pre_generation_gate"]["status"] = "fail" if "fail" in gate_results else ("warning" if "warning" in gate_results else "pass")
    skyline = np.asarray([r["skyline_elevation_angle_deg"] for r in horizon_rows], dtype=float)
    projection = {
        "offsets": offsets,
        "distances": projection_distances,
        "surface_matrix": surface_matrix,
        "cover_matrix": cover_matrix,
        "landmass_matrix": landmass_matrix,
        "elevation_angle_matrix": elevation_angle_matrix,
        "skyline": skyline,
    }
    return contract, projection


def write_checklist(contract: dict, path: Path) -> None:
    vp = contract["viewpoint"]
    targets = contract["camera_space_targets_left_to_right"]
    lines = [
        f"# {vp['viewpoint_id']} camera-space render guardrails",
        "",
        f"**View:** {vp['name']}",
        "",
        f"- Camera faces **{vp['facing']}**, true bearing **{vp['bearing_true_deg']:.1f}°**.",
        f"- Frame runs from **{vp['left_edge_true_bearing_deg']:.1f}° on image-left** to **{vp['right_edge_true_bearing_deg']:.1f}° on image-right**.",
        f"- Field of view: **{vp['horizontal_fov_deg']:.1f}°**; observer elevation: **{vp['observer_elevation_m']:.2f} m**.",
        "- Never infer screen direction from a north-up map. Negative angular offsets are left; positive offsets are right.",
        f"- Normative unlabelled geography control: `{contract['geometry_control']['unlabelled_file']}`.",
        f"- Annotated QA control: `{contract['geometry_control']['annotated_file']}`.",
        "- Distinct dry-land component colours encode mandatory topological separation; they are not an artistic palette.",
        "",
        "## Targets, locked left to right",
        "",
        "| Target | Offset | Distance | Robustness | Blocker | Vegetation | Render rule |",
        "|---|---:|---:|---|---|---|---|",
    ]
    for t in targets:
        blocker = t["principal_blocker"]
        blocker_text = "none" if blocker is None else f"{blocker['distance_m']/1000:.2f} km; {blocker['ground_elevation_m']:.1f} m; {blocker['neutral_description']}"
        lines.append(
            f"| {t['name']} | {t['offset_from_centre_deg']:+.2f}° | {t['distance_m']/1000:.2f} km | {t['visibility_robustness']} | {blocker_text} | {t['vegetation_screening']['status']} ({t['vegetation_screening']['porosity'] or 'porosity unavailable'}) | {t['render_visibility_rule']} |"
        )
    lines.extend([
        "",
        "## Landmark visual-scale budget",
        "",
        "Every registered landmark remains in the inventory. Tiny targets are retained as accents or traces; they are never enlarged to expose details.",
        "",
        "| Landmark | Scale class | Expected size at 1080 px width | Maximum with tolerance |",
        "|---|---|---:|---:|",
    ])
    for t in targets:
        if t["target_type"] != "landmark":
            continue
        budget = t["visual_scale_budget"]
        lines.append(
            f"| {t['name']} | {budget['class']} | {budget['expected_width_px']:.1f} × {budget['expected_height_px']:.1f} px | "
            f"{budget['maximum_width_px_with_25pct_tolerance']:.1f} × {budget['maximum_height_px_with_25pct_tolerance']:.1f} px |"
        )
    lines.extend(["", "## Supplied terrain-reference points", "", "| Source label | Offset | Distance | Rendering rule |", "|---|---:|---:|---|"])
    for a in contract["terrain_anchors_left_to_right"]:
        lines.append(f"| {a['name']} | {a['offset_from_centre_deg']:+.2f}° | {a['distance_m']/1000:.2f} km | {a['render_instruction']} |")
    lines.extend(["", "## Origin context", ""])
    if contract.get("origin_context_features"):
        for feature in contract["origin_context_features"]:
            lines.append(
                f"- {feature['name']}: {feature['distance_m']:.0f} m away, offset "
                f"{feature['offset_from_centre_deg']:+.1f}°, {feature['frame_relationship']}."
            )
    else:
        lines.append("- No registered dated landmark lies within 250 m of the observer.")
    lines.extend(["", "## Representative land/water rays", ""])
    for side, ray in contract["representative_screen_rays"].items():
        wc = ray["water_contract"]
        water = "no open water in first 15 km" if wc["first_open_water_from_m"] is None else f"open water begins at about {wc['first_open_water_from_m']/1000:.2f} km"
        lines.append(f"- **{side.title()}** ({ray['screen_offset_deg']:+.0f}°, bearing {ray['bearing_true_deg']:.1f}°): {water}.")
    lines.extend(["", "## Reject the image if", ""])
    lines.extend([f"- {x}" for x in contract["render_contract"]["must_exclude"]])
    lines.extend([
        "- Any target is on the wrong side of another target relative to the table above.",
        "- The principal water/land pattern contradicts the camera-space plate.",
        "- A terrain-occluded landmark is shown as fully visible.",
        "- A distant building is enlarged merely to make it legible.",
        "",
        "## Reference rule",
        "",
        "Use the camera-space plate and this checklist for composition. Do not attach a north-up map, an older photograph or a previous AI rendition to image generation.",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def write_visual_prompt(contract: dict, path: Path) -> None:
    """Write a geography-first prompt with a closed, scale-budgeted inventory."""
    vp = contract["viewpoint"]
    targets = contract["camera_space_targets_left_to_right"]
    landmarks = [t for t in targets if t["target_type"] == "landmark"]
    settlements = [t for t in targets if t["target_type"] == "settlement_zone"]
    lines = [
        f"# {vp['viewpoint_id']} controlled visual-generation prompt",
        "",
        f"Reconstruct Bombay in {contract['snapshot_year']} from {vp['name']}, facing {vp['bearing_true_deg']:.1f}° true "
        f"with a {vp['horizontal_fov_deg']:.1f}° horizontal field of view. Negative offsets are image-left; "
        "positive offsets are image-right. Follow the camera-space terrain, shoreline and water rays exactly.",
        f"Use `{contract['geometry_control']['unlabelled_file']}` as the normative flat-colour geometry control, "
        f"`{contract['geometry_control']['natural_surface_file']}` for natural cover, "
        f"`{contract['geometry_control']['dated_construction_file']}` for registered construction, and "
        f"`{contract['geometry_control']['combined_file']}` as the combined QA control. Preserve the projected shoreline, "
        "terrain silhouette, landmass separation and construction positions. Replace control colours with historical materials; "
        "do not copy them as the final palette.",
        "",
        "## Composition hierarchy — geography before named structures",
        "",
        "Build the image in this order: foreground relief; water/land intervals; distant skyline; vegetation and cultivation; "
        "settlement texture; finally the named structures at their calculated sizes. A historically important name is not permission "
        "to enlarge, center, isolate or clarify a distant structure. Preserve the full inventory, but reduce visible detail with distance.",
        "",
        "### Representative water and land intervals",
        "",
    ]
    for side, ray in contract["representative_screen_rays"].items():
        water = ray["water_contract"]
        first_water = water.get("first_open_water_from_m")
        first_land = water.get("first_land_beyond_water_from_m")
        if first_water is None:
            sequence = "no open water within the first 15 km"
        elif first_land is None:
            sequence = f"open water begins about {first_water/1000:.2f} km away and no farther land is sampled within 15 km"
        else:
            sequence = (
                f"open water begins about {first_water/1000:.2f} km away; farther land first returns about "
                f"{first_land/1000:.2f} km away"
            )
        lines.append(
            f"- **{side.title()} of frame** (offset {ray['screen_offset_deg']:+.0f}°, bearing {ray['bearing_true_deg']:.1f}°): {sequence}."
        )
    lines.extend([
        "",
        "### Distant terrain anchors",
        "",
    ])
    if contract.get("foundational_context_at_observer"):
        lines.extend(["", "### Foundational substrate at the observer", ""])
        for item in contract["foundational_context_at_observer"]:
            attributes = ", ".join(f"{key}={value}" for key, value in item["attributes"].items())
            lines.append(
                f"- {item['relationship']} in `{item['layer']}` ({item['distance_m']:.0f} m): {attributes}. "
                "Use only as material and ground-character context; do not alter dated geography."
            )
    if contract["terrain_anchors_left_to_right"]:
        for anchor in contract["terrain_anchors_left_to_right"]:
            lines.append(
                f"- {anchor['name']}: offset {anchor['offset_from_centre_deg']:+.2f}°, "
                f"distance {anchor['distance_m']/1000:.2f} km, mapped ground elevation "
                f"{anchor['best_estimate_ground_z_m']:.1f} m. Treat as terrain only; never enlarge it into picturesque relief."
            )
    else:
        lines.append("- No supplied terrain-reference point lies inside this frame; follow the calculated skyline.")
    lines.extend(["", "### Dated routes and linear works", ""])
    if contract.get("dated_linear_features"):
        for feature in contract["dated_linear_features"]:
            lines.append(
                f"- **{feature['name']}**: spans offsets {feature['screen_offset_min_deg']:+.2f}° to "
                f"{feature['screen_offset_max_deg']:+.2f}°, at roughly {feature['distance_min_m']/1000:.2f}–"
                f"{feature['distance_max_m']/1000:.2f} km. {feature['description']} Constraint: "
                f"{feature['negative_constraints']}"
            )
    else:
        lines.append("- No dated route, causeway, canal or other linear work is registered inside this frame.")
    lines.extend(["", "### Observer precinct", ""])
    if contract.get("origin_context_features"):
        for feature in contract["origin_context_features"]:
            lines.append(
                f"- **{feature['name']}**: {feature['distance_m']:.0f} m from the camera, "
                f"offset {feature['offset_from_centre_deg']:+.1f}°, {feature['frame_relationship']}. "
                f"{feature['description']} Constraint: {feature['negative_constraints']}"
            )
    else:
        lines.append("- No registered dated landmark lies within 250 m of the observer.")
    lines.extend([
        "",
        "## Closed landmark inventory with mandatory visual-scale budgets",
        "",
        "Render every terrain-visible or marginal landmark below exactly once. A near-subvisual landmark must remain as a tiny trace, "
        "not disappear and not become legible. An occluded landmark remains recorded here but hidden by its blocker; never move it into view.",
        "",
    ])
    if landmarks:
        for t in landmarks:
            budget = t["visual_scale_budget"]
            observer_component = contract["derived_landmass_topology"]["observer_component_id"]
            target_component = t.get("target_landmass_component_id")
            if target_component is None:
                topology_text = "target is not on a resolved dry-land component"
            elif target_component == observer_component:
                topology_text = f"target belongs to the observer's dry-land component ({target_component})"
            else:
                topology_text = f"target belongs to a distinct dry-land component ({target_component})"
            entry = (
                f"- **{t['name']}** — **{budget['class']}**: offset {t['offset_from_centre_deg']:+.2f}°, "
                f"screen x {100*t['expected_screen_x_fraction']:.1f}%, distance {t['distance_m']/1000:.2f} km. "
                f"Topology: {topology_text}. "
                f"At a 1080-pixel-wide frame expect about {budget['expected_width_px']:.1f} × "
                f"{budget['expected_height_px']:.1f} px; never exceed {budget['maximum_width_px_with_25pct_tolerance']:.1f} × "
                f"{budget['maximum_height_px_with_25pct_tolerance']:.1f} px. {t['render_visibility_rule']} "
                f"{budget['instruction']}"
            )
            if budget["class"] in {"recognizable_form", "simplified_silhouette"}:
                entry += f" Period form: {t['description']} Constraint: {t['negative_constraints']}"
            else:
                entry += " Preserve its registered identity and position without exposing architectural details that the calculated scale cannot support."
            lines.append(entry)
    else:
        lines.append("- No named landmark is inside this frame. Do not render landmark-like architecture.")
    lines.extend([
        "",
        "## Settlement and activity-zone rule",
        "",
        "Settlement zones may contain only low, irregular vernacular houses, sheds, kitchens, yards, fences and occupational structures. "
        "They must not resemble an additional church, chapel, mosque, shrine, fort, tower, bastion, gatehouse or civic monument.",
    ])
    for t in settlements:
        count = t.get("count_range", {})
        if "compound_low" in count and "compound_high" in count:
            count_instruction = (
                f"compound range {count['compound_low']}–{count['compound_high']}"
            )
        else:
            count_instruction = "compound count not evidence-constrained"
        lines.append(
            f"- {t['name']}: offset {t['offset_from_centre_deg']:+.2f}°, distance {t['distance_m']/1000:.2f} km; "
            f"{count_instruction}; {t['description']}"
        )
    lines.extend([
        "",
        "## Automatic rejection conditions",
        "",
    ])
    lines.extend([f"- {item}" for item in contract["render_contract"]["must_exclude"]])
    lines.extend([
        "- Reject an image that omits a terrain-visible or marginal registered landmark; at very small scale retain it only as the prescribed tonal trace or accent.",
        "- Reject an image that gives a tiny_accent or near_subvisual_trace a readable doorway, window, façade, bell-cote, minaret, bastion or individual roof tiles.",
        "- Reject an image in which the far shore reads as a nearby riverbank when the compiled water interval is measured in kilometres.",
        "- Reject any image containing more landmark-like structures than the closed inventory above.",
        "- Reject any image that changes the locked left-to-right target order.",
        "",
        "Use historical aquatint language only as surface style; it must not alter geography or add picturesque architecture.",
        "",
        "This image-model output is an unlocked texture source, not the final reconstruction. Run it through "
        "`scripts/44_geometry_locked_compositor.py` with this manifest before geographic review or publication.",
        "",
    ])
    path.write_text("\n".join(lines), encoding="utf-8")


def hex_rgb(value: str) -> tuple[int, int, int]:
    value = value.lstrip("#")
    return tuple(int(value[i:i + 2], 16) for i in (0, 2, 4))


def landmass_color(component_code: int, observer_component_code: int) -> str:
    if component_code == observer_component_code:
        return "#b79c61"
    hue = (component_code * 0.61803398875) % 1.0
    red, green, blue = colorsys.hsv_to_rgb(hue, 0.32, 0.68)
    return "#{:02x}{:02x}{:02x}".format(int(red * 255), int(green * 255), int(blue * 255))


def render_geometry_controls(
    contract: dict,
    projection: dict[str, np.ndarray],
    surface_labels: dict[int, str],
    cover_labels: dict[int, str],
    landmass_labels: dict[int, str],
    unlabelled_path: Path,
    annotated_path: Path,
    mask_directory: Path,
    cover_profiles: dict[str, dict] | None = None,
) -> dict:
    """Render an occlusion-aware flat-colour perspective control from GIS rays."""
    width, height = control_dimensions(contract["viewpoint"]["output_aspect_ratio"])

    surface_colors = {
        "outside_historical_surface_model": "#c9c6bd",
        "intertidal": "#9a8a6d",
        "permanent_water": "#588c9b",
        "river_or_creek": "#76a5ae",
    }
    sky_color = "#dce6e8"
    offsets = projection["offsets"]
    angles = projection["elevation_angle_matrix"]
    surfaces = projection["surface_matrix"]
    covers = projection["cover_matrix"]
    landmasses = projection["landmass_matrix"]
    observer_id = contract["derived_landmass_topology"]["observer_component_id"]
    observer_code = next((code for code, label in landmass_labels.items() if label == observer_id), 0)
    encountered_codes = sorted(int(code) for code in np.unique(landmasses) if int(code) > 0)
    component_colors = {code: landmass_color(code, observer_code) for code in encountered_codes}

    canvas = np.empty((height, width, 3), dtype=np.uint8)
    canvas[:, :] = hex_rgb(sky_color)
    # Ground distance (m) of the surface cell painted in each pixel; 0 = sky.
    # Painted in the same far-to-near order as the colours, so it is
    # occlusion-aware. Used by the per-view research audit.
    projection_distances = projection["distances"]
    ground_distance = np.zeros((height, width), dtype=np.uint16)
    horizontal_fov = float(contract["viewpoint"]["horizontal_fov_deg"])
    pitch = float(contract["viewpoint"].get("pitch_deg", 0.0))
    focal_pixels = width / (2.0 * math.tan(math.radians(horizontal_fov / 2.0)))
    ray_edges = np.rint(np.linspace(0, width, len(offsets) + 1)).astype(int)

    for ray_index in range(len(offsets)):
        x0, x1 = int(ray_edges[ray_index]), int(ray_edges[ray_index + 1])
        if x1 <= x0:
            continue
        ray_angles = angles[:, ray_index]
        skyline_y = height - 1
        finite_indices = np.flatnonzero(np.isfinite(ray_angles) & (surfaces[:, ray_index] > 0))
        if len(finite_indices):
            near_index = int(finite_indices[0])
            near_surface = surface_labels.get(int(surfaces[near_index, ray_index]), "outside_historical_surface_model")
            if near_surface == "dry_land":
                near_code = int(landmasses[near_index, ray_index])
                near_color = component_colors.get(near_code, "#9c936b")
            else:
                near_color = surface_colors.get(near_surface, "#c9c6bd")
            skyline_angle = float(np.nanmax(ray_angles[finite_indices]))
            skyline_y = int(math.floor(height / 2.0 - focal_pixels * math.tan(math.radians(skyline_angle - pitch))))
            skyline_y = max(0, min(height - 1, skyline_y))
            canvas[skyline_y:, x0:x1] = hex_rgb(near_color)
            ground_distance[skyline_y:, x0:x1] = min(65535, max(1, int(round(projection_distances[near_index]))))
        for distance_index in range(len(ray_angles) - 2, 0, -1):
            a0 = float(ray_angles[distance_index])
            a1 = float(ray_angles[distance_index + 1])
            if not (math.isfinite(a0) and math.isfinite(a1)):
                continue
            y0 = height / 2.0 - focal_pixels * math.tan(math.radians(a0 - pitch))
            y1 = height / 2.0 - focal_pixels * math.tan(math.radians(a1 - pitch))
            top = max(0, min(height - 1, int(math.floor(min(y0, y1)))))
            bottom = max(0, min(height - 1, int(math.ceil(max(y0, y1)))))
            # Near-field DEM steps can form steep projected faces, but no
            # surface cell may paint above the calculated terrain skyline.
            top = max(top, skyline_y)
            if bottom < top:
                continue
            surface_class = surface_labels.get(int(surfaces[distance_index, ray_index]), "outside_historical_surface_model")
            if surface_class == "dry_land":
                code = int(landmasses[distance_index, ray_index])
                color = component_colors.get(code, "#9c936b")
            else:
                color = surface_colors.get(surface_class, "#c9c6bd")
            canvas[top:bottom + 1, x0:x1] = hex_rgb(color)
            ground_distance[top:bottom + 1, x0:x1] = min(65535, max(1, int(round(projection_distances[distance_index]))))

    image = Image.fromarray(canvas, mode="RGB")
    image.save(unlabelled_path)

    natural_path = unlabelled_path.with_name(
        unlabelled_path.name.replace("_geometry_control.png", "_natural_surface_control.png")
    )
    construction_path = unlabelled_path.with_name(
        unlabelled_path.name.replace("_geometry_control.png", "_dated_construction_control.png")
    )
    combined_path = unlabelled_path.with_name(
        unlabelled_path.name.replace("_geometry_control.png", "_combined_control.png")
    )

    # Land cover is painted on dry and tidal ground (mangrove, salt marsh and
    # mudflat sit on tidal ground); water and sky stay exactly as in the
    # geometry plate. Each class has a fixed colour from the palette file, so
    # the same colour means the same cover in every view.
    palette = natural_surface_palette()
    cover_codes = sorted(int(code) for code in np.unique(covers) if int(code) > 0)
    cover_colors = {}
    unpaletted = []
    for code in cover_codes:
        name = cover_labels.get(code, f"cover_code_{code}")
        if name in palette:
            cover_colors[code] = palette[name]["colour"]
        else:
            cover_colors[code] = landmass_color(code + 97, -1)
            unpaletted.append(name)
    no_cover_color = "#aaa69b"
    cover_index = np.zeros((height, width), dtype=np.int16)

    def natural_color(surface_name: str, cover_code: int) -> tuple[str, int]:
        if surface_name in {"dry_land", "intertidal"} and cover_code > 0:
            return cover_colors[cover_code], cover_code
        if surface_name == "dry_land":
            return no_cover_color, 0
        return surface_colors.get(surface_name, "#c9c6bd"), 0

    natural_canvas = np.empty((height, width, 3), dtype=np.uint8)
    natural_canvas[:, :] = hex_rgb(sky_color)
    for ray_index in range(len(offsets)):
        x0, x1 = int(ray_edges[ray_index]), int(ray_edges[ray_index + 1])
        if x1 <= x0:
            continue
        ray_angles = angles[:, ray_index]
        finite_indices = np.flatnonzero(np.isfinite(ray_angles) & (surfaces[:, ray_index] > 0))
        if not len(finite_indices):
            continue
        skyline_angle = float(np.nanmax(ray_angles[finite_indices]))
        skyline_y = int(math.floor(height / 2.0 - focal_pixels * math.tan(math.radians(skyline_angle - pitch))))
        skyline_y = max(0, min(height - 1, skyline_y))
        near_index = int(finite_indices[0])
        near_surface = surface_labels.get(
            int(surfaces[near_index, ray_index]), "outside_historical_surface_model"
        )
        near_color, near_code = natural_color(near_surface, int(covers[near_index, ray_index]))
        natural_canvas[skyline_y:, x0:x1] = hex_rgb(near_color)
        cover_index[skyline_y:, x0:x1] = near_code
        for distance_index in range(len(ray_angles) - 2, 0, -1):
            a0 = float(ray_angles[distance_index])
            a1 = float(ray_angles[distance_index + 1])
            if not (math.isfinite(a0) and math.isfinite(a1)):
                continue
            y0 = height / 2.0 - focal_pixels * math.tan(math.radians(a0 - pitch))
            y1 = height / 2.0 - focal_pixels * math.tan(math.radians(a1 - pitch))
            top = max(skyline_y, max(0, min(height - 1, int(math.floor(min(y0, y1))))))
            bottom = max(0, min(height - 1, int(math.ceil(max(y0, y1)))))
            if bottom < top:
                continue
            surface_class = surface_labels.get(int(surfaces[distance_index, ray_index]), "outside_historical_surface_model")
            color, code = natural_color(surface_class, int(covers[distance_index, ray_index]))
            natural_canvas[top:bottom + 1, x0:x1] = hex_rgb(color)
            cover_index[top:bottom + 1, x0:x1] = code
    Image.fromarray(natural_canvas, mode="RGB").save(natural_path)

    construction = Image.new("RGB", (width, height), "#f2efe8")
    construction_draw = ImageDraw.Draw(construction)
    combined = image.copy()
    combined_draw = ImageDraw.Draw(combined)

    def screen_x(offset: float) -> int:
        return max(0, min(width - 1, int(round(
            rectilinear_screen_x_fraction(offset, horizontal_fov) * (width - 1)
        ))))

    for feature in contract.get("dated_linear_features", []):
        path = feature.get("camera_path", [])
        feature_colour = (
            "#81512f"
            if feature.get("surface_override_shore_type") == "constructed_embankment"
            else "#b07b42"
        )
        physical_width_m = max(1.0, float(feature.get("physical_width_m", 1.0)))
        for left, right in zip(path, path[1:]):
            if left.get("elevation_angle_deg") is None or right.get("elevation_angle_deg") is None:
                continue
            if min(float(left["offset_from_centre_deg"]), float(right["offset_from_centre_deg"])) > horizontal_fov / 2.0:
                continue
            if max(float(left["offset_from_centre_deg"]), float(right["offset_from_centre_deg"])) < -horizontal_fov / 2.0:
                continue
            points = []
            for sample in (left, right):
                x = screen_x(float(sample["offset_from_centre_deg"]))
                angle = float(sample["elevation_angle_deg"])
                y = int(round(height / 2.0 - focal_pixels * math.tan(math.radians(angle - pitch))))
                points.append((x, max(0, min(height - 1, y))))
            mean_distance = max(1.0, (float(left["distance_m"]) + float(right["distance_m"])) / 2.0)
            projected_width = max(1, min(12, int(round(focal_pixels * physical_width_m / mean_distance))))
            construction_draw.line(points, fill=feature_colour, width=projected_width)
            combined_draw.line(points, fill=feature_colour, width=projected_width)

    for target in contract["camera_space_targets_left_to_right"]:
        x = screen_x(float(target["offset_from_centre_deg"]))
        base_angle = float(target["target_base_angle_deg"])
        top_angle = float(target["target_top_angle_deg"])
        y_base = int(round(height / 2.0 - focal_pixels * math.tan(math.radians(base_angle - pitch))))
        y_top = int(round(height / 2.0 - focal_pixels * math.tan(math.radians(top_angle - pitch))))
        y0, y1 = sorted((max(0, min(height - 1, y_top)), max(0, min(height - 1, y_base))))
        width_px = max(2, int(round(float(target.get("expected_width_pixels_at_1080px_frame_width", 2.0)) * width / 1080.0)))
        half = min(width // 2, width_px // 2)
        box = (max(0, x - half), y0, min(width - 1, x + half), max(y0 + 1, y1))
        color = "#6f3029" if target["target_type"] == "landmark" else "#8b7047"
        construction_draw.rectangle(box, fill=color)
        combined_draw.rectangle(box, fill=color)

    construction.save(construction_path)
    combined.save(combined_path)

    mask_directory.mkdir(parents=True, exist_ok=True)
    mask_files = {}

    def save_mask(name: str, mask: np.ndarray) -> None:
        mask_path = mask_directory / f"{name}.png"
        Image.fromarray((mask.astype(np.uint8) * 255), mode="L").save(mask_path)
        mask_files[name] = str(mask_path.relative_to(ROOT))

    save_mask("sky", np.all(canvas == hex_rgb(sky_color), axis=2))
    for surface_name, color in surface_colors.items():
        save_mask(surface_name, np.all(canvas == hex_rgb(color), axis=2))
    dry_land_mask = np.zeros((height, width), dtype=bool)
    landmass_index = np.zeros((height, width), dtype=np.uint16)
    for component_code, color in component_colors.items():
        component_mask = np.all(canvas == hex_rgb(color), axis=2)
        dry_land_mask |= component_mask
        landmass_index[component_mask] = component_code
    save_mask("dry_land", dry_land_mask)
    landmass_index_path = mask_directory / "landmass_index.png"
    Image.fromarray(landmass_index).save(landmass_index_path)
    mask_files["landmass_index"] = str(landmass_index_path.relative_to(ROOT))
    legend_entries = []
    total_pixels = float(height * width)
    for code in cover_codes:
        name = cover_labels.get(code, f"cover_code_{code}")
        cover_mask = cover_index == code
        if not cover_mask.any():
            continue
        save_mask(f"cover_{name}", cover_mask)
        profile = (cover_profiles or {}).get(name, {})
        legend_entries.append({
            "kind": "land_cover", "class": name, "colour": cover_colors[code],
            "meaning": palette.get(name, {}).get("meaning", "class not in config/natural_surface_palette.csv"),
            "in_palette": name in palette,
            "frame_share": round(float(cover_mask.sum()) / total_pixels, 6),
            "canopy_mean_m": profile.get("canopy_mean_m"), "canopy_max_m": profile.get("canopy_max_m"),
            "vegetation_density": profile.get("vegetation_density"), "porosity": profile.get("porosity"),
        })
    natural_colours_used = {hex_of(c) for c in np.unique(natural_canvas.reshape(-1, 3), axis=0)}
    for surface_name, colour in [("sky", sky_color), ("dry_land_without_cover", no_cover_color), *surface_colors.items()]:
        if colour.lower() in natural_colours_used:
            legend_entries.append({
                "kind": "surface", "class": surface_name, "colour": colour.lower(),
                "frame_share": round(float(np.all(natural_canvas == hex_rgb(colour), axis=2).sum()) / total_pixels, 6),
            })
    natural_ground = ~np.all(natural_canvas == hex_rgb(sky_color), axis=2)
    for water_name in ("permanent_water", "river_or_creek"):
        natural_ground &= ~np.all(natural_canvas == hex_rgb(surface_colors[water_name]), axis=2)
    legend = {
        "plate": str(natural_path.relative_to(ROOT)),
        "palette_file": "config/natural_surface_palette.csv",
        "rule": "land cover painted on dry and tidal ground; water and sky as in the geometry plate; colours encode class, not final appearance",
        "classes_not_in_palette": unpaletted,
        "ground_without_cover_share": round(float((natural_ground & (cover_index == 0)).sum()) / total_pixels, 6),
        "entries": legend_entries,
    }
    legend_path = natural_path.with_name(natural_path.name.replace("_natural_surface_control.png", "_natural_surface_legend.json"))
    legend_path.write_text(json.dumps(legend, indent=2))
    ground_distance[np.all(canvas == hex_rgb(sky_color), axis=2)] = 0
    ground_distance_path = mask_directory / "ground_distance_m.png"
    Image.fromarray(ground_distance).save(ground_distance_path)
    mask_files["ground_distance_m"] = str(ground_distance_path.relative_to(ROOT))

    annotated = image.copy()
    draw = ImageDraw.Draw(annotated)
    font = ImageFont.load_default()
    for target_index, target in enumerate(contract["camera_space_targets_left_to_right"]):
        x = int(round(float(target["expected_screen_x_fraction"]) * (width - 1)))
        angle = target.get("target_top_angle_deg")
        if angle is None or not math.isfinite(float(angle)):
            angle = float(np.interp(target["offset_from_centre_deg"], offsets, projection["skyline"]))
        y = int(round(height / 2.0 - focal_pixels * math.tan(math.radians(float(angle) - pitch))))
        y = max(16, min(height - 16, y))
        label = display_label(target["name"], 36)
        box = draw.textbbox((0, 0), label, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
        tx = max(2, min(width - tw - 4, x - tw // 2))
        ty = 18 + (target_index % 4) * (th + 8)
        draw.line((x, y, x, ty + th + 3), fill="#8b1f1f", width=2)
        draw.rectangle((tx - 2, ty - 1, tx + tw + 2, ty + th + 1), fill="#f6f1e6")
        draw.text((tx, ty), label, fill="#5e1616", font=font)
    annotated.save(annotated_path)

    palette = {
        "sky": sky_color,
        **surface_colors,
        "dry_land_components": {
            landmass_labels[code]: component_colors[code] for code in encountered_codes
        },
    }
    return {
        "projection": "perspective camera-space surface mesh derived from the dense GIS ray fan",
        "width_px": width,
        "height_px": height,
        "unlabelled_file": str(unlabelled_path.relative_to(ROOT)),
        "annotated_file": str(annotated_path.relative_to(ROOT)),
        "natural_surface_file": str(natural_path.relative_to(ROOT)),
        "natural_surface_legend_file": str(legend_path.relative_to(ROOT)),
        "dated_construction_file": str(construction_path.relative_to(ROOT)),
        "combined_file": str(combined_path.relative_to(ROOT)),
        "palette": palette,
        "masks": mask_files,
        "generation_rule": "use the unlabelled control as the normative geography reference; colours encode topology and surface only, not final appearance",
        "construction_control_limitations": "routes and registered structures are simplified camera-space masses; footprint orientation and complete 3D mutual occlusion remain approximate",
    }


def plot_plate(contract: dict, offsets: np.ndarray, distances: np.ndarray, surface_matrix: np.ndarray, skyline: np.ndarray, surface_labels: dict[int, str], path: Path) -> None:
    surface_colors = {
        "outside_historical_surface_model": "#d7d4ca",
        "dry_land": "#d9cfaa",
        "intertidal": "#a89b7d",
        "permanent_water": "#7daab5",
        "river_or_creek": "#9bbbc1",
    }
    code_order = sorted(surface_labels)
    colors = [surface_colors.get(surface_labels[c], "#c7c3b8") for c in code_order]
    # Raster values are contiguous code integers in this package.
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(np.arange(min(code_order) - 0.5, max(code_order) + 1.5), cmap.N)

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 11})
    fig = plt.figure(figsize=(10, 11.4), dpi=200, facecolor="#f5f1e7")
    gs = fig.add_gridspec(2, 1, height_ratios=[1.35, 1.0], hspace=0.28, left=0.08, right=0.97, top=0.89, bottom=0.09)

    ax = fig.add_subplot(gs[0])
    ax.set_facecolor("#d7d4ca")
    mesh = ax.pcolormesh(offsets, distances / 1000.0, surface_matrix, shading="nearest", cmap=cmap, norm=norm, rasterized=True)
    ax.set_yscale("symlog", linthresh=0.5, linscale=0.7)
    ax.set_ylim(0, 15)
    ax.set_xlim(offsets.min(), offsets.max())
    ax.set_yticks([0, 0.5, 1, 2, 5, 10, 15])
    ax.set_yticklabels(["0", "0.5", "1", "2", "5", "10", "15"])
    ax.set_ylabel("Distance from camera (km; expanded near field)")
    ax.set_xlabel("Image position (degrees from frame centre)")
    ax.set_title("A. Camera-space land/water structure — image-left to image-right", loc="left", weight="bold")
    ax.axvline(0, color="#5d574e", lw=0.7, ls=(0, (3, 3)))
    ax.text(offsets.min(), 14.7, "IMAGE LEFT", ha="left", va="top", fontsize=8, weight="bold")
    ax.text(offsets.max(), 14.7, "IMAGE RIGHT", ha="right", va="top", fontsize=8, weight="bold")
    handles = [Patch(facecolor=surface_colors.get(surface_labels[c], "#c7c3b8"), label=surface_labels[c].replace("_", " ")) for c in code_order]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.5, 0.995), ncol=min(5, len(handles)), frameon=False, fontsize=7.3)

    ax2 = fig.add_subplot(gs[1])
    ax2.set_facecolor("#f5f1e7")
    ax2.fill_between(offsets, -3.0, skyline, color="#aaa392", alpha=0.65)
    ax2.plot(offsets, skyline, color="#2e2d2a", lw=1.2)
    ax2.axhline(0, color="#66858d", lw=0.7, ls=(0, (3, 3)))
    ax2.axvline(0, color="#8a8376", lw=0.6, ls=(0, (3, 3)))
    targets = contract["camera_space_targets_left_to_right"]
    label_levels = [1.0, 1.28, 0.72, 1.5]
    for i, t in enumerate(targets):
        x = t["offset_from_centre_deg"]
        base = t["target_base_angle_deg"]
        top = t["target_top_angle_deg"]
        visible = t["visibility_robustness"] == "robustly_visible"
        color = "#8b3329" if visible else "#77736a"
        ax2.plot([x, x], [base, top], color=color, lw=3.0, alpha=0.95 if visible else 0.55)
        short = display_label(t["name"])
        y = label_levels[i % len(label_levels)]
        ax2.annotate(short, xy=(x, top), xytext=(x, y), ha="center", va="bottom", fontsize=7.1, rotation=12 if len(targets) > 7 else 0, arrowprops=dict(arrowstyle="-", color="#777066", lw=0.45))
    for i, anchor in enumerate(contract["terrain_anchors_left_to_right"]):
        x = anchor["offset_from_centre_deg"]
        sky_y = float(np.interp(x, offsets, skyline))
        ax2.scatter([x], [sky_y], marker="v", s=24, color="#385b64", edgecolor="#f5f1e7", linewidth=0.4, zorder=8)
        anchor_label = display_label(anchor["name"], 20)
        ax2.annotate(anchor_label, xy=(x, sky_y), xytext=(x, 0.3 + 0.16 * (i % 3)), ha="center", va="bottom", fontsize=6.8, color="#2f5058", rotation=55 if len(contract["terrain_anchors_left_to_right"]) >= 4 else 15, arrowprops=dict(arrowstyle="-", color="#6c7e80", lw=0.4))
    ax2.set_xlim(offsets.min(), offsets.max())
    low = min(-2.2, float(np.nanmin(skyline)) - 0.3)
    high = max(1.7, float(np.nanmax(skyline)) + 0.5)
    ax2.set_ylim(low, high)
    ax2.set_xlabel("Image position (degrees from frame centre)")
    ax2.set_ylabel("Elevation angle from camera (degrees)")
    ax2.set_title("B. Camera-space terrain skyline, target order and apparent height", loc="left", weight="bold")
    ax2.grid(axis="y", color="#c4bdae", lw=0.5, ls=":")
    ax2.legend(handles=[
        Line2D([0], [0], color="#2e2d2a", lw=1.2, label="terrain skyline"),
        Line2D([0], [0], color="#8b3329", lw=3, label="terrain-visible target"),
        Line2D([0], [0], color="#77736a", lw=3, alpha=0.55, label="marginal/occluded target"),
        Line2D([0], [0], marker="v", color="none", markerfacecolor="#385b64", markeredgecolor="#385b64", label="supplied terrain-reference point"),
    ], loc="lower left", frameon=False, ncol=2, fontsize=7.3)

    vp = contract["viewpoint"]
    title = "\n".join(textwrap.wrap(f"{vp['viewpoint_id']} · {vp['name']}", width=78, max_lines=2, placeholder="…"))
    fig.suptitle(title, x=0.08, y=0.965, ha="left", fontsize=14, weight="bold", color="#24221e")
    fig.text(0.08, 0.91, f"Facing {vp['facing']} · {vp['bearing_true_deg']:.1f}° true · {vp['horizontal_fov_deg']:.0f}° field · negative offset = image-left", ha="left", fontsize=9, color="#585249")
    fig.text(0.08, 0.02, "Mandatory pre-render check. This is camera space, not a north-up map. Do not use prior photographs or generated images as composition references.", ha="left", fontsize=7.5, color="#565047")
    fig.savefig(path, dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)


def main() -> None:
    args = parse_args()
    if not (0 < args.ray_angle_step_deg <= 0.25):
        raise SystemExit("--ray-angle-step-deg must be greater than 0 and no larger than 0.25 degrees")
    if args.output_root:
        out_root = args.output_root if args.output_root.is_absolute() else ROOT / args.output_root
    else:
        out_root = LEGACY_OUT_ROOT if args.legacy_data else CANONICAL_OUT_DIRECTORY / str(args.year)
    out_root.mkdir(parents=True, exist_ok=True)
    if args.legacy_data:
        data_source = "legacy Stage-1 handoff plus Stage-2 pilot overlay"
        surface = gpd.read_file(STAGE1_GPKG, layer="surface_1640")
        landcover = gpd.read_file(STAGE1_GPKG, layer="landcover_1640")
        historical_areas = gpd.read_file(STAGE1_GPKG, layer="historical_areas_1640")
        landmarks = gpd.read_file(STAGE2_GPKG, layer="landmarks_stage2")
        settlements = gpd.read_file(STAGE2_GPKG, layer="settlement_zones_stage2")
        linear_features = gpd.GeoDataFrame({"geometry": []}, geometry="geometry", crs=CRS)
        terrain_anchors = gpd.read_file(STAGE1_GPKG, layer="terrain_validation_points")
        saved = gpd.read_file(STAGE2_GPKG, layer="benchmark_viewpoints")
    else:
        if args.snapshot is None:
            snapshot = CANONICAL_SNAPSHOT_DIRECTORY / f"bombay_{args.year}.gpkg"
        else:
            snapshot = args.snapshot if args.snapshot.is_absolute() else ROOT / args.snapshot
        with sqlite3.connect(snapshot) as database:
            metadata_year = int(database.execute(
                "SELECT snapshot_year FROM snapshot_metadata LIMIT 1"
            ).fetchone()[0])
        if metadata_year != args.year:
            raise SystemExit(
                f"Snapshot year mismatch: request is {args.year}, but {snapshot} contains {metadata_year}"
            )
        data_source = str(snapshot.relative_to(ROOT)) if snapshot.is_relative_to(ROOT) else str(snapshot)
        surface = gpd.read_file(snapshot, layer="surface_1640")
        landcover = gpd.read_file(snapshot, layer="landcover_1640")
        historical_areas = gpd.read_file(snapshot, layer="historical_areas_1640")
        landmarks = gpd.read_file(snapshot, layer="render_landmarks")
        settlements = gpd.read_file(snapshot, layer="render_settlements")
        linear_features = gpd.read_file(snapshot, layer="render_linear_features")
        terrain_anchors = gpd.read_file(snapshot, layer="terrain_validation_points")
        saved = gpd.read_file(snapshot, layer="benchmark_viewpoints")
        with sqlite3.connect(snapshot) as database:
            evidence_layer_names = [
                row[0] for row in database.execute(
                    "SELECT table_name FROM gpkg_contents WHERE data_type = 'features' AND table_name LIKE 'evidence_%' ORDER BY table_name"
                )
            ]
        evidence_layers = {layer: gpd.read_file(snapshot, layer=layer) for layer in evidence_layer_names}

    surface_codes = {name: i + 1 for i, name in enumerate(sorted(surface.surface_class.unique()))}
    surface_labels = {v: k for k, v in surface_codes.items()}
    surface_labels[0] = "outside_historical_surface_model"
    cover_codes = {name: i + 1 for i, name in enumerate(sorted(landcover.primary_class.unique()))}
    cover_labels = {v: k for k, v in cover_codes.items()}
    cover_labels[0] = "outside_historical_landcover_model"
    cover_profile_lookup = landcover_profiles(landcover)
    dry_land = surface.loc[surface.surface_class == "dry_land"]
    # A dry-land polygon can contain internal boundaries introduced by dated
    # roads, reclamation overlays, tiling, or small gaps in the source model.
    # Those are not shorelines. Measure water-edge relationships against the
    # boundary of the dated wet/intertidal surface instead.
    shoreline = dated_water_edge(surface)
    landmass_components = derived_landmass_components(dry_land)
    landmass_labels = {
        int(row.component_code): row.component_id for _, row in landmass_components.iterrows()
    }
    landmass_metadata = {
        int(row.component_code): {
            "component_id": row.component_id,
            "area_km2": float(row.area_km2),
            "centroid_x": float(row.centroid_x),
            "centroid_y": float(row.centroid_y),
        }
        for _, row in landmass_components.iterrows()
    }

    results = []
    with rasterio.open(DEM_PATH) as ds:
        terrain, dated_terrain_audit = apply_dated_terrain_overrides(
            ds, ds.read(1), surface
        )
        surface_grid = rasterize(
            ((geom, surface_codes[cls]) for geom, cls in zip(surface.geometry, surface.surface_class)),
            out_shape=terrain.shape,
            transform=ds.transform,
            fill=0,
            dtype="int16",
        )
        cover_grid = rasterize(
            ((geom, cover_codes[cls]) for geom, cls in zip(landcover.geometry, landcover.primary_class)),
            out_shape=terrain.shape,
            transform=ds.transform,
            fill=0,
            dtype="int16",
        )
        landmass_grid = rasterize(
            ((geom, int(code)) for geom, code in zip(landmass_components.geometry, landmass_components.component_code)),
            out_shape=terrain.shape,
            transform=ds.transform,
            fill=0,
            dtype="int16",
        )
        viewpoints = load_viewpoints(args, saved, ds)
        for vp in viewpoints:
            ground_on_corrected_terrain(vp, ds, terrain)
            vp["snapshot_year"] = args.year
            # Per-view topology: only features this view can show. The whole
            # map is audited when the snapshot is built (snapshot_topology_audit)
            # and reported by the view gate.
            scope = view_scope_polygon(vp)
            scoped = [features_in_scope(frame, scope) for frame in (landmarks, settlements, linear_features)]
            plan_topology_audit = plan_space_topology_audit(surface, *scoped)
            plan_topology_audit["scope"] = {
                "rule": "features within the field of view widened by the margin, out to the maximum distance, or within the near radius of the camera",
                "margin_deg": VIEW_SCOPE_MARGIN_DEG,
                "near_radius_m": VIEW_SCOPE_NEAR_RADIUS_M,
                "features_checked": int(sum(len(frame) for frame in scoped)),
                "features_outside_scope": int(len(landmarks) + len(settlements) + len(linear_features) - sum(len(frame) for frame in scoped)),
            }
            contract, projection = build_contract(
                vp, ds, terrain, surface_grid, cover_grid, landmass_grid, landmass_components, surface_labels, cover_labels,
                landmass_labels, landmass_metadata,
                landmarks, settlements, linear_features, terrain_anchors, cover_profile_lookup, shoreline,
                historical_areas, plan_topology_audit,
                args.dem_uncertainty_m, args.angular_tolerance_deg,
            )
            contract["data_source"] = data_source
            contract["foundational_context_at_observer"] = foundational_context_at_point(
                vp["origin"], evidence_layers if not args.legacy_data else {}
            )
            contract["dated_terrain_overrides"] = dated_terrain_audit
            has_dated_terrain_overrides = (
                "terrain_override_method" in surface.columns
                and surface["terrain_override_method"].notna().any()
            )
            contract["pre_generation_gate"]["checks"].append({
                "check": "dated dry-surface terrain overrides applied",
                "result": "pass" if not has_dated_terrain_overrides or dated_terrain_audit else "fail",
                "audit": dated_terrain_audit,
            })
            out = out_root / safe_slug(vp["id"])
            out.mkdir(parents=True, exist_ok=True)
            manifest_path = out / f"{safe_slug(vp['id'])}_camera_space_manifest.json"
            checklist_path = out / f"{safe_slug(vp['id'])}_render_guardrails.md"
            prompt_path = out / f"{safe_slug(vp['id'])}_visual_generation_prompt.md"
            plate_path = out / f"{safe_slug(vp['id'])}_camera_space_plate.png"
            geometry_control_path = out / f"{safe_slug(vp['id'])}_geometry_control.png"
            geometry_control_annotated_path = out / f"{safe_slug(vp['id'])}_geometry_control_annotated.png"
            geometry_mask_directory = out / f"{safe_slug(vp['id'])}_geometry_masks"
            contract["geometry_control"] = render_geometry_controls(
                contract, projection, surface_labels, cover_labels, landmass_labels,
                geometry_control_path, geometry_control_annotated_path, geometry_mask_directory,
                cover_profile_lookup,
            )
            for check_name, key in (
                ("natural-surface camera plate exists", "natural_surface_file"),
                ("dated-construction camera plate exists", "dated_construction_file"),
                ("combined camera plate exists", "combined_file"),
            ):
                control_file_path = ROOT / contract["geometry_control"][key]
                contract["pre_generation_gate"]["checks"].append({
                    "check": check_name,
                    "result": "pass" if control_file_path.exists() else "fail",
                    "file": contract["geometry_control"][key],
                })
            natural_legend = json.loads((ROOT / contract["geometry_control"]["natural_surface_legend_file"]).read_text())
            contract["pre_generation_gate"]["checks"].append({
                "check": "every land-cover class in view has a fixed palette colour and legend entry",
                "result": "warning" if natural_legend["classes_not_in_palette"] else "pass",
                "classes_not_in_palette": natural_legend["classes_not_in_palette"],
                "file": contract["geometry_control"]["natural_surface_legend_file"],
            })
            gate_results = [row["result"] for row in contract["pre_generation_gate"]["checks"]]
            contract["pre_generation_gate"]["status"] = (
                "fail" if "fail" in gate_results else ("warning" if "warning" in gate_results else "pass")
            )
            manifest_path.write_text(json.dumps(contract, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
            write_checklist(contract, checklist_path)
            write_visual_prompt(contract, prompt_path)
            plot_plate(
                contract,
                projection["offsets"],
                projection["distances"],
                projection["surface_matrix"],
                projection["skyline"],
                surface_labels,
                plate_path,
            )
            results.append({
                "viewpoint_id": vp["id"],
                "manifest": str(manifest_path.relative_to(ROOT)),
                "guardrails": str(checklist_path.relative_to(ROOT)),
                "visual_prompt": str(prompt_path.relative_to(ROOT)),
                "plate": str(plate_path.relative_to(ROOT)),
                "geometry_control": str(geometry_control_path.relative_to(ROOT)),
                "geometry_control_annotated": str(geometry_control_annotated_path.relative_to(ROOT)),
                "target_count": len(contract["camera_space_targets_left_to_right"]),
                "pre_generation_gate": contract["pre_generation_gate"]["status"],
            })

    summary_name = "camera_space_build_summary.json" if args.all else f"{safe_slug(results[0]['viewpoint_id'])}_build_summary.json"
    summary_path = out_root / summary_name
    summary_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"outputs": results, "summary": str(summary_path.relative_to(ROOT))}, indent=2))


if __name__ == "__main__":
    main()
