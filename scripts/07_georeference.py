"""Georeference the 1812-16 Dickinson survey with an affine fit.

The default control points are the reviewed/project copy in the dated-map
contribution. Source pixels remain in the ignored local archival cache.

Run with QGIS's Python (it bundles GDAL):
    scripts/qgis_python.sh scripts/07_georeference.py
"""
import csv
from pathlib import Path
from osgeo import gdal, osr
gdal.UseExceptions()
from pyproj import Transformer
SRC = Path("data/raw/historical/bombay_1812-16.jpg")
GCP_PATH = Path("contributions/historical-map-spine/control_points/dickinson-1812-16.csv")
OUT = Path("data/derived/bombay_1812-16_georef.tif")
T = Transformer.from_crs(4326, 32643, always_xy=True)
if not SRC.exists():
    raise FileNotFoundError(f"Missing local source scan: {SRC}")
rows = [r for r in csv.DictReader(l for l in GCP_PATH.open() if not l.startswith("#"))]
if len(rows) < 4:
    raise ValueError("An affine fit requires at least four well-distributed control points")
gcps = []
for r in rows:
    x, y = T.transform(float(r["lon"]), float(r["lat"]))
    gcps.append(gdal.GCP(x, y, 0, float(r["px"]), float(r["py"]), r["name"]))
srs = osr.SpatialReference(); srs.ImportFromEPSG(32643)
OUT.parent.mkdir(parents=True, exist_ok=True)
tmp = gdal.Translate("/vsimem/gcp.tif", str(SRC), GCPs=gcps, outputSRS=srs.ExportToWkt())
gdal.Warp(str(OUT), tmp, dstSRS="EPSG:32643", polynomialOrder=1, resampleAlg="bilinear", dstAlpha=True,
          xRes=4, yRes=4, creationOptions=["COMPRESS=DEFLATE", "TILED=YES"])
ds = gdal.Open(str(OUT)); print(OUT, ds.RasterXSize, ds.RasterYSize, ds.GetGeoTransform())
ds.BuildOverviews("AVERAGE", [2, 4, 8, 16])

# control points with their affine-fit residuals, as a layer for QGIS
import numpy as np
from osgeo import ogr
P = np.array([[float(r["px"]), float(r["py"]), 1.0] for r in rows])
XY = np.array([[g.GCPX, g.GCPY] for g in gcps])
cx, *_ = np.linalg.lstsq(P, XY[:, 0], rcond=None); cy, *_ = np.linalg.lstsq(P, XY[:, 1], rcond=None)
res = np.hypot(P @ cx - XY[:, 0], P @ cy - XY[:, 1])
print("RMS residual %.0f m" % np.sqrt((res ** 2).mean()))
print("WARNING: residuals measure internal affine fit only; independent check points are still required")
drv = ogr.GetDriverByName("GPKG"); path = "data/derived/historical_maps.gpkg"
import os
ds = drv.Open(path, 1) if os.path.exists(path) else drv.CreateDataSource(path)
if ds.GetLayerByName("gcps_1812"): ds.DeleteLayer("gcps_1812")
lyr = ds.CreateLayer("gcps_1812", srs, ogr.wkbPoint)
for f, t in (("name", ogr.OFTString), ("note", ogr.OFTString), ("residual_m", ogr.OFTReal)):
    lyr.CreateField(ogr.FieldDefn(f, t))
for r, g, e in zip(rows, gcps, res):
    ft = ogr.Feature(lyr.GetLayerDefn()); ft.SetField("name", r["name"]); ft.SetField("note", r["note"])
    ft.SetField("residual_m", round(float(e))); ft.SetGeometry(ogr.CreateGeometryFromWkt(f"POINT ({g.GCPX} {g.GCPY})"))
    lyr.CreateFeature(ft)
ds = None
