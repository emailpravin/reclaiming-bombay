"""Handoff package, step 3 (run with scripts/qgis_python.sh): bombay_1640.qgz with RELATIVE paths, every layer
from files inside Bombay_1640_handoff/, presentation styling only in the project. Also writes
validation/layer_inventory.csv. Usage: scripts/qgis_python.sh scripts/33_handoff_qgis.py [handoff_dir]"""
import sys, os, csv
from qgis.core import (QgsApplication, QgsProject, QgsRasterLayer, QgsVectorLayer, QgsCoordinateReferenceSystem,
                       QgsSingleBandPseudoColorRenderer, QgsColorRampShader, QgsRasterShader, QgsHillshadeRenderer,
                       QgsFillSymbol, QgsLineSymbol, QgsMarkerSymbol, QgsCategorizedSymbolRenderer, QgsRendererCategory,
                       QgsSingleSymbolRenderer, QgsPalLayerSettings, QgsVectorLayerSimpleLabeling, QgsTextFormat)
from qgis.PyQt.QtGui import QColor, QPainter
H = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else "Bombay_1640_handoff")
qgs = QgsApplication([], False); qgs.initQgis()
P = QgsProject.instance(); P.clear(); P.setCrs(QgsCoordinateReferenceSystem("EPSG:32643"))
P.setFileName(os.path.join(H, "bombay_1640.qgz"))
P.writeEntryBool("Paths", "/Absolute", False)                        # store relative paths
root = P.layerTreeRoot()
G = {n: root.addGroup(n) for n in ("Viewpoints & validation", "Settlements & landmarks", "Hydrology", "1640 surface & landcover",
                                   "Modern disturbance & corrections", "Terrain", "Reference")}
GPK = os.path.join(H, "bombay_1640.gpkg")
def vec(layer, name, group, visible=True):
    l = QgsVectorLayer(f"{GPK}|layername={layer}", name, "ogr"); assert l.isValid(), layer
    P.addMapLayer(l, False); G[group].addLayer(l).setItemVisibilityChecked(visible); return l
def cat(l, field, m, outline=False, kind="fill"):
    cats = []
    for v, col in m.items():
        if kind == "fill": s = QgsFillSymbol.createSimple({"color": col, "outline_style": "solid" if outline else "no", "outline_color": "#444444", "outline_width": "0.2"})
        elif kind == "marker": s = QgsMarkerSymbol.createSimple({"name": "circle", "color": col, "size": "2.6" if field != "profile" else "0.6", "outline_color": "#222222", "outline_style": "solid" if field != "profile" else "no"})
        cats.append(QgsRendererCategory(v, s, str(v)))
    l.setRenderer(QgsCategorizedSymbolRenderer(field, cats))
def label(l, field, size=8):
    s = QgsPalLayerSettings(); s.fieldName = field; f = QgsTextFormat(); f.setSize(size); s.setFormat(f)
    l.setLabeling(QgsVectorLayerSimpleLabeling(s)); l.setLabelsEnabled(True)

# terrain (styling lives here only; the GeoTIFFs hold raw numbers)
for fn, nm, vis in (("terrain_1640_best_estimate.tif", "Terrain 1640 best estimate (m)", True),
                    ("fabdem_raw_regional.tif", "FABDEM raw regional (m)", False)):
    r = QgsRasterLayer(os.path.join(H, fn), nm); assert r.isValid(), fn
    sh = QgsColorRampShader(); sh.setColorRampType(QgsColorRampShader.Interpolated)
    sh.setColorRampItemList([QgsColorRampShader.ColorRampItem(v, QColor(c)) for v, c in
                             ((-10, "#2b5d7a"), (-0.01, "#8fb8c9"), (0, "#e8e2c6"), (20, "#c7d39a"), (100, "#8fae6a"),
                              (300, "#6f8f4f"), (700, "#8a6f4a"), (1300, "#f2efe9"))])
    rs = QgsRasterShader(); rs.setRasterShaderFunction(sh)
    r.setRenderer(QgsSingleBandPseudoColorRenderer(r.dataProvider(), 1, rs))
    P.addMapLayer(r, False); G["Terrain"].addLayer(r).setItemVisibilityChecked(vis)
hs = QgsRasterLayer(os.path.join(H, "terrain_1640_best_estimate.tif"), "Hillshade (display only)")
hs.setRenderer(QgsHillshadeRenderer(hs.dataProvider(), 1, 315, 40)); hs.setBlendMode(QPainter.CompositionMode_Multiply)
hs.renderer().setOpacity(0.45)
P.addMapLayer(hs, False); G["Terrain"].insertLayer(0, hs)

sf = vec("surface_1640", "Surface 1640 (shore type)", "1640 surface & landcover")
cat(sf, "shore_type", {"rocky_basalt": "#6d655c", "sandy_beach": "#e3d2a2", "dune": "#efe3b8", "mudflat": "#a8a07e",
                       "salt_marsh": "#b9c46a", "mangrove_edge": "#2f6b3a", "creek_bank": "#7fb3c8", "unknown": "#dfe6d0"})
sw = vec("surface_1640", "Surface 1640 (class)", "1640 surface & landcover", False)
cat(sw, "surface_class", {"dry_land": "#e8e2c6", "intertidal": "#b7a77a", "permanent_water": "#3b6e8f", "river_or_creek": "#7fb3c8", "inland_water": "#4c8cb3"})
lc = vec("landcover_1640", "Landcover 1640", "1640 surface & landcover", False)
cat(lc, "primary_class", {"mangrove": "#2f6b3a", "salt_marsh": "#b9c46a", "mudflat": "#b49a72", "beach_and_dune": "#f2e2b0",
                          "rocky_foreshore": "#7a7068", "coconut_palmyra_grove": "#7fbf3f", "rice_field": "#e3c95a",
                          "orchard_or_village_garden": "#d98c3a", "scrub": "#a0784a", "hill_woodland": "#5f9e4f",
                          "moist_deciduous_forest": "#2f6b2a"})
ha = vec("historical_areas_1640", "Research zones", "Reference", False)
ha.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#7a3b8f", "outline_width": "0.5", "outline_style": "dash"})))
label(ha, "area_name", 9)
sa = vec("selectable_area", "Selectable area", "Reference", False)
sa.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#d02020", "outline_width": "0.6"})))
fp = vec("dem_footprint", "DEM footprint (regional)", "Reference", False)
fp.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"style": "no", "outline_color": "#000000", "outline_width": "0.6", "outline_style": "dot"})))

md = vec("modern_disturbance", "Modern disturbance", "Modern disturbance & corrections", False)
cat(md, "disturbance_type", {"reclamation_fill": "#e07b39", "landfill": "#8b4513", "quarry": "#b22222", "reservoir": "#1f78b4"}, outline=True)
tc = vec("terrain_corrections", "Terrain corrections", "Modern disturbance & corrections", False)
cat(tc, "correction_type", {"historical_surface_override": "#9ecae1", "landfill_cap": "#8b4513", "nodata_fill": "#ff00ff"}, outline=True)

hy = vec("hydrology_1640", "Rivers & streams (modern courses)", "Hydrology")
hy.setRenderer(QgsSingleSymbolRenderer(QgsLineSymbol.createSimple({"color": "#2c6a8a", "width": "0.4"})))
hya = vec("hydrology_1640_areas", "Tidal creeks", "Hydrology", False)
hya.setRenderer(QgsSingleSymbolRenderer(QgsFillSymbol.createSimple({"color": "#7fb3c8", "outline_style": "no"})))

lm = vec("landmark_model_1640", "Landmarks 1640 (by status)", "Settlements & landmarks")
cat(lm, "status_in_1640", {"confirmed_present_1640": "#1a9641", "probably_present_1640": "#a6d96a", "uncertain_1640": "#fdae61",
                           "absent_not_yet_built": "#d7191c", "unresearched": "#999999"}, kind="marker")
label(lm, "name")
vec("landmark_evidence", "Landmark evidence", "Settlements & landmarks", False)
st = vec("settlement_evidence", "Settlement evidence (84 points)", "Settlements & landmarks")
st.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({"name": "square", "color": "#5a4630", "size": "1.6"})))
label(st, "name", 7)
vec("settlement_model_1640", "Settlement model 1640 (stage 2)", "Settlements & landmarks", False)
vec("route_evidence", "Route evidence (empty)", "Settlements & landmarks", False)
vec("route_model_1640", "Route model 1640 (empty)", "Settlements & landmarks", False)

vp = vec("test_viewpoints", "Test viewpoints", "Viewpoints & validation")
vp.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({"name": "star", "color": "#ffd400", "size": "5", "outline_color": "#000000"})))
label(vp, "viewpoint_id", 9)
tv = vec("terrain_validation_points", "Terrain validation points", "Viewpoints & validation")
tv.setRenderer(QgsSingleSymbolRenderer(QgsMarkerSymbol.createSimple({"name": "triangle", "color": "#ffffff", "size": "2.8", "outline_color": "#000000"})))
label(tv, "name", 7)
pf = vec("validation_profiles", "Validation profiles (60 km)", "Viewpoints & validation")
cat(pf, "profile", {"mount_mary_east": "#d7191c", "mount_mary_north": "#2c7bb6", "pali_hill_south": "#1a9641"}, kind="marker")
# initial view: the selectable area
from qgis.core import QgsReferencedRectangle
P.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(sa.extent().buffered(3000), P.crs()))
assert P.write(), "project write failed"

# inventory (vector layers from the gpkg + rasters)
rows = []
for l in P.mapLayers().values():
    src = l.source()
    if "bombay_1640.gpkg" in src: srcrel = "bombay_1640.gpkg|" + src.split("layername=")[1]
    else: srcrel = os.path.basename(src)
    if "Hillshade" in l.name(): continue
    e = l.extent()
    if isinstance(l, QgsVectorLayer):
        from qgis.core import QgsWkbTypes
        gt = QgsWkbTypes.displayString(l.wkbType()); n = l.featureCount()
    else:
        gt = f"raster {l.width()}x{l.height()} float32"; n = ""
    rows.append(dict(layer_name=l.name(), source=srcrel, geometry_type=gt, feature_count=n, crs=l.crs().authid(),
                     xmin=round(e.xMinimum(), 1), ymin=round(e.yMinimum(), 1), xmax=round(e.xMaximum(), 1), ymax=round(e.yMaximum(), 1)))
rows.sort(key=lambda r: r["source"])
with open(os.path.join(H, "validation", "layer_inventory.csv"), "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
print("wrote", P.fileName(), "|", len(rows), "layers inventoried")
qgs.exitQgis()
