"""Extra modern landmarks that appear on the 1812-16 Dickinson survey (for georeferencing)."""
import json, requests
Q = """[out:json][timeout:60];
(
  nwr["name"~"Riwa|Rewa|Kala Killa|Cross Island|Mahalaxmi Temple|Mahalakshmi Temple|Fort George|Prong|Colaba Lighthouse|Mazgaon Fort|Dongri Fort|Bhandarwada"](18.88,72.78,19.08,72.92);
  nwr["man_made"="lighthouse"](18.88,72.78,19.08,72.92);
  nwr["place"="island"](18.88,72.78,19.08,72.92);
);
out center;"""
r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                  headers={"User-Agent": "historical-map-research/0.1"}, timeout=90)
r.raise_for_status()
json.dump(r.json(), open("data/raw/osm_gcp.json", "w"))
for e in r.json()["elements"]:
    c = e.get("center", e)
    print(e["type"], e.get("tags", {}).get("name"), {k: v for k, v in e.get("tags", {}).items() if k in ("historic", "man_made", "place", "amenity")}, round(c["lat"], 5), round(c["lon"], 5))
