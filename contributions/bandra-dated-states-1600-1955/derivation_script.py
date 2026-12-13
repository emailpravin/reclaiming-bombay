"""Generate the Bandra 1600-1955 draft packages (geolocation, reclamation, settlement envelopes and density,
period states, visual register, dated states). Run from the repository root with the QGIS Python.
Digitising: pixel positions read by eye from crops of the georeferenced 1932 guide map
(data/derived/bombay_guide_1933_princeton_georef.tif) and converted pixel -> UTM 43N -> WGS84 through
the crop window's own transform."""
import csv, json, os
import geopandas as gpd, rasterio
from rasterio.warp import transform_bounds
from rasterio.windows import from_bounds
from pyproj import Transformer
from shapely.geometry import Point, Polygon, LineString, mapping, box
from shapely.ops import unary_union

C = "contributions"
TODAY = "2026-12-13"
CONTRIB = [{"name": "project creator", "role": "project owner and historical reviewer"},
           {"name": "Claude (Anthropic)", "role": "AI-assisted GIS digitising, research and modelling; requires owner review"}]
LIC = {"status": "Original structured interpretation released under CC BY 4.0", "uri": "https://creativecommons.org/licenses/by/4.0/", "redistribution_allowed": True}
BBOX = [72.81, 19.035, 72.852, 19.082]
SRC_HDR = "source_id,source_type,author_or_creator,title,publication_date,archive_or_publisher,locator,citation,licence_status,redistribution_allowed,limitations".split(",")
CL_HDR = "claim_id,source_id,feature_id,property_name,claimed_value,source_locator,valid_from,valid_to,temporal_precision,evidence_class,confidence,interpretation_notes".split(",")
ID_HDR = "feature_id,modern_name,area,historical_area,part_of,point_records,notes".split(",")
ST_HDR = "state_id,feature_id,valid_from,valid_to,description,status,attributes_json,evidence_class,confidence,model_priority,model_version".split(",")
MD_HDR = "decision_id,feature_id,decision_type,decision_text,valid_from,valid_to,confidence,rationale,model_version,supporting_claim_ids".split(",")
to_wgs = Transformer.from_crs("EPSG:32643", "EPSG:4326", always_xy=True)

src = rasterio.open("data/derived/bombay_guide_1933_princeton_georef.tif")
def window_tr(lon0, lat0, lon1, lat1):
    b = transform_bounds("EPSG:4326", src.crs, lon0, lat0, lon1, lat1)
    return src.window_transform(from_bounds(*b, src.transform))
TR = {"S": window_tr(72.818, 19.040, 72.845, 19.062), "N": window_tr(72.815, 19.058, 72.845, 19.080)}
def px(crop, x, y):
    X, Y = TR[crop] * (x, y)
    lon, lat = to_wgs.transform(X, Y)
    return (round(lon, 6), round(lat, 6))
def poly(crop, pts): return Polygon([px(crop, *p) for p in pts])
def line(crop, pts): return LineString([px(crop, *p) for p in pts])

def write(pid, title, desc, period, sources, claims, idents=None, feats=None, states=None, decisions=None, extra=None, readme="", limitations=""):
    os.makedirs(f"{C}/{pid}", exist_ok=True)
    files = []
    def wcsv(name, hdr, rows, role):
        with open(f"{C}/{pid}/{name}", "w", newline="") as f:
            w = csv.writer(f); w.writerow(hdr); w.writerows(rows)
        files.append({"path": name, "role": role, "format": "text/csv"})
    wcsv("sources.csv", SRC_HDR, sources, "sources")
    wcsv("claims.csv", CL_HDR, claims, "claims")
    if idents: wcsv("feature_identities.csv", ID_HDR, idents, "other")
    if states: wcsv("states.csv", ST_HDR, states, "other")
    if decisions: wcsv("model_decisions.csv", MD_HDR, decisions, "other")
    for name, (hdr, rows) in (extra or {}).items(): wcsv(name, hdr, rows, "other")
    if feats:
        json.dump({"type": "FeatureCollection", "features": feats}, open(f"{C}/{pid}/features.geojson", "w"), indent=1)
        files.append({"path": "features.geojson", "role": "features", "format": "application/geo+json", "crs": "EPSG:4326"})
    open(f"{C}/{pid}/README.md", "w").write(readme)
    files.append({"path": "README.md", "role": "document", "format": "text/markdown"})
    m = {"schema_version": "1.0", "contribution_id": pid, "title": title, "description": desc, "status": "draft",
         "contributors": CONTRIB, "created_at": TODAY, "updated_at": TODAY,
         "represented_period": {"valid_from": period[0], "valid_to": period[1], "label": f"{period[0]}-{period[1]}", "precision": "range"},
         "geographic_scope": {"description": "Bandra, Khar and the Bandra side of Mahim Creek", "bbox_wgs84": BBOX},
         "licence": LIC, "files": files, "limitations": limitations,
         "review_notes": "Draft for owner review. No generated image was used as evidence."}
    json.dump(m, open(f"{C}/{pid}/manifest.json", "w"), indent=2); open(f"{C}/{pid}/manifest.json", "a").write("\n")

def feat(geom, fid, ftype, name, sid, cid, role, vf, vt, unc, basis, conf, kind, use="candidate only; not drawn until reviewed"):
    return {"type": "Feature", "geometry": mapping(geom),
            "properties": {"feature_id": fid, "feature_type": ftype, "canonical_name": name, "source_id": sid, "claim_id": cid,
                           "geometry_role": role, "valid_from": vf, "valid_to": vt, "horizontal_uncertainty_m": unc,
                           "uncertainty_basis": basis, "confidence": conf, "geometry_kind": kind,
                           "preferred_for_model": False, "model_use": use}}

MAP32 = ["GEO-S001", "historical_map", "Survey of India (Development Department)", "Bombay guide map including part of Salsette (1923 base, additions to 1932), Princeton scan j9602243j", "1932",
         "Princeton University Library; project georeference", "data/derived/bombay_guide_1933_princeton_georef.tif (local; not redistributed)",
         "Bombay Guide Map (1933), as registered in historical-map-spine (HMAP-S003) and dated-map-reading-1933.", "In copyright: pixels not redistributed", "false",
         "CROSS-REFERENCE, not a new source: registered as HMAP-S003 / BV-S003. Read by eye from crops; georeference about 44 m RMS; digitising adds about 20-40 m."]
OSM = ["GEO-S002", "modern_topographic_source", "OpenStreetMap contributors", "Overpass extract of Bandra places of worship, schools, hospitals, markets, stations, water and cemeteries", "2026-12-13",
       "OpenStreetMap Foundation", "data/raw/modern/osm_bandra_institutions_2026-12-13.json (frozen, git-ignored)", "(c) OpenStreetMap contributors, ODbL; queried 2026-12-13.", "ODbL", "true",
       "Modern sites only; a modern site is not proof of the historical site."]

# ===================== 1. landmark geolocation =====================
G = "bandra-landmark-geolocation-1860-1955"
cl, fe, ids = [], [], []
def C1(sid, fid, prop, val, loc, vf, vt, prec, ev, conf, note):
    cid = f"GEO-C{len(cl)+1:03d}"; cl.append([cid, sid, fid, prop, val, loc, vf, vt, prec, ev, conf, note]); return cid
M32 = "Bombay guide map 1932 (HMAP-S003), Bandra sheet area, read 2026-12-13"
mp = [  # 1932 map attestations with positions (crop, x, y)
 ("landmark:st-josephs-convent-bandra", "St Joseph's Convent", "S", 835, 400, 'labelled "ST JOSEPH\'S CONVENT" with a large cross-shaped building north of Hill Road', "landmark", "documented"),
 ("landmark:st-andrews-church-bandra", "St Andrew's Church", "S", 455, 468, 'labelled "ST ANDREW\'S CHURCH" with a church building at the shore end of Hill Road', "landmark", "documented"),
 ("landmark:bandra-slaughter-houses", "Bombay Municipal slaughter-houses, Bandra", "S", 1410, 630, 'buildings labelled "Slaughter Yard" south-west of Bandra station', "landmark", "documented"),
 ("landmark:bandra-railway-station-building", "Bandra railway station", "S", 1480, 495, 'station labelled "BANDRA RS" on the railway', "landmark", "documented"),
 ("water:naupada-reservoir-bandra-candidate", "Tank between Bandra village and the station", "S", 1295, 340, "a tank drawn between the town and the railway, south-west of Naupada", "water", "documented"),
 ("landmark:bandra-hospital-1932", "Hospital, Bandra (1932 map; identity unresolved)", "S", 1045, 315, 'a building labelled "HOSPITAL" north of Hill Road', "landmark", "documented"),
 ("landmark:parsi-orphanage-chuim", "Parsi Orphanage, Chuim", "N", 710, 680, 'a large building labelled "PARSI ORPHANAGE" on the slope south of Chuim', "landmark", "documented"),
 ("landmark:khar-dargah-1932", "Dargah east of the railway, Khar (1932 map; unnamed)", "N", 1830, 480, 'a walled site labelled "DARGAH" east of the railway at Khar', "landmark", "documented"),
 ("landmark:khar-market", "Khar Market", "N", 1500, 655, 'label "KHAR MARKET" in the planned street grid west of the railway', "landmark", "documented"),
]
for fid, name, crop, x, y, obs, ft, ev in mp:
    cid = C1("GEO-S001", fid, "map_attestation_1932", f"{name}: {obs} on the 1932 guide map.", M32, 1932, 1932, "year", ev, "medium",
             "New 1932 map reading (these labels were listed as skipped in dated-map-reading-1933). Position digitised from the georeferenced scan.")
    fe.append(feat(Point(px(crop, x, y)), fid, ft, name, "GEO-S001", cid, "map_derived_1932_symbol", 1932, 1932, 60,
                   "map georeference about 44 m RMS plus about 30 m digitising", "medium", "map-derived"))
C1("GEO-S001", "water:naupada-reservoir-bandra-candidate", "identity_support", "The 1932 tank lies between Bandra town and the station, where the 1882 Gazetteer places the Naupada reservoir, and at the position of today's Bandra Talao.",
   M32, 1882, 1932, "range", "strongly_inferred", "medium", "Supports (does not prove) that the 1882 reservoir, the 1932 tank and Bandra Talao are one feature. Not merged.")
C1("GEO-S001", "landmark:bandra-slaughter-houses", "site_continuity", "The 1932 Slaughter Yard stands about 100 m from the Santa Ana site point, matching the 1882 Gazetteer's location.",
   M32, 1867, 1932, "range", "strongly_inferred", "medium", "Supports continuity of the 1867 slaughter-houses to 1932.")
C1("GEO-S001", "landmark:bandra-hospital-1932", "identity_question", "The hospital on the 1932 map is not named; Holy Family Hospital dates from 1942, so this is a different, earlier hospital.",
   M32, 1932, 1932, "year", "strongly_inferred", "low", "unresolved_identity; candidates not established.")
# OSM modern sites
osm = json.load(open("data/raw/modern/osm_bandra_institutions_2026-12-13.json"))["elements"]
def osm_pt(oid):
    for e in osm:
        if e["id"] == oid:
            c = e.get("center", e); return Point(round(c["lon"], 6), round(c["lat"], 6)), e["type"], e.get("tags", {}).get("name", "")
modern = [
 ("landmark:st-peters-church-bandra", 511064344, "St Peter's Church", "BIH-C007 says the 1938 church was built on the site of the old (1853) church."),
 ("landmark:st-stanislaus-orphanage-bandra", 152632013, "St Stanislaus High School", "BIH-C015/C016: the orphanage occupied St Peter's original building from 1863; today's school is beside St Peter's."),
 ("landmark:st-josephs-convent-bandra", 237025763, "St Joseph's Convent (Girls School)", "Matches the 1932 map position within about 40 m."),
 ("landmark:st-annes-church-pali-hill", 255369904, "St. Anne Church", "Site continuity since 1858 is stated by the blog (lead) only."),
 ("landmark:st-stephens-church-bandra", 543960011, "St. Stephen's Church", "On the hill near Mount Mary, as described (lead)."),
 ("landmark:holy-family-hospital-bandra", 31213763, "Holy Family Hospital", "Site continuity since 1942 not stated."),
 ("landmark:bandra-jama-masjid", 202918262, "Jama Masjid", "Modern mosque near the Bandra end of the causeway; age unknown."),
 ("landmark:naupada-masjid-and-kabrastan", 356258979, "Navpada Jama Masjid", "Modern Naupada mosque; the kabrastan is a separate OSM way (Navpada Kokni Kabrastan)."),
 ("landmark:bandra-markets", 8438952889, "Bandra Market", "Relation to the 1874 market behind the shore road not established."),
 ("landmark:mount-carmel-church-bandra", 346592564, "Mount Carmels Church", "Within about 60 m of the 1932 map symbol; the 1975-81 church replaced the 1894 church, probably on the same site."),
 ("water:naupada-reservoir-bandra-candidate", 107295488, "Bandra Talao", "Within about 50 m of the 1932 tank."),
 ("landmark:bandra-railway-station-building", 2630075000, "Bandra station", "Within about 20 m of the 1932 'BANDRA RS'."),
]
for fid, oid, nm, note in modern:
    g, typ, oname = osm_pt(oid)
    cid = C1("GEO-S002", fid, "modern_site", f"OpenStreetMap places '{oname}' ({typ} {oid}) at this position.", f"OSM {typ}/{oid}", 2026, 2026, "year", "documented", "high",
             "Modern site only. " + note)
    fe.append(feat(g, fid, "landmark", nm, "GEO-S002", cid, "modern_site_point", 2026, 2026, 30, "OSM centroid of a modern building or compound", "high", "modern-site"))
# Unlocated
unloc = ["landmark:readymoney-dispensary-bandra (no position in 1882; not on the 1932 map)",
         "landmark:mala-chapel-bandra (Mala only; possibly St Anne's)", "landmark:our-lady-of-calvary-chapel-pali-hill (ruin; not on OSM or the 1932 map)",
         "landmark:st-roque-shrine-malla (Malla only)", "landmark:st-andrews-high-school-bandra (no OSM school found; modern address St Dominic Road)"]
ids = [
 ["landmark:bandra-hospital-1932", "Hospital north of Hill Road, Bandra (1932 map)", "Bandra West", "Bandra", "", "", "New. Unnamed on the 1932 map; earlier than Holy Family (1942). Identity unresolved."],
 ["landmark:parsi-orphanage-chuim", "Parsi Orphanage, Chuim", "Khar West", "Chuim", "settlement:chuim", "", "New. From the 1932 map only; founding date unknown."],
 ["landmark:khar-dargah-1932", "Dargah east of the railway, Khar (1932 map)", "Khar East", "Khar", "", "", "New. Unnamed on the 1932 map; identity with a modern dargah not established."],
 ["landmark:khar-market", "Khar Market", "Khar West", "Khar", "settlement:khar", "", "New. On the 1932 map; the municipality spent on 'new markets ... at Khar' in 1880-81 (BTM-C013) - continuity unproven."],
]
write(G, "Bandra landmark geolocation, 1860-1955 (gap research)",
      "1932 map positions and modern-site positions for Bandra landmarks and institutions; new 1932 map features (hospital, Parsi orphanage, dargah, Khar market).",
      (1860, 1955), [MAP32, OSM], cl, ids, fe, readme=f"""# Bandra landmark geolocation, 1860-1955 (draft)

Positions for the institutions researched in `bandra-landmark-gaps-1860-1955`, `bandra-institution-histories-1840-1955`
and `bandra-st-andrews-school-1780-1955`. Every geometry has `preferred_for_model: false`.

## Two kinds of position
- **map-derived (1932):** read from the georeferenced 1932 guide map (cross-reference HMAP-S003); about 60 m.
- **modern-site:** OpenStreetMap, frozen 2026-12-13 (`data/raw/modern/osm_bandra_institutions_2026-12-13.json`);
  valid only for 2026. Each claim says what links the modern site to the historical one, if anything.

Where both exist (St Joseph's, St Andrew's, the station, the tank, Mount Carmel, the slaughter yard/Santa Ana site),
they agree within about 20-60 m.

## New 1932 map features
Unnamed hospital north of Hill Road (pre-1942), Parsi Orphanage at Chuim, a dargah east of the railway at Khar, Khar
Market in a planned street grid.

## Still unlocated
""" + "\n".join(f"- {u}" for u in unloc) + "\n",
      limitations="1932 positions read by eye; modern positions are not historical positions.")

# ===================== 2. reclamation =====================
R = "bandra-reclamation-growth-1840-1955"
cl, fe = [], []
def C2(sid, fid, prop, val, loc, vf, vt, prec, ev, conf, note):
    cid = f"REC-C{len(cl)+1:03d}"; cl.append([cid, sid, fid, prop, val, loc, vf, vt, prec, ev, conf, note]); return cid
land = gpd.read_file("/private/tmp/claude-501/s/221002239944/scratchpad/bandra_land.gpkg").set_index("year")
pairs = [(1640, 1850, "1640 base reconstruction", "1850 causeway-era snapshot (includes modelled overrides MCE-D010 etc.)"),
         (1850, 1879, "1850 snapshot", "1879 chart coastline (DSL79)"),
         (1879, 1932, "1879 chart coastline", "1932 guide-map coastline (DSL)"),
         (1932, 1954, "1932 guide-map coastline", "1954 AMS inset coastline (DSL)")]
n = 0
for a, b, sa, sb in pairs:
    gain = land.loc[b].geometry.difference(land.loc[a].geometry)
    loss = land.loc[a].geometry.difference(land.loc[b].geometry)
    fid = f"surface-change:bandra-land-gain-{a}-{b}"
    cid = C2("REC-S001", fid, "map_derived_land_gain", f"Within the Bandra study box, {gain.area/1e6:.2f} km2 is dry land in the {b} snapshot but not in {a}; {loss.area/1e6:.2f} km2 is the reverse.",
             f"data/build/snapshots/bombay_{a}.gpkg and bombay_{b}.gpkg, layer surface_1640, built {TODAY}", a + 1, b, "range", "strongly_inferred", "low",
             f"Map-derived difference between {sa} and {sb}. It mixes real change (fill, embankment, accretion) with differences of method and of how each map draws marsh and mangrove; it is not by itself evidence of reclamation. The change happened at an unknown time inside the interval.")
    for g in getattr(gain, "geoms", [gain]):
        if g.area < 3000: continue
        n += 1
        gw = gpd.GeoSeries([g.simplify(15).buffer(0)], crs="EPSG:32643").to_crs("EPSG:4326").iloc[0]
        from shapely.validation import make_valid
        gw = make_valid(gw)
        if gw.geom_type == "GeometryCollection":
            gw = unary_union([x for x in gw.geoms if x.geom_type in ("Polygon", "MultiPolygon")])
        fe.append(feat(gw, fid, "surface_change", f"Land gain {a}-{b}", "REC-S001", cid, "map_derived_change_envelope", a + 1, b, 100,
                       "difference of two dated coastlines, each 60-110 m; timing unknown inside the interval", "low", "map-derived", "change envelope; not drawn"))
ids2 = [[f"surface-change:bandra-land-gain-{a}-{b}", f"Bandra land gained between {a} and {b} (map-derived)", "Bandra", "", "", "", "Envelope of the difference between two dated coastlines; not a single intervention."] for a, b, *_ in pairs]
# 1932 conditions (map reading)
cond = [
 ("landcover:bandra-south-tidal-flat-1932", "Tidal flat and marsh south of Bandra town (1932)", "S", [(760, 690), (1340, 690), (1340, 1000), (1140, 1000), (760, 900)],
  "Between Mount Carmel church and the causeway, south of the built-up town, the map shows open tidal flat with marsh symbols and mangrove; not reclaimed in 1932."),
 ("landcover:bandra-east-marsh-1932", "Marsh east of the railway near Bandra station (1932)", "S", [(1560, 0), (1795, 0), (1795, 660), (1600, 660)],
  "East of the railway at Bandra station the map shows marsh with water symbols; the station lowlands are not filled in 1932."),
]
for fid, name, crop, pts, val in cond:
    cid = C2("REC-S002", fid, "condition_1932", val, M32, 1932, 1932, "year", "documented", "medium", "Before any later filling; no completion date for later reclamation was found.")
    fe.append(feat(poly(crop, pts), fid, "landcover", name, "REC-S002", cid, "map_derived_1932_area", 1932, 1932, 80, "outline digitised from the 1932 map; edges generalised", "medium", "map-derived"))
    ids2.append([fid, name, "Bandra", "", "", "", "New. 1932 condition area."])
C2("REC-S002", "landmark:mount-carmel-church-bandra", "creek_edge_1932", "In 1932 Mount Carmel church stands at the edge of the tidal ground of Mahim Bay.", M32, 1932, 1932, "year", "documented", "medium",
   "corroboration of BIH-C034 (Wikipedia, lead: first church on the creek bank, later reclaimed); the reclamation date is still unknown.")
C2("REC-S002", "route:mahim-causeway", "setting_1932", "In 1932 the causeway crosses open tidal ground and mangrove between Bandra and Mahim, with the railway on its own embankment to the east.", M32, 1932, 1932, "year", "documented", "medium", "Map reading.")
C2("REC-S002", "settlement:bandra", "west_shore_1932", "In 1932 no road runs along the western shore north of Chimbai; the shore from Chimbai to Danda is drawn as rocks and scrub.", M32, 1932, 1932, "year", "documented", "medium",
   "Evidence that Carter Road and a western sea-front road did not yet exist in 1932.")
C2("REC-S002", "settlement:bandra", "bandstand_shore_1932", "In 1932 the shore between St Andrew's and Land's End is drawn as rocky foreshore and scrub, with no promenade.", M32, 1932, 1932, "year", "documented", "medium",
   "Evidence that a Bandstand promenade is not shown in 1932.")
gaps = [
 ("Railway embankment across Mahim Creek", "MCE-C004 gives 1852; the BB&CI is shown on the 1879 chart and Bandra station traffic is recorded from 1873. Written construction date for the Bandra section not found."),
 ("Station-area lowland filling", "Marsh in 1932 (this package); filling after 1932 undated."),
 ("Bandra (Mahim Bay) reclamation south of the town", "Tidal flat in 1932; reclaimed later (Mount Carmel's Wikipedia page); no date found."),
 ("Bandstand promenade", "Not shown in 1932; no construction date found."),
 ("Carter Road and the Khar-Danda sea front", "Not shown in 1932; no construction date found."),
 ("Tank filling", "No record of a Bandra tank being filled before 1955 found."),
 ("Marsh drainage and road embankments", "No written record found."),
]
write(R, "Bandra reclamation and changing land/water, 1840-1955 (gap research)",
      "Map-derived land-change envelopes between dated snapshots, 1932 conditions read from the guide map, and explicit gaps for undated interventions.",
      (1840, 1955), [["REC-S001", "model_derivation", "This project", "Dated snapshots bombay_1640/1850/1879/1932/1954 (canonical build of 2026-12-13)", TODAY,
                      "this repository", "data/build/snapshots/", "Reclaiming Bombay canonical build, 2026-12-13.", "project data", "true",
                      "Derived from reviewed shoreline packages (dated-shorelines-1816/1879, dated-shorelines) and causeway-era overrides; differences include method effects."],
                     ["REC-S002"] + MAP32[1:]], cl, ids2, fe,
      extra={"research_gaps.csv": (["intervention", "status"], gaps)},
      readme="""# Bandra reclamation and changing land/water, 1840-1955 (draft)

## What it contains
- **Land-change envelopes** between the dated snapshots (1640→1850, 1850→1879, 1879→1932, 1932→1954) inside a Bandra
  box. Each envelope says only that land appears somewhere inside the interval. Apparent *losses* (1850→1879,
  1932→1954) come from the 1850 modelled core and the coarse 1954 inset, not from the sea.
- **1932 conditions** read from the guide map: the tidal flat south of the town, the marsh east of the station,
  Mount Carmel at the water's edge, the causeway over open tidal ground, no Carter Road, no Bandstand promenade.
- **research_gaps.csv:** every named intervention with no written date.

## Rule for renderers
Do not show any land in an envelope before the envelope's start year; inside the interval its timing is unknown.
""", limitations="No written reclamation date for Bandra was found; all change before 1955 is bounded only by map dates.")

# ===================== 3. settlement envelopes and density =====================
S = "bandra-settlement-envelopes-1600-1955"
cl, fe, ids3, dec = [], [], [], []
def C3(sid, fid, prop, val, loc, vf, vt, prec, ev, conf, note):
    cid = f"SEN-C{len(cl)+1:03d}"; cl.append([cid, sid, fid, prop, val, loc, vf, vt, prec, ev, conf, note]); return cid
built32 = [
 ("settlement:bandra", "Bandra town (built-up belt)", "S", [(440, 520), (600, 505), (1000, 440), (1240, 420), (1340, 470), (1340, 690), (1240, 640), (1000, 560), (760, 600), (700, 690), (600, 560), (440, 600)]),
 ("settlement:waroda-bandra", "Waroda", "S", [(420, 510), (600, 510), (600, 640), (420, 640)]),
 ("settlement:chimbai", "Chimbai", "S", [(370, 270), (480, 270), (490, 450), (430, 450)]),
 ("settlement:naupada-bandra", "Naupada", "S", [(1440, 190), (1540, 190), (1540, 340), (1440, 340)]),
 ("settlement:danda", "Danda", "N", [(500, 100), (860, 250), (860, 330), (500, 330)]),
 ("settlement:chuim", "Chuim", "N", [(670, 380), (760, 380), (760, 480), (670, 480)]),
 ("settlement:sherly-rajan", "Ranjan (Rajan)", "N", [(560, 800), (620, 800), (620, 900), (560, 900)]),
 ("settlement:sherly-rajan", "Sherli (Sherly)", "N", [(580, 930), (650, 930), (650, 1010), (580, 1010)]),
 ("settlement:mala", "Mala", "N", [(630, 1080), (720, 1080), (720, 1190), (630, 1190)]),
 ("settlement:pali", "Pali", "N", [(960, 1030), (1050, 1030), (1050, 1190), (960, 1190)]),
 ("settlement:kantwadi-bandra", "Kantwadi", "N", [(580, 1270), (650, 1270), (650, 1340), (580, 1340)]),
 ("settlement:khar", "Khar village", "N", [(1390, 900), (1500, 900), (1500, 1050), (1390, 1050)]),
]
zones32 = [
 ("settlement-zone:khar-planned-grid-1932", "Khar planned street grid", "N", [(1030, 380), (1660, 380), (1660, 780), (1030, 780)], "planned rectangular street grid with Khar Market, sparsely built"),
 ("settlement-zone:pali-hill-villas-1932", "Pali Hill villas", "N", [(800, 750), (1000, 750), (1000, 1100), (800, 1100)], "scattered villas along the winding Pali Hill road"),
 ("settlement-zone:bandra-hill-villas-1932", "Bandra Hill (Mount Mary hill) houses", "S", [(130, 650), (650, 650), (650, 1200), (130, 1200)], "scattered houses and gardens on the hill around Mount Mary"),
 ("settlement-zone:hill-road-corridor-1932", "Hill Road corridor", "S", [(450, 400), (1300, 380), (1300, 500), (450, 500)], "houses, compounds and institutions on both sides of Hill Road"),
 ("settlement-zone:turner-road-corridor-1932", "Perry Road and Turner Road corridor", "S", [(320, 110), (1300, 120), (1300, 220), (320, 210)], "detached houses in gardens along Perry and Turner Roads"),
 ("settlement-zone:bandra-station-precinct-1932", "Bandra station precinct", "S", [(1300, 400), (1560, 400), (1560, 560), (1300, 560)], "station, police station and dense blocks west of the railway"),
]
areas = {}
for fid, name, crop, pts in built32:
    p = poly(crop, pts)
    cid = C3("SEN-S001", fid, "built_up_extent_1932", f"{name}: a built-up block (red) is drawn here on the 1932 guide map.", M32, 1932, 1932, "year", "documented", "medium",
             "Map-derived extent of the red built-up symbol, generalised to a simple outline; not a surveyed boundary.")
    fe.append(feat(p, fid, "settlement", name, "SEN-S001", cid, "map_derived_1932_built_up", 1932, 1932, 75, "1932 map georeference about 44 m plus generalised digitising", "medium", "map-derived"))
    areas[name] = gpd.GeoSeries([p], crs="EPSG:4326").to_crs("EPSG:32643").area.iloc[0]
for fid, name, crop, pts, desc in zones32:
    cid = C3("SEN-S001", fid, "extent_1932", f"{name}: {desc} on the 1932 guide map.", M32, 1932, 1932, "year", "documented", "medium", "Generalised zone outline; not a surveyed boundary.")
    fe.append(feat(poly(crop, pts), fid, "settlement_zone", name, "SEN-S001", cid, "map_derived_1932_zone", 1932, 1932, 100, "generalised from the 1932 map", "medium", "map-derived"))
    ids3.append([fid, name, "Bandra/Khar", "", "settlement:bandra" if "khar" not in fid else "settlement:khar", "", "New zone from the 1932 map."])
ids3.append(["settlement:kantwadi-bandra", "Kantwadi (Bandra)", "Bandra West", "Katvadi (1882); Kantwady", "settlement:bandra", "", "New. Named 'Katvadi' in the 1882 Gazetteer village list and 'Kantwadi' on the 1932 map; quarter of Bandra."])
C3("SEN-S002", "settlement:kantwadi-bandra", "recorded_settlement_1882", "Katvadi is listed among the villages of the Bandra municipal district.", "printed p. 21 (OCR)", 1881, 1882, "range", "documented", "medium",
   "1882 Thana Gazetteer (cross-reference BV-S001); MCE-C018 also names Chimbai-Katvadi.")
# modelled envelopes for other dates
model_dates = [1739, 1816, 1845, 1865, 1885, 1915, 1954]
factor = {1739: 0.35, 1816: 0.45, 1845: 0.55, 1865: 0.7, 1885: 0.8, 1915: 0.9, 1954: 1.05}
for fid, name, crop, pts in built32:
    p = poly(crop, pts); P = gpd.GeoSeries([p], crs="EPSG:4326").to_crs("EPSG:32643").iloc[0]
    for d in model_dates:
        f = factor[d]
        env = P.buffer(60) if d == 1954 else P.centroid.buffer(max(60.0, (P.area * f / 3.1416) ** 0.5))
        envw = gpd.GeoSeries([env.simplify(10)], crs="EPSG:32643").to_crs("EPSG:4326").iloc[0]
        fe.append(feat(envw, fid, "settlement", f"{name} (modelled {d})", "SEN-S003", "SEN-D002", "modelled_reconstruction_envelope", d, d, 150,
                       "modelled from the 1932 built-up block by a stated area factor; not observed", "low", "modelled", "modelled envelope; draw only as diffuse density"))
# density model
dec.append(["SEN-D001", "settlement:bandra", "population_model", "Bandra municipal population ranges by target date, with a household size of 5 (range 4.5-6) and one compound per household (0.7-1.0 compounds per household).",
            1600, 1955, "low",
            "1881: 14,996 (MCE-C018, documented). c.1850: 8,000-12,000 (MCE-C020, modelled). 1737-39: Bandra abandoned in the Maratha invasion (MCE-C007), so 1739 is low and uncertain. 1891-1951: no readable census figure found; left open, not invented.",
            "bandra-density-0.1", "MCE-C018;MCE-C020;MCE-C007;MCE-C019"])
dec.append(["SEN-D002", "settlement:bandra", "envelope_rule", "Modelled envelopes for 1739-1915 are circles around each village's 1932 built-up block centroid, with area = 1932 area x factor (1739 0.35, 1816 0.45, 1845 0.55, 1865 0.7, 1885 0.8, 1915 0.9); 1954 = 1932 block + 60 m.",
            1739, 1954, "low", "No village extents are mapped before 1932 at a usable scale (the 1879 chart shows labels only). The factors express growth after the causeway (1845) and railway (1860s, MCE-C019) and are assumptions.",
            "bandra-density-0.1", "SEN-C001;MCE-C019"])
dec.append(["SEN-D003", "settlement:bandra", "allocation_rule", "Allocate a municipal total to villages in proportion to their 1932 built-up block areas, never by applying the total to one village.",
            1881, 1955, "low", "The 1881 village table is missing from the OCR; block areas are the only consistent spatial weight.", "bandra-density-0.1", ""])
dens = [["date", "population_low", "population_high", "basis", "households_low", "households_high", "compounds_low", "compounds_high", "status"]]
popr = {1600: (None, None, "unknown; 1640 prior 350-600 compounds whole area (BM017)"), 1640: (None, None, "BM017 prior 350-600 compounds (not a census)"),
        1739: (None, None, "abandoned 1737 (MCE-C007); research gap"), 1816: (None, None, "research gap"), 1845: (8000, 12000, "MCE-C020 model for c.1850"),
        1865: (None, None, "railway growth 1860-64 (MCE-C019); figure not found"), 1881: (14996, 14996, "MCE-C018 census 1881"), 1890: (None, None, "1891 census not read"),
        1915: (None, None, "1911 census not read verbatim"), 1933: (None, None, "1931 census not read"), 1955: (None, None, "1951 census not read")}
for d, (lo, hi, basis) in popr.items():
    if lo:
        dens.append([d, lo, hi, basis, round(lo / 6), round(hi / 4.5), round(lo / 6 * 0.7), round(hi / 4.5), "documented" if d == 1881 else "modelled"])
    else:
        dens.append([d, "", "", basis, "", "", "", "", "gap"])
alloc = [["village_block_1932", "area_m2", "share_of_named_blocks"]]
tot = sum(areas.values())
for k, v in areas.items(): alloc.append([k, round(v), round(v / tot, 3)])
write(S, "Bandra settlement envelopes and density, 1600-1955 (gap research)",
      "1932 map-derived built-up blocks and zones for Bandra's villages and corridors, modelled envelopes for 1739-1954, and a documented population and density model.",
      (1600, 1955), [["SEN-S001"] + MAP32[1:],
                     ["SEN-S002", "gazetteer", "J. M. Campbell (ed.)", "Gazetteer of the Bombay Presidency XIV, Thana, Places of Interest (Bandra entry)", "1882", "archive.org",
                      "https://archive.org/download/dli.ministry.08149/GR493_djvu.txt", "Thana Gazetteer (1882).", "public domain", "true", "CROSS-REFERENCE to BV-S001."],
                     ["SEN-S003", "model_derivation", "This project", "Bandra density and envelope model (SEN-D001 to D003)", TODAY, "this repository", f"{C}/{S}/model_decisions.csv",
                      "Reclaiming Bombay, Bandra density model 0.1.", "project data", "true", "Assumptions; not evidence."]],
      cl, ids3, fe, decisions=dec, extra={"density_by_date.csv": (dens[0], dens[1:]), "block_allocation_1932.csv": (alloc[0], alloc[1:])},
      readme="""# Bandra settlement envelopes and density, 1600-1955 (draft)

| Kind | Dates | Status |
|---|---|---|
| Built-up blocks for 12 villages and quarters (incl. new `settlement:kantwadi-bandra`) | 1932 | map-derived (75 m) |
| Zones: Khar planned grid, Pali Hill villas, Bandra Hill houses, Hill Road, Perry/Turner Roads, station precinct | 1932 | map-derived (100 m) |
| Village envelopes | 1739, 1816, 1845, 1865, 1885, 1915, 1954 | **modelled** (SEN-D002); not observed |
| 1600 and 1640 | - | use the existing reviewed `settlement-forms-1640` envelopes; not repeated |
| Population and households (`density_by_date.csv`) | all | documented only for 1881; modelled c.1850; gaps elsewhere |

Never read a modelled envelope as a surveyed boundary, and never give one village the municipal total.
""", limitations="Only 1932 is observed; all other envelopes are modelled. Census 1891-1951 not found.")

# ===================== 4. period states =====================
P = "bandra-period-states-1600-1955"
st = []
def S4(fid, vf, vt, desc, status, attrs, ev, conf):
    st.append([f"BPS-ST{len(st)+1:03d}", fid, vf, vt, desc, status, json.dumps(attrs), ev, conf, 60, "bandra-period-states-0.1"])
S4("landmark:mount-mary-chapel", 1869, 1903, "Modest single chapel, renovated 1869-79 (probably with a glass portico) and again 1882.", "present",
   {"render_category": "landmark", "name": "Mount Mary chapel (pre-1904)", "visual_description": "modest whitewashed chapel, like other native Christian churches; long flight of stone steps down the east slope",
    "negative_constraints": "no twin towers; no Gothic basilica", "evidence_ids": "BLG-C009;BLG-C010;BLG-C011"}, "documented", "medium")
S4("landmark:mount-mary-chapel", 1904, 1955, "Present church (1904): semi-Gothic facade, twin towers about 98 ft with octagonal steeples, stone nave with Mangalore-tiled roof.", "present",
   {"render_category": "landmark", "name": "Mount Mary church (1904)", "height_best_m": 30.0, "height_low_m": 27.0, "height_high_m": 31.0,
    "visual_description": "semi-Gothic stone facade with twin towers and octagonal steeples on the hilltop", "evidence_ids": "BLG-C012;BLG-C013;BLG-C018;BLG-C019"}, "documented", "medium")
S4("landmark:st-andrews-church-bandra", 1864, 1955, "St Andrew's after 1864: steep tiled roof, bell-tower each side, statue of St Andrew over the central door; porch 1890; roof renewed 1931.", "present",
   {"render_category": "landmark", "name": "St Andrew's Church", "visual_description": "long whitewashed church with steep tiled roof and two side bell-towers, on the shore",
    "evidence_ids": "BLG-C001;BLG-C002;BIH-C010;BIH-C011;BIH-C013"}, "documented", "medium")
S4("landmark:st-peters-church-bandra", 1853, 1938, "Original St Peter's: two-storeyed block about 100 x 75 ft, church below and residence above; second storey 1867.", "present",
   {"render_category": "landmark", "name": "St Peter's Church (1853)", "visual_description": "large square two-storey block, half church half residence", "evidence_ids": "BIH-C001;BIH-C002;BIH-C005;BIH-C016"}, "documented", "medium")
S4("landmark:st-peters-church-bandra", 1939, 1955, "Present St Peter's (begun 1938): Romanesque, about 130 x 80 ft, school hall above.", "present",
   {"render_category": "landmark", "name": "St Peter's Church (1939)", "visual_description": "large Romanesque church with round-arched windows", "evidence_ids": "BIH-C007;BIH-C008;BIH-C027"}, "documented", "medium")
S4("landmark:st-josephs-convent-bandra", 1878, 1955, "Convent building of 1877-78, about 198 x 50 ft and 58 ft high; shown on the 1932 map north of Hill Road.", "present",
   {"render_category": "landmark", "name": "St Joseph's Convent", "height_best_m": 17.7, "visual_description": "long three-storey convent block", "evidence_ids": "BLG-C027;BLG-C028;GEO-C001"}, "documented", "medium")
S4("landmark:bandra-slaughter-houses", 1867, 1932, "Three slaughter-house buildings of rubble masonry with Porbandar sandstone facings and iron roofs, on the old Santa Ana site.", "present",
   {"render_category": "landmark", "name": "Bandra slaughter-houses", "visual_description": "low industrial masonry sheds with iron roofs", "evidence_ids": "BLG-C034;BLG-C036;BLG-C037;GEO-C003"}, "documented", "medium")
S4("landmark:mount-carmel-church-bandra", 1894, 1955, "First Mount Carmel church (1892-94) at the edge of the tidal ground; form not described.", "present",
   {"render_category": "landmark", "name": "Mount Carmel Church (1894)", "visual_description": "form not documented; a modest parish church", "evidence_ids": "BIH-C033;REC-C007"}, "lead", "low")
S4("landmark:st-stephens-church-bandra", 1853, 1955, "Small cruciform neo-Gothic church on the hill near Mount Mary.", "present",
   {"render_category": "landmark", "name": "St Stephen's Church", "visual_description": "small cruciform neo-Gothic chapel with lancet windows", "evidence_ids": "BIH-C036;BIH-C037;BIH-C038;BIH-C041"}, "lead", "low")
S4("landmark:st-annes-church-pali-hill", 1858, 1895, "Small chapel on Pali Hill built by Fr Gabriel da Silva.", "present", {"render_category": "landmark", "name": "St Anne's chapel", "evidence_ids": "BIH-C042"}, "lead", "low")
S4("landmark:st-annes-church-pali-hill", 1896, 1937, "Chapel enlarged 1896.", "present", {"render_category": "landmark", "name": "St Anne's chapel (1896)", "evidence_ids": "BIH-C043"}, "lead", "low")
S4("landmark:st-annes-church-pali-hill", 1938, 1955, "New church built 1938.", "present", {"render_category": "landmark", "name": "St Anne's Church (1938)", "evidence_ids": "BIH-C044"}, "lead", "low")
S4("landmark:holy-family-hospital-bandra", 1942, 1952, "Small nursing home (10 beds).", "present", {"render_category": "landmark", "name": "Silverene nursing home", "evidence_ids": "BIH-C049"}, "documented", "medium")
S4("landmark:holy-family-hospital-bandra", 1953, 1955, "Small general hospital (22 beds).", "present", {"render_category": "landmark", "name": "Holy Family Hospital", "evidence_ids": "BIH-C051"}, "lead", "low")
S4("landmark:khar-market", 1932, 1932, "Khar Market in the planned grid (1932 map).", "present", {"render_category": "landmark", "name": "Khar Market", "evidence_ids": "GEO-C009"}, "documented", "medium")
S4("landmark:parsi-orphanage-chuim", 1932, 1932, "Parsi Orphanage (1932 map).", "present", {"render_category": "landmark", "name": "Parsi Orphanage", "evidence_ids": "GEO-C007"}, "documented", "medium")
S4("landmark:bandra-railway-station-building", 1873, 1955, "Bandra station in use (traffic recorded from 1873); building form before the present heritage building not documented.", "present",
   {"render_category": "landmark", "name": "Bandra station", "evidence_ids": "BTM-C004;GEO-C004"}, "documented", "medium")
S4("route:bbci-line", 1873, 1955, "Railway through Bandra in use from at least 1873.", "present", {"render_category": "route_context", "name": "BB&CI railway at Bandra", "evidence_ids": "BTM-C004;TML-C021"}, "documented", "medium")
S4("route:hill-road-bandra", 1867, 1955, "Hill Road present by about 1867 (a workshop built along it) and on the 1932 map.", "present", {"render_category": "route_context", "name": "Hill Road", "evidence_ids": "BIH-C019;BPS-C001"}, "documented", "medium")
S4("route:turner-road-bandra", 1932, 1955, "Turner Road and Perry Road on the 1932 map.", "present", {"render_category": "route_context", "name": "Perry Road and Turner Road", "evidence_ids": "BPS-C002"}, "documented", "medium")
cl4 = [["BPS-C001", "BPS-S001", "route:hill-road-bandra", "map_attestation_1932", 'Hill Road is labelled "HILL ROAD" on the 1932 guide map, running from St Andrew\'s east towards the station.', M32, 1932, 1932, "year", "documented", "medium", "New route identity."],
       ["BPS-C002", "BPS-S001", "route:turner-road-bandra", "map_attestation_1932", 'A road labelled "PERRY ROAD" (west) and "TURNER ROAD" (east) runs east-west north of Hill Road on the 1932 guide map.', M32, 1932, 1932, "year", "documented", "medium", "New route identity; Perry Road kept as its western part."]]
fe4 = [feat(line("S", [(470, 475), (760, 460), (980, 445), (1160, 420), (1300, 470), (1470, 500)]), "route:hill-road-bandra", "road", "Hill Road", "BPS-S001", "BPS-C001", "map_derived_1932_centreline", 1932, 1932, 60, "digitised from the 1932 map", "medium", "map-derived"),
       feat(line("S", [(330, 135), (520, 140), (790, 160), (1050, 180), (1290, 180)]), "route:turner-road-bandra", "road", "Perry Road and Turner Road", "BPS-S001", "BPS-C002", "map_derived_1932_centreline", 1932, 1932, 60, "digitised from the 1932 map", "medium", "map-derived")]
write(P, "Bandra landmark and transport period states, 1853-1955 (proposed)",
      "Dated visual states for Bandra landmarks and routes, each citing its claims; Hill Road and Turner Road from the 1932 map.",
      (1853, 1955), [["BPS-S001"] + MAP32[1:]], cl4,
      [["route:hill-road-bandra", "Hill Road (Ramdas Nayak Road), Bandra", "Bandra West", "", "", "", "New. Present by c.1867; on the 1932 map."],
       ["route:turner-road-bandra", "Turner Road and Perry Road, Bandra", "Bandra West", "", "", "", "New. On the 1932 map."]],
      fe4, states=st, readme="""# Bandra landmark and transport period states (draft)

Proposed `states.csv` rows: each landmark's form by period, citing the claims it rests on. Model priority 60 so that,
once reviewed, these states override older class-level forms. States resting only on leads (Mount Carmel,
St Stephen's, St Anne's, Holy Family 1953) carry evidence class `lead`.

No state uses a modern facade before its documented building date.

Not covered (no evidence): Chapel Road, the shore and middle roads, the Pali-Chuim-Danda road (no geometry),
fishing landings, ferries after 1845.
""", limitations="Forms are described only as far as sources go; heights are given only where documented.")

# ===================== 5. visual register =====================
V = "bandra-visual-evidence-1860-1955"
vs = [["VIS-S001", "engraving", "unknown (French publication, 'from a photograph')", "View of Bandora, near Bombay (French print)", "1882 (as stated by the dealer)", "Past-India (private collection; dealer website)",
       "https://www.past-india.com/?p=14233", "Past-India, 'Bandora or Bandra In British Era Bombay, 1882 Print', read 2026-12-13.", "All rights reserved (dealer site)", "false",
       "Dealer page; no creator, archive or shelfmark; date only in the title. Shows a lushly wooded Bandra. Camera position and direction not stated."],
      ["VIS-S002", "photograph", "unknown", "Mahim Railway Station, Bombay", "1870 (as stated by the dealer)", "Past-India (private collection; dealer website)",
       "https://www.past-india.com/?p=35507", "Past-India, 'Mahim Railway Station Bombay, 1870 Photo', read 2026-12-13.", "All rights reserved (dealer site)", "false",
       "Dealer page; identification 'likely' the first Mahim station; the page attributes it to the GIPR, which needs checking (Mahim is on the BB&CI line). Mahim side of the creek, not Bandra."]]
vc = [["VIS-C001", "VIS-S001", "settlement:bandra", "visual_attestation", "A print titled 'View of Bandora, near Bombay, from a photograph' shows Bandra as a heavily wooded place.", "dealer page text", 1870, 1882, "approximate", "lead", "low",
       "Establishes only a wooded appearance in a period print; does not establish positions, buildings or direction. The print may be idealised."],
      ["VIS-C002", "VIS-S002", "route:bbci-line", "visual_attestation", "A photograph dated 1870 is said to show the first Mahim station, near the Mahim causeway.", "dealer page text", 1869, 1870, "approximate", "lead", "low",
       "Mahim side only. Dating and line attribution uncertain."]]
reg = [["source_id", "date", "creator", "archive", "locator", "rights", "camera_location", "direction", "visible_landmarks", "establishes", "does_not_establish", "retouching_or_idealisation"],
       ["VIS-S001", "1882 (stated)", "unknown", "dealer (Past-India)", "https://www.past-india.com/?p=14233", "all rights reserved", "unknown", "unknown", "none named", "wooded Bandra in a period print", "positions, buildings, shoreline", "engraving after a photograph; likely idealised"],
       ["VIS-S002", "1870 (stated)", "unknown", "dealer (Past-India)", "https://www.past-india.com/?p=35507", "all rights reserved", "Mahim (stated)", "unknown", "station building", "an early station near the causeway (if correctly identified)", "Bandra; exact date", "unknown"]]
searched = [["place_searched", "result"], ["Wikimedia Commons (Bandra, Mount Mary, Bandra station, Castella de Aguada categories)", "modern photographs only"],
            ["British Library catalogue search (via web search)", "no Bandra or Mount Mary photograph found; online gallery 403"],
            ["Library of Congress", "no Bandra image in readable results; picture search 403"], ["Royal Collection, Stanford, National Archives UK", "403/404"],
            ["Past-India Bandora Point c.1900 postcard (?p=42592)", "404"], ["storyltd Jamsetjee Causeway", "403"]]
write(V, "Bandra visual evidence register, 1860-1955 (gap research)", "Metadata-only register of dated visual sources for Bandra, and a log of archives searched.",
      (1860, 1955), vs, vc, extra={"visual_register.csv": (reg[0], reg[1:]), "searched_archives.csv": (searched[0], searched[1:])},
      readme="""# Bandra visual evidence, 1860-1955 (draft)

Metadata and links only; no images committed. Only two items could be read, both from a dealer's website with no archive
identifier, so both are **leads**. The most useful visual source for Bandra remains the 1932 guide map (used in the
geolocation, reclamation and settlement packages).

Next places to look: British Library India Office photo series (Photo 1000, Photo 1009), Bombay municipal and
BB&CI railway albums, the Survey of India aerial photographs of the 1930s-40s, and parish jubilee souvenirs.
""", limitations="Two dealer-site items only; major archives blocked or empty.")
print("written")
