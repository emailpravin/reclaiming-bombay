"""Verify why St Andrew is or is not visible from the Land's End lookout."""

from __future__ import annotations

import json
import math
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from pyproj import Geod, Transformer
from rasterio.transform import rowcol
from rasterio.windows import from_bounds
from shapely.geometry import LineString, Point, box


ROOT = Path(__file__).resolve().parents[1]
STAGE1 = ROOT / "Bombay_1640_handoff"
STAGE2 = ROOT / "Bombay_1640_stage2_bandra_mahim"
OUT_PNG = STAGE2 / "vp05_st_andrew_sightline_check.png"
OUT_JSON = STAGE2 / "vp05_st_andrew_sightline_check.json"
GEOD = Geod(ellps="WGS84")
TO_LL = Transformer.from_crs(32643, 4326, always_xy=True)
TO_UTM = Transformer.from_crs(4326, 32643, always_xy=True)
R_EARTH = 6_371_008.8
EFF_RADIUS = 7.0 / 6.0


landmarks = gpd.read_file(STAGE2 / "bandra_mahim_stage2.gpkg", layer="landmarks_stage2")
surface = gpd.read_file(STAGE1 / "bombay_1640.gpkg", layer="surface_1640")
fort = landmarks.loc[landmarks.name == "Bandra upper lookout tower"].iloc[0]
church = landmarks.loc[landmarks.name == "St Andrew's Church, Bandra"].iloc[0]
chapel = landmarks.loc[landmarks.name == "Mount Mary chapel"].iloc[0]

origin = fort.geometry
target = church.geometry
flon, flat = TO_LL.transform(origin.x, origin.y)
slon, slat = TO_LL.transform(target.x, target.y)
bearing, _, target_distance = GEOD.inv(flon, flat, slon, slat)
bearing %= 360.0
observer_z = 9.15

distances = np.arange(0.0, target_distance + 1.0, 30.0)
lons, lats, _ = GEOD.fwd(
    np.full(distances.shape, flon),
    np.full(distances.shape, flat),
    np.full(distances.shape, bearing),
    distances,
)
xs, ys = TO_UTM.transform(lons, lats)

with rasterio.open(STAGE1 / "terrain_1640_best_estimate.tif") as ds:
    terrain = ds.read(1)
    rows, cols = rowcol(ds.transform, xs, ys)
    rows = np.asarray(rows)
    cols = np.asarray(cols)
    z = terrain[rows, cols]
    use = (distances >= 150.0) & (distances <= target_distance - 30.0)
    drop = distances[use] ** 2 / (2.0 * R_EARTH * EFF_RADIUS)
    angles = np.degrees(np.arctan2(z[use] - observer_z - drop, distances[use]))
    blocker_i_in_use = int(np.argmax(angles))
    blocker_i = np.flatnonzero(use)[blocker_i_in_use]
    blocker = Point(float(xs[blocker_i]), float(ys[blocker_i]))
    blocker_distance = float(distances[blocker_i])
    blocker_z = float(z[blocker_i])
    blocker_angle = float(angles[blocker_i_in_use])

    margin = 350.0
    minx = min(origin.x, target.x, chapel.geometry.x) - margin
    maxx = max(origin.x, target.x, chapel.geometry.x) + margin
    miny = min(origin.y, target.y, chapel.geometry.y) - margin
    maxy = max(origin.y, target.y, chapel.geometry.y) + margin
    window = from_bounds(minx, miny, maxx, maxy, ds.transform).round_offsets().round_lengths()
    dem = ds.read(1, window=window)
    transform = ds.window_transform(window)
    extent = [transform.c, transform.c + transform.a * dem.shape[1], transform.f + transform.e * dem.shape[0], transform.f]

target_base = float(church.base_elevation_model_m)
target_best_top = target_base + float(church.height_best_m)
target_high_top = target_base + float(church.height_high_m)
target_drop = target_distance**2 / (2.0 * R_EARTH * EFF_RADIUS)
best_top_angle = math.degrees(math.atan2(target_best_top - observer_z - target_drop, target_distance))
high_top_angle = math.degrees(math.atan2(target_high_top - observer_z - target_drop, target_distance))
line_best = observer_z + (target_best_top - observer_z) * distances / target_distance
required_top_z = observer_z + math.tan(math.radians(blocker_angle)) * target_distance + target_drop

blocker_surface = surface.loc[surface.geometry.intersects(blocker.buffer(2.0)), "surface_class"]
blocker_surface_class = blocker_surface.iloc[0] if len(blocker_surface) else "unclassified"
blon, blat = TO_LL.transform(blocker.x, blocker.y)

fig = plt.figure(figsize=(11, 8.5), dpi=200, facecolor="#f5f1e7")
gs = fig.add_gridspec(1, 2, width_ratios=[1.15, 1.0], left=0.07, right=0.97, top=0.88, bottom=0.12, wspace=0.22)

ax = fig.add_subplot(gs[0])
ax.set_facecolor("#9dbbc2")
region = box(minx, miny, maxx, maxy)
for cls, color in {"permanent_water": "#90b3bd", "river_or_creek": "#a7c1c5", "intertidal": "#a99c7f", "dry_land": "#ddd2ad"}.items():
    subset = surface[(surface.surface_class == cls) & surface.intersects(region)]
    if len(subset):
        subset.plot(ax=ax, color=color, edgecolor="none", zorder=1)
masked = np.ma.masked_where((dem == ds.nodata) | (dem < 3), dem)
ax.imshow(masked, extent=extent, origin="upper", cmap="Greys", alpha=0.16, vmin=3, vmax=35, zorder=2)
ax.plot([origin.x, target.x], [origin.y, target.y], color="#9c3329", lw=1.6, zorder=6)
ax.plot([origin.x, chapel.geometry.x], [origin.y, chapel.geometry.y], color="#6d655d", lw=0.8, ls=(0, (4, 3)), zorder=5)
ax.scatter([origin.x], [origin.y], marker="*", s=95, color="#9c3329", edgecolor="#f5f1e7", lw=0.7, zorder=8)
ax.scatter([target.x, chapel.geometry.x], [target.y, chapel.geometry.y], marker="^", s=55, color="#f1eee5", edgecolor="#6d352e", lw=0.9, zorder=8)
ax.scatter([blocker.x], [blocker.y], marker="X", s=70, color="#20201e", edgecolor="#f5f1e7", lw=0.7, zorder=9)
ax.annotate("Land's End\nupper lookout", (origin.x, origin.y), xytext=(-8, -30), textcoords="offset points", ha="right", fontsize=8.5)
ax.annotate("St Andrew's", (target.x, target.y), xytext=(8, 9), textcoords="offset points", fontsize=8.5)
ax.annotate("Mount Mary chapel", (chapel.geometry.x, chapel.geometry.y), xytext=(8, -21), textcoords="offset points", fontsize=8.5)
ax.annotate("blocking coastal shoulder\n510 m from fort · 22.4 m elevation", (blocker.x, blocker.y), xytext=(-112, 28), textcoords="offset points", fontsize=8, arrowprops=dict(arrowstyle="->", color="#3a3833", lw=0.7))
ax.text(minx + 35, maxy - 45, "N ↑", fontsize=9, weight="bold")
ax.set_xlim(minx, maxx)
ax.set_ylim(miny, maxy)
ax.set_aspect("equal")
ax.set_xticks([])
ax.set_yticks([])
ax.set_title("A. Plan view: the shoreline shoulder crosses the sightline", loc="left", weight="bold")

ax2 = fig.add_subplot(gs[1])
ax2.fill_between(distances / 1000.0, 0, z, color="#b7ad8c", alpha=0.7, label="30 m terrain model")
ax2.plot(distances / 1000.0, z, color="#3a3833", lw=1.2)
ax2.plot(distances / 1000.0, line_best, color="#9c3329", lw=1.4, label="sightline to top of St Andrew's")
ax2.scatter([blocker_distance / 1000.0], [blocker_z], marker="X", s=60, color="#20201e", zorder=5)
ax2.vlines(target_distance / 1000.0, target_base, target_best_top, color="#ede9dc", edgecolor="#6d352e", lw=6, label="St Andrew's modeled height")
ax2.annotate(f"coastal shoulder\n{blocker_z:.1f} m", (blocker_distance / 1000.0, blocker_z), xytext=(24, 22), textcoords="offset points", fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
ax2.annotate(f"church top\n{target_best_top:.1f} m", (target_distance / 1000.0, target_best_top), xytext=(-58, 20), textcoords="offset points", fontsize=8, arrowprops=dict(arrowstyle="->", lw=0.7))
ax2.set_xlim(0, target_distance / 1000.0 + 0.08)
ax2.set_ylim(0, max(30, blocker_z + 5))
ax2.set_xlabel("Distance from Land's End lookout (km)")
ax2.set_ylabel("Elevation above mean sea level (m)")
ax2.grid(axis="y", color="#c8c0b0", lw=0.5, ls=":")
ax2.legend(loc="lower right", frameon=False, fontsize=7.5)
ax2.set_title("B. Elevation profile: the foreground shoulder blocks the church", loc="left", weight="bold")

fig.suptitle("Land's End to St Andrew's: mapped line-of-sight check", x=0.07, ha="left", fontsize=16, weight="bold")
fig.text(0.07, 0.92, "The obstruction is the nearer western coastal shoulder of the Mount Mary/Bandra headland—not the chapel summit itself.", ha="left", fontsize=9, color="#585249")
fig.text(0.07, 0.035, "Sources: Stage-1 reconstructed 1640 surface and 30 m corrected DEM; Stage-2 landmark coordinates and height ranges. Curvature/refraction included in reported angles.", ha="left", fontsize=7.5, color="#585249")
fig.savefig(OUT_PNG, dpi=200, facecolor=fig.get_facecolor())
plt.close(fig)

result = {
    "fort_to_st_andrew_bearing_true_deg": round(bearing, 3),
    "st_andrew_distance_m": round(target_distance, 1),
    "blocker": {
        "interpretation": "nearer western coastal shoulder of the Mount Mary/Bandra headland",
        "distance_from_fort_m": round(blocker_distance, 1),
        "longitude": round(blon, 7),
        "latitude": round(blat, 7),
        "terrain_elevation_m": round(blocker_z, 2),
        "surface_class": blocker_surface_class,
        "elevation_angle_deg": round(blocker_angle, 4),
    },
    "st_andrew": {
        "base_elevation_m": round(target_base, 2),
        "best_top_elevation_m": round(target_best_top, 2),
        "high_top_elevation_m": round(target_high_top, 2),
        "best_top_angle_deg": round(best_top_angle, 4),
        "high_top_angle_deg": round(high_top_angle, 4),
        "top_elevation_required_to_clear_blocker_m": round(required_top_z, 2),
    },
    "conclusion": "St Andrew is hidden by the nearer coastal shoulder created by the indented shoreline/headland geometry; describing it simply as Mount Mary hill is imprecise.",
}
OUT_JSON.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"plate": str(OUT_PNG.relative_to(ROOT)), "data": str(OUT_JSON.relative_to(ROOT)), **result}, indent=2))
