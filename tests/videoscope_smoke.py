"""Run from repository root with python -m tests.videoscope_smoke or PYTHONPATH=. python tests/videoscope_smoke.py."""
import os
import threading
from pathlib import Path
from playwright.sync_api import sync_playwright
from studio import server

def main():
    srv = server.ThreadingHTTPServer(("127.0.0.1", 0), server.H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        with sync_playwright() as p:
            b=p.chromium.launch(executable_path=os.getenv("VS_BROWSER"),args=["--enable-unsafe-swiftshader"])
            page=b.new_page(viewport={"width":390,"height":850})
            errors=[]
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{srv.server_port}/videoscope/")
            assert page.title()=="VideoScope Studio"
            assert page.evaluate("document.querySelector('header img').naturalWidth>0 && document.documentElement.scrollWidth<=390")
            assert not page.is_checked("#watermark")
            page.set_input_files("#media",str(Path("docs/studio.png").resolve()))
            page.locator("#strip button").first.wait_for()
            page.click("#localVoice summary")
            page.fill("#engineToken","invalid")
            page.click("#loadVoices")
            page.get_by_text("Token incorrecto.",exact=True).wait_for(timeout=5000)
            page.fill("#engineToken",server.TOKEN)
            page.click("#loadVoices")
            page.wait_for_function("()=>document.getElementById('status').textContent.includes('voces disponibles')",timeout=15000)
            assert page.locator("#speaker option[value=narrador_es_piper]").count()==1  # voz que solo existe en el motor
            assert page.input_value("#speaker")
            assert not errors,errors
            print("OK",page.locator("#speaker option").count(),"voices")
            b.close()
    finally:
        srv.shutdown()
        srv.server_close()

if __name__=="__main__":
    main()
