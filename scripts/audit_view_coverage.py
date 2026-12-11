"""Research audit for one compiled view (MAKING_IMAGES.md section 6).

Reads a view compiled by 42_camera_space_guardrails.py (its scene manifest and
the occlusion-aware ground-distance image in its geometry masks), finds the
ground seen in every pixel, sorts it into distance bands and modern localities,
and looks up the research coverage of each locality for the view's period.

For each locality and band the visible share of the frame, or of its width,
decides whether the area is visually significant. Open water (sea, bay, creek)
counts only toward coast_water; settlements, land use, paths and landmarks are
judged on the land the area shows; each band's required themes are scored from the
coverage level by the rules in config/view_audit_rules.csv:

  pass               coverage at or above the band's pass level
  warning            at or above the warning level: generic or uncertain
                     treatment is acceptable
  research_required  below it: the area is not adequately supported at this
                     visual scale

"research_required" means the model lacks evidence; it never means the place
or feature did not exist.

Writes <view-id>_view_research_audit.json and a plain-language
<view-id>_view_research_audit.md into the view directory.

Run with:
  sh scripts/qgis_python.sh scripts/audit_view_coverage.py --view-dir outputs/scenes/1850/<view-id>
"""
from __future__ import annotations

import argparse
import csv
import importlib.util
import json
import math
from pathlib import Path

import geopandas as gpd
import numpy as np
from PIL import Image
from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
COVERAGE = ROOT / "data" / "build" / "research_coverage.gpkg"
RULES = ROOT / "config" / "view_audit_rules.csv"
GEOD = Geod(ellps="WGS84")
RESULT_ORDER = ["pass", "warning", "research_required"]
OPEN_WATER_MASKS = ("permanent_water", "river_or_creek")
NOTE = ("research_required means the model has no adequate evidence for that area at "
        "this visual scale; it does not mean the place or feature did not exist.")


def coverage_definitions():
    """Theme, period and level definitions from the coverage builder itself."""
    spec = importlib.util.spec_from_file_location("build_research_coverage", ROOT / "scripts" / "build_research_coverage.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.PERIODS, module.LEVELS


def period_for(year: int, periods) -> str:
    for period_id, _label, first, last in periods:
        if first is not None and first <= year <= last:
            return period_id
    raise SystemExit(f"No coverage period contains {year}")


def worst(results) -> str:
    results = list(results)
    return max(results, key=RESULT_ORDER.index) if results else "pass"


def ground_points(manifest: dict, distance: np.ndarray, water: np.ndarray, step: int):
    """Longitude, latitude and distance of the ground seen in sampled pixels."""
    view = manifest["viewpoint"]
    height, width = distance.shape
    focal = width / (2.0 * math.tan(math.radians(float(view["horizontal_fov_deg"]) / 2.0)))
    ys, xs = np.mgrid[step // 2:height:step, step // 2:width:step]
    d = distance[ys, xs].astype(float)
    ground = d > 0
    water_at = water[ys, xs][ground]
    offsets = np.degrees(np.arctan((xs[ground] + 0.5 - width / 2.0) / focal))
    bearings = (float(view["bearing_true_deg"]) + offsets) % 360.0
    n = int(ground.sum())
    lon, lat, _ = GEOD.fwd(
        np.full(n, float(view["longitude"])), np.full(n, float(view["latitude"])), bearings, d[ground]
    )
    total_samples = ys.size
    return lon, lat, d[ground], xs[ground], water_at, total_samples, xs.shape[1]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--view-dir", type=Path, required=True)
    parser.add_argument("--coverage", type=Path, default=COVERAGE)
    parser.add_argument("--rules", type=Path, default=RULES)
    parser.add_argument("--pixel-step", type=int, default=2, help="sample every Nth pixel in each direction")
    args = parser.parse_args()
    view_dir = args.view_dir if args.view_dir.is_absolute() else ROOT / args.view_dir

    manifest_path = next(view_dir.glob("*_camera_space_manifest.json"))
    manifest = json.loads(manifest_path.read_text())
    distance_path = next(view_dir.glob("*_geometry_masks/ground_distance_m.png"))
    distance = np.asarray(Image.open(distance_path))
    # Open water (sea, bay, creek) counts only toward coast_water; land themes
    # are judged on the land an area shows (owner decision 2026-12-10).
    water = np.zeros(distance.shape, dtype=bool)
    for name in OPEN_WATER_MASKS:
        mask_path = distance_path.with_name(f"{name}.png")
        if mask_path.exists():
            water |= np.asarray(Image.open(mask_path)) > 0
    view_id = manifest["viewpoint"]["viewpoint_id"]
    year = int(manifest["snapshot_year"])

    periods, levels = coverage_definitions()
    period = period_for(year, periods)
    rules = list(csv.DictReader(args.rules.open()))
    localities = gpd.read_file(args.coverage, layer="localities", engine="pyogrio")
    coverage = gpd.read_file(args.coverage, layer="research_coverage", engine="pyogrio")
    coverage = coverage[coverage.period == period]
    cell = {(r.locality, r.theme): r for r in coverage.itertuples()}

    lon, lat, dist, column, is_water, total, columns = ground_points(manifest, distance, water, args.pixel_step)
    points = gpd.GeoDataFrame(
        {"distance_m": dist, "column": column, "water": is_water}, geometry=gpd.points_from_xy(lon, lat), crs=4326
    ).to_crs(localities.crs)
    joined = gpd.sjoin(points, localities[["locality", "geometry"]], how="left", predicate="within")
    joined = joined[~joined.index.duplicated(keep="first")]
    band_of = np.full(len(joined), None, dtype=object)
    for rule in rules:
        inside = (joined.distance_m >= float(rule["min_m"])) & (joined.distance_m < float(rule["max_m"]))
        band_of[inside.to_numpy()] = rule["band"]
    joined["band"] = band_of

    areas = []
    for rule in rules:
        in_band = joined[joined.band == rule["band"]]
        themes = rule["required_themes"].split(";")
        for locality, rows in in_band.dropna(subset=["locality"]).groupby("locality"):
            share = len(rows) / total
            width_share = rows.column.nunique() / columns
            land = rows[~rows.water]

            # Visually significant by area, or by width: a distant area is a
            # thin strip but can span much of the view.
            def is_significant(part):
                return (len(part) / total >= float(rule["min_frame_share"])
                        or part.column.nunique() / columns >= float(rule["min_width_share"]))

            significant_all = is_significant(rows)
            land_significant = is_significant(land) if len(land) else False
            area_themes = [t for t in themes if t != "coast_water" and land_significant]
            # The rules file alone decides which themes a band needs; open water
            # can only bring in coast_water, and only where the band asks for it.
            if significant_all and "coast_water" in themes:
                area_themes.append("coast_water")
            significant = bool(area_themes)
            theme_results = {}
            # An area too small to count lists only coast_water if it shows water.
            for theme in area_themes or (["coast_water"] if rows.water.any() and "coast_water" in themes else []):
                record = cell.get((locality, theme))
                level = record.coverage_level if record is not None else "none"
                rank = levels.index(level)
                result = (
                    "pass" if rank >= levels.index(rule["pass_at_least"])
                    else "warning" if rank >= levels.index(rule["warning_at_least"])
                    else "research_required"
                )
                theme_results[theme] = {
                    "coverage_level": level,
                    "result": result,
                    "claims": int(record.claims) if record is not None else 0,
                    "claim_ids": (record.claim_ids.split(";")[:20] if record is not None and record.claim_ids else []),
                }
            areas.append({
                "locality": locality,
                "band": rule["band"],
                "distance_m": [round(float(rows.distance_m.min())), round(float(rows.distance_m.max()))],
                "frame_share": round(share, 6),
                "width_share": round(width_share, 4),
                "land_share": round(len(land) / total, 6),
                "water_share": round((len(rows) - len(land)) / total, 6),
                "land_significant": bool(land_significant),
                "significant": bool(significant),
                "scale_note": rule["scale_note"],
                "themes": theme_results,
                "result": worst(t["result"] for t in theme_results.values()),
            })
    areas.sort(key=lambda a: ([r["band"] for r in rules].index(a["band"]), -a["frame_share"]))

    ground_share = len(joined) / total
    outside = round(ground_share - sum(a["frame_share"] for a in areas), 6)
    significant_results = [a["result"] for a in areas if a["significant"]]
    audit = {
        "view_id": view_id,
        "snapshot_year": year,
        "period": period,
        "rules_file": str(args.rules.relative_to(ROOT)) if args.rules.is_relative_to(ROOT) else str(args.rules),
        "coverage_file": str(args.coverage.relative_to(ROOT)) if args.coverage.is_relative_to(ROOT) else str(args.coverage),
        "pixel_step": args.pixel_step,
        "frame": {
            "sky_share": round(1.0 - ground_share, 6),
            "ground_share": round(ground_share, 6),
            "outside_localities_share": outside,
            "outside_localities_note": "ground outside the modern-land locality cells: open water, tidal ground or land beyond the model's localities",
        },
        "areas": areas,
        "summary": {result: sum(1 for a in areas if a["significant"] and a["result"] == result) for result in RESULT_ORDER},
        "status": worst(significant_results),
        "notes": [NOTE, "Terrain and the skyline come from the elevation model, not from claims, so they are not scored here."],
    }
    out_json = view_dir / f"{view_id}_view_research_audit.json"
    out_json.write_text(json.dumps(audit, indent=2))

    lines = [f"# Research audit: {view_id} ({year}, period {period})", "", f"Status: **{audit['status']}**. {NOTE}", "",
             f"Sky {audit['frame']['sky_share']:.0%} of the frame; ground {audit['frame']['ground_share']:.0%}, "
             f"of which {outside:.0%} of the frame is outside the locality cells (open water, tidal ground or beyond the model).", "",
             "| Band | Locality | Share of frame | Share of width | Result | Themes |", "|---|---|---|---|---|---|"]
    for a in areas:
        if not a["significant"]:
            continue
        detail = "; ".join(f"{t}: {v['result']} ({v['coverage_level']})" for t, v in a["themes"].items())
        lines.append(f"| {a['band']} | {a['locality']} | {a['frame_share']:.1%} | {a['width_share']:.0%} | {a['result']} | {detail} |")
    minor = [a for a in areas if not a["significant"]]
    if minor:
        lines += ["", "Visible but too small in frame to count at this scale (not in the status): " + ", ".join(sorted({a['locality'] for a in minor})) + "."]
    (view_dir / f"{view_id}_view_research_audit.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({"view_id": view_id, "status": audit["status"], "summary": audit["summary"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
