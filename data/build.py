"""Turn raw Overpass output (raw.json) into the compact data file the page loads (../site/streets.js).

Each named street becomes a list of segments of roughly CHUNK_M metres. Every segment gets one of
8 compass directions from its overall start->end bearing, and a oneway flag (1 = only in drawn order).
"""
import json
import math
import re
from collections import defaultdict

CHUNK_M = 150

raw = json.load(open("raw.json", encoding="utf-8"))["elements"]


def dist(a, b):
    lat = math.radians((a[0] + b[0]) / 2)
    dx = (b[1] - a[1]) * 111320 * math.cos(lat)
    dy = (b[0] - a[0]) * 110540
    return math.hypot(dx, dy)


def bearing(a, b):
    lat = math.radians((a[0] + b[0]) / 2)
    dx = (b[1] - a[1]) * math.cos(lat)
    dy = b[0] - a[0]
    return (math.degrees(math.atan2(dx, dy)) + 360) % 360


def dir8(b):
    # 0=N 1=NE 2=E 3=SE 4=S 5=SW 6=W 7=NW
    return int(((b + 22.5) % 360) // 45)


def norm(s):
    s = re.sub(r"[\"'׳״`\-\.\(\)]", "", s)
    s = re.sub(r"^(רחוב|רח|שדרות|שד)\s+", "", s.strip())
    s = s.replace("יי", "י").replace("וו", "ו")
    return re.sub(r"\s+", " ", s).strip().lower()


def chunks(coords):
    """Split a polyline into pieces of about CHUNK_M, without leaving a tiny tail."""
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


streets = defaultdict(lambda: {"alt": set(), "segs": [], "addrs": []})
roads = [e for e in raw if e["type"] == "way" and "highway" in e.get("tags", {})]
for w in roads:
    t = w["tags"]
    name = t["name"].strip()
    if not re.search(r"[א-תA-Za-z]", name):
        continue  # junk names like "666"
    coords = [(p["lat"], p["lon"]) for p in w["geometry"]]
    ow = t.get("oneway", "no")
    if t.get("junction") in ("roundabout", "circular") and ow == "no":
        ow = "yes"
    if ow == "-1":
        coords.reverse()
        ow = "yes"
    oneway = 1 if ow in ("yes", "1", "true") else 0
    st = streets[name]
    for k in ("name:en", "name:he", "alt_name", "old_name", "name:ru", "name:ar", "short_name"):
        if k in t:
            for v in t[k].split(";"):
                st["alt"].add(v.strip())
    for c in chunks(coords):
        if len(c) < 2 or dist(c[0], c[-1]) < 8:
            continue
        st["segs"].append({
            "c": [[round(la, 5), round(lo, 5)] for la, lo in c],
            "o": oneway,
            "d": dir8(bearing(c[0], c[-1])),
        })

# Addresses: match addr:street to street names via normalised form.
by_norm = {}
for n, v in streets.items():
    for a in v["alt"]:
        by_norm.setdefault(norm(a), n)
for n in streets:
    by_norm[norm(n)] = n
unmatched = defaultdict(int)
for e in raw:
    t = e.get("tags", {})
    if "addr:housenumber" not in t or "addr:street" not in t:
        continue
    pos = (e["lat"], e["lon"]) if e["type"] == "node" else (e["center"]["lat"], e["center"]["lon"])
    key = norm(t["addr:street"])
    if key not in by_norm:
        unmatched[t["addr:street"]] += 1
        continue
    streets[by_norm[key]]["addrs"].append([round(pos[0], 5), round(pos[1], 5), t["addr:housenumber"]])

boundary = []
for e in raw:
    if e["type"] == "relation":
        for m in e["members"]:
            if m["type"] == "way" and m.get("role") == "outer":
                boundary.append([[round(p["lat"], 5), round(p["lon"], 5)] for p in m["geometry"]])

out = {
    "streets": [
        {"n": n, "alt": sorted(v["alt"] - {n}), "s": v["segs"], "a": v["addrs"]}
        for n, v in sorted(streets.items())
        if v["segs"]
    ],
    "boundary": boundary,
}
with open("../site/streets.js", "w", encoding="utf-8") as f:
    f.write("window.GIV=" + json.dumps(out, ensure_ascii=False, separators=(",", ":")) + ";\n")

print(len(out["streets"]), "streets,", sum(len(s["s"]) for s in out["streets"]), "segments,",
      sum(len(s["a"]) for s in out["streets"]), "addresses matched")
if unmatched:
    print("unmatched address streets:", dict(sorted(unmatched.items(), key=lambda x: -x[1])[:15]))
