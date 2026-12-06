"""Names of rivers, creeks, nalas, lakes, talaos/ponds, tanks, marshes and salt pans (modern OSM names) for
labelling the natural map. Keeps only features on or beside the islands (drops the Navi Mumbai mainland)
and drops non-names (pools, holding ponds, lagoons). Reservoirs dammed after 1660 are flagged.
Writes data/derived/ecology.gpkg layers water_lines (curved labels) and water_areas (labels inside)."""
import json, re, time, requests
import geopandas as gpd
from shapely.geometry import LineString, Polygon, Point
from shapely.ops import linemerge, unary_union, polygonize
B = "(18.88,72.74,19.33,73.01)"
Q = f"""[out:json][timeout:300];
(
  way["waterway"]["name"]{B}; relation["waterway"]["name"]{B};
  way["natural"~"^(water|wetland)$"]["name"]{B}; relation["natural"~"^(water|wetland)$"]["name"]{B};
  way["landuse"~"^(salt_pond|reservoir|basin)$"]["name"]{B};
  nwr["name"~"Creek|Khadi|Nala|Nallah|Talao|Talav|Talaav|Tank|Lake|River|Marsh|Mangrove|Salt Pan|Mudflat|Bay$"]["highway"!~"."]["building"!~"."]["amenity"!~"."]{B};
);
out geom;"""
for i in range(5):
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                      headers={"User-Agent": "historical-map-research/0.1"}, timeout=400)
    if r.ok: break
    time.sleep(15)
r.raise_for_status()
els = r.json()["elements"]
json.dump(r.json(), open("data/raw/osm_water_names.json", "w"))

JUNK = re.compile(r"pool|swimming|holding|lagoon|artificial|lake homes|^water \d|^tank$|^machi$|sewage|treatment|stp|"
                  r"pumping|bus|road|marg|nagar|society|chs|apartment|tower|building|school|hotel|restaurant|station|"
                  r"bridge|flyover|jetty|depot|hospital|colony|garden$|park$|view|gate|dam$|mall|chalet|bhandar|bhavan|xerox|yard|"
                  r"wadi$|ground|playground|water tank|over ?head|static tank|mseb|lakecastle|lakecity|lake ?shore|"
                  r"^lake (florence|lucerne|pleasant|primrose|riviera|superior)|nalanda|^aarey$|talavali|talavli|talaopada|"
                  r"marshal|mini sea ?shore|^anvi$|sanctuary|hv line|pathway|^kamvadi$|^ganga$|uhlas|ulhas|chena|"
                  r"^mangrove \d|drain$", re.I)
RES = {"Vihar": 1860, "Tulsi": 1879, "Powai": 1891}

def name(t): return (t.get("name:en") or t.get("name") or "").strip()
def kind(t, n):
    w = t.get("waterway"); nl = n.lower()
    if "creek" in nl or "khadi" in nl or w == "tidal_channel": return "creek"
    if w == "river" or "river" in nl: return "river"
    if w in ("stream", "canal", "drain", "ditch") or "nala" in nl or "nallah" in nl: return "stream"
    if t.get("natural") == "wetland" or "marsh" in nl or "mangrove" in nl or "mudflat" in nl: return "marsh"
    if t.get("landuse") == "salt_pond" or "salt pan" in nl: return "salt pans"
    if any(k in n for k in RES) or t.get("water") == "reservoir" and "lake" in nl: return "lake"
    if "tank" in nl or "talao" in nl or "talav" in nl or "talaav" in nl or t.get("water") in ("pond", "fishpond"): return "pond"
    if "lake" in nl or t.get("water") == "lake": return "lake"
    return "pond" if t.get("natural") == "water" else None

lines, areas = [], []
for e in els:
    t = e.get("tags", {}); n = name(t)
    if not n or JUNK.search(n): continue
    k = kind(t, n)
    if not k: continue
    if e["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
        if len(pts) < 2: continue
        closed = pts[0] == pts[-1] and len(pts) >= 4
        geom = Polygon(pts) if closed and k in ("lake", "pond", "marsh", "salt pans") else LineString(pts)
    elif e["type"] == "relation":
        segs = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in e.get("members", [])
                if m.get("geometry") and len(m["geometry"]) > 1]
        if not segs: continue
        polys = list(polygonize(segs)) if k in ("lake", "pond", "marsh", "salt pans") else []
        geom = unary_union(polys) if polys else linemerge(unary_union(segs))
    else:
        geom = Point(e["lon"], e["lat"])
    built = next((v for kk, v in RES.items() if kk in n), None)
    note = f"reservoir dammed {built}: a river valley c.1660" if built else ""
    rec = dict(name=n, kind=k, note=note, label=n + (f" (dammed {built})" if built else ""), geometry=geom)
    (areas if geom.geom_type in ("Polygon", "MultiPolygon", "Point") else lines).append(rec)

isl = gpd.read_file("data/derived/bombay_islands.gpkg", layer="islands")
keep = isl[~isl.island.str.startswith("Other")].union_all().buffer(300)
def tidy(recs, merge_lines):
    g = gpd.GeoDataFrame(recs, crs=4326).to_crs(32643)
    g = g[g.intersects(keep)].copy()
    g["geometry"] = g.geometry.intersection(keep.buffer(300))
    if merge_lines:   # one feature per named river/creek, so QGIS can place a few long curved labels
        g = g.dissolve(by=["name", "kind", "note", "label"], as_index=False)
        g["geometry"] = g.geometry.apply(lambda x: linemerge(x) if x.geom_type == "MultiLineString" else x)
    else:
        g = g.sort_values("name").drop_duplicates("name")
    g["length_or_area"] = g.length if merge_lines else g.area
    ll = g.geometry.representative_point().to_crs(4326)
    g = g[~((ll.x > 72.975) & (ll.y < 19.185))]          # Navi Mumbai shore across Thane Creek (mainland)
    return g[~g.geometry.is_empty]
wl, wa = tidy(lines, True), tidy(areas, False)
wl.to_file("data/derived/ecology.gpkg", layer="water_lines", driver="GPKG")
wa.to_file("data/derived/ecology.gpkg", layer="water_areas", driver="GPKG")
print("lines", len(wl), wl.groupby("kind").size().to_dict()); print(sorted(wl.name)[:80])
print("areas", len(wa), wa.groupby("kind").size().to_dict()); print(sorted(wa.label)[:120])
