"""Georeference Solminihac's 'Plan de l'isle et fort de Bombay avec les isles de Salcette et Trombay' (French,
c. 1784; BnF via Wikimedia Commons). North is to the left. 11 control points (forts, Cross Island, Malabar Point,
Oyster Rock): affine RMS 866 m and a 2nd-order polynomial does no better on held-out points (~1.2 km), so the
plan is warped with a thin-plate spline: exact at the control points, indicative between them.
Run with QGIS's Python: scripts/qgis_python.sh scripts/19_georef_1784.py"""
import csv
from osgeo import gdal
gdal.UseExceptions()
from pyproj import Transformer
T = Transformer.from_crs(4326, 32643, always_xy=True)
gcps = []
for r in csv.DictReader(open("data/raw/historical/bombay_1784_gcps.csv")):
    x, y = T.transform(float(r["lon"]), float(r["lat"]))
    gcps.append(gdal.GCP(x, y, 0, float(r["px"]), float(r["py"]), r["name"]))
tmp = gdal.Translate("/vsimem/c.tif", "data/raw/historical/bombay_1784_solminihac.jpg", GCPs=gcps, outputSRS="EPSG:32643")
OUT = "data/derived/bombay_1784_tps.tif"
gdal.Warp(OUT, tmp, dstSRS="EPSG:32643", tps=True, resampleAlg="bilinear", dstAlpha=True, xRes=6, yRes=6,
          outputBounds=(258000, 2080000, 300000, 2142000), creationOptions=["COMPRESS=DEFLATE", "TILED=YES"])
gdal.Open(OUT).BuildOverviews("AVERAGE", [2, 4, 8])
print("wrote", OUT)
