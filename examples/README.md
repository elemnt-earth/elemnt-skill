# Example output of `make_map`

Produced by:

```bash
python3 elemnt.py place_nearby lat=35.6812 lon=139.7671 radius=0.5 types=food limit=3 out=food.geojson
python3 elemnt.py make_map tile_url=food.geojson geometry=point title="Food nearby" color_by=popularity domain='[0,1]'
```

- `style.json`: MapLibre v8 style. Basemap ELEMNT Earth House (light) from carto.elemnt.earth, `data` source inlined, overlay layer `data-point` colored by `popularity`.
- `map.html`: self-contained preview (MapLibre GL JS 4 + pmtiles from unpkg), opens from `file://`.

Places © Overture Maps Foundation + OpenStreetMap contributors. Basemap © OpenStreetMap (ODbL), Protomaps (BSD).
