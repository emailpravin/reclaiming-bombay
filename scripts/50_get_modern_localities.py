"""Freeze OpenStreetMap locality points for the research-coverage map.

Fetches place=suburb|quarter|neighbourhood|village|town|hamlet nodes inside the
project area and writes the raw Overpass response unchanged. The coverage
builder derives locality units from this frozen file; nothing is typed in."""
import argparse, hashlib, json
from pathlib import Path
import requests

BBOX = (18.88, 72.76, 19.32, 72.98)  # south, west, north, east: Bombay island, Salsette, Trombay, harbour islands
QUERY = """[out:json][timeout:120];
node["place"~"^(suburb|quarter|neighbourhood|village|town|hamlet)$"]["name"]({s},{w},{n},{e});
out;"""

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--output", required=True)
    p.add_argument("--endpoint", default="https://overpass-api.de/api/interpreter")
    a = p.parse_args()
    s, w, n, e = BBOX
    r = requests.post(a.endpoint, data={"data": QUERY.format(s=s, w=w, n=n, e=e)},
                      headers={"User-Agent": "historical-landscape-research/0.1"}, timeout=180)
    r.raise_for_status()
    out = Path(a.output); out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(r.content)
    print(out, hashlib.sha256(r.content).hexdigest(), len(r.json()["elements"]), "nodes")

if __name__ == "__main__":
    main()
