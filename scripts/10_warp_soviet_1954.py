"""Warp the 1954 Soviet sheet using its grid-intersection GCPs (EPSG:28413) into UTM 43N.
Run with QGIS's Python: scripts/qgis_python.sh scripts/10_warp_soviet_1954.py [dx dy]
Optional dx dy (metres) shift the result to correct the Pulkovo-1942 -> WGS84 datum offset."""
import csv, sys
from osgeo import gdal
gdal.UseExceptions()
from pyproj import Transformer
dx, dy = (float(sys.argv[1]), float(sys.argv[2])) if len(sys.argv) > 2 else (0.0, 0.0)
T = Transformer.from_crs(28413, 32643, always_xy=True)
gcps = []
for r in csv.DictReader(open("data/raw/historical/salsette_soviet_1954_gcps.csv")):
    x, y = T.transform(float(r["E"]), float(r["N"]))
    gcps.append(gdal.GCP(x + dx, y + dy, 0, float(r["px"]), float(r["py"])))
tmp = gdal.Translate("/vsimem/s.tif", "data/raw/historical/salsette_soviet_1954.jpg", GCPs=gcps, outputSRS="EPSG:32643")
OUT = "data/derived/salsette_soviet_1954_georef.tif"
gdal.Warp(OUT, tmp, dstSRS="EPSG:32643", polynomialOrder=1, resampleAlg="bilinear", dstAlpha=True,
          xRes=12, yRes=12, creationOptions=["COMPRESS=DEFLATE", "TILED=YES"])
gdal.Open(OUT).BuildOverviews("AVERAGE", [2, 4, 8])
print("wrote", OUT, "shift", dx, dy)
