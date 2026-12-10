"""Servidor HTTP mínimo (sólo biblioteca estándar) para la PWA del estudio.

GET  /                      interfaz
GET  /api/voices            voces disponibles
POST /api/say               {text, voice, speed} → {wav, mp3, marks}
POST /api/produce           {project, video} → {job}
GET  /api/jobs/<id>         estado + log + resultados
GET  /api/projects          proyectos de ejemplo en projects/
GET  /out/<ruta>            archivos generados (wav, mp3, mp4, srt, json)"""
from __future__ import annotations
import json, mimetypes, threading, time, traceback, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote
from .config import OUTPUT, ROOT

WEB = Path(__file__).parent / "web"
JOBS: dict = {}
LOCK = threading.Lock()  # un render a la vez: protege RAM en Colab gratuito

def _url(p): return "/out/" + str(Path(p).resolve().relative_to(OUTPUT.resolve())).replace("\\", "/")

def _run_job(jid, project, video):
    job = JOBS[jid]; log = lambda m: job["log"].append(m)
    try:
        with LOCK:
            job["status"] = "running"
            from .pipeline import produce
            r = produce(project, video=video, log=log)
        job["result"] = {k: _url(v) for k, v in r.items() if k in ("wav", "mp3", "mp4", "srt", "timeline")}
        job["status"] = "done"
    except Exception as e:
        job["status"] = "error"; log(f"[error] {e}"); log(traceback.format_exc())

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype="application/json"):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store"); self.end_headers(); self.wfile.write(body)
    def _file(self, p: Path, base: Path):
        p = p.resolve()
        if base.resolve() not in p.parents or not p.is_file(): return self._send(404, {"error": "no encontrado"})
        self._send(200, p.read_bytes(), mimetypes.guess_type(p.name)[0] or "application/octet-stream")
    def _json(self):
        n = int(self.headers.get("Content-Length", 0)); return json.loads(self.rfile.read(n) or b"{}")

    def do_GET(self):
        path = unquote(self.path.split("?")[0])
        if path in ("/", "/index.html"): return self._file(WEB / "index.html", WEB)
        if path == "/api/voices":
            from .tts import VOICES, DEFAULT_VOICE
            return self._send(200, {"default": DEFAULT_VOICE, "voices": VOICES})
        if path == "/api/projects":
            return self._send(200, {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "projects").glob("*.json")) if f.stem != "lexicon"})
        if path.startswith("/api/jobs/"):
            j = JOBS.get(path.rsplit("/", 1)[1]); return self._send(200 if j else 404, j or {"error": "no existe"})
        if path.startswith("/out/"): return self._file(OUTPUT / path[5:], OUTPUT)
        return self._file(WEB / path.lstrip("/"), WEB)

    def do_POST(self):
        try:
            data = self._json()
            if self.path == "/api/say":
                from .tts import synthesize, DEFAULT_VOICE
                from .audio import write_wav, to_mp3, normalize_peak
                d = OUTPUT / "_say"; d.mkdir(parents=True, exist_ok=True); name = uuid.uuid4().hex[:8]
                audio, marks = synthesize(data["text"], data.get("voice", DEFAULT_VOICE), float(data.get("speed", 1)))
                w = write_wav(d / f"{name}.wav", normalize_peak(audio)); m = to_mp3(w, d / f"{name}.mp3")
                return self._send(200, {"wav": _url(w), "mp3": _url(m), "marks": marks})
            if self.path == "/api/produce":
                jid = uuid.uuid4().hex[:10]; JOBS[jid] = {"id": jid, "status": "queued", "log": [], "created": time.time()}
                threading.Thread(target=_run_job, args=(jid, data["project"], bool(data.get("video", True))), daemon=True).start()
                return self._send(200, {"job": jid})
            self._send(404, {"error": "ruta desconocida"})
        except Exception as e:
            self._send(500, {"error": str(e)})

def serve(host="0.0.0.0", port=8000):
    OUTPUT.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer((host, port), H)
    print(f"8bitsMedicine Studio → http://localhost:{port}")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    return srv

def serve_background(port=8000):
    """Para Colab: arranca el servidor en un hilo y devuelve inmediatamente."""
    OUTPUT.mkdir(parents=True, exist_ok=True)
    srv = ThreadingHTTPServer(("0.0.0.0", port), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start(); return srv
