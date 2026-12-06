"""James Wales, 'Twelve Views of the Island of Bombay and its Vicinity' (drawn 1791-92, published London 1800):
where each plate was drawn from, which way it looks, and what it shows of vegetation and coast.
Viewpoints and targets are named places (positions approximate, ~200-500 m). Notes are from viewing the plates
(Macquarie University LEMA gallery, Peter Anker Collection, Oslo; Wikimedia Commons).
Writes layers wales_views (points) and wales_sightlines (lines) in data/derived/ecology.gpkg."""
import math
import geopandas as gpd
from shapely.geometry import Point, LineString
from pyproj import Transformer

LEMA = "https://www.mq.edu.au/macquarie-archive/lema/gallery/wales/"
V = [  # plate, title, viewpoint (lon, lat), target (lon, lat), vegetation, coast, link
 (3, "View from Malabar Hill", (72.7990, 18.9500), (72.8345, 18.9333),
  "Bare basalt rock at the summit; slopes in open woodland of round-crowned broad-leaved trees; no fields or palm groves on the hill (palm fronds framing this copy were added by its colourist).",
  "Back Bay a wide shallow bay with tidal flats along its shore.", LEMA + "malabarhill.html"),
 (5, "View of the Breach Causeway", (72.8090, 18.9770), (72.8168, 19.0237),
  "A massive banyan with hanging aerial roots; grassy flats, a village with trees around the well.",
  "Flat sandy beach on a ring of calm water inside the Vellard: what remained of the flooded Flats.", LEMA + "breachcauseway.html"),
 (6, "View of the Breach from Love Grove", (72.8162, 19.0016), (72.8072, 18.9773),
  "Grassland grazed by cattle with scattered round-crowned trees (mango/banyan type); coconut palm and dense shrubs on Love Grove.",
  "Calm lagoon of the Breach with a sandy shore; no mangrove.", LEMA + "lovegrove.html"),
 (7, "View from Belmont (east)", (72.8425, 18.9664), (72.9029, 18.9599),
  "Many tall brab (palmyra) palms with a few coconuts standing over a broad green paddy flat below the hill; a man climbing a palm.",
  "Harbour beach below Mazagaon; Butcher's Island beyond.", LEMA + "belmont1.html"),
 (8, "View from Belmont (south)", (72.8425, 18.9664), (72.8345, 18.9333),
  "Brab palms scattered over grassy slopes with shrubs; broad-leaved (orchard-type) trees round a house; dense coconut grove on the shore.",
  "Gently shelving harbour shore with a pale low-tide strip (sand/mud) and a coconut-lined beach ridge; no mangrove.", LEMA + "belmont2.html"),
 (9, "Another View from Belmont", (72.8425, 18.9664), (72.8300, 18.9560),
  "Clumps of brab palms on bare, dry-season slopes above the tree-filled native town.",
  "Not visible.", "https://commons.wikimedia.org/wiki/File:Another_View_from_Belmont.jpg"),
 (10, "View from Sion Fort (south-east)", (72.8676, 19.0466), (72.9169, 19.0300),
  "Wooded hill (Neat's Tongue, Trombay) and broad-leaved trees; coconut palms silhouetted in the haze.",
  "Much water and creek between the islands, with salt pans.", LEMA + "sionfort1.html"),
 (11, "View from Sion Fort (towards Mahim)", (72.8676, 19.0466), (72.8381, 19.0420),
  "Lowland filled with dense groves of round-crowned broad-leaved trees, with open green fields between them.",
  "Distant flat plain to the sea.", LEMA + "sionfort2.html"),
 (12, "View from the Island of Elephanta", (72.9300, 18.9640), (72.8400, 18.9500),
  "Large round-crowned broad-leaved trees and a wooded hillside: the island still well forested.",
  "Calm harbour; Bombay faint on the horizon.", LEMA + "elephanta.html"),
]
T = Transformer.from_crs(4326, 32643, always_xy=True)
pts, lines = [], []
for pl, title, vp, tg, veg, coast, link in V:
    x0, y0 = T.transform(*vp); x1, y1 = T.transform(*tg)
    brg = (math.degrees(math.atan2(x1 - x0, y1 - y0)) + 360) % 360
    pts.append(dict(plate=pl, title=title, bearing=round(brg), vegetation=veg, coast=coast, link=link,
                    label=f"Wales pl. {pl}", geometry=Point(x0, y0)))
    L = min(3000, math.hypot(x1 - x0, y1 - y0))
    ex, ey = x0 + L * math.sin(math.radians(brg)), y0 + L * math.cos(math.radians(brg))
    lines.append(dict(plate=pl, title=title, geometry=LineString([(x0, y0), (ex, ey)])))
gpd.GeoDataFrame(pts, crs=32643).to_file("data/derived/ecology.gpkg", layer="wales_views", driver="GPKG")
gpd.GeoDataFrame(lines, crs=32643).to_file("data/derived/ecology.gpkg", layer="wales_sightlines", driver="GPKG")
print(len(pts), "views")
