"""Potential natural vegetation: the islands before people changed the land (same late-Holocene coastline).
Starts from the c.1660s habitat map and removes human land use:
  coconut & brab oarts (7)   -> littoral strand forest            (community 7)
  rice lands & villages (8)  -> seasonal freshwater marsh & wet grassland on low, flat, flood-prone ground
                                (below 7 m with slope < 2 deg, or below 10 m within 400 m of tidal ground) (8);
                                lowland mixed deciduous forest elsewhere (9)
  hill scrub (9)             -> dry deciduous hill forest on the seven islands (10);
                                lower-slope moist mixed deciduous forest on Salsette/Trombay (11)
  high forest (10)           -> moist deciduous teak forest (12)
  mangrove, salt marsh, mudflat, beach, rock unchanged (1-6). Salt pans and tanks never existed.
Writes data/derived/habitat_prehuman.tif (community ids 1-12, water 0) and layer plant_communities_prehuman
in data/derived/ecology.gpkg. Species: data/ecology/plant_communities_prehuman.csv."""
import numpy as np, pandas as pd, rasterio, geopandas as gpd
from rasterio.features import shapes
from scipy import ndimage as ndi
from shapely.geometry import shape

RES = 30.0
with rasterio.open("data/derived/habitat.tif") as s:
    hab, tr, prof = s.read(1), s.transform, s.profile
dem = rasterio.open("data/derived/dem_utm.tif").read(1)
reg = rasterio.open("data/derived/regions.tif").read(1)
SEVEN_IDS = list(range(1, 8))                           # Colaba .. Parel in the ANCHORS order
seven = np.isin(reg, SEVEN_IDS)
gy, gx = np.gradient(ndi.gaussian_filter(dem, 1), RES); slope = np.degrees(np.arctan(np.hypot(gx, gy)))
tidal = np.isin(hab, (3, 4))
near_tidal = ndi.distance_transform_edt(~tidal) * RES < 400

ph = np.zeros_like(hab)
water = np.isin(hab, (1, 2))
ph[hab == 3] = 0                                         # placeholder, set below from the c.1660 split
# mangroves & tidal ground: same split as the c.1660 communities
dist_water = ndi.distance_transform_edt(~water) * RES
dryish = np.isin(hab, (3, 5, 6, 7, 8, 9, 10)); dist_dry = ndi.distance_transform_edt(~dryish) * RES
ph[(hab == 3) & (dist_water <= 60)] = 1
ph[(hab == 3) & (dist_water > 60)] = 2
ph[(hab == 4) & (dist_dry <= 150)] = 3
ph[(hab == 4) & (dist_dry > 150)] = 4
ph[hab == 5] = 5
ph[hab == 6] = 6
ph[hab == 7] = 7
marshy = ((dem < 7) & (slope < 2)) | ((dem < 10) & near_tidal)
ph[(hab == 8) & marshy] = 8
ph[(hab == 8) & ~marshy] = 9
ph[(hab == 9) & seven] = 10
ph[(hab == 9) & ~seven] = 11
ph[hab == 10] = 12
with rasterio.open("data/derived/habitat_prehuman.tif", "w", **{**prof, "nodata": 0}) as o:
    o.write(ph, 1)

C = pd.read_csv("data/ecology/plant_communities_prehuman.csv")
feats = [{"id": int(v), "geometry": shape(g)} for g, v in shapes(ph, mask=ph > 0, transform=tr)]
pc = gpd.GeoDataFrame(feats, crs="EPSG:32643").dissolve("id", as_index=False)
pc["geometry"] = pc.geometry.simplify(15)
pc = pc.merge(C, on="id"); pc["area_km2"] = (pc.area / 1e6).round(2)
pc.to_file("data/derived/ecology.gpkg", layer="plant_communities_prehuman", driver="GPKG")
print(pc[["id", "community", "area_km2"]].to_string(index=False))
