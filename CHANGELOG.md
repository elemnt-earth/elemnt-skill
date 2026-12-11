# Changelog

## 1.4.1 (2026-12-11), sharper tool schemas

- Every tool parameter now has a description. Parameters that had none (`collection`, `tileset`, `view`, `job` and others) take a shared one.
- MCP input schemas carry JSON types for scalar parameters (integer, number, boolean, string). Parameters that accept more than one shape, such as an object or a file path, stay untyped on purpose.
- MCP input schemas list the required parameters of each tool, for example `collection` and `tileset` for `get_tileset`.
- The country filter example in the Place tools is now `JP`, in line with the other examples.
- README: step by step installation for each agent, a check that it works, and how to update.

## 1.4.0 (2026-12-11), every agent, not only Claude

- **MCP server.** `python3 elemnt.py mcp` runs the client as a Model Context Protocol server over stdio: the same 69 tools, with input schemas, read-only and destructive hints, and the operating rules sent in the `initialize` response. Works in any MCP client. Still standard library only.
- **Agent Skills location.** The skill is also published at `skills/elemnt/` (generated from the plugin source by `scripts/build.py`), which is where the `skills` CLI, Gemini CLI extensions and other agents look. `SKILL.md` gained the standard `license` and `compatibility` fields and tells a non-Claude agent where the client is.
- **Gemini CLI extension.** `gemini-extension.json` and `GEMINI.md`: one install brings the MCP server, the skill and a setting for the API key.
- **AGENTS.md** for agents that read it (Codex, Cursor, GitHub Copilot and others): how to use the skill, the rules that always hold, and how to work on this repository.
- README: a "Use it from any agent" section with the setup for each client.

## 1.3.0 (2026-12-11), synced to the platform at v0.0.4

Re-read against the platform services, the catalog modules, and the release record. 69 tools (was 54).

Fixed:
- Upload: the presign response nests the upload target (`items[].result.actions.upload` with `href` and `headers`); the client now reads it, forwards the headers, sends `declaredSize`, and reports a refused item or a multipart-only file plainly. Before this, an import from a local file stopped at the presign step.
- Tiles: zooms are sent only when the caller sets them, so the engine plans the range from the data. `generate_tiles` now describes what the module does: one tileset per collection, rebuilt in place. `regenerate_tiles` no longer needs a tileset id when the collection has one. New inputs `resolution`, `force_rebuild`, `engine`.
- Import: reads the `collections` output (`[{collectionId, layer, count, schema}]`), so tiling follows the import again; new `replace`, `crs`, `schema`, `on_invalid`, `insert_batch_size`.
- Jobs: `skipped` is a finished status, so `wait_job` returns instead of waiting for the timeout.
- `create_collection` works with an API key and no longer demands a datastore id. `list_orgs` with only a key returns the key's organization.
- Export: `kml`, `kmz`, and an output `crs`.

Added:
- Schema: `get_schema`, `suggest_schema`, `collection_stats`.
- Views: `get_view`, `create_view`, `update_view`, `delete_view`, `restore_view`.
- Pipelines: `list_pipelines`, `get_pipeline`, `save_pipeline`, `delete_pipeline`, `run_pipeline`.
- `collection_jobs`, `delete_tileset`.

Also: `make_map` on a local file or a tile URL no longer needs a project to be selected; the example in `examples/` was regenerated.

Found by running against the live platform (2026-12-11):
- Credentials never reach the output. The platform signs returned links with `?api_key=<key>`; the client now strips that from everything it prints, logs or saves.
- A key given only through the environment now resolves its organization (and single project) by itself.
- `make_map` reads the tile URL, layer name and bounds from the tileset's TileJSON, and keeps the key out of `style.json`.
- `generate_tiles` rebuilds the existing tileset in place when the collection has one, and stops with a list when it has several, so a collection does not collect duplicate tilesets.

Cartographer, re-read from the live directory (49 styles): `carto_styles` returns each style's `status` and takes `variant` and `status` filters; `carto_style` lists the variants a style has and says when it falls back (8 styles are dark only).

Knowledge (SKILL.md): release v0.0.4 (schema on every collection, map editing, provenance, the `elemnt-catalyst` tile engine, sign in with Google, OGC API Features Part 2, pipelines), section 7 rewritten for the engine that plans from the data, which routes take an API key, new failure rows, v0.0.5 as the next release, and the API map.

## 1.2.2 (2026-09-30), packaging

- Repackaged as a Claude Code plugin marketplace: `/plugin marketplace add elemnt-earth/elemnt-skill` then `/plugin install elemnt@elemnt-skill`. The client now sits beside the skill as a file (`plugins/elemnt/skills/elemnt/elemnt.py`) instead of only inside SKILL.md; `/elemnt` slash command added; `scripts/build.py` produces `dist/SKILL.cowork.md` (client embedded) for Cowork and checks that every version surface agrees and that no dash slipped in. Client code unchanged.

## 1.2.2 (2026-09-30), client

- `map.html`: no more silent `Script error`. The page checks for the libraries and for WebGL, wraps startup in try/catch, and shows an in-page notice naming what the viewer blocked (sandboxed previews often block WebGL, workers or tile requests) with the advice to open the file in a normal browser. `crossorigin="anonymous"` on the CDN script so real error messages surface.

## 1.2.1 (2026-09-30)

- `map.html`: MapLibre now loads from cdnjs (allowed in sandboxed in-app previews) with an unpkg fallback; the pmtiles protocol library is inlined (20 KB) since it is not on cdnjs. Fixes `maplibregl is not defined` when the preview blocks unpkg.

## 1.2.0 (2026-09-30)

- ELEMNT Place tools: `place_search`, `place_autocomplete`, `place_nearby`, `place_reverse`, `place_get`, `place_types`; `out=` writes GeoJSON with Overture attribution
- ELEMNT Cartographer tools: `carto_styles` (48 styles, 9 groups, style URLs), `carto_style`
- `make_map`: builds `style.json` (Cartographer basemap + collection tiles, geometry-aware overlay, data-driven color, labels) and `map.html` (MapLibre 4, pmtiles protocol, popups, badge and credits); local GeoJSON sources are inlined
- Sends a `User-Agent` on every request (Cloudflare rejects the Python default)
- SKILL.md: ecosystem section (app, blog, Place, Cartographer, Earth Traffic, GeoDebug), JSON Style know-how, the "offer a map after data lands" rule, section 6 map guide

## 1.1.0 (2026-09-30)

- Tiles are built only by the ELEMNT API: `import_data` and `upload_files` refuse `.pmtiles` / `.mbtiles` / `.mvt` / `.pbf`; the raw `api` tool refuses POST/PUT to a `/tiles` path

## 1.0.0 (2026-09-30)

- First release: 45 tools over the Management, Process and Features APIs; API-key first-run flow; config in `~/.config/elemnt/config.json`; import always followed by tile generation
