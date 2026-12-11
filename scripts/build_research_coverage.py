"""Build the theme-by-period research-coverage map from the canonical model.

Coverage is computed, never typed in:

- Locality units are Voronoi cells around frozen OpenStreetMap locality points
  (place=suburb|quarter|village|town), clipped to modern land. Modern land is
  derived from the frozen OSM coastline (land lies left of each coastline way)
  and limited to the project's selectable area from the 1640 snapshot.
- Each claim in the canonical model is placed in the localities its feature's
  geometry touches, and in the periods its own valid_from/valid_to overlap.
  A claim without dates takes the span of its feature's states from the same
  contribution; otherwise it is counted as undated.
- Each locality x theme x period cell is scored from the evidence classes and
  the number of distinct sources behind its claims.

Outputs a GeoPackage (data/build is regenerable), a PNG map grid and a
markdown report. The coverage map is research metadata, never evidence.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

import geopandas as gpd
import matplotlib
import pandas as pd
from shapely.geometry import MultiPoint, Point, Polygon, box
from shapely.ops import linemerge, polygonize, unary_union, voronoi_diagram

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
CRS = "EPSG:32643"

THEMES = [  # (theme id, label, feature_id prefixes)
    ("settlements", "Settlements", ("settlement", "settlement-zone")),
    ("landmarks", "Landmarks and heritage", ("landmark", "architecture")),
    ("transport", "Transport", ("route",)),
    ("coast_water", "Coast and water", ("shore", "shoreline", "water", "surface-zone", "surface-exception", "landscape")),
    ("land_use", "Land use and livelihood", ("landcover", "cultivation", "activity")),
    ("geology_terrain", "Geology, soils and terrain", ("substrate", "soil-association", "soil-map", "hill")),
]
PERIODS = [  # (period id, label, first year, last year)
    ("p0_pre1534", "before 1534", -10_000, 1533),
    ("p1_1534_1660", "1534-1660", 1534, 1660),
    ("p2_1661_1799", "1661-1799", 1661, 1799),
    ("p3_1800_1849", "1800-1849", 1800, 1849),
    ("p4_1850_1899", "1850-1899", 1850, 1899),
    ("p5_1900_1954", "1900-1954", 1900, 1954),
    ("p6_1955_now", "1955-now", 1955, 3000),
    ("undated", "undated", None, None),
]
LEVELS = ["none", "speculative", "plausible", "single_source", "corroborated"]
LEVEL_LABEL = {
    "none": "no claims",
    "speculative": "speculative or lead only",
    "plausible": "plausible reconstruction",
    "single_source": "documented, one source",
    "corroborated": "documented, two or more sources",
}
LEVEL_COLOUR = {"none": "#eeeeee", "speculative": "#d6e4f0", "plausible": "#9ec3df",
                "single_source": "#4a8bc2", "corroborated": "#0d4a85"}
STRONG = {"documented", "strongly_inferred"}
SNAPSHOT_YEARS = (1640, 1850)
PLACE_TYPES = {"suburb", "quarter", "village", "town"}


def theme_of(feature_id: str) -> str:
    prefix = feature_id.split(":", 1)[0]
    for theme, _, prefixes in THEMES:
        if prefix in prefixes:
            return theme
    return "other"


def periods_of(vf, vt) -> list[str]:
    if vf is None and vt is None:
        return ["undated"]
    a = vf if vf is not None else vt
    b = vt if vt is not None else 3000  # open-ended states run to the present
    return [pid for pid, _, lo, hi in PERIODS if lo is not None and a <= hi and b >= lo]


def norm(name: str) -> str:
    return re.sub(r"[^a-z]", "", name.lower())


# ------------------------------------------------------------------ modern land
def modern_land(coastline_path: Path, scope) -> Polygon:
    coast = gpd.read_file(coastline_path).to_crs(CRS)
    merged = linemerge(unary_union(list(coast.geometry)))
    parts = list(getattr(merged, "geoms", [merged]))
    chains = [p for p in parts if not p.is_ring]
    rings = [Polygon(p) for p in parts if p.is_ring]
    x0, y0, x1, y1 = coast.total_bounds
    frame = box(x0 - 10, y0, x1 + 10, y1)
    faces = list(polygonize(unary_union(chains + [frame.boundary])))
    land = []
    for chain in chains:  # OSM coastline convention: land on the left
        (ax, ay), (bx, by) = chain.coords[0], chain.coords[1]
        dx, dy = bx - ax, by - ay
        n = (dx * dx + dy * dy) ** 0.5
        probe = Point((ax + bx) / 2 - dy / n * 2, (ay + by) / 2 + dx / n * 2)
        land += [f for f in faces if f.contains(probe)]
    islands = [r for r in rings if r.exterior.is_ccw]
    lakes = [r for r in rings if not r.exterior.is_ccw]
    shape = unary_union(land + islands)
    if lakes:
        shape = shape.difference(unary_union(lakes))
    return shape.intersection(scope)


# ------------------------------------------------------------------ localities
def localities(places_path: Path, land) -> gpd.GeoDataFrame:
    payload = json.loads(places_path.read_text())
    rows = [{"osm_id": e["id"], "name": e["tags"]["name"], "place": e["tags"]["place"],
             "geometry": Point(e["lon"], e["lat"])}
            for e in payload["elements"] if e["tags"].get("place") in PLACE_TYPES]
    pts = gpd.GeoDataFrame(rows, crs="EPSG:4326").to_crs(CRS)
    pts = pts[pts.within(land)].reset_index(drop=True)
    # merge spellings of one place (e.g. "Lal Baug" / "Lalbaug") lying within 1.5 km
    keep, merged_into = [], {}
    for i, r in pts.iterrows():
        twin = next((k for k in keep if norm(pts.at[k, "name"]) == norm(r["name"])
                     and pts.at[k, "geometry"].distance(r.geometry) < 1500), None)
        if twin is None:
            keep.append(i)
        else:
            merged_into.setdefault(twin, []).append(r["name"])
    pts = pts.loc[keep].copy()
    pts["merged_names"] = [";".join(merged_into.get(i, [])) for i in pts.index]
    pts = pts.reset_index(drop=True)
    # qualify same-name places far apart by their nearest other locality
    pts["locality"] = pts["name"]
    for _, group in pts.groupby(pts["name"].map(norm)):
        if len(group) < 2:
            continue
        for i in group.index:
            others = pts[pts.index.isin(group.index) == False]  # noqa: E712
            nearest = others.distance(pts.at[i, "geometry"]).idxmin()
            pts.at[i, "locality"] = f"{pts.at[i, 'name']} ({pts.at[nearest, 'name']})"
    cells = voronoi_diagram(MultiPoint(list(pts.geometry)), envelope=land.envelope.buffer(5000))
    polys = []
    for p in pts.geometry:
        cell = next(c for c in cells.geoms if c.contains(p))
        polys.append(cell.intersection(land))
    out = pts.drop(columns="geometry").copy()
    out["locality_id"] = [f"loc-{i + 1:03d}" for i in range(len(out))]
    out = gpd.GeoDataFrame(out, geometry=polys, crs=CRS)
    out["area_km2"] = (out.area / 1e6).round(2)
    return out[["locality_id", "locality", "name", "place", "osm_id", "merged_names", "area_km2", "geometry"]]


# ------------------------------------------------------------------ evidence
def feature_geometries(model: Path) -> gpd.GeoDataFrame:
    frames = []
    for layer in ("feature_point_geometry", "feature_line_geometry", "feature_polygon_geometry"):
        g = gpd.read_file(model, layer=layer)[["feature_id", "horizontal_uncertainty_m", "geometry"]]
        frames.append(g.to_crs(CRS))
    return gpd.GeoDataFrame(pd.concat(frames, ignore_index=True), crs=CRS)


def place_features(model: Path, db, locs, claims) -> tuple[dict, dict]:
    """Return {feature_id: set(locality_id)} and {feature_id: placement basis}.

    1. geometry intersects a locality;
    2. geometry just off modern land: nearest locality within the geometry's
       own horizontal uncertainty (250 m when none is recorded);
    3. no geometry: the localities of features linked to it by part_of;
    4. no geometry: the feature's recorded modern_area matched to locality names;
    5. no geometry: the footprint of an evidence layer of the contribution that
       made its claims (for example the geology map).
    """
    geoms = feature_geometries(model)
    lid = locs[["locality_id", "geometry"]]
    places, basis = {}, {}
    hit = gpd.sjoin(geoms, lid, predicate="intersects")
    for fid, group in hit.groupby("feature_id"):
        places[fid] = set(group.locality_id); basis[fid] = "geometry"
    off = geoms[~geoms.feature_id.isin(places)].copy()
    for r in off.itertuples():
        tol = r.horizontal_uncertainty_m if r.horizontal_uncertainty_m and r.horizontal_uncertainty_m > 0 else 250.0
        d = lid.distance(r.geometry)
        if d.min() <= tol:
            places.setdefault(r.feature_id, set()).add(lid.locality_id[d.idxmin()]); basis[r.feature_id] = "nearest_within_uncertainty"
    features = pd.read_sql("select feature_id, modern_area from feature", db)
    relations = pd.read_sql("select subject_feature_id s, object_feature_id o from feature_relation where relationship = 'part_of'", db)
    for fid in features.feature_id:
        if fid in places:
            continue
        linked = set(relations[relations.o == fid].s) | set(relations[relations.s == fid].o)
        found = set().union(*[places.get(x, set()) for x in linked]) if linked else set()
        if found:
            places[fid] = found; basis[fid] = "part_of_relation"
    loc_norm = {lid_: norm(n) for lid_, n in zip(locs.locality_id, locs.name)}
    for r in features.itertuples():
        if r.feature_id in places or not isinstance(r.modern_area, str) or not r.modern_area:
            continue
        found = set()
        for token in [t.strip() for t in r.modern_area.split(",")]:
            t = norm(token)
            found |= {k for k, v in loc_norm.items() if t and (v == t or (v.startswith(t) and len(t) >= 4))}
        if found:
            places[r.feature_id] = found; basis[r.feature_id] = "modern_area_name"
    layers = [row[0] for row in db.execute("select table_name from gpkg_contents where table_name like 'evidence_%'")]
    for contribution in claims.contribution_id.dropna().unique():
        footprint = [l for l in layers if l.startswith(f"evidence_{contribution}_")]
        if not footprint:
            continue
        shape = gpd.GeoSeries(pd.concat([gpd.read_file(model, layer=l).to_crs(CRS).geometry for l in footprint]), crs=CRS).union_all()
        inside = set(lid[lid.intersects(shape)].locality_id)
        for fid in claims[claims.contribution_id == contribution].feature_id.dropna().unique():
            if fid not in places:
                places[fid] = inside; basis[fid] = "contribution_evidence_layer"
    return places, basis


def build(args):
    model = ROOT / args.model
    scope = gpd.read_file(ROOT / args.scope_snapshot, layer="selectable_area").to_crs(CRS).geometry.union_all()
    land = modern_land(ROOT / args.coastline, scope)
    locs = localities(ROOT / args.places, land)

    db = sqlite3.connect(model)
    claims = pd.read_sql("select claim_id, feature_id, source_id, valid_from, valid_to, evidence_class, "
                         "confidence, contribution_id from claim where superseded_at is null", db)
    states = pd.read_sql("select feature_id, valid_from, valid_to, status, evidence_class, contribution_id "
                         "from feature_state where superseded_at is null", db)
    names = dict(db.execute("select feature_id, canonical_name from feature"))

    # undated claims take the span of their feature's states from the same contribution
    span = states.groupby(["feature_id", "contribution_id"]).agg(lo=("valid_from", "min"), hi=("valid_to", "max"),
                                                                 open_end=("valid_to", lambda s: s.isna().any()))
    def claim_periods(r):
        vf = None if pd.isna(r.valid_from) else int(r.valid_from)
        vt = None if pd.isna(r.valid_to) else int(r.valid_to)
        if vf is None and vt is None and (r.feature_id, r.contribution_id) in span.index:
            s = span.loc[(r.feature_id, r.contribution_id)]
            if not pd.isna(s.lo):
                return periods_of(int(s.lo), None if s.open_end else int(s.hi)), "from_feature_states"
        return periods_of(vf, vt), ("claim" if vf is not None or vt is not None else "undated")
    pinfo = claims.apply(claim_periods, axis=1)
    claims["periods"] = [p for p, _ in pinfo]
    claims["date_basis"] = [b for _, b in pinfo]
    claims["theme"] = claims.feature_id.fillna("").map(lambda f: theme_of(f) if f else "unassigned")

    feat_locs, placement = place_features(model, db, locs, claims)
    located = set(feature_geometries(model).feature_id)

    cell_claims = defaultdict(list)
    unlocated = []
    for r in claims.itertuples():
        if not r.feature_id or r.feature_id not in feat_locs:
            reason = "no feature" if not r.feature_id else ("no geometry" if r.feature_id not in located else "outside scope")
            unlocated.append({"claim_id": r.claim_id, "feature_id": r.feature_id, "theme": r.theme,
                              "periods": ";".join(r.periods), "reason": reason})
            continue
        for loc in feat_locs[r.feature_id]:
            for p in r.periods:
                cell_claims[(loc, r.theme, p)].append(r)

    rows = []
    for loc in locs.itertuples():
        for theme, tlabel, _ in THEMES:
            for pid, plabel, _, _ in PERIODS:
                cs = cell_claims.get((loc.locality_id, theme, pid), [])
                strong = {c.source_id for c in cs if c.evidence_class in STRONG}
                classes = {c.evidence_class for c in cs}
                if len(strong) >= 2:
                    level = "corroborated"
                elif strong:
                    level = "single_source"
                elif "plausible" in classes:
                    level = "plausible"
                elif cs:
                    level = "speculative"
                else:
                    level = "none"
                rows.append({"locality_id": loc.locality_id, "locality": loc.locality, "theme": theme,
                             "theme_label": tlabel, "period": pid, "period_label": plabel,
                             "coverage_level": level, "coverage_rank": LEVELS.index(level),
                             "claims": len(cs), "sources": len({c.source_id for c in cs}),
                             "documented_sources": len(strong), "features": len({c.feature_id for c in cs}),
                             "claim_ids": ";".join(sorted(c.claim_id for c in cs))})
    cov = pd.DataFrame(rows)

    # modelled but thinly evidenced: features in a dated snapshot whose cell is below single_source
    weak = []
    args.bridged = {}
    for year in SNAPSHOT_YEARS:
        pid = periods_of(year, year)[0]
        live = states[(states.valid_from.fillna(-10_000) <= year) & (states.valid_to.fillna(3000) >= year)
                      & ~states.status.fillna("").str.startswith("absent")]
        # present between two dated map sightings: bridge states, or bracketed spans already covered by other states
        bridged = set(live[live.status == "present_inferred"].feature_id)
        bridge_file = ROOT / "contributions" / "map-bracketed-presence" / "bridges.csv"
        if bridge_file.exists():
            b = pd.read_csv(bridge_file)
            b = b[b.result.isin(["bridged", "already covered by existing states"]) & (b.bridge_from <= year) & (b.bridge_to >= year)]
            bridged |= set(b.feature_id) & set(live.feature_id)
        args.bridged[year] = len(bridged)
        for fid in sorted(set(live.feature_id) - bridged):
            theme = theme_of(fid)
            if theme == "other":
                continue  # no coverage theme for this ID prefix; never fatal
            for loc in sorted(feat_locs.get(fid, [])):
                c = cov[(cov.locality_id == loc) & (cov.theme == theme) & (cov.period == pid)].iloc[0]
                if c.coverage_rank < LEVELS.index("single_source"):
                    weak.append({"snapshot_year": year, "feature_id": fid, "name": names.get(fid, ""),
                                 "theme": theme, "locality": c.locality, "coverage_level": c.coverage_level})
    weak = pd.DataFrame(weak, columns=["snapshot_year", "feature_id", "name", "theme", "locality", "coverage_level"])

    # ------------------------------------------------------------ outputs
    out = ROOT / args.output
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists():
        out.unlink()
    locs.to_file(out, layer="localities", driver="GPKG", engine="pyogrio")
    gcov = gpd.GeoDataFrame(cov.merge(locs[["locality_id", "geometry"]], on="locality_id"), crs=CRS)
    gcov.to_file(out, layer="research_coverage", driver="GPKG", engine="pyogrio")
    gpd.GeoDataFrame({"name": ["modern land within the selectable area"]}, geometry=[land], crs=CRS).to_file(
        out, layer="modern_land", driver="GPKG", engine="pyogrio")
    unl = pd.DataFrame(unlocated, columns=["claim_id", "feature_id", "theme", "periods", "reason"])
    gpd.GeoDataFrame(unl, geometry=[None] * len(unl), crs=CRS).to_file(out, layer="unlocated_claims", driver="GPKG", engine="pyogrio")
    gpd.GeoDataFrame(weak, geometry=[None] * len(weak), crs=CRS).to_file(out, layer="snapshot_weak_evidence", driver="GPKG", engine="pyogrio")
    pl = pd.DataFrame([{"feature_id": f, "placement_basis": b, "localities": len(feat_locs[f])} for f, b in sorted(placement.items())])
    gpd.GeoDataFrame(pl, geometry=[None] * len(pl), crs=CRS).to_file(out, layer="feature_placement", driver="GPKG", engine="pyogrio")

    docs = ROOT / args.docs
    docs.mkdir(parents=True, exist_ok=True)
    render(gcov, land, locs, docs / "research_coverage_grid.png", args)
    render(gcov, land, locs, docs / "research_coverage_grid_bombay_island.png", args, zoom=True)
    report(cov, locs, unl, weak, claims, docs / "README.md", args, pl)
    summary = {"localities": len(locs), "land_km2": round(land.area / 1e6, 1), "cells": len(cov),
               "claims": len(claims), "claims_located": int(len(claims) - unl.claim_id.nunique()),
               "unlocated_claims": int(unl.claim_id.nunique()), "snapshot_weak_rows": len(weak),
               "levels": cov.coverage_level.value_counts().to_dict()}
    print(json.dumps(summary, indent=2))


def render(gcov, land, locs, path, args, zoom=False):
    nt, nper = len(THEMES), len(PERIODS)
    if zoom:  # the extent of the georeferenced 1812-16 survey of the Island of Bombay
        import rasterio
        with rasterio.open(ROOT / args.island_map) as r:
            bx0, by0, bx1, by1 = gpd.GeoSeries([box(*r.bounds)], crs=r.crs).to_crs(CRS).total_bounds
    fig, axes = plt.subplots(nt, nper, figsize=(nper * (1.9 if zoom else 1.6), nt * 3.0))
    for i, (theme, tlabel, _) in enumerate(THEMES):
        for j, (pid, plabel, _, _) in enumerate(PERIODS):
            ax = axes[i][j]
            sub = gcov[(gcov.theme == theme) & (gcov.period == pid)]
            sub.plot(ax=ax, color=sub.coverage_level.map(LEVEL_COLOUR), edgecolor="#ffffff", linewidth=0.2)
            gpd.GeoSeries([land], crs=CRS).boundary.plot(ax=ax, color="#888888", linewidth=0.3)
            if zoom:
                ax.set_xlim(bx0, bx1); ax.set_ylim(by0, by1)
            ax.set_xticks([]); ax.set_yticks([])
            for s in ax.spines.values():
                s.set_visible(False)
            if i == 0:
                ax.set_title(plabel, fontsize=9)
            if j == 0:
                ax.set_ylabel(tlabel, fontsize=9)
    handles = [Patch(color=LEVEL_COLOUR[k], label=LEVEL_LABEL[k]) for k in LEVELS]
    fig.legend(handles=handles, loc="lower center", ncol=5, fontsize=8, frameon=False)
    title = "Research coverage by theme and period" + (": Bombay island" if zoom else "")
    fig.suptitle(f"{title}\nModern localities (OpenStreetMap); evidence from the canonical model", fontsize=11)
    fig.tight_layout(rect=(0, 0.03, 1, 0.97))
    fig.savefig(path, dpi=110)
    plt.close(fig)


def report(cov, locs, unl, weak, claims, path, args, placement):
    nloc = len(locs)
    lines = ["# Research coverage by theme and period", "",
             "Generated by `scripts/build_research_coverage.py` from the canonical model. Do not edit by hand.",
             "This is research metadata: it shows where evidence is thin, and is never evidence itself.", "",
             "![Coverage grid](research_coverage_grid.png)", "",
             "![Coverage grid, Bombay island](research_coverage_grid_bombay_island.png)", "",
             "The Bombay island grid is framed on the extent of the georeferenced 1812-16 survey.", "",
             "## How it is computed", "",
             f"- **Localities:** {nloc} modern localities: Voronoi cells around OpenStreetMap `place=suburb|quarter|village|town` points "
             f"(frozen `{args.places}`), clipped to modern land derived from the frozen OSM coastline and the project's selectable area. "
             "Same-name places far apart are qualified by their nearest other locality.",
             "- **Placing a claim:** a claim counts in every locality its feature is placed in, and in every period its dates overlap. "
             "A feature is placed by its geometry; a point just off modern land goes to the nearest locality within its own position uncertainty; "
             "a feature without geometry is placed through its part-of links, then its recorded modern area, then the evidence map layer of its contribution. "
             "Placement counts: " + ", ".join(f"{k} {v}" for k, v in placement.placement_basis.value_counts().items()) + ". "
             "A claim without dates takes the span of its feature's states from the same contribution; otherwise it is undated.",
             "- **Scoring a cell:** " + "; ".join(f"`{k}` = {LEVEL_LABEL[k]}" for k in LEVELS) +
             ". 'Documented' includes strongly inferred. Sources are counted by source record, which is not the same as independence.",
             "- **Caveats:** a region-wide feature (such as the soil map) touches every locality, so broad themes look better covered than local detail. "
             "Voronoi cells only approximate locality extents: a place can land in a neighbouring cell (for example the gazetteer's Wadala point falls in Matunga East). "
             "Long lines, such as railways and schematic roads, count in every locality they cross.", "",
             "## Localities with any claim, by theme and period", "",
             "Each cell: localities with documented evidence (corroborated) / localities with any claim, out of " + str(nloc) + ".", ""]
    header = "| Theme | " + " | ".join(p[1] for p in PERIODS) + " |"
    lines += [header, "|" + "---|" * (len(PERIODS) + 1)]
    for theme, tlabel, _ in THEMES:
        cells = []
        for pid, *_ in PERIODS:
            s = cov[(cov.theme == theme) & (cov.period == pid)]
            doc = (s.coverage_rank >= 3).sum(); cor = (s.coverage_rank == 4).sum(); anyc = (s.claims > 0).sum()
            cells.append(f"{doc} ({cor}) / {anyc}")
        lines.append(f"| {tlabel} | " + " | ".join(cells) + " |")
    lines += ["", "## Best-covered localities", "",
              "Localities ranked by the number of theme-period cells with documented evidence.", "",
              "| Locality | Documented cells | Corroborated cells | Claims |", "|---|---|---|---|"]
    rank = cov.groupby("locality").agg(doc=("coverage_rank", lambda s: (s >= 3).sum()),
                                       cor=("coverage_rank", lambda s: (s == 4).sum()), claims=("claims", "sum"))
    for name, r in rank.sort_values(["doc", "cor", "claims"], ascending=False).head(15).iterrows():
        lines.append(f"| {name} | {r.doc} | {r.cor} | {r.claims} |")
    local = cov[cov.theme != "geology_terrain"].groupby("locality").claims.sum()
    empty = local[local == 0].index.tolist()
    lines += ["", f"## Localities with no claims outside geology ({len(empty)} of {nloc})", "",
              "The geology and soil maps cover every locality, so they are left out here.", "",
              ", ".join(sorted(empty)) or "None.", ""]
    lines += ["## Modelled but thinly evidenced", "",
              "Features present in a dated snapshot whose locality-theme-period cell has no documented evidence. "
              "These are the places a view would draw from reconstruction alone. "
              "Features bracketed by two dated map sightings (map-bracketed-presence/bridges.csv) are not listed: "
              + ", ".join(f"{n} in {y}" for y, n in sorted(getattr(args, "bridged", {}).items())) + ".", ""]
    if weak.empty:
        lines.append("None.")
    else:
        lines += ["| Snapshot | Theme | Locality | Feature | Cell |", "|---|---|---|---|---|"]
        for r in weak.sort_values(["snapshot_year", "theme", "locality"]).itertuples():
            lines.append(f"| {r.snapshot_year} | {r.theme} | {r.locality} | {r.name or r.feature_id} | {r.coverage_level} |")
    lines += ["", "## Claims not placed on the map", ""]
    if unl.empty:
        lines.append("None.")
    else:
        lines += ["Unplaced features: " + ", ".join(f"`{f}`" for f in sorted(unl.feature_id.dropna().unique())), ""]
        counts = unl.groupby(["reason", "theme"]).claim_id.nunique().reset_index()
        lines += ["| Reason | Theme | Claims |", "|---|---|---|"]
        lines += [f"| {r.reason} | {r.theme} | {r.claim_id} |" for r in counts.itertuples()]
    basis = claims.date_basis.value_counts().to_dict()
    lines += ["", "## Dating basis of claims", "",
              f"Own dates: {basis.get('claim', 0)}; from feature states: {basis.get('from_feature_states', 0)}; undated: {basis.get('undated', 0)}.", "",
              "## Inputs", "",
              f"- Canonical model: `{args.model}`",
              f"- Localities: `{args.places}` (SHA-256 `{hashlib.sha256((ROOT / args.places).read_bytes()).hexdigest()}`), "
              "OpenStreetMap contributors, ODbL, via VK Maps Overpass, accessed 2026-12-09",
              f"- Coastline: `{args.coastline}`",
              f"- Scope: `selectable_area` in `{args.scope_snapshot}`", ""]
    path.write_text("\n".join(lines))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--model", default="data/build/historical_model.gpkg")
    p.add_argument("--places", default="data/raw/modern/osm_localities_2026-12-09.json")
    p.add_argument("--coastline", default="data/derived/modern_osm_coastline.gpkg")
    p.add_argument("--scope-snapshot", default="data/build/snapshots/bombay_1640.gpkg")
    p.add_argument("--output", default="data/build/research_coverage.gpkg")
    p.add_argument("--docs", default="docs/research_coverage")
    p.add_argument("--island-map", default="data/derived/bombay_1812-16_georef.tif",
                   help="georeferenced map whose extent frames the Bombay island grid")
    build(p.parse_args())


if __name__ == "__main__":
    main()
