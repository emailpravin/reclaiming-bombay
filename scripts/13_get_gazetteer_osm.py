"""Modern positions (OSM) for historically documented places that the 1812 survey does not label."""
import json, requests, time
Q = """[out:json][timeout:120];
nwr["name"~"Golanji|Salamati|Pulshachi|Umarkhadi|Umerkhadi|Pydhonie|Pydhoni|Paydhuni|Bhandarwada|Worli Hill|Sewri Hill|Mahalaxmi Temple|Breach Candy|Chowpatty|Juhu|Vile Parle|Versova|Madh|Marve|Kurla|Trombay|Kanheri|Mahakali|Mandapeshwar|Ghodbunder|Bassein|Vasai Creek|Thane Creek|Mahim Creek|Mahul Creek|Malad Creek|Manori Creek|Gorai Creek|Bandra Creek|Mithi|Dahisar|Poisar|Oshiwara"](18.88,72.74,19.33,73.01);
out center tags;"""
for i in range(4):
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                      headers={"User-Agent": "historical-map-research/0.1"}, timeout=200)
    if r.ok: break
    time.sleep(10)
r.raise_for_status()
json.dump(r.json(), open("data/raw/osm_gazetteer.json", "w"))
seen = {}
for e in r.json()["elements"]:
    t = e.get("tags", {}); c = e.get("center", e)
    k = (t.get("name"), t.get("place") or t.get("natural") or t.get("waterway") or t.get("highway") or t.get("amenity") or t.get("railway") or "")
    if "highway" in t or "railway" in t or "bus" in t.get("route", "") or t.get("type") == "route": continue
    seen.setdefault(k, (round(c["lat"], 4), round(c["lon"], 4)))
for (n, k), v in sorted(seen.items()): print(n, "|", k, "|", v)
