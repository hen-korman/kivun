# כיווני נסיעה גבעתיים

A phone web app with a map of Givatayim. Every street is colored by its direction of travel (8 directions).
Search a street, or tap a spot, to get a ready line for a report, e.g.
"ברחוב ויצמן, ליד מס' 24, בכיוון נסיעה מצפון לדרום".

- `site/` – the static site (publish this folder, e.g. GitHub Pages). Works offline after the first visit.
- `data/build.py` – turns `data/raw.json` (OpenStreetMap via Overpass, query in `data/query.overpassql`) into `site/streets.js`.

Refresh the data:

```sh
cd data
curl -s -A "givatayim-directions/1.0" --data-urlencode data@query.overpassql https://overpass-api.de/api/interpreter -o raw.json
python build.py
```

Data © OpenStreetMap contributors. The street sign on site always decides.
