"""Topography and natural-feature layers for Salsette, Trombay and the seven islands.
Writes to data/derived/bombay_islands.gpkg (run after 03_build_layers.py):
  contours           10 m contours from FABDEM (index every 50 m)
  rivers             rivers, streams and tidal creeks (OSM; modern courses)
  natural_features   beaches, bays, capes, islets, basalt outcrops, pre-1660 rock-cut caves (OSM)
  mangroves_today    surviving mangrove polygons (OSM) - for checking the reconstruction
  modern_reservoirs  Vihar (1860), Tulsi (1879), Powai (1891): dammed lakes NOT present c.1660
"""
import json
import numpy as np, rasterio, geopandas as gpd
from scipy import ndimage as ndi
from skimage.measure import find_contours
from shapely.geometry import LineString, Point, Polygon, box
from shapely.ops import unary_union

GPKG = "data/derived/bombay_islands.gpkg"
CRS = "EPSG:32643"
with rasterio.open("data/derived/dem_utm.tif") as s:
    dem, tr, bnd = s.read(1), s.transform, s.bounds
AREA = box(*bnd)

# ---------- contours ----------
sm = ndi.gaussian_filter(dem, 1.2)
lines = []
for lv in range(10, int(sm.max()) + 1, 10):
    for c in find_contours(sm, lv):
        if len(c) < 8:
            continue
        xy = [tr * (col + 0.5, row + 0.5) for row, col in c]
        ln = LineString(xy).simplify(8)
        if ln.length >= 250:
            lines.append({"elev_m": lv, "index": lv % 50 == 0, "geometry": ln})
gpd.GeoDataFrame(lines, crs=CRS).to_file(GPKG, layer="contours", driver="GPKG")
print("contours", len(lines))

# ---------- OSM natural features ----------
els = json.load(open("data/raw/osm_natural.json"))["elements"]
osm = json.load(open("data/raw/osm.json"))["elements"]

def geom(e, closed=False):
    if e["type"] == "node":
        return Point(e["lon"], e["lat"])
    if e["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
        if len(pts) < 2: return None
        return Polygon(pts) if closed and len(pts) >= 4 and pts[0] == pts[-1] else LineString(pts)
    outer = [m for m in e.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
    if closed:
        from shapely.ops import polygonize
        polys = list(polygonize([LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in outer]))
        return unary_union(polys) if polys else None
    pts = [(p["lon"], p["lat"]) for m in e.get("members", []) for p in (m.get("geometry") or [])]
    return LineString(pts) if len(pts) > 1 else None

def name(t): return t.get("name:en") or t.get("name")

# rivers & creeks
riv = []
for e in els:
    t = e.get("tags", {})
    if e["type"] == "way" and t.get("waterway") in ("river", "stream", "tidal_channel"):
        g = geom(e)
        if g is not None:
            riv.append({"name": name(t), "kind": t["waterway"], "geometry": g})
rv = gpd.GeoDataFrame(riv, crs=4326).to_crs(CRS)
rv = rv[rv.intersects(AREA)].copy(); rv["geometry"] = rv.intersection(AREA)
rv.to_file(GPKG, layer="rivers", driver="GPKG")

# point features
pts = []
def add(n, kind, g, note=""):
    if g is None or not n: return
    pts.append({"name": n, "kind": kind, "note": note, "geometry": g.representative_point() if g.geom_type != "Point" else g})
for e in els + [o for o in osm if o.get("tags", {}).get("natural") == "coastline" and name(o.get("tags", {}))]:
    t = e.get("tags", {}); n = name(t); nt = t.get("natural"); pl = t.get("place")
    if nt == "beach": add(n, "beach", geom(e, True))
    elif nt == "bay": add(n, "bay", geom(e, True))
    elif nt == "cape": add(n, "cape", geom(e))
    elif pl in ("island", "islet") or (nt == "coastline" and n):
        if n not in ("Salsette Island",): add(n, "islet", geom(e, True))
    elif nt == "bare_rock" and n == "Gilbert Hill":
        add(n, "rock", geom(e, True), "columnar basalt, Deccan volcanics c. 66 Ma")
    elif n == "Kanheri Cave Complex":
        add("Kanheri Caves", "cave", geom(e, True), "rock-cut, 1st c. BCE - 10th c. CE")
    elif n == "Jogeshwari Caves":
        add(n, "cave", geom(e, True), "rock-cut, 6th c. CE")
    elif nt == "cave_entrance" and n == "Cave 3" and e.get("lat", 0) < 19:
        add("Elephanta Caves", "cave", geom(e), "rock-cut, 5th-6th c. CE")
nf = gpd.GeoDataFrame(pts, crs=4326).to_crs(CRS).drop_duplicates("name")
nf = nf[~nf.name.isin(["Shahi Kolkata Roll", "Sagar Vinayak"])]
nf["name"] = nf.name.replace({"Cross Island Battery": "Cross Island", "Middle Ground Coastal Battery": "Middle Ground",
                              "Byramjee Jeejeebhoy Point": "Land's End (Bandra)"})
nf = nf[nf.within(AREA)]
nf.to_file(GPKG, layer="natural_features", driver="GPKG")
print(nf.groupby("kind").size().to_dict())

# surviving mangroves & modern reservoirs (reference layers)
mg, rs = [], []
for e in els:
    t = e.get("tags", {})
    if t.get("natural") == "wetland" and t.get("wetland") in ("mangrove", None):
        g = geom(e, True)
        if g is not None and g.geom_type in ("Polygon", "MultiPolygon"): mg.append({"geometry": g})
    n = name(t) or ""
    if t.get("natural") == "water" and any(k in n for k in ("Vihar", "Tulsi", "Powai")):
        g = geom(e, True)
        if g is not None and g.geom_type in ("Polygon", "MultiPolygon"):
            built = {"Vihar": 1860, "Tulsi": 1879, "Powai": 1891}[next(k for k in ("Vihar", "Tulsi", "Powai") if k in n)]
            rs.append({"name": n, "dammed": built, "geometry": g})
gpd.GeoDataFrame(mg, crs=4326).to_crs(CRS).to_file(GPKG, layer="mangroves_today", driver="GPKG")
if rs:
    gpd.GeoDataFrame(rs, crs=4326).to_crs(CRS).dissolve("name", as_index=False).to_file(GPKG, layer="modern_reservoirs", driver="GPKG")
print("rivers", len(rv), "mangrove polys", len(mg), "reservoirs", [r["name"] for r in rs])
