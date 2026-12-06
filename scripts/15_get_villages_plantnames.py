"""OSM positions for (a) old village cores across all islands - gaothans, koliwadas, place=village/hamlet -
and (b) Bombay place names that Sheppard (1917) derives from trees and crops."""
import json, requests, time
B = "(18.88,72.74,19.33,73.01)"
TREE = ("Chinchpokli|Chinchpokali|Chinch Bunder|Byculla|Bhendi Bazaar|Bhendi Bazar|Pimpalwadi|Fanaswadi|Kelewadi|Kelewadi|"
        "Fofalwadi|Jambli|Ovalwadi|Borbhat|Borebhat|Ambroli|Ambrolie|Tardeo|Tadwadi|Tad Wadi|Dontad|Supari Baug|Champawadi|"
        "Nikadwari|Nikdavari|Mugbhat|Khetwadi|Banganga|Tamarind Lane|Cumballa|Kumbhala")
Q = f"""[out:json][timeout:240];
(
  node["place"~"^(village|hamlet|isolated_dwelling)$"]{B};
  nwr["place"~"^(neighbourhood|quarter|suburb)$"]["name"~"Gaothan|Gavthan|Koliwada|Koliwadi|Koliwda|Gaon$|Village"]{B};
  nwr["name"~"^({TREE})"]{B};
);
out center tags;"""
for i in range(5):
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": Q},
                      headers={"User-Agent": "historical-map-research/0.1"}, timeout=300)
    if r.ok: break
    time.sleep(15)
r.raise_for_status()
json.dump(r.json(), open("data/raw/osm_villages_plants.json", "w"))
print(len(r.json()["elements"]))
