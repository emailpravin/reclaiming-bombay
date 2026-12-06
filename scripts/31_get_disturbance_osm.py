"""Handoff package: modern terrain disturbances from OpenStreetMap (Overpass API): landfills and quarries in the
selectable area + 15 km, and reservoirs/dams. Saves raw JSON to data/raw/osm_disturbance.json."""
import json, urllib.request, urllib.parse
BB = (18.75, 72.62, 19.45, 73.15)   # S, W, N, E
q = f"""[out:json][timeout:180];
(
  way["landuse"~"^(landfill|quarry)$"]{BB};
  relation["landuse"~"^(landfill|quarry)$"]{BB};
  way["natural"="water"]["water"="reservoir"]{BB};
  relation["natural"="water"]["water"="reservoir"]{BB};
  way["landuse"="reservoir"]{BB};
);
out geom;"""
req = urllib.request.Request("https://overpass-api.de/api/interpreter", data=urllib.parse.urlencode({"data": q}).encode(),
                             headers={"User-Agent": "historical-map-research/1.0"})
d = json.load(urllib.request.urlopen(req, timeout=300))
json.dump(d, open("data/raw/osm_disturbance.json", "w"))
from collections import Counter
print(len(d["elements"]), Counter((e.get("tags", {}).get("landuse") or e.get("tags", {}).get("water")) for e in d["elements"]))
