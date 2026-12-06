"""Sample the flora of Sanjay Gandhi National Park (Borivali), the largest surviving natural forest on Salsette,
as a reference ecosystem (as Mannahatta used remnant sites). Step 1: the park boundary (OSM) and GBIF plant
occurrence records inside it. GBIF data are CC0/CC-BY; each record keeps its datasetKey for attribution."""
import json, time, requests
import geopandas as gpd
from shapely.geometry import shape, Polygon, MultiPolygon
from shapely.ops import polygonize, unary_union, LineString
UA = {"User-Agent": "historical-map-research/0.1"}
Q = """[out:json][timeout:180];
relation["name"~"Sanjay Gandhi National Park"]["boundary"~"national_park|protected_area"];
out geom;"""
r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q}, headers=UA, timeout=240); r.raise_for_status()
rel = r.json()["elements"][0]
segs = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]]) for m in rel["members"] if m.get("role") == "outer" and m.get("geometry")]
park = unary_union(list(polygonize(unary_union(segs))))
gpd.GeoDataFrame({"name": [rel["tags"].get("name")]}, geometry=[park], crs=4326).to_file("data/raw/gbif/sgnp_boundary.gpkg")
print("park area km2:", round(gpd.GeoSeries([park], crs=4326).to_crs(32643).area.iloc[0] / 1e6, 1))
wkt = park.simplify(0.002).wkt if park.geom_type == "Polygon" else max(park.geoms, key=lambda g: g.area).simplify(0.002).wkt
recs, off = [], 0
while True:
    q = requests.get("https://api.gbif.org/v1/occurrence/search", headers=UA, timeout=120,
                     params={"geometry": wkt, "kingdomKey": 6, "hasCoordinate": "true", "hasGeospatialIssue": "false",
                             "limit": 300, "offset": off})
    q.raise_for_status(); d = q.json()
    for o in d["results"]:
        recs.append({k: o.get(k) for k in ("key", "species", "scientificName", "family", "genus", "taxonRank", "decimalLatitude",
                                           "decimalLongitude", "coordinateUncertaintyInMeters", "basisOfRecord", "year", "datasetKey",
                                           "institutionCode", "vernacularName")})
    off += 300
    if d.get("endOfRecords") or off >= min(d["count"], 30000): break
    time.sleep(0.2)
json.dump(recs, open("data/raw/gbif/sgnp_plants.json", "w"))
print("GBIF total in park:", d["count"], "fetched:", len(recs))

# ---------- Step 2: rank native woody species, by community ----------
# Growth form and native status are assigned from the regional flora (Cooke; Bombay Flora 1861) for woody taxa;
# herbs, climbers and introduced/planted species are excluded from the ranking. Counts reflect what observers
# record (iNaturalist-heavy, trail-biased), not stem density.
import pandas as pd, numpy as np, rasterio
from pyproj import Transformer
WOODY_NATIVE = {
 "Breynia retusa": "shrub", "Helicteres isora": "shrub (marorphali)", "Wrightia tinctoria": "tree (kala kuda)",
 "Ficus religiosa": "tree (pipal)", "Sterculia urens": "tree (karaya, ghost tree)", "Butea monosperma": "tree (palas)",
 "Firmiana colorata": "tree", "Bombax ceiba": "tree (kate-sawar)", "Schleichera oleosa": "tree (kusum)",
 "Getonia floribunda": "climbing shrub", "Tectona grandis": "tree (sag, teak)", "Mallotus philippensis": "tree (shendri)",
 "Holoptelea integrifolia": "tree (vavla)", "Microcos paniculata": "tree", "Capparis zeylanica": "shrub",
 "Pongamia pinnata": "tree (karanj)", "Madhuca longifolia": "tree (mahua)", "Combretum albidum": "climbing shrub",
 "Cassia fistula": "tree (bahava)", "Adina cordifolia": "tree (haldu)", "Ficus racemosa": "tree (umbar)",
 "Bombax insigne": "tree", "Neolamarckia cadamba": "tree (kadam)", "Mammea suriga": "tree (surangi)",
 "Ficus arnottiana": "tree", "Catunaregam spinosa": "shrub (gela)", "Falconeria insignis": "tree",
 "Homonoia riparia": "shrub (streambanks)", "Desmos chinensis": "shrub", "Lannea coromandelica": "tree (shimti, kambal)",
 "Holarrhena pubescens": "tree (kuda)", "Bridelia retusa": "tree (asana)", "Macaranga peltata": "tree",
 "Garuga pinnata": "tree (kakad)", "Gardenia resinifera": "shrub", "Vitex negundo": "shrub (nirgundi)",
 "Casearia graveolens": "tree", "Morinda coreia": "tree", "Euphorbia neriifolia": "shrub (thor)",
 "Pandanus odorifer": "shrub (kewda)", "Bruguiera gymnorhiza": "mangrove tree", "Terminalia elliptica": "tree (ain)",
 "Oroxylum indicum": "tree (tetu)", "Mesua ferrea": "tree (nagkesar)", "Cochlospermum religiosum": "tree",
 "Ixora brachiata": "tree", "Carissa carandas": "shrub (karvanda)", "Grewia tiliifolia": "tree (dhaman)",
 "Piliostigma malabaricum": "tree (apta)", "Ficus drupacea": "tree", "Memecylon umbellatum": "shrub/tree (anjan)",
 "Albizia procera": "tree (kinhai)", "Sterculia guttata": "tree", "Mallotus polycarpus": "tree",
 "Radermachera xylocarpa": "tree", "Casearia tomentosa": "tree", "Miliusa tomentosa": "tree",
 "Erythrina variegata": "tree (pangara)", "Grewia serrulata": "shrub", "Bauhinia racemosa": "tree (apta)",
 "Heterophragma quadriloculare": "tree (paral)", "Gmelina arborea": "tree (shivan)", "Alstonia scholaris": "tree (saptaparni)",
 "Litsea glutinosa": "tree", "Thespesia lampas": "shrub", "Wrightia arborea": "tree", "Hymenodictyon orixense": "tree (kurdu)",
 "Antidesma acidum": "shrub", "Streblus asper": "tree (kharota)", "Trema orientale": "tree", "Bridelia montana": "tree",
 "Hydnocarpus pentandrus": "tree (kadu kavath)", "Sterculia villosa": "tree", "Sageraea thwaitesii": "tree",
 "Caryota urens": "palm (fishtail, bherli maad)", "Leea indica": "shrub", "Leea asiatica": "shrub", "Leea macrophylla": "shrub",
}
d = pd.DataFrame(recs)
X, Y = Transformer.from_crs(4326, 32643, always_xy=True).transform(d.decimalLongitude.values, d.decimalLatitude.values)
d["community"] = [int(v[0]) for v in rasterio.open("data/derived/habitat_prehuman.tif").sample(zip(X, Y))]
w = d[d.species.isin(WOODY_NATIVE)]
rk = (w.groupby("species").agg(records=("key", "size"),
                               on_high_forest=("community", lambda s: int((s == 12).sum())),
                               on_lower_slopes=("community", lambda s: int((s == 11).sum())))
        .sort_values("records", ascending=False).reset_index())
rk["form"] = rk.species.map(WOODY_NATIVE)
rk["share_of_woody_records_pct"] = (100 * rk.records / rk.records.sum()).round(1)
rk.to_csv("data/ecology/sgnp_woody_ranking.csv", index=False)
print(f"{len(w)} woody native records, {len(rk)} species; top 15:")
print(rk.head(15).to_string(index=False))
