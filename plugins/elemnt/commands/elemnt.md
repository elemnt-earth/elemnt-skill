---
description: Operate ELEMNT with your API key (import, tiles, features, places, maps) or ask anything about the ELEMNT ecosystem.
argument-hint: "[what you want to do, e.g. import ./parcels.gpkg and map it]"
---

Invoke the `elemnt` skill and carry out this request end to end:

$ARGUMENTS

Rules that always apply, from the skill:

1. Locate the client first (skill section 1), then run `whoami`. If the credential is missing, ask for the ELEMNT API key once, configure, and continue the request without making the user repeat it.
2. Imported data always gets tiled, and tiles are built only by the ELEMNT API. Never tile locally and never upload pre-built tiles.
3. After data lands, offer a map once. On yes, deliver `style.json` and `map.html`.
4. Confirm before any hard delete or module delete.
5. Never echo the API key.

If $ARGUMENTS is empty, run `whoami` and then ask in one short question what the user wants to do (import data, query features, make a map, search places, or something else).
