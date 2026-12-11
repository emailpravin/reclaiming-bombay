"""Dated land use from colour-printed historical maps.

Reads <package>/land_use_sources.csv (one row per georeferenced map) and
classifies every land pixel inside the map's printed frame by the map's own
legend colours. Classes and their colour rules live in the CSV, in order of
precedence; land that matches no class takes the row's default class.

Each class becomes one feature (`landcover:<map_id>-<class>`) whose state sets
dated land cover through the builder's land-cover path (dry land only), valid
for the map's years, plus one claim per class and a per-locality area summary
for review. Nothing in this script names a place.

Run: sh scripts/qgis_python.sh scripts/build_dated_land_use.py --package contributions/<package> --prefix <ID>
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

import geopandas as gpd
import numpy as np
import shapely
from rasterio import features
from scipy import ndimage as ndi
from shapely.geometry import shape

import importlib.util

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("build_dated_shorelines", ROOT / "scripts" / "build_dated_shorelines.py")
shorelines = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(shorelines)
COVERAGE = ROOT / "data" / "build" / "research_coverage.gpkg"


def class_masks(rgb, row):
    """Smoothed, precedence-ordered class masks on the map's land."""
    res = float(row["resolution_m"])
    water = shorelines.colour_rule(rgb, json.loads(row["water_rule"]))
    water = ndi.uniform_filter(water.astype(float), int(row["water_window_px"])) > float(row["water_fraction"])
    assigned = water.copy()
    masks = {}
    for spec in json.loads(row["classes"]):
        rules = spec["any_of"] if "any_of" in spec else [spec["rule"]]
        hits = np.zeros(rgb.shape[:2], dtype=bool)
        for rule in rules:
            hits |= shorelines.colour_rule(rgb, rule)
        density = ndi.uniform_filter(hits.astype(float), int(spec["window_px"]))
        mask = density >= float(spec["min_fraction"])
        if "max_fraction" in spec:
            mask &= density < float(spec["max_fraction"])
        if "must_exceed_rule" in spec:
            # Dominance: this class's colour must outnumber a competing colour
            # in the same window (e.g. neutral garden green over forest green).
            rival = shorelines.colour_rule(rgb, spec["must_exceed_rule"])
            mask &= density > ndi.uniform_filter(rival.astype(float), int(spec["window_px"]))
        mask &= ~assigned
        mask = ndi.binary_opening(mask, iterations=1)
        labels, count = ndi.label(mask)
        if count:
            sizes = ndi.sum(mask, labels, range(1, count + 1)) * res * res
            mask = np.isin(labels, np.where(sizes >= float(spec["min_area_m2"]))[0] + 1)
        masks[spec["class"]] = (mask, spec)
        assigned |= mask
    return water, masks, assigned


def to_polygons(mask, transform, crs, simplify_m):
    shapes = [shape(s) for s, _ in features.shapes(mask.astype(np.uint8), mask=mask, transform=transform)]
    if not shapes:
        return None
    return gpd.GeoSeries(shapes, crs=crs).union_all().simplify(simplify_m)


def write_csv(path: Path, rows: list[dict]):
    if not rows:
        return
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--package", type=Path, required=True)
    parser.add_argument("--prefix", required=True)
    args = parser.parse_args()
    package = args.package if args.package.is_absolute() else ROOT / args.package
    prefix = args.prefix
    rows = list(csv.DictReader((package / "land_use_sources.csv").open()))
    localities = gpd.read_file(COVERAGE, layer="localities", engine="pyogrio")

    feature_rows, states, claims, decisions, summary = [], [], [], [], []
    n = 0
    for row in rows:
        res = float(row["resolution_m"])
        rgb, transform, crs = shorelines.load_rgb(ROOT / row["raster"], res)
        shp = rgb.shape[:2]
        masks_frame = gpd.read_file(ROOT / row["sheet_masks"])
        own = masks_frame[masks_frame.map_id == row["map_id"]].to_crs(crs)
        inside = features.rasterize([(g, 1) for g in own[own.kind == "frame"].geometry], out_shape=shp, transform=transform).astype(bool)
        panels = own[own.kind == "panel"]
        if not panels.empty:
            inside &= ~features.rasterize([(g, 1) for g in panels.geometry], out_shape=shp, transform=transform).astype(bool)

        water, masks, assigned = class_masks(rgb, row)
        default_spec = json.loads(row["default_class"])
        masks[default_spec["class"]] = (~assigned, default_spec)
        land = inside & ~water

        dry = None
        if row.get("dated_land"):
            # Clip to the dated snapshot's dry land, so marks on the water
            # (grid lines, lettering) never become land use.
            surface = gpd.read_file(ROOT / row["dated_land"], layer="surface_1640", engine="pyogrio").to_crs(crs)
            dry = surface.loc[surface.surface_class == "dry_land"].geometry.union_all()
        for cls, (mask, spec) in masks.items():
            geom = to_polygons(mask & land, transform, crs, float(row.get("simplify_m") or 2.0))
            if geom is not None and dry is not None:
                geom = geom.intersection(dry)
            if geom is None or geom.is_empty:
                continue
            n += 1
            feature_id = f"landcover:{row['map_id']}-{cls.replace('_', '-')}"
            claim = f"{prefix}-C{n:03d}"
            g4326 = gpd.GeoSeries([shapely.make_valid(geom).buffer(0)], crs=crs).to_crs(4326).buffer(0)
            try:
                g4326 = g4326.set_precision(1e-6).iloc[0]
            except shapely.errors.GEOSException:
                g4326 = g4326.set_precision(1e-6, mode="pointwise").buffer(0).iloc[0]
            feature_rows.append({
                "feature_id": feature_id, "feature_type": "landcover",
                "canonical_name": f"{spec['legend']} on the {row['label']}",
                "external_id": f"{prefix}-G{n:03d}", "source_id": row["source_id"],
                "geometry_role": "mapped-land-use-extracted-from-map-colour",
                "valid_from": int(row["valid_from"]), "valid_to": int(row["valid_to"]) if row["valid_to"] else None,
                "horizontal_uncertainty_m": float(row["georef_error_m"]), "confidence": row["confidence"],
                "preferred_for_model": True, "geometry": g4326,
            })
            attrs = {
                "render_category": "landcover_context",
                "landcover_override_class": cls,
                "landcover_override_secondary_class": spec.get("secondary_class"),
                **{f"landcover_override_{k}": spec[k] for k in ("canopy_mean_m", "canopy_max_m", "vegetation_density", "porosity", "seasonality") if k in spec},
                "visual_description": spec["visual_description"],
                "map_legend": spec["legend"],
                "evidence_ids": claim,
            }
            states.append({
                "state_id": f"{prefix}-ST{n:03d}", "feature_id": feature_id,
                "valid_from": row["valid_from"], "valid_to": row["valid_to"],
                "description": f"{spec['legend']} as shown on the {row['label']}.",
                "status": "present_mapped", "attributes_json": json.dumps(attrs),
                "evidence_class": "documented", "confidence": row["confidence"],
                "model_priority": "30", "model_version": f"{package.name}-0.1",
            })
            claims.append({
                "claim_id": claim, "source_id": row["source_id"], "feature_id": feature_id,
                "property_name": "mapped_land_use",
                "claimed_value": f"The {row['label']} shows these areas as {spec['legend']}.",
                "source_locator": f"{row['raster']}, legend class '{spec['legend']}', colour extraction by scripts/build_dated_land_use.py",
                "valid_from": row["valid_from"], "valid_to": row["valid_from"], "temporal_precision": "year",
                "evidence_class": "documented", "confidence": row["confidence"],
                "interpretation_notes": spec.get("notes", ""),
            })
            area = gpd.GeoDataFrame(geometry=[geom], crs=crs).to_crs(localities.crs)
            parts = gpd.overlay(localities[["locality", "geometry"]], area, how="intersection")
            for r in parts.itertuples():
                if r.geometry.area >= 10_000:
                    summary.append({"map_id": row["map_id"], "class": cls, "locality": r.locality,
                                    "area_ha": round(r.geometry.area / 10_000, 1)})
            print(f"{row['map_id']} {cls}: {geom.area / 1e6:.2f} km2")
        decisions.append({
            "decision_id": f"{prefix}-D{len(decisions) + 1:03d}", "feature_id": "", "decision_type": "landcover_model",
            "decision_text": f"From {row['valid_from']} to {row['valid_to'] or 'open'}, land cover on dated dry land follows the {row['label']}'s legend classes.",
            "valid_from": row["valid_from"], "valid_to": row["valid_to"], "confidence": row["confidence"],
            "rationale": f"Colour extraction by the map's legend; georeferencing error about {row['georef_error_m']} m.",
            "model_version": f"{package.name}-0.1", "supporting_claim_ids": ";".join(c["claim_id"] for c in claims),
        })

    gpd.GeoDataFrame(feature_rows, geometry="geometry", crs=4326).to_file(package / "features.geojson", driver="GeoJSON")
    write_csv(package / "states.csv", states)
    write_csv(package / "claims.csv", claims)
    write_csv(package / "model_decisions.csv", decisions)
    write_csv(package / "land_use_by_locality.csv", sorted(summary, key=lambda r: (r["map_id"], r["class"], -r["area_ha"])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
