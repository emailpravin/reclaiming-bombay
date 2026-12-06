"""Handoff package QA (run with scripts/qgis_python.sh): copy Bombay_1640_handoff/ to a different location, reopen
bombay_1640.qgz there and check: no broken layers, all paths inside the copy, valid geometries, unique stable IDs,
metre units, single-band numeric DEMs, DEM extent beyond the selectable area, reclaimed land distinguished.
Writes Bombay_1640_handoff/validation/qa_report.txt. Usage: qa.py <handoff_dir> <scratch_dir>"""
import sys, os, shutil
from qgis.core import QgsApplication, QgsProject, QgsVectorLayer, QgsRasterLayer, QgsUnitTypes, QgsGeometry, QgsRectangle
from osgeo import gdal
SRC = os.path.abspath(sys.argv[1]); DST = os.path.join(os.path.abspath(sys.argv[2]), "moved_copy", "Bombay_1640_handoff")
if os.path.exists(os.path.dirname(DST)): shutil.rmtree(os.path.dirname(DST))
shutil.copytree(SRC, DST)
qgs = QgsApplication([], False); qgs.initQgis()
P = QgsProject.instance(); ok = P.read(os.path.join(DST, "bombay_1640.qgz"))
out = [f"QA of {SRC}", f"copied to {DST}", f"project read: {ok}"]
fails = 0
def check(cond, msg):
    global fails
    out.append(("PASS  " if cond else "FAIL  ") + msg); fails += (not cond)
check(ok, "project opens from the moved copy")
check(P.crs().authid() == "EPSG:32643", f"project CRS {P.crs().authid()}")
check(P.crs().mapUnits() == QgsUnitTypes.DistanceMeters, "project map units are metres")
IDF = {"surface_1640": "surface_id", "landcover_1640": "cover_id", "hydrology_1640": "hydro_id", "hydrology_1640_areas": "hydro_id",
       "settlement_evidence": "evidence_id", "settlement_model_1640": "settlement_id", "landmark_evidence": "evidence_id",
       "landmark_model_1640": "landmark_id", "historical_areas_1640": "area_id", "test_viewpoints": "viewpoint_id",
       "modern_disturbance": "disturbance_id", "terrain_corrections": "correction_id", "terrain_validation_points": "point_id",
       "route_evidence": "evidence_id", "route_model_1640": "route_id"}
seen = set()
for l in P.mapLayers().values():
    src = l.source(); inside = os.path.realpath(src.split("|")[0]).startswith(os.path.realpath(DST))
    check(l.isValid() and inside, f"layer '{l.name()}' valid={l.isValid()} source inside moved copy={inside}")
    if isinstance(l, QgsVectorLayer):
        lname = src.split("layername=")[1] if "layername=" in src else None
        if lname in seen: continue
        seen.add(lname)
        check(l.crs().mapUnits() == QgsUnitTypes.DistanceMeters, f"  {lname}: CRS {l.crs().authid()} in metres")
        bad = sum(1 for f in l.getFeatures() if f.hasGeometry() and not f.geometry().isGeosValid())
        check(bad == 0, f"  {lname}: {l.featureCount()} features, {bad} invalid geometries")
        if lname in IDF:
            ids = [f[IDF[lname]] for f in l.getFeatures()]
            check(len(ids) == len(set(ids)) and all(i not in (None, "") for i in ids), f"  {lname}: '{IDF[lname]}' unique and non-null")
for fn in ("fabdem_raw_regional.tif", "terrain_1640_best_estimate.tif"):
    d = gdal.Open(os.path.join(DST, fn)); b = d.GetRasterBand(1)
    check(d.RasterCount == 1 and gdal.GetDataTypeName(b.DataType) == "Float32" and b.GetColorTable() is None
          and b.GetColorInterpretation() in (gdal.GCI_GrayIndex, gdal.GCI_Undefined),
          f"{fn}: single band {gdal.GetDataTypeName(b.DataType)}, no colour table, colour interp {gdal.GetColorInterpretationName(b.GetColorInterpretation())}")
    gt = d.GetGeoTransform(); check(abs(gt[1] - 30) < 1e-6 and abs(gt[5] + 30) < 1e-6, f"{fn}: 30 m pixels")
    check(d.GetMetadataItem("COMPRESSION", "IMAGE_STRUCTURE") == "DEFLATE" and b.GetBlockSize()[0] == 512, f"{fn}: tiled 512, DEFLATE (lossless)")
lay = {l.source().split("layername=")[1]: l for l in P.mapLayers().values() if "layername=" in l.source()}
fp = next(lay["dem_footprint"].getFeatures()).geometry(); sa = next(lay["selectable_area"].getFeatures()).geometry()
for km in (50, 60):
    check(fp.contains(sa.buffer(km * 1000, 16)), f"DEM footprint contains the selectable area buffered by {km} km")
rec = [f for f in lay["modern_disturbance"].getFeatures() if f["disturbance_type"] == "reclamation_fill"]
check(len(rec) > 0, f"modern reclaimed land distinguished: {len(rec)} reclamation_fill polygons")
ov = [f for f in lay["terrain_corrections"].getFeatures() if f["correction_type"] == "historical_surface_override"]
check(len(ov) > 0, f"1640 water/intertidal overrides recorded: {len(ov)} polygons")
out.append(f"\n{fails} failures")
open(os.path.join(SRC, "validation", "qa_report.txt"), "w").write("\n".join(out) + "\n")
print("\n".join(out))
qgs.exitQgis()
