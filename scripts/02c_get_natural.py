"""Natural features of Salsette, Trombay and the seven islands from OpenStreetMap:
hills and peaks, cliffs, rocks, beaches, bays, capes, islets, rivers, streams, creeks, lakes, wetlands,
plus pre-colonial landmarks that sit on natural rock (Kanheri and other rock-cut caves, Gilbert Hill)."""
import json, requests, time
B = "(18.88,72.74,19.33,73.01)"
Q = f"""[out:json][timeout:240];
(
  node["natural"~"^(peak|hill|cape|rock|bare_rock|cave_entrance|beach|bay|spring)$"]{B};
  way["natural"~"^(cliff|ridge|beach|bay|bare_rock|rock|wetland|water|cape)$"]{B};
  relation["natural"~"^(water|wetland|bay|beach)$"]{B};
  way["waterway"~"^(river|stream|tidal_channel)$"]{B};
  relation["waterway"="river"]{B};
  nwr["place"~"^(island|islet)$"]{B};
  nwr["name"~"Kanheri|Gilbert Hill|Mandapeshwar|Jogeshwari Caves|Mahakali Caves|Mount Mary|Pali Hill|Bandstand|Land's End|Castella"]{B};
);
out geom;"""
for i in range(4):
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                      headers={"User-Agent": "historical-map-research/0.1"}, timeout=300)
    if r.ok: break
    time.sleep(10)
r.raise_for_status()
json.dump(r.json(), open("data/raw/osm_natural.json", "w"))
from collections import Counter
els = r.json()["elements"]
print(len(els), "elements")
print(Counter((e["type"], e.get("tags", {}).get("natural") or e.get("tags", {}).get("waterway") or e.get("tags", {}).get("place") or "named") for e in els).most_common(40))
