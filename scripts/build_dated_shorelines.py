"""Extract dated land/water from colour-printed historical maps.

Reads contributions/dated-shorelines/shoreline_sources.csv (one row per
georeferenced map) and sheet_masks.geojson (each map's printed frame and the
panels printed over it), classifies every map pixel as water, marsh or land by
the map's own colour rules, and writes the land the map shows where the 1640
environmental base has water, tidal ground or creek.

The output is one feature per map, valid from the map's date until the next
map, whose state converts that ground to dry land in dated snapshots through
the builder's generic surface override. Nothing in this script names a place.

Filters, all data-driven:
* only inside the map's printed frame and outside its panels;
* only where the ground is still land today (OSM coastline, land on the left),
  so sheet margins and panels over the sea cannot become land;
* marsh symbols (blue tufts) are not dry land and stay as the base has them;
* gains narrower than about 40 m or smaller than 5000 m2 are dropped
  (georeferencing error is 40-150 m);
* gains must touch base dry land;
* ground already converted by another dated override is left to it.

Run with: sh scripts/qgis_python.sh scripts/build_dated_shorelines.py
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path

import geopandas as gpd
import numpy as np
import pandas as pd
import rasterio
from affine import Affine
from rasterio import features
from rasterio.enums import Resampling
from rasterio.warp import reproject
from scipy import ndimage as ndi
from shapely.geometry import shape

ROOT = Path(__file__).resolve().parents[1]
PACKAGE = ROOT / "contributions" / "dated-shorelines"
BASE_SNAPSHOT = ROOT / "data" / "build" / "snapshots" / "bombay_1640.gpkg"
MODEL = ROOT / "data" / "build" / "historical_model.gpkg"
COAST = ROOT / "data" / "derived" / "modern_osm_coastline.gpkg"
BASE_CLASSES = {"dry_land": 1, "intertidal": 2, "permanent_water": 3, "river_or_creek": 4}
EXPRESSIONS = {
    "r": lambda r, g, b: r, "g": lambda r, g, b: g, "b": lambda r, g, b: b,
    "r-g": lambda r, g, b: r - g, "b-r": lambda r, g, b: b - r, "b-g": lambda r, g, b: b - g,
    "g-r": lambda r, g, b: g - r, "abs(r-g)": lambda r, g, b: np.abs(r - g),
    "r-b": lambda r, g, b: r - b, "g-b": lambda r, g, b: g - b, "r+g+b": lambda r, g, b: r + g + b,
}


def load_rgb(path: Path, res: float):
    src = rasterio.open(path)
    factor = res / abs(src.transform.a)
    shp = (int(src.height / factor), int(src.width / factor))
    if src.count == 1 and src.colorinterp[0].name == "palette":
        idx = src.read(1, out_shape=shp, resampling=Resampling.nearest)
        cmap = np.array([src.colormap(1).get(i, (0, 0, 0, 0))[:3] for i in range(256)], dtype=np.uint8)
        rgb = cmap[idx]
    else:
        rgb = np.dstack([src.read(i, out_shape=shp, resampling=Resampling.average) for i in (1, 2, 3)])
    transform = src.transform * Affine.scale(src.width / shp[1], src.height / shp[0])
    return rgb, transform, src.crs


def colour_rule(rgb, rule: list[dict]):
    r, g, b = (rgb[..., i].astype(int) for i in range(3))
    mask = np.ones(r.shape, bool)
    for term in rule:
        value = EXPRESSIONS[term["expr"]](r, g, b)
        if "min" in term:
            mask &= value >= term["min"]
        if "max" in term:
            mask &= value <= term["max"]
    return mask


def modern_water(shape_, transform, crs):
    """Water side of the OSM coastline: each pixel takes the side of its nearest coastline offset."""
    coast = gpd.read_file(COAST).to_crs(crs)
    left = [g.offset_curve(15) for g in coast.geometry]
    right = [g.offset_curve(-15) for g in coast.geometry]
    land_mark = features.rasterize([(g, 1) for g in left if not g.is_empty], out_shape=shape_, transform=transform, all_touched=True)
    water_mark = features.rasterize([(g, 1) for g in right if not g.is_empty], out_shape=shape_, transform=transform, all_touched=True)
    marks = np.zeros(shape_, np.uint8)
    marks[water_mark > 0] = 2
    marks[land_mark > 0] = 1
    marks[(land_mark > 0) & (water_mark > 0)] = 0
    _, (iy, ix) = ndi.distance_transform_edt(marks == 0, return_indices=True)
    return marks[iy, ix] == 2


def active_overrides(start: int, end: int | None, crs, exclude: str = PACKAGE.name):
    """Geometries other packages convert throughout this period. One that lapses
    within the period is not subtracted, or its ground would revert when it ends."""
    con = sqlite3.connect(MODEL)
    rows = con.execute(
        "select feature_id, attributes_json, contribution_id from feature_state "
        "where attributes_json like '%surface_override_class%' and superseded_at is null "
        "and (valid_from is null or valid_from <= ?) and (valid_to is null or valid_to >= ?)",
        (start, end if end is not None else 9999),
    ).fetchall()
    geoms = []
    for feature_id, attrs_json, contribution in rows:
        if contribution == exclude:
            continue
        attrs = json.loads(attrs_json)
        if attrs.get("surface_override_shore_type") == "mapped_shore":
            continue  # land from another dated map: a predecessor, not a construction to protect
        buffer_m = float(attrs.get("surface_override_buffer_m", 0.0) or 0.0)
        for layer in ("feature_line_geometry", "feature_polygon_geometry"):
            frame = gpd.read_file(MODEL, layer=layer, where=f"feature_id = '{feature_id}'")
            if frame.empty:
                continue
            frame = frame.to_crs(crs)
            for geom in frame.geometry:
                geoms.append(geom.buffer(buffer_m) if layer == "feature_line_geometry" else geom)
    return geoms


def traced_polygon(row: dict, package: Path):
    """Land polygon from a hand trace in raw-scan pixels, placed by an affine
    fit to the row's identified control points (least squares)."""
    from pyproj import Transformer
    from shapely.geometry import Polygon

    controls = list(csv.DictReader((package / row["controls"]).open()))
    to_utm = Transformer.from_crs(4326, 32643, always_xy=True)
    px = np.array([[float(c["px"]), float(c["py"])] for c in controls])
    en = np.array([to_utm.transform(float(c["lon"]), float(c["lat"])) for c in controls])
    design = np.column_stack([np.ones(len(px)), px])
    cx = np.linalg.lstsq(design, en[:, 0], rcond=None)[0]
    cy = np.linalg.lstsq(design, en[:, 1], rcond=None)[0]
    from shapely.ops import unary_union

    # One or more traced outlines (";"-separated files), each closed, unioned.
    rings = []
    for trace in [t.strip() for t in row["trace"].split(";") if t.strip()]:
        vertices = [(float(v["px"]), float(v["py"])) for v in csv.DictReader((package / trace).open())]
        rings.append(Polygon([(cx @ [1, x, y], cy @ [1, x, y]) for x, y in vertices]).buffer(0))
    return unary_union(rings), rasterio.crs.CRS.from_epsg(32643)


def extract(row: dict, masks: gpd.GeoDataFrame, base: gpd.GeoDataFrame, package: Path = PACKAGE):
    res = float(row["resolution_m"])
    if row.get("method") == "traced":
        land_poly, crs = traced_polygon(row, package)
        minx, miny, maxx, maxy = land_poly.buffer(1000).bounds
        transform = Affine(res, 0, minx, 0, -res, maxy)
        shp = (int((maxy - miny) / res), int((maxx - minx) / res))
        water = ~features.rasterize([(land_poly, 1)], out_shape=shp, transform=transform).astype(bool)
        marsh = np.zeros(shp, bool)
        # A survey of the island alone: beyond a 300 m band round the traced
        # coast it says nothing, so that ground is outside the map.
        outside = ~features.rasterize([(land_poly.buffer(300), 1)], out_shape=shp, transform=transform).astype(bool)
    else:
        rgb, transform, crs = load_rgb(ROOT / row["raster"], res)
        shp = rgb.shape[:2]
        water = colour_rule(rgb, json.loads(row["water_rule"]))
        water = ndi.uniform_filter(water.astype(float), int(row["water_window_px"])) > float(row["water_fraction"])
        marsh = np.zeros(shp, bool)
        if row.get("marsh_rule"):
            symbols = colour_rule(rgb, json.loads(row["marsh_rule"]))
            marsh = ndi.uniform_filter(symbols.astype(float), int(row["marsh_window_px"])) > float(row["marsh_fraction"])
            marsh = ndi.binary_closing(marsh, iterations=3) & ~water
            # Marshes are broad areas; thin lines of blue ink (pipes, boundaries) are not.
            marsh = ndi.binary_opening(marsh, iterations=int(round(60 / res)))
            labels, count = ndi.label(marsh)
            sizes = ndi.sum(marsh, labels, range(1, count + 1)) * res * res
            marsh = np.isin(labels, np.where(sizes >= 100000)[0] + 1)

        own = masks[masks.map_id == row["map_id"]].to_crs(crs)
        frame = own[own.kind == "frame"]
        panels = own[own.kind == "panel"]
        outside = ~features.rasterize([(g, 1) for g in frame.geometry], out_shape=shp, transform=transform).astype(bool)
        if not panels.empty:
            outside |= features.rasterize([(g, 1) for g in panels.geometry], out_shape=shp, transform=transform).astype(bool)

    base_codes = features.rasterize(
        [(g, BASE_CLASSES[c]) for g, c in zip(base.to_crs(crs).geometry, base.surface_class) if c in BASE_CLASSES],
        out_shape=shp, transform=transform, fill=0,
    )
    today_land = ~modern_water(shp, transform, crs)
    gain = ~water & ~marsh & ~outside & today_land & (base_codes >= 2)
    gain = ndi.binary_opening(gain, iterations=int(round(20 / res)))
    labels, count = ndi.label(gain)
    sizes = ndi.sum(gain, labels, range(1, count + 1)) * res * res
    gain = np.isin(labels, np.where(sizes >= 5000)[0] + 1)
    touching = np.unique(labels[gain & ndi.binary_dilation(base_codes == 1, iterations=3)])
    gain = np.isin(labels, touching[touching > 0])

    loss = water & (base_codes == 1) & ~outside
    loss = ndi.binary_opening(loss, iterations=int(round(20 / res)))

    def polygons(mask, kind):
        shapes = features.shapes(mask.astype(np.uint8), mask=mask, transform=transform)
        frame_ = gpd.GeoDataFrame(geometry=[shape(s) for s, _ in shapes], crs=crs)
        frame_ = frame_[frame_.area >= 5000].copy()
        frame_["kind"] = kind
        return frame_

    gains = polygons(gain, "gain")
    for name, code in BASE_CLASSES.items():
        if code == 1:
            continue
        hit = base[base.surface_class == name].to_crs(crs).union_all()
        gains[f"over_{name}_m2"] = gains.geometry.intersection(hit).area.round(0)
    gains = gains.reset_index(drop=True)
    overrides = active_overrides(int(row["valid_from"]), int(row["valid_to"]) if row["valid_to"] else None, crs, package.name)
    if overrides:
        cut = gpd.GeoSeries(overrides, crs=crs).union_all()
        gains["geometry"] = gains.geometry.difference(cut)
        gains = gains[~gains.geometry.is_empty & (gains.area >= 5000)].copy()
    # Ground a later, less detailed map must not override: marsh, and enclosed
    # water (salt pans, tanks) that is not part of the open sea or a creek system.
    labels, count = ndi.label(water & ~outside)
    sizes = ndi.sum(water, labels, range(1, count + 1)) * res * res
    enclosed = np.isin(labels, np.where(sizes < 2_000_000)[0] + 1)
    not_land = polygons(ndi.binary_opening(marsh | enclosed, iterations=1), "marsh_or_enclosed_water")
    return gains, polygons(loss, "water_on_base_land"), crs, not_land


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


MARSH_SHORE_TYPES = {"mangrove_edge", "salt_marsh"}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--package", type=Path, default=PACKAGE)
    parser.add_argument("--prefix", default="DSL", help="identifier prefix; one per package")
    args = parser.parse_args()
    package = args.package
    sources = list(csv.DictReader((package / "shoreline_sources.csv").open()))
    # Identifiers follow row order, so append new maps at the end of the file.
    masks = (gpd.read_file(package / "sheet_masks.geojson") if (package / "sheet_masks.geojson").exists()
             else gpd.GeoDataFrame(columns=["map_id", "kind", "geometry"], geometry="geometry", crs=4326))
    prefix = args.prefix
    base = gpd.read_file(BASE_SNAPSHOT, layer="surface_1640")
    base = base[~base.surface_id.astype(str).str.startswith("OVERRIDE")]

    extracted, not_land_by_map = {}, {}
    for row in sources:
        gains, loss, crs, not_land = extract(row, masks, base, package)
        extracted[row["map_id"]] = (gains, loss, crs)
        not_land_by_map[row["map_id"]] = not_land

    # A map that cannot show marsh (no marsh rule) converts base marsh only
    # where the named map that can show marsh also shows land, and never
    # converts ground that map shows as marsh or enclosed water.
    for row in sources:
        confirm = row.get("marsh_confirmed_by")
        if not confirm:
            continue
        gains, loss, crs = extracted[row["map_id"]]
        marsh_base = base[base.shore_type.isin(MARSH_SHORE_TYPES)].to_crs(crs).union_all()
        confirmed = extracted[confirm][0].to_crs(crs).union_all()
        unconfirmed = marsh_base.difference(confirmed)
        detailed = not_land_by_map[confirm].to_crs(crs)
        if not detailed.empty:
            unconfirmed = unconfirmed.union(detailed.union_all())
        gains["geometry"] = gains.geometry.difference(unconfirmed)
        gains = gains[~gains.geometry.is_empty & (gains.area >= 5000)].copy()
        extracted[row["map_id"]] = (gains, loss, crs)

    feature_rows, states, decisions, claims, components, losses = [], [], [], [], [], []
    geometry_n = 0
    for n, row in enumerate(sources, start=1):
        gains, loss, crs = extracted[row["map_id"]]
        feature_id = f"shoreline:mapped-land-{row['map_id']}"
        claim = f"{prefix}-C{n:03d}"
        claims.append({
            "claim_id": claim, "source_id": row["source_id"], "feature_id": feature_id,
            "property_name": "mapped_land_extent",
            "claimed_value": f"The {row['label']} shows land (not sea, creek or marsh symbol) over the extracted areas.",
            "source_locator": (f"{row['raster']}, colour extraction by scripts/build_dated_shorelines.py" if row.get("method") != "traced"
                               else f"{row['raster']}, hand trace {row['trace']} placed by {row['controls']}"),
            "valid_from": row["valid_from"], "valid_to": row["valid_from"], "temporal_precision": "year",
            "evidence_class": "documented", "confidence": row["confidence"],
            "interpretation_notes": f"Georeferencing error about {row['georef_error_m']} m; edges are approximate at that scale.",
        })
        later = [r for r in sources if int(r["valid_from"]) > int(row["valid_from"])]
        periods = [(int(row["valid_from"]), row["valid_to"] or None, gains.union_all(), "")]
        if later and row["valid_to"]:
            later_frames = masks[masks.map_id.isin([r["map_id"] for r in later]) & (masks.kind == "frame")].to_crs(crs).union_all()
            rest = gains.union_all().difference(later_frames)
            if not rest.is_empty and rest.area >= 5000:
                periods.append((int(row["valid_to"]) + 1, None, rest, " outside the frames of later maps"))
        for start_year, end_year, geom, note in periods:
            geometry_n += 1
            external_id = f"{prefix}-G{geometry_n:03d}"
            geom4326 = gpd.GeoSeries([geom], crs=crs).to_crs(4326).iloc[0]
            feature_rows.append({
                "feature_id": feature_id, "feature_type": "historical_surface_zone",
                "canonical_name": f"Land shown on the {row['label']}",
                "external_id": external_id, "source_id": row["source_id"],
                "geometry_role": "mapped-positive-land-extracted-from-map-colour",
                "valid_from": start_year, "valid_to": int(end_year) if end_year else None,
                "horizontal_uncertainty_m": float(row["georef_error_m"]), "confidence": row["confidence"],
                "preferred_for_model": not note, "geometry": geom4326,
            })
            attrs = {
                "render_category": "surface_context",
                "exception_id": external_id,
                "surface_override_class": "dry_land",
                "surface_override_shore_type": "mapped_shore",
                "surface_override_tide_relation": "above_high_water",
                "surface_override_substrate": "made ground or natural ground; not distinguished by the map",
                "landcover_override_class": row["landcover_class"],
                "landcover_override_secondary_class": "open_ground",
                "landcover_override_scope": "converted_surface_only",
                "visual_description": row["visual_description"],
                "negative_constraints": "do not extend beyond the mapped land; tidal and marsh ground stays as the base models it",
                "evidence_ids": claim,
                "confidence": row["confidence"],
            }
            states.append({
                "state_id": f"{prefix}-ST{geometry_n:03d}", "feature_id": feature_id,
                "valid_from": start_year, "valid_to": end_year or "",
                "description": f"Ground shown as land on the {row['label']}{note}, where the 1640 base has water, tidal ground or creek.",
                "status": "present_mapped", "attributes_json": json.dumps(attrs),
                "evidence_class": "documented" if not note else "strongly_inferred", "confidence": row["confidence"] if not note else "low",
                "model_priority": 40, "model_version": f"{package.name}-0.1",
            })
        decisions.append({
            "decision_id": f"{prefix}-D{n:03d}", "feature_id": feature_id, "decision_type": "surface_model",
            "decision_text": f"From {row['valid_from']}, treat the land shown on the {row['label']} as dry land where the 1640 base has water, tidal ground or creek."
            + (" After the next map, keep it only outside that map's frame." if len(periods) > 1 else ""),
            "valid_from": row["valid_from"], "valid_to": "", "confidence": row["confidence"],
            "rationale": f"{'Hand trace' if row.get('method') == 'traced' else 'Colour extraction'} of the georeferenced map (error about {row['georef_error_m']} m); filtered to ground that is land today and touches base land.",
            "model_version": f"{package.name}-0.1", "supporting_claim_ids": claim,
        })
        g4326 = gains.to_crs(4326)
        for i, (g, area) in enumerate(zip(g4326.itertuples(), gains.area), start=1):
            c = g.geometry.representative_point()
            components.append({
                "map_id": row["map_id"], "component": f"{row['map_id']}-{i:03d}",
                "lon": round(c.x, 5), "lat": round(c.y, 5), "area_m2": round(area),
                **{k: getattr(g, k) for k in gains.columns if k.startswith("over_")},
            })
        for i, (g, area) in enumerate(zip(loss.to_crs(4326).itertuples(), loss.area), start=1):
            c = g.geometry.representative_point()
            losses.append({
                "map_id": row["map_id"], "component": f"{row['map_id']}-W{i:03d}",
                "lon": round(c.x, 5), "lat": round(c.y, 5), "area_m2": round(area),
                "treatment": "listed for review only; not applied",
            })
        print(f"{row['map_id']}: {len(gains)} land components, {gains.area.sum()/1e6:.2f} km2; "
              f"{len(periods)} period(s); {len(loss)} water-on-base-land areas")

    gpd.GeoDataFrame(feature_rows, geometry="geometry", crs=4326).to_file(package / "features.geojson", driver="GeoJSON")
    write_csv(package / "claims.csv", claims)
    write_csv(package / "states.csv", states)
    write_csv(package / "model_decisions.csv", decisions)
    write_csv(package / "land_components.csv", components)
    write_csv(package / "water_on_base_land.csv", losses)


if __name__ == "__main__":
    main()
