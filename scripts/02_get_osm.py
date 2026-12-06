"""Modern coastline + historic landmarks (forts, hills, temples) from OpenStreetMap via Overpass."""
import json, requests
Q = """[out:json][timeout:120];
(
  way["natural"="coastline"](18.85,72.74,19.34,73.02);
  nwr["historic"~"fort|castle"](18.88,72.78,19.08,72.90);
  nwr["natural"~"peak|hill"](18.88,72.78,19.08,72.90);
  nwr["name"~"Mumba Devi|Mumbadevi|Walkeshwar|Banganga|Mahalaxmi Temple|Haji Ali|Afghan Church|Hornby|Bombay Castle|St. Thomas Cathedral"](18.88,72.78,19.08,72.90);
);
out geom;"""
r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                  headers={"User-Agent": "historical-map-research/0.1"}, timeout=180)
r.raise_for_status()
json.dump(r.json(), open("data/raw/osm.json", "w"))
els = r.json()["elements"]
print(len(els), "elements")
for e in els:
    t = e.get("tags", {})
    if t.get("natural") != "coastline":
        print(e["type"], t.get("name"), t.get("historic") or t.get("natural") or t.get("amenity"))
