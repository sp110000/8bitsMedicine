"""Exporta un .videoscope.json sin intervención: mismo editor y mismo dibujo, en Chromium sin ventana.

    PYTHONPATH=. python tools/exportar_proyecto.py proyecto.json salida.mp4 [--res 1080] [--fps 24]
Los clips del proyecto deben ser WebM o imágenes si el Chromium instalado no incluye H.264.
"""
import argparse, os, threading
from playwright.sync_api import sync_playwright
from studio import server

a = argparse.ArgumentParser(); a.add_argument("proyecto"); a.add_argument("salida"); a.add_argument("--res", default="720"); a.add_argument("--fps", default="24"); z = a.parse_args()
fmt = {"mp4": "mp4", "webm": "webm", "zip": "png"}[z.salida.rsplit(".", 1)[-1]]
srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H); threading.Thread(target=srv.serve_forever, daemon=True).start()
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path=os.getenv("VS_BROWSER"), args=["--enable-unsafe-swiftshader"]); p = b.new_page(accept_downloads=True)
    p.goto(f"http://127.0.0.1:{srv.server_port}/videoscope/#token={server.TOKEN}"); listo = lambda t: p.wait_for_function("t=>document.getElementById('status').textContent.includes(t)", arg=t, timeout=120000)
    listo("voces disponibles"); p.set_input_files("#project", z.proyecto); listo("Proyecto abierto"); p.click("[data-tabgo=deliver]")
    p.select_option("#res", z.res); p.select_option("#fps", z.fps); p.select_option("#format", fmt)
    with p.expect_download(timeout=7200000) as d: p.click("#export")
    d.value.save_as(z.salida); listo("verificado"); print(p.inner_text("#status")); b.close()
