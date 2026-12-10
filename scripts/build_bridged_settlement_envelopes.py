"""Plausible render envelopes for bridged villages in the 1850 view.

For each settlement classed `village` in this package's render_classes.csv
(an owner-reviewed table), take its bridge state from map-bracketed-presence and
its preferred point from the canonical model, and write a plausible envelope
(a circle of fixed radius, not a footprint) with class-level form attributes
copied from the existing c.1850 village envelopes. Everything about form is
labelled plausible; presence rests on the map bridges.
"""
import csv, json, sqlite3
from pathlib import Path
from osgeo import ogr, osr

ogr.UseExceptions()
ROOT = Path(__file__).resolve().parents[1]
PKG = ROOT / "contributions" / "bridged-settlement-envelopes"
RADIUS_M = 150.0
VERSION = "bridged-settlement-envelopes-0.1"

classes = {r["feature_id"]: r for r in csv.DictReader(open(PKG / "render_classes.csv"))}
bridges = {}
for r in csv.DictReader(open(ROOT / "contributions" / "map-bracketed-presence" / "states.csv")):
    if r["feature_id"] in classes:
        bridges.setdefault(r["feature_id"], []).append(r)
names = dict(sqlite3.connect(ROOT / "data/build/historical_model.gpkg").execute("select feature_id, canonical_name from feature"))
ds = ogr.Open(str(ROOT / "data/build/historical_model.gpkg")); lyr = ds.GetLayerByName("feature_point_geometry")
utm = lyr.GetSpatialRef(); utm.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
wgs = osr.SpatialReference(); wgs.ImportFromEPSG(4326); wgs.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
to_wgs = osr.CoordinateTransformation(utm, wgs)
points = {}
for f in lyr:
    fid = f.GetField("feature_id")
    if classes.get(fid, {}).get("render_class") == "village":
        best = points.get(fid)
        if best is None or f.GetField("preferred_for_model") == 1:
            points[fid] = f.GetGeometryRef().Clone()
feats, states = [], []
for fid, c in classes.items():
    if c["render_class"] != "village" or fid not in points or fid not in bridges:
        continue
    ring = points[fid].Buffer(RADIUS_M, 16); ring.Transform(to_wgs)
    name = names.get(fid, fid)
    feats.append({"type": "Feature", "geometry": json.loads(ring.ExportToJson()),
                  "properties": {"feature_id": fid, "feature_type": "settlement_envelope", "canonical_name": name,
                                 "external_id": f"BSE-G{len(feats) + 1:03d}", "source_id": None, "geometry_role": "plausible_render_envelope",
                                 "valid_from": None, "valid_to": None, "horizontal_uncertainty_m": RADIUS_M, "confidence": "low",
                                 "preferred_for_model": True}})
    for b in bridges[fid]:
        ev = json.loads(b["attributes_json"]).get("evidence_ids", "")
        states.append({"state_id": f"BSE-ST{len(states) + 1:03d}", "feature_id": fid, "valid_from": b["valid_from"], "valid_to": b["valid_to"],
                       "description": f"{name}: village present between dated map sightings; form modelled at class level.",
                       "status": "present_inferred",
                       "attributes_json": json.dumps({
                           "render_category": "settlement_context", "name": name, "typical_height_m": 3.5, "maximum_height_m": 7.0,
                           "visual_notes": "a small village known from dated maps only: a loose cluster of low tiled and thatched roofs among palms, gardens and fields; form not documented",
                           "negative_constraints": "no modern buildings; no railway unless the snapshot has one; do not show a dense town; keep the extent loose and broken by trees and fields",
                           "evidence_ids": ev, "form_evidence": "plausible: class-level village form copied from the reviewed c.1850 Bandra and Mahim envelopes",
                           "envelope": f"circle of {int(RADIUS_M)} m radius around the settlement point; not a footprint"}, ensure_ascii=False),
                       "evidence_class": "plausible", "confidence": "low", "model_priority": 12, "model_version": VERSION})
json.dump({"type": "FeatureCollection", "features": feats}, open(PKG / "features.geojson", "w"), indent=1, ensure_ascii=False)
with open(PKG / "states.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=list(states[0]), lineterminator="\n"); w.writeheader(); w.writerows(states)
with open(PKG / "model_decisions.csv", "w", newline="") as fh:
    w = csv.writer(fh, lineterminator="\n")
    w.writerow(["decision_id", "feature_id", "decision_type", "decision_text", "valid_from", "valid_to", "confidence", "rationale", "model_version", "supporting_claim_ids"])
    w.writerow(["BSE-D001", "", "render_model", "Draw bridged villages in dated views as plausible class-level envelopes (150 m circles, low roofs among palms and fields). Urbanising districts and landmarks are not drawn until their form is researched.",
                "", "", "low", "Presence rests on two dated map sightings; form is not documented, so a class-level village form is used and labelled plausible.", VERSION, ""])
print(len(feats), "envelopes;", len(states), "states")
