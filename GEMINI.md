# ELEMNT extension

This extension connects Gemini CLI to ELEMNT, the cloud-native geospatial data platform, through the `elemnt` MCP server and the `elemnt` skill.

- For any ELEMNT task, use the `elemnt` tools. Start with `whoami`. If it reports that nothing is configured, ask the user for their ELEMNT API key and call `configure`. Never echo the key.
- Activate the `elemnt` skill for the full operating rules, the map flow and product knowledge.
- Imported data always gets tiled (`import_data` does it). Tiles are built by the platform only, never locally.
- Leave `minzoom` and `maxzoom` unset unless the user asks for a range.
- Confirm before a hard delete, an import with `replace`, `delete_tileset`, `delete_pipeline` or `delete_module`.
- After data lands, offer a map once and build it with `make_map`.
