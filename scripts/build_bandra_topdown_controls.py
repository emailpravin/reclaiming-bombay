"""Render north-up Bandra controls for fixed-camera annual film keyframes."""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import geopandas as gpd
import matplotlib.pyplot as plt
from pyproj import Transformer
from shapely.geometry import box


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BBOX = (72.811, 19.031, 72.855, 19.081)
WGS84_TO_UTM = Transformer.from_crs(4326, 32643, always_xy=True)
WATER = {
    "permanent_water": "#477b8b",
    "river_or_creek": "#6f9da3",
    "intertidal": "#9a8d72",
    "dry_land": "#b8aa72",
}
ROUTES = {
    # These are locator lines, not painted road widths.  Keeping them thin
    # avoids teaching the image model to turn footpaths and early roads into
    # modern boulevards.
    "causeway": ("#654530", 1.15),
    "railway": ("#3b3530", 1.0),
    "road": ("#8b6b48", 0.55),
}


def palette() -> dict[str, str]:
    with (ROOT / "config/natural_surface_palette.csv").open(newline="", encoding="utf-8") as handle:
        return {row["class"]: row["colour"] for row in csv.DictReader(handle)}


def clip(frame: gpd.GeoDataFrame, boundary) -> gpd.GeoDataFrame:
    hit = frame[frame.geometry.intersects(boundary)].copy()
    if not hit.empty:
        hit.geometry = hit.geometry.intersection(boundary)
    return hit


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--year", action="append", type=int, required=True)
    parser.add_argument("--bbox", nargs=4, type=float, default=DEFAULT_BBOX, metavar=("WEST", "SOUTH", "EAST", "NORTH"))
    parser.add_argument("--output", type=Path, default=ROOT / "outputs/video/bandra-annual-simulation-topdown/plan-controls")
    args = parser.parse_args()
    output = args.output if args.output.is_absolute() else ROOT / args.output
    output.mkdir(parents=True, exist_ok=True)
    west, south, east, north = args.bbox
    xmin, ymin = WGS84_TO_UTM.transform(west, south)
    xmax, ymax = WGS84_TO_UTM.transform(east, north)
    # Expand, never crop, to the exact 4:5 ground aspect so the control fills
    # the raster without white bars while preserving every requested feature.
    width, height = xmax - xmin, ymax - ymin
    target_ratio = 4.0 / 5.0
    if width / height > target_ratio:
        extra = (width / target_ratio - height) / 2.0
        ymin, ymax = ymin - extra, ymax + extra
    else:
        extra = (height * target_ratio - width) / 2.0
        xmin, xmax = xmin - extra, xmax + extra
    boundary = box(xmin, ymin, xmax, ymax)
    colours = palette()

    for year in args.year:
        snapshot = ROOT / f"data/build/snapshots/bombay_{year}.gpkg"
        surface = clip(gpd.read_file(snapshot, layer="surface_1640"), boundary)
        landcover = clip(gpd.read_file(snapshot, layer="landcover_1640"), boundary)
        routes = clip(gpd.read_file(snapshot, layer="render_linear_features"), boundary)
        landmarks = clip(gpd.read_file(snapshot, layer="render_landmarks"), boundary)

        fig, ax = plt.subplots(figsize=(8, 10), dpi=135)
        ax.set_facecolor(WATER["permanent_water"])
        for surface_class in ("permanent_water", "river_or_creek", "intertidal", "dry_land"):
            subset = surface[surface.surface_class == surface_class]
            if not subset.empty:
                subset.plot(ax=ax, color=WATER[surface_class], edgecolor="none", zorder=1)
        for cover_class in sorted(landcover.primary_class.dropna().unique()):
            subset = landcover[landcover.primary_class == cover_class]
            subset.plot(ax=ax, color=colours.get(cover_class, "#aaa37c"), edgecolor="none", zorder=2)
        for row in routes.itertuples():
            route_type = str(getattr(row, "route_type", "road") or "road").lower()
            # Ordinary paths and roads are schematic connections, not surveyed
            # lines.  Putting them on the natural control taught the image
            # model to paint ruler-straight tracks over the landscape.  Only
            # engineered linear works belong on this normative control.
            if "rail" in route_type:
                style = ROUTES["railway"]
            elif "cause" in route_type:
                style = ROUTES["causeway"]
            else:
                continue
            gpd.GeoSeries([row.geometry], crs=surface.crs).plot(ax=ax, color=style[0], linewidth=style[1], zorder=4)
        # Dated landmark states are part of the normative geometry control.
        # Labels are instructions for the renderer and are explicitly excluded
        # from the finished historical image.
        if not landmarks.empty:
            landmarks.plot(
                ax=ax,
                marker="o",
                color="#f7f1dc",
                edgecolor="#2d2924",
                linewidth=0.7,
                markersize=23,
                zorder=6,
            )
            for row in landmarks.itertuples():
                point = row.geometry.representative_point()
                ax.annotate(
                    str(row.name),
                    (point.x, point.y),
                    xytext=(4, 4),
                    textcoords="offset points",
                    fontsize=4.7,
                    color="#201d19",
                    bbox={"facecolor": "#f7f1dc", "edgecolor": "none", "alpha": 0.86, "pad": 0.7},
                    zorder=7,
                )

        ax.set_xlim(xmin, xmax)
        ax.set_ylim(ymin, ymax)
        ax.set_aspect("equal")
        ax.axis("off")
        fig.subplots_adjust(0, 0, 1, 1)
        image = output / f"bandra-topdown-control-{year}.png"
        fig.savefig(image, dpi=135, bbox_inches=None, pad_inches=0)
        plt.close(fig)
        metadata = {
            "schema_version": "1.0-bandra-topdown-control",
            "year": year,
            "orientation": "north_up",
            "bbox_wgs84": [west, south, east, north],
            "aspect_ratio": "4:5 portrait",
            "snapshot": str(snapshot.relative_to(ROOT)),
            "image": str(image.relative_to(ROOT)),
            "rule": "This is normative plan geometry and surface context, not an artistic palette.",
            "landmark_rule": "Only labelled landmark points are present in this dated snapshot; labels are control metadata and must not appear in the final image.",
            "route_rule": "Only engineered causeways and railways are drawn. Ordinary roads and schematic paths must be rendered organically from dated settlement and route context, not copied as ruler-straight lines.",
        }
        (output / f"bandra-topdown-control-{year}.json").write_text(json.dumps(metadata, indent=2) + "\n")
        print(json.dumps(metadata))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
