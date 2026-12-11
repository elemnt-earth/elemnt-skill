# AGENTS.md

Guidance for AI coding agents. This repository ships `elemnt`, a skill and tool client for ELEMNT, the cloud-native geospatial data platform. There are two reasons an agent reads this file.

## If the user wants to use ELEMNT

Use the skill, do not reinvent it.

- **Your agent supports Agent Skills** (a `SKILL.md` folder): load `skills/elemnt/SKILL.md`. It carries the operating rules, the intent to tool routing, the map flow and the product knowledge. The client `elemnt.py` sits beside it.
- **Your agent supports MCP**: start the server with `python3 skills/elemnt/elemnt.py mcp` (stdio). It exposes the same 69 tools and sends its operating rules in the `initialize` response.
- **Neither**: run the client from a shell. `python3 skills/elemnt/elemnt.py tools` lists every tool with its parameters; `python3 skills/elemnt/elemnt.py <tool> key=value` calls one and prints one JSON object.

Rules that hold on every path:

1. Ask the user for their ELEMNT API key once, pass it to `configure`, and never echo it or write it into a file, a commit or a log.
2. Imported data always gets tiled. `import_data` does this by itself.
3. Tiles are built by the ELEMNT API only. Never build tiles locally and never upload tile files.
4. Leave `minzoom` and `maxzoom` unset unless the user asks for a range. The tile engine plans them from the data.
5. Confirm with the user before a hard delete, an import with `replace`, `delete_tileset`, `delete_pipeline` or `delete_module`.
6. Place results keep the attribution the tool returns.

## If the user wants to change this repository

- Source of truth: `plugins/elemnt/skills/elemnt/elemnt.py` (client) and `plugins/elemnt/skills/elemnt/SKILL.md` (skill). `skills/elemnt/` and `dist/SKILL.cowork.md` are generated: never edit them by hand.
- After any change run, in this order:

  ```bash
  python3 scripts/build.py        # regenerates skills/elemnt/ and dist/, checks versions and punctuation
  python3 tests/run_tests.py      # end to end against a local mock, plus the MCP protocol test
  ```

- The client is standard library only and must stay that way. Python 3.8 or newer.
- A version bump touches every surface `scripts/build.py --check` lists, plus a `CHANGELOG.md` entry.
- Prose in this repository uses no em dash and no en dash. The build fails on either.
- Never commit a credential. Test fixtures use the fake key in `tests/run_tests.py` only.
