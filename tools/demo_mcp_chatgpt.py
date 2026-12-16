import json, threading, time, urllib.request, sys
from studio import server
srv = server.ThreadingHTTPServer(("127.0.0.1", 8766), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:8766/mcp/{server.TOKEN}"   # forma de URL para clientes sin cabeceras propias
n = [0]
def rpc(method, params=None, url=URL):
    n[0] += 1
    req = urllib.request.Request(url, json.dumps({"jsonrpc": "2.0", "id": n[0], "method": method, "params": params or {}}).encode(),
                                 {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
    try: return json.loads(urllib.request.urlopen(req).read())
    except urllib.error.HTTPError as e: return {"http": e.code}
def tool(name, **a):
    r = rpc("tools/call", {"name": name, "arguments": a})["result"]
    if r["isError"]: raise SystemExit(r["content"][0]["text"])
    return r["structuredContent"]
print("sin token:", rpc("initialize", url="http://127.0.0.1:8766/mcp"))
print("init:", rpc("initialize", {"protocolVersion": "2025-06-18"})["result"]["serverInfo"])
print("tools:", [t["name"] for t in rpc("tools/list")["result"]["tools"]])
print("voices:", tool("list_voices")["default"])
pv = tool("preview_voice", text="Hola, esta es una prueba de voz del estudio.")
print("preview_voice:", pv["seconds"], "s")
jobs = {}
for key, proj in (("ep01_remaster", "projects/remaster/embriologia_ep01_remaster.json"),
                  ("ep02_mkr", json.load(open("projects/mkr/embriologia_ep02_teoria_cromosomica.mkr.json")))):
    v = tool("validate_project", project=proj); print(key, "valid:", v["valid"], v.get("problems"))
    fr = tool("render_preview", project=proj); print(key, "preview frames:", len(fr["frames"]))
    jobs[key] = tool("render_video", project=proj, quality="final")["job_id"]
    while True:
        s = tool("get_render_status", job_id=jobs[key])
        if s["status"] in ("done", "error", "interrupted"): break
        time.sleep(3)
    print(key, s["status"], s.get("error"), s["progress"][-2:])
    r = tool("get_render_result", job_id=jobs[key]); print(key, json.dumps(r["result"], ensure_ascii=False)[:600])
