"""End-to-end tests for elemnt.py against a local mock of the ELEMNT routes.

Run from the repo root:  python3 tests/run_tests.py
Needs no network for the platform tests; make_map fetches a real Cartographer basemap (skipped if offline).
"""
import json, os, pathlib, subprocess, sys, tempfile, zipfile, sqlite3
HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parent
CLIENT = ROOT / "plugins" / "elemnt" / "skills" / "elemnt" / "elemnt.py"
sys.path.insert(0, str(HERE))
import mock_api  # noqa: E402  starts the mock server on 127.0.0.1:8766

tmp = pathlib.Path(tempfile.mkdtemp())
env = {k: v for k, v in os.environ.items() if not k.startswith("ELEMNT_")}
env["ELEMNT_CONFIG"] = str(tmp / "config.json")
KEY = "elemnt_proj_SECRETKEY123"
fails = []


def run(*args, expect_ok=True):
    r = subprocess.run([sys.executable, str(CLIENT), *args], env=env, capture_output=True, text=True, cwd=tmp)
    out = json.loads(r.stdout) if r.stdout.strip().startswith("{") else {"ok": False, "error": r.stdout[:200]}
    status = "ok" if out.get("ok") == expect_ok else "FAIL"
    if status == "FAIL":
        fails.append((args, out.get("error")))
    print(f"[{status}] {' '.join(args)[:90]}")
    return out


# fixtures
(tmp / "pts.geojson").write_text((HERE / "sample-points.geojson").read_text())
with zipfile.ZipFile(tmp / "roads.zip", "w") as z:
    for e in ("shp", "shx", "dbf"):
        z.writestr(f"roads/roads.{e}", b"x" * 10)
con = sqlite3.connect(tmp / "multi.gpkg")
con.execute("create table gpkg_contents(table_name,data_type)")
con.executemany("insert into gpkg_contents values(?,?)", [("roads", "features"), ("pois", "features"), ("img", "tiles")])
con.commit(); con.close()
(tmp / "local.pmtiles").write_bytes(b"PMTiles")

run("list_collections", expect_ok=False)                      # not configured
run("configure", json.dumps({"api_key": KEY, "base_url": "http://127.0.0.1:8766"}))
assert oct(os.stat(env["ELEMNT_CONFIG"]).st_mode)[-3:] == "600"
who = run("whoami")
assert KEY not in json.dumps(who), "key leaked in whoami"
run("list_collections")
run("get_features", "collection=C1", "bbox=139.6,35.6,139.9,35.8", "limit=5")
run("add_features", json.dumps({"collection": "C1", "geojson": "pts.geojson"}))
run("update_feature", json.dumps({"collection": "C1", "feature": "f1", "properties": {"name": "x"}}))
imp = run("import_data", json.dumps({"source": "roads.zip", "maxzoom": 12, "options": {"coalesce_densest": True}}))
assert imp["result"]["tiles"][0]["tilesetId"] == "TS1"
assert imp["result"]["collectionIds"] == ["C1"] and imp["result"]["layers"][0]["count"] == 7
assert all("declaredSize" in it for it in mock_api.S["presign"]["items"]), "declaredSize not sent"
assert any({k.lower(): v for k, v in h.items()}.get("x-upload-token") == "tok" for h in mock_api.S["puts"]), "upload action headers not forwarded"
tile_in = {i["name"]: i["value"] for i in [e for e in mock_api.S["exec"] if e[0] == "generate-pmtiles"][-1][1]["inputs"]}
assert tile_in.get("maxzoom") == 12 and "minzoom" not in tile_in, tile_in
run("import_data", "source=multi.gpkg", "tile=false")
run("import_data", "source=local.pmtiles", expect_ok=False)   # local tiles refused
run("upload_files", json.dumps({"paths": ["local.pmtiles"]}), expect_ok=False)
run("api", json.dumps({"method": "POST", "path": "/organizations/{org}/projects/{project}/collections/C1/tiles", "body": {}}), expect_ok=False)
run("generate_tiles", "collection=C1")
tile_in = {i["name"]: i["value"] for i in mock_api.S["exec"][-1][1]["inputs"]}
assert mock_api.S["exec"][-1][0] == "regenerate-tile" and tile_in == {"feature": "C1", "tileset": "TS1"}, \
    f"an existing tileset is rebuilt in place, with zooms unset so the engine plans from the data: {tile_in}"
run("regenerate_tiles", "collection=C1", "force_rebuild=true", "resolution=1:50000")
assert mock_api.S["exec"][-1][0] == "regenerate-tile"
orgs = run("list_orgs"); assert orgs["result"]["organizations"][0]["id"] == "ORG1"
cc = run("create_collection", "alias=parks"); assert cc["result"]["sent"] == {"alias": "parks", "title": "parks", "itemType": "feature"}
run("get_schema", "collection=C1"); run("suggest_schema", "collection=C1"); run("collection_stats", "collection=C1")
run("collection_jobs", "collection=C1"); run("delete_tileset", "collection=C1", "tileset=TS1")
run("create_view", json.dumps({"alias": "v", "camera": {"center": [139.76, 35.68], "zoom": 10},
    "layers": [{"id": "l1", "collectionId": "C1", "style": {"type": "simple"}}]}))
run("get_view", "view=V1"); run("update_view", json.dumps({"view": "V1", "name": "n"})); run("delete_view", "view=V1")
run("list_pipelines"); run("save_pipeline", json.dumps({"spec": {"name": "p", "steps": [{"moduleId": "import-features", "inputs": []}]}}))
rp = run("run_pipeline", "pipeline=P1"); assert rp["result"]["status"] == "success"
sk = run("run_pipeline", "pipeline=PSKIP"); assert sk["result"]["status"] == "skipped", "skipped must end the wait"
run("run_pipeline", expect_ok=False)
ex = run("export_collection", "collection=C1", "format=kml", "crs=EPSG:3857", f"out={tmp}/e.kml")
assert {i["name"] for i in mock_api.S["exec"][-1][1]["inputs"]} == {"feature", "format", "crs"}
run("export_collection", "collection=C1", "format=gpkg", f"out={tmp}/e.gpkg")
run("run_module", json.dumps({"module": "my-buffer", "inputs": {"data": "features/C1/datasets/", "buffer_num": 500}}))
run("list_modules"); run("health")
run("nope", expect_ok=False); run("get_feature", "collection=C1", expect_ok=False)
mm = run("make_map", json.dumps({"collection": "C1", "out_dir": str(tmp / "m1"), "color_by": "class", "values": ["motorway", "primary"], "label": "name"}))
if mm.get("ok"):
    st = json.load(open(tmp / "m1" / "style.json"))
    assert st["sources"]["data"]["tiles"] and any(l["id"] == "data-line" for l in st["layers"])
    assert KEY not in (tmp / "m1" / "map.html").read_text()
mm2 = run("make_map", json.dumps({"tile_url": "pts.geojson", "geometry": "point", "out_dir": str(tmp / "m2"), "title": "Points"}))
# ---- MCP server mode: the same tools over JSON-RPC on stdio
msgs = [{"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "test", "version": "0"}}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "list_tilesets", "arguments": {"collection": "C1"}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "get_feature", "arguments": {"collection": "C1"}}},
        {"jsonrpc": "2.0", "id": 5, "method": "no/such"}]
r = subprocess.run([sys.executable, str(CLIENT), "mcp"], env=env, capture_output=True, text=True, cwd=tmp,
                   input="".join(json.dumps(m) + "\n" for m in msgs))
out = {d["id"]: d for d in map(json.loads, r.stdout.splitlines())}
try:
    assert set(out) == {1, 2, 3, 4, 5}, "one reply per request and none for the notification"
    assert out[1]["result"]["protocolVersion"] == "2025-06-18" and out[1]["result"]["instructions"]
    names = [t["name"] for t in out[2]["result"]["tools"]]
    assert len(names) == len(set(names)) >= 69 and all(t["inputSchema"]["type"] == "object" for t in out[2]["result"]["tools"])
    tl = {t["name"]: t["inputSchema"] for t in out[2]["result"]["tools"]}
    assert all(p.get("description") for sch in tl.values() for p in sch["properties"].values()), "empty parameter description"
    assert tl["get_tileset"]["required"] == ["collection", "tileset"] and tl["list_collections"].get("required") is None
    assert tl["get_features"]["properties"]["limit"]["type"] == "integer" and tl["place_nearby"]["properties"]["lat"]["type"] == "number"
    assert tl["import_data"]["properties"]["replace"]["type"] == "boolean" and "type" not in tl["import_data"]["properties"]["source"]
    assert all(set(sch.get("required", [])) <= set(sch["properties"]) for sch in tl.values()), "required names a missing parameter"
    assert out[3]["result"]["isError"] is False and json.loads(out[3]["result"]["content"][0]["text"])["ok"]
    assert out[4]["result"]["isError"] is True and out[5]["error"]["code"] == -32601
    assert KEY not in r.stdout, "key leaked over MCP"
    print("[ok] mcp: initialize, tools/list, tools/call, error paths")
except AssertionError as e:
    fails.append(("mcp", str(e))); print("[FAIL] mcp", e)

print("modules executed by the mock:", [m for m, _ in mock_api.S["exec"]])
print("\nRESULT:", "ALL PASSED" if not fails else f"{len(fails)} FAILED: {fails}")
sys.exit(1 if fails else 0)
