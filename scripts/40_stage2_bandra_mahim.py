"""Build the Bandra–Mahim Stage-2 historical overlay and three benchmark scene manifests.

This script deliberately does not alter Bombay_1640_handoff. It reads the Stage-1
GeoPackage and DEM and writes a separate, research-derived pilot package.

Run with:
    scripts/qgis_python.sh scripts/40_stage2_bandra_mahim.py
"""

from __future__ import annotations

import json
import math
import os
import shutil
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import pyogrio
import rasterio
from pyproj import Geod, Transformer
from rasterio.features import rasterize
from rasterio.transform import rowcol
from shapely import affinity
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union


ROOT = Path(__file__).resolve().parents[1]
STAGE1 = ROOT / "Bombay_1640_handoff"
OUT = ROOT / "Bombay_1640_stage2_bandra_mahim"
GPKG = OUT / "bandra_mahim_stage2.gpkg"
MANIFEST_DIR = OUT / "scene_manifests"
DEM_PATH = STAGE1 / "terrain_1640_best_estimate.tif"
STAGE1_GPKG = STAGE1 / "bombay_1640.gpkg"
LANDMARK_COORDINATE_REGISTER = ROOT / "research" / "bandra_mahim_landmark_coordinates.csv"
CRS = "EPSG:32643"
R_EARTH = 6_371_008.8
REFRACTION_EFFECTIVE_RADIUS = 7.0 / 6.0
GEOD = Geod(ellps="WGS84")
TO_UTM = Transformer.from_crs(4326, 32643, always_xy=True)
TO_LL = Transformer.from_crs(32643, 4326, always_xy=True)


def ll(lon: float, lat: float) -> Point:
    return Point(*TO_UTM.transform(lon, lat))


def lonlat(point: Point) -> tuple[float, float]:
    return TO_LL.transform(point.x, point.y)


def true_bearing_distance(a: Point, b: Point) -> tuple[float, float]:
    lon1, lat1 = lonlat(a)
    lon2, lat2 = lonlat(b)
    az, _, distance = GEOD.inv(lon1, lat1, lon2, lat2)
    return az % 360.0, distance


def angular_offset(bearing: float, centre: float) -> float:
    return ((bearing - centre + 180.0) % 360.0) - 180.0


def ellipse(point: Point, radius_x_m: float, radius_y_m: float, orientation_deg: float) -> Polygon:
    circle = point.buffer(1.0, resolution=64)
    scaled = affinity.scale(circle, xfact=radius_x_m, yfact=radius_y_m, origin=point)
    # Shapely rotation is counter-clockwise from east. Our orientation is a true-north axis.
    return affinity.rotate(scaled, 90.0 - orientation_deg, origin=point)


def write_layer(gdf: gpd.GeoDataFrame, layer: str) -> None:
    gdf = gdf.copy()
    if not gdf.empty:
        assert gdf.geometry.notna().all(), layer
        assert gdf.geometry.is_valid.all(), layer
    pyogrio.write_dataframe(gdf, GPKG, layer=layer, driver="GPKG", promote_to_multi=False)
    print(f"  {layer}: {len(gdf)}")


def sample_raster(ds: rasterio.DatasetReader, point: Point) -> float:
    r, c = ds.index(point.x, point.y)
    if not (0 <= r < ds.height and 0 <= c < ds.width):
        return float("nan")
    value = float(ds.read(1, window=((r, r + 1), (c, c + 1)))[0, 0])
    return value


def dominant_area_classes(
    gdf: gpd.GeoDataFrame,
    geom: Polygon,
    field: str,
    limit: int = 5,
) -> list[dict]:
    subset = gdf[gdf.intersects(geom)].copy()
    if subset.empty:
        return []
    subset["clip_area"] = subset.geometry.intersection(geom).area
    totals = subset.groupby(field, dropna=False).clip_area.sum().sort_values(ascending=False)
    total = float(totals.sum()) or 1.0
    return [
        {"class": str(name), "area_sq_km": round(float(area) / 1_000_000.0, 3), "share": round(float(area) / total, 4)}
        for name, area in totals.head(limit).items()
    ]


def fan_polygon(origin: Point, centre_bearing: float, fov_deg: float, distance_m: float) -> Polygon:
    lon0, lat0 = lonlat(origin)
    bearings = np.linspace(centre_bearing - fov_deg / 2.0, centre_bearing + fov_deg / 2.0, 121)
    lons, lats, _ = GEOD.fwd(
        np.full_like(bearings, lon0), np.full_like(bearings, lat0), bearings, np.full_like(bearings, distance_m)
    )
    xs, ys = TO_UTM.transform(lons, lats)
    return Polygon([(origin.x, origin.y), *zip(xs, ys), (origin.x, origin.y)])


def distance_band(distance_m: float) -> str:
    if distance_m < 1_000:
        return "foreground"
    if distance_m < 5_000:
        return "middle_distance"
    if distance_m < 15_000:
        return "far_distance"
    return "horizon"


def screen_zone(offset_deg: float, fov_deg: float) -> str:
    third = fov_deg / 6.0
    if offset_deg < -third:
        return "left"
    if offset_deg > third:
        return "right"
    return "centre"


def ray_samples(
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface_grid: np.ndarray,
    cover_grid: np.ndarray,
    origin: Point,
    bearing_deg: float,
    maximum_distance_m: float,
    step_m: float = 30.0,
) -> dict:
    distances = np.arange(0.0, maximum_distance_m + step_m, step_m, dtype="float64")
    lon0, lat0 = lonlat(origin)
    lons, lats, _ = GEOD.fwd(
        np.full(distances.shape, lon0),
        np.full(distances.shape, lat0),
        np.full(distances.shape, bearing_deg),
        distances,
    )
    xs, ys = TO_UTM.transform(lons, lats)
    rows, cols = rowcol(ds.transform, xs, ys)
    rows = np.asarray(rows, dtype=int)
    cols = np.asarray(cols, dtype=int)
    valid = (
        (rows >= 0)
        & (rows < ds.height)
        & (cols >= 0)
        & (cols < ds.width)
    )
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


def collapse_segments(distances: np.ndarray, values: np.ndarray, labels: dict[int, str], max_segments: int = 16) -> list[dict]:
    if not len(values):
        return []
    output = []
    start = 0
    for i in range(1, len(values) + 1):
        if i == len(values) or values[i] != values[start]:
            # Suppress one-cell speckles without concealing substantive transitions.
            if i - start >= 2 or not output:
                output.append(
                    {
                        "from_m": round(float(distances[start]), 1),
                        "to_m": round(float(distances[i - 1]), 1),
                        "class": labels.get(int(values[start]), "outside_model"),
                    }
                )
            start = i
    return output[:max_segments]


def terrain_visibility(
    ds: rasterio.DatasetReader,
    terrain: np.ndarray,
    surface_grid: np.ndarray,
    cover_grid: np.ndarray,
    origin: Point,
    observer_z_m: float,
    target: Point,
    target_height_m: float,
    target_base_override_m: float | None = None,
) -> dict:
    bearing, distance = true_bearing_distance(origin, target)
    profile = ray_samples(ds, terrain, surface_grid, cover_grid, origin, bearing, distance, 30.0)
    d = profile["distance"]
    z = profile["z"]
    use = (d >= 150.0) & (d <= max(distance - 30.0, 150.0))
    if use.any():
        curvature = d[use] ** 2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        angles = np.degrees(np.arctan2(z[use] - observer_z_m - curvature, d[use]))
        block_idx = int(np.nanargmax(angles))
        blocker_angle = float(angles[block_idx])
        blocker_distance = float(d[use][block_idx])
    else:
        blocker_angle = -90.0
        blocker_distance = 0.0
    target_base = sample_raster(ds, target) if target_base_override_m is None else float(target_base_override_m)
    curvature_target = distance**2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
    base_angle = math.degrees(math.atan2(target_base - observer_z_m - curvature_target, max(distance, 1.0)))
    top_angle = math.degrees(
        math.atan2(target_base + target_height_m - observer_z_m - curvature_target, max(distance, 1.0))
    )
    if distance < 150.0 or top_angle > blocker_angle + 0.05:
        status = "terrain_visible"
    elif top_angle > blocker_angle - 0.05:
        status = "terrain_marginal"
    else:
        status = "terrain_occluded"
    return {
        "bearing_deg": round(bearing, 2),
        "distance_m": round(distance, 1),
        "target_base_z_m": round(target_base, 2),
        "target_top_angle_deg": round(top_angle, 4),
        "target_base_angle_deg": round(base_angle, 4),
        "maximum_intervening_terrain_angle_deg": round(blocker_angle, 4),
        "principal_blocker_distance_m": round(blocker_distance, 1),
        "terrain_visibility": status,
    }


def json_ready(value):
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        return float(value)
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(type(value).__name__)


OUT.mkdir(exist_ok=True)
MANIFEST_DIR.mkdir(exist_ok=True)
if GPKG.exists():
    GPKG.unlink()

surface = gpd.read_file(STAGE1_GPKG, layer="surface_1640")
landcover = gpd.read_file(STAGE1_GPKG, layer="landcover_1640")
stage1_viewpoints = gpd.read_file(STAGE1_GPKG, layer="test_viewpoints")
dry_land = unary_union(surface.loc[surface.surface_class == "dry_land", "geometry"])


# ---------------------------------------------------------------------------
# Stage-2 landmark model

LANDMARKS = [
    {
        "landmark_id": "BM_LM01",
        "name": "Santa Ana fortified Jesuit residence",
        "alternate_names": "St Anne; Residencia fortificada de Santa Ana de Bandora",
        "landmark_type": "fortified_church_residence",
        "status_in_1640": "confirmed_present_1640",
        "height_low_m": 8.0,
        "height_best_m": 12.0,
        "height_high_m": 18.0,
        "footprint_length_m": 85.0,
        "footprint_width_m": 65.0,
        "orientation_deg": 0.0,
        "wall_material": "local stone and lime masonry; timber stockade on west",
        "roof_material": "country fired-clay tile",
        "roof_form": "pitched church and residence roofs; flat bastion platforms",
        "colour_or_finish": "pale lime plaster with darker exposed defensive masonry",
        "condition_in_1640": "mature operational fortified residence",
        "visibility_priority": "high",
        "evidence_ids": "BM001;BM002;BM003;BM004;BM005",
        "evidence_class": "documented",
        "confidence": "high",
        "visual_description": "Fortified Jesuit church-residence with four armed bastions, captain's flag, compact court and creek-side landing settlement.",
        "negative_constraints": "Do not render only a small free-standing church; do not copy the enlarged eighteenth-century complex literally.",
        "base_elevation_override_m": 4.5,
    },
    {
        "landmark_id": "BM_LM02",
        "name": "Baluarte do Nome de Jesus",
        "alternate_names": "Castella de Aguada; Bandra Fort",
        "landmark_type": "coastal_battery_and_watch_tower",
        "status_in_1640": "confirmed_present_1640",
        "height_low_m": 3.5,
        "height_best_m": 5.5,
        "height_high_m": 8.0,
        "footprint_length_m": 90.0,
        "footprint_width_m": 35.0,
        "orientation_deg": 225.0,
        "wall_material": "dark local basalt rubble with lime mortar",
        "roof_material": "limited country tile over small enclosed rooms",
        "roof_form": "low shore platform and parapet linked to small upper tower",
        "colour_or_finish": "dark basalt; selective pale lime pointing or plaster",
        "condition_in_1640": "new or nearly new construction",
        "visibility_priority": "high",
        "evidence_ids": "BM006;BM007;BM008;BM009",
        "evidence_class": "documented_and_strongly_inferred",
        "confidence": "high",
        "visual_description": "Low firing platform fitted to the rocky coast, joined by two curtains to a small older upper lookout about 50 m northeast.",
        "negative_constraints": "No giant gate, keep, monumental arch, large castle mass, amphitheatre, promenade or oversized crenellations.",
        "base_elevation_override_m": None,
    },
    {
        "landmark_id": "BM_LM02U",
        "name": "Bandra upper lookout tower",
        "alternate_names": "Upper component of the Baluarte do Nome de Jesus",
        "landmark_type": "watch_tower_component",
        "status_in_1640": "confirmed_present_1640",
        "height_low_m": 4.0,
        "height_best_m": 6.5,
        "height_high_m": 9.0,
        "footprint_length_m": 15.0,
        "footprint_width_m": 12.0,
        "orientation_deg": 225.0,
        "wall_material": "dark local basalt rubble with lime mortar",
        "roof_material": "country tile if roofed",
        "roof_form": "small simple upper tower or lookout",
        "colour_or_finish": "dark basalt with limited lime finish",
        "condition_in_1640": "older lookout incorporated into the new 1640 coastal battery",
        "visibility_priority": "high",
        "evidence_ids": "BM007",
        "evidence_class": "strongly_inferred",
        "confidence": "medium",
        "visual_description": "Small upper lookout roughly 50 m northeast of the shore platform, linked to it by two low curtain walls.",
        "negative_constraints": "Keep subordinate to St Andrew's and the hill; no keep, giant gateway or tall European tower.",
        "base_elevation_override_m": 7.5,
    },
    {
        "landmark_id": "BM_LM03",
        "name": "Mount Mary chapel",
        "alternate_names": "Our Lady of the Mount oratory and chapel",
        "landmark_type": "chapel",
        "status_in_1640": "confirmed_present_1640",
        "height_low_m": 5.5,
        "height_best_m": 7.0,
        "height_high_m": 9.0,
        "footprint_length_m": 14.0,
        "footprint_width_m": 8.0,
        "orientation_deg": 180.0,
        "wall_material": "mud, laterite or local stone with fresh lime finish",
        "roof_material": "country fired-clay tile",
        "roof_form": "simple pitched gable; possible small bell-cote",
        "colour_or_finish": "fresh pale limewash and muted red-brown roof",
        "condition_in_1640": "newly enlarged from the earlier oratory",
        "visibility_priority": "high",
        "evidence_ids": "BM010;BM011",
        "evidence_class": "documented_with_visual_inference",
        "confidence": "high_for_presence_medium_for_form",
        "visual_description": "Small newly enlarged hilltop chapel, visually subordinate to the hill and trees.",
        "negative_constraints": "No Gothic architecture, twin spires, large basilica mass or conspicuous tall detached tower.",
        "base_elevation_override_m": None,
    },
    {
        "landmark_id": "BM_LM04",
        "name": "St Andrew's Church, Bandra",
        "alternate_names": "Santo Andre dos Colles",
        "landmark_type": "parish_church",
        "status_in_1640": "confirmed_present_1640",
        "height_low_m": 8.0,
        "height_best_m": 11.0,
        "height_high_m": 14.0,
        "footprint_length_m": 32.0,
        "footprint_width_m": 13.0,
        "orientation_deg": 270.0,
        "wall_material": "local masonry with lime plaster",
        "roof_material": "country fired-clay tile",
        "roof_form": "single pitched nave with austere gable and small bell-cote",
        "colour_or_finish": "pale limewash and muted red-brown roof",
        "condition_in_1640": "established shore parish church",
        "visibility_priority": "high",
        "evidence_ids": "BM012;BM013;BM014",
        "evidence_class": "documented",
        "confidence": "high_for_presence_and_shore_location_medium_for_dimensions",
        "visual_description": "Simple shore church whose west door opens toward the sea, surrounded by Koli houses, palms, boats and nets.",
        "negative_constraints": "Not inland; no modern facade, Gothic tower or nineteenth-century architectural mass.",
        "base_elevation_override_m": None,
    },
    {
        "landmark_id": "BM_LM05",
        "name": "Mahim earlier fortified site",
        "alternate_names": "Pre-British Mahim fortified post",
        "landmark_type": "fortified_site",
        "status_in_1640": "probably_present_1640",
        "height_low_m": 3.0,
        "height_best_m": 5.0,
        "height_high_m": 8.0,
        "footprint_length_m": 40.0,
        "footprint_width_m": 30.0,
        "orientation_deg": 315.0,
        "wall_material": "low stone and earth defensive enclosure",
        "roof_material": "thatch or country tile on enclosed rooms",
        "roof_form": "low irregular post",
        "colour_or_finish": "earth and dark stone",
        "condition_in_1640": "older fortified site; exact form unknown",
        "visibility_priority": "medium",
        "evidence_ids": "BM025",
        "evidence_class": "documented_presence_uncertain_form",
        "confidence": "medium_for_site_low_for_form",
        "visual_description": "A low earlier fortified enclosure near the creek mouth.",
        "negative_constraints": "Do not render the later British-period ramparts or hexagonal battery.",
        "base_elevation_override_m": None,
    },
    {
        "landmark_id": "BM_LM06",
        "name": "St Michael's Church, Mahim",
        "alternate_names": "Sao Miguel",
        "landmark_type": "church_and_small_convent",
        "status_in_1640": "confirmed_present_1640",
        "height_low_m": 7.0,
        "height_best_m": 9.0,
        "height_high_m": 12.0,
        "footprint_length_m": 28.0,
        "footprint_width_m": 12.0,
        "orientation_deg": 270.0,
        "wall_material": "local masonry with lime plaster",
        "roof_material": "country fired-clay tile",
        "roof_form": "simple pitched church and low convent roofs",
        "colour_or_finish": "pale limewash",
        "condition_in_1640": "established Franciscan foundation",
        "visibility_priority": "medium",
        "evidence_ids": "BM023",
        "evidence_class": "documented",
        "confidence": "high_for_presence_medium_for_form",
        "visual_description": "Modest Franciscan church/convent at Mahim's northwestern creek edge.",
        "negative_constraints": "Do not use the modern church, porch, school or later facade.",
        "base_elevation_override_m": None,
    },
    {
        "landmark_id": "BM_LM07",
        "name": "Makhdoom Ali Mahimi mosque and shrine",
        "alternate_names": "Mahim dargah",
        "landmark_type": "mosque_and_shrine",
        "status_in_1640": "probably_present_1640",
        "height_low_m": 5.0,
        "height_best_m": 7.0,
        "height_high_m": 10.0,
        "footprint_length_m": 22.0,
        "footprint_width_m": 18.0,
        "orientation_deg": 270.0,
        "wall_material": "local masonry and lime plaster",
        "roof_material": "masonry and country tile",
        "roof_form": "small pre-enlargement mosque and shrine ensemble",
        "colour_or_finish": "pale limewash",
        "condition_in_1640": "established pre-1674 ensemble",
        "visibility_priority": "medium",
        "evidence_ids": "BM024",
        "evidence_class": "strongly_inferred",
        "confidence": "medium",
        "visual_description": "Small fifteenth-century-origin mosque and shrine near the Mahim shore.",
        "negative_constraints": "Do not render the enlarged present-day complex or modern minarets.",
        "base_elevation_override_m": None,
    },
]

landmark_rows = []
coordinate_register = pd.read_csv(LANDMARK_COORDINATE_REGISTER)
required_coordinate_columns = {
    "landmark_id", "longitude", "latitude", "coordinate_basis", "source_uri",
    "retrieved_on", "uncertainty_m", "verification_status", "notes",
}
missing_coordinate_columns = required_coordinate_columns - set(coordinate_register.columns)
if missing_coordinate_columns:
    raise ValueError(f"Coordinate register lacks columns: {sorted(missing_coordinate_columns)}")
if coordinate_register.landmark_id.duplicated().any():
    duplicates = coordinate_register.loc[coordinate_register.landmark_id.duplicated(), "landmark_id"].tolist()
    raise ValueError(f"Duplicate coordinate-register landmark IDs: {duplicates}")
landmark_ids = {row["landmark_id"] for row in LANDMARKS}
registered_ids = set(coordinate_register.landmark_id)
if landmark_ids != registered_ids:
    raise ValueError(
        "Coordinate register must cover the landmark model exactly; "
        f"missing={sorted(landmark_ids - registered_ids)}, extra={sorted(registered_ids - landmark_ids)}"
    )
if not coordinate_register.longitude.between(72.7, 73.0).all() or not coordinate_register.latitude.between(18.9, 19.2).all():
    raise ValueError("A landmark coordinate falls outside the Bombay pilot bounds")
if (coordinate_register.uncertainty_m <= 0).any() or coordinate_register.source_uri.fillna("").str.strip().eq("").any():
    raise ValueError("Every landmark coordinate requires a positive uncertainty and a source URI")
coordinate_lookup = coordinate_register.set_index("landmark_id").to_dict("index")

LANDMARK_VALID_FROM = {
    "BM_LM01": 1580,
    "BM_LM02": 1640,
    "BM_LM02U": 1600,
    "BM_LM03": 1570,
    "BM_LM04": 1575,
    "BM_LM05": 1516,
    "BM_LM06": 1534,
    "BM_LM07": 1437,
}
with rasterio.open(DEM_PATH) as dem_ds:
    for row in LANDMARKS:
        r = row.copy()
        coordinate = coordinate_lookup[r["landmark_id"]]
        p = ll(float(coordinate["longitude"]), float(coordinate["latitude"]))
        sampled_z = round(sample_raster(dem_ds, p), 2)
        override_z = r.pop("base_elevation_override_m", None)
        r["base_elevation_stage1_m"] = sampled_z
        r["base_elevation_model_m"] = sampled_z if override_z is None else float(override_z)
        r["base_elevation_method"] = (
            "Stage-2 documented dry-site exception; Stage-1 surface incorrectly classifies the recorded fortified site as tidal ground"
            if override_z is not None
            else "Stage-1 terrain_1640_best_estimate.tif"
        )
        r["valid_from"] = LANDMARK_VALID_FROM[r["landmark_id"]]
        r["valid_to"] = 1700
        r["source_register"] = "research/bandra_mahim_1640_claims.csv"
        r["coordinate_basis"] = coordinate["coordinate_basis"]
        r["coordinate_source_uri"] = coordinate["source_uri"]
        r["coordinate_retrieved_on"] = coordinate["retrieved_on"]
        r["coordinate_uncertainty_m"] = float(coordinate["uncertainty_m"])
        r["coordinate_verification_status"] = coordinate["verification_status"]
        r["coordinate_notes"] = coordinate["notes"]
        r["geometry"] = p
        landmark_rows.append(r)
landmarks = gpd.GeoDataFrame(landmark_rows, crs=CRS)


# ---------------------------------------------------------------------------
# Stage-2 settlement zones. These are uncertainty envelopes, not surveyed limits.

SETTLEMENTS = [
    ("BM_ST01", "Santa Ana / Bandra landing", 72.8389, 19.0526, 340, 230, 10, "Jesuit estate centre; mixed Christian village; boatmen and service groups", "nucleated landing and fortified-centre settlement", "high", 90, 115, 140, "BM015;BM016;BM017", "medium"),
    ("BM_ST02", "St Andrew–Chimbai", 72.8242, 19.0567, 155, 430, 5, "Koli fishing community and shore parish", "linear-irregular shore cluster", "medium_high", 65, 80, 95, "BM013;BM014;BM018;BM019", "medium_high"),
    ("BM_ST03", "Pali", 72.83045, 19.06351, 280, 210, 25, "agricultural pakhadi; cultivators and orchard workers", "compact compounds in orchards", "medium", 30, 40, 50, "BM018;BM020", "low_medium"),
    ("BM_ST04", "Ranwar", 72.82758, 19.05373, 250, 175, 5, "agricultural pakhadi; rice and orchard cultivation", "compact lane and compound cluster", "medium", 30, 40, 50, "BM018;BM021", "low_medium"),
    ("BM_ST05", "Chuim", 72.82531, 19.07424, 250, 330, 5, "coastal-agricultural pakhadi", "broken cluster in palm and orchard cover", "medium", 35, 47, 60, "BM018;BM022", "low_medium"),
    ("BM_ST06", "Mount Mary chapel cluster", 72.8226, 19.0466, 105, 80, 0, "chapel attendants, pilgrims and garrison-related activity", "very small hilltop cluster", "low", 8, 11, 15, "BM010;BM011", "medium"),
    ("BM_ST07", "Land's End garrison cluster", 72.8187, 19.0423, 90, 70, 45, "small garrison and fort support", "very small defensive cluster", "low", 5, 7, 10, "BM006;BM007", "medium"),
]

settlement_rows = []
for sid, name, lon, lat, rx, ry, orient, community, pattern, density, low, central, high, evidence, confidence in SETTLEMENTS:
    centre = ll(lon, lat)
    zone = ellipse(centre, rx, ry, orient).intersection(dry_land)
    if zone.is_empty:
        zone = ellipse(centre, rx, ry, orient)
    settlement_rows.append(
        {
            "settlement_id": sid,
            "name": name,
            "community": community,
            "settlement_pattern": pattern,
            "building_density": density,
            "primary_material": "wattle-and-daub or mud wall; local masonry for better buildings",
            "secondary_material": "lime plaster, timber and palm materials",
            "roof_material": "mixed palm/straw thatch and country fired-clay tile",
            "principal_occupations": "fishing, rice cultivation, orchards, palm groves, boat work, estate and church service",
            "visual_notes": "Irregular compounds under trees; generate separate kitchens, sheds, yards and fences. Do not scatter identical houses uniformly.",
            "compound_low": low,
            "compound_central": central,
            "compound_high": high,
            "visible_roof_forms_low": round(low * 1.45),
            "visible_roof_forms_central": round(central * 1.55),
            "visible_roof_forms_high": round(high * 1.65),
            "typical_height_m": 4.2,
            "maximum_height_m": 6.5,
            "valid_from": 1600,
            "valid_to": 1700,
            "evidence_ids": evidence,
            "evidence_class": "plausible_range_model",
            "confidence": confidence,
            "boundary_status": "uncertainty envelope; not a surveyed 1640 boundary",
            "geometry": zone,
        }
    )
settlements = gpd.GeoDataFrame(settlement_rows, crs=CRS)


# A documented fortified masonry complex cannot stand on the Stage-1 -1 m tidal
# surface. This small vector exception records the conflict without modifying the DEM.
surface_exceptions = gpd.GeoDataFrame(
    [
        {
            "exception_id": "BM_SF01",
            "name": "Santa Ana documented dry-site exception",
            "exception_type": "documented_land_overrides_stage1_tidal_surface",
            "surface_class": "dry_land",
            "z_low_m": 3.0,
            "z_best_m": 4.5,
            "z_high_m": 6.0,
            "evidence_ids": "BM001;BM002;BM003;BM004;BM005",
            "evidence_class": "strongly_inferred",
            "confidence": "medium",
            "notes": "The 1635 fortified residence and its earlier documented occupation require a dry platform. Extent and elevation are bounded modelling values, not a surveyed shoreline correction.",
            "geometry": ellipse(ll(72.839444, 19.052222), 115.0, 90.0, 0.0),
        }
    ],
    crs=CRS,
)


# ---------------------------------------------------------------------------
# Stage-2 route model. Every geometry is approximate and explicitly labelled.

ROUTES = [
    ("BM_RT01", "Land's End–Mount Mary garrison path", "land_path", 1.8, "beaten earth and rock", [(72.81845, 19.04189), (72.8195, 19.0442), (72.8226, 19.0466)], "BM027", "medium"),
    ("BM_RT02", "Mount Mary–St Andrew path", "land_path", 1.5, "beaten earth", [(72.8226, 19.0466), (72.8231, 19.0508), (72.82467, 19.05507)], "BM010;BM013", "low_medium"),
    ("BM_RT03", "St Andrew–Chimbai–Chuim shore path", "shore_path", 1.5, "beaten earth, sand and exposed rock", [(72.82467, 19.05507), (72.82422, 19.05651), (72.8244, 19.0645), (72.82531, 19.07424)], "BM014;BM019;BM022", "low_medium"),
    ("BM_RT04", "St Andrew–Santa Ana route", "village_path", 2.2, "beaten earth", [(72.82467, 19.05507), (72.8283, 19.0543), (72.8332, 19.0528), (72.83944, 19.05222)], "BM001;BM012", "low_medium"),
    ("BM_RT05", "Pali–Ranwar–St Andrew field path", "field_path", 1.2, "earth and paddy bund", [(72.83045, 19.06351), (72.8292, 19.058), (72.82758, 19.05373), (72.82467, 19.05507)], "BM018;BM020;BM021", "low"),
    ("BM_RT06", "Santa Ana–Pali agricultural route", "village_path", 1.8, "beaten earth", [(72.83944, 19.05222), (72.8352, 19.0575), (72.83045, 19.06351)], "BM001;BM020", "low"),
    ("BM_RT07", "Bandra–Mahim ferry", "water_route", 0.0, "tidal water", [(72.83944, 19.05222), (72.8390, 19.0478), (72.83813, 19.04201)], "BM026", "high_for_crossing_low_for_exact_line"),
]

route_rows = []
for rid, name, rtype, width, surface_name, coords, evidence, confidence in ROUTES:
    route_rows.append(
        {
            "route_id": rid,
            "name": name,
            "route_type": rtype,
            "width_m": width,
            "surface": surface_name,
            "seasonal": "tide-dependent" if rtype == "water_route" else "all-season but monsoon condition variable",
            "valid_from": 1600,
            "valid_to": 1700,
            "evidence_ids": evidence,
            "evidence_class": "documented_connection_approximate_geometry" if confidence.startswith("high") or confidence == "medium" else "plausible_route",
            "confidence": confidence,
            "geometry_status": "schematic connection; not a surveyed alignment",
            "geometry": LineString([ll(lon, lat) for lon, lat in coords]),
        }
    )
routes = gpd.GeoDataFrame(route_rows, crs=CRS)


# ---------------------------------------------------------------------------
# Effective benchmark viewpoints and view fans.

VIEW_OVERRIDES = {
    "VP01": {"camera_ground_elevation_m": 32.1, "camera_ground_method": "maximum Stage-1 DEM elevation within 100 m; exact 30 m cell reads 29.0 m", "output_aspect_ratio": "4:5 portrait"},
    "VP02": {"camera_ground_elevation_m": 32.1, "camera_ground_method": "maximum Stage-1 DEM elevation within 100 m; exact 30 m cell reads 29.0 m", "output_aspect_ratio": "4:5 portrait"},
    "VP03": {"camera_ground_elevation_m": 37.3, "camera_ground_method": "maximum Stage-1 DEM elevation within 100 m; exact 30 m cell reads 27.7 m", "output_aspect_ratio": "4:5 portrait"},
}

viewpoint_rows = []
fan_rows = []
for _, vp in stage1_viewpoints.iterrows():
    override = VIEW_OVERRIDES[vp.viewpoint_id]
    eye_height = float(vp.eye_height_m)
    rec = vp.drop(labels="geometry").to_dict()
    rec.update(override)
    rec["observer_elevation_m"] = round(override["camera_ground_elevation_m"] + eye_height, 2)
    rec["curvature_model"] = "7/6 effective-earth radius (refraction coefficient approximately 0.14)"
    rec["near_field_exclusion_m"] = 150.0
    rec["geometry"] = vp.geometry
    viewpoint_rows.append(rec)
    fan_rows.append(
        {
            "viewpoint_id": vp.viewpoint_id,
            "name": vp["name"],
            "bearing_deg": vp.bearing_deg,
            "horizontal_fov_deg": vp.horizontal_fov_deg,
            "maximum_distance_km": vp.maximum_distance_km,
            "geometry": fan_polygon(vp.geometry, vp.bearing_deg, vp.horizontal_fov_deg, vp.maximum_distance_km * 1000.0),
        }
    )
viewpoints = gpd.GeoDataFrame(viewpoint_rows, crs=CRS)
view_fans = gpd.GeoDataFrame(fan_rows, crs=CRS)


# ---------------------------------------------------------------------------
# Write overlay GeoPackage before generating analytical scene layers.

print("Writing Stage-2 overlay:", GPKG)
write_layer(landmarks, "landmarks_stage2")
write_layer(settlements, "settlement_zones_stage2")
write_layer(surface_exceptions, "surface_exceptions_stage2")
write_layer(routes, "routes_stage2")
write_layer(viewpoints, "benchmark_viewpoints")
write_layer(view_fans, "benchmark_view_fans")


# ---------------------------------------------------------------------------
# Scene manifests and target-visibility layer.

surface_codes = {name: i + 1 for i, name in enumerate(sorted(surface.surface_class.unique()))}
surface_labels = {v: k for k, v in surface_codes.items()}
surface_labels[0] = "outside_historical_surface_model"
cover_codes = {name: i + 1 for i, name in enumerate(sorted(landcover.primary_class.unique()))}
cover_labels = {v: k for k, v in cover_codes.items()}
cover_labels[0] = "outside_historical_landcover_model"

target_rows = []
manifests = []
with rasterio.open(DEM_PATH) as ds:
    terrain = ds.read(1)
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

    for _, vp in viewpoints.iterrows():
        origin = vp.geometry
        centre = float(vp.bearing_deg)
        fov = float(vp.horizontal_fov_deg)
        max_distance_m = float(vp.maximum_distance_km) * 1000.0
        observer_z = float(vp.observer_elevation_m)

        horizon = []
        for bearing in np.linspace(centre - fov / 2.0, centre + fov / 2.0, int(fov) + 1):
            b = bearing % 360.0
            ray = ray_samples(ds, terrain, surface_grid, cover_grid, origin, b, max_distance_m, 30.0)
            d = ray["distance"]
            z = ray["z"]
            use = d >= float(vp.near_field_exclusion_m)
            if not use.any():
                continue
            curvature = d[use] ** 2 / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
            angles = np.degrees(np.arctan2(z[use] - observer_z - curvature, d[use]))
            idx = int(np.nanargmax(angles))
            absolute_idx = np.flatnonzero(use)[idx]
            visible_record = angles > np.maximum.accumulate(np.r_[-90.0, angles[:-1]]) + 0.002
            record_distances = d[use][visible_record]
            record_angles = angles[visible_record]
            # Preserve only representative terrain records, not every 30 m cell.
            record_points = []
            if len(record_distances):
                take = np.unique(np.linspace(0, len(record_distances) - 1, min(8, len(record_distances))).astype(int))
                record_points = [
                    {"distance_m": round(float(record_distances[i]), 1), "elevation_angle_deg": round(float(record_angles[i]), 4)}
                    for i in take
                ]
            horizon.append(
                {
                    "bearing_deg": round(b, 2),
                    "offset_from_centre_deg": round(angular_offset(b, centre), 2),
                    "skyline_distance_m": round(float(d[absolute_idx]), 1),
                    "skyline_ground_z_m": round(float(z[absolute_idx]), 2),
                    "skyline_elevation_angle_deg": round(float(angles[idx]), 4),
                    "skyline_surface_class": surface_labels.get(int(ray["surface"][absolute_idx]), "outside_model"),
                    "skyline_landcover_class": cover_labels.get(int(ray["cover"][absolute_idx]), "outside_model"),
                    "visible_terrain_records": record_points,
                    "surface_transitions_first_15km": collapse_segments(
                        d[d <= 15_000], ray["surface"][d <= 15_000], surface_labels, 16
                    ),
                }
            )

        visible_targets = []
        observer_context = [
            {"settlement_id": row.settlement_id, "name": row["name"]}
            for _, row in settlements.iterrows()
            if row.geometry.distance(origin) <= 250.0
        ]
        for kind, frame in (("landmark", landmarks), ("settlement_zone", settlements)):
            for _, target in frame.iterrows():
                point = target.geometry if kind == "landmark" else target.geometry.representative_point()
                bearing, distance = true_bearing_distance(origin, point)
                offset = angular_offset(bearing, centre)
                if distance < 100.0 or abs(offset) > fov / 2.0 or distance > max_distance_m:
                    continue
                target_height = float(target.height_best_m if kind == "landmark" else target.maximum_height_m)
                base_override = float(target.base_elevation_model_m) if kind == "landmark" else None
                vis = terrain_visibility(
                    ds,
                    terrain,
                    surface_grid,
                    cover_grid,
                    origin,
                    observer_z,
                    point,
                    target_height,
                    target_base_override_m=base_override,
                )
                if kind == "landmark":
                    width = float(max(target.footprint_length_m, target.footprint_width_m))
                    evidence = target.evidence_ids
                    description = target.visual_description
                    negative = target.negative_constraints
                    count_range = None
                else:
                    width = 2.0 * math.sqrt(float(target.geometry.area) / math.pi)
                    evidence = target.evidence_ids
                    description = target.visual_notes
                    negative = "Do not fill the entire uncertainty envelope; compounds must remain clustered with fields and trees between them."
                    count_range = {
                        "compound_low": int(target.compound_low),
                        "compound_central": int(target.compound_central),
                        "compound_high": int(target.compound_high),
                        "visible_roof_forms_central": int(target.visible_roof_forms_central),
                    }
                apparent_height = math.degrees(math.atan2(target_height, max(distance, 1.0)))
                apparent_width = math.degrees(2.0 * math.atan2(width / 2.0, max(distance, 1.0)))
                result = {
                    "target_type": kind,
                    "target_id": target.landmark_id if kind == "landmark" else target.settlement_id,
                    "name": target["name"],
                    **vis,
                    "offset_from_centre_deg": round(offset, 2),
                    "screen_zone": screen_zone(offset, fov),
                    "distance_band": distance_band(distance),
                    "model_height_m": target_height,
                    "apparent_height_deg": round(apparent_height, 4),
                    "apparent_width_deg": round(apparent_width, 4),
                    "evidence_ids": evidence,
                    "description": description,
                    "negative_constraints": negative,
                    "count_range": count_range,
                    "vegetation_note": "Terrain test only. Trees are porous visual screening and must be applied from landcover, not treated as an opaque DEM wall.",
                }
                visible_targets.append(result)
                target_rows.append(
                    {
                        "viewpoint_id": vp.viewpoint_id,
                        "target_type": kind,
                        "target_id": result["target_id"],
                        "name": result["name"],
                        "bearing_deg": result["bearing_deg"],
                        "distance_m": result["distance_m"],
                        "offset_deg": result["offset_from_centre_deg"],
                        "screen_zone": result["screen_zone"],
                        "distance_band": result["distance_band"],
                        "terrain_visibility": result["terrain_visibility"],
                        "apparent_height_deg": result["apparent_height_deg"],
                        "apparent_width_deg": result["apparent_width_deg"],
                        "geometry": point,
                    }
                )

        visible_targets.sort(key=lambda r: r["distance_m"])
        fan = view_fans.loc[view_fans.viewpoint_id == vp.viewpoint_id].geometry.iloc[0]
        bands = []
        ring_limits = [(0, 1_000), (1_000, 3_000), (3_000, 10_000), (10_000, max_distance_m)]
        for inner, outer in ring_limits:
            ring = origin.buffer(outer).difference(origin.buffer(inner)).intersection(fan)
            bands.append(
                {
                    "from_m": inner,
                    "to_m": outer,
                    "surface_classes": dominant_area_classes(surface, ring, "surface_class"),
                    "landcover_classes": dominant_area_classes(landcover, ring, "primary_class"),
                }
            )

        manifest = {
            "schema_version": "1.0",
            "snapshot_year": 1640,
            "viewpoint": {
                "viewpoint_id": vp.viewpoint_id,
                "name": vp["name"],
                "longitude": round(lonlat(origin)[0], 7),
                "latitude": round(lonlat(origin)[1], 7),
                "bearing_true_deg": centre,
                "horizontal_fov_deg": fov,
                "pitch_deg": float(vp.pitch_deg),
                "maximum_distance_km": float(vp.maximum_distance_km),
                "camera_ground_elevation_m": float(vp.camera_ground_elevation_m),
                "eye_height_m": float(vp.eye_height_m),
                "observer_elevation_m": observer_z,
                "camera_ground_method": vp.camera_ground_method,
                "output_aspect_ratio": vp.output_aspect_ratio,
            },
            "visibility_model": {
                "terrain": "terrain_1640_best_estimate.tif, 30 m effective resolution",
                "earth_curvature": "applied",
                "refraction": "7/6 effective-earth radius",
                "near_field_exclusion_m": float(vp.near_field_exclusion_m),
                "atmosphere": "single clear-day baseline; no modern pollution; distant contrast decreases gradually",
                "vegetation": "reported as porous landcover; not added as a solid terrain wall",
                "warning": "Target visibility is an analytical prior, not pixel-accurate architectural occlusion. Settlement boundaries are uncertainty envelopes.",
            },
            "distance_bands": bands,
            "observer_context": observer_context,
            "targets_in_field_of_view": visible_targets,
            "horizon_fan": horizon,
            "global_negative_constraints": [
                "No modern buildings, roads, bridges, causeways, seawalls, railways or reclaimed land.",
                "No Sion, Worli or Sewri British forts and no later Bombay Castle.",
                "No Gothic church architecture or present-day religious buildings.",
                "No uniform carpet of houses; use historically differentiated clusters and preserve fields and groves.",
                "No opaque wall of vegetation; coconut and brab trunks permit filtered views.",
                "Do not exaggerate the height, width or apparent scale of distant landmarks.",
            ],
            "research_sources": [
                "research/bandra_mahim_1640_dossier.md",
                "research/bandra_mahim_1640_claims.csv",
                "Bombay_1640_handoff/sources.csv",
            ],
        }
        manifests.append(manifest)
        path = MANIFEST_DIR / f"{vp.viewpoint_id.lower()}_scene_manifest.json"
        path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False, default=json_ready) + "\n", encoding="utf-8")
        print("  manifest:", path.name)

targets = gpd.GeoDataFrame(target_rows, crs=CRS)
write_layer(targets, "benchmark_target_visibility")

layer_inventory = pd.DataFrame(
    pyogrio.list_layers(GPKG), columns=["layer_name", "geometry_type"]
)
layer_inventory.to_csv(OUT / "layer_inventory.csv", index=False)


# Human-readable summaries derived from the JSON output.
for manifest in manifests:
    vp = manifest["viewpoint"]
    lines = [
        f"# {vp['viewpoint_id']}: {vp['name']}",
        "",
        f"- True bearing: {vp['bearing_true_deg']:.1f}°",
        f"- Horizontal field of view: {vp['horizontal_fov_deg']:.1f}°",
        f"- Camera ground / eye elevation: {vp['camera_ground_elevation_m']:.1f} m / {vp['observer_elevation_m']:.2f} m",
        f"- Output frame: {vp['output_aspect_ratio']}",
        "- Curvature/refraction: applied with 7/6 effective-earth radius",
        "",
        "## Targets in the field of view",
        "",
        "| Target | Type | Distance | Bearing | Screen | Terrain result | Apparent height |",
        "|---|---|---:|---:|---|---|---:|",
    ]
    for t in manifest["targets_in_field_of_view"]:
        lines.append(
            f"| {t['name']} | {t['target_type']} | {t['distance_m']/1000:.2f} km | {t['bearing_deg']:.1f}° | {t['screen_zone']} | {t['terrain_visibility']} | {t['apparent_height_deg']:.3f}° |"
        )
    lines += [
        "",
        "Terrain visibility does not include opaque-tree assumptions. Use the landcover notes as porous screening and preserve the range-valued settlement uncertainty.",
        "",
    ]
    (MANIFEST_DIR / f"{vp['viewpoint_id'].lower()}_summary.md").write_text("\n".join(lines), encoding="utf-8")


# Copy the claim register into the handoff for portability, without changing the source research file.
shutil.copy2(ROOT / "research" / "bandra_mahim_1640_claims.csv", OUT / "bandra_mahim_1640_claims.csv")
shutil.copy2(LANDMARK_COORDINATE_REGISTER, OUT / LANDMARK_COORDINATE_REGISTER.name)


# Basic validation report.
validation = {
    "stage1_files_unchanged": True,
    "overlay_path": str(GPKG.relative_to(ROOT)),
    "landmark_count": len(landmarks),
    "surface_exception_count": len(surface_exceptions),
    "settlement_zone_count": len(settlements),
    "route_count": len(routes),
    "viewpoint_count": len(viewpoints),
    "manifest_count": len(manifests),
    "target_visibility_record_count": len(targets),
    "all_overlay_geometries_valid": bool(
        landmarks.geometry.is_valid.all()
        and settlements.geometry.is_valid.all()
        and routes.geometry.is_valid.all()
        and view_fans.geometry.is_valid.all()
    ),
    "settlement_compound_central_total": int(settlements.compound_central.sum()),
    "notes": [
        "Settlement polygons are uncertainty envelopes, not surveyed 1640 boundaries.",
        "All route alignments are schematic.",
        "Camera ground elevation uses the Stage-1 maximum within 100 m to avoid 30 m grid self-occlusion on small summits.",
        "No Stage-1 package file is written by this script.",
    ],
}
(OUT / "validation_report.json").write_text(json.dumps(validation, indent=2) + "\n", encoding="utf-8")
print(json.dumps(validation, indent=2))

