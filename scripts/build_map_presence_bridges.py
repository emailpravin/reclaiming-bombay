"""Bridge dated map sightings into presence between maps.

Rule: a feature shown on two dated maps is present between them, unless
  - a map in between records it as not shown, or
  - a recorded state of absence overlaps the gap.
Bridge states only fill years in which the feature has no state at all, so they
never displace an existing state or its rendering attributes.

Inputs are computed, not typed: every `map_observations.csv` in a
`contributions/dated-map-reading-*` package (feature, observation, claim id) and
the claim dates and existing states in the canonical model. Output is a
contribution package for owner review.
"""
from __future__ import annotations

import argparse
import csv
import json
import sqlite3
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKAGE_ID = "map-bracketed-presence"
POSITIVE = {"observed", "observed_site", "new_observed", "new_identity"}
NEGATIVE = {"not_shown"}
MODEL_VERSION = f"{PACKAGE_ID}-0.1"


def subtract(span, covered):
    """Years in span [a, b] not inside any covered interval; returns sub-intervals."""
    a, b = span
    gaps, cur = [], a
    for lo, hi in sorted(covered):
        if hi < cur or lo > b:
            continue
        if lo > cur:
            gaps.append((cur, lo - 1))
        cur = max(cur, hi + 1)
        if cur > b:
            break
    if cur <= b:
        gaps.append((cur, b))
    return gaps


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--model", default="data/build/historical_model.gpkg")
    p.add_argument("--output", default=f"contributions/{PACKAGE_ID}")
    args = p.parse_args()
    db = sqlite3.connect(ROOT / args.model)
    claim_dates = {cid: (vf, vt) for cid, vf, vt in db.execute("select claim_id, valid_from, valid_to from claim")}
    claim_contrib = dict(db.execute("select claim_id, contribution_id from claim"))
    names = dict(db.execute("select feature_id, canonical_name from feature"))
    states = defaultdict(list)
    for fid, vf, vt, status, contrib in db.execute(
            "select feature_id, valid_from, valid_to, status, contribution_id from feature_state where superseded_at is null"):
        if contrib == PACKAGE_ID:
            continue
        states[fid].append((-10_000 if vf is None else vf, 10_000 if vt is None else vt, status or ""))

    sightings = defaultdict(list)  # fid -> [(from, to, kind, claim_id, package)]
    for obs in sorted((ROOT / "contributions").glob("dated-map-reading-*/map_observations.csv")):
        package = obs.parent.name
        for row in csv.DictReader(open(obs, encoding="utf-8")):
            fid, cid, kind = row.get("feature_id"), row.get("claim_id"), row.get("observation")
            if not fid or not cid or cid not in claim_dates:
                continue
            if kind in POSITIVE or kind in NEGATIVE:
                vf, vt = claim_dates[cid]
                if vf is None or vt is None:
                    continue
                sightings[fid].append((vf, vt, "pos" if kind in POSITIVE else "neg", cid, package))

    bridges, out_states, decisions = [], [], []
    for fid in sorted(sightings):
        pos = sorted(s for s in sightings[fid] if s[2] == "pos")
        neg = [s for s in sightings[fid] if s[2] == "neg"]
        for a, b in zip(pos, pos[1:]):
            start, end = a[1], b[0]  # latest date of the earlier sighting, earliest of the later
            row = {"feature_id": fid, "name": names.get(fid, ""), "from_claim": a[3], "from_package": a[4], "to_claim": b[3],
                   "to_package": b[4], "bridge_from": start, "bridge_to": end, "filled": "", "result": ""}
            if end - start < 2:
                row["result"] = "no gap"; bridges.append(row); continue
            if any(start < n[0] and n[1] < end for n in neg):
                row["result"] = "broken: not shown on a map in between"; bridges.append(row); continue
            if any(st.startswith("absent") and lo <= end and hi >= start for lo, hi, st in states[fid]):
                row["result"] = "broken: a recorded absence overlaps the gap"; bridges.append(row); continue
            gaps = subtract((start + 1, end - 1), [(lo, hi) for lo, hi, _ in states[fid]])
            if not gaps:
                row["result"] = "already covered by existing states"; bridges.append(row); continue
            row["filled"] = ";".join(f"{g0}-{g1}" for g0, g1 in gaps); row["result"] = "bridged"
            bridges.append(row)
            did = f"MBP-D{len(decisions) + 1:03d}"
            decisions.append({"decision_id": did, "feature_id": fid, "decision_type": "presence_between_maps",
                              "decision_text": f"Treat {names.get(fid, fid)} as present {start}-{end}, between two dated maps that show it ({a[4]} and {b[4]}).",
                              "valid_from": start, "valid_to": end, "confidence": "medium",
                              "rationale": "Shown on both maps; no map in between records it as not shown and no recorded absence overlaps the gap.",
                              "model_version": MODEL_VERSION, "supporting_claim_ids": f"{a[3]};{b[3]}"})
            for g0, g1 in gaps:
                out_states.append({"state_id": f"MBP-ST{len(out_states) + 1:03d}", "feature_id": fid, "valid_from": g0, "valid_to": g1,
                                   "description": f"{names.get(fid, fid)}: present between dated map sightings ({start} and {end}).",
                                   "status": "present_inferred",
                                   "attributes_json": json.dumps({"name": names.get(fid, ""), "evidence_ids": f"{a[3]};{b[3]}",
                                                                  "decision_id": did, "rule": "present between two dated maps that show it"}, ensure_ascii=False),
                                   "evidence_class": "strongly_inferred", "confidence": "medium", "model_priority": 10,
                                   "model_version": MODEL_VERSION})

    out = ROOT / args.output
    out.mkdir(parents=True, exist_ok=True)
    def wcsv(name, rows, fields):
        with open(out / name, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n"); w.writeheader(); w.writerows(rows)
    wcsv("states.csv", out_states, ["state_id", "feature_id", "valid_from", "valid_to", "description", "status", "attributes_json",
                                    "evidence_class", "confidence", "model_priority", "model_version"])
    wcsv("model_decisions.csv", decisions, ["decision_id", "feature_id", "decision_type", "decision_text", "valid_from", "valid_to",
                                            "confidence", "rationale", "model_version", "supporting_claim_ids"])
    wcsv("bridges.csv", bridges, ["feature_id", "name", "from_claim", "from_package", "to_claim", "to_package",
                                  "bridge_from", "bridge_to", "filled", "result"])
    from collections import Counter
    print(json.dumps({"features_with_sightings": len(sightings), "pairs": len(bridges),
                      "results": Counter(b["result"] for b in bridges), "states": len(out_states),
                      "features_bridged": len({s["feature_id"] for s in out_states}),
                      "cover_1850": sorted({s["feature_id"] for s in out_states if s["valid_from"] <= 1850 <= s["valid_to"]})}, indent=1, default=str))


if __name__ == "__main__":
    main()
