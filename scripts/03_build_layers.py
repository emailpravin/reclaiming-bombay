"""First-pass reconstruction of the Seven Islands of Bombay (pre-reclamation, c. 1660s)
and their habitats, from FABDEM elevation + simple ecological rules.

This is a STARTING POINT to be corrected against georeferenced historical maps, not a
finished reconstruction. Every rule below is a stated assumption.

Usage:  python scripts/03_build_layers.py [shoreline_m]   (default 5.0)
"""
import json, sys
import numpy as np
import rasterio, geopandas as gpd
from rasterio.warp import reproject, Resampling, calculate_default_transform
from rasterio.features import shapes
from scipy import ndimage as ndi
from shapely.geometry import shape, Point, LineString
from shapely.ops import unary_union

SHORE_M = float(sys.argv[1]) if len(sys.argv) > 1 else 5.0
CRS = "EPSG:32643"          # UTM 43N, metres
RES = 30.0
OUT = "data/derived/"

# ---------- 1. DEM -> UTM ----------
with rasterio.open("data/raw/fabdem_bombay.tif") as s:
    tr, w, h = calculate_default_transform(s.crs, CRS, s.width, s.height, *s.bounds, resolution=RES)
    dem = np.full((h, w), -9999, "float32")
    reproject(rasterio.band(s, 1), dem, dst_transform=tr, dst_crs=CRS, resampling=Resampling.bilinear,
              src_nodata=-9999, dst_nodata=-9999)
prof = dict(driver="GTiff", height=h, width=w, count=1, crs=CRS, transform=tr, compress="deflate")
dem = np.where(dem <= -9000, 0, dem)
modern_land = dem > 0.05

def write(name, arr, dtype, nodata=None):
    with rasterio.open(OUT + name, "w", **prof, dtype=dtype, nodata=nodata) as d:
        d.write(arr.astype(dtype), 1)

write("dem_utm.tif", dem, "float32")

# hillshade (NW sun, 45 deg)
dy, dx = np.gradient(dem, RES)
slope = np.arctan(np.hypot(dx, dy))
aspect = np.arctan2(-dx, dy)
az, alt = np.radians(315), np.radians(45)
hs = np.sin(alt) * np.cos(slope) + np.cos(alt) * np.sin(slope) * np.cos(az - aspect)
write("hillshade.tif", np.clip(hs * 255, 0, 255), "uint8")
slope_deg = np.degrees(slope)

# ---------- 2a. Landmarks (OSM) ----------
_pl = sorted(json.load(open("data/raw/osm_places.json"))["elements"], key=lambda e: e["tags"]["place"] == "suburb")
places = {e["tags"]["name"]: (e["lon"], e["lat"]) for e in _pl}          # suburbs win over same-named villages
nat = json.load(open("data/raw/osm_natural.json"))["elements"]
osm = json.load(open("data/raw/osm.json"))["elements"]

def centroid(e):
    if e["type"] == "node":
        return (e["lon"], e["lat"])
    pts = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
    if not pts:
        for m in e.get("members", []):
            pts += [(p["lon"], p["lat"]) for p in m.get("geometry", [])]
    return tuple(np.mean(pts, axis=0)) if pts else None

landmarks = []
WANT = {"माहीम किल्ला": "Mahim Fort", "Worli Fort": "Worli Fort", "Sion/Shiv Fort": "Sion Fort",
        "सायन किल्ला": "Sion Fort", "Sewri Fort": "Sewri Fort", "Bandra Fort": "Bandra (Castella de Aguada)",
        "Main Portuguese gate to Bombay Castle": "Bombay Castle gate", "Shree Mumbadevi Temple": "Mumbadevi Temple",
        "Walkeshwar Temple": "Walkeshwar Temple", "Banganga Tank": "Banganga Tank", "Afghan Church": "Afghan Church",
        "St. Thomas Cathedral": "St Thomas Cathedral", "Antop Hill": "Antop Hill", "Haji Ali": "Haji Ali"}
seen = set()
for e in osm:
    n = e.get("tags", {}).get("name")
    if n in WANT and WANT[n] not in seen:
        c = centroid(e)
        if c:
            seen.add(WANT[n]); landmarks.append({"name": WANT[n], "kind": "landmark", "geometry": Point(c)})
for n in ["Colaba", "Malabar Hill", "Cumballa Hill", "Girgaon", "Kalbadevi", "Fort", "Dongri", "Mazgaon",
          "Worli", "Mahim", "Parel", "Sewri", "Wadala", "Dharavi", "Lower Parel", "Tardeo",
          "Bandra West", "Khar", "Juhu", "Versova", "Powai", "Ghatkopar", "Chembur", "Mahul", "Mankhurd",
          "Madh", "Marve", "Manori", "Gorai"]:
    if n in places:
        landmarks.append({"name": n, "kind": "neighbourhood", "geometry": Point(places[n])})
# natural landmarks: named hills/peaks, capes, and the pre-1660 rock-cut caves (on natural basalt)
NAT_KIND = {"peak": "hill", "hill": "hill", "cape": "cape"}
for e in nat:
    t = e.get("tags", {}); n = t.get("name:en") or t.get("name")
    k = NAT_KIND.get(t.get("natural"))
    if n == "Kanheri Cave Complex": n, k = "Kanheri Caves", "cave"
    if n in ("Jogeshwari Caves", "Gilbert Hill") and k is None: k = "cave" if "Caves" in n else "hill"
    if n in ("Pali Hill", "Mount Mary"): k = "hill"
    if not k or not n or n in seen or n in ("play park", "Sion/Shiv Fort", "Antop Hill", "Shahi Kolkata Roll"): continue
    c = centroid(e)
    if c: seen.add(n); landmarks.append({"name": n, "kind": k, "geometry": Point(c)})
landmarks.append({"name": "Vile Parle", "kind": "neighbourhood", "geometry": Point(72.844, 19.0997)})   # OSM position
lm = gpd.GeoDataFrame(landmarks, crs="EPSG:4326").to_crs(CRS)
def dem_at(x, y):
    c, r_ = ~tr * (x, y); return float(dem[int(r_), int(c)]) if 0 <= int(r_) < h and 0 <= int(c) < w else np.nan
lm["elev_m"] = [round(dem_at(g.x, g.y)) if k == "hill" else None for g, k in zip(lm.geometry, lm.kind)]
# Malabar Hill summit from the DEM (search only the Malabar/Cumballa ridge)
from pyproj import Transformer as _T
_t = _T.from_crs(4326, CRS, always_xy=True)
(c0, r0), (c1, r1) = [~tr * _t.transform(*p) for p in ((72.79, 18.975), (72.82, 18.935))]
win = np.full(dem.shape, -1.0); win[int(r0):int(r1), int(c0):int(c1)] = dem[int(r0):int(r1), int(c0):int(c1)]
iy, ix = np.unravel_index(np.argmax(win), dem.shape)
sx, sy = tr * (ix + 0.5, iy + 0.5)
lm = gpd.GeoDataFrame([*lm.to_dict("records"),
                      {"name": "Malabar ridge, highest ground", "kind": "hill", "elev_m": round(float(dem[iy, ix])), "geometry": Point(sx, sy)}], crs=CRS)
lm.to_file(OUT + "bombay_islands.gpkg", layer="landmarks", driver="GPKG")

# which island each anchor belongs to (historical attribution)
ANCHORS = {
    "Colaba": ["Afghan Church"],
    "Old Woman's Island": ["Colaba"],   # position approximate: modern Colaba market / causeway area
    "Bombay Island": ["Fort", "Kalbadevi", "Malabar Hill", "Girgaon", "Dongri", "Mumbadevi Temple",
                      "Walkeshwar Temple", "Bombay Castle gate", "Cumballa Hill"],
    "Mazagaon": ["Mazgaon"],
    "Worli": ["Worli Fort", "Worli"],
    "Mahim": ["Mahim Fort", "Mahim"],
    "Parel": ["Parel", "Sewri Fort", "Sewri", "Antop Hill", "Sion Fort"],
    # beyond the seven islands
    "Salsette": ["Bandra (Castella de Aguada)", "Bandra West", "Khar", "Pali Hill", "Mount Mary", "Vile Parle",
                 "Powai", "Ghatkopar", "Gilbert Hill", "Kanheri Caves", "Jambulmal", "Mount Poinsur", "Mulund Peak",
                 "Mama Bhanja", "Jogeshwari Caves"],
    "Trombay": ["Chembur", "Mahul", "Neat's Tongue"],
    # sand-bar islands off west Salsette: Juhu was cut off from Vile Parle by salt marsh until c.1908,
    # and Versova, Madh and Marve were separate islands too (Salsette Island article; Jervis's 1825 map
    # shows the west coast as eight large and four small islands)
    "Juhu": ["Juhu"],
    "Versova": ["Versova"],
    "Madh & Marve": ["Madh", "Marve"],
    "Gorai & Manori": ["Gorai", "Manori"],
}
SEVEN = ["Colaba", "Old Woman's Island", "Bombay Island", "Mazagaon", "Worli", "Mahim", "Parel"]

# ---------- 2b. Islands ----------
# Assumption: the Flats were intertidal (below ~+2.5 m MSL) and were raised 1-3 m by fill, so most
# of them sit below ~5 m today. Fill raised some of them higher, so elevation alone merges the islands.
# We therefore grow each documented island from landmarks known to lie on it (watershed on elevation,
# flooding from high ground downward), and put the channel between two islands on the lowest ground
# between them. That channels existed is documented; WHERE each one runs comes from the DEM.
from skimage.segmentation import watershed, find_boundaries
CHANNEL_HALF_M = 120
ISL = list(ANCHORS)
markers = np.zeros(dem.shape, "int32")
inv = ~tr
for i, isl in enumerate(ISL, start=1):
    for r in lm.itertuples():
        if r.name in ANCHORS[isl]:
            c, rr = inv * (r.geometry.x, r.geometry.y)
            rr, c = int(rr), int(c)
            markers[max(rr-1,0):rr+2, max(c-1,0):c+2] = i
regions = watershed(-dem, markers, mask=modern_land)
walls = find_boundaries(regions, mode="inner") & (regions > 0) & ndi.binary_dilation(regions > 0)
# keep only walls between two *named* regions (not region-vs-sea)
lab_max = ndi.maximum_filter(regions, size=3); lab_min = ndi.minimum_filter(np.where(regions > 0, regions, 999), size=3)
walls &= (lab_max != lab_min) & (lab_min != 999)
channel = ndi.distance_transform_edt(~walls) * RES <= CHANNEL_HALF_M
write("regions.tif", regions, "int32", nodata=0)

def island_mask(t):
    m = (dem >= t) & ~channel
    m = ndi.binary_opening(m, iterations=2)            # drop piers, docks, thin fill strips (<~120 m)
    lab, n = ndi.label(m)
    sizes = ndi.sum(m, lab, range(1, n + 1))
    m = np.isin(lab, 1 + np.flatnonzero(sizes * RES * RES >= 40_000))   # drop specks < 4 ha
    holes = ndi.binary_fill_holes(m) & ~m               # small low pockets inside islands (tanks, fields)
    hl, hn = ndi.label(holes)
    hsz = ndi.sum(holes, hl, range(1, hn + 1))
    m |= np.isin(hl, 1 + np.flatnonzero(hsz * RES * RES < 150_000))     # fill pockets < 15 ha
    return m & ~channel

island = island_mask(SHORE_M)

# ---------- 2c. Outer coast from Dickinson's 1812-16 survey ----------
# Land filled after the survey (Back Bay, Colaba west, the docks) stands above 5 m today, so the
# elevation rule counts it as island. Where the survey covers the seven islands, ground the survey
# shows as sea is sea. Inner channels keep their DEM positions: the Flats were already drained by 1812.
import os
from rasterio.features import rasterize
HIST = "data/derived/historical_maps.gpkg"
if os.path.exists(HIST):
    l18 = gpd.read_file(HIST, layer="land_1812")
    land1812 = rasterize(l18.geometry, out_shape=dem.shape, transform=tr).astype(bool)
    seven = np.isin(regions, [ISL.index(n) + 1 for n in SEVEN])
    island &= ~(seven & ~land1812)
    lab, n = ndi.label(island)
    sizes = ndi.sum(island, lab, range(1, n + 1))
    island = np.isin(lab, 1 + np.flatnonzero(sizes * RES * RES >= 40_000))
    print("clipped seven islands to the 1812 outer coast")

# ---------- 2d. Salsette, Trombay, Madh, Gorai and the harbour islands: 1954 Soviet 1:200,000 sheet ----------
# Most fill outside the seven islands (Bandra-Kurla, Lokhandwala/Oshiwara, Gorai, Mankhurd, the creek
# margins) came after 1960, so the 1954 sheet still shows those coasts, creeks and tidal flats. Ground the
# sheet shows as sea or tidal flat is not island.
if os.path.exists(HIST) and "land_1954" in gpd.list_layers(HIST).name.values:
    l54 = rasterize(gpd.read_file(HIST, layer="land_1954").geometry, out_shape=dem.shape, transform=tr).astype(bool)
    c54 = rasterize(gpd.read_file(HIST, layer="coverage_1954").geometry, out_shape=dem.shape, transform=tr).astype(bool)
    beyond = ~np.isin(regions, [ISL.index(n) + 1 for n in SEVEN]) & c54
    island &= ~(beyond & ~l54)
    lab, n = ndi.label(island)
    sizes = ndi.sum(island, lab, range(1, n + 1))
    island = np.isin(lab, 1 + np.flatnonzero(sizes * RES * RES >= 40_000))
    print("clipped Salsette, Trombay & harbour islands to the 1954 coast")
# ---------- 2e. The Flats inside Bombay Island ----------
# Texts (TIFR reclamation & market pages; 1909 Gazetteer) put tidal Flats between Dongri and Malabar Hill,
# flooded at every high tide through the Great Breach. Their rim (Nagpada, Agripada 5.4 m; Kamathipura 6.3 m)
# stands just above the 5 m shoreline, so the basin reads as land. Flood the basin from the places the texts
# name as Flats, up to 6.8 m: the level that reaches Kamathipura but leaves Girgaon (7.1-7.7 m), Kalbadevi,
# the Fort, Dongri, the Malabar-Cumballa ridge and the Back Bay shore dry (calibration in the README).
FLATS_M = 6.8
FLATS_SEEDS = [(72.823, 18.970), (72.8203, 18.9722), (72.8180, 18.9800), (72.8250, 18.9750)]  # Flats, Tardeo, Mahalaxmi, Agripada
from pyproj import Transformer as _T2
_tt = _T2.from_crs(4326, CRS, always_xy=True)
low = (regions == ISL.index("Bombay Island") + 1) & (ndi.median_filter(dem, 3) < FLATS_M)
sd = np.zeros_like(low)
for lo_, la_ in FLATS_SEEDS:
    c_, r_ = ~tr * _tt.transform(lo_, la_); sd[int(r_), int(c_)] = True
flats = ndi.binary_propagation(sd & low, mask=low)
island &= ~flats
lab, n = ndi.label(island)
island = np.isin(lab, 1 + np.flatnonzero(ndi.sum(island, lab, range(1, n + 1)) * RES * RES >= 40_000))
print("Flats carved from Bombay Island: %.2f km2" % (flats.sum() * RES * RES / 1e6))
water = ~island
reclaimed = water & modern_land          # land today, water/tidal then

# ---------- 3. Exposure to the SW monsoon swell ----------
# Fraction of rays on bearings S..NW (180-315 deg) that cross 8 km of water without hitting land.
# This is what separates sandy, surf-beaten shores (Back Bay, Mahim Bay, Worli) from the sheltered
# harbour and creek shores where mud and mangrove build up.
RAY = int(8000 / RES)
pad = RAY + 1
blk = np.pad(island, pad, constant_values=False)
blk[:pad, :] = True                      # north edge: Vasai creek, then mainland
blk[:, -pad:] = True                     # east edge: mainland across the harbour
open_count = np.zeros_like(dem, dtype="float32")
BEARINGS = np.radians(np.arange(180, 316, 15))
for ang in BEARINGS:
    ddx, ddy = np.sin(ang), -np.cos(ang)
    hit = np.zeros_like(island)
    for k in range(1, RAY + 1):
        oy, ox = int(round(ddy * k)), int(round(ddx * k))
        hit |= blk[pad + oy: pad + oy + h, pad + ox: pad + ox + w]
    open_count += ~hit
openness = open_count / len(BEARINGS)
openness = ndi.gaussian_filter(openness, 8)            # ~250 m smoothing: no ray-quantisation edges
write("openness.tif", openness, "float32")

dist_to_land = ndi.distance_transform_edt(water) * RES
dist_to_water = ndi.distance_transform_edt(island) * RES

# ---------- 4. Habitat classes ----------
CLASSES = {
    1: ("Deep water (harbour / Arabian Sea)",   "#3b6e8f"),
    2: ("Shallow bay & creek water",            "#7fb3c8"),
    3: ("Mangrove forest",                      "#2f6b3a"),
    4: ("Mudflat & salt marsh (the Flats)",     "#b7a77a"),
    5: ("Sandy beach & tidal sand",            "#f1e1a6"),
    6: ("Rocky basalt foreshore",               "#8a7f72"),
    7: ("Coconut & toddy palm groves (oarts)",  "#9cc26b"),
    8: ("Rice fields & villages",               "#d6d98b"),
    9: ("Hill forest & scrub on basalt",        "#5d8a4a"),
    10: ("Moist deciduous forest (high hills)",  "#2e5a2e"),
}
hab = np.zeros_like(dem, dtype="uint8")
# water side
exposed = openness >= 0.3
sheltered = openness < 0.1
# Tidal ground is defined by natural shelter, not by the outline of modern fill (which would trace docks):
#  - enclosed water: bays, creeks and the Flats that close up when the land is dilated by ~600 m
#  - elsewhere a fringe whose width grows with shelter (none where openness >= 0.15, up to ~600 m in still harbour water)
disk = lambda k: np.hypot(*np.mgrid[-k:k + 1, -k:k + 1]) <= k
enclosed = ndi.binary_closing(np.pad(island, 25), disk(20))[25:-25, 25:-25] & water
fringe_m = np.clip((0.15 - openness) / 0.15, 0, 1) * 600
tidal_zone = enclosed | (dist_to_land <= fringe_m)
hab[water] = 1
hab[water & (dist_to_land <= 1500)] = 2
hab[water & tidal_zone & (openness < 0.2)] = 4                  # mudflats & salt marsh: sheltered water only
# --- mangroves: only where the water is calm from EVERY direction (creeks, enclosed basins) ---
# Mean fetch over 16 bearings (rays capped at 4 km). Creek basins such as the Mithi/Mahim basin between
# Bandra, Kurla and Sion, the Sion-Matunga creeks, the Chembur-Ghatkopar flats and the upper Thane, Malad and
# Manori creeks have short fetch all round; the harbour front of Bombay faces ~8 km of open harbour to the east
# and gets mudflat, not mangrove (James Wales, 1791-92: "no mangrove" on the Belmont/Mazagaon harbour shore).
FRAY = int(4000 / RES)
fblk = np.pad(island, FRAY + 1, constant_values=False)
fetch = np.zeros_like(dem, dtype="float32")
for ang in np.radians(np.arange(0, 360, 22.5)):
    ddx, ddy = np.sin(ang), -np.cos(ang)
    free = np.ones_like(island); run = np.zeros_like(dem, dtype="float32")
    for k in range(1, FRAY + 1):
        oy, ox = int(round(ddy * k)), int(round(ddx * k))
        free &= ~fblk[FRAY + 1 + oy: FRAY + 1 + oy + h, FRAY + 1 + ox: FRAY + 1 + ox + w]
        run += free
    fetch += run * RES
fetch = ndi.gaussian_filter(fetch / 16, 3)
write("fetch.tif", fetch, "float32")
creek = water & sheltered & (fetch <= 1300) & ~flats             # calm creek / basin water
hab[creek & tidal_zone & (dist_to_land <= 200) & ~channel] = 3    # along the creek banks; mid-creek stays open water
# mangroves that survive today (OSM natural=wetland + wetland=mangrove) inside calm water only: the harbour-front
# stands (Cuffe Parade, Sewri) grew up on silt trapped by reclamation and are left out
_mg = []
for e in nat:
    t = e.get("tags", {})
    if t.get("natural") == "wetland" and t.get("wetland") in ("mangrove", None) and e["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
        if len(pts) >= 4 and pts[0] == pts[-1]:
            from shapely.geometry import Polygon as _P
            _mg.append(_P(pts))
if _mg:
    from rasterio.features import rasterize as _rz
    mg_today = _rz(gpd.GeoSeries(_mg, crs=4326).to_crs(CRS).buffer(0), out_shape=dem.shape, transform=tr).astype(bool)
    mg_today = ndi.gaussian_filter(mg_today.astype("float32"), 3) > 0.5   # round off bund-straight edges
    hab[water & sheltered & (fetch <= 2000) & ~flats & mg_today] = 3
# --- open-sea shore: basalt platforms on headlands, sand in the bays ---
# The west faces of the islands are bare basalt reef that dries at low tide (shown as dotted drying rock on the
# 1954 survey off Malabar, Worli and Trombay; Bandstand, Worli and Malabar today). Sand collects only where the
# coast curves inward (Chowpatty, Dadar-Mahim, Juhu, Versova, Aksa, Gorai) - measured as the share of land within
# 1.5 km of the shore: low on a headland, about half on a straight beach, high in a bay.
r50 = int(1500 / RES)
land_frac = ndi.convolve(island.astype("float32"), disk(r50).astype("float32") / disk(r50).sum(), mode="nearest")
steep_land = ndi.maximum_filter(np.where(island, slope_deg, 0), size=7) >= 8
shore_exp = water & (openness >= 0.2) & (dist_to_land <= 150)
headland = (land_frac < 0.42) | steep_land
SANDY = [(72.8160, 18.9540, 900), (72.8340, 19.0260, 1600), (72.8270, 19.0980, 2600), (72.8120, 19.1330, 1000),
         (72.7960, 19.1820, 1200), (72.7880, 19.2300, 1500)]   # Chowpatty, Dadar-Mahim, Juhu, Versova, Aksa-Marve, Gorai-Manori
ROCKY = [(72.8030, 18.9480, 1300), (72.8140, 19.0120, 900), (72.8180, 19.0420, 700), (72.8060, 18.9200, 1600)]  # Malabar Pt, Worli, Bandstand, Colaba/Old Woman's
yy, xx = np.mgrid[0:h, 0:w]; X = tr.c + (xx + 0.5) * tr.a; Y = tr.f + (yy + 0.5) * tr.e
from pyproj import Transformer as _T
_t = _T.from_crs(4326, CRS, always_xy=True)
def near(lst):
    m = np.zeros_like(island)
    for lo_, la_, r in lst:
        x_, y_ = _t.transform(lo_, la_); m |= np.hypot(X - x_, Y - y_) <= r
    return m
headland = (headland | near(ROCKY)) & ~near(SANDY)
hab[shore_exp & ~headland & (dist_to_land <= 120)] = 5          # sand, flooded at high tide
hab[shore_exp & headland] = 6                                    # basalt reef platform
# Back Bay: the whole east shore from Churchgate to Chowpatty was a sandy beach with wide sand flats at low tide
# (Wales 1791-92 pl. 3: "tidal flats along its shore"; the burning ghats and Kennedy Sea Face stood on the sand).
# Bounded on the west so Malabar Hill's rocky east face stays rock.
_bx0, _by0 = _t.transform(72.8125, 18.9230); _bx1, _by1 = _t.transform(72.8300, 18.9600)
back_bay = water & (X >= _bx0) & (X <= _bx1) & (Y >= _by0) & (Y <= _by1) & (dist_to_land <= 240)
hab[back_bay] = 5
# the channels between the seven islands stay open water at high tide, whatever grows along their banks
hab[water & channel & np.isin(hab, (3, 4))] = 2
# land side
near_open = ndi.distance_transform_edt(~(water & exposed)) * RES
hab[island] = 8
hab[island & (near_open <= 450) & (dem < 15)] = 7               # sandy coastal ridges -> palm groves
hab[island & ((dem >= 25) | (slope_deg >= 8))] = 9              # hills
hab[island & (dem >= 80)] = 10                                   # Salsette & Trombay ranges: closed teak/moist deciduous forest
write("habitat.tif", hab, "uint8", nodata=0)

def to_gdf(arr, mask, field):
    feats = [{"geometry": shape(g), field: int(v)} for g, v in shapes(arr.astype("int32"), mask=mask, transform=tr)]
    return gpd.GeoDataFrame(feats, crs=CRS)

hg = to_gdf(hab, hab > 0, "class_id")
hg["habitat"] = hg.class_id.map(lambda c: CLASSES[c][0])
hg["color"] = hg.class_id.map(lambda c: CLASSES[c][1])
hg = hg.dissolve(by=["class_id", "habitat", "color"], as_index=False)
hg["geometry"] = hg.geometry.simplify(10)
hg["area_ha"] = (hg.area / 1e4).round(1)
hg.to_file(OUT + "bombay_islands.gpkg", layer="habitats", driver="GPKG")

# ---------- 5. Islands ----------
ig = to_gdf(np.where(island, regions, 0), island, "rid")
ig["island"] = ig.rid.map(lambda r: ISL[r - 1] if r > 0 else "Other land (harbour islands, mainland)")
ig["group"] = ig.island.map(lambda n: "Seven Islands of Bombay" if n in SEVEN else "Beyond the seven")
ig = ig.dissolve(by="island", as_index=False).drop(columns="rid")
ig["geometry"] = ig.geometry.simplify(15).buffer(0)
ig["area_km2"] = (ig.area / 1e6).round(2)
ig["shoreline_m"] = SHORE_M
ig.to_file(OUT + "bombay_islands.gpkg", layer="islands", driver="GPKG")

# alternative shorelines for comparison
alts = []
for t in (4.0, 5.0, 6.0):
    m = island_mask(t)
    for g, _ in shapes(m.astype("uint8"), mask=m, transform=tr):
        for ring in [shape(g).exterior]:
            alts.append({"shoreline_m": t, "geometry": LineString(ring.coords).simplify(15)})
gpd.GeoDataFrame(alts, crs=CRS).to_file(OUT + "bombay_islands.gpkg", layer="alt_shorelines", driver="GPKG")

# modern coastline (OSM)
coast = [LineString([(p["lon"], p["lat"]) for p in e["geometry"]]) for e in osm
         if e.get("tags", {}).get("natural") == "coastline" and len(e.get("geometry", [])) > 1]
gpd.GeoDataFrame(geometry=coast, crs="EPSG:4326").to_crs(CRS).to_file(
    OUT + "bombay_islands.gpkg", layer="modern_coastline", driver="GPKG")

json.dump({str(k): v for k, v in CLASSES.items()}, open(OUT + "habitat_classes.json", "w"), indent=1)
print(f"shoreline {SHORE_M} m")
print(ig[["island", "area_km2"]].to_string(index=False))
print(hg[["habitat", "area_ha"]].to_string(index=False))
