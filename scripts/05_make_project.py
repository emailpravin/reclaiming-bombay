"""Assemble the styled QGIS project + print layout. Run with QGIS's Python via scripts/qgis_python.sh."""
import json, os, sys
from qgis.core import (QgsApplication, QgsProject, QgsVectorLayer, QgsRasterLayer, QgsCoordinateReferenceSystem,
                       QgsCategorizedSymbolRenderer, QgsRendererCategory, QgsFillSymbol, QgsLineSymbol,
                       QgsMarkerSymbol, QgsPalLayerSettings, QgsTextFormat, QgsTextBufferSettings,
                       QgsVectorLayerSimpleLabeling, QgsPrintLayout, QgsLayoutItemMap, QgsLayoutItemLegend,
                       QgsLayoutItemScaleBar, QgsLayoutItemLabel, QgsLayoutPoint, QgsLayoutSize, QgsUnitTypes,
                       QgsLayoutExporter, QgsRectangle, QgsLayoutItemPicture, QgsRuleBasedRenderer)
from qgis.PyQt.QtGui import QColor, QFont, QPainter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
app = QgsApplication([], False); app.initQgis()
P = QgsProject.instance(); P.clear()
P.setCrs(QgsCoordinateReferenceSystem("EPSG:32643"))
P.setTitle("Salsette and the Seven Islands of Bombay - landscape & habitats before reclamation (c. 1660s)")
P.writeEntryBool("Paths", "/Absolute", False)
GPKG = "data/derived/bombay_islands.gpkg"
C = json.load(open("data/derived/habitat_classes.json"))
root = P.layerTreeRoot()

def vec(layer, name):
    l = QgsVectorLayer(f"{GPKG}|layername={layer}", name, "ogr"); assert l.isValid(), layer; return l

def label(layer, field, size, color="#1a1a1a", bold=False, italic=False, buf=1.0):
    s = QgsPalLayerSettings(); s.fieldName = field
    f = QgsTextFormat(); fn = QFont("Georgia"); fn.setBold(bold); fn.setItalic(italic)
    f.setFont(fn); f.setSize(size); f.setColor(QColor(color))
    b = QgsTextBufferSettings(); b.setEnabled(True); b.setSize(buf); b.setColor(QColor(255, 255, 255, 210)); f.setBuffer(b)
    s.setFormat(f)
    layer.setLabeling(QgsVectorLayerSimpleLabeling(s)); layer.setLabelsEnabled(True)

# --- groups (top of list draws on top) ---
g_ref = root.addGroup("Reference & checking")
g_hist = root.addGroup("Historical maps (georeferenced)")
g_topo = root.addGroup("Topography & natural features")
g_rec = root.addGroup("Reconstruction")
g_base = root.addGroup("Modern basemap (off)")

# landmarks (forts, temples, caves, capes); hills get their own layer
lm = vec("landmarks", "Landmarks & control points")
lm.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "square", "color": "#222222", "size": "1.4",
                                                     "outline_color": "white", "outline_width": "0.2"}))
lm.setSubsetString("kind IN ('landmark', 'summit')")
label(lm, "name", 7, "#333333", italic=True, buf=0.8)
P.addMapLayer(lm, False); g_ref.addLayer(lm)

coast = vec("modern_coastline", "Modern coastline (OpenStreetMap)")
coast.renderer().setSymbol(QgsLineSymbol.createSimple({"color": "#c0392b", "width": "0.3", "line_style": "dash"}))
P.addMapLayer(coast, False); g_ref.addLayer(coast)

alt = vec("alt_shorelines", "Shoreline at 4 / 5 / 6 m (compare)")
cats = [QgsRendererCategory(t, QgsLineSymbol.createSimple({"color": c, "width": "0.3"}), f"{t:g} m")
        for t, c in ((4.0, "#e67e22"), (5.0, "#8e44ad"), (6.0, "#16a085"))]
alt.setRenderer(QgsCategorizedSymbolRenderer("shoreline_m", cats))
P.addMapLayer(alt, False); g_ref.addLayer(alt).setItemVisibilityChecked(False)

mg = vec("mangroves_today", "Surviving mangroves today (OSM)")
mg.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "#00897b", "outline_width": "0.25"}))
P.addMapLayer(mg, False); g_ref.addLayer(mg).setItemVisibilityChecked(False)
try:
    rs = vec("modern_reservoirs", "Modern reservoirs - NOT present c.1660 (Vihar 1860, Powai 1891)")
    rs.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "80,140,200,120", "outline_color": "#1f5f8b", "outline_style": "dash"}))
    label(rs, "name", 7, "#1f5f8b", italic=True)
    P.addMapLayer(rs, False); g_ref.addLayer(rs).setItemVisibilityChecked(False)
except AssertionError:
    pass

ex_ = QgsRasterLayer("data/derived/openness.tif", "Exposure to SW monsoon swell (0-1)")
P.addMapLayer(ex_, False); g_ref.addLayer(ex_).setItemVisibilityChecked(False)

# islands
isl = vec("islands", "Islands (edit me)")
isl.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "#1b2631", "outline_width": "0.4"}))
label(isl, "island", 10, "#1b2631", bold=True, buf=1.4)
P.addMapLayer(isl, False); g_ref.insertLayer(0, isl)   # on top, so outlines show over the old maps

# --- topography & natural features ---
hills = vec("landmarks", "Hills & peaks (height from FABDEM)")
hills.setSubsetString("kind = 'hill' AND name <> 'Gilbert Hill'")   # shown as a basalt outcrop instead
hills.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "triangle", "color": "#3e2f1c", "size": "2.2",
                                                        "outline_color": "white", "outline_width": "0.2"}))
s_ = QgsPalLayerSettings(); s_.isExpression = True
s_.fieldName = "name || CASE WHEN elev_m IS NOT NULL THEN '  ' || elev_m || ' m' ELSE '' END"
f_ = QgsTextFormat(); fn_ = QFont("Georgia"); fn_.setBold(True); f_.setFont(fn_); f_.setSize(7); f_.setColor(QColor("#3e2f1c"))
b_ = QgsTextBufferSettings(); b_.setEnabled(True); b_.setSize(0.8); b_.setColor(QColor(255, 255, 255, 200)); f_.setBuffer(b_)
s_.setFormat(f_); hills.setLabeling(QgsVectorLayerSimpleLabeling(s_)); hills.setLabelsEnabled(True)
P.addMapLayer(hills, False); g_topo.addLayer(hills)

nf = vec("natural_features", "Beaches, bays, capes, islets, caves")
sym = {"beach": ("circle", "#e0c060"), "bay": ("circle", "#3b6e8f"), "cape": ("diamond", "#6d5f52"),
       "islet": ("circle", "#5d8a4a"), "cave": ("star", "#7b241c"), "rock": ("diamond", "#3e2f1c")}
nf.setRenderer(QgsCategorizedSymbolRenderer("kind", [QgsRendererCategory(k, QgsMarkerSymbol.createSimple(
    {"name": n, "color": c, "size": "1.8", "outline_color": "white", "outline_width": "0.2"}), k) for k, (n, c) in sym.items()]))
label(nf, "name", 6.5, "#2c3e50", italic=True, buf=0.8)
P.addMapLayer(nf, False); g_topo.addLayer(nf)

rv = vec("rivers", "Rivers, streams & creeks (modern courses)")
rv.setRenderer(QgsCategorizedSymbolRenderer("kind", [
    QgsRendererCategory("river", QgsLineSymbol.createSimple({"color": "#1f5f8b", "width": "0.45"}), "river / creek"),
    QgsRendererCategory("stream", QgsLineSymbol.createSimple({"color": "#3b83b6", "width": "0.2"}), "stream"),
    QgsRendererCategory("tidal_channel", QgsLineSymbol.createSimple({"color": "#1f5f8b", "width": "0.3"}), "tidal channel")]))
P.addMapLayer(rv, False); g_topo.addLayer(rv)

ct = vec("contours", "Contours (10 m, index 50 m)")
ct.setRenderer(QgsCategorizedSymbolRenderer("index", [
    QgsRendererCategory(1, QgsLineSymbol.createSimple({"color": "110,80,40,200", "width": "0.3"}), "50 m"),
    QgsRendererCategory(0, QgsLineSymbol.createSimple({"color": "110,80,40,110", "width": "0.12"}), "10 m")]))
sc = QgsPalLayerSettings(); sc.fieldName = "elev_m"; sc.placement = QgsPalLayerSettings.Line
fc = QgsTextFormat(); fc.setSize(5.5); fc.setColor(QColor(110, 80, 40)); sc.setFormat(fc)
from qgis.core import QgsRuleBasedLabeling
rl = QgsRuleBasedLabeling.Rule(None); rr = QgsRuleBasedLabeling.Rule(sc); rr.setFilterExpression('"index" = 1'); rl.appendChild(rr)
ct.setLabeling(QgsRuleBasedLabeling(rl)); ct.setLabelsEnabled(True)
P.addMapLayer(ct, False); g_topo.addLayer(ct)

# hillshade (multiply over habitats)
hs = QgsRasterLayer("data/derived/hillshade.tif", "Hillshade (FABDEM)")
hs.setBlendMode(QPainter.CompositionMode_Multiply); hs.renderer().setOpacity(0.6)
P.addMapLayer(hs, False); g_rec.addLayer(hs)

# habitats
hab = vec("habitats", "Habitats")
cats = []
for k in sorted(C, key=int):
    name, col = C[k]
    sym = QgsFillSymbol.createSimple({"color": col, "outline_style": "no"})
    if int(k) == 5:   # sand covered at high tide: shallow-water blue with brown stipple
        sym = QgsFillSymbol.createSimple({"color": C["2"][1], "outline_style": "no"})
        from qgis.core import QgsPointPatternFillSymbolLayer, QgsMarkerSymbol
        pp = QgsPointPatternFillSymbolLayer(); pp.setDistanceX(1.0); pp.setDistanceY(1.0); pp.setDisplacementX(0.5)
        pp.setSubSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#8a6838", "outline_style": "no", "size": "0.35"}))
        sym.appendSymbolLayer(pp)
    if int(k) == 4:   # mudflat & salt marsh, under water at high tide: water blue with a brown dash hatch
        from qgis.core import QgsLinePatternFillSymbolLayer, QgsLineSymbol
        sym = QgsFillSymbol.createSimple({"color": C["2"][1], "outline_style": "no"})
        lp = QgsLinePatternFillSymbolLayer(); lp.setLineAngle(0); lp.setDistance(0.9)
        lp.setSubSymbol(QgsLineSymbol.createSimple({"color": "#7a6440", "width": "0.25", "customdash": "1.2;0.8", "use_custom_dash": "1"}))
        sym.appendSymbolLayer(lp)
    cats.append(QgsRendererCategory(int(k), sym, name))
hab.setRenderer(QgsCategorizedSymbolRenderer("class_id", cats))
P.addMapLayer(hab, False); g_rec.addLayer(hab)

dem = QgsRasterLayer("data/derived/dem_utm.tif", "Elevation, FABDEM (m)")
P.addMapLayer(dem, False); g_rec.addLayer(dem).setItemVisibilityChecked(False)

osm = QgsRasterLayer("type=xyz&url=https://tile.openstreetmap.org/{z}/{x}/{y}.png&zmax=19&zmin=0", "OpenStreetMap", "wms")
P.addMapLayer(osm, False); g_base.addLayer(osm).setItemVisibilityChecked(False)
g_base.setExpanded(False)

# historical maps: Dickinson's survey 1812-16 (British Library scan via Wikimedia Commons, public domain)
dk = None
if os.path.exists("data/derived/bombay_1812-16_georef.tif"):
    dk = QgsRasterLayer("data/derived/bombay_1812-16_georef.tif", "Dickinson survey 1812-16 (affine, RMS 74 m)")
    dk.renderer().setOpacity(0.9)
    P.addMapLayer(dk, False); g_hist.addLayer(dk).setItemVisibilityChecked(False)
    gc = QgsVectorLayer("data/derived/historical_maps.gpkg|layername=gcps_1812", "Control points 1812 (residual m)", "ogr")
    gc.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "cross2", "color": "#d35400", "size": "3.5", "outline_width": "0.6", "outline_color": "#d35400"}))
    s2 = QgsPalLayerSettings(); s2.isExpression = True; s2.fieldName = "name || ' (' || residual_m || ' m)'"
    f2_ = QgsTextFormat(); f2_.setSize(7); f2_.setColor(QColor("#d35400")); s2.setFormat(f2_)
    gc.setLabeling(QgsVectorLayerSimpleLabeling(s2)); gc.setLabelsEnabled(True)
    P.addMapLayer(gc, False); g_hist.insertLayer(0, gc).setItemVisibilityChecked(False)
    l18 = QgsVectorLayer("data/derived/historical_maps.gpkg|layername=land_1812", "1812 shoreline (traced from survey)", "ogr")
    l18.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "#c2185b", "outline_width": "0.5"}))
    P.addMapLayer(l18, False); g_hist.insertLayer(0, l18).setItemVisibilityChecked(False)
if os.path.exists("data/derived/salsette_soviet_1954_georef.tif"):
    sv = QgsRasterLayer("data/derived/salsette_soviet_1954_georef.tif", "Soviet 1:200,000 sheet E-43-VII, 1954 (grid-fitted, RMS 48 m)")
    sv.renderer().setOpacity(0.9)
    P.addMapLayer(sv, False); g_hist.addLayer(sv).setItemVisibilityChecked(False)
    l54 = QgsVectorLayer("data/derived/historical_maps.gpkg|layername=land_1954", "1954 coast (traced from Soviet sheet)", "ogr")
    l54.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_color": "#6a1b9a", "outline_width": "0.45"}))
    P.addMapLayer(l54, False); g_hist.insertLayer(0, l54).setItemVisibilityChecked(False)
if os.path.exists("data/derived/bombay_1784_tps.tif"):
    c84 = QgsRasterLayer("data/derived/bombay_1784_tps.tif", "Solminihac plan c.1784 (French; thin-plate spline through 11 places)")
    c84.renderer().setOpacity(0.85)
    P.addMapLayer(c84, False); g_hist.addLayer(c84).setItemVisibilityChecked(False)
if os.path.exists("data/derived/bombay_1724_tps.tif"):
    c24 = QgsRasterLayer("data/derived/bombay_1724_tps.tif", "1724 chart (sketch; thin-plate spline through 20 places)")
    c24.renderer().setOpacity(0.85)
    P.addMapLayer(c24, False); g_hist.addLayer(c24).setItemVisibilityChecked(False)
g_hist.setExpanded(False)

from qgis.core import QgsReferencedRectangle
full = dem.extent()          # habitats cover the DEM grid exactly
seven = QgsVectorLayer(f"{GPKG}|layername=islands", "tmp", "ogr"); seven.setSubsetString("\"group\" = 'Seven Islands of Bombay'")
sev = seven.extent(); sev.grow(1200)
# --- natural landscape before reclamation (no modern features) ---
g_nat = root.insertGroup(0, "Before reclamation (natural landscape, c.1660s)")
nat = QgsRasterLayer("data/derived/natural_c1660.tif", "Natural landscape c.1660s (2.5 m)")
P.addMapLayer(nat, False); g_nat.addLayer(nat)
nat7 = None
if os.path.exists("data/derived/natural_seven_c1660.tif"):
    nat7 = QgsRasterLayer("data/derived/natural_seven_c1660.tif", "Natural landscape c.1660s - Seven Islands close-up (5 m)")
    P.addMapLayer(nat7, False); g_nat.insertLayer(0, nat7)
nm_isl = vec("islands", "Island names")
nm_isl.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_style": "no"}))
si = QgsPalLayerSettings(); si.isExpression = True
si.fieldName = "CASE WHEN \"island\" LIKE 'Other%' THEN NULL ELSE upper(\"island\") END"
fi = QgsTextFormat(); fni = QFont("Georgia"); fni.setLetterSpacing(QFont.AbsoluteSpacing, 1.5); fi.setFont(fni)
fi.setSize(10); fi.setColor(QColor("#2a2418"))
bi = QgsTextBufferSettings(); bi.setEnabled(True); bi.setSize(1.2); bi.setColor(QColor(245, 238, 220, 190)); fi.setBuffer(bi)
si.setFormat(fi); nm_isl.setLabeling(QgsVectorLayerSimpleLabeling(si)); nm_isl.setLabelsEnabled(True)
P.addMapLayer(nm_isl, False); g_nat.insertLayer(0, nm_isl)
nm_hill = vec("landmarks", "Hill names")
nm_hill.setSubsetString("kind = 'hill' AND name NOT IN ('Gilbert Hill', 'Malabar ridge, highest ground', 'Godrej Hill', 'Cyprus Hills')")
nm_hill.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "triangle", "color": "#3a2e1e", "size": "1.6", "outline_style": "no"}))
sh = QgsPalLayerSettings(); sh.isExpression = True
sh.fieldName = "\"name\" || CASE WHEN \"elev_m\" >= 50 THEN '  ' || \"elev_m\" || ' m' ELSE '' END"
fh = QgsTextFormat(); fnh = QFont("Georgia"); fnh.setItalic(True); fh.setFont(fnh); fh.setSize(6.5); fh.setColor(QColor("#2f2616"))
bh = QgsTextBufferSettings(); bh.setEnabled(True); bh.setSize(0.8); bh.setColor(QColor(245, 238, 220, 160)); fh.setBuffer(bh)
sh.setFormat(fh); nm_hill.setLabeling(QgsVectorLayerSimpleLabeling(sh)); nm_hill.setLabelsEnabled(True)
P.addMapLayer(nm_hill, False); g_nat.insertLayer(0, nm_hill)
nm_nat = vec("natural_features", "Bay, cape, islet & cave names")
nm_nat.setSubsetString("kind IN ('bay', 'cape', 'islet', 'cave', 'rock') AND name <> 'Malabar Point'")
nm_nat.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "0,0,0,0", "outline_style": "no", "size": "0.5"}))
sn = QgsPalLayerSettings(); sn.fieldName = "name"
fn2 = QgsTextFormat(); fnn = QFont("Georgia"); fnn.setItalic(True); fn2.setFont(fnn); fn2.setSize(6.5); fn2.setColor(QColor("#123a52"))
bn = QgsTextBufferSettings(); bn.setEnabled(True); bn.setSize(0.7); bn.setColor(QColor(230, 240, 240, 140)); fn2.setBuffer(bn)
sn.setFormat(fn2); nm_nat.setLabeling(QgsVectorLayerSimpleLabeling(sn)); nm_nat.setLabelsEnabled(True)
P.addMapLayer(nm_nat, False); g_nat.insertLayer(0, nm_nat)
# historical gazetteer (1812 survey + texts): features that existed c.1660 (yes/likely)
from qgis.core import QgsRuleBasedRenderer, QgsRuleBasedLabeling as _RBL
gz = QgsVectorLayer("data/derived/historical_maps.gpkg|layername=gazetteer", "Historical names (1812 survey & texts)", "ogr")
gz.setSubsetString("exists_c1660 IN ('yes','likely') AND type NOT IN ('island','village') AND name NOT LIKE 'Kanheri Hill%' "
                   "AND name NOT IN ('Manori (Gorai) Creek','Thane Creek','Malad (Marve) Creek','Mithi River')")
def _sym(n, c, sz): return QgsMarkerSymbol.createSimple({"name": n, "color": c, "size": str(sz), "outline_color": "245,238,220,200", "outline_width": "0.15"})
rr = QgsRuleBasedRenderer.Rule(None)
for flt, sym in (("type IN ('hill','rock')", _sym("triangle", "#3a2e1e", 1.6)), ("type = 'village'", _sym("circle", "#4a3a26", 1.1)),
                 ("type IN ('creek','breach','river','flats')", _sym("circle", "0,0,0,0", 0.4)),
                 ("type IN ('cave','beach','grove')", _sym("circle", "#5a4630", 0.9))):
    r_ = QgsRuleBasedRenderer.Rule(sym); r_.setFilterExpression(flt); rr.appendChild(r_)
gz.setRenderer(QgsRuleBasedRenderer(rr))
lr = _RBL.Rule(None)
for flt, col, size, ital, caps in (("type IN ('creek','breach','river','flats')", "#123a52", 7, True, False),
                                   ("type IN ('hill','rock')", "#2f2616", 6.5, True, False),
                                   ("type = 'village'", "#3a2e1e", 6, False, False),
                                   ("type IN ('cave','beach','grove')", "#4a3a26", 6, True, False)):
    ps = QgsPalLayerSettings(); ps.fieldName = "name"
    tf = QgsTextFormat(); ft = QFont("Georgia"); ft.setItalic(ital); tf.setFont(ft); tf.setSize(size); tf.setColor(QColor(col))
    tb = QgsTextBufferSettings(); tb.setEnabled(True); tb.setSize(0.8); tb.setColor(QColor(245, 238, 220, 150)); tf.setBuffer(tb)
    ps.setFormat(tf); rl_ = _RBL.Rule(ps); rl_.setFilterExpression(flt); lr.appendChild(rl_)
gz.setLabeling(_RBL(lr)); gz.setLabelsEnabled(True)
P.addMapLayer(gz, False); g_nat.insertLayer(0, gz)
gz7 = gz.clone(); gz7.setName("Historical names - close-up (no villages)")
gz7.setSubsetString(gz.subsetString() + " AND type <> 'village'")
P.addMapLayer(gz7, False); g_nat.insertLayer(0, gz7).setItemVisibilityChecked(False)

# --- villages across all islands: shown only when zoomed in (larger than 1:40,000) ---
ECO = "data/derived/ecology.gpkg"
vil = QgsVectorLayer(f"{ECO}|layername=villages", "Villages (zoom in to see)", "ogr")
vil.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#4a3a26", "size": "2.2",
                                                      "outline_color": "245,238,220,220", "outline_width": "0.2"}))
vil.setScaleBasedVisibility(True); vil.setMinimumScale(60000); vil.setMaximumScale(1)
sv_ = QgsPalLayerSettings(); sv_.fieldName = "name"
fv = QgsTextFormat(); _fvf = QFont("Georgia"); _fvf.setBold(True); fv.setFont(_fvf); fv.setSize(10); fv.setColor(QColor("#2a1f10"))
bv = QgsTextBufferSettings(); bv.setEnabled(True); bv.setSize(1.3); bv.setColor(QColor(250, 245, 230, 235)); fv.setBuffer(bv)
sv_.setFormat(fv); vil.setLabeling(QgsVectorLayerSimpleLabeling(sv_)); vil.setLabelsEnabled(True)
vil.setMapTipTemplate("<b>[% name %]</b><br>[% note %]<br><small>Source: [% source %]</small>")
P.addMapLayer(vil, False); g_nat.insertLayer(0, vil)

# --- water names (modern OSM names): rivers & creeks always; nalas, talaos & ponds when zoomed in ---
from qgis.core import QgsRuleBasedLabeling as _RL2, Qgis
def _wfmt(col, size, ital=True, bold=False):
    tf = QgsTextFormat(); ft = QFont("Georgia"); ft.setItalic(ital); ft.setBold(bold); tf.setFont(ft); tf.setSize(size)
    tf.setColor(QColor(col)); tb = QgsTextBufferSettings(); tb.setEnabled(True); tb.setSize(0.9)
    tb.setColor(QColor(235, 245, 245, 190)); tf.setBuffer(tb); return tf
wl = QgsVectorLayer(f"{ECO}|layername=water_lines", "River, creek & nala names", "ogr")
wl.renderer().setSymbol(QgsLineSymbol.createSimple({"color": "0,0,0,0", "width": "0"}))
rl2 = _RL2.Rule(None)
for flt, col, size, zoom_only in (("kind IN ('river','creek')", "#0f4a6e", 9, False), ("kind = 'stream'", "#1f6d94", 7.5, True)):
    ps = QgsPalLayerSettings(); ps.fieldName = "label"; ps.placement = Qgis.LabelPlacement.Line
    ps.maxCurvedCharAngleIn = 60; ps.maxCurvedCharAngleOut = -60
    ps.upsidedownLabels = Qgis.UpsideDownLabelHandling.FlipUpsideDownLabels
    ps.setFormat(_wfmt(col, size)); ps.repeatDistance = 4000 if not zoom_only else 0
    r_ = _RL2.Rule(ps); r_.setFilterExpression(flt)
    if zoom_only: r_.setMinimumScale(60000); r_.setMaximumScale(1)
    rl2.appendChild(r_)
wl.setLabeling(_RL2(rl2)); wl.setLabelsEnabled(True)
wa = QgsVectorLayer(f"{ECO}|layername=water_areas", "Lake, talao, pond & marsh names", "ogr")
wa.renderer().setSymbol(QgsFillSymbol.createSimple({"color": "0,0,0,0", "outline_style": "no"}))
rl3 = _RL2.Rule(None)
for flt, col, size, zoom_only in (("kind = 'lake' AND length_or_area > 300000", "#0f4a6e", 8.5, False),
                                  ("kind IN ('lake','pond') AND length_or_area <= 300000 OR kind = 'pond'", "#1f6d94", 7.5, True),
                                  ("kind IN ('marsh','salt pans')", "#5a4a2a", 7.5, True)):
    ps = QgsPalLayerSettings(); ps.fieldName = "label"; ps.placement = Qgis.LabelPlacement.OverPoint
    ps.setFormat(_wfmt(col, size)); r_ = _RL2.Rule(ps); r_.setFilterExpression(flt)
    if zoom_only: r_.setMinimumScale(60000); r_.setMaximumScale(1)
    rl3.appendChild(r_)
wa.setLabeling(_RL2(rl3)); wa.setLabelsEnabled(True)
wa.setMapTipTemplate("<b>[% name %]</b> ([% kind %])<br>[% note %]<br><small>Modern name, OpenStreetMap</small>")
for l_ in (wl, wa):
    P.addMapLayer(l_, False); g_nat.insertLayer(1, l_)

# --- plant communities (Mannahatta-style): colour by community, hover for species ---
g_eco = root.insertGroup(1, "Plant communities c.1660s (hover for species)")
comm = QgsVectorLayer(f"{ECO}|layername=plant_communities", "Plant communities", "ogr")
import csv as _csv
COMM_ROWS = list(_csv.DictReader(open("data/ecology/plant_communities.csv")))
comm.setRenderer(QgsCategorizedSymbolRenderer("id", [QgsRendererCategory(int(r["id"]),
    QgsFillSymbol.createSimple({"color": r["color"], "outline_style": "no"}), r["community"]) for r in COMM_ROWS]))
comm.setOpacity(0.92)
comm.setMapTipTemplate(
    "<div style='max-width:420px;font-family:Georgia'><h3 style='margin:0'>[% community %]</h3>"
    "<p style='margin:4px 0'>[% description %]</p><p style='margin:4px 0'><i>Where:</i> [% \"where\" %]</p>"
    "<b>Plants</b><ul style='margin:2px 0 4px 16px;padding:0'><li>[% replace(species, '; ', '</li><li>') %]</li></ul>"
    "<small>[Bombay]/[Salsette]/[Mumbai] documented here; [Maharashtra]/[India] documented in the region; "
    "[regional]/[general] typical of the habitat (assumed).<br>Sources: [% sources %]</small></div>")
pn = QgsVectorLayer(f"{ECO}|layername=plant_names", "Places named after trees (Sheppard 1917)", "ogr")
pn.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "circle", "color": "#1e3d1e", "size": "1.6",
                                                     "outline_color": "white", "outline_width": "0.3"}))
sp_ = QgsPalLayerSettings(); sp_.fieldName = "label"
fp_ = QgsTextFormat(); fnp = QFont("Georgia"); fnp.setItalic(True); fp_.setFont(fnp); fp_.setSize(6.5); fp_.setColor(QColor("#1e3d1e"))
bp_ = QgsTextBufferSettings(); bp_.setEnabled(True); bp_.setSize(0.8); bp_.setColor(QColor(255, 255, 255, 200)); fp_.setBuffer(bp_)
sp_.setFormat(fp_); pn.setLabeling(QgsVectorLayerSimpleLabeling(sp_)); pn.setLabelsEnabled(True)
pn.setMapTipTemplate("<b>[% name %]</b>: [% plant %]<br><small>[% source %]</small>")
hs_eco = QgsRasterLayer("data/derived/hillshade.tif", "Relief (for plant communities)")
hs_eco.setBlendMode(QPainter.CompositionMode_Multiply); hs_eco.renderer().setOpacity(0.35)
for l_ in (comm, hs_eco, pn):
    P.addMapLayer(l_, False)
g_eco.addLayer(pn); g_eco.addLayer(hs_eco); g_eco.addLayer(comm)
g_eco.setItemVisibilityChecked(False)

# --- James Wales's views (1791-92): where each plate was drawn from, with vegetation and coast notes ---
wv = QgsVectorLayer(f"{ECO}|layername=wales_views", "Wales's views, 1791-92 (hover for what they show)", "ogr")
wv.renderer().setSymbol(QgsMarkerSymbol.createSimple({"name": "star", "color": "#8e3b1f", "size": "3.2", "outline_color": "white", "outline_width": "0.3"}))
sw_ = QgsPalLayerSettings(); sw_.fieldName = "label"
fw_ = QgsTextFormat(); _fw = QFont("Georgia"); _fw.setBold(True); fw_.setFont(_fw); fw_.setSize(7.5); fw_.setColor(QColor("#8e3b1f"))
bw_ = QgsTextBufferSettings(); bw_.setEnabled(True); bw_.setSize(1); bw_.setColor(QColor(255, 255, 255, 220)); fw_.setBuffer(bw_)
sw_.setFormat(fw_); wv.setLabeling(QgsVectorLayerSimpleLabeling(sw_)); wv.setLabelsEnabled(True)
wv.setMapTipTemplate("<div style='max-width:420px;font-family:Georgia'><b>Plate [% plate %]: [% title %]</b> "
                     "(looking [% bearing %]&deg;)<br><i>Vegetation:</i> [% vegetation %]<br><i>Coast:</i> [% coast %]"
                     "<br><small>James Wales, Twelve Views of the Island of Bombay (1800). [% link %]</small></div>")
ws = QgsVectorLayer(f"{ECO}|layername=wales_sightlines", "Wales's sight lines", "ogr")
ws.renderer().setSymbol(QgsLineSymbol.createSimple({"color": "#8e3b1f", "width": "0.5", "line_style": "dash"}))
for l_ in (wv, ws):
    P.addMapLayer(l_, False); g_hist.insertLayer(0, l_).setItemVisibilityChecked(True)

# --- before people: potential natural vegetation at today's coastline ---
g_pre = root.insertGroup(1, "Before people (potential natural vegetation)")
pre = QgsRasterLayer("data/derived/natural_prehuman.tif", "Natural landscape before people (2.5 m)")
P.addMapLayer(pre, False); g_pre.addLayer(pre)
pcp = QgsVectorLayer(f"{ECO}|layername=plant_communities_prehuman", "Natural plant communities (hover for species)", "ogr")
PRE_ROWS = list(_csv.DictReader(open("data/ecology/plant_communities_prehuman.csv")))
pcp.setRenderer(QgsCategorizedSymbolRenderer("id", [QgsRendererCategory(int(r["id"]),
    QgsFillSymbol.createSimple({"color": r["color"], "outline_style": "no"}), r["community"]) for r in PRE_ROWS]))
pcp.setOpacity(0.0)   # invisible: present so hovering the render shows the community and its plants
pcp.setMapTipTemplate(comm.mapTipTemplate())
P.addMapLayer(pcp, False); g_pre.insertLayer(0, pcp)
nm_nat_pre = nm_nat.clone(); nm_nat_pre.setName("Bay, cape & islet names (no caves)")
nm_nat_pre.setSubsetString("kind IN ('bay', 'cape', 'islet', 'rock') AND name <> 'Malabar Point'")
P.addMapLayer(nm_nat_pre, False); g_pre.insertLayer(0, nm_nat_pre)
g_pre.setItemVisibilityChecked(False)

for g_ in (g_ref, g_hist, g_topo, g_rec): g_.setItemVisibilityChecked(False)   # open on the natural view

# spatial bookmarks (View > Spatial Bookmark Manager); --view NAME opens the project there
from qgis.core import QgsBookmark, QgsCoordinateTransform, QgsCoordinateReferenceSystem as _C, QgsPointXY
_t = QgsCoordinateTransform(_C("EPSG:4326"), P.crs(), P)
BOOKMARKS = {"Bandra": (72.805, 19.030, 72.855, 19.080), "Seven Islands": None, "Salsette & Trombay": None,
             "Trombay": (72.88, 18.99, 72.96, 19.07), "Gorai, Manori & Madh": (72.76, 19.11, 72.84, 19.26)}
views = {}
for nm, bb in BOOKMARKS.items():
    if bb is None:
        r = sev if nm == "Seven Islands" else full
    else:
        a_, b_ = _t.transform(QgsPointXY(bb[0], bb[1])), _t.transform(QgsPointXY(bb[2], bb[3]))
        r = QgsRectangle(a_, b_)
    views[nm] = r
    bm = QgsBookmark(); bm.setName(nm); bm.setExtent(QgsReferencedRectangle(r, P.crs())); P.bookmarkManager().addBookmark(bm)
start = sys.argv[sys.argv.index("--view") + 1] if "--view" in sys.argv else None
P.viewSettings().setDefaultViewExtent(QgsReferencedRectangle(views.get(start, full), P.crs()))

# --- print layouts (A3 portrait) ---
mm = QgsUnitTypes.LayoutMillimeters
SRC = ("Elevation: FABDEM v1-2 (Hawker et al. 2022). Coastline, rivers, landmarks & natural features: (c) OpenStreetMap contributors. "
       "Outer coast of the seven islands: T. Dickinson, Island of Bombay survey 1812-16 (British Library); of Salsette & Trombay: "
       "Soviet General Staff 1:200,000 sheet E-43-VII (1954). "
       "Island channels placed on the lowest ground between documented islands. Habitats are rule-based. "
       "Historical names: Dickinson survey 1812-16, Bombay City Gazetteer 1909, TIFR Bombay pages, Wikipedia.")

def make_layout(name, title, subtitle, extent, layers, legend_layers, seg_km, nseg, out_png):
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(name)
    pg = lay.pageCollection().page(0); pg.setPageSize("A3", pg.Portrait)
    m = QgsLayoutItemMap(lay); m.setRect(0, 0, 10, 10)
    MAP_H = 340.0; MAP_W = min(277.0, MAP_H * extent.width() / extent.height())
    side = MAP_W < 200 and bool(legend_layers)   # narrow map with a legend: put it beside the map
    x0 = 10 if side else 10 + (277 - MAP_W) / 2
    m.attemptMove(QgsLayoutPoint(x0, 28, mm)); m.attemptResize(QgsLayoutSize(MAP_W, MAP_H, mm))
    m.setLayers(layers); m.setKeepLayerSet(True); m.zoomToExtent(extent); m.setFrameEnabled(True); lay.addLayoutItem(m)
    for txt, size, col, y, hgt in ((title, 26, "#000000", 8, 12), (subtitle, 10, "#555555", 19, 8)):
        t = QgsLayoutItemLabel(lay); t.setText(txt)
        f = QgsTextFormat(); f.setFont(QFont("Georgia")); f.setSize(size); f.setColor(QColor(col)); t.setTextFormat(f)
        t.attemptMove(QgsLayoutPoint(10, y, mm)); t.attemptResize(QgsLayoutSize(277, hgt, mm)); lay.addLayoutItem(t)
    if not legend_layers:
        lg = None
    else:
      lg = QgsLayoutItemLegend(lay); lg.setLinkedMap(m); lg.setAutoUpdateModel(False)
      lg.model().rootGroup().clear()
      for l in legend_layers: lg.model().rootGroup().addLayer(l)
      lg.setTitle(""); lg.setBackgroundEnabled(True); lg.setBackgroundColor(QColor(255, 255, 255, 230))
      if side:
          lg.setBackgroundEnabled(False); lg.attemptMove(QgsLayoutPoint(x0 + MAP_W + 5, 28, mm))
      else:
          lg.setReferencePoint(lg.LowerRight); lg.attemptMove(QgsLayoutPoint(x0 + MAP_W - 3, 28 + MAP_H - 3, mm))
      lay.addLayoutItem(lg)
    sb = QgsLayoutItemScaleBar(lay); sb.setStyle("Single Box"); sb.setLinkedMap(m)
    sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setNumberOfSegments(nseg); sb.setNumberOfSegmentsLeft(0)
    sb.setUnitsPerSegment(seg_km); sb.setUnitLabel("km"); sb.attemptMove(QgsLayoutPoint(x0 + 5, 28 + MAP_H - 16, mm)); lay.addLayoutItem(sb)
    src = QgsLayoutItemLabel(lay); src.setText(SRC)
    f3 = QgsTextFormat(); f3.setFont(QFont("Georgia")); f3.setSize(7); f3.setColor(QColor("#666666")); src.setTextFormat(f3)
    src.attemptMove(QgsLayoutPoint(10, 372, mm)); src.attemptResize(QgsLayoutSize(277, 12, mm)); lay.addLayoutItem(src)
    P.layoutManager().addLayout(lay)
    return lay, out_png

NAT_SUB = "As the land may have looked before reclamation (c. 1660s), from elevation, the 1812-16 and 1954 surveys, and ecological rules"
layouts = [
    make_layout("Before reclamation - Salsette & the Seven Islands", "Salsette and the Seven Islands of Bombay", NAT_SUB,
                full, [nm_isl, gz, nm_hill, nm_nat, wl, wa, nat], [], 2, 5, "natural_salsette.png"),
    make_layout("Before reclamation - Seven Islands", "The Seven Islands of Bombay", NAT_SUB,
                sev, [nm_isl, gz7, nm_hill, nm_nat, wl, wa] + ([nat7] if nat7 else []) + [nat], [], 1, 4, "natural_seven_islands.png"),
    make_layout("Salsette & the Seven Islands", "Salsette and the Seven Islands of Bombay",
                "Landscape, topography and habitats before reclamation (c. 1660s)", full,
                [isl, hills, nf, rv, ct, hs, hab], [hab, ct, rv, hills, nf], 2, 5, "map_salsette.png"),
    make_layout("Seven Islands", "The Seven Islands of Bombay",
                "Landscape and habitats before reclamation (c. 1660s), outer coast from Dickinson's 1812-16 survey", sev,
                [isl, lm, hills, nf, rv, ct, coast, hs, hab], [hab, coast, hills, lm], 1, 4, "map_preview.png"),
]

from qgis.core import QgsLayoutItemShape, QgsLayoutItemLabel as _LBL
def eco_layout(name, title, extent, out_png):
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(name)
    pg = lay.pageCollection().page(0); pg.setPageSize("A3", pg.Portrait)
    MAP_H = 340.0; MAP_W = min(190.0, MAP_H * extent.width() / extent.height())
    m = QgsLayoutItemMap(lay); m.setRect(0, 0, 10, 10)
    m.attemptMove(QgsLayoutPoint(10, 28, mm)); m.attemptResize(QgsLayoutSize(MAP_W, MAP_H, mm))
    m.setLayers([nm_isl, pn, hs_eco, comm]); m.setKeepLayerSet(True); m.zoomToExtent(extent); m.setFrameEnabled(True)
    m.setBackgroundColor(QColor("#cfe0e3")); lay.addLayoutItem(m)
    for txt, size, col, y, hgt in ((title, 24, "#000000", 8, 12),
                                   ("What grew where before reclamation: twelve plant communities and their plants, from texts, surveys and field studies", 10, "#555555", 19, 8)):
        t = QgsLayoutItemLabel(lay); t.setText(txt)
        f = QgsTextFormat(); f.setFont(QFont("Georgia")); f.setSize(size); f.setColor(QColor(col)); t.setTextFormat(f)
        t.attemptMove(QgsLayoutPoint(10, y, mm)); t.attemptResize(QgsLayoutSize(277, hgt, mm)); lay.addLayoutItem(t)
    x = 10 + MAP_W + 5; w = 287 - x
    html = "<table cellspacing='0' cellpadding='2' style='font-family:Georgia;font-size:8.4pt'>"
    for r in COMM_ROWS:
        keys = [k.split(" [")[0] for k in r["species"].split("; ")][:3]
        keys = [k.split(" — ")[0] + (" (" + k.split(" — ")[1].split(",")[0].split("(")[0].strip() + ")" if " — " in k else "") for k in keys]
        html += (f"<tr><td bgcolor='{r['color']}' width='16' style='border:1px solid #555'>&nbsp;&nbsp;&nbsp;</td><td width='6'></td>"
                 f"<td><b>{r['community']}</b><br><i>{'; '.join(keys)}</i><br></td></tr>")
    html += ("</table><p style='font-family:Georgia;color:#555;font-size:7.4pt'>Full species lists with sources: hover a community "
             "in QGIS (View &gt; Show Map Tips) or see data/ecology/plant_communities.csv.</p>")
    lg = _LBL(lay); lg.setMode(_LBL.ModeHtml); lg.setText(html)
    lg.attemptMove(QgsLayoutPoint(x, 28, mm)); lg.attemptResize(QgsLayoutSize(w, MAP_H, mm)); lay.addLayoutItem(lg)
    sb = QgsLayoutItemScaleBar(lay); sb.setStyle("Single Box"); sb.setLinkedMap(m)
    sb.setUnits(QgsUnitTypes.DistanceKilometers); sb.setNumberOfSegments(4); sb.setNumberOfSegmentsLeft(0)
    sb.setUnitsPerSegment(2 if extent.height() > 30000 else 1); sb.setUnitLabel("km")
    sb.attemptMove(QgsLayoutPoint(15, 28 + MAP_H - 16, mm)); lay.addLayoutItem(sb)
    src = QgsLayoutItemLabel(lay)
    src.setText("Communities mapped from the reconstruction's habitats (elevation, 1812-16 and 1954 surveys, ecological rules). Species: "
                "Sheppard, Bombay Place-Names (1917); 1909 Bombay Gazetteer; TIFR Bombay pages; Kantharajan et al. 2018 and Gorai Creek "
                "mangrove studies; Indian salt-marsh studies; Maharashtra sand-dune flora (2022); SGNP flora checklist and KBA factsheets.")
    f3 = QgsTextFormat(); f3.setFont(QFont("Georgia")); f3.setSize(7); f3.setColor(QColor("#666666")); src.setTextFormat(f3)
    src.attemptMove(QgsLayoutPoint(10, 372, mm)); src.attemptResize(QgsLayoutSize(277, 12, mm)); lay.addLayoutItem(src)
    P.layoutManager().addLayout(lay)
    return lay, out_png
# --- clean versions: only the islands and the two great bays named ---
nm_bays = nm_nat.clone(); nm_bays.setName("Bay names (key only)")
nm_bays.setSubsetString("kind = 'bay' AND name IN ('Back Bay', 'Mahim Bay')")
_lb = nm_bays.labeling().settings(); _tf = _lb.format(); _tf.setSize(9); _lb.setFormat(_tf)
nm_bays.setLabeling(QgsVectorLayerSimpleLabeling(_lb))
P.addMapLayer(nm_bays, False); g_nat.insertLayer(0, nm_bays).setItemVisibilityChecked(False)
KEY_SUB = "As the islands may have looked before reclamation (c. 1660s)"
layouts += [
    make_layout("Key names - Salsette & the Seven Islands", "Salsette and the Seven Islands of Bombay", KEY_SUB,
                full, [nm_isl, nm_bays, nat], [], 2, 5, "key_salsette.png"),
    make_layout("Key names - Seven Islands", "The Seven Islands of Bombay", KEY_SUB,
                sev, [nm_isl, nm_bays] + ([nat7] if nat7 else []) + [nat], [], 1, 4, "key_seven_islands.png")]
# --- map with a full key: every feature on the render, its colour sampled from the render, and its plants ---
SW = json.load(open("data/derived/render_swatches.json"))
KEY = [  # (swatch colour or symbol, name, typical plants / description)
 (SW["1"], "Deep water", "harbour and Arabian Sea"),
 (SW["2"], "Shallow bay & creek water", "Back Bay, Mahim Bay, the creeks"),
 ("surf", "Surf", "on shores open to the south-west monsoon swell"),
 ("sand", "Sandy beach & tidal sand", "covered at high tide; goat's-foot creeper, beach spinifex, sea purslane above the tide line"),
 (SW["6"], "Rocky basalt foreshore", "reef platforms on the open-sea headlands; seaweeds, oyster and barnacle beds"),
 ("mud", "Mudflat & salt marsh", "under water at high tide; the Flats; wild rice grass, glasswort, seablite"),
 ("chan", "Tidal channels", "draining the mudflats at low tide"),
 (SW["3"], "Mangrove forest", "in the calm creeks (Mahim-Mithi, Sion, Thane, Malad); grey mangrove (tivar), Sonneratia, Rhizophora, Bruguiera"),
 (SW["7"], "Coconut & brab palm groves (oarts)", "coconut, brab (palmyra), plantain, jackfruit, areca"),
 (SW["8"], "Rice fields & village gardens", "paddy and pulses; mango, tamarind, banyan, pipal, jambul round the villages"),
 ("brab", "Brab palms", "scattered over the hills and fields (as in James Wales's views)"),
 (SW["9"], "Hill forest & scrub", "kambal, palas, karaya, kala kuda, bor, karvanda, Breynia"),
 (SW["10"], "Moist deciduous forest", "teak, ain, bondara, hirda, bamboo, karvi; Salsette and Trombay hills"),
 ("river", "Rivers & streams", "Mithi, Oshiwara, Dahisar, Poisar; nalas in the hills"),
]
def key_html(compact=False):
    fs = "8pt" if compact else "8.6pt"
    h = f"<table cellspacing='0' cellpadding='2' style='font-family:Georgia;font-size:{fs}'>"
    for sw, name, desc in KEY:
        if sw.startswith("#"):
            cell = f"<td bgcolor='{sw}' width='18' style='border:1px solid #555'>&nbsp;&nbsp;&nbsp;&nbsp;</td>"
        elif sw == "mud":
            cell = (f"<td bgcolor='{SW['2']}' width='18' style='border:1px solid #555' align='center'>"
                    f"<font color='#7a6440'><b>&#8801;</b></font></td>")
        elif sw == "sand":
            cell = (f"<td bgcolor='{SW['2']}' width='18' style='border:1px solid #555' align='center'>"
                    f"<font color='#8a6838'><b>&#8756;&#8756;</b></font></td>")
        else:
            sym = {"surf": ("#f2efe6", "#56868c", "&#8776;"), "chan": (SW["4"], "#4f7e8a", "&#8767;"),
                   "brab": (SW["8"], "#2f4a22", "&#10033;"), "river": (SW["8"], "#2c6a8a", "&#8764;")}[sw]
            cell = f"<td bgcolor='{sym[0]}' width='18' style='border:1px solid #555' align='center'><b><font color='{sym[1]}'>{sym[2]}</font></b></td>"
        h += f"<tr>{cell}<td width='6'></td><td><b>{name}</b><br><i>{desc}</i></td></tr>"
    h += ("</table><p style='font-family:Georgia;font-size:7.2pt;color:#555'>Colours are sampled from the map itself. "
          "Plant names from Dalzell & Gibson's <i>Bombay Flora</i> (1861), Sheppard (1917), James Wales's views (1791-92), "
          "Mumbai mangrove surveys and Sanjay Gandhi National Park records. Full lists: QGIS map tips or data/ecology/.</p>")
    return h
def key_layout(name, title, extent, layers, out_png, date="c. 1660s"):
    lay = QgsPrintLayout(P); lay.initializeDefaults(); lay.setName(name)
    pg = lay.pageCollection().page(0); pg.setPageSize("A3", pg.Portrait)
    MAP_H = 340.0; MAP_W = min(185.0, MAP_H * extent.width() / extent.height())
    m = QgsLayoutItemMap(lay); m.setRect(0, 0, 10, 10)
    m.attemptMove(QgsLayoutPoint(10, 28, mm)); m.attemptResize(QgsLayoutSize(MAP_W, MAP_H, mm))
    m.setLayers(layers); m.setKeepLayerSet(True); m.zoomToExtent(extent); m.setFrameEnabled(True); lay.addLayoutItem(m)
    for txt, size, col, y, hgt in ((title, 24, "#000000", 8, 12), (f"As the islands may have looked before reclamation ({date}): land, shore and plants", 10, "#555555", 19, 8)):
        t = QgsLayoutItemLabel(lay); t.setText(txt)
        f = QgsTextFormat(); f.setFont(QFont("Georgia")); f.setSize(size); f.setColor(QColor(col)); t.setTextFormat(f)
        t.attemptMove(QgsLayoutPoint(10, y, mm)); t.attemptResize(QgsLayoutSize(277, hgt, mm)); lay.addLayoutItem(t)
    k = QgsLayoutItemLabel(lay); k.setMode(QgsLayoutItemLabel.ModeHtml); k.setText(key_html())
    k.attemptMove(QgsLayoutPoint(10 + MAP_W + 5, 28, mm)); k.attemptResize(QgsLayoutSize(287 - (10 + MAP_W + 5), MAP_H, mm)); lay.addLayoutItem(k)
    sb = QgsLayoutItemScaleBar(lay); sb.setStyle("Single Box"); sb.setLinkedMap(m); sb.setUnits(QgsUnitTypes.DistanceKilometers)
    sb.setNumberOfSegments(4); sb.setNumberOfSegmentsLeft(0); sb.setUnitsPerSegment(2 if extent.height() > 30000 else 1); sb.setUnitLabel("km")
    sb.attemptMove(QgsLayoutPoint(15, 28 + MAP_H - 16, mm)); lay.addLayoutItem(sb)
    src = QgsLayoutItemLabel(lay); src.setText(SRC)
    f3 = QgsTextFormat(); f3.setFont(QFont("Georgia")); f3.setSize(7); f3.setColor(QColor("#666666")); src.setTextFormat(f3)
    src.attemptMove(QgsLayoutPoint(10, 372, mm)); src.attemptResize(QgsLayoutSize(277, 12, mm)); lay.addLayoutItem(src)
    P.layoutManager().addLayout(lay); return lay, out_png
nm_seven = nm_isl.clone(); nm_seven.setName("Seven island names only")
nm_seven.setSubsetString("\"group\" = 'Seven Islands of Bombay'")
P.addMapLayer(nm_seven, False); g_nat.insertLayer(0, nm_seven).setItemVisibilityChecked(False)
_tw = QgsCoordinateTransform(_C("EPSG:4326"), P.crs(), P)
_ll = _tw.transform(QgsPointXY(72.785, 18.884)); _ur = _tw.transform(QgsPointXY(72.965, 18.884))
_wd = _ur.x() - _ll.x(); _ht = _wd / (185.0 / 340.0)          # match the key layout's map frame, anchored at Colaba
south_salsette = QgsRectangle(_ll.x(), _ll.y(), _ur.x(), _ll.y() + _ht)
nm_isl_main = nm_isl.clone(); nm_isl_main.setName("Island names (no 'other land')")
nm_isl_main.setSubsetString("\"island\" NOT LIKE 'Other%'")
P.addMapLayer(nm_isl_main, False); g_nat.insertLayer(0, nm_isl_main).setItemVisibilityChecked(False)
layouts += [key_layout("Key to land & plants - Seven Islands and south Salsette", "The Seven Islands and south Salsette", south_salsette,
                       [nm_isl_main, nat], "keyed_seven_islands_salsette.png")]
layouts += [key_layout("Key to land & plants - Seven Islands (island names only)", "The Seven Islands of Bombay", sev,
                       [nm_seven] + ([nat7] if nat7 else []) + [nat], "keyed_seven_islands_minimal.png")]
layouts += [key_layout("Key to land & plants - Salsette & the Seven Islands", "Bombay, c. 1640", full, [nm_isl, nm_bays, nat], "keyed_salsette.png", date="c. 1640"),
            key_layout("Key to land & plants - Seven Islands", "The Seven Islands of Bombay", sev, [nm_isl, nm_bays] + ([nat7] if nat7 else []) + [nat], "keyed_seven_islands.png")]
PRE_SUB = "Before people changed the land: forest, marsh, mangrove, beach and tidal flat at today's coastline (potential natural vegetation)"
layouts += [
    make_layout("Before people - Salsette & the Seven Islands", "Salsette and the Seven Islands before people", PRE_SUB,
                full, [nm_isl, nm_hill, nm_nat_pre, wl, pre], [], 2, 5, "prehuman_salsette.png"),
    make_layout("Before people - Seven Islands", "The Seven Islands before people", PRE_SUB,
                sev, [nm_isl, nm_hill, nm_nat_pre, wl, pre], [], 1, 4, "prehuman_seven_islands.png")]
layouts += [eco_layout("Plant communities - Salsette & the Seven Islands", "Plant communities of Salsette and the Seven Islands", full, "plants_salsette.png"),
            eco_layout("Plant communities - Seven Islands", "Plant communities of the Seven Islands", sev, "plants_seven_islands.png")]

out = "bombay_seven_islands.qgz"
assert P.write(out), "project write failed"
if "--export" in sys.argv:
    for lay, png in layouts:
        e = QgsLayoutExporter(lay); st_ = QgsLayoutExporter.ImageExportSettings(); st_.dpi = 220
        print("export", png, e.exportToImage(png, st_))
print("wrote", out)
app.exitQgis()
