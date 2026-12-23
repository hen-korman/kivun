"""Build the region data for the site from raw/<district>/*.json (see fetch.py).

Output:
  ../site/data/index.json        localities (name, district, bbox, file) + search index of street names
  ../site/data/loc/<key>.json    per locality: streets -> segments (8-direction, oneway) + house numbers

Every road is cut into ~CHUNK_M pieces and each piece is assigned to a locality by its midpoint:
  1. inside a city / local council boundary -> that municipality
  2. otherwise (regional council or between towns) -> nearest settlement (place node)
Numbered roads without a street name become "כביש <ref>" and are reported as "ליד <locality>".
In Judea & Samaria only Israeli localities are kept (Palestinian cities are outside Israel Police areas).
"""
import json
import math
import os
import re
import shutil
from collections import defaultdict

from shapely.geometry import LineString, Point
from shapely.ops import polygonize, unary_union
from shapely.strtree import STRtree

CHUNK_M = 150
DISTRICTS = {"tel-aviv": "מחוז תל אביב", "central": "מחוז מרכז", "judea-samaria": "מחוז ש\"י"}
HEB = re.compile(r"[א-ת]")
REF_ROAD = {"motorway", "trunk", "primary", "secondary", "trunk_link"}
OUT = os.path.join("..", "site", "data")


def load(d, name):
    return json.load(open(os.path.join("raw", d, name + ".json"), encoding="utf-8"))["elements"]


def tidy(n):
    # One geresh / gershayim character everywhere, so "ג׳ורג׳" and "ג'ורג'" are the same street.
    return re.sub(r"\s+", " ", n.replace("׳", "'").replace("״", '"').replace("`", "'")).strip()


def heb_name(t):
    for k in ("name:he", "name"):
        if HEB.search(t.get(k, "")):
            return tidy(t[k])
    return None


def dist(a, b):
    lat = math.radians((a[0] + b[0]) / 2)
    return math.hypot((b[1] - a[1]) * 111320 * math.cos(lat), (b[0] - a[0]) * 110540)


def bearing(a, b):
    lat = math.radians((a[0] + b[0]) / 2)
    return (math.degrees(math.atan2((b[1] - a[1]) * math.cos(lat), b[0] - a[0])) + 360) % 360


def dir8(b):
    return int(((b + 22.5) % 360) // 45)


def norm(s):
    s = re.sub(r"[\"'׳״`\.\(\)]", "", s)
    s = re.sub(r"[-־–]", " ", s)
    s = re.sub(r"^\s*(רחוב|רח|שדרות|שד)\s+", "", s)
    s = s.replace("יי", "י").replace("וו", "ו")
    return re.sub(r"\s+", " ", s).strip().lower()


def chunks(coords):
    total = sum(dist(coords[i], coords[i + 1]) for i in range(len(coords) - 1))
    n = max(1, round(total / CHUNK_M))
    target = total / n
    out, cur, acc = [], [coords[0]], 0.0
    for i in range(1, len(coords)):
        acc += dist(coords[i - 1], coords[i])
        cur.append(coords[i])
        if acc >= target and len(out) < n - 1 and i < len(coords) - 1:
            out.append(cur)
            cur, acc = [coords[i]], 0.0
    out.append(cur)
    return out


def midpoint(c):
    total = sum(dist(c[i], c[i + 1]) for i in range(len(c) - 1))
    t = total / 2
    for i in range(len(c) - 1):
        d = dist(c[i], c[i + 1])
        if t <= d and d:
            r = t / d
            return (c[i][0] + (c[i + 1][0] - c[i][0]) * r, c[i][1] + (c[i + 1][1] - c[i][1]) * r)
        t -= d
    return c[len(c) // 2]


# ---------- localities ----------
localities = {}   # key -> {n, dist, pal}
muni_polys, muni_keys = [], []
places = []       # (lat, lon, key)

for d in DISTRICTS:
    for r in load(d, "munis"):
        t = r.get("tags", {})
        outer = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                 for m in r.get("members", []) if m["type"] == "way" and m.get("role") != "inner" and m.get("geometry")]
        inner = [LineString([(p["lon"], p["lat"]) for p in m["geometry"]])
                 for m in r.get("members", []) if m["type"] == "way" and m.get("role") == "inner" and m.get("geometry")]
        poly = unary_union(list(polygonize(unary_union(outer))))
        if inner:
            poly = poly.difference(unary_union(list(polygonize(unary_union(inner)))))
        if poly.is_empty:
            print("  no polygon for", t.get("name"))
            continue
        key = f"r{r['id']}"
        name = heb_name(t)
        regional = (name or "").startswith("מועצה אזורית")
        pal = d == "judea-samaria" and not HEB.search(t.get("name", ""))
        if key not in localities:
            localities[key] = {"n": name or t.get("name", "?"), "dist": DISTRICTS[d], "pal": pal, "regional": regional}
            muni_polys.append(poly)
            muni_keys.append(key)
    for p in load(d, "places"):
        t = p["tags"]
        name = heb_name(t)
        # In J&S a place whose main name is not Hebrew is a Palestinian village.
        if not name or (d == "judea-samaria" and not HEB.search(t.get("name", ""))):
            continue
        key = f"n{p['id']}"
        localities.setdefault(key, {"n": name, "dist": DISTRICTS[d], "pal": False, "regional": False})
        places.append((p["lat"], p["lon"], key))

tree = STRtree(muni_polys)
place_tree = STRtree([Point(lo, la) for la, lo, _ in places])


def locate(pt):
    """pt = (lat, lon) -> (locality key or None, is_inside_city)."""
    P = Point(pt[1], pt[0])
    for i in tree.query(P, predicate="intersects"):
        k = muni_keys[i]
        if not localities[k]["regional"]:
            return (None if localities[k]["pal"] else k), True
    i = place_tree.nearest(P)
    la, lo, k = places[i]
    return k, False


# ---------- roads ----------
loc_streets = defaultdict(lambda: defaultdict(lambda: {"alt": set(), "segs": [], "addrs": [], "hw": 0}))
seen = set()
for d in DISTRICTS:
    for w in load(d, "roads"):
        if w["id"] in seen:
            continue
        seen.add(w["id"])
        t = w["tags"]
        name = heb_name(t) or (tidy(t["name"]) if "name" in t else None)
        ref = (t.get("ref") or "").split(";")[0].strip()
        hw = 0
        if not name:
            if not ref or t["highway"] not in REF_ROAD:
                continue
            name, hw = f"כביש {ref}", 1
        if d == "judea-samaria" and not HEB.search(name):
            continue
        coords = [(p["lat"], p["lon"]) for p in w["geometry"]]
        ow = t.get("oneway", "no")
        if t.get("junction") in ("roundabout", "circular") and ow == "no":
            ow = "yes"
        if ow == "-1":
            coords.reverse()
            ow = "yes"
        oneway = 1 if ow in ("yes", "1", "true") or t["highway"] == "motorway" and ow != "no" else 0
        alts = {tidy(t[k]) for k in ("name:en", "alt_name", "old_name", "short_name", "name") if k in t}
        if ref and not hw and t["highway"] in REF_ROAD:
            alts.add(f"כביש {ref}")
        for c in chunks(coords):
            if len(c) < 2 or dist(c[0], c[-1]) < 8:
                continue
            key, inside = locate(midpoint(c))
            if key is None:
                continue
            st = loc_streets[key][name]
            st["alt"] |= alts
            st["hw"] = st["hw"] or hw
            st["segs"].append({"c": [[round(la, 5), round(lo, 5)] for la, lo in c], "o": oneway, "d": dir8(bearing(c[0], c[-1]))})

# ---------- merge localities that share a name in the same district (municipality + its place node) ----------
canon = {}
for key in list(loc_streets):
    loc = localities[key]
    ck = canon.setdefault((loc["n"], loc["dist"]), key)
    if ck != key:
        for n, st in loc_streets.pop(key).items():
            dst = loc_streets[ck][n]
            dst["alt"] |= st["alt"]
            dst["hw"] = dst["hw"] or st["hw"]
            dst["segs"] += st["segs"]
        localities[key]["merged_into"] = ck


def resolve(key):
    return localities[key].get("merged_into", key) if key else key


# ---------- house numbers ----------
by_norm = {}
for key, streets in loc_streets.items():
    m = by_norm[key] = {}
    for n, st in streets.items():
        for a in st["alt"]:
            m.setdefault(norm(a), st)
    for n, st in streets.items():
        m[norm(n)] = st
matched = total = 0
for d in DISTRICTS:
    for a in load(d, "addresses"):
        total += 1
        lo, la = a["geometry"]["coordinates"]
        key = resolve(locate((la, lo))[0])
        st = by_norm.get(key, {}).get(norm(a["tags"]["s"]))
        if st:
            st["addrs"].append([round(la, 5), round(lo, 5), a["tags"]["h"]])
            matched += 1

# ---------- write ----------
shutil.rmtree(OUT, ignore_errors=True)
os.makedirs(os.path.join(OUT, "loc"))
index = {"loc": [], "st": []}
total_bytes = 0
for key, streets in sorted(loc_streets.items(), key=lambda kv: localities[kv[0]]["n"]):
    loc = localities[key]
    pts = [p for st in streets.values() for s in st["segs"] for p in s["c"]]
    if not pts:
        continue
    li = len(index["loc"])
    bbox = [min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)]
    data = {"s": []}
    for n, st in sorted(streets.items()):
        alt = sorted(a for a in st["alt"] if a != n)
        data["s"].append({"n": n, "alt": alt, "hw": st["hw"], "s": st["segs"], "a": st["addrs"]})
        index["st"].append([n, li] + alt)
    body = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    open(os.path.join(OUT, "loc", key + ".json"), "w", encoding="utf-8").write(body)
    total_bytes += len(body.encode())
    index["loc"].append({"k": key, "n": loc["n"], "d": loc["dist"], "b": bbox, "z": len(body.encode())})
body = json.dumps(index, ensure_ascii=False, separators=(",", ":"))
open(os.path.join(OUT, "index.json"), "w", encoding="utf-8").write(body)

print(f"{len(index['loc'])} localities, {len(index['st'])} streets, "
      f"{sum(len(st['segs']) for s in loc_streets.values() for st in s.values())} segments")
print(f"addresses matched {matched}/{total}")
print(f"index {len(body.encode()) / 1e6:.2f} MB, localities {total_bytes / 1e6:.1f} MB total, "
      f"largest: {sorted(((l['z'], l['n']) for l in index['loc']), reverse=True)[:5]}")
