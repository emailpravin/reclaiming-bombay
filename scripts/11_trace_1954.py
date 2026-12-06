"""Trace the land outline from the warped 1954 Soviet sheet.
Sea, creeks and tidal flats are printed in blue tint; land is not. Labels, roads and rail lines crossing
water are thin dark strokes and are removed by a morphological opening. Reservoirs (Vihar, Tulsi, Powai,
dammed 1860-1891) are enclosed water and are filled back in as land.
Output layers in data/derived/historical_maps.gpkg: land_1954, coverage_1954."""
import numpy as np, rasterio, geopandas as gpd
from rasterio.features import shapes
from scipy import ndimage as ndi
from shapely.geometry import shape
from shapely.ops import unary_union
with rasterio.open("data/derived/salsette_soviet_1954_georef.tif") as s:
    r, g, b, a = [x.astype(float) for x in s.read()]
    tr, res = s.transform, s.res[0]
valid = ndi.binary_erosion(a > 200, iterations=3)
water = valid & ((b - r) > 40)
land = valid & ~water
disk = lambda k: np.hypot(*np.mgrid[-k:k + 1, -k:k + 1]) <= k
land = ndi.binary_opening(land, disk(4))            # thin strokes over water (< ~100 m): text, roads, rails
holes = ndi.binary_fill_holes(land) & ~land          # enclosed water: reservoirs, tanks
hl, hn = ndi.label(holes)
land |= np.isin(hl, 1 + np.flatnonzero(ndi.sum(holes, hl, range(1, hn + 1)) * res * res < 8e6))
lab, n = ndi.label(land)
land = np.isin(lab, 1 + np.flatnonzero(ndi.sum(land, lab, range(1, n + 1)) * res * res >= 100_000))  # >= 10 ha
poly = unary_union([shape(p) for p, v in shapes(land.astype("uint8"), mask=land, transform=tr)]).simplify(15)
cov = unary_union([shape(p) for p, v in shapes(valid.astype("uint8"), mask=valid, transform=tr)]).simplify(30)
H = "data/derived/historical_maps.gpkg"
gpd.GeoDataFrame({"source": ["Soviet General Staff 1:200,000 sheet E-43-VII (1954): land = not blue-tinted"]},
                 geometry=[poly], crs="EPSG:32643").to_file(H, layer="land_1954", driver="GPKG")
gpd.GeoDataFrame({"source": ["extent of the 1954 sheet"]}, geometry=[cov], crs="EPSG:32643").to_file(H, layer="coverage_1954", driver="GPKG")
print("1954 land %.0f km2 in sheet coverage %.0f km2" % (poly.area / 1e6, cov.area / 1e6))
