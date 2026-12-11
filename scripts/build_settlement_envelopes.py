"""Drawable settlement envelopes for settlements known only as points.

Reads from the package:
- render_classes.csv: feature_id, render_class, reason (class `covered` or
  `research` is listed but not drawn);
- class_forms.csv: class, radius_m, form_basis, attributes_json (the class-level
  form: heights, density, roofs, visual notes, negative constraints);
- envelope_settings.csv: key,value with window_from, window_to, model_priority.

For each drawn settlement it takes the preferred point from the canonical model
and writes a circular envelope (geometry_role `plausible_render_envelope`).
For every presence state of that settlement that overlaps the window, it writes
an envelope state over the overlap: the presence state's status, evidence
class and confidence are kept (presence), and the class form is labelled
plausible in `form_evidence` (form). Nothing in this script names a place.

Run: sh scripts/qgis_python.sh scripts/build_settlement_envelopes.py --package contributions/<package> --prefix <ID>
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from pathlib import Path

import geopandas as gpd

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "data" / "build" / "historical_model.gpkg"


def read_csv(path: Path) -> list[dict]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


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
    settings = {r["key"]: r["value"] for r in read_csv(package / "envelope_settings.csv")}
    window_from, window_to = int(settings["window_from"]), int(settings["window_to"])
    priority = settings["model_priority"]
    forms = {r["class"]: r for r in read_csv(package / "class_forms.csv")}
    classes = read_csv(package / "render_classes.csv")

    points = gpd.read_file(MODEL, layer="feature_point_geometry", engine="pyogrio").to_crs(32643)
    points = points.sort_values("preferred_for_model", ascending=False).drop_duplicates("feature_id")
    database = sqlite3.connect(MODEL)
    names = dict(database.execute("SELECT feature_id, canonical_name FROM feature"))

    features, states, n_geom, n_state = [], [], 0, 0
    for row in classes:
        form = forms.get(row["render_class"])
        if form is None:
            continue  # covered or research: listed, not drawn
        fid = row["feature_id"]
        point = points[points.feature_id == fid]
        if point.empty:
            print(f"skip {fid}: no point")
            continue
        n_geom += 1
        external_id = f"{args.prefix}-G{n_geom:03d}"
        radius = float(form["radius_m"])
        geom = gpd.GeoSeries([point.geometry.iloc[0].buffer(radius, 32)], crs=32643).to_crs(4326).iloc[0]
        features.append({
            "feature_id": fid, "feature_type": "settlement_envelope", "canonical_name": names.get(fid, fid),
            "external_id": external_id, "source_id": None, "geometry_role": "plausible_render_envelope",
            "valid_from": window_from, "valid_to": window_to, "horizontal_uncertainty_m": radius,
            "confidence": "low", "preferred_for_model": True, "geometry": geom,
        })
        presence = database.execute(
            """SELECT state_id, valid_from, valid_to, status, evidence_class, confidence, description
               FROM feature_state WHERE feature_id = ? AND superseded_at IS NULL
               AND (valid_from IS NULL OR valid_from <= ?) AND (valid_to IS NULL OR valid_to >= ?)
               AND status NOT LIKE 'absent%' ORDER BY valid_from""",
            (fid, window_to, window_from),
        ).fetchall()
        for state_id, vf, vt, status, evidence, confidence, description in presence:
            start = max(window_from, vf if vf is not None else window_from)
            end = min(window_to, vt if vt is not None else window_to)
            if start > end:
                continue
            n_state += 1
            attrs = json.loads(form["attributes_json"])
            attrs.update({
                "render_category": "settlement_context",
                "name": names.get(fid, fid),
                "settlement_id": external_id,
                "form_evidence": f"plausible: {form['form_basis']}",
                "presence_basis": f"{state_id}: {description or status}",
                "envelope": f"circle of {radius:.0f} m radius around the settlement point; not a footprint",
            })
            states.append({
                "state_id": f"{args.prefix}-ST{n_state:03d}", "feature_id": fid,
                "valid_from": start, "valid_to": end,
                "description": f"{names.get(fid, fid)}: {row['render_class']} form (class level) for {start}-{end}; presence from {state_id}.",
                "status": status, "attributes_json": json.dumps(attrs),
                "evidence_class": evidence, "confidence": confidence,
                "model_priority": priority, "model_version": f"{package.name}-0.1",
            })
    gpd.GeoDataFrame(features, geometry="geometry", crs=4326).to_file(package / "features.geojson", driver="GeoJSON")
    write_csv(package / "states.csv", states)
    print(f"{n_geom} envelopes; {n_state} states")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
