---
name: elemnt
description: ELEMNT ecosystem expert and operator. Knows app.elemnt.earth, place.elemnt.earth, carto.elemnt.earth and the rest; runs the platform like an MCP server with the user's API key (import, schema, tiles, features, views, pipelines, export, jobs, modules), searches places, and turns data into a MapLibre style.json plus HTML map preview.
license: MIT
compatibility: Needs Python 3.8 or newer and network access to app.elemnt.earth, place.elemnt.earth and carto.elemnt.earth. Works in any agent that supports Agent Skills; the same client also runs as an MCP server (elemnt.py mcp).
---

# ELEMNT

This skill makes Claude two things at once:

1. **An operator.** It drives the ELEMNT platform APIs through a small bundled client, `elemnt.py`, that behaves like an MCP server: `tools` lists every tool with its params, and each call returns one JSON object. The user only has to hand over an API key.
2. **An expert.** Section 9 holds the whole ELEMNT ecosystem: the platform, ELEMNT Place, ELEMNT Cartographer, Earth Traffic, GeoDebug, the blog, how the platform is organized, releases, roadmap, JSON Style know-how, and the rules for talking about it. Answer product questions from there; answer questions about the user's own data by calling the tools.
3. **A map maker.** Whenever data lands on the platform (import, tile, or a Place search saved to GeoJSON), ask once whether the user wants a map. If yes, `make_map` builds a MapLibre `style.json` on an ELEMNT Cartographer basemap with the data as an overlay, plus a `map.html` preview (section 6).

## 1. Locate the client (every session, silent)

The client is one stdlib-only Python file, `elemnt.py`, version 1.4.1. It ships in two ways, and the working copy always ends up at `~/.config/elemnt/elemnt.py` so the rest of this skill is the same everywhere:

1. **Plugin install (Claude Code).** `elemnt.py` sits next to this file, in the same `skills/elemnt/` folder of the installed plugin. Copy it into place whenever the working copy is missing or older:

   ```bash
   SRC="${CLAUDE_PLUGIN_ROOT:-$(dirname "$(find ~/.claude/plugins -path '*/skills/elemnt/SKILL.md' 2>/dev/null | head -1)")}"
   [ -f "$SRC/skills/elemnt/elemnt.py" ] && SRC="$SRC/skills/elemnt"
   mkdir -p ~/.config/elemnt
   [ "$(python3 ~/.config/elemnt/elemnt.py --version 2>/dev/null)" = "$(python3 "$SRC/elemnt.py" --version)" ] || cp "$SRC/elemnt.py" ~/.config/elemnt/elemnt.py
   python3 ~/.config/elemnt/elemnt.py --version   # expect 1.4.1
   ```

2. **Any other agent that supports Agent Skills** (Codex, Gemini CLI, Cursor, GitHub Copilot and others). `elemnt.py` sits beside this file in the skill folder. Find that folder (it is where this `SKILL.md` was loaded from), then copy the client the same way: `mkdir -p ~/.config/elemnt && cp <skill folder>/elemnt.py ~/.config/elemnt/elemnt.py`, and check `--version`. If the agent already has the `elemnt` MCP tools connected, skip the shell and call those tools directly: they are the same 69 tools with the same names and arguments.

3. **Pasted skill (Cowork, or a hand-copied SKILL.md).** The build in `dist/SKILL.cowork.md` carries the client verbatim as section 11 at the bottom of the file. If `~/.config/elemnt/elemnt.py` is missing or prints another version, write section 11 to that path.

Do not tell the user about this step. Below, `E` means `python3 ~/.config/elemnt/elemnt.py`.

## 2. First contact: get the API key, then work

1. Run `E whoami`. If it returns `"ok": true` with a `project_id`, skip to the task.
2. If it says not configured, ask the user for their ELEMNT API key in one short question (in Claude: AskUserQuestion with an "I'll paste it" option, the key arrives through Other; in any other agent, or when that tool is unavailable: plain text). Mention where to get one: ELEMNT web console, project or organization settings, API keys (or the Integrate panel). Ask for the base URL only if the user is not on the default `https://app.elemnt.earth`.
3. Save and verify: `E configure '{"api_key":"<key>"}'` (add `"base_url"` when needed). The client stores it in `~/.config/elemnt/config.json` (mode 600) and reads org and project from the key.
4. If the key is organization-scoped (no single project), run `E list_projects`, let the user pick, then `E use_project project=<id>`.
5. Continue the original request straight away. Do not make the user repeat it.

Credential rules: the platform signs the links it returns with the key (`?api_key=...`); the client strips that from everything it prints or saves, so if a key ever shows up in output, stop and report it as a client bug. Never echo the key back, never write it into the user's files, a commit, a doc, or memory, and never print `config.json`. `whoami` shows a masked key; that is the only form to show. When the user wants to disconnect, run `E logout`.

An API key covers the work in this skill: projects, collections, schema, storage, tiles, views, features, jobs, pipelines and modules. Two things need a user token instead: listing or creating organizations, and creating or changing a datastore or a storage target. On a 401/403 there, ask for an `access_token` (from the ELEMNT CLI: `elemnt auth env`) or the `client_id` + `client_secret` of a service client, and pass it to `configure`. `list_orgs` with only a key returns the key's own organization.

## 3. Calling tools

```bash
E tools                                   # catalog (like MCP tools/list)
E <tool> '{"collection":"C1","limit":5}'  # JSON args (like MCP tools/call)
E <tool> collection=C1 limit=5            # key=value, values parsed as JSON when possible
```

Output is `{"ok": true, "result": ...}` or `{"ok": false, "error", "status", "detail"}`; progress for long jobs streams to stderr. Every tool also accepts `org` and `project` to override the defaults for one call.

## 4. What the user says, which tool runs

| User intent | Tool(s) |
|---|---|
| "what projects / layers do I have" | `list_projects`, `list_collections` |
| "show / count / query features", bbox, date, sort | `get_features` (`bbox`, `datetime`, `sortby`, `limit`, `offset`, `out` to save) |
| "import / upload / load / bring in this file or URL" | `import_data` (always tiles, see rule 1); `into` + `replace` to refresh a collection, `crs`, `schema`, `on_invalid` |
| "what fields does it have / add a schema / why was my row rejected" | `get_schema`, `suggest_schema` then `update_collection schema=...`, `collection_stats` |
| "make tiles / PMTiles / vector tiles" | `generate_tiles` (also the rebuild after edits: one tileset per collection, rebuilt in place); `regenerate_tiles`, `delete_tileset` |
| "add / edit / move / delete a feature" | `add_features`, `update_feature`, `replace_feature`, `delete_feature` |
| "export / download as GPKG, GeoJSON, GeoParquet, SHP..." | `export_collection` |
| "is my job done / why did it fail / cancel" | `get_job`, `job_progress`, `wait_job`, `cancel_job`, `list_jobs`, `collection_jobs` |
| "run these steps together / chain import and tiles / save this workflow" | `run_pipeline`, `save_pipeline`, `list_pipelines`, `get_pipeline`, `delete_pipeline` |
| "save this map on ELEMNT / make a view / restyle the view" | `create_view`, `update_view`, `get_view`, `list_views`, `get_style`, `delete_view`, `restore_view` |
| "show it on a map / give me MapLibre code" | `get_tileset` (TileJSON) or `get_features` URL, then write the snippet |
| "run my module / publish a module" | `list_modules`, `get_module`, `run_module`, `register_module` |
| "rename / describe / reorganize a collection" | `update_collection`; delete: `delete_collection`, undo: `restore_collection` |
| "what files are in storage" | `list_files` |
| "find / search places, POIs, restaurants near X, what is at these coordinates" | `place_search`, `place_autocomplete`, `place_nearby`, `place_reverse`, `place_get`, `place_types` (no key; `out=` saves GeoJSON for `import_data`) |
| "basemap, map style, dark map, which styles do you have" | `carto_styles`, `carto_style` |
| "make a map / show it on a map / style.json / preview" | `make_map` (section 6) |
| anything not wrapped | `api` with `method`, `path`, `service` (`management`, `process`, `features`) |

## 5. Operating rules

1. **Imported data always gets tiled.** `import_data` runs import then `generate_tiles` for every collection it wrote, unless the user says import only (`"tile": false`). Leave the zooms unset unless the user asks for a range (section 7), and report the zoom range the job chose.
2. **Tiles are built only by the ELEMNT API.** Every tileset comes from the platform's tile job (`generate_tiles`, `regenerate_tiles`, or `import_data` which calls it). Never build tiles on the local machine (no tippecanoe, ogr2ogr MVT, pmtiles CLI, GDAL, or any script) and never upload a `.pmtiles` / `.mbtiles` / `.mvt` / `.pbf` file or register a tileset by hand. The client refuses tile files and manual tileset registration. If a tile job fails, read its `detail`, adjust zoom or `options`, and rerun the API job; local tiling is not a fallback.
3. **Confirm before destructive calls**: `delete_collection` with `mode=hard`, `delete_feature` with `hard=true`, `import_data` with `replace`, `delete_tileset`, `delete_pipeline`, `delete_module`, `cancel_job` on someone else's work. Soft deletes can proceed; say they can be restored.
4. **Edits and tiles**: after `add_features`, `update_feature`, `replace_feature`, `delete_feature`, tiles are stale. Offer `generate_tiles` (or `regenerate_tiles`); both rebuild the collection's tileset in place and keep its id, so maps that use it need no change. A rebuild on unchanged data ends at once as already up to date; `force_rebuild=true` overrides that.
5. **Inputs**: `import_data` takes a file, a list, a folder, a `.zip` (extracted client side), an `http(s)` GeoJSON URL, or an `uploads/<id>/datasets/` prefix. A Shapefile without `.shx` or `.dbf` is refused before upload; missing `.prj`/`.cpg` is a warning to pass on. A multi-layer GeoPackage becomes one collection per layer. A new collection gets a schema inferred from the file, and every row is checked against it: a row that does not fit is skipped and reported (`on_invalid=skip`, the default) or stops the layer (`on_invalid=fail`). Pass the report on to the user.
6. **Big results**: `get_features` defaults to 10 items. For more, pass `out=<path>` and summarize instead of pasting GeoJSON into chat. Save downloads (`export_collection`, `download_output`, `out=`) into the user's working folder when one is connected.
7. **Reporting**: answer in the user's language. Lead with the outcome: counts, ids, zoom range, where a file was saved. Surface `warnings` and job `detail`. Never invent an id or a URL; use what the tools returned.
8. **Offer a map after data lands.** After `import_data`, `generate_tiles`, `regenerate_tiles`, or a Place search saved with `out=`, ask one short question: make a map of it? (AskUserQuestion: yes with the ELEMNT house basemap, yes dark, yes pick a style, not now). On yes, run section 6 and hand back `style.json` plus the HTML preview. Do not ask twice in one session for the same collection; if the user already said "and map it", skip the question.
9. **Place data carries attribution.** Anything shown or exported from `place_*` keeps "© Overture Maps Foundation + OpenStreetMap contributors"; the client writes it into the GeoJSON and `make_map` keeps it on the map.

## 6. Making a map (`make_map`)

```bash
E make_map collection=<id>                                  # house basemap (light), newest tileset, geometry from the collection
E make_map collection=<id> variant=dark basemap=noir        # any Cartographer style, see carto_styles
E make_map collection=<id> color_by=class values='["motorway","primary"]' label=name
E make_map collection=<id> color_by=population domain='[0,500000]'
E make_map tile_url=./places.geojson geometry=point title="Food nearby"   # a local GeoJSON (inlined), no tileset needed
E make_map collection=<id> embed_key=true                   # private tileset: the page sends x-api-key (keep that file private)
```

What it does: fetches the Cartographer basemap style (default `2026-06-21_elemnt-earth-house`, the ELEMNT house style: warm stone, CVD-safe, English-first labels, electric blue reserved for data), reads the tileset's TileJSON (`tiles`, `vector_layers`, `bounds`) and the collection (`geometryDimension`, `extent`), adds a `data` source, inserts overlay layers below the basemap labels (polygon: fill + outline; line: white casing + line; point: circle with white stroke; optional label layer), writes `<out_dir>/style.json` and `<out_dir>/map.html` (MapLibre 4 from cdnjs with an unpkg fallback, the pmtiles protocol library inlined so the page also works in sandboxed previews and offline caches, inline style, fit to bounds, click popup with properties, "Powered by ELEMNT" badge, OSM + Protomaps credit).

Style choices, in this order:

1. Data color is the ELEMNT accent `#0D3DFF` unless `color`, `color_by` + `values` (Okabe-Ito categorical), or `color_by` + `domain` (light to dark blue ramp) is given. One loud color, everything else quiet: that is the house rule.
2. Basemap by purpose: dashboards and data overlays `2026-06-21_elemnt-earth-house` or the `data-canvas` group (Carbon, Graphite Mono, Grayscale Canvas, Letterpress); wayfinding the `navigation` group (Mariner, Metroline, Wayfinder); print `print-editorial`; dark UIs `night-luxe` (Noir, Aurora, Midas). Run `carto_styles group=<g>` to list them with descriptions.
3. Zoom-responsive widths and radii are already expressions; keep them, tune numbers only.
4. Labels: `label=<property>` adds a symbol layer with Noto Sans (the basemap glyphs cover non-Latin scripts).

Deliver: write the folder into the user's connected folder (or the session outputs), send `map.html` with SendUserFile `display: render` so it previews in place, and give `style.json` as the file to keep. Say which basemap and which properties drive the style. The style is a standard MapLibre v8 document: MapLibre GL JS, react-map-gl, maplibre-gl-leaflet all take it; register the pmtiles protocol first (`maplibregl.addProtocol("pmtiles", new pmtiles.Protocol().tile)`); plain Mapbox GL JS does not read `pmtiles://` without a plugin.

Preview lessons (learned 2026-09-30, baked into the client):

- In-app HTML previews are sandboxed. They allow scripts only from cdnjs.cloudflare.com (unpkg is blocked: `maplibregl is not defined`), and some block WebGL, web workers, or cross-origin tile fetches (`Script error.` with no detail). So `map.html` loads MapLibre from cdnjs with an unpkg fallback, inlines the pmtiles library (not on cdnjs), inlines a local GeoJSON source, checks WebGL before starting, wraps startup in try/catch, and shows an in-page notice naming what was blocked instead of a blank page.
- When the user reports one of those notices, do not debug the sandbox: say the file is fine and ask them to open `map.html` in a normal browser, or give them `style.json` for their own app. The preview is a convenience, the deliverables are the two files.
- Never build tiles to work around a preview problem; the fix is always on the page side.

Private tilesets: the browser must send the API key. Either `update_tileset` to a public visibility (when the data may be public) or rebuild with `embed_key=true` and treat the HTML as a secret. `make_map` warns in both cases.

If a live TileJSON uses different field names, `make_map` says which field it could not find; pass `tile_url` (TileJSON URL, `{z}/{x}/{y}` template, or `.pmtiles` URL) and `source_layer` explicitly.

## 7. Zoom and tuning for tiles

The tile engine, `elemnt-catalyst` (the default since v0.0.4, announced as Ruther Tile), reads the collection before it builds: feature size, shape detail and density. It picks the zoom range itself, builds only the zooms the data needs, and keeps every feature and attribute at every zoom. So the default call is `generate_tiles collection=<id>` with nothing else. Do not send `minzoom` or `maxzoom` unless the user asks for a range: a value you send replaces the engine's own choice.

| Want | Send |
|---|---|
| The engine's own plan (default) | nothing |
| The layer must show at world zoom | `minzoom: 0` |
| A hard ceiling on depth (smaller, faster build) | `maxzoom: <n>` |
| Depth that matches how the data was made | `resolution: "10 m"` or `"1:50000"` (used when `maxzoom` is unset) |
| Smaller tiles, less detail | `options: {"simplification": <n>}` |
| Rebuild although nothing changed | `force_rebuild: true` |

Valid zooms are 0 to 22. Without a ceiling the engine builds to zoom 14 first and then, when the shapes are finer than zoom 14 can show, adds the deeper zooms in a second pass. Point layers build to zoom 14. The job reports an estimate before it builds and uploads each zoom as it completes, so an open map sharpens level by level. Other inputs for both engines: `tile_buffer`, `max_tile_bytes`, `max_features_per_tile`.

`engine` takes `elemnt-catalyst` (the default, no need to send it) or `elemnt-reactor`, the earlier one-pass engine, which caps at zoom 14 and thins dense tiles. Only there do `auto_zoom`, `drop_densest`, `coalesce_densest`, `cluster_densest` and `extend_zooms` apply. Use it only when the user asks for feature thinning.

The client keeps one tileset per collection. `generate_tiles` makes it on the first run; when the collection already has one, it rebuilds that one in place (same id, so maps that use it need no change). `regenerate_tiles` rebuilds only, and fails when there is nothing to rebuild. If a collection holds two or more tilesets, the call stops and lists them: name one with `tileset=`, and offer `delete_tileset` for the extras. When unsure of an input name or type, `get_module module=generate-pmtiles` and read `spec.inputs`.

## 8. Failure playbook

| Symptom | Fix |
|---|---|
| `not configured` | section 2 |
| `place_*` or `carto_*` HTTP 403 from Cloudflare | the request had no browser-like User-Agent; the client sends `elemnt-skill/<version>`, so this only happens with hand-rolled curl. Add `-A elemnt-skill`. |
| `make_map`: `collection has no tileset yet` | run `generate_tiles` first; never build tiles locally |
| `map.html` shows a notice instead of a map (`Script error`, `WebGL is not available`, `Map libraries did not load`) | the viewer is a sandbox that blocks WebGL, web workers, the script CDN, or tile requests. The page explains which. The file itself is fine: open `map.html` in a normal browser (Chrome, Safari, Firefox), or hand the user `style.json` for their own MapLibre app. Do not try to fix the sandbox. |
| `make_map`: basemap renders but the data does not | wrong `source-layer` (check `vector_layers` in `get_tileset`) or a private tileset without the key (`embed_key=true` or make it public) |
| 401 / 403 | key revoked, expired, or out of scope for that project; or the route needs a token (hint says so). Ask for a new key or a token. |
| `no org/project selected` | `list_projects` then `use_project` |
| `unexpected presign response shape` / missing `jobId` | the live API answered in a shape the client does not know. Show the `detail`, adjust `find_list` / `pick` / `output_value` in the client, bump nothing else. |
| `upload of <file> was refused` | read the `detail`: file type or size outside the organization's upload policy, a storage quota, or a path conflict |
| `needs a multipart upload` | the file is over the single-upload size; upload it in the web console, or host it and pass the URL |
| import `success` but `importedCount` is lower than the file | rows that did not fit the collection schema were skipped; the job log lists each with the reason. Fix the data or the schema (`get_schema`), or rerun with `on_invalid=fail` to stop on the first one |
| feature write 400 / 422 with a validation detail | the feature breaks the collection schema (required field, type, or geometry type). `get_schema`, fix the feature, resend |
| tile job `failed` | read `detail` and `job_progress`, then rerun with a `maxzoom` ceiling, a larger `simplification`, or a `resolution`. Never tile locally. |
| tile job ends at once, nothing rebuilt | the tileset is already up to date for the current features; `force_rebuild=true` if the user wants it rebuilt anyway |
| `this collection has two or more tilesets` | pass `tileset=<id>` from the list in `detail`; `delete_tileset` removes extras (confirm first) |
| job `failed` | read `detail` (for example an incomplete dataset report) and `job_progress`; fix the input and rerun |
| `405 CAPABILITY_NOT_SUPPORTED` | the collection sits on a read-only datastore; write into one on a mutable datastore |
| job stays `waiting` | queue busy: `wait_job` later or `cancel_job` |
| presigned PUT 403 | upload URL expired (1 hour): rerun |

## 9. ELEMNT knowledge

Source: the ELEMNT partner corpus and release record, current to release v0.0.4 (20 October 2026), with the API facts re-read from the platform and run against it in December 2026. If a live answer from the API disagrees with this section, the API wins for the user's data; for product claims, say what this section says and that it may have moved on.

### What ELEMNT is

ELEMNT is a cloud-native geospatial data platform, delivered as managed SaaS at app.elemnt.earth with self-serve signup. Its job: get vector geodata in, keep it under a schema that checks every write, edit it on the map, tile it, and serve it through open standards, without running a tile server and without trapping data in a vendor format. Positioning: cloud-native (PMTiles, GeoParquet, COG and Zarr on the roadmap), standards-based (OGC API), pro-developer, anti-lock-in (data leaves in the formats it came in), and version control for data as the direction.

### The ecosystem (public web properties)

| Property | What it is | Use it for |
|---|---|---|
| **elemnt.earth** | Main site and brand hub; marketing pages for each product live under it (`/place`, `/carto`, `/geodebug`) | product questions, links |
| **app.elemnt.earth** | The platform console and API origin (`/api/management/v1.0`, `/api/processes`, `/api/features/v1.0`). Self-serve signup. | everything in sections 2 to 6 |
| **blog.elemnt.earth** | The ELEMNT blog (Ghost): release posts (`/elemnt-v0-0-1/`, `/elemnt-v0-0-2/`, `/elemnt-v0-0-3/`), engineering deep dives (PMTiles, virtual tilesets, 3D air quality, Sentinel-2 workflows, Earth Traffic, GeoDebug tour) | citing how something works |
| **place.elemnt.earth** | **ELEMNT Place**: worldwide place search built entirely from Overture Maps (Places + Divisions). Explorer webapp (MapLibre + Protomaps basemap, category chips, Open Data mode exporting the viewport as GeoJSON or CSV) and a REST API at `/api` with Scalar docs at `/api/docs` (OpenAPI 3.0.3, API v0.1.0). Endpoints: `autocomplete`, `search` (facets, `bbox`, `country`, `types`), `nearby` (radius km), `reverse`, `places/{id}`, `types`, `healthz`. Index about 40.9M places in 182 countries (verified 2026-08-29); typical search 7 to 25 ms; `q=*` takes seconds, never in a demo. Layer types: other, food, hotel, company, health, retail, fuel, education, government. Data: Overture Places (CDLA-Permissive-2.0) + Divisions incl. OSM (ODbL); always attribute. It is a places index, not a geocoding SKU. | `place_*` tools; seed a collection with `out=` then `import_data` |
| **carto.elemnt.earth** | **ELEMNT Cartographer** (Carto): free, open basemap style gallery. 49 styles in 9 groups (foundation 6, data-canvas 4, navigation 3, outdoor 4, event-seasonal 6, print-editorial 7, night-luxe 6, neon-retrotech 6, soft-calm 7; directory generated 20 October 2026, so call `carto_styles` for the live list). 37 styles come in light and dark, 8 are dark only (Aurora, Cyberpunk, Deep Cool Dark, Terminal, Vaporwave, Flashbulb, Thermal, Fjord) and 4 are light only; when a style lacks the variant asked for, `carto_style` returns the one it has and says so. Each directory entry carries a `status` (`ready` or `published` for finished styles, `draft` or `seed` for work in progress): prefer finished ones for a user's map. Newest: Fjord, a dark basemap made for dark app themes with bilingual labels (English plus the local name). Every one is a MapLibre v8 style on ONE OSM PMTiles file (`pmtiles://https://s3-public.elemnt.earth/elemnt-opendata/OSM/latest.pmtiles`, Protomaps basemaps v4 schema: layers `earth, landcover, landuse, water, roads, buildings, boundaries, places`; type in `kind`, water areas carry `kind_detail`). Glyphs `.../styles/fonts/{fontstack}/{range}.pbf`, sprites `.../styles/sprites/v4/{light,dark}`. Style URL `https://carto.elemnt.earth/<id>/style.json` and `style.dark.json`; directory at `/styles-directory.json`; usage doc at `/USE.md`. No API key, no tile server. CVD-safe by construction (hierarchy from lightness and line width, not hue). Credits required: "Powered by ELEMNT" badge bottom left, OSM (ODbL) + Protomaps (BSD) bottom right. Naming note: "Carto" collides with the competitor CARTO; say "ELEMNT Cartographer" in public copy. | `carto_styles`, `carto_style`, basemap of `make_map` |
| **traffic.elemnt.earth** | **Earth Traffic**: free open archive of road congestion replay from anonymous probe vehicles (3.4 billion GPS points, five years, hour-by-hour replay, sub-second responses in one browser tab). Engineering proof of the hex datastore (ClickHouse) + PMTiles serving architecture. | examples of PMTiles at scale |
| **geodebug.io** | **GeoDebug**: a free geo data inspector from the team behind ELEMNT (open PMTiles, GeoParquet, COG and tile endpoints in the browser; eleven service types, four render engines, one URL box). Separate brand and domain. | checking a tileset or file before import |
| Official channels | X, LinkedIn, Facebook, GitHub (links in the marketing KB) | |

How they fit: the platform (app) stores, versions, tiles and serves a customer's vector data; Cartographer supplies the basemap and the style language; Place supplies reference POIs to enrich or seed a collection; Earth Traffic and GeoDebug are public proofs and tools. A typical loop: search Place, save GeoJSON, `import_data` (tiles built by the platform), `make_map` on a Cartographer basemap, hand over `style.json`.

### How it is organized

- **Organization**: the tenant. Members, email invitations, owner transfer, upload policy (allowed file types and size limits), branded system email, API keys and service accounts.
- **Project**: groups work inside an organization; can be transferred to another organization.
- **Collection**: a layer of features with a managed schema (JSON Schema). Since v0.0.4 every newly imported collection gets a schema inferred from the file, and every write is checked against it, whether it comes from the map, the Features API, or an import job: required fields must be present, values must match their declared types, and the geometry must be of the allowed type. The schema also declares the geometry type the collection accepts and the coordinate precision features are stored with. An older collection without a schema keeps working and can take one from a suggestion built by sampling its data (`suggest_schema`; nothing is applied until it is saved). Collections nest in a parent and child hierarchy, carry extent, CRS, keywords, and geometry dimension (0 point, 1 line, 2 polygon, 3 solid). Soft delete with restore, hard delete owner-only, a safe-delete guard while jobs run.
- **Feature**: a GeoJSON feature inside a collection, with CRUD through the Features API and editing on the map in the web console (add, delete, reshape, re-attribute, with an attribute table). Deletes are soft by default. Every feature carries six read-only system properties: when it was created and by whom, when it was last updated and by whom, and what kind of account each actor was. They appear in the collection schema and travel with the data.
- **Tileset**: a PMTiles archive the platform generates from a collection with its tile job. One tileset per collection is the working model: the first build makes it and later builds replace it in place under the same id. A tileset is private by default; its TileJSON is at `.../tiles/{id}/tiles.json` and the vector layer is named `features`. One file on object storage, CDN friendly. The engine, `elemnt-catalyst`, plans from the data (section 7). A tileset can be deleted, and its files go with it.
- **View**: a map composition saved on the platform: a camera plus styled layers over collections (simple, categories, or color-range styling), compiled to a MapLibre Style JSON that the platform serves at the view's `style.json`. Views can be listed, created, edited, pinned, archived and restored (`create_view` and friends).
- **Datastore**: where features physically live (MongoDB is the operational driver today). Bring-your-own-datastore is roadmap.
- **Storage**: object storage for files. An S3 or GCS bucket can be registered (with a connection test) as a storage target. Presigned single, multipart, and batch uploads with a confirm step.
- **Job and module**: import, export, and tile generation run as asynchronous jobs, each in its own isolated worker that starts on demand and goes away, on compute separate from serving. Every job reports one progress figure from 0 to 100 covering prepare, run, and finalize; status is waiting, running, success, failed, or dismissed; history stays after completion with inputs, outputs, timeline, and log; live events stream to the console. Modules are the units jobs run: global catalog modules (`import-features`, `export-features`, `generate-pmtiles`, `regenerate-tile`) plus a project-scoped, versioned registry for custom Python modules (`module.py` + `module.yaml`, versions immutable).
- **Pipeline**: several modules run as one job. Steps run in order by default, or in parallel where `dependsOn` allows; a step can read an earlier step's output (`{"$step": n, "output": "name"}`) or a per-run value (`{"$global": "name"}`). A pipeline can be run ad hoc or saved in a project and run again with different globals (`run_pipeline`, `save_pipeline`).
- **Credentials**: API keys scoped to an organization or a single project (create, list, rotate), service accounts for machines, OAuth 2.0 authorization code with PKCE, refresh, revoke, userinfo, and partner-registered OAuth apps. Authentication is JWT plus API keys. Sign in with Google is available on the sign-in page (ELEMNT acts as a standard OpenID Connect relying party; an organization registering its own identity provider is not available yet).

### Formats

Import: GeoPackage, GeoJSON, NDJSON, Shapefile, FlatGeobuf, GeoParquet, by file, ZIP, or URL; the web importer also accepts MapInfo TAB and KML. A file with no CRS of its own that is not in lon/lat needs its CRS named at import (`crs`). Export: GeoPackage, GeoJSON, NDJSON, Shapefile, FlatGeobuf, GeoParquet, KML, KMZ, and MapInfo TAB (Shapefile and TAB arrive zipped), optionally reprojected to a CRS you name; stored data is WGS84. Validation runs before any write, including Shapefile sidecar completeness and the collection schema.

### Standards posture (say it exactly this way)

- OGC API Features Part 1 with the OGC Common landing page and conformance declaration: bbox and datetime filters, sorting, limit and offset paging, GeoJSON or NDJSON output. NDJSON pages hold up to 10,000 features and are gzip-compressed when the client accepts it; GeoJSON pages hold up to 1,000. A parameter the endpoint does not know is rejected, not ignored. Unsupported operations return a clean 405.
- The Features API publishes an OpenAPI 3.0.3 definition at `/api/features/v1.0/api`, advertised as `service-desc`, with the `oas30` conformance class declared.
- Self-declared, not certified: ELEMNT holds no OGC CITE certificate. Never say "certified".
- Only the Features API has an OpenAPI definition; management and processing do not yet.
- OGC API Features Part 2 (CRS by reference) is declared since v0.0.4. Data is stored and served in CRS84 and nothing is reprojected: the parameters accept CRS84 and reject anything else. The conformance page lists only classes a test suite has verified against the service. This is a self-declaration in the form the standard prescribes.
- Part 3 (CQL2), OGC API Tiles, and OGC API Processes are roadmap, dates not announced.

### Release history

- **v0.0.1, 16 July 2026, generally available.** Accounts, OAuth, service accounts, scoped API keys, organizations and projects, object storage targets, collections with schema and hierarchy, import and export in the open formats above, PMTiles generation, jobs with live logs and cancel, OGC API Features Part 1 serving with a MapLibre Style JSON, feature CRUD and NDJSON bulk insert, and a no-code web console.
- **v0.0.2, 5 August 2026.** Real job progress from 0 to 100, realtime notifications over a live event stream, schema typing enforced end to end (the one behavior change: mistyped payloads are now rejected, not coerced), collection list view, reverse-proxy URL fixes.
- **v0.0.3, 11 August 2026.** Job history that stays, jobs-by-collection lookup, shareable job pages, structured job inputs you can re-run; the Integrate panel with ready-to-paste MapLibre GL JS, Leaflet, OpenLayers, and cURL snippets, in-place API keys, and a Run preview; dataset export from the workspace; views management; password reset; capacity test results published (quote them as test results with their caveats, never as a guarantee or SLA).
- **v0.0.4, 20 October 2026.** Data you can trust: a schema on every new collection that checks each write, a suggested schema for existing data, feature editing on the map with an attribute table, per-feature provenance (who created and edited it, and when), the rebuilt tile engine `elemnt-catalyst`, announced as Ruther Tile (zooms planned from the data, no feature or attribute dropped, an estimate before the build, zoom levels published as they complete, rebuilds that skip when nothing changed), tileset delete, sign in with Google, OGC API Features Part 2, NDJSON pages up to 10,000 features with gzip, and pipelines.

### Coming next (no dates unless stated)

- **v0.0.5, in development:** your map, styled and published. Raster collections render in a view, basemaps and layer styles are editable, and a view publishes as an embed with a publishable key. No date: the partner portal Upcoming view carries the live target.
- **Data version control, in development:** branch a feature collection, see its full history, roll back to an earlier state; merge and side by side diff follow. Never attach a quarter to it; the partner portal Upcoming view carries the live target.
- **Q1 2027:** real-time collaborative editing and the full per-feature change history.
- **Roadmap, dates not announced:** bring-your-own-datastore, self-hosting and bring-your-own-cloud, an open processing engine for partner-supplied modules, OGC API Features Part 3 / Tiles / Processes, a public developer documentation site, a hosted MCP server (the client in this skill already runs as a local one: `elemnt.py mcp`), Zarr serving.
- A command-line client (`elemnt`) and a Python SDK for writing modules exist; public install instructions are not published yet, so do not promise one.

### What ELEMNT does not build

No turn-by-turn navigation SDK, no geocoding service, no Street View or panoramic imagery, no first-party imagery, no mobile SDK. Earth observation and commercial imagery are integrated as sources, not produced.

### JSON Style, the language of maps (ELEMNT position, from the FOSS4G talk)

- A vector tile (PBF/MVT, `z/x/y`) carries geometry and attributes in named layers and has no opinion about how it looks; a JSON Style document (MapLibre Style Spec v8, open since the 2021 fork, adopted by OGC as a community standard) tells the renderer what to draw, in which order, at which zooms, from which attributes.
- Root: `version: 8`, `sources` (vector, raster, geojson, raster-dem, image, video), `layers` (ordered, painter's model: last draws on top), `glyphs`, `sprite`. A layer has `id`, `type` (background, fill, line, symbol, circle, raster, heatmap, fill-extrusion), `source`, `source-layer`, `minzoom`/`maxzoom`, `filter`, `layout` (how geometry is placed; recomputes) and `paint` (appearance; transitions).
- Expressions make styles data-driven: `["get", p]`, math, string, decision (`match`, `case`, `coalesce`), ramps (`interpolate`, `step`), `["zoom"]`. The three power patterns: `interpolate` on zoom for widths, `match` on a class for colors, `case` for thresholds. Filters: `==`, `>=`, `all`, `any`, `!`, `has`, `geometry-type`.
- Tooling: Maputnik (visual editor), MapLibre GL JS (renderer), `@maplibre/maplibre-gl-style-spec` (validate), OpenLayers via ol-mapbox-style. ELEMNT compiles a Style JSON per view and serves TileJSON per collection; editing basemaps and layer styles in the console is in development for v0.0.5, not a shipped feature: say so.
- ELEMNT house style rules (Cartographer): backdrop first, data leads; landuse muted, POI clutter and footpaths pruned; labels `coalesce(name:en, name)` with Noto Sans; one accent color reserved for the data or selection; light and dark always both.

### Rules when talking about ELEMNT

- **Pricing:** public pricing has not been announced. Say exactly that. No rates, no "free", no savings math.
- **Customers:** there are no public customers, logos, or testimonials. Never imply adoption or that teams are switching.
- **Maker:** refer to "the team behind ELEMNT". Do not name a parent company.
- **Home market:** no national or regional origin in product positioning; describe audiences by role (a mid-market SaaS team, a national mapping agency, an infrastructure operator).
- **Honesty:** shipped features in present tense; roadmap labelled roadmap with its stated date or "date not announced". Partial stays partial. If you do not know, say so and offer to check the live API.
- **Voice:** confident, technical, no hype words (revolutionary, game-changer, next-gen, best-in-class, leverage).

## 10. API map (for the `api` tool and debugging)

`{MGMT}` = `{base}/api/management/v1.0`, `{PROC}` = `{base}/api/processes`, `{FEAT}` = `{base}/api/features/v1.0`. In `api` paths, `{org}` and `{project}` are filled from config.

- **Auth**: `POST {MGMT}/auth/token` (password grant), `GET {MGMT}/oauth/authorize` (PKCE), `POST {MGMT}/oauth/token` (`authorization_code`, `refresh_token`, `client_credentials`), `POST {MGMT}/oauth/revoke`, `GET {MGMT}/oauth/userinfo`, `GET {MGMT}/oauth/service/me`, `GET {MGMT}/auth/verify` (x-api-key), `POST {MGMT}/auth/switch-org`, sessions `GET|DELETE {MGMT}/sessions[/id]`.
- **Org, project, credentials**: `{MGMT}/organizations[/{org}]`, `{MGMT}/organizations/{org}/projects[/{project}]` (`search, limit, page`), invitations `{MGMT}/organizations/{org}/invitations[/{id}[/resend]]`, OAuth clients `{MGMT}/organizations/{org}/clients` (`appType: web_spa|web_server|native|cli|service`), API keys `{MGMT}/{org}/api-keys[/{id}[/rotate]]` (`scope: project|organization, projectIds, _expiredAt`), resource servers `{MGMT}/organizations/{org}/resource-servers`.
- **Storage**: `POST {MGMT}/storage/files` and `/storage/files/batch` (presign, `onConflict: reject|overwrite|rename`, `declaredSize`; each batch item answers `{path, ok, result | error}` and the upload target is `result.actions.upload` with `href` and the `headers` to send), `PUT <that href>`, `POST /storage/files/{id}/confirm` and `/batch/confirm`, `GET /storage/files?scope=project&projectId&prefix&delimiter`, `GET|DELETE /storage/files/{id}[/download|/dismiss]`, bucket targets `{MGMT}/organizations/{org}/storages[/test|/{id}/sync]`.
- **Datastores**: `{MGMT}/organizations/{org}/datastores[/test|/{id}[/test|/tables|/collections]]`.
- **Collections**: `{MGMT}/organizations/{org}/projects/{project}/collections` (`parent, descendants, sort, limit, offset, status, search, itemType`), POST `{alias, title, description?, itemType?, datastoreId?, schema?, geometryDimension?, keywords?}`, `/{id}` GET PUT PATCH DELETE (`mode=soft|hard, force`), `/{id}/schema`, `/{id}/schema-suggestion`, `/{id}/parent`, `/{id}/restore`, raster assets `/{id}/assets[/{asset}]`. A collection can be addressed by id or alias.
- **Tilesets**: `.../collections/{id}/tiles` GET, `.../tiles/{tileset}` GET PATCH DELETE, `.../tiles/{tileset}/tiles.json`, `.../tiles/{tileset}/{z}/{x}/{y}`. Tilesets are created only by the tile jobs; never POST a tileset or upload tile files. **Views**: `.../projects/{project}/views` GET POST `{alias, name, camera:{center,zoom,bearing?,pitch?}, layers?}`, `/{id}` GET PATCH DELETE, `/{id}/restore`, `/{id}/pin` PUT DELETE, `/{id}/style.json`.
- **Process**: `POST {PROC}/{org}/{project}/{module}/execute {version?, inputs:[{name,value}], outputs?, parameter?}`; pipelines `{PROC}/{org}/{project}/pipelines[/{id}]` GET POST PUT DELETE (`{spec}` or `{yaml}`), run with `POST .../pipelines/execute {globals?, steps}` or `POST .../pipelines/{id}/execute {globals?}`; modules `{PROC}/modules/{org}/{project}[/{id}[/duplicate|/transfer]]`, `/tags`; jobs `{PROC}/jobs[?status]`, `/jobs/{id}`, `/jobs/{id}/progress`, `/jobs/{id}/outputs/{name}`, `GET {PROC}/collections/{id}/jobs`, `POST {PROC}/dismiss/{id}`, `GET {PROC}/health/`. Credentials go in `x-api-key` or `Authorization: Bearer`, never both.
- **Catalog module inputs**: `import-features` `source` (upload prefix or URL), `targets` (JSON: layer name to `{create: title}` or `{existing: id}`, plus `replace`, `crs`, `schema`, `on_invalid`), `insert_batch_size`; outputs `imported_count`, `collections` (`[{collectionId, layer, count, schema}]`). `export-features` `feature`, `format`, `crs`; output `file`. `generate-pmtiles` and `regenerate-tile` `feature`, `tileset`, `minzoom`, `maxzoom`, `resolution`, `simplification`, `tile_buffer`, `max_tile_bytes`, `max_features_per_tile`, `engine` (`elemnt-catalyst` | `elemnt-reactor`), `force_rebuild` (plus the `elemnt-reactor` toggles in section 7); outputs `tileset_id`, `tileset_path`.
- **Features**: `{FEAT}/organizations/{org}/projects/{project}` landing, `/conformance`, `/api` (OpenAPI), `/collections[/{id}[/items[/{fid}]]]` with GET POST PUT PATCH DELETE (`hard`), `/collections/{id}/schema`, `/collections/{id}/stats`, items query `bbox, bbox-crs, crs, datetime, sortby, limit, offset`, NDJSON via `Accept` or `Content-Type: application/x-ndjson`; CITE session tokens `/cite-sessions`.
- **Notifications**: `{MGMT}/notifications[?status]`, `/unread-count`, `/stream` (SSE).
- **Place API** (public, `https://place.elemnt.earth/api`): `GET /autocomplete?q&lat&lon&types&country&limit`, `GET /search?q&bbox&lat&lon&types&country&page&limit`, `GET /nearby?lat&lon&radius&type&country&limit`, `GET /reverse?lat&lon&country`, `GET /places/{id}`, `GET /types?country`, `GET /healthz`; add `debug=1` for the raw search response; OpenAPI at `/api/docs/json`. Send a real User-Agent (Cloudflare blocks the Python default).
- **Cartographer** (public, `https://carto.elemnt.earth`): `/styles-directory.json` (groups, styles with variants, source, license, known_risks), `/<id>/style.json`, `/<id>/style.dark.json`, `/USE.md`.
- Use only the three public services above. Never call a platform path outside `{MGMT}`, `{PROC}` and `{FEAT}` for user work.

## 11. Client (`elemnt.py`)

This is the Cowork build: the client is embedded here so a pasted skill is self-contained. Write it verbatim to `~/.config/elemnt/elemnt.py` when section 1 says so. Stdlib only, Python 3.8+. Field names in presign and job-output responses are inferred, so if a live response differs, fix the helper, not the user's data.

```python
#!/usr/bin/env python3
"""elemnt: command line client and MCP server for the ELEMNT platform APIs (stdlib only).

  python3 elemnt.py tools                         list every tool + its params
  python3 elemnt.py <tool> '{"json":"args"}'      call a tool
  python3 elemnt.py <tool> key=value key2=value2  same, shell friendly (values parsed as JSON when possible)
  python3 elemnt.py mcp                           run as a Model Context Protocol server over stdio

Every call prints one JSON object on stdout: {"ok": true, "result": ...} or
{"ok": false, "error": ..., "status": <http>, "detail": ...}. Progress goes to stderr.
Credentials live in ~/.config/elemnt/config.json (chmod 600) and are never printed.
"""
import json, os, pathlib, secrets, sqlite3, sys, tempfile, time, uuid, zipfile
import urllib.error, urllib.parse, urllib.request

__version__ = "1.4.1"
DEFAULT_BASE = "https://app.elemnt.earth"
PLACE_BASE = "https://place.elemnt.earth/api"
CARTO_BASE = "https://carto.elemnt.earth"
HOUSE_STYLE = "2026-06-21_elemnt-earth-house"
ACCENT = "#0D3DFF"          # ELEMNT electric blue, reserved for the data overlay / selection
HIGHLIGHT = "#E5A853"       # warm amber, hover
# CVD-safe categorical palette (Okabe-Ito), used for color_by on categories
CATEGORICAL = ["#0072B2", "#E69F00", "#009E73", "#CC79A7", "#56B4E9", "#D55E00", "#F0E442", "#999999"]
RAMP = ["#c6dbef", "#4292c6", "#08306b"]   # light to dark blue, sequential
# cdnjs is the CDN that in-app HTML previews allow; unpkg is the fallback. pmtiles is not on cdnjs, so it is inlined.
MAPLIBRE_JS = "https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.js"
MAPLIBRE_CSS = "https://cdnjs.cloudflare.com/ajax/libs/maplibre-gl/4.7.1/maplibre-gl.css"
MAPLIBRE_JS_FALLBACK = "https://unpkg.com/maplibre-gl@4.7.1/dist/maplibre-gl.js"
PMTILES_JS = "https://unpkg.com/pmtiles@4.5.0/dist/pmtiles.js"
CFG_PATH = pathlib.Path(os.environ.get("ELEMNT_CONFIG", "~/.config/elemnt/config.json")).expanduser()
TOOLS = {}


class ToolError(Exception):
    def __init__(self, msg, status=None, detail=None):
        super().__init__(msg)
        self.status, self.detail = status, detail


def log(*a):
    print(*[scrub(str(x)) for x in a], file=sys.stderr, flush=True)


# ------------------------------------------------------------------ config
def load_cfg():
    cfg = {}
    if CFG_PATH.exists():
        try:
            cfg = json.loads(CFG_PATH.read_text())
        except ValueError:
            cfg = {}
    env = {"base_url": "ELEMNT_API_BASE", "api_key": "ELEMNT_API_KEY", "access_token": "ELEMNT_ACCESS_TOKEN",
           "client_id": "ELEMNT_CLIENT_ID", "client_secret": "ELEMNT_CLIENT_SECRET",
           "org_id": "ELEMNT_ORG_ID", "project_id": "ELEMNT_PROJECT_ID"}
    for k, v in env.items():
        if os.environ.get(v):
            cfg[k] = os.environ[v]
    cfg.setdefault("base_url", DEFAULT_BASE)
    return cfg


def save_cfg(cfg):
    CFG_PATH.parent.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in cfg.items() if v not in (None, "") and not k.startswith("_")}
    CFG_PATH.write_text(json.dumps(keep, indent=2))
    os.chmod(CFG_PATH, 0o600)


CFG = load_cfg()


def mask(v):
    return None if not v else (v[:6] + "..." + v[-4:] if len(v) > 12 else "****")


def strip_key(url):
    """Drop the api_key / access_token query parameter the platform signs its links with."""
    if not isinstance(url, str) or "?" not in url:
        return url
    head, q = url.split("?", 1)
    keep = [kv for kv in q.split("&") if kv.split("=", 1)[0] not in ("api_key", "access_token")]
    return head + ("?" + "&".join(keep) if keep else "")


def scrub(text):
    """The platform signs the links it returns with ?api_key=<key>. Never let a credential reach the output."""
    for k in ("api_key", "access_token", "client_secret", "_cc_token"):
        v = CFG.get(k)
        if v and len(v) > 8:
            for name in ("api_key", "access_token"):      # drop the signed query parameter cleanly first
                text = (text.replace(f"?{name}={v}&", "?").replace(f"?{name}={v}", "")
                            .replace(f"&{name}={v}", ""))
            text = text.replace(v, "<redacted>")
    return text


def base():
    return CFG["base_url"].rstrip("/")


def MGMT():
    return CFG.get("mgmt_base") or base() + "/api/management/v1.0"


def PROC():
    return CFG.get("process_base") or base() + "/api/processes"


def FEAT():
    return CFG.get("features_base") or base() + "/api/features/v1.0"


def ensure_org():
    """Read org (and a single project) from the key itself when nothing is stored, e.g. a key given only by env."""
    if CFG.get("org_id") or not CFG.get("api_key") or CFG.get("_verified"):
        return
    CFG["_verified"] = True
    try:
        v = http("GET", MGMT() + "/auth/verify", auth=None, extra_headers={"x-api-key": CFG["api_key"]})
    except ToolError:
        return
    org = deep_find(v, ["orgId", "organizationId", "org_id"])
    projs = deep_find(v, ["projectIds"])
    if org:
        CFG["org_id"] = org
    if isinstance(projs, list) and len(projs) == 1 and isinstance(projs[0], str) and not CFG.get("project_id"):
        CFG["project_id"] = projs[0]


def scope(a):
    ensure_org()
    org = a.get("org") or CFG.get("org_id")
    proj = a.get("project") or CFG.get("project_id")
    if not org or not proj:
        raise ToolError("no org/project selected: run configure with an API key, or use_project")
    return org, proj


# ------------------------------------------------------------------ HTTP
def bearer():
    if CFG.get("access_token"):
        return CFG["access_token"]
    if CFG.get("client_id") and CFG.get("client_secret"):
        if not CFG.get("_cc_token"):
            form = urllib.parse.urlencode({"grant_type": "client_credentials",
                                           "client_id": CFG["client_id"],
                                           "client_secret": CFG["client_secret"]}).encode()
            r = http("POST", MGMT() + "/oauth/token", raw=form,
                     ctype="application/x-www-form-urlencoded", auth=None)
            CFG["_cc_token"] = r.get("access_token") or ""
        return CFG["_cc_token"] or None
    return None


def auth_headers(kind):
    """kind: 'key' prefers x-api-key (Features API); 'jwt' prefers Bearer (Management/Process)."""
    tok = bearer() if kind == "jwt" or not CFG.get("api_key") else None
    if tok:
        return {"Authorization": "Bearer " + tok}
    if CFG.get("api_key"):
        return {"x-api-key": CFG["api_key"]}
    tok = bearer()
    if tok:
        return {"Authorization": "Bearer " + tok}
    raise ToolError("not configured: ask the user for their ELEMNT API key, then run configure")


def http(method, url, body=None, raw=None, ctype="application/json", auth="jwt", query=None,
         accept="application/json", want_bytes=False, extra_headers=None):
    if query:
        q = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in query.items()
             if v not in (None, "")}
        if q:
            url += ("&" if "?" in url else "?") + urllib.parse.urlencode(q, doseq=True)
    headers = {"Accept": accept, "User-Agent": f"elemnt-skill/{__version__} (+https://elemnt.earth)"}
    if auth:
        headers.update(auth_headers(auth))
    if extra_headers:
        headers.update(extra_headers)
    data = raw
    if body is not None:
        data = json.dumps(body).encode()
    if data is not None:
        headers["Content-Type"] = ctype
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=300) as resp:
            payload = resp.read()
            rheaders = dict(resp.headers)
    except urllib.error.HTTPError as e:
        txt = e.read().decode("utf-8", "replace")
        try:
            detail = json.loads(txt)
        except ValueError:
            detail = txt[:2000]
        hint = None
        if e.code in (401, 403):
            hint = ("credential rejected or lacks scope for this route; some routes (collection create, "
                    "file upload) need a user token or service client instead of an API key")
        raise ToolError(f"{method} {url} -> HTTP {e.code}", e.code, {"body": detail, "hint": hint})
    except urllib.error.URLError as e:
        raise ToolError(f"{method} {url} unreachable: {e.reason}")
    if want_bytes:
        return payload, rheaders
    txt = payload.decode("utf-8", "replace")
    if not txt.strip():
        return {}
    try:
        return json.loads(txt)
    except ValueError:
        return {"_raw": txt[:20000]}


# ------------------------------------------------------------------ helpers
B32 = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"


def ulid():
    n = (int(time.time() * 1000) << 80) | secrets.randbits(80)
    return "".join(B32[(n >> (5 * i)) & 31] for i in reversed(range(26)))


def pick(d, *keys):
    for k in keys:
        if isinstance(d, dict) and d.get(k) not in (None, ""):
            return d[k]
    return None


def find_list(r):
    if isinstance(r, list):
        return r
    for k in ("items", "files", "data", "results", "uploads", "progress", "jobs", "modules"):
        v = r.get(k) if isinstance(r, dict) else None
        if isinstance(v, list):
            return v
        if isinstance(v, dict):
            inner = find_list(v)
            if inner:
                return inner
    return []


def deep_find(obj, keys):
    """First value for any of keys anywhere in a nested JSON object."""
    if isinstance(obj, dict):
        for k in keys:
            if obj.get(k) not in (None, "", []):
                return obj[k]
        for v in obj.values():
            r = deep_find(v, keys)
            if r not in (None, "", []):
                return r
    elif isinstance(obj, list):
        for v in obj:
            r = deep_find(v, keys)
            if r not in (None, "", []):
                return r
    return None


def write_out(path, data):
    p = pathlib.Path(path).expanduser()
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, (bytes, bytearray)):
        p.write_bytes(data)
    else:
        p.write_text(scrub(json.dumps(data, ensure_ascii=False)))
    return str(p)


def load_json_arg(v):
    """Accept an object, a JSON string, or a path to a .json/.geojson file."""
    if isinstance(v, (dict, list)):
        return v
    if isinstance(v, str) and pathlib.Path(v).expanduser().is_file():
        return json.loads(pathlib.Path(v).expanduser().read_text())
    return json.loads(v)


# What a parameter means when a tool does not say, its JSON type, and which ones a tool cannot run without.
# Parameters that take more than one shape (an object or a path, a string or a list) carry no type on purpose.
PARAM_DOC = {
    "collection": "collection id or alias", "feature": "feature id", "tileset": "tileset id or alias",
    "view": "view id or alias", "module": "module id or catalog name", "job": "job id", "pipeline": "pipeline id",
    "org": "organization id (default: the configured one)", "project": "project id (default: the configured one)",
    "title": "human-readable title", "name": "display name", "description": "free text description",
    "limit": "maximum number of items to return", "page": "page number, from 1", "offset": "number of items to skip",
    "search": "text filter", "tag": "only items with this tag", "timeout": "seconds to wait before returning",
    "country": "ISO 3166 two-letter country filter, e.g. JP", "datetime": "RFC 3339 instant or interval, e.g. 2026-01-01T00:00:00Z/..",
    "parent_id": "id of the parent collection", "extent": "OGC extent object {spatial: {bbox: [[w,s,e,n]]}}",
    "schema": "JSON Schema object for the collection", "geometry_dimension": "0 point, 1 line, 2 polygon, 3 solid",
    "keywords": "list of keywords", "camera": "{center:[lon,lat], zoom, bearing?, pitch?}",
    "layers": "list of view layers, same shape as create_view",
}
PARAM_TYPE = dict(
    [(k, "integer") for k in ("limit", "page", "offset", "minzoom", "maxzoom", "timeout", "tail", "insert_batch_size",
                              "geometry_dimension")] +
    [(k, "number") for k in ("lat", "lon", "radius")] +
    [(k, "boolean") for k in ("wait", "tile", "replace", "force_rebuild", "auto_zoom", "hard", "force", "embed_key")] +
    [(k, "string") for k in (
        "collection", "feature", "tileset", "view", "module", "job", "pipeline", "alias", "title", "name", "description",
        "q", "country", "types", "format", "crs", "engine", "resolution", "variant", "style", "basemap", "out", "out_dir",
        "api_key", "base_url", "access_token", "client_id", "client_secret", "org", "project", "method", "path", "service",
        "prefix", "delimiter", "status", "search", "tag", "tags", "into", "layer", "on_invalid", "mode", "color", "color_by",
        "label", "source_layer", "tile_url", "datetime", "sortby", "sort", "bbox", "yaml", "version", "group", "geometry",
        "item_type", "parent", "parent_id", "datastore_id", "id", "module_py", "module_yaml", "requirements", "type")])
_C, _CF, _CT = ["collection"], ["collection", "feature"], ["collection", "tileset"]
REQUIRED = {
    "get_collection": _C, "update_collection": _C, "delete_collection": _C, "restore_collection": _C, "get_schema": _C,
    "suggest_schema": _C, "collection_stats": _C, "collection_jobs": _C, "list_tilesets": _C, "generate_tiles": _C,
    "regenerate_tiles": _C, "export_collection": _C, "get_features": _C, "create_collection": ["alias"],
    "get_feature": _CF, "update_feature": _CF, "delete_feature": _CF, "add_features": ["collection", "geojson"],
    "replace_feature": ["collection", "feature", "geojson"],
    "get_job": ["job"], "job_progress": ["job"], "wait_job": ["job"], "cancel_job": ["job"], "download_output": ["job"],
    "upload_files": ["paths"], "import_data": ["source"],
    "get_tileset": _CT, "delete_tileset": _CT, "update_tileset": _CT,
    "get_module": ["module"], "run_module": ["module"], "delete_module": ["module"],
    "register_module": ["module_py", "module_yaml"],
    "get_style": ["view"], "get_view": ["view"], "update_view": ["view"], "delete_view": ["view"], "restore_view": ["view"],
    "create_view": ["alias", "camera"], "get_pipeline": ["pipeline"], "delete_pipeline": ["pipeline"],
    "api": ["path"], "place_nearby": ["lat", "lon"], "place_reverse": ["lat", "lon"], "place_get": ["id"],
    "place_autocomplete": ["q"],
}


def tool(name, desc, params=None):
    def deco(fn):
        filled = {k: (v or PARAM_DOC.get(k, k.replace("_", " "))) for k, v in (params or {}).items()}
        TOOLS[name] = {"fn": fn, "description": desc, "params": filled}
        return fn
    return deco


# ------------------------------------------------------------------ setup tools
@tool("configure", "Save credentials and defaults, then verify. Call first with the user's API key.",
      {"api_key": "project/org API key (x-api-key)", "base_url": f"API origin, default {DEFAULT_BASE}",
       "access_token": "optional user Bearer token (elemnt auth env)",
       "client_id": "optional service client id", "client_secret": "optional service client secret",
       "org": "optional default org id", "project": "optional default project id"})
def t_configure(a):
    mapping = {"api_key": "api_key", "base_url": "base_url", "access_token": "access_token",
               "client_id": "client_id", "client_secret": "client_secret", "org": "org_id", "project": "project_id"}
    for src, dst in mapping.items():
        if a.get(src):
            CFG[dst] = a[src].rstrip("/") if src == "base_url" else a[src]
    save_cfg(CFG)
    who = t_whoami({})
    save_cfg(CFG)
    return who


@tool("whoami", "Verify the stored credential and show the active org/project (secrets masked).")
def t_whoami(a):
    info = {"base_url": base(), "api_key": mask(CFG.get("api_key")),
            "access_token": mask(CFG.get("access_token")), "client_id": CFG.get("client_id"),
            "config_file": str(CFG_PATH)}
    verify = None
    if CFG.get("api_key"):
        verify = http("GET", MGMT() + "/auth/verify", auth=None,
                      extra_headers={"x-api-key": CFG["api_key"]})
        org = deep_find(verify, ["orgId", "organizationId", "org_id"])
        projs = deep_find(verify, ["projectIds", "projects", "projectId", "project_id"])
        if isinstance(projs, str):
            projs = [projs]
        if isinstance(projs, list):
            projs = [p if isinstance(p, str) else pick(p, "id", "projectId") for p in projs]
        if org and not CFG.get("org_id"):
            CFG["org_id"] = org
        if projs and len(projs) == 1 and not CFG.get("project_id"):
            CFG["project_id"] = projs[0]
        info["key_projects"] = projs
    elif bearer():
        verify = http("GET", MGMT() + "/userinfo")
    info.update({"org_id": CFG.get("org_id"), "project_id": CFG.get("project_id"), "verify": verify})
    if not CFG.get("project_id"):
        info["next"] = "project not fixed by the key: call list_projects then use_project"
    return info


@tool("use_project", "Set the default org/project for later calls.",
      {"project": "project id (required)", "org": "org id (optional if already set)"})
def t_use_project(a):
    if not a.get("project"):
        raise ToolError("project is required")
    CFG["project_id"] = a["project"]
    if a.get("org"):
        CFG["org_id"] = a["org"]
    save_cfg(CFG)
    return {"org_id": CFG.get("org_id"), "project_id": CFG["project_id"]}


@tool("logout", "Delete the stored credential file.")
def t_logout(a):
    existed = CFG_PATH.exists()
    if existed:
        CFG_PATH.unlink()
    return {"removed": existed}


@tool("health", "Liveness of the Management, Process and Features services (no auth).")
def t_health(a):
    out = {}
    for name, url in (("management", MGMT() + "/health"), ("process", PROC() + "/health/"),
                      ("features", FEAT() + "/health")):
        try:
            out[name] = http("GET", url, auth=None)
        except ToolError as e:
            out[name] = {"error": str(e)}
    return out


# ------------------------------------------------------------------ org / project / collections
@tool("list_orgs", "Organizations visible to the credential.", {"limit": "default 20", "page": "from 1"})
def t_list_orgs(a):
    if CFG.get("api_key") and not bearer():
        v = http("GET", MGMT() + "/auth/verify", auth=None, extra_headers={"x-api-key": CFG["api_key"]})
        return {"organizations": [{"id": deep_find(v, ["orgId", "organizationId", "org_id"])}],
                "note": "an API key belongs to one organization and cannot list others; use a user token for that"}
    return http("GET", MGMT() + "/organizations", query={"limit": a.get("limit", 20), "page": a.get("page", 1)})


@tool("list_projects", "Projects in the org.", {"search": "text filter", "limit": "default 20", "page": "from 1", "org": ""})
def t_list_projects(a):
    ensure_org()
    org = a.get("org") or CFG.get("org_id") or ""
    if not org:
        raise ToolError("org unknown: pass org or run list_orgs")
    return http("GET", f"{MGMT()}/organizations/{org}/projects",
                query={"search": a.get("search"), "limit": a.get("limit", 20), "page": a.get("page", 1)})


@tool("get_project", "Project details.", {"project": "", "org": ""})
def t_get_project(a):
    org, proj = scope(a)
    return http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}")


@tool("list_collections", "Collections in the project (OGC collections object).",
      {"parent": "'root' or a collection id", "descendants": "'all' with parent", "search": "",
       "sort": "e.g. createdAt:desc", "limit": "default 100", "offset": "", "status": "'deleted' for trash"})
def t_list_collections(a):
    org, proj = scope(a)
    q = {k: a.get(k) for k in ("parent", "descendants", "search", "sort", "offset", "status")}
    q["limit"] = a.get("limit", 100)
    r = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections", query=q)
    cols = r.get("collections") if isinstance(r, dict) else None
    if isinstance(cols, list) and not a.get("full"):
        return {"count": len(cols), "collections": [
            {k: c.get(k) for k in ("id", "alias", "title", "itemType", "geometryDimension", "description")}
            for c in cols], "hint": "pass full=true for links/extent/schema"}
    return r


@tool("get_collection", "One collection (metadata, extent, schema, links).", {"collection": "id or alias"})
def t_get_collection(a):
    org, proj = scope(a)
    return http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}")


@tool("create_collection", "Create an empty collection (an API key is enough).",
      {"alias": "required, ^[A-Za-z0-9._-]+$", "title": "default: the alias",
       "datastore_id": "optional; omit for the platform default datastore",
       "description": "", "parent_id": "", "item_type": "feature|tile|coverage",
       "schema": "JSON Schema object", "geometry_dimension": "0 point,1 line,2 polygon,3 solid",
       "keywords": "list"})
def t_create_collection(a):
    org, proj = scope(a)
    body = {"alias": a["alias"], "title": a.get("title") or a["alias"], "datastoreId": a.get("datastore_id"),
            "description": a.get("description"), "parentId": a.get("parent_id"),
            "itemType": a.get("item_type", "feature"), "schema": a.get("schema"),
            "geometryDimension": a.get("geometry_dimension"), "keywords": a.get("keywords")}
    return http("POST", f"{MGMT()}/organizations/{org}/projects/{proj}/collections",
                {k: v for k, v in body.items() if v is not None})


@tool("update_collection", "Patch collection metadata (title, description, extent, schema, keywords).",
      {"collection": "id", "title": "", "description": "", "extent": "", "schema": "",
       "geometry_dimension": "", "keywords": ""})
def t_update_collection(a):
    org, proj = scope(a)
    body = {"title": a.get("title"), "description": a.get("description"), "extent": a.get("extent"),
            "schema": a.get("schema"), "geometryDimension": a.get("geometry_dimension"),
            "keywords": a.get("keywords")}
    return http("PATCH", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}",
                {k: v for k, v in body.items() if v is not None})


@tool("delete_collection", "Delete a collection. Default soft (restorable). DESTRUCTIVE with mode=hard.",
      {"collection": "id", "mode": "soft|hard", "force": "true to purge a non-empty collection (hard only)"})
def t_delete_collection(a):
    org, proj = scope(a)
    return http("DELETE", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}",
                query={"mode": a.get("mode", "soft"), "force": "true" if a.get("force") else None})


@tool("restore_collection", "Restore a soft-deleted collection.", {"collection": "id"})
def t_restore_collection(a):
    org, proj = scope(a)
    return http("POST", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}/restore")


@tool("get_schema", "JSON Schema of a collection (user fields plus the read-only system fields).",
      {"collection": "id or alias"})
def t_get_schema(a):
    return http("GET", feat_url(a, "collections", a["collection"], "schema"), auth="key")


@tool("suggest_schema", "Propose a schema for a collection that already holds data (samples it; nothing is applied). "
                        "Review it with the user, then save with update_collection schema=<object>.",
      {"collection": "id or alias"})
def t_suggest_schema(a):
    org, proj = scope(a)
    return http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}/schema-suggestion")


@tool("collection_stats", "Feature count and summary statistics of a collection (Features API).",
      {"collection": "id or alias"})
def t_collection_stats(a):
    return http("GET", feat_url(a, "collections", a["collection"], "stats"), auth="key")


@tool("list_datastores", "Datastores registered in the org.", {"type": "e.g. mongodb", "search": ""})
def t_list_datastores(a):
    org = a.get("org") or CFG.get("org_id")
    return http("GET", f"{MGMT()}/organizations/{org}/datastores",
                query={"type": a.get("type"), "search": a.get("search"), "limit": a.get("limit", 100)})


# ------------------------------------------------------------------ features (OGC API Features)
def feat_url(a, *parts):
    org, proj = scope(a)
    return "/".join([f"{FEAT()}/organizations/{org}/projects/{proj}"] + [str(p) for p in parts])


@tool("get_features", "Query features (GeoJSON). Extra keys pass through as OGC query params.",
      {"collection": "id or alias", "bbox": "minx,miny,maxx,maxy", "limit": "default 10",
       "offset": "", "datetime": "", "sortby": "e.g. -id", "out": "optional file path to save full GeoJSON"})
def t_get_features(a):
    known = {"collection", "out", "org", "project"}
    q = {k: v for k, v in a.items() if k not in known}
    q.setdefault("limit", 10)
    r = http("GET", feat_url(a, "collections", a["collection"], "items"), query=q, auth="key")
    feats = r.get("features", []) if isinstance(r, dict) else []
    summary = {"numberMatched": r.get("numberMatched"), "numberReturned": r.get("numberReturned", len(feats))}
    if a.get("out"):
        summary["saved"] = write_out(a["out"], r)
        return summary
    summary["features"] = feats
    return summary


@tool("get_feature", "One feature by id.", {"collection": "", "feature": "feature id"})
def t_get_feature(a):
    return http("GET", feat_url(a, "collections", a["collection"], "items", a["feature"]), auth="key")


@tool("add_features", "Insert features: a Feature, FeatureCollection, or path to a .geojson file.",
      {"collection": "", "geojson": "object, JSON string, or file path"})
def t_add_features(a):
    g = load_json_arg(a["geojson"])
    if isinstance(g, dict) and g.get("type") == "Feature":
        g = {"type": "FeatureCollection", "features": [g]}
    return http("POST", feat_url(a, "collections", a["collection"], "items"), g, auth="key")


@tool("update_feature", "Partial update (merge) of properties and/or geometry.",
      {"collection": "", "feature": "", "properties": "object", "geometry": "GeoJSON geometry"})
def t_update_feature(a):
    body = {k: a[k] for k in ("properties", "geometry") if a.get(k) is not None}
    http("PATCH", feat_url(a, "collections", a["collection"], "items", a["feature"]), body, auth="key")
    return {"updated": a["feature"], "hint": "tiles do not refresh by themselves: run regenerate_tiles when done editing"}


@tool("replace_feature", "Full replacement of a feature.", {"collection": "", "feature": "", "geojson": "Feature"})
def t_replace_feature(a):
    http("PUT", feat_url(a, "collections", a["collection"], "items", a["feature"]), load_json_arg(a["geojson"]), auth="key")
    return {"replaced": a["feature"]}


@tool("delete_feature", "Delete one feature. Soft by default; hard=true is permanent.",
      {"collection": "", "feature": "", "hard": "true|false"})
def t_delete_feature(a):
    http("DELETE", feat_url(a, "collections", a["collection"], "items", a["feature"]),
         query={"hard": "true" if a.get("hard") else "false"}, auth="key")
    return {"deleted": a["feature"], "hard": bool(a.get("hard"))}


@tool("conformance", "OGC conformance classes of the project's Features API.")
def t_conformance(a):
    return http("GET", feat_url(a, "conformance"), auth="key")


# ------------------------------------------------------------------ jobs
def job_view(r):
    return r.get("job") if isinstance(r, dict) and isinstance(r.get("job"), dict) else r


def run_job(module, inputs, org, proj, version=None, wait=True, timeout=3600):
    body = {"inputs": inputs}
    if version:
        body["version"] = version
    r = http("POST", f"{PROC()}/{org}/{proj}/{module}/execute", body)
    jid = pick(r, "jobId", "id")
    if not jid:
        raise ToolError(f"{module}: no jobId in response", detail=r)
    log(f"{module} queued: jobId={jid}")
    return wait_for(jid, timeout) if wait else {"jobId": jid, "status": "queued"}


def wait_for(jid, timeout=3600):
    t0, seen, delay = time.time(), 0, 2
    while True:
        job = job_view(http("GET", f"{PROC()}/jobs/{jid}"))
        try:
            feed = find_list(http("GET", f"{PROC()}/jobs/{jid}/progress"))
        except ToolError:
            feed = []
        for e in feed[seen:]:
            log(f"  [{e.get('source', '')}] {e.get('stage') or e.get('level') or ''}: {e.get('message', '')}")
        seen = max(seen, len(feed))
        st = (job.get("status") or "").lower()
        if st in ("success", "skipped"):
            job.setdefault("jobId", jid)
            return job
        if st in ("failed", "dismissed", "error", "cancelled"):
            raise ToolError(f"job {jid} {st}", detail=job.get("detail") or job)
        if time.time() - t0 > timeout:
            return {"jobId": jid, "status": st, "note": "still running; call wait_job or get_job later"}
        time.sleep(delay)
        delay = min(delay * 1.5, 15)


def output_value(job, name):
    for o in job.get("outputs") or []:
        if o.get("name") == name:
            return pick(o, "value", "data", "result", "id") or o
    res = job.get("result") or job.get("results") or {}
    return res.get(name) if isinstance(res, dict) else None


@tool("list_jobs", "Recent jobs.", {"status": "waiting|running|success|failed|dismissed|skipped", "limit": "", "offset": ""})
def t_list_jobs(a):
    return http("GET", f"{PROC()}/jobs", query={"status": a.get("status"), "limit": a.get("limit", 20), "offset": a.get("offset")})


@tool("get_job", "Job status, heartbeat, failure detail and outputs.", {"job": "job id"})
def t_get_job(a):
    return http("GET", f"{PROC()}/jobs/{a['job']}")


@tool("job_progress", "Run log of a job (system stages + module output).", {"job": "", "tail": "default 30"})
def t_job_progress(a):
    feed = find_list(http("GET", f"{PROC()}/jobs/{a['job']}/progress"))
    return feed[-int(a.get("tail", 30)):]


@tool("wait_job", "Block until a job finishes (success returns the job).", {"job": "", "timeout": "seconds, default 3600"})
def t_wait_job(a):
    return wait_for(a["job"], int(a.get("timeout", 3600)))


@tool("cancel_job", "Dismiss / cancel a job.", {"job": ""})
def t_cancel_job(a):
    return http("POST", f"{PROC()}/dismiss/{a['job']}")


@tool("collection_jobs", "Jobs that read or wrote one collection (import, export, tiles).", {"collection": "id"})
def t_collection_jobs(a):
    return http("GET", f"{PROC()}/collections/{a['collection']}/jobs")


@tool("download_output", "Download a job output file.", {"job": "", "name": "output name, e.g. file", "out": "local path"})
def t_download_output(a):
    data, h = http("GET", f"{PROC()}/jobs/{a['job']}/outputs/{a.get('name', 'file')}", want_bytes=True, accept="*/*")
    out = a.get("out")
    if not out:
        cd = h.get("Content-Disposition", "")
        fname = cd.split("filename=")[-1].strip('"; ') if "filename=" in cd else f"{a['job']}_{a.get('name', 'file')}"
        out = fname
    return {"saved": write_out(out, data), "bytes": len(data)}


# ------------------------------------------------------------------ upload / import / tiles
SHP_SIDECARS = {".shx", ".dbf", ".prj", ".cpg", ".sbn", ".sbx", ".qix", ".xml"}
TAB_SIDECARS = {".dat", ".map", ".id", ".ind"}
DATA_EXT = {".geojson", ".json", ".gpkg", ".shp", ".parquet", ".geoparquet", ".fgb", ".ndjson", ".geojsonl", ".tab"}
TILE_EXT = {".pmtiles", ".mbtiles", ".mvt", ".pbf"}
NO_LOCAL_TILES = ("tiles are built only by the ELEMNT API (generate_tiles / regenerate_tiles); "
                  "upload the source vector data instead of pre-built tiles")


def gather(paths):
    out = []
    for s in paths:
        p = pathlib.Path(s).expanduser()
        if not p.exists():
            raise ToolError(f"input not found: {p}")
        if p.is_dir():
            out += [f for f in sorted(p.rglob("*")) if f.is_file() and not f.name.startswith(".")]
        elif p.suffix.lower() == ".zip":
            tmp = pathlib.Path(tempfile.mkdtemp(prefix="elemnt_zip_"))
            with zipfile.ZipFile(p) as z:
                z.extractall(tmp)
            out += [f for f in sorted(tmp.rglob("*"))
                    if f.is_file() and "__MACOSX" not in f.parts and not f.name.startswith(".")]
        else:
            out.append(p)
            sides = SHP_SIDECARS if p.suffix.lower() == ".shp" else TAB_SIDECARS if p.suffix.lower() == ".tab" else set()
            out += [s2 for s2 in p.parent.glob(p.stem + ".*") if s2 != p and s2.suffix.lower() in sides]
    tiles = [f.name for f in out if f.suffix.lower() in TILE_EXT]
    if tiles:
        raise ToolError(NO_LOCAL_TILES, detail={"refused": tiles})
    seen, uniq = set(), []
    for f in out:
        if f.name not in seen:
            seen.add(f.name)
            uniq.append(f)
    return uniq


def preflight(files):
    names = {f.name.lower() for f in files}
    data = [f for f in files if f.suffix.lower() in DATA_EXT]
    if not data:
        raise ToolError("no vector data file found (GeoJSON, GeoPackage, Shapefile, GeoParquet, FlatGeobuf, NDJSON, TAB)")
    warns = []
    for f in files:
        if f.suffix.lower() == ".shp":
            miss = [e for e in (".shx", ".dbf") if f.stem.lower() + e not in names]
            if miss:
                raise ToolError(f"shapefile {f.name} is missing {', '.join(miss)}; upload the full set")
            soft = [e for e in (".prj", ".cpg") if f.stem.lower() + e not in names]
            if soft:
                warns.append(f"{f.name}: no {', '.join(soft)} (CRS / encoding will be guessed)")
    return data, warns


def gpkg_layers(path):
    try:
        con = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        rows = con.execute("SELECT table_name FROM gpkg_contents WHERE data_type='features'").fetchall()
        con.close()
        return [r[0] for r in rows]
    except sqlite3.Error:
        return []


def upload(files, proj):
    prefix = f"uploads/{ulid()}/datasets/"
    items = [{"path": prefix + f.name, "declaredSize": f.stat().st_size} for f in files]
    log(f"presign {len(items)} file(s) -> {prefix}")
    r = http("POST", MGMT() + "/storage/files/batch", {"projectId": proj, "onConflict": "overwrite", "items": items})
    entries = find_list(r)
    if len(entries) != len(files):
        raise ToolError("unexpected presign response shape (adjust find_list/pick keys)", detail=r)
    by_path = {pick(e, "path", "key", "objectPath"): e for e in entries}
    ids = []
    for i, f in enumerate(files):
        e = by_path.get(prefix + f.name) or entries[i]
        if e.get("ok") is False:
            raise ToolError(f"upload of {f.name} was refused", detail=e.get("error") or e)
        res = e.get("result") if isinstance(e.get("result"), dict) else e
        if res.get("mode") == "multipart":
            raise ToolError(f"{f.name} needs a multipart upload, which this client does not do yet; "
                            "upload it in the web console or pass an http(s) URL", detail={"path": res.get("path")})
        act = ((res.get("actions") or {}).get("upload") or {}) if isinstance(res.get("actions"), dict) else {}
        url = act.get("href") or pick(res, "uploadUrl", "presignedUrl", "url", "putUrl", "signedUrl", "href")
        fid = pick(res, "fileId", "id")
        if not url or not fid:
            raise ToolError("presign entry lacks url/fileId (adjust pick keys)", detail=e)
        put_headers = {"Content-Type": "application/octet-stream"}
        put_headers.update(act.get("headers") or {})
        url = urllib.parse.urljoin(MGMT() + "/", url)
        size = f.stat().st_size
        log(f"  PUT {f.name} ({size:,} bytes)")
        with open(f, "rb") as fh:
            req = urllib.request.Request(url, data=fh, method="PUT", headers=dict(put_headers, **{
                "Content-Length": str(size), "User-Agent": f"elemnt-skill/{__version__}"}))
            try:
                urllib.request.urlopen(req, timeout=3600).read()
            except urllib.error.HTTPError as err:
                raise ToolError(f"upload of {f.name} failed: HTTP {err.code}", err.code,
                                err.read().decode("utf-8", "replace")[:1500])
        ids.append(fid)
    http("POST", MGMT() + "/storage/files/batch/confirm", {"fileIds": ids})
    return prefix


def tile_inputs(cid, a, tileset=None):
    inputs = [{"name": "feature", "value": cid}]
    if tileset:
        inputs.append({"name": "tileset", "value": tileset})
    for k in ("minzoom", "maxzoom"):
        if a.get(k) not in (None, ""):
            inputs.append({"name": k, "value": int(a[k])})
    for k in ("engine", "resolution"):
        if a.get(k) not in (None, ""):
            inputs.append({"name": k, "value": a[k]})
    for k in ("auto_zoom", "force_rebuild"):
        if a.get(k) in (True, "true", 1, "1"):
            inputs.append({"name": k, "value": True})
    sent = {i["name"] for i in inputs}
    for k, v in (a.get("options") or {}).items():
        if k not in sent:
            inputs.append({"name": k, "value": v})
    return inputs


def do_tiles(cid, a, org, proj, tileset=None, regenerate=False):
    if not tileset:
        # keep one tileset per collection: when one exists, rebuild it in place instead of adding another
        try:
            lst = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{cid}/tiles")
            have = (lst.get("tilesets") if isinstance(lst, dict) else None) or find_list(lst) or []
        except ToolError:
            have = []
        if len(have) == 1:
            tileset, regenerate = pick(have[0], "id", "tilesetId", "alias"), True
        elif len(have) > 1:
            raise ToolError("this collection has two or more tilesets: pass tileset=<id> to rebuild one "
                            "(delete_tileset removes the ones you do not need)",
                            detail=[{"id": t.get("id"), "alias": t.get("alias"), "updatedAt": t.get("updatedAt")} for t in have])
        elif regenerate:
            raise ToolError("this collection has no tileset to rebuild yet: run generate_tiles")
    module = "regenerate-tile" if regenerate else "generate-pmtiles"
    job = run_job(module, tile_inputs(cid, a, tileset), org, proj,
                  wait=a.get("wait", True), timeout=int(a.get("timeout", 3600)))
    if job.get("status") == "skipped":
        return {"collectionId": cid, "jobId": job.get("jobId"), "status": "skipped",
                "note": "the platform skipped this run; read get_job for the reason"}
    if job.get("status") != "success":
        return job
    tid = output_value(job, "tileset_id") or tileset
    meta = None
    if isinstance(tid, str):
        try:
            meta = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{cid}/tiles/{tid}")
        except ToolError as e:
            meta = {"error": str(e)}
    return {"collectionId": cid, "tilesetId": tid, "tilesetPath": output_value(job, "tileset_path"),
            "jobId": job.get("jobId"), "tileset": meta}


TILE_PARAMS = {"minzoom": "0 to 22; leave unset and the engine picks it from the data",
               "maxzoom": "0 to 22; leave unset and the engine picks it from the data",
               "resolution": "what the data was made at, e.g. '10 m' or '1:50000'; sets the depth when maxzoom is unset",
               "force_rebuild": "true rebuilds even when nothing changed since the last build",
               "engine": "elemnt-catalyst (default, plans zooms from the data) | elemnt-reactor (earlier one-pass engine)",
               "auto_zoom": "elemnt-reactor only",
               "options": "object of tuning inputs: simplification, tile_buffer, max_tile_bytes, max_features_per_tile "
                          "(both engines); drop_densest, coalesce_densest, cluster_densest, extend_zooms (elemnt-reactor only)",
               "wait": "default true", "timeout": "seconds"}


@tool("upload_files", "Upload local files to project storage; returns the dataset prefix for import.",
      {"paths": "list of files/folders/.zip"})
def t_upload_files(a):
    _, proj = scope(a)
    paths = a["paths"] if isinstance(a["paths"], list) else [a["paths"]]
    files = gather(paths)
    return {"prefix": upload(files, proj), "files": [f.name for f in files]}


@tool("import_data", "Import vector data into a collection and GENERATE TILES (default). "
      "source = local file(s)/folder/.zip, http(s) GeoJSON URL, or an uploads/<id>/datasets/ prefix.",
      dict({"source": "path, list of paths, URL, or storage prefix", "title": "new collection title",
            "into": "existing collection id (a ULID) to append into", "layer": "source layer name when using into",
            "replace": "with into: true hard-deletes the collection's current features first. DESTRUCTIVE, confirm first",
            "crs": "CRS of the file when it carries none and is not lon/lat, e.g. EPSG:32647",
            "schema": "new collection: your own JSON Schema object, or false to save none (default: inferred from the file)",
            "on_invalid": "skip (default: skip and report rows that do not fit the schema) | fail",
            "insert_batch_size": "features per insert, default 10000; lower it if a large import fails part way",
            "tile": "default true; false = import only"}, **TILE_PARAMS))
def t_import_data(a):
    org, proj = scope(a)
    src = a["source"]
    srcs = src if isinstance(src, list) else [src]
    title = a.get("title")
    warns = []
    if len(srcs) == 1 and str(srcs[0]).startswith(("http://", "https://", "uploads/")):
        source = srcs[0]
        title = title or pathlib.Path(urllib.parse.urlparse(source).path.rstrip("/")).stem or "Imported data"
        targets = {"": {"create": title}}
    else:
        files = gather(srcs)
        data, warns = preflight(files)
        title = title or data[0].stem
        targets = {"": {"create": title}}
        gpkgs = [f for f in data if f.suffix.lower() == ".gpkg"]
        if gpkgs and not a.get("into"):
            layers = gpkg_layers(gpkgs[0])
            if len(layers) > 1:
                targets = {l: {"create": f"{title} {l}"} for l in layers}
        source = upload(files, proj)
    if a.get("into"):
        targets = {a.get("layer") or "": {"existing": a["into"]}}
        if a.get("replace") in (True, "true", 1, "1"):
            targets[a.get("layer") or ""]["replace"] = True
    for t in targets.values():
        for k in ("crs", "on_invalid"):
            if a.get(k) not in (None, ""):
                t[k] = a[k]
        if "schema" in a and ("create" in t or t.get("replace")):
            t["schema"] = a["schema"]
    inputs = [{"name": "source", "value": source}, {"name": "targets", "value": targets}]
    if a.get("insert_batch_size"):
        inputs.append({"name": "insert_batch_size", "value": int(a["insert_batch_size"])})
    job = run_job("import-features", inputs, org, proj, timeout=int(a.get("timeout", 3600)))
    if job.get("status") != "success":
        return job
    cids = [o["collectionId"] for o in job.get("outputs") or [] if o.get("collectionId")]
    report = output_value(job, "collections")
    if isinstance(report, str):
        try:
            report = json.loads(report)
        except ValueError:
            report = None
    if isinstance(report, list):
        cids = cids or [c.get("collectionId") for c in report if isinstance(c, dict) and c.get("collectionId")]
    if not cids:
        v = output_value(job, "collection_ids")
        if isinstance(v, str):
            try:
                v = json.loads(v)
            except ValueError:
                v = [v]
        cids = [x for x in (list(v.values()) if isinstance(v, dict) else v or []) if isinstance(x, str)]
    result = {"importedCount": output_value(job, "imported_count"), "collectionIds": cids,
              "importJobId": job.get("jobId"), "warnings": warns}
    if isinstance(report, list):
        result["layers"] = [{k: c.get(k) for k in ("collectionId", "layer", "count") if k in c}
                            for c in report if isinstance(c, dict)]
    if a.get("tile", True) in (False, "false", "0", 0):
        return result
    result["tiles"] = [do_tiles(c, a, org, proj) for c in cids]
    return result


@tool("generate_tiles", "Build the collection's PMTiles tileset. A collection keeps ONE tileset: the first run makes it, "
                        "later runs rebuild it in place (same id).",
      dict({"collection": "id", "tileset": "only when the collection has two or more tilesets: the one to rebuild"},
           **TILE_PARAMS))
def t_generate_tiles(a):
    org, proj = scope(a)
    return do_tiles(a["collection"], a, org, proj, tileset=a.get("tileset"))


@tool("regenerate_tiles", "Re-tile an EXISTING tileset in place from current features (after edits).",
      dict({"collection": "id", "tileset": "tileset id or alias; optional when the collection has exactly one"},
           **TILE_PARAMS))
def t_regenerate_tiles(a):
    org, proj = scope(a)
    return do_tiles(a["collection"], a, org, proj, tileset=a.get("tileset"), regenerate=True)


@tool("list_tilesets", "Tilesets of a collection.", {"collection": ""})
def t_list_tilesets(a):
    org, proj = scope(a)
    return http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}/tiles")


@tool("get_tileset", "Tileset metadata / TileJSON.", {"collection": "", "tileset": ""})
def t_get_tileset(a):
    org, proj = scope(a)
    return http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}/tiles/{a['tileset']}")


@tool("delete_tileset", "Delete a tileset and its files. DESTRUCTIVE: confirm with the user first.",
      {"collection": "", "tileset": ""})
def t_delete_tileset(a):
    org, proj = scope(a)
    http("DELETE", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}/tiles/{a['tileset']}")
    return {"deleted": a["tileset"]}


@tool("update_tileset", "Patch tileset title/config.", {"collection": "", "tileset": "", "title": "", "config": "object"})
def t_update_tileset(a):
    org, proj = scope(a)
    body = {k: a[k] for k in ("title", "config") if a.get(k) is not None}
    return http("PATCH", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{a['collection']}/tiles/{a['tileset']}", body)


@tool("export_collection", "Export a collection to a file and download it.",
      {"collection": "", "format": "gpkg|geojson|geoparquet|fgb|ndjson|kml|kmz|shp|tab (shp/tab come as .zip)",
       "crs": "optional output CRS, e.g. EPSG:32647; stored data is WGS84", "out": "local path (optional)"})
def t_export_collection(a):
    org, proj = scope(a)
    inputs = [{"name": "feature", "value": a["collection"]}, {"name": "format", "value": a.get("format", "gpkg")}]
    if a.get("crs"):
        inputs.append({"name": "crs", "value": a["crs"]})
    job = run_job("export-features", inputs, org, proj, timeout=int(a.get("timeout", 3600)))
    if job.get("status") != "success":
        return job
    return dict({"jobId": job["jobId"]}, **t_download_output({"job": job["jobId"], "name": "file", "out": a.get("out")}))


# ------------------------------------------------------------------ modules
def multipart(fields, files):
    boundary = uuid.uuid4().hex
    parts = []
    for k, v in fields.items():
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"\r\n\r\n{v}\r\n'.encode())
    for k, path in files.items():
        p = pathlib.Path(path).expanduser()
        parts.append(f'--{boundary}\r\nContent-Disposition: form-data; name="{k}"; filename="{p.name}"\r\n'
                     f'Content-Type: application/octet-stream\r\n\r\n'.encode() + p.read_bytes() + b"\r\n")
    parts.append(f"--{boundary}--\r\n".encode())
    return b"".join(parts), f"multipart/form-data; boundary={boundary}"


@tool("list_modules", "Process modules (source=catalog for global ones like import-features, generate-pmtiles).",
      {"source": "catalog to include global modules", "tag": "", "limit": "default 50"})
def t_list_modules(a):
    org, proj = scope(a)
    return http("GET", f"{PROC()}/modules/{org}/{proj}",
                query={"limit": a.get("limit", 50), "tag": a.get("tag"), "source": a.get("source", "catalog")})


@tool("get_module", "Module metadata + latest spec (inputs/outputs).", {"module": "module id"})
def t_get_module(a):
    org, proj = scope(a)
    return http("GET", f"{PROC()}/modules/{org}/{proj}/{a['module']}")


@tool("run_module", "Execute any module (custom id or global name).",
      {"module": "module id or global name", "inputs": "object {name: value} or list [{name,value}]",
       "version": "optional", "wait": "default true", "timeout": ""})
def t_run_module(a):
    org, proj = scope(a)
    inp = a.get("inputs") or {}
    if isinstance(inp, dict):
        inp = [{"name": k, "value": v} for k, v in inp.items()]
    job = run_job(a["module"], inp, org, proj, version=a.get("version"),
                  wait=a.get("wait", True), timeout=int(a.get("timeout", 3600)))
    return job


@tool("register_module", "Register a new module, or publish a new version when module is given.",
      {"module_py": "path to module.py", "module_yaml": "path to module.yaml (version: must be new)",
       "requirements": "optional requirements.txt path", "tags": "comma list", "module": "existing id to add a version"})
def t_register_module(a):
    org, proj = scope(a)
    files = {"module.py": a["module_py"], "module.yaml": a["module_yaml"]}
    if a.get("requirements"):
        files["requirements.txt"] = a["requirements"]
    fields = {"tags": a["tags"]} if a.get("tags") and not a.get("module") else {}
    body, ctype = multipart(fields, files)
    url = f"{PROC()}/modules/{org}/{proj}" + (f"/{a['module']}" if a.get("module") else "")
    return http("PUT" if a.get("module") else "POST", url, raw=body, ctype=ctype)


@tool("delete_module", "Delete a module and all versions. DESTRUCTIVE.", {"module": ""})
def t_delete_module(a):
    org, proj = scope(a)
    return http("DELETE", f"{PROC()}/modules/{org}/{proj}/{a['module']}", {"jobIds": []})


# ------------------------------------------------------------------ storage / views / raw
@tool("list_files", "Files in project storage.", {"prefix": "e.g. uploads/", "delimiter": "/ for folder view"})
def t_list_files(a):
    _, proj = scope(a)
    return http("GET", MGMT() + "/storage/files",
                query={"scope": "project", "projectId": proj, "prefix": a.get("prefix"), "delimiter": a.get("delimiter")})


@tool("list_views", "Map views in the project.", {"limit": "", "page": ""})
def t_list_views(a):
    org, proj = scope(a)
    return http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/views",
                query={"limit": a.get("limit", 20), "page": a.get("page", 1)})


@tool("get_style", "MapLibre style.json of a view.", {"view": "view id", "out": "optional path"})
def t_get_style(a):
    org, proj = scope(a)
    r = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/views/{a['view']}/style.json")
    return {"saved": write_out(a["out"], r)} if a.get("out") else r


def view_url(a, *parts):
    org, proj = scope(a)
    return "/".join([f"{MGMT()}/organizations/{org}/projects/{proj}/views"] + [str(x) for x in parts])


@tool("get_view", "One map view (camera, layers, styles).", {"view": "view id or alias"})
def t_get_view(a):
    return http("GET", view_url(a, a["view"]))


@tool("create_view", "Save a map view on the platform: a camera plus styled layers over collections. "
                     "The platform compiles and serves its MapLibre style.json (get_style).",
      {"alias": "required, ^[A-Za-z0-9._-]+$", "name": "default: the alias", "description": "",
       "camera": "required: {center:[lon,lat], zoom, bearing?, pitch?}",
       "layers": "list of {id, collectionId, style, visible?, minzoom?, maxzoom?, renderTypes?, "
                 "source?: {type:'tileset', tilesetId, sourceLayer} | {type:'items'}}; style is "
                 "{type:'simple', ...} | {type:'categories', field, stops:[{value,color}]} | "
                 "{type:'color-range', field, stops:[{value,color}]}"})
def t_create_view(a):
    body = {"alias": a["alias"], "name": a.get("name") or a["alias"], "description": a.get("description"),
            "camera": load_json_arg(a["camera"]), "layers": load_json_arg(a["layers"]) if a.get("layers") else None}
    return http("POST", view_url(a), {k: v for k, v in body.items() if v is not None})


@tool("update_view", "Patch a view: name, description, camera, layers (layers replace the stored list).",
      {"view": "view id", "name": "", "description": "", "camera": "", "layers": ""})
def t_update_view(a):
    body = {"name": a.get("name"), "description": a.get("description"),
            "camera": load_json_arg(a["camera"]) if a.get("camera") else None,
            "layers": load_json_arg(a["layers"]) if a.get("layers") else None}
    return http("PATCH", view_url(a, a["view"]), {k: v for k, v in body.items() if v is not None})


@tool("delete_view", "Archive a view (restorable with restore_view).", {"view": "view id"})
def t_delete_view(a):
    http("DELETE", view_url(a, a["view"]))
    return {"deleted": a["view"], "restorable": True}


@tool("restore_view", "Restore an archived view.", {"view": "view id"})
def t_restore_view(a):
    return http("POST", view_url(a, a["view"], "restore"))


def pipe_url(a, *parts):
    org, proj = scope(a)
    return "/".join([f"{PROC()}/{org}/{proj}/pipelines"] + [str(x) for x in parts])


@tool("list_pipelines", "Pipelines saved in the project.")
def t_list_pipelines(a):
    return http("GET", pipe_url(a))


@tool("get_pipeline", "One saved pipeline (its steps and globals).", {"pipeline": "pipeline id"})
def t_get_pipeline(a):
    return http("GET", pipe_url(a, a["pipeline"]))


@tool("save_pipeline", "Save a pipeline, or replace one when pipeline is given. A pipeline runs several modules as one job.",
      {"spec": "object: {name, description?, globals?, steps:[{moduleId, version?, inputs:[{name,value}], dependsOn?:[step indexes]}]}; "
               "an input value may be {\"$global\": \"name\"} or {\"$step\": n, \"output\": \"name\"}",
       "yaml": "the same spec as YAML text (use spec or yaml)", "pipeline": "id to replace (optional)"})
def t_save_pipeline(a):
    body = {"yaml": a["yaml"]} if a.get("yaml") else {"spec": load_json_arg(a["spec"])}
    if a.get("pipeline"):
        return http("PUT", pipe_url(a, a["pipeline"]), body)
    return http("POST", pipe_url(a), body)


@tool("delete_pipeline", "Delete a saved pipeline. Confirm with the user first.", {"pipeline": "pipeline id"})
def t_delete_pipeline(a):
    http("DELETE", pipe_url(a, a["pipeline"]))
    return {"deleted": a["pipeline"]}


@tool("run_pipeline", "Run a saved pipeline (pipeline=<id>) or an ad hoc one (steps=[...]) as ONE job.",
      {"pipeline": "saved pipeline id", "steps": "ad hoc steps, same shape as save_pipeline",
       "globals": "object of per-run values for $global references", "wait": "default true", "timeout": "seconds"})
def t_run_pipeline(a):
    body = {}
    if a.get("globals"):
        body["globals"] = load_json_arg(a["globals"])
    if a.get("pipeline"):
        url = pipe_url(a, a["pipeline"], "execute")
    elif a.get("steps"):
        body["steps"] = load_json_arg(a["steps"])
        url = pipe_url(a, "execute")
    else:
        raise ToolError("give pipeline=<id> or steps=[...]")
    r = http("POST", url, body)
    jid = pick(r, "jobId", "id")
    if not jid:
        raise ToolError("pipeline: no jobId in response", detail=r)
    if a.get("wait", True) in (False, "false", "0", 0):
        return {"jobId": jid, "status": "queued"}
    return wait_for(jid, int(a.get("timeout", 3600)))


@tool("api", "Raw call for any endpoint not wrapped above.",
      {"method": "GET|POST|PUT|PATCH|DELETE", "path": "path after the service base, e.g. /organizations/{org}/projects",
       "service": "management|process|features|base", "body": "JSON body", "query": "object"})
def t_api(a):
    ensure_org()
    svc = {"management": MGMT, "process": PROC, "features": FEAT, "base": base}[a.get("service", "management")]()
    path = a["path"].replace("{org}", CFG.get("org_id", "")).replace("{project}", CFG.get("project_id", ""))
    if a.get("method", "GET").upper() in ("POST", "PUT") and path.rstrip("/").endswith("/tiles"):
        raise ToolError(NO_LOCAL_TILES + "; tilesets are never registered by hand")
    return http(a.get("method", "GET").upper(), svc + path, a.get("body"), query=a.get("query"),
                auth="key" if a.get("service") == "features" else "jwt")


# ------------------------------------------------------------------ Place API (public, no key)
def place_base():
    return CFG.get("place_base") or PLACE_BASE


def place_call(path, query):
    return http("GET", place_base() + path, query=query, auth=None)


def place_trim(r):
    out = []
    for x in r.get("results") or []:
        loc = x.get("location") or {}
        out.append({"id": x.get("id"), "name": x.get("name") or x.get("name_local"), "name_en": x.get("name_en"),
                    "type": x.get("layer_type"), "country": x.get("country_iso"), "admin1": x.get("admin1"),
                    "admin2": x.get("admin2"), "road": x.get("road"), "address": x.get("address"),
                    "lat": loc.get("lat"), "lon": loc.get("lon"), "popularity": x.get("popularity"),
                    "distance_km": x.get("distance_km") or x.get("distance")})
    return out


def place_result(r, a):
    items = place_trim(r)
    res = {"found": (r.get("meta") or {}).get("found"), "returned": len(items), "took_ms": (r.get("meta") or {}).get("took_ms"),
           "attribution": "© Overture Maps Foundation + OpenStreetMap contributors", "results": items}
    if a.get("out"):
        fc = {"type": "FeatureCollection", "attribution": res["attribution"], "features": [
            {"type": "Feature", "id": i["id"], "geometry": {"type": "Point", "coordinates": [i["lon"], i["lat"]]},
             "properties": {k: v for k, v in i.items() if k not in ("lat", "lon")}}
            for i in items if i.get("lat") is not None]}
        res["saved"] = write_out(a["out"], fc)
        res["hint"] = "import with import_data source=<that file> to put these places on ELEMNT"
    return res


PLACE_COMMON = {"country": "ISO 3166 two-letter country filter, e.g. JP (omit = worldwide)", "types": "comma list of layer types: food,hotel,fuel,retail,health,education,government,company,other",
                "limit": "default 10", "out": "optional .geojson path to save results as points"}


@tool("place_search", "Full text place search over Overture places (place.elemnt.earth). No key needed.",
      dict({"q": "free text (* to browse)", "bbox": "west,south,east,north", "lat": "bias", "lon": "bias", "page": ""}, **PLACE_COMMON))
def t_place_search(a):
    q = {k: a.get(k) for k in ("q", "bbox", "lat", "lon", "page", "country", "types")}
    q["limit"] = a.get("limit", 10)
    return place_result(place_call("/search", q), a)


@tool("place_autocomplete", "Search-as-you-type suggestions (prefix match, typo tolerant).",
      dict({"q": "text typed so far (required)", "lat": "bias", "lon": "bias"}, **PLACE_COMMON))
def t_place_autocomplete(a):
    q = {k: a.get(k) for k in ("q", "lat", "lon", "country", "types")}
    q["limit"] = a.get("limit", 10)
    return place_result(place_call("/autocomplete", q), a)


@tool("place_nearby", "Places around a point within a radius.",
      dict({"lat": "required", "lon": "required", "radius": "km, default 1"}, **PLACE_COMMON))
def t_place_nearby(a):
    q = {"lat": a["lat"], "lon": a["lon"], "radius": a.get("radius", 1), "type": a.get("types"),
         "country": a.get("country"), "limit": a.get("limit", 10)}
    return place_result(place_call("/nearby", q), a)


@tool("place_reverse", "Coordinate to nearest place / address.", {"lat": "required", "lon": "required", "country": ""})
def t_place_reverse(a):
    return place_call("/reverse", {"lat": a["lat"], "lon": a["lon"], "country": a.get("country")})


@tool("place_get", "One place by id.", {"id": "place id"})
def t_place_get(a):
    return place_call(f"/places/{a['id']}", {})


@tool("place_types", "Place types (layer_type) with counts.", {"country": ""})
def t_place_types(a):
    return place_call("/types", {"country": a.get("country")})


# ------------------------------------------------------------------ Carto (basemap styles, public)
def carto_base():
    return (CFG.get("carto_base") or CARTO_BASE).rstrip("/")


def carto_directory():
    return http("GET", carto_base() + "/styles-directory.json", auth=None)


def carto_entry(style_id):
    d = carto_directory()
    for s in d.get("styles") or []:
        if s.get("id") == style_id or s.get("id", "").split("_", 1)[-1] == style_id or s.get("name", "").lower() == str(style_id).lower():
            return s
    raise ToolError(f"unknown Carto style '{style_id}'; run carto_styles")


def carto_style_url(entry, variant="light"):
    vs = {v.get("variant"): v for v in entry.get("variants") or []}
    v = vs.get(variant) or (list(vs.values()) or [None])[0]
    if not v:
        raise ToolError(f"style {entry.get('id')} has no variants")
    return f"{carto_base()}/{entry.get('folder') or entry['id']}/{v.get('style', 'style.json')}", v.get("variant")


@tool("carto_styles", "List ELEMNT Cartographer basemap styles (carto.elemnt.earth). No key needed.",
      {"group": "foundation|data-canvas|navigation|outdoor|event-seasonal|print-editorial|night-luxe|neon-retrotech|soft-calm",
       "search": "text in name/tags", "variant": "light|dark: only styles that have it", "status": "e.g. ready (the directory also lists drafts)"})
def t_carto_styles(a):
    d = carto_directory()
    out = []
    for s in d.get("styles") or []:
        if a.get("group") and s.get("group") != a["group"]:
            continue
        hay = (s.get("name", "") + " " + " ".join(s.get("tags") or []) + " " + s.get("description", "")).lower()
        if a.get("search") and a["search"].lower() not in hay:
            continue
        if a.get("variant") and a["variant"] not in [v.get("variant") for v in s.get("variants") or []]:
            continue
        if a.get("status") and s.get("status") != a["status"]:
            continue
        out.append({"id": s["id"], "name": s.get("name"), "group": s.get("group"), "status": s.get("status"),
                    "variants": [v.get("variant") for v in s.get("variants") or []],
                    "style_url": {v.get("variant"): carto_style_url(s, v.get("variant"))[0] for v in s.get("variants") or []},
                    "description": (s.get("description") or "")[:160]})
    return {"count": len(out), "total": d.get("count"), "generated": d.get("generated"),
            "groups": [g["id"] for g in d.get("groups") or []], "styles": out,
            "note": "every style is a MapLibre v8 style on one OSM PMTiles basemap; register the pmtiles protocol; credit OSM (ODbL) + Protomaps (BSD) and show a Powered by ELEMNT badge"}


@tool("carto_style", "Get a basemap style URL (and optionally download the JSON).",
      {"style": "style id or name, default ELEMNT Earth House", "variant": "light|dark", "out": "optional path to save"})
def t_carto_style(a):
    e = carto_entry(a.get("style") or a.get("id") or a.get("name") or HOUSE_STYLE)
    want = a.get("variant", "light")
    url, variant = carto_style_url(e, want)
    res = {"id": e["id"], "name": e.get("name"), "status": e.get("status"), "variant": variant, "style_url": url,
           "variants": [v.get("variant") for v in e.get("variants") or []],
           "source": e.get("source"), "license": e.get("license"), "known_risks": e.get("known_risks")}
    if a.get("variant") and variant != want:
        res["note"] = f"{e.get('name')} has no {want} variant; this is its {variant} style"
    if a.get("out"):
        res["saved"] = write_out(a["out"], http("GET", url, auth=None))
    return res


# ------------------------------------------------------------------ make_map (style.json + preview)
def overlay_layers(src, src_layer, geom, a):
    """MapLibre layers for the user's data on top of the basemap."""
    color = a.get("color") or ACCENT
    color_by = a.get("color_by")
    if color_by and a.get("values"):
        vals = a["values"] if isinstance(a["values"], list) else str(a["values"]).split(",")
        expr = ["match", ["get", color_by]]
        for i, v in enumerate(vals):
            expr += [v, CATEGORICAL[i % len(CATEGORICAL)]]
        expr.append("#999999")
        color = expr
    elif color_by and a.get("domain"):
        lo, hi = a["domain"] if isinstance(a["domain"], list) else [float(x) for x in str(a["domain"]).split(",")]
        mid = (float(lo) + float(hi)) / 2
        color = ["interpolate", ["linear"], ["to-number", ["get", color_by], 0], float(lo), RAMP[0], mid, RAMP[1], float(hi), RAMP[2]]
    base = {"source": src}
    if src_layer:
        base["source-layer"] = src_layer
    L = []
    if geom in ("polygon", "auto"):
        L.append(dict(base, id="data-fill", type="fill", filter=["==", ["geometry-type"], "Polygon"],
                      paint={"fill-color": color, "fill-opacity": 0.35}))
        L.append(dict(base, id="data-outline", type="line", filter=["==", ["geometry-type"], "Polygon"],
                      paint={"line-color": color, "line-width": ["interpolate", ["linear"], ["zoom"], 8, 0.5, 14, 1.5, 18, 2.5]}))
    if geom in ("line", "auto"):
        L.append(dict(base, id="data-line-casing", type="line", filter=["==", ["geometry-type"], "LineString"],
                      layout={"line-cap": "round", "line-join": "round"},
                      paint={"line-color": "#ffffff", "line-width": ["interpolate", ["linear"], ["zoom"], 8, 2, 14, 5, 18, 9], "line-opacity": 0.8}))
        L.append(dict(base, id="data-line", type="line", filter=["==", ["geometry-type"], "LineString"],
                      layout={"line-cap": "round", "line-join": "round"},
                      paint={"line-color": color, "line-width": ["interpolate", ["linear"], ["zoom"], 8, 1, 14, 3, 18, 6]}))
    if geom in ("point", "auto"):
        L.append(dict(base, id="data-point", type="circle", filter=["==", ["geometry-type"], "Point"],
                      paint={"circle-color": color, "circle-radius": ["interpolate", ["linear"], ["zoom"], 6, 3, 12, 6, 16, 10],
                             "circle-stroke-color": "#ffffff", "circle-stroke-width": 1.5, "circle-opacity": 0.9}))
    if a.get("label"):
        L.append(dict(base, id="data-label", type="symbol", minzoom=int(a.get("label_minzoom", 12)),
                      layout={"text-field": ["to-string", ["get", a["label"]]], "text-font": ["Noto Sans Regular"],
                              "text-size": 12, "text-offset": [0, 1.1], "text-anchor": "top",
                              "symbol-placement": "line" if geom == "line" else "point"},
                      paint={"text-color": "#1b1916", "text-halo-color": "#ffffff", "text-halo-width": 1.2}))
    return L


def geom_word(dim):
    return {0: "point", 1: "line", 2: "polygon"}.get(dim, "auto")


MAP_HTML = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<link href="__MAPLIBRE_CSS__" rel="stylesheet">
<style>
  html,body,#map{height:100%;margin:0;background:#f6f4ee;font-family:system-ui,sans-serif}
  .badge{position:absolute;left:10px;bottom:10px;z-index:2;background:rgba(255,255,255,.9);border-radius:8px;
         padding:6px 10px;font-size:12px;color:#1b1916;text-decoration:none;box-shadow:0 2px 8px rgba(0,0,0,.12)}
  .badge b{color:#0D3DFF}
  .title{position:absolute;left:10px;top:10px;z-index:2;background:rgba(255,255,255,.9);border-radius:8px;
         padding:8px 12px;font-size:14px;font-weight:600;color:#1b1916;box-shadow:0 2px 8px rgba(0,0,0,.12)}
  .maplibregl-popup-content{font-size:12px;max-height:240px;overflow:auto}
  .notice{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);z-index:3;max-width:520px;background:#fff;
          border-radius:12px;padding:16px 20px;font-size:13px;line-height:1.5;color:#1b1916;box-shadow:0 8px 30px rgba(0,0,0,.18)}
  .notice code{font-size:12px;background:#f3f1ec;padding:1px 4px;border-radius:4px}
</style>
</head>
<body>
<div id="map"></div>
<div class="title">__TITLE__</div>
<a class="badge" href="https://elemnt.earth" target="_blank" rel="noopener">Powered by <b>ELEMNT</b></a>
<script>
function notice(msg) {
  var n = document.getElementById("notice") || document.body.appendChild(Object.assign(document.createElement("div"), { id: "notice", className: "notice" }));
  n.innerHTML = msg;
}
window.addEventListener("error", function (e) {
  var m = (e.error && e.error.message) || e.message || "unknown error";
  notice("<b>The map could not start here.</b><br>" + m + "<br><br>This preview may block WebGL, workers or tile requests. " +
         "Open <code>map.html</code> in a normal browser (Chrome, Safari, Firefox): the same file works there.");
});
</script>
<script src="__MAPLIBRE_JS__" crossorigin="anonymous" onerror="var s=document.createElement('script');s.src='__MAPLIBRE_JS_FALLBACK__';s.crossOrigin='anonymous';document.head.appendChild(s)"></script>
<script>__PMTILES_INLINE__</script>
<script>
if (typeof pmtiles === "undefined") { document.write('<script src="__PMTILES_JS__"><\/script>'); }
</script>
<script>
var tries = 0;
function start() {
if (typeof maplibregl === "undefined" || typeof pmtiles === "undefined") {
  if (++tries > 50) { return notice("<b>Map libraries did not load.</b><br>This viewer blocks the script CDN. Open <code>map.html</code> in a normal browser."); }
  return setTimeout(start, 200);
}
var probe = document.createElement("canvas");
if (!(probe.getContext("webgl2") || probe.getContext("webgl") || probe.getContext("experimental-webgl"))) {
  return notice("<b>WebGL is not available in this viewer.</b><br>MapLibre needs it to draw the map. Open <code>map.html</code> in a normal browser.");
}
try {
const STYLE = __STYLE__;
const BOUNDS = __BOUNDS__;
const API_KEY = __API_KEY__;
maplibregl.addProtocol("pmtiles", new pmtiles.Protocol().tile);
const map = new maplibregl.Map({
  container: "map", style: STYLE, center: __CENTER__, zoom: __ZOOM__, attributionControl: true,
  transformRequest: (url) => (API_KEY && url.includes("__DATA_HOST__")) ? { url, headers: { "x-api-key": API_KEY } } : { url }
});
map.addControl(new maplibregl.NavigationControl(), "top-right");
map.addControl(new maplibregl.ScaleControl());
map.on("load", () => {
  if (BOUNDS) map.fitBounds(BOUNDS, { padding: 40, duration: 0, maxZoom: 16 });
  for (const id of __DATA_LAYER_IDS__) {
    map.on("mouseenter", id, () => map.getCanvas().style.cursor = "pointer");
    map.on("mouseleave", id, () => map.getCanvas().style.cursor = "");
    map.on("click", id, (e) => {
      const p = e.features[0].properties;
      const rows = Object.keys(p).map(k => `<tr><td style="color:#888;padding-right:8px">${k}</td><td>${p[k]}</td></tr>`).join("");
      new maplibregl.Popup({ maxWidth: "320px" }).setLngLat(e.lngLat).setHTML(`<table>${rows}</table>`).addTo(map);
    });
  }
});
map.on("error", function (e) { if (e && e.error && /tile|fetch|network|blocked/i.test(String(e.error.message))) { console.warn("map error:", e.error.message); } });
} catch (err) {
  notice("<b>The map could not start here.</b><br>" + (err && err.message ? err.message : err) +
         "<br><br>This preview may block WebGL, workers or tile requests. Open <code>map.html</code> in a normal browser: the same file works there.");
}
}
start();
</script>
</body>
</html>
"""


@tool("make_map", "Build a MapLibre style.json (Carto basemap + the collection's tiles) and an HTML preview. "
      "Run after import_data / generate_tiles when the user wants a map.",
      {"collection": "collection id (its newest tileset is used unless tileset is given)", "tileset": "tileset id",
       "basemap": f"Carto style id, default {HOUSE_STYLE}", "variant": "light|dark", "title": "map title",
       "geometry": "point|line|polygon|auto (default from the collection)", "source_layer": "override the vector source-layer name",
       "tile_url": "override: TileJSON URL, {z}/{x}/{y} template, .pmtiles URL, or a local/remote .geojson",
       "color": "hex, default ELEMNT accent", "color_by": "property name for data-driven color",
       "values": "list of category values for color_by (categorical)", "domain": "[min,max] for color_by (numeric ramp)",
       "label": "property to label with", "embed_key": "true to embed the API key in the HTML for private tiles (never share that file)",
       "out_dir": "folder for style.json + map.html (default ./elemnt-map-<collection>)"})
def t_make_map(a):
    org, proj = scope(a) if a.get("collection") else (None, None)   # a local file or tile URL needs no project
    cid = a.get("collection")
    col = {}
    if cid:
        try:
            col = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{cid}")
        except ToolError:
            col = {}
    title = a.get("title") or col.get("title") or col.get("alias") or cid or "ELEMNT map"
    geom = a.get("geometry") or geom_word(col.get("geometryDimension"))
    # ---- data source
    src_layer = a.get("source_layer")
    tile_url = a.get("tile_url")
    ts_meta = None
    if not tile_url and cid:
        tid = a.get("tileset")
        if not tid:
            lst = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{cid}/tiles")
            items = find_list(lst) or (lst.get("tilesets") if isinstance(lst, dict) else None) or []
            if not items:
                raise ToolError("collection has no tileset yet: run generate_tiles first (tiles are built by the ELEMNT API only)")
            tid = pick(items[-1], "id", "tilesetId", "alias")
        ts_meta = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{cid}/tiles/{tid}")
        if isinstance(ts_meta, dict) and not ts_meta.get("tiles"):
            # the tileset record carries links; the TileJSON beside it carries tiles, vector_layers and bounds
            try:
                tj = http("GET", f"{MGMT()}/organizations/{org}/projects/{proj}/collections/{cid}/tiles/{tid}/tiles.json")
                ts_meta = dict(ts_meta, **{k: v for k, v in tj.items() if k in
                                           ("tiles", "vector_layers", "bounds", "center", "minzoom", "maxzoom")})
            except ToolError:
                pass
        tile_url = pick(ts_meta, "tiles", "tilejson_url", "tileJsonUrl", "url", "tileUrl", "href")
        if isinstance(tile_url, list):
            tile_url = [strip_key(u) for u in tile_url]   # the key travels in a header, never in the style
        elif not tile_url:
            p = pick(ts_meta, "path", "tileset_path", "pmtiles")
            if isinstance(p, str) and p.startswith("http"):
                tile_url = "pmtiles://" + p
        if not tile_url:
            raise ToolError("could not find a tile URL in the tileset metadata; pass tile_url", detail=ts_meta)
        vl = deep_find(ts_meta, ["vector_layers"])
        if not src_layer and isinstance(vl, list) and vl:
            src_layer = pick(vl[0], "id", "name")
    if not tile_url:
        raise ToolError("need collection (with a tileset) or tile_url")
    # source object
    if isinstance(tile_url, list):
        source = {"type": "vector", "tiles": tile_url}
    elif str(tile_url).endswith((".geojson", ".json")) and not str(tile_url).endswith("tiles.json"):
        lp = pathlib.Path(str(tile_url)).expanduser()
        # a local file is inlined so the preview works from file:// and the style is self-contained
        source = {"type": "geojson", "data": json.loads(lp.read_text()) if lp.is_file() else tile_url}
        src_layer = None
    elif str(tile_url).endswith(".pmtiles") or str(tile_url).startswith("pmtiles://"):
        source = {"type": "vector", "url": tile_url if str(tile_url).startswith("pmtiles://") else "pmtiles://" + tile_url}
    elif "{z}" in str(tile_url):
        source = {"type": "vector", "tiles": [tile_url]}
    else:
        source = {"type": "vector", "url": tile_url}
    if source["type"] == "vector" and not src_layer:
        src_layer = col.get("alias") or cid or "default"
        warn_layer = f"source-layer guessed as '{src_layer}'; check vector_layers in the TileJSON if nothing renders"
    else:
        warn_layer = None
    source["attribution"] = f"{title} © {col.get('attribution') or 'data owner'}"
    # ---- basemap
    entry = carto_entry(a.get("basemap") or HOUSE_STYLE)
    surl, variant = carto_style_url(entry, a.get("variant", "light"))
    style = http("GET", surl, auth=None)
    style["name"] = f"{title} ({entry.get('name')} {variant})"
    style.setdefault("metadata", {})["elemnt:basemap"] = surl
    style["sources"]["data"] = source
    layers = overlay_layers("data", src_layer, geom, a)
    # insert overlays below the basemap labels so place names stay readable
    idx = next((i for i, l in enumerate(style["layers"]) if l.get("type") == "symbol"), len(style["layers"]))
    style["layers"] = style["layers"][:idx] + layers + style["layers"][idx:]
    # ---- view
    bbox = None
    try:
        bbox = col["extent"]["spatial"]["bbox"][0]
        if bbox == [-180, -90, 180, 90]:
            bbox = None
    except (KeyError, TypeError, IndexError):
        pass
    bbox = bbox or deep_find(ts_meta or {}, ["bounds"])
    if not bbox and source["type"] == "geojson" and isinstance(source["data"], dict):
        xs, ys = [], []
        def walk(c):
            if isinstance(c, list) and c and isinstance(c[0], (int, float)):
                xs.append(c[0]); ys.append(c[1])
            elif isinstance(c, list):
                for x in c:
                    walk(x)
        for f in source["data"].get("features", []):
            walk((f.get("geometry") or {}).get("coordinates"))
        if xs:
            bbox = [min(xs), min(ys), max(xs), max(ys)]
    center = [(bbox[0] + bbox[2]) / 2, (bbox[1] + bbox[3]) / 2] if bbox else entry.get("view", {}).get("center", [100.5, 13.7])
    zoom = 10 if bbox else entry.get("view", {}).get("zoom", 5)
    # ---- write
    out_dir = pathlib.Path(a.get("out_dir") or f"elemnt-map-{cid or 'custom'}").expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    style_path = out_dir / "style.json"
    style_path.write_text(json.dumps(style, indent=2, ensure_ascii=False))
    key = CFG.get("api_key") if a.get("embed_key") in (True, "true", 1, "1") else ""
    data_host = urllib.parse.urlparse(base()).netloc
    try:
        pm_inline = http("GET", PMTILES_JS, auth=None, want_bytes=True, accept="*/*")[0].decode("utf-8")
        if "</script" in pm_inline.lower():
            pm_inline = ""
    except ToolError:
        pm_inline = ""
    html = (MAP_HTML.replace("__TITLE__", title).replace("__STYLE__", json.dumps(style, ensure_ascii=False))
            .replace("__MAPLIBRE_CSS__", MAPLIBRE_CSS).replace("__MAPLIBRE_JS_FALLBACK__", MAPLIBRE_JS_FALLBACK)
            .replace("__MAPLIBRE_JS__", MAPLIBRE_JS).replace("__PMTILES_JS__", PMTILES_JS).replace("__PMTILES_INLINE__", pm_inline)
            .replace("__BOUNDS__", json.dumps([[bbox[0], bbox[1]], [bbox[2], bbox[3]]] if bbox else None))
            .replace("__CENTER__", json.dumps(center)).replace("__ZOOM__", str(zoom))
            .replace("__API_KEY__", json.dumps(key)).replace("__DATA_HOST__", data_host)
            .replace("__DATA_LAYER_IDS__", json.dumps([l["id"] for l in layers if l["type"] != "symbol"])))
    html_path = out_dir / "map.html"
    html_path.write_text(html)
    res = {"style_json": str(style_path), "map_html": str(html_path), "basemap": {"id": entry["id"], "variant": variant, "url": surl},
           "data_source": source, "source_layer": src_layer, "geometry": geom, "layers": [l["id"] for l in layers],
           "bounds": bbox, "credits": "Powered by ELEMNT badge + OSM (ODbL) / Protomaps (BSD) attribution are in the page"}
    warns = [w for w in (warn_layer,) if w]
    if key:
        warns.append("map.html embeds your API key: keep it private, or make the tileset public and rebuild without embed_key")
    elif ts_meta and str(pick(ts_meta, "visibility")) == "private":
        warns.append("tileset is private: the browser needs the key (embed_key=true) or set the tileset public")
    if warns:
        res["warnings"] = warns
    return res


# ------------------------------------------------------------------ entry
def parse_args(argv):
    if not argv:
        return {}
    if len(argv) == 1 and argv[0].lstrip().startswith("{"):
        return json.loads(argv[0])
    out = {}
    for tok in argv:
        k, sep, v = tok.partition("=")
        if not sep:
            raise ToolError(f"bad argument '{tok}': use key=value or one JSON object")
        try:
            out[k] = json.loads(v)
        except ValueError:
            out[k] = v
    return out


# ------------------------------------------------------------------ MCP server (stdio, JSON-RPC 2.0)
MCP_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
MCP_INSTRUCTIONS = (
    "ELEMNT platform tools (app.elemnt.earth), ELEMNT Place search and ELEMNT Cartographer basemaps. "
    "Start with whoami. If it says not configured, ask the user for their ELEMNT API key and call configure; "
    "never echo the key. Rules: (1) imported data always gets tiled, which import_data does by itself; "
    "(2) tiles are built only by the platform, never locally, and tile files are never uploaded; "
    "(3) leave minzoom and maxzoom unset unless the user asks, the tile engine plans them from the data; "
    "(4) confirm with the user before any hard delete, import with replace, delete_tileset, delete_pipeline or "
    "delete_module; (5) after data lands, offer a map once and build it with make_map; "
    "(6) place results carry the attribution the tool returns. Tools return JSON text; file outputs are "
    "written to the path given in out or out_dir on the machine that runs this server.")
READ_ONLY_PREFIXES = ("get_", "list_", "place_", "carto_", "collection_", "job_progress", "whoami", "health",
                      "conformance", "suggest_schema", "wait_job")
DESTRUCTIVE_PREFIXES = ("delete_", "logout", "cancel_job")


def mcp_tool_list():
    out = []
    for name, t in TOOLS.items():
        props = {}
        for k, v in (t["params"] or {}).items():
            props[k] = {"description": str(v)}
            if k in PARAM_TYPE:
                props[k]["type"] = PARAM_TYPE[k]
        required = [k for k in REQUIRED.get(name, []) if k in props]
        schema = {"type": "object", "properties": props, "additionalProperties": True}
        if required:
            schema["required"] = required
        out.append({"name": name, "description": t["description"], "inputSchema": schema,
                    "annotations": {"readOnlyHint": name.startswith(READ_ONLY_PREFIXES),
                                    "destructiveHint": name.startswith(DESTRUCTIVE_PREFIXES),
                                    "openWorldHint": True}})
    return out


def mcp_call(name, args):
    try:
        if name not in TOOLS:
            raise ToolError(f"unknown tool '{name}'")
        result = TOOLS[name]["fn"](args or {})
        text, err = json.dumps({"ok": True, "tool": name, "result": result}, ensure_ascii=False), False
    except ToolError as e:
        text, err = json.dumps({"ok": False, "tool": name, "error": str(e), "status": e.status,
                                "detail": e.detail}, ensure_ascii=False), True
    except (KeyError, ValueError, TypeError) as e:
        text, err = json.dumps({"ok": False, "tool": name, "error": f"bad or missing argument: {e}",
                                "params": TOOLS.get(name, {}).get("params")}, ensure_ascii=False), True
    return {"content": [{"type": "text", "text": scrub(text)}], "isError": err}


def mcp_serve():
    """Line-delimited JSON-RPC on stdin/stdout. Only protocol messages go to stdout; progress goes to stderr."""
    def send(msg):
        sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
        sys.stdout.flush()

    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}})
            continue
        if not isinstance(req, dict):
            send({"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "batch requests are not supported"}})
            continue
        rid, method, params = req.get("id"), req.get("method"), req.get("params") or {}
        if rid is None:                       # a notification (for example notifications/initialized): no reply
            continue
        if method == "initialize":
            want = params.get("protocolVersion")
            result = {"protocolVersion": want if want in MCP_PROTOCOLS else MCP_PROTOCOLS[0],
                      "capabilities": {"tools": {"listChanged": False}},
                      "serverInfo": {"name": "elemnt", "title": "ELEMNT", "version": __version__},
                      "instructions": MCP_INSTRUCTIONS}
        elif method == "ping":
            result = {}
        elif method == "tools/list":
            result = {"tools": mcp_tool_list()}
        elif method == "tools/call":
            result = mcp_call(params.get("name"), params.get("arguments"))
        elif method in ("resources/list", "prompts/list", "resources/templates/list"):
            result = {method.split("/")[0] if "templates" not in method else "resourceTemplates": []}
        else:
            send({"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": f"method not found: {method}"}})
            continue
        send({"jsonrpc": "2.0", "id": rid, "result": result})


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "--version":
        print(__version__)
        return
    if len(sys.argv) > 1 and sys.argv[1] == "mcp":
        mcp_serve()
        return
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help", "tools"):
        print(json.dumps({"tools": [{"name": n, "description": t["description"], "params": t["params"]}
                                    for n, t in TOOLS.items()]}, indent=2))
        return
    name = sys.argv[1]
    try:
        if name not in TOOLS:
            raise ToolError(f"unknown tool '{name}'; run: elemnt.py tools")
        result = TOOLS[name]["fn"](parse_args(sys.argv[2:]))
        print(scrub(json.dumps({"ok": True, "tool": name, "result": result}, indent=2, ensure_ascii=False)))
    except ToolError as e:
        print(scrub(json.dumps({"ok": False, "tool": name, "error": str(e), "status": e.status, "detail": e.detail},
                               indent=2, ensure_ascii=False)))
        sys.exit(1)
    except (KeyError, ValueError) as e:
        print(scrub(json.dumps({"ok": False, "tool": name, "error": f"bad or missing argument: {e}",
                          "params": TOOLS.get(name, {}).get("params")}, indent=2)))
        sys.exit(2)


if __name__ == "__main__":
    main()
```
