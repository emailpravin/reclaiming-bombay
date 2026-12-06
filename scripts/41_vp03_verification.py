"""Create the VP03 geographic verification package and plate.

Inputs:
  - Stage-1 surface, landcover and terrain
  - Bandra–Mahim Stage-2 overlay and VP03 scene manifest

Outputs in Bombay_1640_stage2_bandra_mahim/:
  - vp03_verification.gpkg
  - vp03_render_manifest.json
  - vp03_geographic_verification.png

Run after scripts/40_stage2_bandra_mahim.py with the QGIS Python wrapper.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import numpy as np
import pandas as pd
import pyogrio
import rasterio
from pyproj import Geod, Transformer
from rasterio.features import geometry_mask
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import nearest_points, unary_union


ROOT = Path(__file__).resolve().parents[1]
STAGE1 = ROOT / "Bombay_1640_handoff"
STAGE2 = ROOT / "Bombay_1640_stage2_bandra_mahim"
STAGE1_GPKG = STAGE1 / "bombay_1640.gpkg"
STAGE2_GPKG = STAGE2 / "bandra_mahim_stage2.gpkg"
VERIFY_GPKG = STAGE2 / "vp03_verification.gpkg"
MANIFEST_PATH = STAGE2 / "scene_manifests" / "vp03_scene_manifest.json"
RENDER_MANIFEST_PATH = STAGE2 / "vp03_render_manifest.json"
PLATE_PATH = STAGE2 / "vp03_geographic_verification.png"
DEM_PATH = STAGE1 / "terrain_1640_best_estimate.tif"
CRS = "EPSG:32643"
GEOD = Geod(ellps="WGS84")
TO_UTM = Transformer.from_crs(4326, 32643, always_xy=True)
TO_LL = Transformer.from_crs(32643, 4326, always_xy=True)
R_EARTH = 6_371_008.8
REFRACTION_EFFECTIVE_RADIUS = 7.0 / 6.0


def ll(lon: float, lat: float) -> Point:
    return Point(*TO_UTM.transform(lon, lat))


def lonlat(point: Point) -> tuple[float, float]:
    return TO_LL.transform(point.x, point.y)


def bearing_distance(a: Point, b: Point) -> tuple[float, float]:
    lon1, lat1 = lonlat(a)
    lon2, lat2 = lonlat(b)
    az, _, distance = GEOD.inv(lon1, lat1, lon2, lat2)
    return az % 360.0, distance


def offset(bearing: float, centre: float) -> float:
    return ((bearing - centre + 180.0) % 360.0) - 180.0


def destination(origin: Point, bearing: float, distance_m: float) -> Point:
    lon0, lat0 = lonlat(origin)
    lon, lat, _ = GEOD.fwd(lon0, lat0, bearing, distance_m)
    return ll(lon, lat)


def fan_polygon(origin: Point, centre: float, fov: float, radius_m: float) -> Polygon:
    bearings = np.linspace(centre - fov / 2.0, centre + fov / 2.0, 121)
    arc = [destination(origin, b % 360.0, radius_m) for b in bearings]
    return Polygon([(origin.x, origin.y), *[(p.x, p.y) for p in arc], (origin.x, origin.y)])


def point_in_fov(point: Point, origin: Point, centre: float, fov: float, max_distance_m: float) -> tuple[bool, float, float, float]:
    bearing, distance = bearing_distance(origin, point)
    off = offset(bearing, centre)
    return abs(off) <= fov / 2.0 and distance <= max_distance_m, bearing, distance, off


def sample_points(poly, count: int, rng: np.random.Generator) -> list[Point]:
    minx, miny, maxx, maxy = poly.bounds
    points = []
    attempts = 0
    while len(points) < count and attempts < count * 500:
        p = Point(rng.uniform(minx, maxx), rng.uniform(miny, maxy))
        if poly.contains(p):
            points.append(p)
        attempts += 1
    if len(points) != count:
        raise RuntimeError(f"Could place only {len(points)} of {count} points")
    return points


def component_for_locator(components: list, locator: Point):
    containing = [geom for geom in components if geom.buffer(1.0).contains(locator)]
    if containing:
        return max(containing, key=lambda g: g.area)
    return min(components, key=lambda g: g.distance(locator))


def angular_span(poly, origin: Point, centre: float, fov: float) -> tuple[float, float]:
    geoms = list(poly.geoms) if poly.geom_type == "MultiPolygon" else [poly]
    offsets = []
    for geom in geoms:
        coords = list(geom.exterior.coords)[:: max(1, len(geom.exterior.coords) // 300)]
        for x, y in coords:
            b, _ = bearing_distance(origin, Point(x, y))
            o = offset(b, centre)
            if abs(o) <= fov / 2.0 + 3.0:
                offsets.append(o)
    return (min(offsets), max(offsets)) if offsets else (float("nan"), float("nan"))


def apparent_top_angle(poly, origin: Point, observer_z: float, ds: rasterio.DatasetReader, terrain: np.ndarray) -> tuple[float, float]:
    mask = geometry_mask([poly], out_shape=terrain.shape, transform=ds.transform, invert=True)
    rows, cols = np.nonzero(mask & (terrain != ds.nodata))
    if not len(rows):
        return float("nan"), float("nan")
    # Thin large components for an efficient but spatially complete check.
    take = np.arange(0, len(rows), max(1, len(rows) // 20_000))
    rows = rows[take]
    cols = cols[take]
    xs, ys = rasterio.transform.xy(ds.transform, rows, cols, offset="center")
    angles = []
    distances = []
    for x, y, z in zip(xs, ys, terrain[rows, cols]):
        _, d = bearing_distance(origin, Point(x, y))
        if d < 1.0:
            continue
        drop = d * d / (2.0 * R_EARTH * REFRACTION_EFFECTIVE_RADIUS)
        angles.append(math.degrees(math.atan2(float(z) - observer_z - drop, d)))
        distances.append(d)
    i = int(np.nanargmax(angles))
    return float(angles[i]), float(distances[i])


def write_layer(gdf: gpd.GeoDataFrame, layer: str) -> None:
    pyogrio.write_dataframe(gdf, VERIFY_GPKG, layer=layer, driver="GPKG", promote_to_multi=False)


surface = gpd.read_file(STAGE1_GPKG, layer="surface_1640")
landcover = gpd.read_file(STAGE1_GPKG, layer="landcover_1640")
stage1_landmarks = gpd.read_file(STAGE1_GPKG, layer="landmark_model_1640")
stage2_landmarks = gpd.read_file(STAGE2_GPKG, layer="landmarks_stage2")
settlements = gpd.read_file(STAGE2_GPKG, layer="settlement_zones_stage2")
routes = gpd.read_file(STAGE2_GPKG, layer="routes_stage2")
viewpoints = gpd.read_file(STAGE2_GPKG, layer="benchmark_viewpoints")
base_manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))

vp = viewpoints.loc[viewpoints.viewpoint_id == "VP03"].iloc[0]
origin = vp.geometry
centre = float(vp.bearing_deg)
fov = float(vp.horizontal_fov_deg)
observer_z = float(vp.observer_elevation_m)
fan7 = fan_polygon(origin, centre, fov, 7_000.0)


# ---------------------------------------------------------------------------
# Named landforms from the Stage-1 reconstructed dry surface.

dry_union = unary_union(surface.loc[surface.surface_class == "dry_land", "geometry"])
dry_components = list(dry_union.geoms) if dry_union.geom_type == "MultiPolygon" else [dry_union]

worli_locator = stage1_landmarks.loc[stage1_landmarks.name == "Worli Fort"].geometry.iloc[0]
mahim_locator = stage1_landmarks.loc[stage1_landmarks.name.str.startswith("Mahim fort")].geometry.iloc[0]
pali_locator = origin
worli = component_for_locator(dry_components, worli_locator)
mahim = component_for_locator(dry_components, mahim_locator)
salsette = component_for_locator(dry_components, pali_locator)

gap_a, gap_b = nearest_points(salsette, worli)
gap_midpoint = Point((gap_a.x + gap_b.x) / 2.0, (gap_a.y + gap_b.y) / 2.0)
lands_end = ll(72.81845, 19.04189)
arabian_sea = destination(lands_end, 245.0, 1_400.0)

named_landforms = gpd.GeoDataFrame(
    [
        {"feature_id": "VP03_LF01", "name": "Worli island", "feature_type": "island", "presence_in_frame": "visible low beyond Land's End", "confidence": "high_geometry_medium_1640_shore", "geometry": worli},
        {"feature_id": "VP03_LF02", "name": "Mahim island", "feature_type": "island", "presence_in_frame": "outside or at extreme left of this southwest-biased frame", "confidence": "high_geometry_medium_1640_shore", "geometry": mahim},
        {"feature_id": "VP03_LF03", "name": "Bandra / Salsette foreground land", "feature_type": "main_island", "presence_in_frame": "foreground and middle distance", "confidence": "high_geometry_medium_1640_shore", "geometry": salsette.intersection(origin.buffer(8_000))},
    ],
    crs=CRS,
)

named_points = gpd.GeoDataFrame(
    [
        {"feature_id": "VP03_GP01", "name": "Land's End", "feature_type": "rocky_headland", "geometry": lands_end},
        {"feature_id": "VP03_GP02", "name": "Bandra–Worli sea gap", "feature_type": "open_water_gap", "geometry": gap_midpoint},
        {"feature_id": "VP03_GP03", "name": "Arabian Sea", "feature_type": "open_sea", "geometry": arabian_sea},
        {"feature_id": "VP03_GP04", "name": "Worli low ridge", "feature_type": "distant_island_ridge", "geometry": worli_locator},
    ],
    crs=CRS,
)


# ---------------------------------------------------------------------------
# Deterministic visual compound distribution for the verification plate.

rng = np.random.default_rng(1640)
zone_ids = ["BM_ST02", "BM_ST03", "BM_ST04", "BM_ST06", "BM_ST07"]
compound_rows = []
for _, zone in settlements.loc[settlements.settlement_id.isin(zone_ids)].iterrows():
    count = int(zone.compound_high)
    for i, point in enumerate(sample_points(zone.geometry, count, rng), start=1):
        inside, bearing, distance, off = point_in_fov(point, origin, centre, fov, 7_000.0)
        renderable = inside and distance >= 100.0
        compound_rows.append(
            {
                "compound_id": f"{zone.settlement_id}_C{i:03d}",
                "settlement_id": zone.settlement_id,
                "settlement_name": zone["name"],
                "model_role": "procedural visual marker, not a historical house coordinate",
                "bearing_deg": round(bearing, 2),
                "distance_m": round(distance, 1),
                "offset_deg": round(off, 2),
                "inside_vp03_fov": bool(inside),
                "renderable_vp03": bool(renderable),
                "roof_forms_per_compound": 1.55,
                "geometry": point,
            }
        )
compounds = gpd.GeoDataFrame(compound_rows, crs=CRS)
renderable_compounds = compounds.loc[compounds.renderable_vp03].copy()


# ---------------------------------------------------------------------------
# Named geography screen-space model.

with rasterio.open(DEM_PATH) as ds:
    terrain = ds.read(1)
    worli_bearing, worli_distance = bearing_distance(origin, worli_locator)
    worli_min_off, worli_max_off = angular_span(worli, origin, centre, fov)
    worli_top_angle, worli_top_distance = apparent_top_angle(worli, origin, observer_z, ds, terrain)

    gap_bearing, gap_distance = bearing_distance(origin, gap_midpoint)
    lands_end_bearing, lands_end_distance = bearing_distance(origin, lands_end)

named_geography = [
    {
        "name": "Worli island",
        "bearing_deg": round(worli_bearing, 2),
        "distance_to_locator_m": round(worli_distance, 1),
        "screen_offset_min_deg": round(worli_min_off, 2),
        "screen_offset_max_deg": round(worli_max_off, 2),
        "maximum_terrain_elevation_angle_deg": round(worli_top_angle, 4),
        "distance_of_highest_visible_ground_m": round(worli_top_distance, 1),
        "render_instruction": "low island/ridge behind Land's End, clearly separated by water; no Worli Fort in 1640",
    },
    {
        "name": "Bandra–Worli sea gap",
        "bearing_deg": round(gap_bearing, 2),
        "distance_to_gap_midpoint_m": round(gap_distance, 1),
        "screen_offset_deg": round(offset(gap_bearing, centre), 2),
        "render_instruction": "preserve a low but unambiguous strip of water between the Bandra headland and Worli",
    },
    {
        "name": "Land's End",
        "bearing_deg": round(lands_end_bearing, 2),
        "distance_m": round(lands_end_distance, 1),
        "screen_offset_deg": round(offset(lands_end_bearing, centre), 2),
        "render_instruction": "rocky basalt headland with low shore battery and the visible linked upper lookout",
    },
    {
        "name": "Mahim island",
        "render_instruction": "do not pull Mahim into this composition; it lies outside or at the extreme left edge of the southwest-biased frame",
    },
    {
        "name": "Other Bombay islands",
        "render_instruction": "no invented western chain; any land beyond Worli must remain very low, subdued and farther east/south on the horizon",
    },
]

render_manifest = {
    "schema_version": "1.0",
    "base_scene_manifest": "scene_manifests/vp03_scene_manifest.json",
    "viewpoint_id": "VP03",
    "purpose": "locked geographic composition prior to artistic image generation",
    "reference_policy": {
        "allowed": [
            "Stage-1 and Stage-2 geospatial data",
            "historical research claims and textual architectural constraints",
            "vp03_geographic_verification.png as an abstract plan/scale diagram only",
            "James Wales historical aquatints solely as a general medium and period-style reference",
        ],
        "forbidden": [
            "all old or modern photographs supplied earlier in the project",
            "all previous AI paintings, generated reconstructions and visual renditions",
            "copying composition, buildings, coastline or horizon from any earlier generated image",
        ],
    },
    "named_geography": named_geography,
    "procedural_compounds": {
        "candidate_compounds_in_selected_zones": int(len(compounds)),
        "compound_markers_inside_frame": int(len(renderable_compounds)),
        "estimated_visible_roof_forms": int(round(len(renderable_compounds) * 1.55)),
        "distribution": renderable_compounds.groupby("settlement_name").size().to_dict(),
        "warning": "Markers encode density and scale only. They are not historical building coordinates and must not appear as a uniform grid.",
    },
    "terrain_visibility": {
        "shore_battery": "low Baluarte platform is terrain-occluded from this precise camera",
        "upper_lookout": "linked upper lookout is terrain-visible and carries the fort's visual identity",
        "worli": "low distant island landform; no British Worli Fort",
    },
    "base_manifest": base_manifest,
}
RENDER_MANIFEST_PATH.write_text(json.dumps(render_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


# ---------------------------------------------------------------------------
# Verification GeoPackage.

if VERIFY_GPKG.exists():
    VERIFY_GPKG.unlink()
write_layer(named_landforms, "named_landforms")
write_layer(named_points, "named_geography_points")
write_layer(compounds, "procedural_compounds_vp03")


# ---------------------------------------------------------------------------
# Two-part verification plate: projected plan and screen-angle skyline.

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.titlesize": 12,
    "axes.labelsize": 9,
})
fig = plt.figure(figsize=(10, 12.5), dpi=200, facecolor="#f6f2e8")
gs = fig.add_gridspec(2, 1, height_ratios=[1.8, 1.0], hspace=0.17, left=0.07, right=0.96, top=0.93, bottom=0.09)
ax = fig.add_subplot(gs[0])
ax.set_facecolor("#cbdbe0")

# Plan extent from the 7 km fan with a modest margin.
minx, miny, maxx, maxy = fan7.bounds
margin = 550.0
extent = (minx - margin, miny - margin, maxx + margin, maxy + margin)
region_box = Polygon([(extent[0], extent[1]), (extent[2], extent[1]), (extent[2], extent[3]), (extent[0], extent[3])])

surf = surface[surface.intersects(region_box)]
surface_colors = {
    "permanent_water": "#cbdbe0",
    "river_or_creek": "#b8cfd5",
    "intertidal": "#b9aa8c",
    "dry_land": "#e2d8bd",
}
for cls, color in surface_colors.items():
    subset = surf[surf.surface_class == cls]
    if len(subset):
        subset.plot(ax=ax, color=color, edgecolor="none", zorder=1)

lc = landcover[landcover.intersects(region_box)]
cover_colors = {
    "rice_field": "#b7c991",
    "coconut_palmyra_grove": "#6e9466",
    "orchard_or_village_garden": "#86a872",
    "scrub": "#aaa77d",
    "hill_woodland": "#789369",
    "mangrove": "#486e5c",
    "rocky_foreshore": "#5f5d58",
    "beach_and_dune": "#d9c89c",
}
for cls, color in cover_colors.items():
    subset = lc[lc.primary_class == cls]
    if len(subset):
        subset.plot(ax=ax, color=color, edgecolor="none", alpha=0.82, zorder=2)

# Frame, range arcs, settlement envelopes, routes and compounds.
gpd.GeoSeries([fan7], crs=CRS).plot(ax=ax, facecolor="#d8904418", edgecolor="#9a5f2a", linewidth=1.4, zorder=4)
for distance, label in ((1_000, "1 km"), (3_000, "3 km"), (5_000, "5 km")):
    arc = origin.buffer(distance).boundary.intersection(fan7)
    gpd.GeoSeries([arc], crs=CRS).plot(ax=ax, color="#6b675f", linewidth=0.6, linestyle=(0, (2, 3)), zorder=5)
    p = destination(origin, centre + fov / 2.0 - 1.0, distance)
    ax.text(p.x, p.y, label, fontsize=7, color="#5d5952", ha="right", va="bottom", zorder=9)

settlements[settlements.intersects(region_box)].plot(ax=ax, facecolor="none", edgecolor="#7d4d32", linewidth=0.9, linestyle="--", zorder=6)
routes[routes.intersects(region_box)].plot(ax=ax, color="#7b6a4f", linewidth=0.7, linestyle=(0, (4, 3)), zorder=6)
renderable_compounds.plot(ax=ax, color="#663f2e", marker="s", markersize=3.2, alpha=0.72, zorder=7)

# Worli and Mahim outlines.
gpd.GeoSeries([worli], crs=CRS).plot(ax=ax, facecolor="none", edgecolor="#30302d", linewidth=1.6, zorder=8)
gpd.GeoSeries([mahim], crs=CRS).plot(ax=ax, facecolor="none", edgecolor="#77736c", linewidth=0.8, zorder=3)

# Landmarks in frame.
target_landmarks = stage2_landmarks[stage2_landmarks.apply(lambda r: point_in_fov(r.geometry, origin, centre, fov, 7_000)[0], axis=1)]
target_landmarks.plot(ax=ax, color="#8c2f26", marker="^", markersize=34, edgecolor="#f6f2e8", linewidth=0.6, zorder=10)

label_offsets = {
    "St Andrew's Church, Bandra": (-18, 12),
    "Mount Mary chapel": (-76, 12),
    "Baluarte do Nome de Jesus": (10, -18),
    "Bandra upper lookout tower": (12, 12),
}
for _, row in target_landmarks.iterrows():
    if row["name"] not in label_offsets:
        continue
    dx, dy = label_offsets[row["name"]]
    ax.annotate(row["name"].replace(", Bandra", ""), (row.geometry.x, row.geometry.y), xytext=(dx, dy), textcoords="offset points", fontsize=7.5, color="#332f2a", ha="left", va="center", arrowprops=dict(arrowstyle="-", color="#6d655c", lw=0.5), zorder=11)

# Named geography labels.
ax.annotate("Worli island\n(low; no 1640 fort)", (worli_locator.x, worli_locator.y), xytext=(16, -2), textcoords="offset points", fontsize=8.5, weight="bold", color="#292927", zorder=12)
ax.annotate("sea gap", (gap_midpoint.x, gap_midpoint.y), xytext=(10, -18), textcoords="offset points", fontsize=8, color="#365a63", arrowprops=dict(arrowstyle="-", color="#466c75", lw=0.7), zorder=12)
ax.annotate("Land's End", (lands_end.x, lands_end.y), xytext=(-46, -26), textcoords="offset points", fontsize=8, color="#332f2a", arrowprops=dict(arrowstyle="-", color="#6d655c", lw=0.6), zorder=12)
ax.text(arabian_sea.x, arabian_sea.y, "Arabian Sea", color="#42656e", fontsize=9, fontstyle="italic", ha="center", zorder=8)

# Observer and sight direction.
look = destination(origin, centre, 550.0)
ax.scatter([origin.x], [origin.y], s=70, marker="*", color="#9e2f26", edgecolor="#f6f2e8", linewidth=0.8, zorder=14)
ax.annotate("Pali Hill camera", (origin.x, origin.y), xytext=(-10, 14), textcoords="offset points", fontsize=8.5, weight="bold", ha="right", zorder=14)
ax.annotate("", xy=(look.x, look.y), xytext=(origin.x, origin.y), arrowprops=dict(arrowstyle="-|>", color="#9e2f26", lw=1.5), zorder=13)

# Scale bar and north arrow.
sx = extent[0] + 300
sy = extent[1] + 300
ax.plot([sx, sx + 1_000], [sy, sy], color="#262522", linewidth=3, zorder=20)
ax.plot([sx, sx, sx + 1_000, sx + 1_000], [sy - 25, sy + 25, sy - 25, sy + 25], color="#262522", linewidth=1, zorder=20)
ax.text(sx + 500, sy + 70, "1 km", ha="center", va="bottom", fontsize=8, zorder=20)
nx = extent[2] - 330
ny = extent[3] - 620
ax.annotate("N", xy=(nx, ny + 330), xytext=(nx, ny), ha="center", va="center", fontsize=9, weight="bold", arrowprops=dict(arrowstyle="-|>", lw=1.3, color="#262522"), zorder=20)

ax.set_xlim(extent[0], extent[2])
ax.set_ylim(extent[1], extent[3])
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
ax.set_title("A. Plan verification — reconstructed 1640 surface, settlements and 60° camera fan", loc="left", pad=8, weight="bold")
ax.text(0.995, 0.012, f"{len(renderable_compounds)} procedural compounds in frame · density markers, not house coordinates", transform=ax.transAxes, ha="right", va="bottom", fontsize=7.5, color="#4e4942")


# Screen-angle panel.
ax2 = fig.add_subplot(gs[1])
ax2.set_facecolor("#f6f2e8")
horizon = pd.DataFrame(base_manifest["horizon_fan"])
ax2.fill_between(horizon.offset_from_centre_deg, -2.2, horizon.skyline_elevation_angle_deg, color="#b7b09f", alpha=0.72, zorder=1)
ax2.plot(horizon.offset_from_centre_deg, horizon.skyline_elevation_angle_deg, color="#33322f", linewidth=1.2, zorder=3, label="terrain skyline")
ax2.axhline(0, color="#567782", linewidth=0.75, linestyle=(0, (3, 3)), zorder=2)

# Worli angular band.
ax2.axvspan(worli_min_off, worli_max_off, color="#51685a", alpha=0.17, zorder=2)
ax2.text((worli_min_off + worli_max_off) / 2.0, min(0.85, worli_top_angle + 0.25), "Worli island", ha="center", va="bottom", fontsize=8, color="#334039", weight="bold")

targets = base_manifest["targets_in_field_of_view"]
target_labels = {
    "Ranwar": "Ranwar",
    "St Andrew–Chimbai": "Chimbai",
    "St Andrew's Church, Bandra": "St Andrew's",
    "Mount Mary chapel": "Mount Mary",
    "Bandra upper lookout tower": "upper lookout",
    "Baluarte do Nome de Jesus": "shore battery\n(hidden)",
}
label_level = {
    "Ranwar": 0.95,
    "Chimbai": 0.72,
    "St Andrew's": 1.12,
    "Mount Mary": 0.58,
    "upper lookout": 0.86,
    "shore battery\n(hidden)": 0.35,
}
for target in targets:
    if target["name"] not in target_labels:
        continue
    label = target_labels[target["name"]]
    x = target["offset_from_centre_deg"]
    base_y = target["target_base_angle_deg"]
    top_y = target["target_top_angle_deg"]
    visible = target["terrain_visibility"] != "terrain_occluded"
    color = "#8c2f26" if visible else "#77736c"
    ax2.plot([x, x], [base_y, top_y], color=color, linewidth=3.2 if target["target_type"] == "landmark" else 5.0, alpha=0.9 if visible else 0.55, zorder=5)
    ylab = label_level[label]
    ax2.annotate(label, xy=(x, top_y), xytext=(x, ylab), textcoords="data", fontsize=7.5, ha="center", va="bottom", color="#342f2b", arrowprops=dict(arrowstyle="-", color="#777066", lw=0.5), zorder=7)

ax2.set_xlim(-30, 30)
ax2.set_ylim(-2.2, 1.45)
ax2.set_xlabel("Position across the 60° image frame (degrees from centre)")
ax2.set_ylabel("Elevation angle from camera (degrees)")
ax2.grid(axis="y", color="#c7c0b3", linewidth=0.5, linestyle=":")
ax2.set_title("B. Screen-space verification — terrain skyline and apparent landmark scale", loc="left", pad=8, weight="bold")
ax2.legend(handles=[
    Line2D([0], [0], color="#33322f", lw=1.2, label="terrain skyline"),
    Line2D([0], [0], color="#8c2f26", lw=3.2, label="terrain-visible landmark"),
    Line2D([0], [0], color="#77736c", lw=3.2, alpha=0.55, label="terrain-occluded component"),
], loc="lower left", frameon=False, fontsize=7.5, ncol=3)

fig.suptitle("VP03 · Pali Hill looking south–southwest, Bandra c. 1640", x=0.07, ha="left", fontsize=16, weight="bold", color="#25231f")
fig.text(0.07, 0.947, "True bearing 196.6° · 60° horizontal field · camera eye 38.95 m · 7/6-earth refraction", ha="left", va="bottom", fontsize=9, color="#585249")
fig.text(0.07, 0.018, "Verification plate, not an artistic reconstruction. Stage-1 terrain/surface plus Stage-2 researched landmarks and settlement ranges. The low shore battery is hidden from this precise camera; its linked upper lookout is visible. Vegetation remains porous screening.", ha="left", va="bottom", fontsize=7.5, color="#544f48", wrap=True)

fig.savefig(PLATE_PATH, dpi=200, facecolor=fig.get_facecolor())
plt.close(fig)

print(json.dumps({
    "plate": str(PLATE_PATH.relative_to(ROOT)),
    "verification_gpkg": str(VERIFY_GPKG.relative_to(ROOT)),
    "render_manifest": str(RENDER_MANIFEST_PATH.relative_to(ROOT)),
    "candidate_compounds": int(len(compounds)),
    "renderable_compounds": int(len(renderable_compounds)),
    "estimated_visible_roof_forms": int(round(len(renderable_compounds) * 1.55)),
    "worli_bearing_deg": round(worli_bearing, 2),
    "worli_distance_m": round(worli_distance, 1),
    "worli_screen_span_deg": [round(worli_min_off, 2), round(worli_max_off, 2)],
    "sea_gap_bearing_deg": round(gap_bearing, 2),
}, indent=2))

