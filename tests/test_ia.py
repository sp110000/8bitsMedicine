"""Canal IA ↔ estudio: lista cerrada de acciones, permisos, seguridad de red y protocolo."""
import json
import re
import stat
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from studio import ia, mcp, ops


@pytest.fixture(autouse=True)
def privado(tmp_path, monkeypatch):
    monkeypatch.setenv("BYSP_PRIVATE", str(tmp_path / "p")); monkeypatch.setattr(ia, "CANAL", ia.Canal())


def test_misma_lista_en_mcp_y_editor():
    js = Path("docs/estudio.js").read_text(encoding="utf-8"); cuerpo = js.split("const ACTIONS = {")[1].split("\n};")[0]
    assert set(re.findall(r"^  (\w+):", cuerpo, re.M)) == set(ia.ACCIONES)
    t = {x["name"]: x for x in mcp.tools()}
    assert {"editor_" + k for k in ia.ACCIONES} <= set(t) and t["editor_state"]["annotations"]["readOnlyHint"] and not t["editor_remove_shot"]["annotations"]["readOnlyHint"]


@pytest.mark.parametrize("n,a", [("rm", {}), ("move_shot", {"shot": 1}), ("move_shot", {"shot": True, "to": 1}), ("move_shot", {"shot": "x", "to": 1}),
                                 ("update_shot", {"shot": 1}), ("add_title", {"text": 3, "start": 0}), ("add_title", {"text": "a", "start": float("nan")})])
def test_validar_rechaza(n, a):
    with pytest.raises(ValueError): ia.validar(n, a)


def test_extraer_tolera_modelos_pequenos():
    f, a, w = ia.extraer('<think>{"reply":"no"}</think>Vale:\n```json\n{"reply":"Sí","actions":[{"action":"move_shot","shot":"2","to":1},{"action":"x"},{"action":"script","args":{"text":"UNO\nDOS"}}]}\n```')
    assert f == "Sí" and a == [{"action": "move_shot", "args": {"shot": 2.0, "to": 1}}, {"action": "script", "args": {"text": "UNO\nDOS"}}] and len(w) == 1
    assert ia.extraer("Hola, ¿qué tal?") == ("Hola, ¿qué tal?", [], []) and ia.extraer('{"reply": "cort')[2]


def test_canal_permiso_respuesta_y_relevo():
    c = ia.CANAL
    with pytest.raises(ValueError, match="permiso"): ops.call("editor_state")
    def editor(quien, error=None):
        x = c.siguiente(quien, 5)
        if x.get("id"): c.resultado(quien, x["id"], {"quien": quien, **x}, error)
    c.siguiente("a", 0); h = threading.Thread(target=editor, args=("a",)); h.start()
    r = ops.call("editor_move_shot", {"shot": 2, "to": 1, "sobra": 1}); h.join(); assert r["quien"] == "a" and r["args"] == {"shot": 2, "to": 1}
    c.siguiente("b", 0); assert c.siguiente("a", 0) == {"replaced": True}
    h = threading.Thread(target=editor, args=("b", "No existe el plano 9.")); h.start()
    with pytest.raises(ValueError, match="plano 9"): ops.call("editor_remove_shot", {"shot": 9})
    h.join(); t = time.time(); threading.Timer(.2, c.cerrar, ("b",)).start()
    with pytest.raises(ValueError, match="cerró"): c.pedir("undo", {}, 10)
    assert time.time() - t < 3 and not c.conectado() and not c.cola
    c.siguiente("d", 0)
    with pytest.raises(ValueError, match="a tiempo"): c.pedir("undo", {}, .1)
    assert not c.cola                                             # una orden caducada no se ejecuta más tarde


@pytest.mark.parametrize("u", ["https://api.openai.com/v1", "http://192.168.1.4:8080/v1", "http://127.0.0.1@malo.com/v1", "http://127.0.0.1.malo.com/v1", "file:///etc/passwd"])
def test_solo_modelos_de_este_equipo(u):
    with pytest.raises(ValueError, match="este equipo"): ia.conectar({"url": u})


def test_protocolo_token_y_archivo_privado(monkeypatch):
    monkeypatch.setenv("HTTP_PROXY", "http://127.0.0.1:9"); vistos = []
    class M(BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def r(self, d, c=200, **h):
            b = json.dumps(d).encode(); self.send_response(c); [self.send_header(k, v) for k, v in h.items()]; self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
        def do_GET(self):
            if self.path.startswith("/ir"): return self.r({}, 302, Location="http://127.0.0.1:1/v1/models")
            vistos.append(dict(self.headers)); self.r({"data": [{"id": "uno"}, {"id": "dos"}]})
        def do_POST(self): vistos.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); self.r({"choices": [{"message": {"content": '{"reply":"ok","actions":[]}'}}]})
    s = ThreadingHTTPServer(("127.0.0.1", 0), M); threading.Thread(target=s.serve_forever, daemon=True).start(); b = f"http://127.0.0.1:{s.server_port}"
    try:
        e = ia.conectar({"url": b + "/v1/", "token": "t0"}); assert e["models"] == ["uno", "dos"] and "token" not in e and "t0" not in json.dumps(e)
        assert vistos[0]["Authorization"] == "Bearer t0" and "Origin" not in vistos[0]          # Anticristo rechaza peticiones con Origin
        assert stat.S_IMODE(ia._archivo().stat().st_mode) == 0o600
        ia.conectar({"url": b + "/v1", "model": "dos"}); assert vistos[1]["Authorization"] == "Bearer t0"
        assert ia.preguntar({"text": "hola", "state": {}})["reply"] == "ok" and vistos[2]["model"] == "dos"
        with pytest.raises(ValueError): ia.conectar({"url": b + "/ir"})
        assert not ia.olvidar()["configured"] and not ia._archivo().exists()
    finally: s.shutdown(); s.server_close()
    with pytest.raises(ValueError, match="abierta"): ia.conectar({"url": b + "/v1"})


def test_token_estable_y_privado():
    a = ia.token_guardado(); assert len(a) >= 20 and ia.token_guardado() == a and stat.S_IMODE(ia._archivo().with_name("token").stat().st_mode) == 0o600


def test_montaje_cabe_en_contexto_pequeno():
    ps = [{"shot": i, "duration": 3, "camera": "fixed", "name": "LEO", "line": "palabra " * 20} for i in range(1, 121)]
    t, aviso = ia._montaje({"shots": ps}, "acorta el plano 97"); assert "\n97. " in t and len(t) < 2600 and "de los 120" in aviso
    assert ia._montaje({"shots": ps[:3]}, "x")[1] is None and len(ia._sistema()) < 2600
    a = ia.extraer(json.dumps({"actions": [{"action": "add_shot", "args": {"name": "INT. COCINA - NOCHE", "action": "Leo: '¿De dónde?'"}}]}))[1][0]["args"]
    assert a == {"name": "Leo", "line": "¿De dónde?", "scene": "INT. COCINA - NOCHE"}
    assert ia.extraer('{"actions":[{"action":"script","args":{"text":"INT. X - DÍA\\n\\nInés: Hola."}}]}')[1][0]["args"]["text"].endswith("INÉS: Hola.")


def test_sesion_mcp_identifica_al_agente():
    """El editor muestra quién hace cada cambio: el nombre viaja de «initialize» a la orden, y se olvida al cerrar."""
    import urllib.request
    from studio import server
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    abre = urllib.request.build_opener(urllib.request.ProxyHandler({})).open; u = f"http://127.0.0.1:{srv.server_port}/mcp"
    def pide(cuerpo, metodo="POST", **h):
        with abre(urllib.request.Request(u, json.dumps(cuerpo).encode() if cuerpo else None, {"X-Token": server.TOKEN, **h}, method=metodo), timeout=20) as r: return r.headers.get("Mcp-Session-Id")
    s = pide({"id": 1, "method": "initialize", "params": {"clientInfo": {"name": "Claude <b>Code</b>"}}}); assert server.SESIONES_MCP[s] == "Claude bCode/b"
    ia.CANAL.siguiente("a", 0); visto = {}
    def editor(): x = ia.CANAL.siguiente("a", 5); visto.update(x); ia.CANAL.resultado("a", x["id"], {})
    h = threading.Thread(target=editor); h.start(); pide({"id": 2, "method": "tools/call", "params": {"name": "editor_state", "arguments": {}}}, **{"Mcp-Session-Id": s}); h.join()
    assert visto["agent"] == "Claude bCode/b"; pide(None, "DELETE", **{"Mcp-Session-Id": s}); assert s not in server.SESIONES_MCP; srv.shutdown()
