"""Prueba real del editor completo: navegador + servidor + voces + FFmpeg.

    PYTHONPATH=. python tests/videoscope_e2e.py [carpeta_de_capturas]

Crea material sintético con un código binario por fotograma, monta tres cortes, exporta por la interfaz y mide el archivo.
"""
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

os.environ.setdefault("BYSP_PRIVATE", tempfile.mkdtemp(prefix="vs_privado_"))
os.environ["BYSP_OUTPUT"] = tempfile.mkdtemp(prefix="vs_salida_")
from studio import server  # noqa: E402

FPS = 24


class IA(BaseHTTPRequestHandler):
    """Modelo de mentira: comprueba el protocolo, no la calidad de una IA."""
    def log_message(self, *a): pass
    def _r(self, d, c=200):
        b = json.dumps(d).encode(); self.send_response(c); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def _ok(self): return self.headers.get("Authorization") == "Bearer secreto" or self._r({"error": {"message": "Token incorrecto"}}, 401)
    def do_GET(self): self._ok() and self._r({"data": [{"id": "prueba"}]})
    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        assert d["messages"][0]["role"] == "system" and "MONTAJE ACTUAL" in d["messages"][-1]["content"]
        self._r({"choices": [{"message": {"content": "Claro:\n```json\n" + json.dumps({"reply": "Hecho", "actions": [{"action": "update_shot", "args": {"shot": "1", "duration": 1.5}}, {"action": "add_shot", "args": {"name": "LEO", "line": "¿Quién anda ahí?"}}, {"action": "borrar_disco", "args": {}}]}) + "\n```"}}]})


def ff(*a, **k):
    return subprocess.run(["ffmpeg", "-v", "error", "-y", *map(str, a)], check=True, capture_output=True, **k).stdout


def material(d):
    Image.new("RGB", (1280, 720), (200, 30, 30)).save(d / "rojo.png")
    Image.new("RGB", (720, 1280), (30, 60, 200)).save(d / "azul_vertical.png")
    n = 96                                            # clip: 8 barras = número de fotograma en binario
    f = np.zeros((n, 360, 640, 3), np.uint8)
    for i in range(n):
        for b in range(8):
            if i >> b & 1:
                f[i, :, b * 80:b * 80 + 80] = 255
    ff("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "640x360", "-r", FPS, "-i", "pipe:0", "-c:v", "libvpx", "-b:v", "6M", "-g", 12, d / "clip.webm", input=f.tobytes())
    t = np.arange(48000) / 48000                       # 1 s: 0,5 s de silencio y 0,5 s de tono
    with wave.open(str(d / "tono.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
        w.writeframes((np.where(t >= .5, .6 * np.sin(2 * np.pi * 1000 * t), 0) * 32767).astype("<i2").tobytes())


def cuadros(f, w=1280, h=720):
    return np.frombuffer(ff("-i", f, "-f", "rawvideo", "-pix_fmt", "rgb24", "pipe:1"), np.uint8).reshape(-1, h, w, 3)


def main(capturas=None):
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = Path(tempfile.mkdtemp(prefix="vs_e2e_")); material(d); errores = []
    base = f"http://127.0.0.1:{srv.server_port}/videoscope/"
    foto = lambda p, n: p.screenshot(path=str(Path(capturas) / f"{n}.png")) if capturas else None
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv("VS_BROWSER"), args=["--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"])
        p = b.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True); p.set_default_timeout(20000)
        p.on("pageerror", lambda e: errores.append(str(e))); p.on("dialog", lambda x: x.accept())
        p.on("console", lambda m: errores.append(m.text) if m.type == "error" and "400 (Bad" not in m.text else None)
        estado = lambda t, ms=60000: p.wait_for_function("t=>document.getElementById('status').textContent.includes(t)", arg=t, timeout=ms)
        valor = lambda i, v: (p.fill(i, str(v)), p.dispatch_event(i, "change"))
        p.goto(base + "#token=" + server.TOKEN); estado("voces disponibles"); assert "token" not in p.url
        assert p.locator("#speaker option:disabled").count() == 2            # edge y voz_a

        # montaje: rojo 3 s | clip 4 s con entrada en 0,5 s | azul 3 s = 10 s
        p.set_input_files("#media", [str(d / "rojo.png"), str(d / "clip.webm"), str(d / "azul_vertical.png")]); estado("3 planos")
        plano = lambda i: p.locator("#strip .clip").nth(i).click()
        plano(0); valor("#duration", 3); p.set_input_files("#voice", str(d / "tono.wav")); estado("Voz añadida")
        plano(1); valor("#trim", 0.5); valor("#duration", 3.5); plano(2); valor("#duration", 3.5)
        assert p.evaluate("length()") == 10; foto(p, "montaje")
        p.click("#remove"); assert p.evaluate("shots.length") == 2; p.click("#undo"); assert p.evaluate("shots.length") == 3 and p.evaluate("length()") == 10

        p.click("[data-tabgo=deliver]"); p.select_option("#res", "720"); p.uncheck("#loud"); p.uncheck("#subs"); t0 = time.time()
        with p.expect_download(timeout=240000) as dl: p.click("#export")
        f = d / "salida.mp4"; dl.value.save_as(f); print(f"exportación 720p: 240 fotogramas en {time.time() - t0:.1f} s"); estado("verificado")
        v = cuadros(f); assert len(v) == 240, len(v)
        assert v[71, 360, 640, 0] > 150 and v[72, 360, 640, 0] - int(v[72, 360, 640, 2]) < 60          # corte exacto en 3,000 s
        lee = lambda x: sum(1 << k for k in range(8) if x[360, k * 160 + 80].mean() > 127)
        assert [lee(v[72 + i]) for i in range(84)] == [12 + i for i in range(84)]                          # cada cuadro del clip, sin saltos
        assert v[155, 360, 640, 2] < 100 or lee(v[155]) == 95; assert v[156, 360, 640, 2] > 150            # corte en 6,5 s
        a = np.frombuffer(ff("-i", f, "-ac", 1, "-ar", 48000, "-f", "f32le", "pipe:1"), np.float32); ini = np.argmax(np.abs(a) > .1) / 48000
        assert abs(ini - .5) <= 1 / FPS, ini; assert np.abs(a[int(1.1 * 48000):]).max() < .01; print(f"desfase de audio: {(ini - .5) * 1000:+.1f} ms")

        # vertical, un plano, con voz neuronal, color y marca
        p.click("[data-go=edit]"); plano(2); valor("#name", "LEO"); valor("#line", "¿De dónde sacaste esa llave?"); p.click("#localVoice summary"); p.select_option("#speaker", "narrador_es_piper")
        p.select_option("#emotion", "tensa"); p.click("#synthesize"); estado("tiempos de fonema"); assert p.evaluate("shots[2].visemes.length") > 10
        p.click("[data-tabgo=color]"); p.evaluate("()=>{const g=document.getElementById('g-saturation');g.dispatchEvent(new Event('pointerdown'));g.value=0;g.dispatchEvent(new Event('input'))}"); foto(p, "color")
        p.click("[data-tabgo=deliver]"); p.select_option("#aspect", "v"); p.select_option("#scope", "one"); p.select_option("#format", "webm"); p.select_option("#res", "1080"); p.check("#subs"); foto(p, "exportar")
        with p.expect_download(timeout=240000) as dl: p.click("#export")
        g = d / "v.webm"; dl.value.save_as(g); v = cuadros(g, 1080, 1920); assert len(v) == 84
        c = v[40, 300, 540].astype(int); assert abs(c[0] - c[2]) < 8, c                                    # color aplicado
        assert (v[20, 1600:1800] > 230).any() and not (v[20, 60:140] > 200).any()                           # subtítulo sí, marca no

        # cancelar limpia; guardar y abrir conserva
        p.select_option("#scope", "all"); p.click("#export"); p.wait_for_function("()=>!document.getElementById('cancel').hidden && document.getElementById('status').textContent.startsWith('Fotograma')"); p.click("#cancel"); estado("cancelada"); time.sleep(1)
        assert not list((server.OUTPUT / "_export").glob("tmp_*"))
        with p.expect_download() as dl: p.click("#save")
        j = d / "p.json"; dl.value.save_as(j); antes = p.evaluate("JSON.stringify(shots.map(s=>({...s,m:0,tilt:0})))"); assert json.loads(j.read_text())["version"] == 2
        p.check("#watermark"); p.click("#new"); assert p.evaluate("shots.length") == 0; p.set_input_files("#project", str(j)); estado("Proyecto abierto")
        assert p.evaluate("JSON.stringify(shots.map(s=>({...s,m:0,tilt:0})))") == antes and not p.is_checked("#watermark")
        o = json.loads(j.read_text()); v1 = {"version": 1, "media": o["media"], "shots": [{k: x[k] for k in ("m", "name", "line", "duration", "camera", "gesture", "strength", "size", "mouth", "hand", "offset", "voice", "events")} for x in o["shots"]]}
        (d / "v1.json").write_text(json.dumps(v1)); p.set_input_files("#project", str(d / "v1.json")); p.wait_for_function("()=>document.getElementById('projectName').value==='v1'"); assert p.evaluate("shots.length") == 3

        # ZIP de La llave V8 (estructura sintética): importación, voz desfasada y fonemas
        z = io.BytesIO(); lam = io.BytesIO(); Image.new("RGB", (400, 240), "gray").save(lam, "PNG"); cara = [0, 0, 60, 80, 0, 0, 0, 0, 0, 0, 200, 160, 240, 162]
        with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as q:
            for i in range(9): q.writestr(f"scene8/{i}.png", lam.getvalue())
            q.writestr("scene8/montaje.json", json.dumps([{"shot": 1, "who": "I", "start": 0, "end": 2, "voice": .25, "events": [["a", .5, .7]]}, {"shot": 5, "who": "L", "start": 2, "end": 3.5, "voice": 2.1, "events": []}]))
            q.writestr("scene8/cast.json", json.dumps({"1": {"0": cara}})); q.writestr("scene8/guion.txt", "1 I Hola, Leo.\n5 L Hola.\n")
            for i in range(2): q.write(d / "tono.wav", f"scene8/voices/{i}.wav")
        (d / "v8.zip").write_bytes(z.getvalue()); p.set_input_files("#project", str(d / "v8.zip")); estado("2 planos.")
        assert p.evaluate("[shots[0].offset,shots[0].events.length,shots[0].name,length(),shots[0].line]") == [.25, 1, "Inés", 3.5, "Hola, Leo."]

        # guion → storyboard → voces por personaje
        p.click("#new"); p.click("[data-go=script]"); p.fill("#script", "INT. COCINA - NOCHE\n\nInés deja una llave sobre la mesa.\n\nLEO: ¿De dónde la sacaste?\n\nINÉS: Estaba en su abrigo. [pausa 0.5] Con tu nombre."); foto(p, "guion"); p.click("#breakdown"); estado("3 planos creados")
        p.click("[data-go=script]"); s = p.locator("#castVoices select"); assert s.count() == 2; s.nth(0).select_option("narrador_es_piper"); s.nth(1).select_option("ia_femenina_piper")
        p.click("[data-go=edit]"); p.click("#localVoice summary") if not p.evaluate("document.getElementById('localVoice').open") else None; plano(1); p.click("#synthesizeAll"); estado("2 diálogos generados")
        assert p.evaluate("shots.filter(s=>s.visemes.length).length") == 2; p.set_input_files("#music", str(d / "tono.wav")); estado("Pista añadida"); p.click("#addTitle"); foto(p, "storyboard"); assert p.evaluate("items.length") == 2
        with p.expect_download() as dl: p.click("[data-tabgo=deliver]"), p.click("#srt")
        dl.value.save_as(d / "s.srt"); srt = (d / "s.srt").read_text(); assert "-->" in srt and "pausa" not in srt

        # actores privados
        p.click("[data-go=cast]"); p.fill("#actorForm [name=name]", "Inés"); p.select_option("#actorForm [name=kind]", "real"); p.click("#actorForm .main"); estado("exige autorización")
        p.select_option("#actorForm [name=kind]", "synthetic"); p.click("#actorForm .main"); estado("Actor guardado"); p.set_input_files("#actors input[type=file]", str(d / "rojo.png")); estado("Referencia guardada"); p.click("text=Usar aquí"); estado("añadido al proyecto"); foto(p, "actores")
        for n in ("generate", "science"): p.click(f"[data-go={n}]"); p.wait_for_timeout(900); foto(p, n)
        assert p.locator("#models tr").count() > 3 and p.locator("#bioscenes .card").count() > 0

        # IA: asistente local (servidor de prueba con el protocolo de OpenAI) y cliente MCP sobre el editor abierto
        falso = ThreadingHTTPServer(("127.0.0.1", 0), IA); threading.Thread(target=falso.serve_forever, daemon=True).start()
        p.click("[data-go=ai]"); p.select_option("#aiPreset", ""); p.fill("#aiUrl", f"http://127.0.0.1:{falso.server_port}/v1"); p.fill("#aiToken", "malo"); p.click("#aiConnect"); estado("La IA respondió 401")
        p.fill("#aiToken", "secreto"); p.click("#aiConnect"); estado("IA conectada"); antes = p.evaluate("[shots.length,past.length]")
        p.fill("#aiText", "Acorta el plano 1 y añade otro"); p.click("#aiAsk"); estado("Revisa los cambios"); assert p.evaluate("[shots.length,past.length]") == antes; foto(p, "ia")
        p.click("text=Aplicar cambios"); estado("2 cambios aplicados"); assert p.evaluate("[shots.length,shots[0].duration,shots.at(-1).line]") == [antes[0] + 1, 1.5, "¿Quién anda ahí?"]
        p.click("#undo"); assert p.evaluate("shots.length") == antes[0] and p.evaluate("shots[0].duration") != 1.5       # un solo deshacer
        def rpc(m, sid=None, **x):
            q = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}/mcp", json.dumps({"jsonrpc": "2.0", "id": 1, "method": m, "params": x}).encode(), {"X-Token": server.TOKEN, **({"Mcp-Session-Id": sid} if sid else {})})
            with abre(q, timeout=200) as z: return json.loads(z.read())["result"], z.headers.get("Mcp-Session-Id")
        abre = urllib.request.build_opener(urllib.request.ProxyHandler({})).open; sesion = rpc("initialize", clientInfo={"name": "Agente de prueba"})[1]; llama = lambda n, a: rpc("tools/call", sesion, name="editor_" + n, arguments=a)[0]
        def pide(n, pulsar=None, **a):
            caja = {}; h = threading.Thread(target=lambda: caja.update(llama(n, a))); h.start()
            if pulsar: p.locator("#feed .step").first.get_by_role("button", name=pulsar).click()
            while h.is_alive(): p.wait_for_timeout(50)
            return caja
        (server.OUTPUT / "api/demo").mkdir(parents=True); shutil.copy(f, server.OUTPUT / "api/demo/video.mp4"); (server.OUTPUT / "jobs").mkdir(exist_ok=True)
        (server.OUTPUT / "jobs/abc.json").write_text(json.dumps({"id": "abc", "kind": "render", "status": "done", "progress": ["listo"], "created": time.time(), "outdir": str(server.OUTPUT / "api/demo"), "result": {}}))
        p.locator("#jobs .step", has_text="demo").wait_for(); assert p.locator("#jobs button").count() == 1
        assert "permiso" in pide("state")["content"][0]["text"]
        p.check("#aiAllow"); p.wait_for_timeout(500); assert len(pide("state")["structuredContent"]["shots"]) == antes[0]
        assert pide("script", text="INT. PATIO - DÍA\n\nLa puerta se abre.\n\nLEO: Entra.")["structuredContent"] == {"added": 2, "first": antes[0] + 1}
        n = antes[0] + 2; assert not pide("update_shot", shot=n, line="Entra ya.", camera="in")["isError"] and not pide("grade", shot=n, exposure=.5)["isError"] and not pide("add_title", text="La llave", start=0)["isError"]
        assert pide("voice", shot=n, voice="narrador_es_piper")["structuredContent"]["seconds"] > .3 and not pide("move_shot", shot=n, to=1)["isError"]
        assert p.evaluate("[shots[0].line,shots[0].camera,shots[0].grade.exposure,!!shots[0].voice]") == ["Entra ya.", "in", .5, True]
        assert pide("remove_shot", shot=1)["structuredContent"]["shots"] == n - 1 and pide("undo")["structuredContent"]["shots"] == n
        for r in (pide("remove_shot", shot=999), pide("update_shot", shot=1, camera="girar"), pide("update_shot", shot=1)): assert r["isError"], r
        assert p.evaluate("shots.length") == n

        # agentes en directo: autor, imagen, permiso cambio a cambio, pausa y exportación
        paso = p.locator("#feed .step"); assert paso.count() > 10 and paso.first.locator("header b").inner_text() == "Agente de prueba" and p.locator("#feed img").count() > 5
        assert not pide("grade", shot=2, contrast=1.2)["isError"] and p.locator("#presence").is_visible(); foto(p, "agentes"); paso.first.get_by_role("button", name="Deshacer").click(); assert p.evaluate("shots[1].grade.contrast") == 1
        p.select_option("#aiMode", "ask"); assert "rechazado" in pide("remove_shot", "Rechazar", shot=1)["content"][0]["text"] and p.evaluate("shots.length") == n
        assert not pide("add_title", "Permitir", text="Con permiso", start=1)["isError"] and p.evaluate("items.at(-1).text") == "Con permiso"; p.select_option("#aiMode", "auto")
        p.click("#aiPause"); caja = {}; h = threading.Thread(target=lambda: caja.update(llama("show", {"shot": 2}))); h.start(); p.wait_for_timeout(900); assert h.is_alive() and p.evaluate("selected") != 1
        p.click("#aiPause"); p.wait_for_function("()=>selected===1"); h.join(5); assert not caja["isError"]
        assert pide("export", format="avi")["isError"]; p.evaluate("()=>{shots.length=2;for(const s of shots){s.duration=1;s.voice=''}items.length=0;refresh(0)}")
        with p.expect_download(timeout=120000): assert pide("export", format="mp4", resolution=720, fps=24, aspect="h")["structuredContent"]["started"]
        estado("verificado"); assert pide("state")["structuredContent"]["export"]["frames"] == 48; p.uncheck("#aiAllow"); p.wait_for_timeout(400); assert pide("state")["isError"]; falso.shutdown()

        # móvil: sin desbordamiento en ningún módulo
        p.set_viewport_size({"width": 390, "height": 844})
        for n in ("script", "cast", "edit", "generate", "color", "science", "deliver", "ai"):
            p.click(f"[data-go={n}]"); assert p.evaluate("document.documentElement.scrollWidth") <= 390, n
        p.click("[data-go=edit]"); foto(p, "movil"); b.close()
    srv.shutdown(); assert not errores, errores; print("OK")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
