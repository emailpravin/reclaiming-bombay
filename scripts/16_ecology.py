"""Mannahatta-style plant-community map of the islands c.1660s, plus villages and tree place-names.
Inputs: habitat.tif and regions.tif (03_build_layers.py), the gazetteer, OSM villages/plant names (15_...),
and the hand-researched species table data/ecology/plant_communities.csv (sources per community and
per species: [Bombay]/[Salsette]/[Mumbai] = documented here; [Maharashtra]/[India] = documented in the region;
[regional]/[general] = typical of the habitat, assumed).
Writes data/derived/ecology.gpkg: plant_communities, villages, plant_names."""
import json, re
import numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.features import shapes, rasterize
from scipy import ndimage as ndi
from shapely.geometry import Point, shape

OUT = "data/derived/ecology.gpkg"
CRS = "EPSG:32643"
hs = rasterio.open("data/derived/habitat.tif"); hab, tr = hs.read(1), hs.transform
reg = rasterio.open("data/derived/regions.tif").read(1)
RES = 30.0
isl = gpd.read_file("data/derived/bombay_islands.gpkg", layer="islands")
land_poly = isl[~isl.island.str.startswith("Other")].union_all()

# ---------- villages ----------
rows = []
gz = gpd.read_file("data/derived/historical_maps.gpkg", layer="gazetteer").to_crs(CRS)
for r in gz[gz["type"] == "village"].itertuples():
    rows.append(dict(name=r.name, source="Dickinson survey 1812-16", note=r.note, geometry=r.geometry))
SHEP = {  # Sheppard 1917: villages/hamlets of Portuguese times or earlier, at their OSM place positions
    "Agripada": ("Old settlement of Agri rice cultivators; seven Agri families among the first immigrants (1294).", (72.8250, 18.9750)),
    "Cavel (Koli hamlet)": ("Koli hamlet ('Kolwar') between Kalbadevi and Girgaum roads, known to the Portuguese as Cavel.", (72.8270, 18.9505)),
    "Kolbhat (Colaba Koli hamlet)": ("Koli holding on Colaba; the Portuguese knew the island as Koluan.", (72.8150, 18.9070)),
    "Dadar": ("Village with Koli-settled outskirts.", (72.8430, 19.0190)),
}
for n, (note, (lo, la)) in SHEP.items():
    rows.append(dict(name=n, source="Sheppard, Bombay Place-Names (1917)", note=note,
                     geometry=gpd.GeoSeries([Point(lo, la)], crs=4326).to_crs(CRS).iloc[0]))
els = json.load(open("data/raw/osm_villages_plants.json"))["elements"]
def clean(n):
    n = re.sub(r"\s+(Gaothan|Gavthan|Village|Gaon)(\s+(East|West|Square))?$", "", n).strip()
    return n.replace("Christian", "").replace("  ", " ").strip()
seen = {r["name"].split(" (")[0].lower() for r in rows}
for e in els:
    t = e.get("tags", {}); n = t.get("name:en") or t.get("name") or ""
    if not (t.get("place") in ("village", "hamlet", "isolated_dwelling") or re.search("Gaothan|Gavthan|Koliwad|Village|Gaon$", n)):
        continue
    c = e.get("center", e); p = gpd.GeoSeries([Point(c["lon"], c["lat"])], crs=4326).to_crs(CRS).iloc[0]
    nm = clean(n)
    if not nm or nm.lower() in seen or not land_poly.buffer(400).contains(p):   # islands only (drops the mainland)
        continue
    seen.add(nm.lower())
    rows.append(dict(name=nm, source="OpenStreetMap (gaothan / koliwada / village core)",
                     note="Old village core still recorded today; most such gaothans predate the city, but this one's age is not individually verified.", geometry=p))
vil = gpd.GeoDataFrame(rows, crs=CRS)
vil.to_file(OUT, layer="villages", driver="GPKG")
print("villages", len(vil), vil.source.value_counts().to_dict())

# ---------- tree and crop place-names (Sheppard 1917) ----------
PN = {  # name: (plant, sheppard page, OSM name prefix or explicit lon/lat)
    "Chinchpokli": ("tamarind (chinch) — 'tamarind dell'", "p.46", "Chinchpokli"),
    "Chinch Bunder": ("tamarind (chinch)", "p.46", "Chinch Bunder"),
    "Byculla": ("Indian laburnum (bhaya), disputed", "pp.40-41", "Byculla"),
    "Bhendi Bazaar": ("a row of bhendi trees (Thespesia populnea)", "p.119", "Bhendi Bazaar"),
    "Tadwadi": ("brab / palmyra palms (tad) — a brab garden", "p.136", "Tadwadi"),
    "Tardeo": ("palms (tad), below Cumballa Hill", "p.139", "Tardeo"),
    "Khetwadi": ("fields (khet), unbuilt until 1838", "p.87", "Khetwadi"),
    "Cumballa Hill": ("kambal / shimti (Odina wodier); remembered as jungle", "pp.55-56", "Cumballa Hill"),
    "Parel": ("paral tree (Heterophragma), one proposed origin", "pp.118-119", (72.8425, 19.0084)),
    "Worli": ("banyan (vad) — 'banyan village', disputed", "p.147", (72.8179, 19.0117)),
    "Umarkhadi": ("cluster fig (umbar) — 'fig-tree creek', disputed", "p.141", (72.8345, 18.9602)),
    "Mazagaon": ("mango orchards; twice-fruiting mangoes (TIFR)", "TIFR", (72.8406, 18.9697)),
}
prow = []
for n, (plant, pg, where) in PN.items():
    if isinstance(where, tuple):
        lo, la = where
    else:
        hit = [e for e in els if (e.get("tags", {}).get("name") or "").startswith(where) and "highway" not in e.get("tags", {})]
        hit = hit or [e for e in els if (e.get("tags", {}).get("name") or "").startswith(where)]
        if not hit: continue
        c = hit[0].get("center", hit[0]); lo, la = c["lon"], c["lat"]
    prow.append(dict(name=n, plant=plant, source=f"Sheppard 1917 {pg}" if pg != "TIFR" else "theory.tifr.res.in (Mazagaon)",
                     label=f"{n} — {plant.split(' — ')[0].split(',')[0]}",
                     geometry=gpd.GeoSeries([Point(lo, la)], crs=4326).to_crs(CRS).iloc[0]))
gpd.GeoDataFrame(prow, crs=CRS).to_file(OUT, layer="plant_names", driver="GPKG")
print("plant names", len(prow))

# ---------- plant communities ----------
C = pd.read_csv("data/ecology/plant_communities.csv")
SEVEN = ["Colaba", "Old Woman's Island", "Bombay Island", "Mazagaon", "Worli", "Mahim", "Parel"]
ISL_ORDER = ["Colaba", "Old Woman's Island", "Bombay Island", "Mazagaon", "Worli", "Mahim", "Parel",
             "Salsette", "Trombay", "Juhu", "Versova", "Madh & Marve", "Gorai & Manori"]
seven = np.isin(reg, [ISL_ORDER.index(n) + 1 for n in SEVEN])
water = np.isin(hab, (1, 2))
dist_water = ndi.distance_transform_edt(~water) * RES
dryish = np.isin(hab, (3, 5, 6, 7, 8, 9, 10))
dist_dry = ndi.distance_transform_edt(~dryish) * RES
# village gardens: ~350 m around each village, with an irregular (noise-shaped) edge rather than a circle
_d = ndi.distance_transform_edt(~rasterize([(g, 1) for g in vil.geometry], out_shape=hab.shape, transform=tr).astype(bool)) * RES
_rng = np.random.default_rng(7)
_nz = ndi.gaussian_filter(_rng.standard_normal(hab.shape), 3); _nz /= np.abs(_nz).max()
vil_r = _d < (300 + 180 * _nz)
com = np.zeros(hab.shape, "uint8")
com[(hab == 3) & (dist_water <= 60)] = 1
com[(hab == 3) & (dist_water > 60)] = 2
com[(hab == 4) & (dist_dry <= 150)] = 3
com[(hab == 4) & (dist_dry > 150)] = 4
com[hab == 5] = 5
com[hab == 6] = 6
com[hab == 7] = 7
com[(hab == 8) & ~vil_r] = 8
com[(hab == 8) & vil_r] = 9
com[(hab == 9) & seven] = 10
com[(hab == 9) & ~seven] = 11
com[hab == 10] = 12
feats = [{"id": int(v), "geometry": shape(g)} for g, v in shapes(com, mask=com > 0, transform=tr)]
pc = gpd.GeoDataFrame(feats, crs=CRS).dissolve("id", as_index=False)
pc["geometry"] = pc.geometry.simplify(15)
pc = pc.merge(C, on="id")
pc["area_km2"] = (pc.area / 1e6).round(2)
pc.to_file(OUT, layer="plant_communities", driver="GPKG")
print(pc[["id", "community", "area_km2"]].to_string(index=False))
