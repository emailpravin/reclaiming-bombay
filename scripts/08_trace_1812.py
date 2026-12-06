"""Semi-automatic trace of the 1812-16 land outline from the Dickinson scan.
Land on the survey is drawn with ink (hachures, fields, buildings, palm symbols); the sea is bare paper.
Red ink (post-1816 reclamation lines) is ignored. Output: pixel-space mask, then georeferenced polygon."""
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
Image.MAX_IMAGE_PIXELS = None
D = 4                                    # work at 1/4 resolution (~15 m per pixel)
im = np.asarray(Image.open("data/raw/historical/bombay_1812-16.jpg").convert("RGB")).astype(float)
im = im[: im.shape[0] // D * D, : im.shape[1] // D * D]
r, g, b = im[..., 0], im[..., 1], im[..., 2]
lum = 0.3 * r + 0.59 * g + 0.11 * b
paper = ndi.median_filter(lum[::8, ::8], size=25).repeat(8, 0).repeat(8, 1)[: lum.shape[0], : lum.shape[1]]
red = (r - (g + b) / 2) > 35
ink = ((paper - lum) > 45) & ~red
dens = ink.reshape(ink.shape[0] // D, D, ink.shape[1] // D, D).mean((1, 3))
dens = ndi.uniform_filter(dens, 5)                       # ~75 m window
np.save("data/derived/trace_1812_density.npy", dens)

# ---- land mask ----
m = dens > 0.02
m[:30, :] = m[-60:, :] = False; m[:, :45] = m[:, -45:] = False      # map frame
disk = lambda k: (np.hypot(*np.mgrid[-k:k + 1, -k:k + 1]) <= k)
m = ndi.binary_closing(m, disk(6))                                   # bridge gaps up to ~180 m
m = ndi.binary_fill_holes(m)
m = ndi.binary_opening(m, disk(3))                                   # cut off labels in the sea
lab, n = ndi.label(m)
px_area = (3.7 * D) ** 2                                             # m2 per working pixel
m = np.isin(lab, 1 + np.flatnonzero(ndi.sum(m, lab, range(1, n + 1)) * px_area >= 100_000))  # keep >= 10 ha
np.save("data/derived/trace_1812_mask.npy", m)
print("mask", m.shape, m.sum())

# ---- georeference the mask with the same affine fit as the warped scan ----
import pandas as pd, geopandas as gpd, rasterio
from rasterio.transform import Affine
from rasterio.features import shapes
from pyproj import Transformer
from shapely.geometry import shape
from shapely.ops import unary_union
g = pd.read_csv("data/raw/historical/bombay_1812-16_gcps.csv", comment="#")
X, Y = Transformer.from_crs(4326, 32643, always_xy=True).transform(g.lon.values, g.lat.values)
A = np.c_[g.px, g.py, np.ones(len(g))]
(a, b, c), *_ = np.linalg.lstsq(A, X, rcond=None)
(d, e, f), *_ = np.linalg.lstsq(A, Y, rcond=None)
tr = Affine(a * D, b * D, c, d * D, e * D, f)
poly = unary_union([shape(s) for s, v in shapes(m.astype("uint8"), mask=m, transform=tr)])
# 1812 coast cannot lie seaward of today's coast (reclamation only added land): clip to modern land
with rasterio.open("data/derived/dem_utm.tif") as s:
    land = s.read(1) > 0.05
    modern = unary_union([shape(s_) for s_, v in shapes(land.astype("uint8"), mask=land, transform=s.transform)])
poly = poly.intersection(modern.buffer(60))          # 60 m slack for fit error (RMS 74 m)
poly = unary_union([q for q in getattr(poly, "geoms", [poly]) if q.area >= 100_000])   # separate islands >= 10 ha
poly = poly.buffer(0)
# Labels printed in the water just off the coast leave thin protrusions. Remove any protrusion narrower
# than ~220 m (morphological opening) unless a surviving landmark sits on it (e.g. the Worli Fort headland).
lm = gpd.read_file("data/derived/bombay_islands.gpkg", layer="landmarks")
lm = lm[lm.kind != "neighbourhood"]
opened = poly.buffer(-110).buffer(110)
rest = poly.difference(opened)
drop = [q for q in getattr(rest, "geoms", [rest]) if q.area > 10_000 and not lm.intersects(q.buffer(100)).any()]
poly = poly.difference(unary_union(drop).buffer(1)) if drop else poly
poly = unary_union([q for q in getattr(poly, "geoms", [poly]) if q.area >= 100_000])   # separate islands >= 10 ha
poly = poly.buffer(0).simplify(10)
print(f"removed {len(drop)} label protrusions")
gpd.GeoDataFrame({"source": ["Dickinson survey 1812-16: ink-density trace, clipped to modern land, label protrusions removed"]},
                 geometry=[poly], crs="EPSG:32643").to_file("data/derived/historical_maps.gpkg", layer="land_1812", driver="GPKG")
print("1812 land area %.1f km2" % (poly.area / 1e6))
