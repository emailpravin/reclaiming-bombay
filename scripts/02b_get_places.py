"""Neighbourhood place nodes used to name the reconstructed islands."""
import json, requests
Q = """[out:json][timeout:60];
node["place"]["name"~"^(Colaba|Mazgaon|Mazagaon|Worli|Mahim|Parel|Malabar Hill|Sewri|Sion|Dongri|Fort|Byculla|Wadala|Dadar|Matunga|Girgaon|Cumballa Hill|Navy Nagar|Kalbadevi|Tardeo|Lower Parel|Dharavi|Bandra|Bandra West|Khar|Santacruz|Juhu|Andheri|Goregaon|Malad|Kandivali|Borivali|Dahisar|Powai|Kurla|Ghatkopar|Vikhroli|Bhandup|Mulund|Chembur|Trombay|Mahul|Mankhurd|Gorai|Manori|Madh|Versova|Marve)$"](18.88,72.74,19.34,73.02);
out;"""
r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                  headers={"User-Agent": "historical-map-research/0.1"}, timeout=90)
r.raise_for_status()
json.dump(r.json(), open("data/raw/osm_places.json", "w"))
for e in r.json()["elements"]:
    print(e["tags"]["name"], e["tags"]["place"], round(e["lat"],4), round(e["lon"],4))
