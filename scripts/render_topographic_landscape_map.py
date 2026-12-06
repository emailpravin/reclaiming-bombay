#!/usr/bin/env python3
"""Render a publication map from the canonical 1640 snapshot only.

Inputs are deliberately restricted to the active canonical snapshot and active
terrain raster. The frozen legacy archive is neither read nor consulted.
"""

from __future__ import annotations

from pathlib import Path

import geopandas as gpd
import matplotlib.patheffects as path_effects
import matplotlib.pyplot as plt
import numpy as np
import rasterio
from matplotlib.colors import LightSource, LinearSegmentedColormap
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle
from rasterio.features import geometry_mask
from rasterio.windows import from_bounds


ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT = ROOT / "data" / "build" / "snapshots" / "bombay_1640.gpkg"
TERRAIN = ROOT / "data" / "base" / "terrain" / "terrain_1640_best_estimate.tif"
OUTPUT_DIR = ROOT / "outputs" / "maps" / "bombay-salsette-1640"

LANDCOVER_COLORS = {
    "rocky_foreshore": "#6d6b64",
    "beach_and_dune": "#d8c796",
    "mudflat": "#94846d",
    "salt_marsh": "#a9a67a",
    "mangrove": "#285943",
    "coconut_palmyra_grove": "#55783e",
    "rice_field": "#a6aa69",
    "orchard_or_village_garden": "#71804c",
    "scrub": "#7d834d",
    "hill_woodland": "#4f663d",
    "moist_deciduous_forest": "#2e5337",
}

LEGEND_LABELS = {
    "rocky_foreshore": "Rocky basalt foreshore",
    "beach_and_dune": "Beach and dune strand",
    "mudflat": "Tidal mudflat",
    "salt_marsh": "Upper salt marsh",
    "mangrove": "Mangrove",
    "coconut_palmyra_grove": "Coconut and brab-palm groves",
    "rice_field": "Rice fields",
    "orchard_or_village_garden": "Village gardens and orchards",
    "scrub": "Scrub and dry slopes",
    "hill_woodland": "Hill woodland",
    "moist_deciduous_forest": "Moist deciduous forest",
}

AREA_LABELS = {
    "Gorai-Manori": "GORAI & MANORI",
    "Madh-Marve-Versova": "MADH, MARVE\n& VERSOVA",
    "Central and northern Salsette hills": "SALSETTE",
    "Trombay-Chembur": "TROMBAY",
    "Bombay Island-Back Bay-Colaba": "BOMBAY ISLAND\n& COLABA",
    "Worli-Parel-Mazagaon": "WORLI · PAREL\n· MAZAGAON",
    "Harbour islands": "HARBOUR\nISLANDS",
}


def require_canonical_inputs() -> None:
    for path in (SNAPSHOT, TERRAIN):
        if not path.exists():
            raise FileNotFoundError(path)
        if "archive/legacy" in path.as_posix():
            raise RuntimeError(f"Legacy archive input is forbidden: {path}")


def add_scale_bar(ax, x_min: float, y_min: float, length_km: int = 10) -> None:
    segment_m = 2_000
    total_m = length_km * 1_000
    height = 260
    x0 = x_min + 1_250
    y0 = y_min + 1_150
    for index, start in enumerate(range(0, total_m, segment_m)):
        ax.add_patch(
            Rectangle(
                (x0 + start, y0),
                segment_m,
                height,
                facecolor="#202420" if index % 2 == 0 else "#f3efe2",
                edgecolor="#202420",
                linewidth=0.7,
                zorder=20,
            )
        )
    for value in range(0, length_km + 1, 2):
        ax.text(
            x0 + value * 1_000,
            y0 + height + 210,
            str(value),
            ha="center",
            va="bottom",
            fontsize=7.5,
            color="#252820",
            zorder=21,
        )
    ax.text(x0 + total_m + 550, y0 + height / 2, "km", va="center", fontsize=8, color="#252820")


def main() -> int:
    require_canonical_inputs()
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    surface = gpd.read_file(SNAPSHOT, layer="surface_1640", engine="pyogrio")
    landcover = gpd.read_file(SNAPSHOT, layer="landcover_1640", engine="pyogrio")
    hydrology = gpd.read_file(SNAPSHOT, layer="hydrology_1640", engine="pyogrio")
    areas = gpd.read_file(SNAPSHOT, layer="historical_areas_1640", engine="pyogrio")

    bounds = surface.total_bounds
    pad = 900
    x_min, y_min, x_max, y_max = bounds + np.array([-pad, -pad, pad, pad])

    with rasterio.open(TERRAIN) as dataset:
        window = from_bounds(x_min, y_min, x_max, y_max, dataset.transform).round_offsets().round_lengths()
        elevation = dataset.read(1, window=window, masked=True).astype("float32")
        transform = dataset.window_transform(window)
        extent = (
            transform.c,
            transform.c + transform.a * elevation.shape[1],
            transform.f + transform.e * elevation.shape[0],
            transform.f,
        )

    dry_land = surface[surface["surface_class"] == "dry_land"]
    dry_mask = geometry_mask(
        dry_land.geometry,
        out_shape=elevation.shape,
        transform=transform,
        invert=True,
        all_touched=True,
    )
    elevation_data = np.where(dry_mask, np.asarray(elevation.filled(np.nan)), np.nan)
    elevation_data = np.clip(elevation_data, 0, 450)

    terrain_cmap = LinearSegmentedColormap.from_list(
        "bombay_terrain",
        ["#c9c49a", "#a7aa73", "#778052", "#53623f", "#76664d", "#9a8b70"],
    )
    lightsource = LightSource(azdeg=315, altdeg=38)
    safe_elevation = np.nan_to_num(elevation_data, nan=0.0)
    hillshade = lightsource.hillshade(safe_elevation, vert_exag=1.8, dx=30, dy=30)

    fig = plt.figure(figsize=(10, 13), dpi=300, facecolor="#f2ecdd")
    ax = fig.add_axes([0.055, 0.075, 0.72, 0.845], facecolor="#3c7185")
    ax.set_aspect("equal")

    ax.imshow(
        elevation_data,
        extent=extent,
        origin="upper",
        cmap=terrain_cmap,
        vmin=0,
        vmax=300,
        interpolation="bilinear",
        zorder=2,
    )
    ax.imshow(
        np.where(dry_mask, hillshade, np.nan),
        extent=extent,
        origin="upper",
        cmap="gray",
        vmin=0.15,
        vmax=0.95,
        alpha=0.34,
        interpolation="bilinear",
        zorder=3,
    )
    ax.contour(
        elevation_data,
        levels=[25, 50, 100, 200],
        extent=extent,
        origin="upper",
        colors="#615e4d",
        linewidths=0.22,
        alpha=0.34,
        zorder=3.5,
    )

    surface[surface["surface_class"] == "intertidal"].plot(
        ax=ax, color="#9a896e", alpha=0.92, linewidth=0, zorder=4
    )
    surface[surface["surface_class"] == "river_or_creek"].plot(
        ax=ax, color="#568b94", alpha=0.95, linewidth=0, zorder=5
    )

    for category, color in LANDCOVER_COLORS.items():
        subset = landcover[landcover["primary_class"] == category]
        if not subset.empty:
            subset.plot(ax=ax, color=color, alpha=0.58, linewidth=0, zorder=6)

    dry_land.dissolve().boundary.plot(ax=ax, color="#323d34", linewidth=0.45, alpha=0.9, zorder=8)
    hydrology.plot(ax=ax, color="#7db6b6", linewidth=0.35, alpha=0.85, zorder=9)

    for _, area in areas.iterrows():
        label = AREA_LABELS.get(area["area_name"])
        if not label:
            continue
        point = area.geometry.representative_point()
        label_text = ax.text(
            point.x,
            point.y,
            label,
            ha="center",
            va="center",
            fontsize=7.0,
            fontweight="bold",
            color="#f5edda",
            zorder=15,
        )
        label_text.set_path_effects(
            [path_effects.Stroke(linewidth=2.2, foreground="#2e382f"), path_effects.Normal()]
        )

    ax.annotate(
        "N",
        xy=(x_max - 1_350, y_max - 850),
        xytext=(x_max - 1_350, y_max - 3_500),
        ha="center",
        va="center",
        fontsize=11,
        fontweight="bold",
        color="#202820",
        arrowprops={"arrowstyle": "-|>", "color": "#202820", "lw": 1.3},
        zorder=20,
    )
    add_scale_bar(ax, x_min, y_min)

    ax.set_xlim(x_min, x_max)
    ax.set_ylim(y_min, y_max)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_xlabel("")
    ax.set_ylabel("")
    for spine in ax.spines.values():
        spine.set_color("#22251f")
        spine.set_linewidth(1.2)

    fig.text(0.055, 0.957, "BOMBAY AND SALSETTE, c. 1640", ha="left", va="top", fontsize=20, color="#20231e")
    fig.text(
        0.055,
        0.935,
        "Topography, shore and reconstructed landscape before reclamation",
        ha="left",
        va="top",
        fontsize=10,
        color="#555b50",
    )

    legend_ax = fig.add_axes([0.795, 0.14, 0.19, 0.73], facecolor="none")
    legend_ax.axis("off")
    legend_ax.text(0, 1.0, "LANDSCAPE", ha="left", va="top", fontsize=10, fontweight="bold", color="#22251f")
    handles = [
        Patch(facecolor="#3c7185", label="Open sea and deep water"),
        Patch(facecolor="#568b94", label="Creeks and shallow water"),
        Patch(facecolor="#9a896e", label="Intertidal ground"),
    ]
    handles += [Patch(facecolor=color, label=LEGEND_LABELS[key]) for key, color in LANDCOVER_COLORS.items()]
    legend_ax.legend(
        handles=handles,
        loc="upper left",
        bbox_to_anchor=(-0.04, 0.96),
        frameon=False,
        fontsize=7.2,
        handlelength=1.35,
        handleheight=1.0,
        labelspacing=0.82,
        borderpad=0,
    )
    legend_ax.text(0, 0.33, "RELIEF", ha="left", va="top", fontsize=10, fontweight="bold", color="#22251f")
    legend_ax.text(
        0,
        0.29,
        "Shaded bare-earth terrain\n30 m working resolution\nHigher ground appears darker\nand more strongly modelled.",
        ha="left",
        va="top",
        fontsize=7.2,
        linespacing=1.45,
        color="#555b50",
    )
    legend_ax.text(0, 0.16, "STATUS", ha="left", va="top", fontsize=10, fontweight="bold", color="#22251f")
    legend_ax.text(
        0,
        0.12,
        "Historical reconstruction,\nnot a contemporary survey.\nVegetation and cultivated land\nare evidence-based models.",
        ha="left",
        va="top",
        fontsize=7.2,
        linespacing=1.45,
        color="#555b50",
    )

    fig.text(
        0.055,
        0.035,
        "Canonical snapshot: data/build/snapshots/bombay_1640.gpkg  ·  Terrain: active corrected DEM  ·  EPSG:32643",
        ha="left",
        va="bottom",
        fontsize=6.8,
        color="#666b60",
    )

    png = OUTPUT_DIR / "bombay-salsette-1640-topographic-landscape.png"
    pdf = OUTPUT_DIR / "bombay-salsette-1640-topographic-landscape.pdf"
    fig.savefig(png, dpi=300, facecolor=fig.get_facecolor())
    fig.savefig(pdf, dpi=300, facecolor=fig.get_facecolor())
    plt.close(fig)
    print(png)
    print(pdf)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
