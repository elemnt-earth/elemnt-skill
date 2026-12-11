# elemnt-skill

An agent skill and MCP server that knows the ELEMNT ecosystem and operates the platform. It started as a Claude plugin and now works in any agent that supports Agent Skills or the Model Context Protocol. Hand it an API key and it imports data, builds tiles through the platform, queries features, searches places, picks a basemap, and turns a collection into a MapLibre `style.json` with an HTML preview.

One skill (`elemnt`), one stdlib-only Python client (`elemnt.py`) that is also an MCP server, and a `/elemnt` slash command for Claude Code. No dependencies, no build step for users.

## Installation

**Before you start, for every agent**

1. Python 3.8 or newer on your PATH (`python3 --version`). Nothing else to install: the client uses the standard library only.
2. An ELEMNT API key. In the ELEMNT web console open your project or organization settings, then API keys. You do not need it during install: the agent asks for it the first time and stores it in `~/.config/elemnt/config.json` (mode 600).

Pick your agent below. Every path ends with the same check: ask the agent to "run elemnt whoami". It should ask for your key once, then answer with your organization and project.

| Agent | Fastest way | What you get |
|---|---|---|
| [Claude Code](#claude-code) | plugin marketplace | skill, `/elemnt` command |
| [Claude (Cowork, claude.ai)](#claude-cowork-and-claudeai) | save one file as a skill | skill |
| [Claude Desktop](#claude-desktop) | MCP config | tools |
| [Codex](#codex) | `npx skills add` or `codex mcp add` | skill, or tools |
| [Gemini CLI](#gemini-cli) | `gemini extensions install` | skill and tools |
| [Cursor](#cursor) | `npx skills add` or `.cursor/mcp.json` | skill, or tools |
| [VS Code with GitHub Copilot](#vs-code-with-github-copilot) | `npx skills add` or `.vscode/mcp.json` | skill, or tools |
| [Windsurf](#windsurf) | `npx skills add` or MCP config | skill, or tools |
| [OpenCode, Cline, Goose, Amp and others](#opencode-cline-goose-amp-and-others) | `npx skills add` | skill |
| [Any other MCP client](#any-other-mcp-client) | MCP config | tools |
| [No agent](#no-agent-just-the-cli) | download one file | command line client |

Skill or tools? The **skill** gives the agent the operating rules, the map flow and the product knowledge, and it runs the client from a shell. The **MCP server** gives the agent the same 69 tools as native tool calls and sends a short version of the rules. Where an agent supports both, install both: they work together.

### Claude Code

1. In a Claude Code session, add the marketplace and install the plugin:

   ```
   /plugin marketplace add elemnt-earth/elemnt-skill
   /plugin install elemnt@elemnt-skill
   ```

   Or from a shell:

   ```bash
   claude plugin marketplace add elemnt-earth/elemnt-skill
   claude plugin install elemnt@elemnt-skill
   ```

2. Start a new session.
3. Say what you want ("import ./parcels.gpkg and map it"), or run `/elemnt whoami`.

To try it from a local checkout without installing: `git clone https://github.com/elemnt-earth/elemnt-skill.git` then `claude --plugin-dir ./elemnt-skill/plugins/elemnt`.

### Claude (Cowork and claude.ai)

These install skills, not marketplaces.

1. Download [`dist/SKILL.cowork.md`](dist/SKILL.cowork.md). It is the same skill with the client embedded at the bottom, so it is self-contained.
2. Save it as a skill named `elemnt` (from the skill review card, or by pasting it into a new skill).
3. In a new chat, ask "run elemnt whoami".

### Claude Desktop

1. Download the client:

   ```bash
   mkdir -p ~/.config/elemnt
   curl -o ~/.config/elemnt/elemnt.py https://raw.githubusercontent.com/elemnt-earth/elemnt-skill/main/skills/elemnt/elemnt.py
   ```

2. Open Settings, Developer, Edit Config, and add the server to `claude_desktop_config.json`:

   ```json
   {
     "mcpServers": {
       "elemnt": {
         "command": "python3",
         "args": ["/Users/you/.config/elemnt/elemnt.py", "mcp"]
       }
     }
   }
   ```

   Use the full path to the file. `~` is not expanded here.

3. Restart Claude Desktop. The `elemnt` tools appear in the tools menu.

### Codex

Skill:

```bash
npx skills add elemnt-earth/elemnt-skill -a codex -g
```

`-g` installs for your user (`~/.codex/skills/`). Leave it out to install into the current project (`.agents/skills/`).

Tools (MCP), in addition or instead:

```bash
mkdir -p ~/.config/elemnt
curl -o ~/.config/elemnt/elemnt.py https://raw.githubusercontent.com/elemnt-earth/elemnt-skill/main/skills/elemnt/elemnt.py
codex mcp add elemnt -- python3 ~/.config/elemnt/elemnt.py mcp
```

That writes this to `~/.codex/config.toml`, which you can also edit by hand:

```toml
[mcp_servers.elemnt]
command = "python3"
args = ["/Users/you/.config/elemnt/elemnt.py", "mcp"]
```

Start Codex and run `/mcp` to see the server, then ask "run elemnt whoami".

### Gemini CLI

One command installs the extension, which carries the MCP server, the skill, and a setting for your API key:

```bash
gemini extensions install https://github.com/elemnt-earth/elemnt-skill
```

1. Approve the install prompt. If it asks for the "ELEMNT API key" setting you can enter it now or skip it and let the agent ask later.
2. Restart Gemini CLI.
3. Ask "run elemnt whoami".

Skill only, without the extension: `npx skills add elemnt-earth/elemnt-skill -a gemini-cli -g`.

### Cursor

Skill:

```bash
npx skills add elemnt-earth/elemnt-skill -a cursor -g
```

Tools (MCP): download the client as in the Claude Desktop step 1, then create `.cursor/mcp.json` in your project (or `~/.cursor/mcp.json` for every project):

```json
{
  "mcpServers": {
    "elemnt": {
      "command": "python3",
      "args": ["/Users/you/.config/elemnt/elemnt.py", "mcp"]
    }
  }
}
```

Open Cursor Settings, MCP, and check that `elemnt` is listed and enabled. Then ask the agent "run elemnt whoami".

### VS Code with GitHub Copilot

Skill:

```bash
npx skills add elemnt-earth/elemnt-skill -a github-copilot -g
```

Tools (MCP): download the client as in the Claude Desktop step 1, then create `.vscode/mcp.json` in your workspace. VS Code uses `servers`, not `mcpServers`:

```json
{
  "servers": {
    "elemnt": {
      "command": "python3",
      "args": ["/Users/you/.config/elemnt/elemnt.py", "mcp"]
    }
  }
}
```

Start the server from the code lens above the entry, switch Copilot Chat to agent mode, and ask "run elemnt whoami".

### Windsurf

Skill:

```bash
npx skills add elemnt-earth/elemnt-skill -a windsurf -g
```

Tools (MCP): download the client as in the Claude Desktop step 1, then add the same `mcpServers` block shown for Cursor to Windsurf's MCP config (open it from the MCP section of the Cascade settings) and refresh the server list.

### OpenCode, Cline, Goose, Amp and others

Any agent that supports Agent Skills reads the same folder. The `skills` CLI knows where each one keeps its skills:

```bash
npx skills add elemnt-earth/elemnt-skill              # asks which agents to install for
npx skills add elemnt-earth/elemnt-skill -a opencode  # or name one: cline, goose, amp, ...
npx skills add elemnt-earth/elemnt-skill --all        # every agent it finds on this machine
```

By hand: copy the `skills/elemnt/` folder (both files) into your agent's skills directory.

### Any other MCP client

The client is a Model Context Protocol server over stdio. Download `elemnt.py` (Claude Desktop step 1), then register it with:

- command: `python3`
- arguments: `/full/path/to/elemnt.py`, `mcp`
- environment (optional): `ELEMNT_API_KEY`. Without it the agent asks for the key once and the client stores it. Other optional variables: `ELEMNT_API_BASE`, `ELEMNT_PROJECT_ID`.

The server sends its operating rules when it starts, so the agent knows to tile after import, to leave zooms to the engine, and to confirm before a destructive call.

A hosted app that only accepts remote MCP servers over HTTPS cannot start a local process. For those, a hosted ELEMNT MCP server is on the roadmap.

### No agent, just the CLI

```bash
curl -O https://raw.githubusercontent.com/elemnt-earth/elemnt-skill/main/skills/elemnt/elemnt.py
python3 elemnt.py tools                                   # every tool with its parameters
python3 elemnt.py configure '{"api_key":"<your key>"}'    # once
python3 elemnt.py whoami
```

### Check that it works

Whatever you installed, these three steps prove the whole path:

1. "run elemnt whoami": the agent asks for your API key once, then shows your organization and project with the key masked.
2. "search ELEMNT Place for coffee near Tokyo Station": works with no key, and proves the client can reach the network.
3. "import this GeoJSON into ELEMNT and make a map": the agent uploads, imports, builds tiles on the platform, and hands back `style.json` and `map.html`.

If step 1 fails with `python3: command not found`, install Python 3.8 or newer. If an MCP client lists no tools, check that the path in its config is absolute and that `python3 /that/path/elemnt.py --version` prints a version.

## Updating

| Installed with | Update with |
|---|---|
| Claude Code plugin | `/plugin marketplace update elemnt-skill` then `/plugin update elemnt@elemnt-skill` |
| Cowork or claude.ai skill | save the new `dist/SKILL.cowork.md` over the old skill |
| `npx skills add` | `npx skills update` |
| Gemini CLI extension | `gemini extensions update elemnt` |
| A downloaded `elemnt.py` (MCP or CLI) | download the file again, then restart the MCP client |

The skill checks the client version on every session and refreshes `~/.config/elemnt/elemnt.py` when the installed skill is newer.

## The basic workflow

```
you:    import ./parcels.gpkg and put it on a map
claude: (asks for your API key once, configures, verifies)
        uploads the file, runs import-features, then generate-pmtiles, reports counts and ids
        asks: make a map? house basemap, dark, or pick a style
you:    dark
claude: writes style.json and map.html, previews the map, hands you both files
```

Everything Claude runs is one call to the client, and every call returns one JSON object:

```bash
E="python3 ~/.config/elemnt/elemnt.py"

$E configure '{"api_key":"<your ELEMNT API key>"}'      # base_url defaults to https://app.elemnt.earth
$E whoami                                              # masked key, org, project

$E import_data source=./parcels.gpkg title="Parcels"     # tiles follow; the engine picks the zoom range
$E get_features collection=<id> bbox=139.6,35.6,139.9,35.8 limit=20
$E make_map collection=<id> color_by=landuse values='["residential","commercial"]' label=name
$E export_collection collection=<id> format=geoparquet out=./parcels.parquet

$E place_nearby lat=35.6812 lon=139.7671 radius=1 types=food out=./food.geojson
$E import_data source=./food.geojson title="Food near the station"
$E make_map collection=<new id> basemap=noir variant=dark
```

Arguments are `key=value` (values parsed as JSON when possible) or one JSON object. Every tool accepts `org` and `project` to override the defaults for a call.

## What's inside

```
.claude-plugin/marketplace.json        the marketplace (install id: elemnt@elemnt-skill)
plugins/elemnt/
  .claude-plugin/plugin.json           the plugin manifest
  skills/elemnt/SKILL.md               the skill: operating rules, intent routing, the map flow,
                                       the ELEMNT ecosystem knowledge, an API map
  skills/elemnt/elemnt.py              the client and MCP server, 69 tools, stdlib only, Python 3.8+
  commands/elemnt.md                   /elemnt
skills/elemnt/                         built: the same skill at the standard Agent Skills location
gemini-extension.json, GEMINI.md       the Gemini CLI extension
AGENTS.md                              instructions for agents that read AGENTS.md
dist/SKILL.cowork.md                   built: SKILL.md + the client embedded, for Cowork
scripts/build.py                       builds dist/ and checks versions and punctuation
tests/run_tests.py                     end-to-end tests against a local mock of the routes, plus an MCP protocol test
examples/                              a style.json and map.html produced by make_map
```

### The skill

**Platform (app.elemnt.earth, with your API key)**

- Projects and collections: list, read, create, update, soft or hard delete, restore
- Schema: read a collection's schema, get a suggested one for existing data, see why a row was rejected
- Views: save a map view on the platform and fetch its compiled `style.json`
- Pipelines: run several modules as one job, ad hoc or saved in the project
- Features (OGC API Features): query with bbox, datetime, sort, paging; add, patch, replace, delete
- Import: local file, folder, `.zip`, GeoJSON URL, or a storage prefix. Shapefile sidecars are checked before upload. A multi-layer GeoPackage becomes one collection per layer.
- Tiles: `generate_tiles`, `regenerate_tiles`. The engine plans the zoom range from the data, so the default call sends no zooms; a collection keeps one tileset, rebuilt in place. Tiles are built only by the platform's tile jobs. The client refuses `.pmtiles` / `.mbtiles` / `.mvt` / `.pbf` uploads and manual tileset registration.
- Export: GeoPackage, GeoJSON, GeoParquet, FlatGeobuf, NDJSON, KML, KMZ, Shapefile, TAB, optionally reprojected (`crs`), downloaded to disk
- Jobs: list, status, live progress feed, wait, cancel, download outputs
- Modules: list, inspect the input spec, run, register, publish a version
- Storage and views: list files, list views, fetch a view's Style JSON
- Raw `api` tool for any endpoint not wrapped

**ELEMNT Place (place.elemnt.earth, public, no key)**

- `place_search`, `place_autocomplete`, `place_nearby`, `place_reverse`, `place_get`, `place_types`
- `out=` saves results as GeoJSON with Overture attribution, ready for `import_data`

**ELEMNT Cartographer (carto.elemnt.earth, public, no key)**

- `carto_styles` lists the 49 basemap styles in 9 groups with style URLs; `carto_style` fetches one

**Maps**

- `make_map` builds `style.json` (a Cartographer basemap plus the collection's tiles as an overlay, styled by geometry with optional data-driven color and labels) and `map.html` (MapLibre 4 from cdnjs with an unpkg fallback, pmtiles inlined, fit to bounds, click popups, "Powered by ELEMNT" badge, OSM and Protomaps credits; opens from `file://` and inside sandboxed previews, and explains itself in-page when a viewer blocks WebGL or the CDN)

**Knowledge**

Section 9 of the skill carries the ecosystem (platform, Place, Cartographer, Earth Traffic, GeoDebug, the blog), how the platform is organized, formats, the standards posture, release history, what is coming next, what ELEMNT does not build, JSON Style know-how, and the rules for talking about ELEMNT. Product questions are answered from there; questions about your data are answered by calling the tools.

### Standing rules the skill enforces

1. Imported data always gets tiled (`import_data` runs the tile job after the import).
2. Tiles come from the ELEMNT API only. No local tippecanoe, no uploading pre-built tiles.
3. After data lands, offer a map once. On yes, deliver `style.json` and the HTML preview.
4. Destructive calls (hard delete, replace on import, delete tileset, delete pipeline, delete module) are confirmed first.
5. Credentials live in `~/.config/elemnt/config.json` (mode 600) and are never echoed; `whoami` masks them. The platform signs the links it returns with the key, and the client strips that from everything it prints, logs or saves, so a key does not end up in chat or in a `style.json`.
6. Place data always carries "© Overture Maps Foundation + OpenStreetMap contributors".

### Output contract

```json
{"ok": true,  "tool": "get_features", "result": {...}}
{"ok": false, "tool": "import_data",  "error": "...", "status": 401, "detail": {...}}
```

Progress for long jobs streams to stderr. Exit code 0 on success, 1 on a tool error, 2 on a bad argument.

Credentials, first match wins: `configure` values, or the environment (`ELEMNT_API_KEY`, `ELEMNT_ACCESS_TOKEN`, `ELEMNT_CLIENT_ID` + `ELEMNT_CLIENT_SECRET`, `ELEMNT_API_BASE`, `ELEMNT_ORG_ID`, `ELEMNT_PROJECT_ID`). A key given only through the environment resolves its own organization. Listing or creating organizations, and creating or changing a datastore or storage target, want a user token or a service client rather than a key; the 401/403 hint says so.

## When something goes wrong

- **`map.html` shows a notice instead of a map** (`Script error`, `WebGL is not available`, `Map libraries did not load`): the viewer is a sandbox that blocks WebGL, workers, the script CDN, or tile requests. The file is fine. Open it in a normal browser, or use `style.json` in your own MapLibre app.
- **`collection has no tileset yet`**: run `generate_tiles`. The skill will not build tiles locally.
- **401 / 403**: the key is revoked, expired, out of scope for that project, or the route wants a token. The error carries a hint.
- **`unexpected presign response shape` / missing `jobId`**: the platform answered in a shape this client version does not know, most likely after a platform update. The helpers `find_list`, `pick`, `deep_find`, and `output_value` in `elemnt.py` are the places to adjust.
- **`this collection has two or more tilesets`**: pass `tileset=<id>` from the list in the error, or remove the extras with `delete_tileset`.

The full playbook is section 8 of the skill.

## Contributing

`plugins/elemnt/skills/elemnt/elemnt.py` is the source of truth for the client and `plugins/elemnt/skills/elemnt/SKILL.md` for the skill. After a change:

```bash
python3 tests/run_tests.py       # needs no credentials; make_map is skipped offline
python3 scripts/build.py         # rebuilds skills/elemnt/ and dist/SKILL.cowork.md, checks versions and punctuation
claude plugin validate .         # marketplace and manifest
```

Bump the version in `elemnt.py` (`__version__`), `plugins/elemnt/.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json` (entry and metadata), `gemini-extension.json`, the "expect" line and section 1 of `SKILL.md`, and add a `CHANGELOG.md` entry. `scripts/build.py --check` fails until they all agree. Prose in this repo uses no em dash or en dash; the build checks that too.

## Known gaps

- The client has been exercised against a mock and, in 1.3.0, re-read against the platform services and catalog modules (request paths, bodies, the upload response, module inputs and outputs). On 2026-12-11 it was run end to end against the live platform with an organization key: import, schema, feature writes (including a schema rejection), tiles and an in-place rebuild, export, views, an ad hoc pipeline, and `make_map`.
- An API key covers projects, collections, schema, storage, tiles, views, features, jobs, pipelines and modules. Listing or creating organizations, and creating or changing a datastore or storage target, need a user token.
- Private tilesets need the key in the browser: `make_map embed_key=true` (keep that HTML private) or make the tileset public.

## Credits

Basemaps: ELEMNT Cartographer on OpenStreetMap (ODbL) and Protomaps (BSD). Places: Overture Maps Foundation (CDLA-Permissive-2.0) and OpenStreetMap contributors. Rendering: MapLibre GL JS and the pmtiles protocol.

## License

MIT. See `LICENSE`.
