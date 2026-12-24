"""Servidor MCP (Model Context Protocol, transporte «Streamable HTTP», respuestas JSON) para que
ChatGPT (conectores / modo desarrollador), Claude u otro cliente MCP dirijan la producción.

Endpoint: POST /mcp  (o /mcp/<token> para clientes que no permiten cabeceras propias).
Autenticación: el mismo token del estudio (Authorization: Bearer, X-Token, ?token= o ruta).
Herramientas = studio.ops.OPS. No ejecuta código arbitrario: sólo esas operaciones con argumentos JSON validados.
"""
from __future__ import annotations
import json

PROTOCOL = "2025-06-18"
SERVER = {"name": "bysp-studios", "version": "11.0.0-dev"}
LEGACY_SERVER_NAMES = ("8bitsmedicine-studio",)   # nombre anterior (clientes ya configurados siguen funcionando: la URL no cambia)
INSTRUCTIONS = ("Motor de animación médica pixel art 9:16 con voz neuronal Kokoro. Flujo: validate_project → "
                "render_preview (revisar) → render_video → get_render_status (repetir hasta done) → get_render_result y entrega al usuario el enlace downloads.mp4.url "
                "(HTTPS, firmado, caduca). Para vídeos ya hechos usa list_renders → get_render_result, sin volver a renderizar. "
                "Formato de proyecto: ver docs/CHATGPT.md (MKR 1.0, BioScene 2.0 o remaster de un vídeo original). "
                "No inventes referencias; el médico responsable aprueba cada episodio. "
                "V8: consulta get_capabilities antes de escribir un proyecto BioScene 2.1 (engine cine); usa sólo mundos, "
                "anclas y mecanismos existentes y comunica las capacidades que falten. Presenta un enlace de Drive como "
                "permanente sólo si persistent.storage_state == 'drive_api_verified'. "
                "V8.1 (motor 3D): get_capabilities_3d → escribe un plan de rodaje (engine cine3d, docs/v81/DIRECCION_3D.md) → "
                "validate_plan (lee missing_capabilities y comunícalas) → preview_plan (inspecciona los PNG) → ajusta → render_plan "
                "(profile 'auto' elige según el hardware; get_render_profiles lo muestra; look por defecto: atlas = Cinematic Atlas). "
                "Identidad BySP Studios (marca de agua + cierre de 1,8 s incluido en la duración; sin introducción): "
                "se añade sola; get_brand / set_brand / preview_brand. "
                "drive_acceptance certifica la persistencia real en dos fases. "
                "EDITOR DE VÍDEO (VideoScope Studio): las herramientas editor_* actúan sobre el montaje que la persona tiene abierto. "
                "Empieza por editor_state; los planos se numeran desde 1. Hace falta que la persona active el permiso en el módulo IA.")

_T = {"string": {"type": "string"}, "number": {"type": "number"}, "boolean": {"type": "boolean"},
      "array": {"type": "array", "items": {"type": "number"}},
      "changes": {"type": "array", "items": {"type": "object", "properties": {
          "op": {"type": "string", "enum": ["set", "append", "insert", "remove"]},
          "path": {"type": "string", "description": "p. ej. scenes/2/shots/0/zoom"}, "value": {}},
          "required": ["path"]}},
      "scenes": {"type": "array", "items": {"type": "object"}, "description": "escenas BioScene 2.1 (ver docs/v8/BIOSCENE_2.1.md)"},
      "object": {"type": "object"},
      "object|string": {"description": "Proyecto JSON (objeto) o ruta dentro de projects/ u output/uploads/",
                        "anyOf": [{"type": "object"}, {"type": "string"}]}}


def tools():
    from .ops import OPS
    out = []
    for name, (_, desc, schema) in OPS.items():
        props = {k: dict(_T[v.rstrip("*")]) for k, v in schema.items()}
        out.append({"name": name, "description": desc,
                    "inputSchema": {"type": "object", "properties": props,
                                    "required": [k for k, v in schema.items() if v.endswith("*")]},
                    "annotations": {"readOnlyHint": name in ("list_voices", "validate_project", "get_render_status",
                                                             "get_render_result", "render_preview", "get_capabilities",
                                                             "list_entities", "list_mechanisms", "list_materials",
                                                             "list_cameras", "list_simulations", "inspect_scene",
                                                             "get_quality_metrics", "request_changes", "create_project",
                                                             "get_capabilities_3d", "validate_plan", "preview_plan",
                                                             "get_render_profiles", "get_brand", "preview_brand", "editor_state")}})
    return out


def _result(rid, result):
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def _err(rid, code, msg):
    return {"jsonrpc": "2.0", "id": rid, "error": {"code": code, "message": msg}}


def handle(msg):
    if isinstance(msg, list):
        r = [x for x in (handle(m) for m in msg) if x is not None]
        return r or None
    rid, method = msg.get("id"), msg.get("method", "")
    if rid is None:  # notificación (p. ej. notifications/initialized)
        return None
    if method == "initialize":
        return _result(rid, {"protocolVersion": msg.get("params", {}).get("protocolVersion", PROTOCOL),
                             "capabilities": {"tools": {"listChanged": False}, "resources": {}}, "serverInfo": SERVER,
                             "instructions": INSTRUCTIONS})
    if method == "ping":
        return _result(rid, {})
    if method == "resources/list":
        return _result(rid, {"resources": []})
    if method == "resources/read":  # archivos pequeños (MP3, SRT, PNG) por el propio MCP
        from . import delivery
        import base64
        uri = msg.get("params", {}).get("uri", "")
        try:
            fid = uri.split("/dl/", 1)[1].split("/", 2)[2] if "/dl/" in uri else uri.replace("bysp://", "").replace("8bm://", "")
            from urllib.parse import unquote
            p = delivery.resolve_file_id(unquote(fid))
            if p.stat().st_size > 8_000_000:
                return _err(rid, -32602, "archivo grande: usa el enlace https o get_file_chunk")
            b = p.read_bytes(); mime = delivery.MIME.get(p.suffix)
            item = {"uri": uri, "mimeType": mime}
            item.update({"text": b.decode("utf-8")} if p.suffix in (".srt", ".json") else {"blob": base64.b64encode(b).decode()})
            return _result(rid, {"contents": [item]})
        except Exception as e:
            return _err(rid, -32602, f"recurso no disponible: {e}")
    if method == "tools/list":
        return _result(rid, {"tools": tools()})
    if method == "tools/call":
        from . import ops
        p = msg.get("params", {})
        try:
            data = ops.call(p.get("name"), p.get("arguments") or {})
            content = [{"type": "text", "text": json.dumps(data, ensure_ascii=False)[:200_000]}]
            dl = data.get("downloads") if isinstance(data, dict) else None
            if dl:  # enlaces como resource_link (MCP 2025-06-18): el cliente los muestra/descarga
                for k, f in dl.items():
                    for x in (f if isinstance(f, list) else [f]):
                        if x.get("absolute"):
                            content.append({"type": "resource_link", "uri": x["url"], "name": x["name"],
                                            "mimeType": x["mime"], "description": f"{k} · {x['bytes']} bytes · caduca {x['expires_at']}"})
                if dl.get("mp4", {}).get("absolute"):
                    content.insert(0, {"type": "text", "text": f"Vídeo listo. Enlace de descarga directa (caduca {dl['mp4']['expires_at']}): {dl['mp4']['url']}"})
            return _result(rid, {"content": content, "structuredContent": data, "isError": False})
        except Exception as e:  # el error vuelve al director como texto legible
            return _result(rid, {"content": [{"type": "text", "text": f"Error: {e}"}], "isError": True})
    return _err(rid, -32601, f"método no soportado: {method}")


def puente(url="http://127.0.0.1:8000", token=None):
    """Transporte stdio para clientes que lanzan un programa (Claude Desktop y similares): reenvía cada línea al estudio abierto."""
    import sys, urllib.request
    from .config import env
    from .ia import token_guardado
    token = token or env("TOKEN") or token_guardado(); abrir = urllib.request.build_opener(urllib.request.ProxyHandler({})).open; sesion = {}
    for linea in sys.stdin:
        if not linea.strip(): continue
        rid = None
        try:
            m = json.loads(linea); rid = m.get("id") if isinstance(m, dict) else None
            with abrir(urllib.request.Request(url.rstrip("/") + "/mcp", linea.encode(), {"X-Token": token, "Content-Type": "application/json", **sesion}), timeout=900) as r:
                s = r.read().decode()
                if r.headers.get("Mcp-Session-Id"): sesion = {"Mcp-Session-Id": r.headers["Mcp-Session-Id"]}
        except Exception as e:
            s = json.dumps(_err(rid, -32000, f"El estudio no responde en {url}. Ábrelo con: python -m studio serve ({e})"), ensure_ascii=False) if rid is not None else ""
        if s.strip(): sys.stdout.write(s.strip() + "\n"); sys.stdout.flush()
