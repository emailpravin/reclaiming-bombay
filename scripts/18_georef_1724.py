"""Georeference the 1724 'Map of the Port and Island of Bombay with the adjacent Islands' (a sketch chart, north to
the right). An affine fit leaves ~2.9 km RMS (Salsette is drawn at about half its width), so the chart is warped
with a thin-plate spline through 20 named places: it then lines up at those places and is only indicative between
them. Run with QGIS's Python: scripts/qgis_python.sh scripts/18_georef_1724.py"""
import csv
from osgeo import gdal
gdal.UseExceptions()
from pyproj import Transformer
T = Transformer.from_crs(4326, 32643, always_xy=True)
gcps = []
for r in csv.DictReader(open("data/raw/historical/bombay_1724_gcps.csv")):
    x, y = T.transform(float(r["lon"]), float(r["lat"]))
    gcps.append(gdal.GCP(x, y, 0, float(r["px"]), float(r["py"]), r["name"]))
tmp = gdal.Translate("/vsimem/c.tif", "data/raw/historical/bombay_1724.jpg", GCPs=gcps, outputSRS="EPSG:32643")
OUT = "data/derived/bombay_1724_tps.tif"
gdal.Warp(OUT, tmp, dstSRS="EPSG:32643", tps=True, resampleAlg="bilinear", dstAlpha=True, xRes=15, yRes=15,
          outputBounds=(258000, 2080000, 300000, 2142000), creationOptions=["COMPRESS=DEFLATE", "TILED=YES"])
gdal.Open(OUT).BuildOverviews("AVERAGE", [2, 4, 8])
print("wrote", OUT)
