"""Prueba real de la web publicada, sin motor: solo archivos estáticos con su política de seguridad.

    PYTHONPATH=. python tests/videoscope_web_e2e.py [carpeta_de_capturas] [--sin-voz]

Mide con FFmpeg lo que exporta el navegador. La voz descarga 92 MB de Hugging Face la primera vez.
"""
import functools
import http.server
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright

from tests.videoscope_e2e import FPS, cuadros, ff, material


class Estatico(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass


def main(capturas=None, voz=True):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Estatico, directory="docs")); threading.Thread(target=srv.serve_forever, daemon=True).start()
    d = Path(tempfile.mkdtemp(prefix="vs_web_")); material(d); errores = []
    ff("-f", "lavfi", "-i", "color=0x20a040:s=640x360:r=24:d=2", "-f", "lavfi", "-i", "sine=440:r=48000:d=2", "-c:v", "libvpx", "-c:a", "libopus", "-b:a", "96k", d / "sonido.webm")
    ff("-f", "lavfi", "-i", "sine=220:r=48000:d=8", d / "musica.wav"); Image.new("RGB", (200, 200), (255, 0, 255)).save(d / "logo.png")
    foto = lambda n: p.screenshot(path=str(Path(capturas) / f"web_{n}.png")) if capturas else None
    proxy = os.getenv("HTTPS_PROXY")
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=os.getenv("VS_BROWSER"), args=["--enable-unsafe-swiftshader", "--autoplay-policy=no-user-gesture-required"], proxy={"server": proxy, "bypass": "127.0.0.1"} if proxy else None)
        p = b.new_page(viewport={"width": 1440, "height": 900}, accept_downloads=True); p.set_default_timeout(20000)
        p.on("pageerror", lambda e: errores.append(str(e))); p.on("console", lambda m: errores.append(m.text) if m.type == "error" else None); p.on("dialog", lambda x: x.accept())
        estado = lambda t, ms=60000: p.wait_for_function("t=>document.getElementById('status').textContent.includes(t)", arg=t, timeout=ms)
        valor = lambda i, v: (p.fill(i, str(v)), p.dispatch_event(i, "change"))
        def exporta(nombre):
            t0 = time.time()
            with p.expect_download(timeout=240000) as dl: p.click("#export")
            f = d / nombre; dl.value.save_as(f); estado("verificado"); print(nombre, f"{time.time() - t0:.1f} s", p.inner_text("#status")); return f
        base = f"http://127.0.0.1:{srv.server_port}/index.html"; p.goto(base); p.wait_for_function("()=>voices.length>8")

        # rojo 3 s con voz | clip 3,5 s desde 0,5 s | clip con sonido 1 s a doble velocidad
        p.set_input_files("#media", [str(d / "rojo.png"), str(d / "clip.webm"), str(d / "sonido.webm")]); estado("3 planos")
        plano = lambda i: p.locator("#strip .clip").nth(i).click()
        plano(0); valor("#duration", 3); p.set_input_files("#voice", str(d / "tono.wav")); estado("Voz añadida"); plano(1); valor("#trim", .5); valor("#duration", 3.5)
        plano(2); p.locator("#volumeBox").wait_for(); valor("#rate", 2); valor("#duration", 1); assert p.evaluate("length()") == 7.5
        plano(0); p.set_input_files("#overlay", str(d / "logo.png")); estado("Superpuesto añadido"); valor("#itemStart", 0); valor("#itemDuration", 1)
        caja = p.locator("#screen").bounding_box(); p.mouse.move(caja["x"] + caja["width"] / 2, caja["y"] + caja["height"] / 2); p.mouse.down(); p.mouse.move(caja["x"] + caja["width"] * .25, caja["y"] + caja["height"] * .3, steps=4); p.mouse.up()
        x = p.evaluate("[items[0].x,items[0].y]"); assert abs(x[0] - .25) < .02 and abs(x[1] - .3) < .02, x; foto("montaje")

        p.click("[data-tabgo=deliver]"); p.select_option("#res", "720"); p.uncheck("#loud"); p.uncheck("#subs"); f = exporta("web.mp4")
        i = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate", "-of", "csv=p=0", f], capture_output=True, text=True).stdout; assert "h264,1280,720,24/1" in i, i
        v = cuadros(f); assert len(v) == 180, len(v); lee = lambda x: sum(1 << k for k in range(8) if x[360, k * 160 + 80].mean() > 127)
        print([lee(v[72 + i]) for i in range(84)]) if '--ver' in sys.argv else None
        assert [lee(v[72 + i]) for i in range(84)] == [12 + i for i in range(84)]                       # cada cuadro del clip, sin saltos ni repetidos
        assert v[71, 600, 900, 0] > 150 and v[156, 360, 640, 1] > 120                                   # cortes en 3,000 s y 6,500 s
        assert v[10, 216, 320, 2] > 200 and v[23, 216, 320, 2] > 200 and v[24, 216, 320, 2] < 90         # el superpuesto dura 24 fotogramas exactos
        a = np.frombuffer(ff("-i", f, "-ac", 1, "-ar", 48000, "-f", "f32le", "pipe:1"), np.float32); ini = np.argmax(np.abs(a) > .1) / 48000
        assert abs(ini - .5) <= 1 / FPS, ini; print(f"desfase de audio: {(ini - .5) * 1000:+.1f} ms"); assert np.abs(a[int(1.1 * 48000):int(6.4 * 48000)]).max() < .01
        z = a[int(6.6 * 48000):int(7.4 * 48000)]; hz = np.fft.rfftfreq(len(z), 1 / 48000)[np.abs(np.fft.rfft(z)).argmax()]; assert abs(hz - 880) < 5, hz     # el sonido del clip va a doble velocidad

        # música bajo el diálogo, −16 LUFS, WebM vertical 1080
        p.click("[data-go=edit]"); p.evaluate("select(0,0)"); p.set_input_files("#music", str(d / "musica.wav")); estado("Pista añadida"); valor("#itemGain", 0); p.click("[data-tabgo=deliver]"); p.check("#loud"); p.select_option("#format", "webm"); p.select_option("#aspect", "v"); p.select_option("#res", "1080"); foto("exportar"); g = exporta("web.webm")
        i = subprocess.run(["ffmpeg", "-hide_banner", "-i", g, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr; lufs = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", i)[-1]); print("sonoridad", lufs); assert "1080x1920" in i and abs(lufs + 16) < 1
        a = np.frombuffer(ff("-i", g, "-ac", 1, "-ar", 48000, "-f", "f32le", "pipe:1"), np.float32); n220 = lambda t: np.abs(np.dot(a[round(t * 48000):][:9600], np.exp(-2j * np.pi * 220 * np.arange(9600) / 48000))); baja = 20 * np.log10(n220(.7) / n220(4)); print(f"la música baja {baja:.1f} dB"); assert -10 < baja < -8

        # cancelar deja el editor utilizable
        p.click("#export"); p.wait_for_function("()=>document.getElementById('status').textContent.startsWith('Fotograma')"); p.click("#cancel"); estado("cancelada"); assert p.is_enabled("#export") and p.evaluate("mode") == ""

        if voz:
            p.click("[data-go=edit]"); plano(1); valor("#line", "¿De dónde sacaste esa llave?"); p.click("#localVoice summary"); p.select_option("#speaker", "f_natural"); p.select_option("#emotion", "tensa"); t0 = time.time(); p.click("#synthesize"); estado("tiempos de fonema", 240000)
            r = p.evaluate("[shots[1].visemes.length,shots[1].voiceDuration]"); print("voz en el navegador", r, f"{time.time() - t0:.1f} s"); assert r[0] > 10 and 1 < r[1] < 4; foto("voz")

        # el proyecto sigue ahí al volver, y «Nuevo» no lo borra
        antes = p.evaluate("[shots.map(s=>({...s,m:0})),items.map(x=>({...x,m:0,id:0}))]"); p.wait_for_function("()=>document.getElementById('saved').textContent.startsWith('Guardado')"); p.goto(base); estado("Recuperado")
        ahora = p.evaluate("[shots.map(s=>({...s,m:0})),items.map(x=>({...x,m:0,id:0}))]"); assert ahora == antes, [(k, str(a.get(k))[:80], str(b.get(k))[:80]) for x, y in zip(antes, ahora) for a, b in zip(x, y) for k in {*a, *b} if a.get(k) != b.get(k)]
        p.click("#new"); assert p.evaluate("shots.length") == 0; p.click("#recentBox summary"); p.locator("#recent button").first.click(); estado("Proyecto abierto"); assert p.evaluate("shots.length") == 3

        # buscador, atajos e interfaz clara
        p.locator("#title").click(); p.keyboard.press("Control+k"); p.fill("#paletteText", "anadir titulo"); p.keyboard.press("Enter"); assert p.evaluate("items.at(-1).track") == "title"; p.locator("#itemText").blur()
        p.keyboard.press("Home"); assert p.evaluate("time") == 0; p.keyboard.press("ArrowRight"); assert abs(p.evaluate("time") - 1 / 24) < 1e-6
        p.keyboard.press(" "); p.wait_for_function("()=>mode==='play'&&time>.3"); p.keyboard.press(" "); p.wait_for_function("()=>mode===''"); p.click("#theme"); p.wait_for_timeout(400); foto("claro")
        p.set_viewport_size({"width": 390, "height": 844}); p.click("[data-go=edit]"); assert p.evaluate("document.documentElement.scrollWidth") <= 390; foto("movil"); b.close()
    srv.shutdown(); assert not errores, errores; print("OK")


if __name__ == "__main__":
    main(next((x for x in sys.argv[1:] if not x.startswith("-")), None), "--sin-voz" not in sys.argv)
