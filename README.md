# כיווני נסיעה – מפת רחובות

A phone web app: a street map colored by direction of travel (8 directions), covering the Tel Aviv District,
the Central District and Judea & Samaria (Israeli localities). Search a street or road, or tap a spot / press 📍,
to get a ready line for a report, e.g. "ברחוב ויצמן 24, גבעתיים, בכיוון נסיעה מצפון לדרום".

- `site/` – the static site to publish (e.g. GitHub Pages). Street data is split per locality in `site/data/`
  and loaded as the map moves; the menu has a button to save the whole region for offline use.
- `data/fetch.py` – downloads OpenStreetMap data per district into `data/raw/` (not committed).
- `data/build_region.py` – builds `site/data/` from `data/raw/`.

Refresh the data:

```sh
cd data
rm -rf raw && python fetch.py      # Overpass is sometimes busy; rerun to resume, finished files are kept
pip install shapely && python build_region.py
```

Data © OpenStreetMap contributors. The street sign on site always decides.
