"""Prueba de aceptación MCP V8.1 con un cliente SIMULADO (este script), sobre HTTP local y con token.

IMPORTANTE: esto NO es una prueba con ChatGPT. Verifica que el servidor cumple el protocolo y que el flujo
completo funciona; la prueba real se hace siguiendo docs/v81/ACEPTACION_CHATGPT.md desde ChatGPT y se registra
aparte. El informe se marca con "client": "simulado".

Uso:  python tools/mcp_acceptance.py [--out docs/v81/mcp_aceptacion_simulada.json] [--render]
"""
from __future__ import annotations
import argparse, json, sys, threading, time, urllib.request, urllib.error, copy
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "docs/v81/mcp_aceptacion_simulada.json"))
    ap.add_argument("--render", action="store_true", help="incluye un render_plan corto (perfil preview, 1,5 s)")
    a = ap.parse_args()
    from studio import server
    srv = server.ThreadingHTTPServer(("127.0.0.1", 8777), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:8777/mcp/{server.TOKEN}"; n = [0]; steps = []

    def rpc(method, params=None, u=url):
        n[0] += 1
        req = urllib.request.Request(u, json.dumps({"jsonrpc": "2.0", "id": n[0], "method": method, "params": params or {}}).encode(),
                                     {"Content-Type": "application/json", "Accept": "application/json, text/event-stream"})
        try:
            return json.loads(urllib.request.urlopen(req, timeout=900).read())
        except urllib.error.HTTPError as e:
            return {"http": e.code}

    def tool(name, **args):
        t0 = time.time(); r = rpc("tools/call", {"name": name, "arguments": args})
        res = r.get("result", {}); ok = not res.get("isError", True)
        sc = res.get("structuredContent") if ok else res.get("content", [{}])[0].get("text")
        steps.append({"tool": name, "ok": ok, "seconds": round(time.time() - t0, 2)})
        return ok, sc

    def check(name, cond, detail=""):
        steps.append({"check": name, "ok": bool(cond), "detail": str(detail)[:300]})

    check("rechaza_sin_token", rpc("initialize", u="http://127.0.0.1:8777/mcp").get("http") in (401, 403))
    init = rpc("initialize", {"protocolVersion": "2025-06-18"})["result"]
    check("initialize", init["serverInfo"]["version"].startswith("8.1"), init["serverInfo"])
    names = [t["name"] for t in rpc("tools/list")["result"]["tools"]]
    need = ["get_capabilities_3d", "validate_plan", "preview_plan", "render_plan", "export_mesh", "drive_acceptance",
            "get_render_status", "list_productions", "verify_persistence"]
    check("tools_list_v81", all(x in names for x in need), [x for x in need if x not in names])
    ok, cap = tool("get_capabilities_3d")
    check("consultar_capacidades", ok and "embryo_cs13" in cap["library"]["entities"], cap and cap.get("library", {}).get("missing_by_scale"))
    # 1) el cliente DISEÑA una escena original (no la del ejemplo): bicapa + KIT + SCF, plano macro
    plan = {"engine": "cine3d", "title": "aceptacion mcp", "look": "biolum", "fps": 12, "size": [270, 480],
            "scenes": {"m": {"detail": 2.0, "entities": [
                {"id": "b", "type": "lipid_bilayer", "params": {"extent": [40, 40]}},
                {"id": "k", "type": "receptor_population", "params": {"group": "kit", "max": 10}},
                {"id": "s", "type": "ligand_population", "params": {"group": "scf", "max": 5}}]}},
            "shots": [{"id": "a", "scene": "m", "dur": 3.0, "type": "macro",
                       "camera": {"move": "orbita", "target": [0, 3, 0], "dist": [36, 28], "yaw": [-20, 25], "pitch": 12},
                       "mechanism": {"type": "union_scf_kit", "params": {"t_union": 1.5, "t_dim": 2.2, "t_fos": 2.6}},
                       "labels": [{"text": "KIT", "anchor": {"follow": "kit", "index": 0}}]}]}
    ok, v = tool("validate_plan", plan=plan); check("validar_escena_original", ok and v["valid"], v)
    bad = copy.deepcopy(plan); bad["scenes"]["m"]["entities"].append({"id": "x", "type": "ribosoma_inexistente"})
    ok, v2 = tool("validate_plan", plan=bad)
    check("informa_capacidad_faltante", ok and v2["missing_capabilities"] and "ribosoma" in json.dumps(v2["missing_capabilities"]), v2.get("missing_capabilities"))
    inj = copy.deepcopy(plan); inj["shots"][0]["camera"]["dist"] = ["__import__('os')"]
    ok, v3 = tool("validate_plan", plan=inj); check("rechaza_valores_no_numericos", ok and not v3["valid"], v3)
    ok, pv = tool("preview_plan", plan=plan, times=[0.5, 2.5])
    check("solicitar_previsualizacion", ok and len(pv["frames"]) == 2, pv if not ok else [f["png"] for f in pv["frames"]])
    if ok:
        from PIL import Image
        im = Image.open(pv["frames"][1]["path"]); colors = len(im.getcolors(1 << 16) or [])
        check("inspeccionar_fotogramas", im.size == (540, 960) and colors > 8, {"size": im.size, "colors": colors})
    # 2) modificar la escena (cambio de look y de cámara) y volver a previsualizar
    plan2 = copy.deepcopy(plan); plan2["look"] = "dramatico"; plan2["shots"][0]["camera"]["pitch"] = 25
    ok, pv2 = tool("preview_plan", plan=plan2, times=[2.5]); check("modificar_escena", ok, pv2 if not ok else pv2["frames"][0]["png"])
    if a.render:
        ok, job = tool("render_plan", plan=plan2, profile="preview", t0=0.0, t1=1.5)
        st = None
        while ok:
            ok2, st = tool("get_render_status", job_id=job["job_id"])
            if st["status"] in ("done", "error", "interrupted"): break
            time.sleep(2)
        check("renderizar_secuencia", st and st["status"] == "done", st and (st.get("error") or st.get("result", {}).get("mp4_url")))
    ok, me = tool("export_mesh", plan=plan, scene="m", resolution=64); check("exportar_malla", ok and me.get("vertices", 0) > 100, me)
    ok, dr = tool("drive_acceptance", phase="escribir")
    check("persistencia_drive_estado_honesto", ok and dr["accepted"] is False, dr.get("criteria") if ok else dr)
    srv.shutdown()
    rep = {"client": "simulado (tools/mcp_acceptance.py) — NO es una prueba con ChatGPT", "server": init["serverInfo"],
           "when": time.strftime("%Y-%m-%dT%H:%M:%S"), "passed": sum(1 for s in steps if s.get("ok")),
           "total": len(steps), "steps": steps,
           "pending_real_tests": ["ChatGPT (modo desarrollador / conector) — docs/v81/ACEPTACION_CHATGPT.md",
                                  "Google Drive real en Colab — drive_acceptance escribir → reiniciar → recuperar"]}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    print(json.dumps({k: rep[k] for k in ("client", "passed", "total")}, ensure_ascii=False))
    for s in steps:
        if not s.get("ok"): print("FALLO:", s)


if __name__ == "__main__":
    main()
