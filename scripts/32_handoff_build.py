"""Handoff package, step 2: the 1640 analytical layers.
Inputs: Bombay_1640_handoff/fabdem_raw_regional.tif (30_handoff_dem.py), data/derived/habitat.tif + fetch.tif
(03_build_layers.py), ecology.gpkg (16_ecology.py), bombay_islands.gpkg, data/raw/osm_disturbance.json.
Outputs (all in Bombay_1640_handoff/): terrain_1640_best_estimate.tif, bombay_1640.gpkg, validation/*.csv.
Nothing in the raw DEM is changed; every change in the best-estimate terrain is a polygon in terrain_corrections."""
import json, math, numpy as np, pandas as pd, geopandas as gpd, rasterio, pyogrio
from rasterio.features import shapes, rasterize
from rasterio.warp import reproject, Resampling
from scipy import ndimage as ndi
from shapely.geometry import shape, Point, Polygon, LineString, box, mapping
from shapely.ops import unary_union
from pyproj import Transformer, Proj

H = "Bombay_1640_handoff/"; GP = H + "bombay_1640.gpkg"; CRS = "EPSG:32643"
T = Transformer.from_crs(4326, 32643, always_xy=True); Ti = Transformer.from_crs(32643, 4326, always_xy=True)
VF, VT = 1600, 1700          # validity window of the reconstructed configuration (intended snapshot: c.1640)
import os
if os.path.exists(GP): os.remove(GP)

def write(gdf, layer, geom_type=None):
    gdf = gdf.copy()
    if len(gdf): assert gdf.geometry.is_valid.all(), layer
    pyogrio.write_dataframe(gdf, GP, layer=layer, driver="GPKG", geometry_type=geom_type, promote_to_multi=False)
    print(f"  {layer}: {len(gdf)}")

# ---------------------------------------------------------------- terrain grids
raw_ds = rasterio.open(H + "fabdem_raw_regional.tif"); RAW = raw_ds.read(1); TR = raw_ds.transform; NOD = -9999
Hh, Ww = RAW.shape
def onto_grid(path, resampling=Resampling.nearest, fill=0, dtype="float32"):
    src = rasterio.open(path); out = np.full((Hh, Ww), fill, dtype)
    reproject(rasterio.band(src, 1), out, dst_transform=TR, dst_crs=CRS, resampling=resampling, src_nodata=src.nodata,
              dst_nodata=fill)
    return out
HAB = onto_grid("data/derived/habitat.tif", fill=0, dtype="uint8")             # 0 = outside the historical model
FETCH = onto_grid("data/derived/fetch.tif", Resampling.bilinear, fill=0)
INSIDE = HAB > 0

# ---------------------------------------------------------------- sources
SRC = pd.DataFrame([
 ("S01", "Hawker, L. et al.", "FABDEM v1-2: a 30 m global map of elevation with forests and buildings removed", "2022 (v1-2 2023)", "modern topographic source", "University of Bristol data repository", "https://data.bris.ac.uk/data/dataset/s5hqmjcdj8yo2ibzi9b4ew3sn", "regional", "modern (Copernicus GLO-30, 2011-2015 acquisitions)", "bare-earth elevation, 1 arc-second", "30 m effective; modern reclamation, landfills, quarries and reservoirs are in the surface; vertical error several metres in steep and built terrain", "Hawker, L., Uhe, P., Paulo, L. et al. (2022) A 30 m global map of elevation with forests and buildings removed. Environ. Res. Lett. 17 024016"),
 ("S02", "T. Dickinson et al.", "Survey of the Island of Bombay (1812-16)", "1812-1816", "later historical survey", "British Library", "data/raw/historical (georeferenced scan)", "seven islands", "c.150 years after 1640", "outer coastline of the seven islands, village names", "after early reclamation (Hornby Vellard 1784); affine georeference 74 m RMS", "Dickinson, T. Survey of the Island of Bombay, 1812-16 (British Library)"),
 ("S03", "Soviet General Staff", "Topographic map 1:200,000 sheet E-43-VII", "1954", "later historical survey", "Soviet General Staff", "data/raw/historical (georeferenced scan)", "Salsette, Trombay, Madh, Gorai", "c.310 years after 1640, before most suburban reclamation", "coastline, creeks, tidal marsh, drying rock, salt pans", "affine georeference 48 m RMS; 1954 coast already includes early fill", "General Staff of the USSR, 1:200,000 E-43-VII (1954)"),
 ("S04", "OpenStreetMap contributors", "OpenStreetMap (Overpass API extracts)", "2025-2026", "modern topographic source", "OpenStreetMap Foundation", "https://www.openstreetmap.org", "regional", "modern", "coastline, villages/gaothans, landmarks, rivers, landfills, quarries, reservoirs, surviving mangroves", "modern features; names and positions only", "(c) OpenStreetMap contributors, ODbL"),
 ("S05", "Dalzell, N.A. & Gibson, A.", "The Bombay Flora", "1861", "later historical survey", "Bombay Education Society", "https://commons.wikimedia.org (scan)", "Bombay and Konkan", "c.220 years after 1640", "species and habitats (salt marshes at Sion Causeway, beaches, Salsette jungles)", "botanical records, not mapped", "Dalzell & Gibson (1861) The Bombay Flora"),
 ("S06", "Wales, James", "Twelve Views of the Island of Bombay and its Vicinity", "drawn 1791-92, publ. 1800", "visual inference", "Macquarie University LEMA; Wikimedia Commons", "https://www.mq.edu.au/macquarie-archive/lema/gallery/wales/", "Bombay Island, Sion, Elephanta", "c.150 years after 1640", "vegetation and shore character as drawn", "artistic views; post-1640 landscape", "Wales, J. (1800) Twelve Views of the Island of Bombay"),
 ("S07", "Sheppard, S.T.", "Bombay Place-Names and Street-Names", "1917", "scholarly reconstruction", "Times Press, Bombay", "", "Bombay Island", "historical", "place-name origins (tree names, oarts, villages)", "secondary", "Sheppard, S.T. (1917) Bombay Place-Names and Street-Names"),
 ("S08", "Edwardes, S.M. (ed.)", "Gazetteer of Bombay City and Island", "1909", "scholarly reconstruction", "Government of Bombay", "", "Bombay Island, Salsette", "historical", "history of islands, villages, forts, churches", "secondary compilation", "Edwardes, S.M. (1909) Gazetteer of Bombay City and Island"),
 ("S09", "Mumbai mangrove surveys (e.g. Kantharajan et al. 2018)", "Mangrove composition of Mumbai creeks", "2011-2018", "ecological inference", "journals", "", "Mumbai creeks", "modern", "mangrove species and dominance", "modern stands", "see README"),
 ("S10", "GBIF occurrence records", "Woody plant records, Sanjay Gandhi National Park", "accessed 2026", "ecological inference", "GBIF.org", "https://www.gbif.org", "Salsette hills", "modern", "hill forest species ranking (data/ecology/sgnp_woody_ranking.csv)", "modern analogue", "GBIF.org occurrence download (see data/raw/gbif)"),
 ("S11", "This project", "Rule-based 1640 surface reconstruction (scripts/03_build_layers.py)", "2026", "scholarly reconstruction", "this package", "scripts/03_build_layers.py", "selectable area", "c.1640 (configuration valid 1600-1700)", "land/water split (5 m threshold, documented island channels, 1812/1954 coasts); shore type rules (exposure, fetch, headland shape)", "model, not survey; see README", "bombay-islands project (2026)"),
 ("S12", "This project", "Vegetation height and porosity estimates", "2026", "visual inference", "this package", "", "selectable area", "c.1640", "canopy heights, porosity, seasonality per landcover class", "generic estimates for the vegetation types, not measured", "bombay-islands project (2026)"),
 ("S13", "Wikipedia contributors", "Articles on individual landmarks (construction dates)", "accessed 2026", "scholarly reconstruction", "Wikipedia", "https://en.wikipedia.org", "landmarks", "construction dates", "foundation/construction dates of forts, churches, shrines", "tertiary summaries; to be verified against primary sources in stage 2", "see landmark_evidence.claim"),
], columns=["source_id", "author_or_creator", "title", "publication_date", "source_type", "archive_or_publisher", "URL_or_file",
            "geographic_relevance", "temporal_relevance", "information_extracted", "limitations", "citation"])
SRC.to_csv(H + "sources.csv", index=False)

# ---------------------------------------------------------------- surface_1640
# habitat classes (03_build_layers.py) -> 1640 surface semantics
FETCH_CREEK = 1500
cls = HAB.astype("int16")
creek = (cls == 2) & (FETCH <= FETCH_CREEK)
dry = np.isin(cls, (7, 8, 9, 10))
near_dry = ndi.distance_transform_edt(~dry) * 30 <= 150
key = np.zeros_like(cls)
key[cls == 1] = 1; key[(cls == 2) & ~creek] = 2; key[creek] = 3
key[cls == 3] = 4; key[(cls == 4) & ~near_dry] = 5; key[(cls == 4) & near_dry] = 6
key[cls == 5] = 7; key[cls == 6] = 8
key[cls == 7] = 9; key[cls == 8] = 10; key[np.isin(cls, (9, 10))] = 11
SURF = {  # key: surface_class, shore_type, tide_relation, substrate, z_low, z_best, z_high (m, EGM2008 ~ mean sea level)
 1: ("permanent_water", "unknown", "normally_submerged", "sea floor (unknown)", -10.0, -4.0, -1.0),
 2: ("permanent_water", "unknown", "normally_submerged", "silt and sand", -5.0, -2.0, 0.0),
 3: ("river_or_creek", "creek_bank", "tidal_channel", "mud", -4.0, -1.0, 0.5),
 4: ("intertidal", "mangrove_edge", "exposed_at_low_tide", "mud", 0.0, 1.0, 2.0),
 5: ("intertidal", "mudflat", "exposed_at_low_tide", "mud and sandy mud", -1.5, 0.0, 1.5),
 6: ("intertidal", "salt_marsh", "exposed_at_low_tide", "mud", 0.5, 1.5, 2.5),
 7: ("intertidal", "sandy_beach", "exposed_at_low_tide", "sand", -1.5, 0.5, 2.0),
 8: ("intertidal", "rocky_basalt", "exposed_at_low_tide", "basalt", -1.5, 0.0, 1.5),
 9: ("dry_land", "dune", "above_high_water", "beach-ridge sand", None, None, None),
 10: ("dry_land", "unknown", "above_high_water", "alluvium and clay over basalt", None, None, None),
 11: ("dry_land", "unknown", "above_high_water", "basalt (thin soil)", None, None, None),
}
EVID = {1: ("strongly_inferred", "medium"), 2: ("strongly_inferred", "medium"), 3: ("plausible", "medium"),
        4: ("plausible", "medium"), 5: ("plausible", "medium"), 6: ("plausible", "low"), 7: ("plausible", "medium"),
        8: ("plausible", "medium"), 9: ("plausible", "low"), 10: ("strongly_inferred", "medium"), 11: ("strongly_inferred", "high")}
NOTE = {1: "Open sea or harbour beyond 1.5 km from land.",
        2: "Bays and harbour within 1.5 km of land.",
        3: "Calm creek water (mean fetch <= 1.5 km); includes the documented channels between the seven islands.",
        4: "Mangrove along calm creek banks (short fetch in all directions); modern surviving stands in calm water.",
        5: "Tidal mudflat in sheltered water.",
        6: "Upper mudflat within 150 m of dry land: salt marsh flooded by spring tides.",
        7: "Sand in bays on swell-exposed coasts, covered at high tide; named beaches and Back Bay.",
        8: "Basalt reef platform on swell-exposed headlands, dries at low tide.",
        9: "Sandy beach ridge behind an exposed shore (later palm groves).",
        10: "Low dry ground at or above the 5 m reconstruction threshold.",
        11: "Hills: >= 25 m or slope >= 8 deg."}
feats = []
for g, v in shapes(key.astype("int16"), mask=key > 0, transform=TR):
    k = int(v); sc, st, tr_, sub, zl, zb, zh = SURF[k]; ev, cf = EVID[k]
    feats.append(dict(surface_class=sc, shore_type=st, tide_relation=tr_, substrate=sub, valid_from=VF, valid_to=VT,
                      source_id="S11;S02;S03;S01", evidence_class=ev, confidence=cf, notes=NOTE[k],
                      z_low_m=zl, z_best_m=zb, z_high_m=zh, model_class=k, geometry=shape(g)))
surface = gpd.GeoDataFrame(feats, crs=CRS); surface.geometry = surface.geometry.buffer(0)
surface.insert(0, "surface_id", [f"SF{i:05d}" for i in range(1, len(surface) + 1)])

# ---------------------------------------------------------------- modern disturbances
osm = json.load(open("data/raw/osm_disturbance.json"))["elements"]
dist = []
def poly_of(e):
    if e["type"] == "way":
        pts = [(p["lon"], p["lat"]) for p in e.get("geometry", [])]
        return Polygon([T.transform(*p) for p in pts]) if len(pts) >= 4 else None
    rings = [m for m in e.get("members", []) if m.get("role") == "outer" and m.get("geometry")]
    ps = []
    for m in rings:
        pts = [T.transform(p["lon"], p["lat"]) for p in m["geometry"]]
        if len(pts) >= 4 and pts[0] == pts[-1]: ps.append(Polygon(pts))
    return unary_union(ps) if ps else None
for e in osm:
    t = e.get("tags", {}); g = poly_of(e)
    if g is None or g.is_empty: continue
    g = g.buffer(0)
    if g.area < 100: continue
    lu = t.get("landuse"); nm = t.get("name", "")
    if lu == "landfill": typ = "landfill"
    elif lu == "quarry": typ = "quarry"
    else: typ = "reservoir"
    dist.append(dict(disturbance_type=typ, name=nm, osm_id=f"{e['type']}/{e['id']}", geometry=g))
D = gpd.GeoDataFrame(dist, crs=CRS)
# reclamation fill: 1640 water/intertidal where today's bare-earth ground stands >= 3 m (above the natural intertidal)
wet1640 = np.isin(key, (1, 2, 3, 4, 5, 6, 7, 8))
fill = wet1640 & (RAW >= 3.0)
fill = ndi.binary_opening(fill, iterations=1)
rec = [dict(disturbance_type="reclamation_fill", name="", osm_id="", geometry=shape(g))
       for g, v in shapes(fill.astype("uint8"), mask=fill, transform=TR)]
D = pd.concat([D, gpd.GeoDataFrame(rec, crs=CRS)], ignore_index=True)
D = gpd.GeoDataFrame(D, crs=CRS); D.geometry = D.geometry.buffer(0)
D = D[~D.geometry.is_empty].reset_index(drop=True)
D.insert(0, "disturbance_id", [f"MD{i:04d}" for i in range(1, len(D) + 1)])

# ---------------------------------------------------------------- best-estimate terrain + corrections
BEST = RAW.copy()
corr = []
# (a) historical water/intertidal overrides today's ground (inside the historical model only)
zbest = np.full(key.shape, np.nan, "float32")
for k, (sc, st, tr_, sub, zl, zb, zh) in SURF.items():
    if zb is not None: zbest[key == k] = zb
ov = ~np.isnan(zbest) & (RAW != NOD)
BEST[ov] = zbest[ov]
for g, v in shapes(np.where(ov, key, 0).astype("int16"), mask=ov, transform=TR):
    k = int(v); sc, st, tr_, sub, zl, zb, zh = SURF[k]
    corr.append(dict(correction_type="historical_surface_override", applies_to=f"{sc}/{st}", replacement_method="constant by 1640 surface class",
                     historical_z_low=zl, historical_z_best=zb, historical_z_high=zh, source_id="S11",
                     evidence_class="plausible", confidence="medium",
                     notes="1640 water/intertidal surface replaces modern ground (reclamation, bunds, fill). Values are nominal tidal-surface heights relative to mean sea level (Mumbai spring range ~4.5 m), not bathymetry.",
                     geometry=shape(g)))
# (b) disturbances on 1640 dry land
dry_model = np.isin(key, (9, 10, 11))
D["modern_surface_problem"] = ""; D["historical_surface_rule"] = ""; D["historical_z_low"] = np.nan
D["historical_z_best"] = np.nan; D["historical_z_high"] = np.nan; D["replacement_method"] = ""
D["source_id"] = "S04;S01"; D["evidence_class"] = "plausible"; D["confidence"] = "low"; D["notes"] = ""
for i, r in D.iterrows():
    m = rasterize([(r.geometry, 1)], out_shape=RAW.shape, transform=TR, fill=0, all_touched=False).astype(bool)
    if not m.any():
        m = rasterize([(r.geometry, 1)], out_shape=RAW.shape, transform=TR, fill=0, all_touched=True).astype(bool)
    on_wet = (m & wet1640).sum(); on_dry = (m & dry_model).sum(); outside = (m & ~INSIDE).sum()
    z = RAW[m & (RAW != NOD)]; zmod = float(np.median(z)) if z.size else np.nan
    t = r.disturbance_type
    if t == "reclamation_fill":
        D.loc[i, ["modern_surface_problem", "historical_surface_rule", "replacement_method"]] = [
            f"modern fill / embankment, median {zmod:.1f} m", "1640 water or intertidal surface", "historical_surface_override (see terrain_corrections)"]
        zz = zbest[m]; zz = zz[~np.isnan(zz)]
        D.loc[i, ["historical_z_low", "historical_z_best", "historical_z_high"]] = [-2.0, float(np.median(zz)) if zz.size else 0.0, 2.5]
        D.loc[i, ["source_id", "evidence_class", "confidence", "notes"]] = ["S11;S02;S03;S01", "strongly_inferred", "medium",
            "Ground >= 3 m today inside the reconstructed 1640 water/intertidal area."]
    elif t == "landfill":
        if on_wet >= on_dry:
            D.loc[i, ["modern_surface_problem", "historical_surface_rule", "replacement_method", "notes"]] = [
                f"landfill mound, median {zmod:.1f} m", "1640 water or intertidal surface (marsh/mudflat)", "historical_surface_override (see terrain_corrections)",
                "Landfill placed on former tidal marsh."]
            D.loc[i, ["historical_z_low", "historical_z_best", "historical_z_high"]] = [-0.5, 1.0, 2.5]
        elif outside > on_dry:
            D.loc[i, ["modern_surface_problem", "historical_surface_rule", "replacement_method", "notes"]] = [
                f"landfill mound, median {zmod:.1f} m", "outside the historical surface model", "retained_uncertain",
                "Outside the reconstructed area: raw FABDEM retained. Flag for any view that can see it."]
        else:
            ring = rasterize([(r.geometry.buffer(300).difference(r.geometry.buffer(60)), 1)], out_shape=RAW.shape, transform=TR, fill=0).astype(bool)
            zr = RAW[ring & (RAW != NOD)]
            zl, zb, zh = (float(np.percentile(zr, 10)), float(np.median(zr)), float(np.percentile(zr, 90))) if zr.size else (np.nan,) * 3
            sel = m & dry_model & (RAW != NOD)
            BEST[sel] = np.minimum(BEST[sel], zb)
            D.loc[i, ["modern_surface_problem", "historical_surface_rule", "replacement_method", "notes"]] = [
                f"landfill mound, median {zmod:.1f} m", "surrounding natural ground", "ring_median_cap",
                "Capped at the median of the 60-300 m ring of surrounding ground."]
            D.loc[i, ["historical_z_low", "historical_z_best", "historical_z_high"]] = [zl, zb, zh]
            corr.append(dict(correction_type="landfill_cap", applies_to=r.disturbance_id, replacement_method="ring_median_cap",
                             historical_z_low=zl, historical_z_best=zb, historical_z_high=zh, source_id="S04;S01",
                             evidence_class="plausible", confidence="low", notes=f"OSM landfill {r.osm_id} {r['name']}".strip(),
                             geometry=r.geometry))
    elif t == "quarry":
        D.loc[i, ["modern_surface_problem", "historical_surface_rule", "replacement_method", "notes"]] = [
            f"quarried ground, median {zmod:.1f} m", "pre-quarry hill surface (unknown, higher)", "retained_uncertain",
            "Raw FABDEM retained. The 1640 surface was higher by an unknown amount; treat as a minimum. historical_z_low = modern median."]
        D.loc[i, "historical_z_low"] = zmod
    else:  # reservoir
        D.loc[i, ["modern_surface_problem", "historical_surface_rule", "replacement_method", "notes"]] = [
            f"reservoir or tank water surface, {zmod:.1f} m", "pre-dam valley floor and stream (unknown, lower)", "retained_uncertain",
            "Raw FABDEM water surface retained. Vihar (dammed 1860), Tulsi (1879) and Powai (1891) did not exist in 1640; the valley floor was lower by an unknown depth. historical_z_high = modern surface. Small tanks may be older."]
        D.loc[i, "historical_z_high"] = zmod
# (c) NoData: corners outside the source tile grid stay NoData (outside the DEM footprint); interior holes filled
holes = (BEST == NOD)
lab, n = ndi.label(holes); border = np.unique(np.r_[lab[0], lab[-1], lab[:, 0], lab[:, -1]])
interior = holes & ~np.isin(lab, border)
if interior.any():
    idx = ndi.distance_transform_edt(interior, return_distances=False, return_indices=True)
    BEST[interior] = BEST[tuple(idx)][interior]
    for g, v in shapes(interior.astype("uint8"), mask=interior, transform=TR):
        corr.append(dict(correction_type="nodata_fill", applies_to="interior NoData", replacement_method="nearest valid cell",
                         historical_z_low=None, historical_z_best=None, historical_z_high=None, source_id="S01",
                         evidence_class="plausible", confidence="medium", notes="Interior NoData hole filled", geometry=shape(g)))
print("interior nodata cells filled:", int(interior.sum()))
C = gpd.GeoDataFrame(corr, crs=CRS); C.geometry = C.geometry.buffer(0)
C.insert(0, "correction_id", [f"TC{i:05d}" for i in range(1, len(C) + 1)])
p = raw_ds.profile | dict(compress="deflate", predictor=3, tiled=True, blockxsize=512, blockysize=512)
with rasterio.open(H + "terrain_1640_best_estimate.tif", "w", **p) as o:
    o.write(BEST.astype("float32"), 1)
    o.update_tags(1, UNITS="metre", VERTICAL_DATUM="EGM2008 geoid (as FABDEM v1-2)", DERIVED_FROM="fabdem_raw_regional.tif",
                  CORRECTIONS="see bombay_1640.gpkg layer terrain_corrections")

# ---------------------------------------------------------------- landcover_1640
LC = {  # community -> primary, secondary, substrate, canopy_mean, canopy_max, density, porosity, seasonality, notes
 "Seaward mangrove fringe": ("mangrove", "pioneer_fringe", "soft mud", 3, 6, "medium", "broken", "evergreen", "Low grey-green Avicennia/Sonneratia with pencil roots in mud; water visible at high tide."),
 "Inner mangrove forest": ("mangrove", "inner_forest", "firm mud", 6, 12, "high", "dense", "evergreen", "Closed dark-green mangrove with stilt roots (Rhizophora) and sea holly understorey."),
 "Upper salt marsh": ("salt_marsh", None, "mud", 0.4, 1.2, "medium", "open", "green in monsoon, red-brown succulents in dry season", "Grasses and succulents (Porteresia, Salicornia, Suaeda)."),
 "Open tidal mudflat": ("mudflat", None, "mud and sandy mud", 0, 0, "none", "open", "none", "Bare mud at low tide, water at high tide; shorebirds."),
 "Beach & dune strand": ("beach_and_dune", None, "sand", 0.3, 10, "low", "open", "creepers green after monsoon", "Sand with goat's-foot creeper and spinifex; occasional undi, bhendi, screw-pine behind the dunes."),
 "Rocky basalt foreshore": ("rocky_foreshore", None, "basalt", 0, 0, "none", "open", "none", "Black wave-cut basalt with seaweed and oyster beds."),
 "Coconut & brab palm oarts": ("coconut_palmyra_grove", "orchard_or_village_garden", "beach-ridge sand", 14, 25, "medium", "broken", "evergreen", "Tall coconut and brab palms over plantain and jackfruit; trunks see-through at eye level."),
 "Rice lands": ("rice_field", "dry_crop", "alluvium and clay", 0.8, 1.2, "seasonal", "open", "green paddy Jun-Oct; stubble/fallow or pulses in dry season", "Bunded paddy with babul and bor on the bunds; scattered brab palms."),
 "Village gardens & orchards": ("orchard_or_village_garden", "settlement", "alluvium", 10, 25, "medium", "broken", "mostly evergreen", "Mango, tamarind, banyan, pipal, jambul around houses; individual large crowns."),
 "Hill scrub & dry woodland": ("scrub", "hill_woodland", "basalt (thin soil)", 4, 10, "low", "sparse", "leafless/brown in dry season", "Open scrub with scattered trees and bare rock (Wales 1791-92)."),
 "Lower-slope mixed deciduous woodland": ("hill_woodland", "moist_deciduous_forest", "basalt with red soil", 10, 20, "medium", "broken", "partly leafless Feb-May", "Mixed deciduous woodland: ain, bondara, palas, karaya, bamboo."),
 "Moist deciduous teak forest": ("moist_deciduous_forest", None, "basalt with red soil", 18, 30, "high", "dense", "teak leafless Feb-May; closed and dense in monsoon", "Teak-dominated closed forest on the Salsette and Trombay hills."),
}
pc = gpd.read_file("data/derived/ecology.gpkg", layer="plant_communities")
csv = pd.read_csv("data/ecology/plant_communities.csv")
rows = []
for _, r in pc.iterrows():
    pr, se, sub, cm, cx, dn, po, sea, vn = LC[r.community]
    geoms = list(r.geometry.geoms) if r.geometry.geom_type == "MultiPolygon" else [r.geometry]
    for g in geoms:
        rows.append(dict(primary_class=pr, secondary_class=se, soil_or_substrate=sub, crop_or_species=r.species,
                         canopy_mean_m=cm, canopy_max_m=cx, vegetation_density=dn, porosity=po, seasonality=sea,
                         valid_from=VF, valid_to=VT, source_id="S11;S05;S06;S07;S09;S10;S12",
                         evidence_class="plausible", confidence="low" if pr in ("scrub", "hill_woodland") else "medium",
                         visual_notes=vn, community=r.community, community_sources=r.sources, geometry=g))
lc = gpd.GeoDataFrame(rows, crs=pc.crs).to_crs(CRS); lc.geometry = lc.geometry.buffer(0)
lc = lc[~lc.geometry.is_empty]
lc.insert(0, "cover_id", [f"LC{i:05d}" for i in range(1, len(lc) + 1)])

# ---------------------------------------------------------------- hydrology_1640
rv = gpd.read_file("data/derived/bombay_islands.gpkg", layer="rivers").to_crs(CRS)
wetpoly = unary_union([g for g, k in zip(surface.geometry, surface.model_class) if k in (1, 2, 3, 4, 5, 6, 7, 8)])
hy = []
for _, r in rv.iterrows():
    g = r.geometry
    if g is None or g.is_empty: continue
    parts = list(g.geoms) if g.geom_type == "MultiLineString" else [g]
    for gg in parts:
        tidal = "partly" if gg.intersects(wetpoly) else "no"
        hy.append(dict(name=r["name"] if isinstance(r["name"], str) else None, hydro_type=r.kind, tidal=tidal,
                       perennial="yes" if r.kind == "river" else "seasonal (assumed)",
                       approximate_width_m=12.0 if r.kind == "river" else 4.0,
                       water_character="tidal and brackish in its lower reach" if tidal == "partly" else "fresh, monsoon-fed",
                       valid_from=VF, valid_to=VT, source_id="S04;S03", evidence_class="plausible", confidence="low",
                       notes="Modern (partly channelised) OSM course; the 1640 course may differ, especially in the lowlands.",
                       geometry=gg))
hydro = gpd.GeoDataFrame(hy, crs=CRS); hydro.insert(0, "hydro_id", [f"HY{i:05d}" for i in range(1, len(hydro) + 1)])
hydro_areas = surface[surface.surface_class == "river_or_creek"][["geometry"]].copy()
hydro_areas["hydro_type"] = "tidal_creek"; hydro_areas["tidal"] = "yes"; hydro_areas["perennial"] = "yes"
hydro_areas["water_character"] = "saline tidal creek"; hydro_areas["valid_from"] = VF; hydro_areas["valid_to"] = VT
hydro_areas["source_id"] = "S11;S03"; hydro_areas["evidence_class"] = "plausible"; hydro_areas["confidence"] = "medium"
hydro_areas.insert(0, "hydro_id", [f"HA{i:05d}" for i in range(1, len(hydro_areas) + 1)])

# ---------------------------------------------------------------- settlements: evidence (84 points) + empty model
v = gpd.read_file("data/derived/ecology.gpkg", layer="villages").to_crs(CRS)
SMAP = {"Dickinson survey 1812-16": ("S02", 1812), "Sheppard, Bombay Place-Names (1917)": ("S07", 1917),
        "OpenStreetMap (gaothan / koliwada / village core)": ("S04", None)}
se = []
for i, r in v.reset_index(drop=True).iterrows():
    sid, yr = SMAP[r.source]
    se.append(dict(evidence_id=f"SE{i + 1:04d}", settlement_id=f"ST{i + 1:04d}", name=r["name"], alternate_names=None,
                   source_id=sid, earliest_record_in_package=yr,
                   what_source_establishes=("Village name and position on the 1812-16 survey" if sid == "S02" else
                                             "Place-name and its history (1917)" if sid == "S07" else
                                             "Modern gaothan / koliwada / village core of this name (position of the historic core)"),
                   presence_1640="unresearched", evidence_class="documented" if sid == "S02" else "plausible",
                   confidence="medium" if sid == "S02" else "low", notes=r.note, geometry=r.geometry))
sev = gpd.GeoDataFrame(se, crs=CRS)
smodel = sev[["settlement_id", "name", "geometry"]].copy()
for f in ("alternate_names", "community", "settlement_pattern", "building_density", "primary_material", "secondary_material",
          "roof_material", "principal_occupations", "visual_notes"):
    smodel[f] = None
for f in ("population_low", "population_central", "population_high", "household_size", "estimated_houses",
          "typical_height_m", "maximum_height_m"):
    smodel[f] = np.nan
smodel["valid_from"] = np.nan; smodel["valid_to"] = np.nan
smodel["evidence_ids"] = sev.evidence_id; smodel["source_id"] = sev.source_id
smodel["evidence_class"] = "speculative"; smodel["confidence"] = "unresearched"
smodel["model_status"] = "point_only_stage1 (polygons, population and houses to be researched in stage 2)"

# ---------------------------------------------------------------- landmarks: evidence + 1640 model
lm = gpd.read_file("data/derived/bombay_islands.gpkg", layer="landmarks").to_crs(CRS)
P = {n: g for n, g in zip(lm.name, lm.geometry)}
def ll(lon, lat): return Point(*T.transform(lon, lat))
L = [  # landmark_id, name, alt, type, status_1640, built/claim, geometry, evidence_class, confidence, note, negative
 ("LM01", "Castella de Aguada (Bandra Fort)", "Bandra Fort", "fort", "probably_present_1640", "Portuguese watch-fort, built 1640 (Wikipedia; Gazetteer 1909)", P["Bandra (Castella de Aguada)"], "strongly_inferred", "medium",
  "Construction year 1640 is the commonly cited date; it may have been incomplete in 1640.", "Not the later restored ruin with modern promenade and amphitheatre."),
 ("LM02", "Mount Mary chapel", "Basilica of Our Lady of the Mount", "chapel", "uncertain_1640", "Tradition: first chapel built by Portuguese Jesuits in 1640; rebuilt 1761 and 1904", ll(72.8226, 19.0466), "plausible", "low",
  "Position = present basilica. The 1640 building, if present, was a small chapel.", "Not the 1904 neo-Gothic basilica with twin spires."),
 ("LM03", "St Andrew's Church, Bandra", "", "church", "probably_present_1640", "Founded by Jesuits 1575 (Wikipedia; Gazetteer 1909)", ll(72.82467, 19.05507), "strongly_inferred", "medium",
  "Present building is a 19th-c. reconstruction on the old site.", "Not the present 19th-century facade."),
 ("LM04", "Mahim fort (earlier fortified site)", "Mahim Fort", "fort", "uncertain_1640", "Surviving fort usually dated to the English (1680s); Mahim was a fortified Portuguese/earlier stronghold before that", P["Mahim Fort"], "plausible", "low",
  "Distinguish the earlier fortified post from the surviving British-period fort. Do not treat as absent without research.", "Not the surviving British-period ramparts in their present form."),
 ("LM05", "Garcia da Orta's manor house (Portuguese manor of Bombaim)", "Quinta / Great House", "manor_house", "probably_present_1640", "Portuguese manor house, 16th c.; enclosed by the English in Bombay Castle after 1665", P["Bombay Castle gate"], "strongly_inferred", "medium",
  "Position taken from the later Bombay Castle; the manor stood within its footprint.", "Not Bombay Castle's British bastions, walls or gate."),
 ("LM06", "Bombay Castle (British fortification)", "", "fort", "absent_not_yet_built", "British fortification of the manor house after 1665", P["Bombay Castle gate"], "documented", "high", "", "Do not render in 1640."),
 ("LM07", "Sion Fort", "", "fort", "absent_not_yet_built", "Built by the English c.1669-77", P["Sion Fort"], "strongly_inferred", "medium", "", "Do not render in 1640."),
 ("LM08", "Worli Fort", "", "fort", "absent_not_yet_built", "Built by the English c.1675", P["Worli Fort"], "strongly_inferred", "medium", "", "Do not render in 1640."),
 ("LM09", "Sewri Fort", "", "fort", "absent_not_yet_built", "Built by the English c.1680", P["Sewri Fort"], "strongly_inferred", "medium", "", "Do not render in 1640."),
 ("LM10", "Afghan Church", "St John the Evangelist", "church", "absent_not_yet_built", "Built 1847-58", P["Afghan Church"], "documented", "high", "", "Do not render in 1640."),
 ("LM11", "St Thomas Cathedral", "", "church", "absent_not_yet_built", "Opened 1718", P["St Thomas Cathedral"], "documented", "high", "", "Do not render in 1640."),
 ("LM12", "Haji Ali Dargah", "", "dargah", "uncertain_1640", "Tradition dates the saint to the 15th c.; present structure much later", P["Haji Ali"], "plausible", "low", "", "Not the present white dargah and causeway."),
 ("LM13", "Mumbadevi shrine", "", "temple", "uncertain_1640", "Earlier shrine near Bori Bunder; present temple relocated c.1737", P["Mumbadevi Temple"], "plausible", "low",
  "Point is the modern temple site, not the earlier shrine site.", "Not the present Kalbadevi temple building."),
 ("LM14", "Banganga Tank", "", "tank", "probably_present_1640", "Tradition: built 1127 (Silhara); rebuilt 1715", P["Banganga Tank"], "plausible", "low", "", "Not the 1715 stepped tank with surrounding temples."),
 ("LM15", "Walkeshwar Temple", "", "temple", "uncertain_1640", "Older temple reportedly destroyed in the Portuguese period; rebuilt 1715", P["Walkeshwar Temple"], "plausible", "low", "", "Not the 1715 temple."),
 ("LM16", "Kanheri Caves", "", "rock_cut_monastery", "confirmed_present_1640", "Buddhist rock-cut caves, 1st c. BCE to 10th c. CE", P["Kanheri Caves"], "documented", "high", "Abandoned monastery cut into the hill; visible as dark openings in the cliff.", ""),
 ("LM17", "Jogeshwari Caves", "", "rock_cut_temple", "confirmed_present_1640", "Rock-cut cave temple, 6th c. CE", P["Jogeshwari Caves"], "documented", "high", "Below ground level; not visible at a distance.", ""),
 ("LM18", "Elephanta Caves (Gharapuri)", "", "rock_cut_temple", "confirmed_present_1640", "Rock-cut cave temples, 5th-7th c. CE", P["Gharapuri"], "documented", "high", "Point is the island hill; caves on its western hill.", ""),
 ("LM19", "St Michael's Church, Mahim", "", "church", "unresearched", "Reported Portuguese foundation 1534; rebuilt later", ll(72.8405, 19.0345), "plausible", "low", "Position approximate (+/- 200 m).", "Not the modern building."),
 ("LM20", "Makhdoom Ali Mahimi dargah, Mahim", "", "dargah", "unresearched", "Saint died 1431; shrine dated to the 15th c. in tradition", ll(72.8403, 19.0390), "plausible", "low", "Position approximate (+/- 200 m).", "Not the present structure."),
]
lev = gpd.GeoDataFrame([dict(evidence_id=f"LE{i + 1:02d}", landmark_id=a[0], name=a[1], claim=a[5], source_id="S13;S08",
                             evidence_class=a[7], confidence=a[8], notes=a[9], geometry=a[6]) for i, a in enumerate(L)], crs=CRS)
lmod = []
for i, a in enumerate(L):
    x, y = a[6].x, a[6].y; r_, c_ = raw_ds.index(x, y)
    lmod.append(dict(landmark_id=a[0], name=a[1], alternate_names=a[2] or None, landmark_type=a[3], status_in_1640=a[4],
                     valid_from=None, valid_to=None, base_elevation_m=float(round(RAW[r_, c_], 1)),
                     height_low_m=None, height_best_m=None, height_high_m=None, footprint_length_m=None, footprint_width_m=None,
                     orientation_deg=None, wall_material=None, roof_material=None, roof_form=None, colour_or_finish=None,
                     condition_in_1640=None, visibility_priority="high" if a[4] in ("confirmed_present_1640", "probably_present_1640") else "low",
                     evidence_ids=f"LE{i + 1:02d}", source_id="S13;S08", evidence_class=a[7], confidence=a[8],
                     visual_description=None, negative_constraints=a[10] or None, geometry=a[6]))
lmodel = gpd.GeoDataFrame(lmod, crs=CRS)

# ---------------------------------------------------------------- routes (empty, schema only)
route_cols = dict(route_id=str, route_type=str, name=str, width_m=float, surface=str, seasonal=str, destination_notes=str,
                  valid_from=float, valid_to=float, source_id=str, evidence_class=str, confidence=str, evidence_ids=str)
def empty(cols): return gpd.GeoDataFrame({k: pd.Series(dtype=t) for k, t in cols.items()}, geometry=gpd.GeoSeries([], crs=CRS))
rev = empty(dict(evidence_id=str, route_id=str, claim=str, source_id=str, evidence_class=str, confidence=str, notes=str))
rmodel = empty(route_cols)

# ---------------------------------------------------------------- historical areas (research zones)
ZONES = [("HA01", "Gorai-Manori", (72.775, 19.195, 72.835, 19.29)),
         ("HA02", "Madh-Marve-Versova", (72.77, 19.125, 72.83, 19.195)),
         ("HA03", "Juhu-Khar-Bandra-Pali", (72.81, 19.035, 72.85, 19.125)),
         ("HA04", "Mahim-Dharavi-Mithi-Sion", (72.835, 19.025, 72.885, 19.075)),
         ("HA05", "Central and northern Salsette hills", (72.85, 19.125, 72.96, 19.30)),
         ("HA06", "Eastern Salsette and Thane creeks", (72.92, 19.075, 73.00, 19.30)),
         ("HA07", "Worli-Parel-Mazagaon", (72.81, 18.955, 72.865, 19.025)),
         ("HA08", "Bombay Island-Back Bay-Colaba", (72.79, 18.885, 72.85, 18.975)),
         ("HA09", "Trombay-Chembur", (72.885, 19.0, 72.98, 19.075)),
         ("HA10", "Harbour islands", (72.89, 18.88, 73.0, 18.995))]
ha = gpd.GeoDataFrame([dict(area_id=a, area_name=n, summary=None, research_status="stage1_zone_defined",
                            source_notes="Rough rectangle around the named places; a research zone, not a historical boundary.",
                            geometry=Polygon([T.transform(*p) for p in [(b[0], b[1]), (b[2], b[1]), (b[2], b[3]), (b[0], b[3])]]))
                       for a, n, b in ZONES], crs=CRS)

# ---------------------------------------------------------------- bearings, viewpoints
def true_bearing(p, q):     # true-north bearing from p to q (both UTM): via geographic azimuth
    from pyproj import Geod
    lo1, la1 = Ti.transform(p.x, p.y); lo2, la2 = Ti.transform(q.x, q.y)
    return (Geod(ellps="WGS84").inv(lo1, la1, lo2, la2)[0] + 360) % 360
PR = Proj(32643)
def conv(x, y):
    lo, la = Ti.transform(x, y); return PR.get_factors(lo, la).meridian_convergence
mm = ll(72.8226, 19.0466); pali = P["Pali Hill"]; trombay = P["Neat's Tongue"]; lands_end = ll(72.8185, 19.0430)
b1 = true_bearing(mm, trombay); b2 = true_bearing(mm, pali); b3a = true_bearing(pali, mm); b3b = true_bearing(pali, lands_end)
b3 = (b3a + b3b) / 2
VP = [("VP01", "Mount Mary looking ESE across Mahim toward Trombay", mm, b1, "Centred on the Trombay summit (Neat's Tongue)."),
      ("VP02", "Mount Mary looking north toward Pali Hill, Juhu and Versova", mm, b2, "Centred on Pali Hill summit point (OSM)."),
      ("VP03", "Pali Hill looking S/SW toward Mount Mary and Land's End", pali, b3,
       f"Bisects Mount Mary ({b3a:.1f} deg) and Land's End ({b3b:.1f} deg).")]
vps = []
for vid, nm, g, b, note in VP:
    r_, c_ = raw_ds.index(g.x, g.y)
    vps.append(dict(viewpoint_id=vid, name=nm, ground_elevation_m=float(round(BEST[r_, c_], 1)),
                    ground_elevation_raw_m=float(round(RAW[r_, c_], 1)), eye_height_m=1.65, bearing_deg=round(b, 1),
                    bearing_reference="true north", grid_convergence_deg=round(conv(g.x, g.y), 3),
                    horizontal_fov_deg=60.0, pitch_deg=0.0, maximum_distance_km=60.0, intended_aspect_ratio="3:2",
                    notes=note + " Position = documented landmark coordinate, not moved for visibility. 30 m DEM may under-read small summits (see terrain_validation_points).",
                    geometry=g))
vpg = gpd.GeoDataFrame(vps, crs=CRS)

# ---------------------------------------------------------------- terrain validation points
TV = [("Mount Mary (basilica)", mm, None, None), ("Pali Hill", pali, 26.0, "S04 (OSM ele)"),
      ("Land's End / Bandra headland", lands_end, None, None), ("Sion Hill (Sion Fort)", P["Sion Fort"], None, None),
      ("Worli (Worli Fort hill)", P["Worli Fort"], None, None), ("Malabar ridge, highest ground", P["Malabar ridge, highest ground"], 59.0, "S04 (OSM ele)"),
      ("Malabar Point", P["Malabar Point"], None, None), ("Antop Hill", P["Antop Hill"], None, None),
      ("Neat's Tongue (Trombay summit)", trombay, 300.0, "S04 (OSM ele)"), ("Gilbert Hill", P["Gilbert Hill"], 19.0, "S04 (OSM ele)"),
      ("Mount Poinsur", P["Mount Poinsur"], 23.0, "S04 (OSM ele)"), ("Godrej Hill", P["Godrej Hill"], 77.0, "S04 (OSM ele)"),
      ("Cannon hill", P["Cannon hill"], 123.0, "S04 (OSM ele)"), ("Gharapuri (Elephanta)", P["Gharapuri"], 155.0, "S04 (OSM ele)"),
      ("Mulund Peak", P["Mulund Peak"], 305.0, "S04 (OSM ele)"), ("Jambulmal", P["Jambulmal"], 480.0, "S04 (OSM ele)"),
      ("Mama Bhanja", P["Mama Bhanja"], 386.0, "S04 (OSM ele)"), ("Hanuman Tekdi", P["Hanuman Tekdi"], 150.0, "S04 (OSM ele)"),
      ("Cyprus Hills", P["Cyprus Hills"], 84.0, "S04 (OSM ele)")]
tvp = []
for i, (nm, g, ref, rs) in enumerate(TV):
    r_, c_ = raw_ds.index(g.x, g.y); z = float(RAW[r_, c_])
    win = RAW[max(r_ - 3, 0):r_ + 4, max(c_ - 3, 0):c_ + 4]; zmax = float(win.max())
    tvp.append(dict(point_id=f"TV{i + 1:02d}", name=nm, raw_dem_z_m=round(z, 1), raw_dem_max_within_100m=round(zmax, 1),
                    best_estimate_z_m=round(float(BEST[r_, c_]), 1), reference_z_m=ref, reference_source=rs,
                    difference_m=round(zmax - ref, 1) if ref is not None else None,
                    correction_applied="none",
                    notes=("OSM 'ele' tags are crowd-sourced and may be wrong; no independent survey height available yet. "
                           "Small hills are smoothed in a 30 m DEM; no correction applied without a survey height." if ref is not None else
                           "No reference height in the package yet; 30 m DEM may smooth this small landform."),
                    geometry=g))
tv = gpd.GeoDataFrame(tvp, crs=CRS)

# ---------------------------------------------------------------- DEM footprint
valid = RAW != NOD
fp = unary_union([shape(g) for g, v in shapes(valid.astype("uint8"), mask=valid, transform=TR)])
fpg = gpd.GeoDataFrame([dict(name="fabdem_raw_regional valid-data footprint", geometry=fp)], crs=CRS)
fpg.to_file(H + "validation/dem_footprint.geojson", driver="GeoJSON")
sel = gpd.GeoDataFrame([dict(name="selectable historical area (72.76-73.00E, 18.88-19.32N)",
                             geometry=Polygon([T.transform(*p) for p in [(72.76, 18.88), (73.0, 18.88), (73.0, 19.32), (72.76, 19.32)]]))], crs=CRS)

# ---------------------------------------------------------------- write gpkg
print("writing", GP)
write(surface, "surface_1640"); write(lc, "landcover_1640")
write(hydro, "hydrology_1640"); write(hydro_areas, "hydrology_1640_areas")
write(sev, "settlement_evidence"); write(smodel, "settlement_model_1640")
write(lev, "landmark_evidence"); write(lmodel, "landmark_model_1640")
write(rev, "route_evidence", "LineString"); write(rmodel, "route_model_1640", "LineString")
write(ha, "historical_areas_1640"); write(vpg, "test_viewpoints")
write(D, "modern_disturbance"); write(C, "terrain_corrections"); write(tv, "terrain_validation_points")
write(fpg, "dem_footprint"); write(sel, "selectable_area")

# ---------------------------------------------------------------- profiles
R_E = 6371008.8
def profile(vp, name, out):
    b = vp.bearing_deg; g = vp.geometry
    gb = b - vp.grid_convergence_deg      # grid bearing for stepping in UTM (see README: grid = true - convergence)
    rows = []; d = 0.0
    while d <= 60000:
        x = g.x + d * math.sin(math.radians(gb)); y = g.y + d * math.cos(math.radians(gb))
        r_, c_ = raw_ds.index(x, y)
        if not (0 <= r_ < Hh and 0 <= c_ < Ww) or RAW[r_, c_] == NOD: break
        zr = float(RAW[r_, c_]); zb = float(BEST[r_, c_]); k = int(key[r_, c_])
        pt = Point(x, y); dids = ";".join(D[D.intersects(pt)].disturbance_id) if k or True else ""
        rows.append(dict(distance_m=round(d, 1), easting=round(x, 1), northing=round(y, 1), terrain_elevation_m=round(zb, 2),
                         raw_fabdem_m=round(zr, 2), corrected_m=round(zb, 2), correction_m=round(zb - zr, 2),
                         surface_class_1640=SURF[k][0] if k else "outside_historical_model",
                         curvature_drop_geometric_m=round(d * d / (2 * R_E), 2),
                         curvature_drop_refracted_7_6_m=round(d * d / (2 * R_E * 7 / 6), 2),
                         disturbance_ids=dids))
        d += 30.0
    df = pd.DataFrame(rows); df.to_csv(H + f"validation/{out}", index=False); return df
P1 = profile(vpg.iloc[0], "east", "mount_mary_east_profile.csv")
P2 = profile(vpg.iloc[1], "north", "mount_mary_north_profile.csv")
P3 = profile(vpg.iloc[2], "south", "pali_hill_south_profile.csv")
def diag(df, vp, skip_m=0.0, note=""):
    eye = vp.ground_elevation_m + vp.eye_height_m
    m = df.distance_m.values > max(skip_m, 1.0)
    d = df.distance_m.values[m]; zt = df.terrain_elevation_m.values[m]; z = zt - df.curvature_drop_refracted_7_6_m.values[m]
    ang = np.degrees(np.arctan2(z - eye, d)); run = np.maximum.accumulate(ang); vis = ang >= run - 1e-9
    i_hz = int(np.argmax(ang)); i_mx = int(np.argmax(zt))
    return dict(viewpoint=vp.viewpoint_id, bearing_true=vp.bearing_deg, near_field_excluded_m=skip_m, eye_elevation_m=round(eye, 2),
                profile_length_km=round(df.distance_m.max() / 1000, 1),
                end_reason="60 km reached" if df.distance_m.max() >= 59990 else "DEM footprint edge",
                max_terrain_m=round(zt[i_mx], 1), dist_of_max_km=round(d[i_mx] / 1000, 1),
                skyline_point_km=round(d[i_hz] / 1000, 2), skyline_terrain_m=round(zt[i_hz], 1),
                skyline_elev_angle_deg=round(ang[i_hz], 3), visible_fraction_of_samples=round(vis.mean(), 3), note=note)
dg = pd.DataFrame([
    diag(P1, vpg.iloc[0], 0, "documented coordinate as is"),
    diag(P1, vpg.iloc[0], 150, "first 150 m ignored (DEM summit offset)"),
    diag(P2, vpg.iloc[1], 0, "documented coordinate as is"),
    diag(P2, vpg.iloc[1], 150, "first 150 m ignored (DEM summit offset)"),
    diag(P3, vpg.iloc[2], 0, "documented coordinate as is"),
    diag(P3, vpg.iloc[2], 150, "first 150 m ignored (DEM summit offset)")])
# does Pali Hill occlude the northward view from Mount Mary? compare the max elevation angle within Pali Hill's reach
# (0.15-2.5 km) with the angle to every sample beyond it
eye2 = vpg.iloc[1].ground_elevation_m + 1.65; dd = P2.distance_m.values; zz = P2.terrain_elevation_m.values - P2.curvature_drop_refracted_7_6_m.values
angs = np.degrees(np.arctan2(zz - eye2, np.maximum(dd, 1)))
near = (dd > 150) & (dd <= 2500); far = dd > 2500
pali_ang = angs[near].max(); hidden = (angs[far] < pali_ang).mean()
occl = pd.DataFrame([dict(test="Pali Hill as occluder on VP02 bearing", pali_zone_max_angle_deg=round(pali_ang, 3),
                          pali_zone_max_terrain_m=round(P2.terrain_elevation_m.values[near].max(), 1),
                          pali_zone_max_at_km=round(dd[near][np.argmax(angs[near])] / 1000, 2),
                          share_of_samples_beyond_2_5km_below_that_angle=round(hidden, 3))])
occl.to_csv(H + "validation/pali_hill_occlusion_check.csv", index=False); print(occl.to_string())
dg.to_csv(H + "validation/profile_diagnostics.csv", index=False); print(dg.to_string())
# disturbance intersections along profiles
inter = []
for nm, df in (("mount_mary_east", P1), ("mount_mary_north", P2), ("pali_hill_south", P3)):
    s = df[df.disturbance_ids != ""]
    for did, grp in s.groupby("disturbance_ids"):
        for dd in did.split(";"):
            r = D[D.disturbance_id == dd].iloc[0]
            inter.append(dict(profile=nm, disturbance_id=dd, disturbance_type=r.disturbance_type, name=r["name"],
                              from_m=grp.distance_m.min(), to_m=grp.distance_m.max(),
                              raw_median_m=round(grp.raw_fabdem_m.median(), 1), corrected_median_m=round(grp.corrected_m.median(), 1)))
pd.DataFrame(inter).to_csv(H + "validation/profile_disturbance_intersections.csv", index=False)
prof_pts = pd.concat([df.assign(profile=nm) for nm, df in (("mount_mary_east", P1), ("mount_mary_north", P2), ("pali_hill_south", P3))])
write(gpd.GeoDataFrame(prof_pts, geometry=gpd.points_from_xy(prof_pts.easting, prof_pts.northing), crs=CRS), "validation_profiles")
print("disturbances:", D.disturbance_type.value_counts().to_dict(), "| corrections:", C.correction_type.value_counts().to_dict())
print("viewpoints:\n", vpg.drop(columns="geometry").to_string())
print("validation points:\n", tv[["name", "raw_dem_z_m", "raw_dem_max_within_100m", "reference_z_m", "difference_m"]].to_string())
