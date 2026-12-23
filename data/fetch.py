"""Download OpenStreetMap data for the covered police districts into raw/<district>/*.json.

Run: python fetch.py            (all districts)
     python fetch.py 1400916    (one district)
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

# OSM relation id -> short key. These are the civil districts, which closely match the police districts.
DISTRICTS = {
    1400916: "tel-aviv",       # מחוז תל אביב
    1400928: "central",        # מחוז המרכז
    1803010: "judea-samaria",  # יהודה ושומרון
}
OVERPASS = "https://overpass-api.de/api/interpreter"
HIGHWAYS = ("motorway|trunk|primary|secondary|tertiary|unclassified|residential|living_street|service|"
            "primary_link|secondary_link|tertiary_link|trunk_link|pedestrian")

QUERIES = {
    "roads": f'way(area.a)["highway"~"^({HIGHWAYS})$"][~"^(name|name:he|ref)$"~"."];out geom tags;',
    "addresses": 'nwr(area.a)["addr:housenumber"]["addr:street"];'
                 'convert a ::id=id(),::geom=center(geom()),s=t["addr:street"],h=t["addr:housenumber"];out geom;',
    "places": 'node(area.a)["place"~"^(city|town|village|hamlet|isolated_dwelling)$"];out;',
    "munis": 'rel(area.a)["boundary"="administrative"]["admin_level"="8"];out geom;',
}


def run(query):
    body = urllib.parse.urlencode({"data": query}).encode()
    for attempt in range(5):
        try:
            req = urllib.request.Request(OVERPASS, body, {"User-Agent": "givatayim-directions/1.0"})
            with urllib.request.urlopen(req, timeout=900) as r:
                return r.read()
        except Exception as e:  # rate limit / timeout: back off and retry
            wait = 30 * (attempt + 1)
            print(f"   retry in {wait}s ({e})")
            time.sleep(wait)
    raise SystemExit("Overpass failed")


def main():
    ids = [int(a) for a in sys.argv[1:]] or list(DISTRICTS)
    for rid in ids:
        out = os.path.join("raw", DISTRICTS[rid])
        os.makedirs(out, exist_ok=True)
        for name, body in QUERIES.items():
            path = os.path.join(out, name + ".json")
            if os.path.exists(path):
                print(f"{DISTRICTS[rid]}/{name}: cached")
                continue
            q = f"[out:json][timeout:900][maxsize:1073741824];rel({rid});map_to_area->.a;" + body
            t = time.time()
            data = run(q)
            json.loads(data)  # fail loudly on an error page
            open(path, "wb").write(data)
            print(f"{DISTRICTS[rid]}/{name}: {len(data) / 1e6:.1f} MB in {time.time() - t:.0f}s")
            time.sleep(5)


if __name__ == "__main__":
    main()
