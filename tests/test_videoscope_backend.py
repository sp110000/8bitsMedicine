"""Exportador, actores, modelos y rutas de VideoScope Studio (sin navegador ni modelos)."""
import base64
import io
import json
import threading
import time
import urllib.error
import urllib.request
import wave

import numpy as np
import pytest
from PIL import Image

from studio import actores, exportacion as X, perfiles, server
from studio.generation import registro


def wav(a, sr=24000):
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((a * 32767).astype("<i2").tobytes())
    return "data:audio/wav;base64," + base64.b64encode(b.getvalue()).decode()


@pytest.fixture(autouse=True)
def carpetas(tmp_path, monkeypatch):
    monkeypatch.setattr(X, "OUTPUT", tmp_path / "out"); monkeypatch.setattr(server, "OUTPUT", tmp_path / "out"); monkeypatch.setenv("BYSP_PRIVATE", str(tmp_path / "priv"))
    yield
    for s in list(X.SESIONES.values()):
        s.cancelar()


BASE = {"width": 1280, "height": 720, "fps": 24, "frames": 6}
CUADRO = bytes(1280 * 720 * 4)


@pytest.mark.parametrize("fps", [24, 25, 30, 60])
@pytest.mark.parametrize("fmt", ["mp4", "webm", "png"])
def test_cuenta_exacta(fps, fmt):
    e = X.abrir({**BASE, "fps": fps, "format": fmt, "audio": [{"data": wav(np.full(24000, .3)), "start": 0}]})
    for n in range(6):
        e.cuadro(n, io.BytesIO(CUADRO).read, len(CUADRO))
    r = e.terminar(); assert r["report"]["frames"] == 6 and r["report"]["audio"] and r["file"].exists() and not list((X.OUTPUT / "_export").glob("tmp_*"))


def test_orden_tamano_y_fin_prematuro():
    e = X.abrir(BASE)
    with pytest.raises(ValueError): e.cuadro(1, io.BytesIO(CUADRO).read, len(CUADRO))
    with pytest.raises(ValueError): e.cuadro(0, io.BytesIO(b"x").read, 1)
    with pytest.raises(ValueError): e.cuadro(0, io.BytesIO(CUADRO[:99]).read, len(CUADRO))
    assert e.n == 0; e.cuadro(0, io.BytesIO(CUADRO).read, len(CUADRO))
    with pytest.raises(ValueError): e.terminar()
    with pytest.raises(ValueError): X.abrir(BASE)
    e.cancelar(); assert not X.SESIONES and not e.tmp.exists() and e.proc.poll() is not None


@pytest.mark.parametrize("mal", [{"width": 99}, {"fps": 23}, {"frames": 0}, {"frames": True}, {"format": "exe"}, {"audio": [{"data": "file:///etc/passwd"}]},
                                 {"audio": [{"data": "data:audio/wav;base64,AAAA"}]}, {"audio": [{"data": wav(np.zeros(9)), "gain": float("nan")}]}])
def test_rechaza_y_limpia(mal):
    with pytest.raises(ValueError): X.abrir({**BASE, **mal})
    assert not X.SESIONES and not list((X.OUTPUT / "_export").glob("tmp_*"))


def test_mezcla_sincronia_y_ambiente(tmp_path):
    m = X.mezclar([{"data": wav(np.full(24000, .5)), "start": 1}, {"data": wav(np.full(72000, .2)), "start": 0, "duck": True}], 3 * X.SR, tmp_path)
    solo, bajo = m[int(.2 * X.SR), 0], m[int(1.5 * X.SR), 0] - .5
    assert abs(solo - .2) < .01 and abs(bajo - .2 * 10 ** (-9 / 20)) < .01
    assert abs(np.argmax(m[:, 0] > .4) / X.SR - 1) < .01


def _img(exif=False):
    b = io.BytesIO(); im = Image.new("RGB", (64, 64), "red"); e = Image.Exif(); e[0x010F] = "MARCA-SECRETA"; im.save(b, "JPEG", exif=e); return "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()


def test_actores_privados(tmp_path, monkeypatch):
    a = actores.guardar({"name": "Inés", "hair": "castaño"}); a = actores.referencia(a["id"], _img())
    assert b"MARCA-SECRETA" not in actores.imagen(a["id"], a["references"][0])
    assert actores.usar(a["id"], "P1")["history"][0]["project"] == "P1" and len(actores.usar(a["id"], "P1")["history"]) == 1
    with pytest.raises(ValueError): actores.guardar({"name": "R", "kind": "real"})
    r = actores.guardar({"name": "R", "kind": "real", "consent": True, "allowed_projects": ["Mío"]}); actores.usar(r["id"], "Mío")
    with pytest.raises(ValueError): actores.usar(r["id"], "Ajeno")
    for mal in ("../x", "act_zzz", "act_000000000000"):
        with pytest.raises(ValueError): actores.borrar(mal)
    actores.borrar(a["id"]); assert len(actores.listar()) == 1
    (tmp_path / "repo" / ".git").mkdir(parents=True); monkeypatch.setenv("BYSP_PRIVATE", str(tmp_path / "repo" / "p"))
    with pytest.raises(ValueError, match="repositorio Git"): actores.listar()


def test_modelos_y_perfil():
    for t in ("t2v", "i2v", "labios", "pose"):
        r = registro.elegir(t, 0, 16); assert r and all(m["comercial"] != "no" for m in r)
    assert "minimax-h3" not in [m["id"] for m in registro.elegir("t2v", 99, 99)] and registro.elegir("voz", 0, 16)[0]["cabe"]
    with pytest.raises(ValueError): registro.elegir("nada")
    h = perfiles.detectar(); assert h["profile"] in perfiles.PERFILES and h["ram_gb"] > 0


def test_http(monkeypatch):
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    def pedir(ruta, d=None, tok=server.TOKEN, crudo=None):
        q = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{ruta}", crudo or (json.dumps(d).encode() if d is not None else None), {"X-Token": tok})
        try:
            with urllib.request.urlopen(q, timeout=30) as r: return r.status, r.read()
        except urllib.error.HTTPError as e: return e.code, e.read()
    try:
        for r, d in (("/api/vs/status", None), ("/api/vs/actors", None), ("/api/vs/export/start", BASE), ("/api/vs/perform", {"text": "a"})):
            assert pedir(r, d, tok="malo")[0] == 401
        assert pedir("/api/vs/status")[0] == 200 and pedir("/api/vs/nada")[0] == 404 and pedir("/api/vs/perform", {})[0] == 400
        for f in ("", "estudio.js", "estudio.css", "studio.png"): assert pedir("/videoscope/" + f, tok="")[0] == 200
        assert pedir("/videoscope/VISION.md", tok="")[0] == 404 and pedir("/videoscope/../README.md", tok="")[0] == 404
        i = json.loads(pedir("/api/vs/export/start", {**BASE, "frames": 1})[1])["id"]
        assert pedir(f"/api/vs/export/{i}/frame/5", crudo=CUADRO)[0] == 400
        assert pedir(f"/api/vs/export/{i}/frame/0", crudo=CUADRO)[0] == 200
        r = json.loads(pedir(f"/api/vs/export/{i}/finish", {})[1]); assert pedir(r["url"])[0] == 200 and pedir(r["url"], tok="x")[0] == 401
    finally:
        srv.shutdown(); srv.server_close()


def test_rechazo_no_corta_a_quien_aun_envia():
    """El 401 debe llegar aunque el cliente siga enviando el cuerpo cuando el servidor ya ha respondido."""
    import socket, time
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with socket.create_connection(srv.server_address, timeout=10) as c:
            c.sendall(b"POST /api/vs/perform HTTP/1.1\r\nHost: x\r\nX-Token: malo\r\nContent-Length: 200\r\n\r\n")
            time.sleep(.2); c.sendall(b"x" * 100); time.sleep(.1); c.sendall(b"x" * 100)
            assert b" 401 " in c.recv(200)
    finally: srv.shutdown(); srv.server_close()
