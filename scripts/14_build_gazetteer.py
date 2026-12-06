"""Historical gazetteer: named land and water features from the 1812-16 Dickinson survey and from texts.
Features read off the survey are positioned with the survey's own affine fit (RMS 74 m); text-only features
use the OSM position of the place that still carries the name (precision noted per feature).
exists_c1660: yes / likely / uncertain / no  - only yes and likely are drawn on the c.1660s natural map.
Writes data/gazetteer/historical_features.csv and layer `gazetteer` in data/derived/historical_maps.gpkg."""
import numpy as np, pandas as pd, geopandas as gpd
from shapely.geometry import Point
from pyproj import Transformer

S1812 = "Dickinson survey 1812-16 (label on map)"
TIFR_M = "theory.tifr.res.in/bombay/physical/geo/market.html"
TIFR_P = "theory.tifr.res.in/bombay/physical/geo/pydhonie.html"
TIFR_R = "theory.tifr.res.in/bombay/history/reclamation.html"
WGEO = "en.wikipedia.org/wiki/Geography_of_Mumbai"
WSAL = "en.wikipedia.org/wiki/Salsette_Island"
LHI = "livehistoryindia.com, 'Of Kings, Coconuts & Juhu's First Family'"
GAZ = "Gazetteer of Bombay City and Island (1909), Ch. I"

# --- features read off the 1812 survey: pixel position of the feature (not its label) ---
F1812 = [
 ("Shirgundi (Malabar Point rock)", "rock", "yes", 300, 3440, "Survey labels the point 'Malabar Pt or Shirgundi'."),
 ("Malabar Hill, 123 ft", "hill", "yes", 650, 3135, "Survey: '123 ft above sea level, highest point'. Gazetteer: island's hills reach a little over 150 ft."),
 ("Naoroji (Dongri) Hill", "hill", "yes", 1640, 2865, "Survey 'Nowrojee Hill'; rocky Dongri heights above the Flats, site of a Portuguese fort (TIFR)."),
 ("Pulshachi Dongri", "hill", "yes", 2600, 650, "Survey 'Pulshachi Dongree' on the Parel/Sion side; listed among the original islands' hills (Wikipedia)."),
 ("Great Breach (Breach Candy)", "breach", "yes", 880, 2300, "Tidal breach between Bombay (Malabar/Cumballa) and Worli; sea flooded the Flats each tide; closed by Hornby Vellard 1784."),
 ("Love Grove", "grove", "uncertain", 700, 2040, "Grove named on the survey at the Worli shore by the Vellard; age unknown."),
 ("Chowpatty sands", "beach", "yes", 720, 2990, "Survey 'Chowpattee': the sandy head of Back Bay."),
 ("Rice grounds of the Flats", "fields", "no", 1225, 1850, "By 1812 the drained Flats were rice ground; in the 1660s they were tidal flats."),
 ("Salt pans, Wadala", "salt pans", "uncertain", 2650, 860, "Salt pans on the survey's east shore; date of first working unknown."),
 ("Mahim Koliwada", "village", "likely", 1700, 370, "Survey 'Mahim Colewarra': the Koli fishing quarter by Mahim Fort."),
 ("Mahim", "village", "likely", 1650, 520, "Village on the survey; capital of Bhimdev's 13th-c. kingdom (TIFR)."),
 ("Matunga", "village", "likely", 2300, 860, "Village on the survey ('Matoonga')."),
 ("Sion", "village", "likely", 2390, 360, "Village on the survey."),
 ("Dharavi", "village", "likely", 1880, 290, "Village on the survey ('Dharavee')."),
 ("Wadala", "village", "likely", 2250, 1180, "Village on the survey ('Wadalla')."),
 ("Naigaon", "village", "likely", 1880, 1290, "Village on the survey ('Naigaum')."),
 ("Parel", "village", "likely", 1580, 1640, "Village on the survey ('Parel')."),
 ("Worli", "village", "likely", 1110, 1040, "Village on the survey ('Worlee')."),
 ("Mazagaon", "village", "likely", 1840, 2730, "Village on the survey."),
 ("Girgaon", "village", "likely", 860, 3070, "Village on the survey."),
 ("Walkeshwar", "village", "likely", 250, 3290, "Village and temple tank (Banganga) on the survey."),
]
# --- features from texts, positioned at the modern place that keeps the name (OSM) ---
FTXT = [
 ("Umarkhadi (former creek, approx.)", "creek", "yes", 72.8345, 18.9602, TIFR_M, "Creek separating Bombay from Mazagaon; probably filled by about 1700.", "modern Umerkhadi locality (±300 m)"),
 ("Pydhonie (former creek, approx.)", "creek", "yes", 72.8324, 18.9540, TIFR_P, "Shallow tidal creek between Bombay and Mazagaon; probably the first land permanently reclaimed.", "modern Pydhonie locality (±300 m)"),
 ("The Flats", "flats", "yes", 72.8230, 18.9700, TIFR_R, "Low ground between Dongri and Malabar Hill flooded at every high tide through the Great Breach.", "centre of the Flats (±1 km)"),
 ("Mazagaon (Bhandarwada) Hill", "hill", "yes", 72.8425, 18.9664, WGEO, "Listed among the surviving hills of the original islands.", "Bhandarwada Hill reservoir (OSM)"),
 ("Worli Hill", "hill", "yes", 72.8146, 18.9997, WGEO, "Hill of Worli island.", "Worli Hill reservoir (OSM)"),
 ("Sion Hill", "hill", "yes", 72.8676, 19.0466, WGEO, "Hill at the north end of Parel island, later crowned by Sion Fort (1669-77).", "Sion Fort (OSM)"),
 ("Sewri Hill", "hill", "yes", 72.8601, 19.0006, WGEO, "Hill on the harbour shore of Parel island, later crowned by Sewri Fort (1680).", "Sewri Fort (OSM)"),
 ("Juhu (sand-bar island)", "island", "yes", 72.8275, 19.1070, LHI, "Old sand bar a metre or two above the sea; separated from Vile Parle by salt marsh until about 1908.", "Juhu (OSM)"),
 ("Versova (island)", "island", "yes", 72.8064, 19.1388, WSAL, "Former island off west Salsette, like Juhu and Madh.", "Versova village (OSM)"),
 ("Madh (island)", "island", "yes", 72.7919, 19.1375, WSAL, "A true island, later joined to Salsette by reclamation.", "Madh (OSM)"),
 ("Marve (island)", "island", "yes", 72.7992, 19.1947, WSAL, "Separate from Salsette until 1808; reachable on foot at low tide by 1882.", "Marve (OSM)"),
 ("Trombay (island)", "island", "yes", 72.9300, 19.0300, WSAL, "Island south-east of Salsette; joined via the Sion causeway (1803) and later reclamation of the swamps.", "Trombay hills"),
 ("Mahakali Caves", "cave", "yes", 72.8736, 19.1305, WGEO, "Rock-cut Buddhist caves in Salsette basalt.", "Mahakali Caves (OSM)"),
 ("Mandapeshwar Caves", "cave", "yes", 72.8537, 19.2450, WGEO, "Rock-cut caves in north Salsette.", "Mandapeshwar Caves (OSM)"),
 ("Mahim Creek", "creek", "yes", 72.8440, 19.0430, WGEO, "Creek between Mahim and Salsette (Bandra); the Mithi empties into it.", "creek mouth"),
 ("Malad (Marve) Creek", "creek", "yes", 72.8099, 19.1658, WGEO, "Creek between Salsette and Madh/Marve.", "Malad Creek (OSM)"),
 ("Manori (Gorai) Creek", "creek", "yes", 72.8212, 19.2328, WGEO, "Creek separating Gorai-Manori from Salsette.", "Manori Creek (OSM)"),
 ("Thane Creek", "creek", "yes", 72.9700, 19.1500, WGEO, "Tidal creek bounding Salsette on the east.", "mid-creek"),
 ("Vasai (Bassein) Creek", "creek", "yes", 72.8700, 19.3000, WGEO, "Creek bounding Salsette on the north.", "mid-creek"),
 ("Mahul Creek", "creek", "yes", 72.8950, 19.0250, WGEO, "Creek between Trombay and the Parel/Sion side.", "approximate (±1 km)"),
 ("Mithi River", "river", "yes", 72.8971, 19.1376, WGEO, "River draining the Powai-Vihar valleys into Mahim Creek.", "Mithi River (OSM)"),
 ("Oshiwara River", "river", "yes", 72.8662, 19.1665, WGEO, "River of west Salsette.", "Oshiwara River (OSM)"),
 ("Dahisar River", "river", "yes", 72.8558, 19.2515, WGEO, "River of north Salsette, rising in the Kanheri hills.", "Dahisar River (OSM)"),
 ("Poisar River", "river", "yes", 72.8469, 19.2119, WGEO, "River of north-west Salsette.", "Poisar (OSM)"),
 ("Kanheri Hill, 467 m", "hill", "yes", 72.9201, 19.2164, WSAL, "Conical peak, highest point of Salsette.", "Jambulmal peak (OSM)"),
]

g = pd.read_csv("data/raw/historical/bombay_1812-16_gcps.csv", comment="#")
to_utm = Transformer.from_crs(4326, 32643, always_xy=True); to_ll = Transformer.from_crs(32643, 4326, always_xy=True)
X, Y = to_utm.transform(g.lon.values, g.lat.values)
A = np.c_[g.px, g.py, np.ones(len(g))]
cx, *_ = np.linalg.lstsq(A, X, rcond=None); cy, *_ = np.linalg.lstsq(A, Y, rcond=None)
rows = []
import rasterio
_dem = rasterio.open("data/derived/dem_utm.tif"); _z = _dem.read(1)
def snap_summit(x, y, r_m=300):
    r0, c0 = _dem.index(x, y); k = int(r_m / 30)
    win = _z[max(r0 - k, 0):r0 + k + 1, max(c0 - k, 0):c0 + k + 1]
    rr, cc = np.unravel_index(np.argmax(win), win.shape)
    return _dem.xy(max(r0 - k, 0) + rr, max(c0 - k, 0) + cc)
for n, k, ex, px, py, note in F1812:
    x, y = cx @ [px, py, 1], cy @ [px, py, 1]
    if k == "hill":
        x, y = snap_summit(x, y)          # survey label sits beside the hill; use the summit within 300 m
    lon, lat = to_ll.transform(x, y)
    rows.append(dict(name=n, type=k, exists_c1660=ex, lon=round(lon, 5), lat=round(lat, 5), source=S1812,
                     note=note, position="read off the georeferenced 1812 survey (±75-300 m)"))
for n, k, ex, lon, lat, src, note, pos in FTXT:
    rows.append(dict(name=n, type=k, exists_c1660=ex, lon=lon, lat=lat, source=src, note=note, position=pos))
df = pd.DataFrame(rows)
import os; os.makedirs("data/gazetteer", exist_ok=True)
df.to_csv("data/gazetteer/historical_features.csv", index=False)
gpd.GeoDataFrame(df, geometry=[Point(a, b) for a, b in zip(df.lon, df.lat)], crs=4326).to_crs(32643).to_file(
    "data/derived/historical_maps.gpkg", layer="gazetteer", driver="GPKG")
print(df.groupby(["type", "exists_c1660"]).size().to_string())
