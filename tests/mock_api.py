import json, re, http.server, threading
S={"jobs":{},"polls":{},"exec":[],"auth":[]}
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self,*a): pass
    def send(self,c,o=None,raw=None,ctype="application/json"):
        b=raw if raw is not None else (json.dumps(o).encode() if o is not None else b"")
        self.send_response(c); self.send_header("Content-Type",ctype); self.send_header("Content-Length",str(len(b)))
        if raw is not None: self.send_header("Content-Disposition",'attachment; filename="export_C1.gpkg"')
        self.end_headers(); self.wfile.write(b)
    def body(self):
        n=int(self.headers.get("Content-Length",0)); return self.rfile.read(n)
    def authed(self):
        k=self.headers.get("x-api-key"); t=self.headers.get("Authorization")
        S["auth"].append((self.command,self.path.split("?")[0],"key" if k else "bearer" if t else None))
        return k=="elemnt_proj_SECRETKEY123" or t=="Bearer T"
    def do_PUT(self):
        S["puts"]=S.get("puts",[])+[dict(self.headers)]
        self.body(); self.send(200,{})
    def do_PATCH(self):
        if not self.authed(): return self.send(401,{"error":"unauthorized"})
        self.body(); self.send(204)
    def do_DELETE(self):
        if not self.authed(): return self.send(401,{"error":"unauthorized"})
        self.send(204)
    def do_POST(self):
        p=self.path; b=self.body()
        if not self.authed(): return self.send(401,{"error":"unauthorized"})
        j=json.loads(b or b"{}")
        if "/storage/files/batch/confirm" in p: return self.send(200,{"ok":True})
        if p.endswith("/storage/files/batch"):
            S["presign"]=j
            return self.send(200,{"summary":{"total":len(j["items"]),"succeeded":len(j["items"]),"failed":0},"items":[{"path":it["path"],"ok":True,"result":{"fileId":f"F{i}","public":False,"path":it["path"],"mode":"single","status":"pending","expiresAt":None,"actions":{"upload":{"href":f"/api/management/v1.0/storage/o/x/F{i}?sig=1","method":"PUT","headers":{"x-upload-token":"tok"}},"confirm":{"href":"/c","method":"POST"},"download":{"href":"/d","method":"GET"}}}} for i,it in enumerate(j["items"])]})
        if re.search(r"/projects/PROJ1/collections$",p): return self.send(201,{"id":"C9","alias":j["alias"],"title":j["title"],"sent":j})
        if re.search(r"/projects/PROJ1/views$",p): return self.send(201,dict(j,id="V1"))
        if re.search(r"/pipelines$",p): return self.send(201,{"id":"P1","name":(j.get("spec") or {}).get("name")})
        m=re.match(r"/api/processes/(\w+)/(\w+)/pipelines/(?:(\w+)/)?execute$",p)
        if m:
            jid=f"J{len(S['jobs'])}"; S["jobs"][jid]="skip-me" if m.group(3)=="PSKIP" else "pipeline"; S["exec"].append(("pipeline",j)); S["polls"][jid]=0
            return self.send(200,{"ok":True,"queued":True,"jobId":jid})
        if re.search(r"/collections/C1/items$",p): return self.send(201,[{"id":"f1"}])
        m=re.match(r"/api/processes/(\w+)/(\w+)/([\w-]+)/execute",p)
        if m:
            jid=f"J{len(S['jobs'])}"; S["jobs"][jid]=m.group(3); S["exec"].append((m.group(3),j)); S["polls"][jid]=0
            return self.send(200,{"ok":True,"queued":True,"jobId":jid})
        if p.startswith("/api/processes/dismiss/"): return self.send(200,{"ok":True})
        self.send(404,{"error":p})
    def do_GET(self):
        p=self.path; path=p.split("?")[0]
        if path.endswith("/health") or path.endswith("/health/"): return self.send(200,{"status":"ok"})
        if not self.authed(): return self.send(401,{"error":"unauthorized"})
        if path.endswith("/auth/verify"): return self.send(200,{"ok":True,"apiKey":{"id":"K1","orgId":"ORG1","scope":"project","projectIds":["PROJ1"]}})
        if re.search(r"/projects/PROJ1/collections$",path): return self.send(200,{"collections":[{"id":"C1","alias":"roads","title":"Roads","itemType":"feature","links":[1,2]}]})
        if re.search(r"/collections/C1/items$",path): return self.send(200,{"type":"FeatureCollection","numberMatched":2,"numberReturned":1,"features":[{"type":"Feature","id":"f1","geometry":None,"properties":{"q":p}}]})
        m=re.match(r"/api/processes/jobs/(\w+)(/progress|/outputs/file)?$",path)
        if m:
            jid=m.group(1); mod=S["jobs"][jid]
            if m.group(2)=="/progress": return self.send(200,{"ok":True,"progress":[{"source":"system","stage":"running","message":f"{mod} 50%"}]})
            if m.group(2)=="/outputs/file": return self.send(200,raw=b"GPKGDATA",ctype="application/octet-stream")
            S["polls"][jid]+=1
            if S["polls"][jid]<2: return self.send(200,{"jobId":jid,"status":"running"})
            if mod=="skip-me": return self.send(200,{"jobId":jid,"status":"skipped"})
            outs={"import-features":[{"name":"collections","type":"json","value":[{"collectionId":"C1","layer":"","count":7,"schema":None}]},{"name":"imported_count","value":7}],
                  "generate-pmtiles":[{"name":"tileset_id","value":"TS1"},{"name":"tileset_path","value":"t/TS1.pmtiles"}],
                  "export-features":[{"name":"file","path":"x","href":"/jobs/%s/outputs/file"%jid}]}.get(mod,[{"name":"result","value":1}])
            return self.send(200,{"jobId":jid,"status":"success","outputs":outs})
        if path.endswith("/organizations"): return self.send(403,{"error":"api key cannot list organizations"})
        if re.search(r"/collections/C1/schema$",path): return self.send(200,{"type":"object","properties":{"name":{"type":"string"}}})
        if re.search(r"/collections/C1/schema-suggestion$",path): return self.send(200,{"schema":{"type":"object"},"sampled":200})
        if re.search(r"/collections/C1/stats$",path): return self.send(200,{"count":2})
        if re.search(r"/api/processes/collections/C1/jobs$",path): return self.send(200,{"jobs":[]})
        if re.search(r"/views/V1$",path): return self.send(200,{"id":"V1"})
        if re.search(r"/pipelines$",path): return self.send(200,{"items":[{"id":"P1"}]})
        if re.search(r"/collections/C1/tiles$",path): return self.send(200,{"tilesets":[{"id":"TS1","alias":"roads_1"}] if any(m=="generate-pmtiles" for m,_ in S["exec"]) else []})
        if re.search(r"/tiles/TS1$",path): return self.send(200,{"id":"TS1","visibility":"private","tilejson":"3.0.0","tiles":["http://127.0.0.1:8766/tiles/TS1/{z}/{x}/{y}.mvt"],"vector_layers":[{"id":"roads_layer"}],"bounds":[139.6,35.55,139.9,35.8]})
        if re.search(r"/collections/C1$",path): return self.send(200,{"id":"C1","alias":"roads","title":"City Roads","geometryDimension":1,"extent":{"spatial":{"bbox":[[139.6,35.55,139.9,35.8]]}}})
        if "/api/processes/modules/" in path: return self.send(200,{"items":[{"id":"generate-pmtiles"}],"paging":{"total":1}})
        self.send(404,{"error":p})
srv = http.server.ThreadingHTTPServer(("127.0.0.1",8766),H)
threading.Thread(target=srv.serve_forever,daemon=True).start()
