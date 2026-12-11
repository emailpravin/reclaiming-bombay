"""One command from a place, a direction and a year to a ready-to-paste view pack.

  sh scripts/qgis_python.sh scripts/make_view.py --at "Mount Mary church" --toward "Mahim Fort" --year 1850

Steps:
1. Resolve --at and --toward. Each is a model feature (canonical name, alias
   or feature ID), a modern locality, or "lat,lon"; --toward may also be a
   bearing in degrees. An ambiguous name stops with the candidates listed:
   qualify it (for example by locality) or use the feature ID.
2. Build the year's snapshot if it is missing or older than the packages or
   the builder; the tracked migration/ summaries the builder rewrites are
   restored afterwards.
3. Compile the view (42_camera_space_guardrails.py), audit its research
   coverage (audit_view_coverage.py) and run the gate and record
   (view_gate_record.py).
4. Write PASTE_INTO_CHATGPT.md: gate status, the images to upload in order,
   the prompt, the evidence for every feature drawn, the land-cover legend and
   what the evidence does not cover.

The pack is written to outputs/views/<view-id>/.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
from pathlib import Path

import geopandas as gpd
from pyproj import Geod

ROOT = Path(__file__).resolve().parents[1]
MODEL = ROOT / "data" / "build" / "historical_model.gpkg"
SNAPSHOTS = ROOT / "data" / "build" / "snapshots"
COVERAGE = ROOT / "data" / "build" / "research_coverage.gpkg"
VIEWS = ROOT / "outputs" / "views"
GEOD = Geod(ellps="WGS84")
PY = sys.executable
UPLOADS = [
    ("geometry_control", "Image 1: geometry control (land, water, tidal ground, landmasses, skyline)"),
    ("natural_surface_control", "Image 2: natural surface (land cover; legend below)"),
    ("dated_construction_control", "Image 3: dated construction (roads, causeways, registered structures)"),
]
STYLE = ("A naturalistic daylight photograph-like view, as if taken in {year} from this exact spot at eye "
         "height. No modern buildings, vehicles, wires or materials.")


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def parse_latlon(text: str):
    match = re.fullmatch(r"\s*(-?\d+(?:\.\d+)?)\s*,\s*(-?\d+(?:\.\d+)?)\s*", text)
    return (float(match.group(1)), float(match.group(2))) if match else None


def representative_point(feature_id: str, snapshot: Path | None):
    """The feature's point in the year's snapshot if present, else its preferred model geometry."""
    sources = []
    if snapshot is not None and snapshot.exists():
        sources += [(snapshot, layer) for layer in ("historical_feature_points", "historical_feature_polygons", "historical_feature_lines")]
    sources += [(MODEL, layer) for layer in ("feature_point_geometry", "feature_polygon_geometry", "feature_line_geometry")]
    for path, layer in sources:
        frame = gpd.read_file(path, layer=layer, where=f"feature_id = '{feature_id}'", engine="pyogrio")
        if frame.empty:
            continue
        if "preferred_for_model" in frame:
            frame = frame.sort_values("preferred_for_model", ascending=False)
        geom = frame.to_crs(4326).geometry.iloc[0]
        point = geom if geom.geom_type == "Point" else geom.representative_point()
        return point.y, point.x
    return None


def resolve(text: str, snapshot: Path | None) -> dict:
    latlon = parse_latlon(text)
    if latlon:
        return {"query": text, "kind": "coordinates", "latitude": latlon[0], "longitude": latlon[1], "name": text}
    with sqlite3.connect(MODEL) as database:
        # Exact name, alias or ID, plus any same-name place qualified by
        # locality ("Dongri (South Mumbai)", "Dongri (Uttan)"): a bare shared
        # name must never silently pick one of them.
        exact = database.execute(
            """SELECT DISTINCT f.feature_id, f.canonical_name FROM feature f
               LEFT JOIN feature_name n ON n.feature_id = f.feature_id
               WHERE f.feature_id = ? OR lower(f.canonical_name) = lower(?) OR lower(n.name) = lower(?)
                  OR lower(f.canonical_name) LIKE lower(?) || ' (%'""",
            (text, text, text, text),
        ).fetchall()
        partial = [] if exact else database.execute(
            """SELECT DISTINCT f.feature_id, f.canonical_name FROM feature f
               LEFT JOIN feature_name n ON n.feature_id = f.feature_id
               WHERE lower(f.canonical_name) LIKE lower(?) OR lower(n.name) LIKE lower(?) LIMIT 15""",
            (f"%{text}%", f"%{text}%"),
        ).fetchall()
    localities = gpd.read_file(COVERAGE, layer="localities", engine="pyogrio").to_crs(4326)
    locality = localities[localities.locality.str.lower() == text.lower()]
    # A feature is more specific than the modern locality of the same name, so
    # the locality is used only when no feature matches.
    candidates = [("feature", fid, name) for fid, name in exact] or [("locality", r.locality_id, r.locality) for r in locality.itertuples()]
    if len(candidates) == 1:
        kind, identifier, name = candidates[0]
        if kind == "feature":
            point = representative_point(identifier, snapshot)
            if point is None:
                raise SystemExit(f"{text!r} resolves to {identifier}, which has no geometry")
        else:
            rp = locality.geometry.iloc[0].representative_point()
            point = (rp.y, rp.x)
        return {"query": text, "kind": kind, "id": identifier, "name": name, "latitude": point[0], "longitude": point[1]}
    listed = candidates or [("feature", fid, name) for fid, name in partial]
    lines = "\n".join(f"  {kind}: {identifier}  ({name})" for kind, identifier, name in listed) or "  none"
    raise SystemExit(f"{text!r} is {'ambiguous' if candidates else 'not found'}; candidates:\n{lines}\n"
                     "Qualify the name, or pass a feature ID or lat,lon.")


def snapshot_is_stale(snapshot: Path) -> bool:
    if not snapshot.exists():
        return True
    built = snapshot.stat().st_mtime
    inputs = [ROOT / "scripts" / "build_canonical_model.py"] + [p for p in (ROOT / "contributions").rglob("*") if p.is_file()]
    return any(p.stat().st_mtime > built for p in inputs)


def build_snapshot(year: int) -> None:
    """Build the year's snapshot, restoring the tracked migration/ files the builder rewrites."""
    migration = ROOT / "migration"
    with tempfile.TemporaryDirectory() as saved:
        backup = Path(saved) / "migration"
        shutil.copytree(migration, backup)
        try:
            subprocess.run([PY, str(ROOT / "scripts" / "build_canonical_model.py"), "--year", str(year)],
                           cwd=ROOT, check=True, capture_output=True)
        finally:
            shutil.rmtree(migration)
            shutil.copytree(backup, migration)


def run(*args: str) -> None:
    result = subprocess.run([PY, *args], cwd=ROOT, capture_output=True, text=True)
    if result.returncode != 0:
        raise SystemExit(f"{Path(args[0]).name} failed:\n{result.stderr[-3000:]}")


def paste_file(pack: Path, view_id: str, request: str, style: str) -> str:
    manifest = json.loads((pack / f"{view_id}_camera_space_manifest.json").read_text())
    audit = json.loads((pack / f"{view_id}_view_research_audit.json").read_text())
    record = json.loads((pack / f"{view_id}_render_record.json").read_text())
    legend = json.loads((pack / f"{view_id}_natural_surface_legend.json").read_text())
    prompt = (pack / f"{view_id}_visual_generation_prompt.md").read_text()
    gate = record["pre_generation_gate"]
    prompt = re.sub(r"`outputs/views/[^`]*?_(geometry_control|natural_surface_control|dated_construction_control|combined_control)\.png`",
                    lambda m: next((label for key, label in UPLOADS if key == m.group(1)), "the combined QA control (not uploaded)"), prompt)

    research = next(c for c in gate["checks"] if c["check"].startswith("research coverage"))
    if gate["ready_for_generation"]:
        status = f"READY ({gate['status']}). " + (f"{research['accepted_count']} research gaps accepted by the owner." if research["accepted_count"] else "")
    else:
        failed = [c["check"] for c in gate["checks"] if c["result"] == "fail"]
        reasons = []
        if research["unaccepted_count"]:
            reasons.append(f"{research['unaccepted_count']} research gaps in visually significant areas need the owner's "
                           f"written acceptance in config/view_acceptances/{view_id}.csv, or research first")
        reasons += [f"failed check: {name}" for name in failed if not name.startswith("research coverage")]
        status = "NOT READY: the gate failed. " + "; ".join(reasons) + ". Do not generate until then."
    lines = [f"# Paste into ChatGPT: {request}", "", f"**Gate:** {status}", "",
             "## Upload these images, in this order", ""]
    lines += [f"{i}. `{view_id}_{key}.png` ({label.split(': ', 1)[1]})" for i, (key, label) in enumerate(UPLOADS, 1)]
    lines += ["", "The combined and annotated plates are for checking only; do not upload them.", "",
              "## Prompt (copy everything from here to the end of the Evidence section)", "", style.format(year=manifest["snapshot_year"]), "", prompt.strip(), ""]

    features = manifest["camera_space_targets_left_to_right"] + manifest["dated_linear_features"]
    lines += ["## Evidence for what is drawn", "",
              "Documented and strongly inferred features follow their sources. Plausible features are class-level "
              "reconstructions: keep them generic and low in detail, and do not add distinctive buildings to them.", "",
              "| Feature | Evidence | Confidence | Basis |", "|---|---|---|---|"]
    for f in features:
        lines.append(f"| {f['name']} | {f.get('evidence_class')} | {f.get('confidence')} | {f.get('form_evidence') or f.get('contribution_id') or ''} |")
    lines += ["", "## Land-cover colours in Image 2", "", "| Colour | Cover | Meaning |", "|---|---|---|"]
    for entry in legend["entries"]:
        if entry["kind"] == "land_cover":
            lines.append(f"| {entry['colour']} | {entry['class']} | {entry['meaning']} |")
    lines += ["", "## What the evidence does not cover (not for ChatGPT; for the owner)", "",
              f"Research audit status: **{audit['status']}** for period {audit['period']}. " + audit["notes"][0], ""]
    for area in audit["areas"]:
        if area["significant"] and area["result"] != "pass":
            gaps = [f"{t} ({v['coverage_level']})" for t, v in area["themes"].items() if v["result"] != "pass"]
            lines.append(f"- {area['band']}, {area['locality']}: {', '.join(gaps)}")
    return "\n".join(lines) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--at", required=True, help="camera place: feature name, alias or ID, locality, or lat,lon")
    parser.add_argument("--toward", required=True, help="target place (as --at) or a bearing in degrees")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--fov", type=float, default=60.0)
    parser.add_argument("--aspect-ratio", default="2:1 panoramic landscape",
                        help="frame shape, e.g. '2:1 panoramic landscape', '3:2 landscape', '4:5 portrait'")
    parser.add_argument("--id", default=None, help="view ID; default from the places and year")
    parser.add_argument("--request", default=None, help="the request in the owner's words")
    parser.add_argument("--style", default=STYLE)
    parser.add_argument("--from-water", action="store_true", help="the camera is deliberately on water (from a boat)")
    parser.add_argument("--rebuild", action="store_true", help="rebuild the year's snapshot even if it is current")
    parser.add_argument("--dry-run", action="store_true", help="resolve places and print the camera only")
    args = parser.parse_args()

    snapshot = SNAPSHOTS / f"bombay_{args.year}.gpkg"
    at = resolve(args.at, snapshot)
    try:
        bearing = float(args.toward) % 360.0
        toward = {"query": args.toward, "kind": "bearing", "name": f"{bearing:.1f} degrees"}
    except ValueError:
        toward = resolve(args.toward, snapshot)
        bearing, _, distance = GEOD.inv(at["longitude"], at["latitude"], toward["longitude"], toward["latitude"])
        bearing %= 360.0
        toward["distance_m"] = round(distance, 1)
    view_id = slug(args.id) if args.id else slug(f"{at['name']}-to-{toward['name']}-{args.year}")
    request = args.request or f"{at['name']} toward {toward['name']}, {args.year}"
    camera = {"latitude": at["latitude"], "longitude": at["longitude"], "bearing_true_deg": round(bearing, 6),
              "horizontal_fov_deg": args.fov, "aspect_ratio": args.aspect_ratio, "year": args.year}
    if args.dry_run:
        print(json.dumps({"view_id": view_id, "at": at, "toward": toward, "camera": camera}))
        return 0

    if args.rebuild or snapshot_is_stale(snapshot):
        build_snapshot(args.year)
    pack = VIEWS / view_id
    if pack.exists():
        shutil.rmtree(pack)
    run(str(ROOT / "scripts" / "42_camera_space_guardrails.py"),
        "--latitude", f"{at['latitude']:.7f}", "--longitude", f"{at['longitude']:.7f}",
        "--bearing", f"{bearing:.6f}", "--fov", str(args.fov), "--aspect-ratio", args.aspect_ratio,
        "--year", str(args.year),
        "--snapshot", str(snapshot), "--output-root", str(VIEWS.relative_to(ROOT)),
        "--id", view_id, "--name", request, *(["--observer-on-water"] if args.from_water else []))
    run(str(ROOT / "scripts" / "audit_view_coverage.py"), "--view-dir", str(pack))
    run(str(ROOT / "scripts" / "view_gate_record.py"), "--view-dir", str(pack), "--request", request)
    (pack / "PASTE_INTO_CHATGPT.md").write_text(paste_file(pack, view_id, request, args.style))
    record = json.loads((pack / f"{view_id}_render_record.json").read_text())
    print(json.dumps({"view_id": view_id, "pack": str(pack.relative_to(ROOT)), "at": at, "toward": toward,
                      "gate": record["pre_generation_gate"]["status"],
                      "ready_for_generation": record["pre_generation_gate"]["ready_for_generation"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
