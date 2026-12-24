"""Servidor HTTP mínimo (sólo biblioteca estándar) para la PWA del estudio.

GET  /                      interfaz
GET  /api/voices            voces disponibles
POST /api/say               {text, voice, speed} → {wav, mp3, marks}
POST /api/produce           {project, video} → {job}
GET  /api/jobs/<id>         estado + log + resultados
GET  /api/projects          proyectos de ejemplo en projects/
GET  /out/<ruta>            archivos generados (wav, mp3, mp4, srt, json)
GET  /api/bioscenes         episodios BioScene en projects/
POST /api/bioscene/validate {doc} → {problems}
POST /api/bioscene/frame    {doc, t} → PNG de previsualización
POST /api/bioscene/produce  {doc, quality: preview|final} → {job}
GET  /api/mkrs, /api/curriculum, /api/queue
POST /api/mkr/validate|compile {doc}   (MKR → BioScene 2.0)
POST /api/curriculum/import {text}      (temario JSON/CSV; no renumera)
GET|POST /api/vs/*          VideoScope Studio: estado, voces con fonemas, actores, modelos y exportación (vsapi.py)
POST /api/queue {action: add|start|pause|resume|cancel|retry, src, id}

Seguridad: toda ruta /api y /out exige el token (cabecera X-Token o ?token=).
El token sale de BITS_TOKEN o se genera aleatoriamente al arrancar y se imprime.
La interfaz estática (HTML/JS/iconos) no contiene datos y es pública."""
from __future__ import annotations
import hmac, io, json, mimetypes, os, re, secrets, shutil, threading, time, traceback, uuid
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import unquote, urlparse, parse_qs
from .config import OUTPUT, ROOT

WEB = Path(__file__).parent / "web"
JOBS: dict = {}
from .config import env as _env  # noqa: E402
TOKEN = _env("TOKEN") or secrets.token_urlsafe(18)
MAX_BODY = 4 * 1024 * 1024
LOCK = threading.Lock()  # un render a la vez: protege RAM en Colab gratuito

def _url(p): return "/out/" + str(Path(p).resolve().relative_to(OUTPUT.resolve())).replace("\\", "/")

def _run_job(jid, project, video, kind="classic", quality="final"):
    job = JOBS[jid]; log = lambda m: job["log"].append(m)
    try:
        with LOCK:
            job["status"] = "running"
            if kind == "bioscene":
                from .bioscene import produce as produce_bs
                r = produce_bs(project, quality=quality, log=log)
                job["qa"] = r.get("qa"); job["review"] = r.get("review")
            else:
                from .pipeline import produce
                r = produce(project, video=video, log=log)
        keys = ("wav", "mp3", "mp4", "srt", "timeline", "bioscene")
        job["result"] = {k: _url(v) for k, v in r.items() if k in keys}
        if r.get("qa"): job["result"]["sheet"] = _url(r["qa"]["sheet"])
        job["status"] = "done"
    except Exception as e:
        job["status"] = "error"; log(f"[error] {e}"); log(traceback.format_exc())

class _Cuerpo:
    """Cuerpo de una petición con la cuenta de lo pendiente por leer."""
    def __init__(self, f, n): self.f, self.n = f, n
    def read(self, k=-1):
        b = self.f.read(self.n if k is None or k < 0 else min(k, self.n)); self.n -= len(b)
        return b
    def vaciar(self, conexion, tope=64 << 20, segundos=5):
        """Descarta el resto con límite de tamaño y de tiempo, para que un cliente lento no retenga el hilo."""
        if not self.n or self.n > tope: return
        fin = time.time() + segundos
        try:
            conexion.settimeout(1)
            while self.n and time.time() < fin:
                b = self.f.read1(min(1 << 16, self.n))
                if not b: break
                self.n -= len(b)
        except OSError: pass


EDITOR = {"index.html", "estudio.js", "estudio.css", "studio.png", "fonts/archivo.woff2", "lib/fonemas.js", "lib/voces.js", "lib/voz-worker.js", "lib/exportar.js",
          "vendor/mediabunny.min.mjs", "vendor/ort.wasm.min.mjs", "vendor/ort-wasm-simd-threaded.mjs", "vendor/ort-wasm-simd-threaded.wasm"}
SESIONES_MCP = {}      # Mcp-Session-Id → nombre del cliente, para que el editor muestre quién hace cada cambio


class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _send(self, code, body, ctype="application/json", extra=()):
        if isinstance(body, (dict, list)): body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code); self.send_header("Content-Type", ctype); self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        for k, v in extra: self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def _file(self, p: Path, base: Path):
        p = p.resolve()
        if base.resolve() not in p.parents or not p.is_file(): return self._send(404, {"error": "no encontrado"})
        self.send_response(200); self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(p.stat().st_size)); self.send_header("Cache-Control", "no-store"); self.end_headers()
        with open(p, "rb") as fh: shutil.copyfileobj(fh, self.wfile, 1 << 20)  # un 4K exportado no cabe en RAM
    def _json(self):
        n = int(self.headers.get("Content-Length", 0))
        if n > MAX_BODY: raise ValueError("cuerpo demasiado grande")
        return json.loads(self.rfile.read(n) or b"{}")

    def _upload(self):
        """Sube un vídeo original o un proyecto a output/uploads/ (nombre saneado, ≤ 500 MB)."""
        import re
        n = int(self.headers.get("Content-Length", 0))
        name = re.sub(r"[^A-Za-z0-9._-]", "_", parse_qs(urlparse(self.path).query).get("name", ["subida.bin"])[0])[:80]
        if not name.lower().endswith((".mp4", ".mov", ".webm", ".json")):
            return self._send(400, {"error": "sólo .mp4/.mov/.webm/.json"})
        if n <= 0 or n > 500_000_000 or (name.endswith(".json") and n > 2_000_000):
            return self._send(400, {"error": "tamaño no permitido"})
        d = OUTPUT / "uploads"; d.mkdir(parents=True, exist_ok=True); p = d / name
        with open(p, "wb") as fh:
            left = n
            while left:
                b = self.rfile.read(min(1 << 20, left))
                if not b: break
                fh.write(b); left -= len(b)
        return self._send(200, {"path": str(p.relative_to(OUTPUT.parent)), "bytes": n})

    def _vs(self, ruta):
        from . import vsapi
        partes = ruta.split("/"); n = int(self.headers.get("Content-Length", 0))
        if len(partes) == 4 and partes[0] == "export" and partes[2] == "frame" and partes[3].isdigit():
            from .exportacion import sesion  # cuerpo RGBA crudo: el tamaño exacto lo valida la sesión
            try: return self._send(200, sesion(partes[1]).cuadro(int(partes[3]), self.rfile.read, n))
            except ValueError: self.close_connection = True; raise
        if n > (600 if ruta == "export/start" else 30) * 1024 * 1024:
            self.close_connection = True; raise ValueError("cuerpo demasiado grande")
        d = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(d, dict): raise ValueError("se esperaba un objeto JSON")
        try: return self._send(200, vsapi.post(ruta, d, _url))
        except LookupError as e:
            return self._send(400 if isinstance(e, KeyError) else 404, {"error": f"falta o no existe: {e}"})

    def _authorized(self):
        q = parse_qs(urlparse(self.path).query)
        auth = self.headers.get("Authorization", "")
        path = urlparse(self.path).path
        tok = (self.headers.get("X-Token") or (auth[7:] if auth.startswith("Bearer ") else "")
               or (q.get("token") or [""])[0] or (path[5:].strip("/") if path.startswith("/mcp/") else ""))
        return hmac.compare_digest(tok.encode(), TOKEN.encode())

    def _download(self, path, head=False):
        from . import delivery
        parts = path.split("/", 4)  # ['', 'dl', exp, sig, rel]
        p = delivery.verify(parts[2], parts[3], unquote(parts[4])) if len(parts) == 5 else None
        if p is None:
            return self._send(403, {"error": "enlace inválido o caducado: pide uno nuevo con get_render_result"})
        size = p.stat().st_size; start, end = 0, size - 1
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes="):
            a, _, b = rng[6:].split(",")[0].partition("-")
            try:
                if a: start = int(a); end = int(b) if b else size - 1
                else: start = max(0, size - int(b))
            except ValueError: start, end = 0, size - 1
            if start >= size: 
                self.send_response(416); self.send_header("Content-Range", f"bytes */{size}"); self.end_headers(); return
            end = min(end, size - 1)
        n = end - start + 1
        self.send_response(206 if rng else 200)
        self.send_header("Content-Type", delivery.MIME.get(p.suffix, "application/octet-stream"))
        self.send_header("Content-Length", str(n)); self.send_header("Accept-Ranges", "bytes")
        if rng: self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
        dispo = "inline" if p.suffix in (".mp4", ".png", ".mp3") else "attachment"
        self.send_header("Content-Disposition", f'{dispo}; filename="{p.name}"')
        self.send_header("Cache-Control", "private, max-age=3600"); self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer"); self.end_headers()
        if head: return
        with open(p, "rb") as fh:
            fh.seek(start); left = n
            while left:
                b = fh.read(min(1 << 20, left))
                if not b: break
                try: self.wfile.write(b)
                except (BrokenPipeError, ConnectionResetError): return
                left -= len(b)

    def do_HEAD(self):
        path = unquote(self.path.split("?")[0])
        if path.startswith("/dl/"): return self._download(path, head=True)
        self._send(405, b"")

    def do_GET(self):
        path = unquote(self.path.split("?")[0])
        if path.startswith("/dl/"):
            return self._download(self.path.split("?")[0])
        if (path.startswith("/api") or path.startswith("/out")) and not self._authorized():
            return self._send(401, {"error": "token requerido"})
        # Publicar únicamente los recursos del editor, nunca todo docs/.
        if path.startswith("/videoscope/") and (path[12:] or "index.html") in EDITOR:
            return self._file(ROOT / "docs" / (path[12:] or "index.html"), ROOT / "docs")
        if path.startswith("/api/vs/"):
            from . import vsapi
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items() if k != "token"}
            try: r = vsapi.get(path[8:], q)
            except LookupError: return self._send(404, {"error": "ruta desconocida"})
            except ValueError as e: return self._send(400, {"error": str(e)})
            return self._send(200, r, "image/jpeg" if isinstance(r, bytes) else "application/json")
        if path == "/api/bioscenes":
            return self._send(200, {f.name: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "projects").glob("*.bioscene.json"))})
        if path == "/mcp" or path.startswith("/mcp/"): return self._send(405, {"error": "MCP usa POST"})  # sin flujo SSE del servidor
        if path in ("/", "/index.html"): return self._file(WEB / "index.html", WEB)
        if path == "/api/mkrs":
            return self._send(200, {f.name: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "projects" / "mkr").glob("*.mkr.json"))})
        if path == "/api/curriculum":
            from . import curriculum
            return self._send(200, curriculum.load())
        if path == "/api/queue":
            from . import queue
            return self._send(200, queue.status())
        if path == "/api/voices":
            from .tts import VOICES, DEFAULT_VOICE
            return self._send(200, {"default": DEFAULT_VOICE, "voices": VOICES})
        if path == "/api/projects":
            return self._send(200, {f.stem: json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "projects").glob("*.json")) if f.stem != "lexicon"})
        if path.startswith("/api/v1/"):
            from . import ops
            from .delivery import REQUEST_BASE, request_base_from_headers
            REQUEST_BASE.set(request_base_from_headers(self.headers))
            q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items() if k != "token"}
            try: return self._send(200, ops.call(path[8:], q))
            except ops.OpError as e: return self._send(400, {"error": str(e)})
        if path.startswith("/api/jobs/"):
            j = JOBS.get(path.rsplit("/", 1)[1]); return self._send(200 if j else 404, j or {"error": "no existe"})
        if path.startswith("/out/"): return self._file(OUTPUT / path[5:], OUTPUT)
        return self._file(WEB / path.lstrip("/"), WEB)

    def do_DELETE(self):
        """Un cliente MCP cierra su sesión."""
        if not self._authorized(): return self._send(401, {"error": "token requerido"})
        if not urlparse(self.path).path.startswith("/mcp"): return self._send(405, {"error": "método no admitido"})
        SESIONES_MCP.pop(self.headers.get("Mcp-Session-Id") or "", None); return self._send(200, {})

    def do_POST(self):
        """Atiende y consume lo que quede del cuerpo: cerrar con datos sin leer corta la conexión y oculta el 401/400."""
        try: resto = max(0, int(self.headers.get("Content-Length", 0)))
        except ValueError: return self._send(400, {"error": "Content-Length no válido"})
        origen = self.rfile; self.rfile = cuerpo = _Cuerpo(origen, resto)
        try: self._post()
        finally:
            self.rfile = origen; cuerpo.vaciar(self.connection)

    def _post(self):
        if not self._authorized():
            return self._send(401, {"error": "token requerido"})
        path = urlparse(self.path).path
        from .delivery import REQUEST_BASE, request_base_from_headers
        REQUEST_BASE.set(request_base_from_headers(self.headers))
        if path == "/api/v1/upload":
            return self._upload()
        try:
            if path.startswith("/api/vs/"):
                return self._vs(path[8:])
            data = self._json()
            if path == "/mcp" or path.startswith("/mcp/"):
                from .mcp import handle
                from .ia import AGENTE
                extra = ()
                if isinstance(data, dict) and data.get("method") == "initialize":
                    info = (data.get("params") or {}).get("clientInfo") or {}; sid = uuid.uuid4().hex
                    if len(SESIONES_MCP) >= 200: SESIONES_MCP.pop(next(iter(SESIONES_MCP)))
                    SESIONES_MCP[sid] = re.sub(r"[^\w .()/-]", "", str(info.get("title") or info.get("name") or ""))[:40].strip() or "Agente"; extra = [("Mcp-Session-Id", sid)]
                AGENTE.set(SESIONES_MCP.get(self.headers.get("Mcp-Session-Id") or "", "Agente"))
                resp = handle(data)
                return self._send(202, b"") if resp is None else self._send(200, resp, extra=extra)
            if path.startswith("/api/v1/"):
                from . import ops
                try:
                    return self._send(200, ops.call(path[8:], data))
                except ops.OpError as e:
                    return self._send(400, {"error": str(e)})
            if self.path.startswith("/api/bioscene/"):
                from .engine import dsl
                doc = data["doc"]; probs = dsl.validate(doc)
                if self.path == "/api/bioscene/validate":
                    return self._send(200, {"problems": probs})
                if probs:
                    return self._send(400, {"problems": probs})
                if self.path == "/api/bioscene/frame":
                    from .bioscene import estimate_timeline
                    from .engine.render import Episode
                    img, _ = Episode(doc, estimate_timeline(doc)).frame(float(data.get("t", 0)))
                    buf = io.BytesIO(); img.resize((540, 960)).save(buf, "PNG")
                    return self._send(200, buf.getvalue(), "image/png")
                if self.path == "/api/bioscene/produce":
                    jid = uuid.uuid4().hex[:10]; JOBS[jid] = {"id": jid, "status": "queued", "log": [], "created": time.time()}
                    q = "final" if data.get("quality") == "final" else "preview"
                    threading.Thread(target=_run_job, args=(jid, doc, True, "bioscene", q), daemon=True).start()
                    return self._send(200, {"job": jid})
            if self.path.startswith("/api/mkr/"):
                from .knowledge import mkr as mkr_mod
                from .knowledge.compiler import compile_mkr, CompileError
                doc = data["doc"]
                if len(json.dumps(doc)) > 1_000_000: return self._send(400, {"problems": ["MKR demasiado grande"]})
                probs = mkr_mod.validate(doc)
                if self.path == "/api/mkr/validate":
                    return self._send(200, {"problems": probs, "science": mkr_mod.science_report(doc) if not probs else None})
                if probs: return self._send(400, {"problems": probs})
                if self.path == "/api/mkr/compile":
                    logs = []
                    try: bs = compile_mkr(doc, log=logs.append)
                    except CompileError as e: return self._send(400, {"problems": [str(e)]})
                    from .engine import dsl
                    return self._send(200, {"bioscene": bs, "problems": dsl.validate(bs), "log": logs})
            if self.path == "/api/curriculum/import":
                from . import curriculum
                return self._send(200, curriculum.import_syllabus(str(data["text"])[:500_000], data.get("subject", "embriologia")))
            if self.path == "/api/queue":
                from . import queue
                act = data.get("action", "add")
                if act == "add":
                    jid = queue.add(data["src"], "final" if data.get("quality", "final") == "final" else "preview")
                    queue.start_background(); return self._send(200, {"job": jid})
                if act == "start":
                    return self._send(200, {"started": queue.start_background()})
                if act in ("pause", "resume", "cancel", "retry"):
                    return self._send(200, queue.control(act, data.get("id")))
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
        except (ValueError, KeyError) as e:
            self._send(400, {"error": str(e)})
        except Exception as e:
            self._send(500, {"error": str(e)})

def serve(host="0.0.0.0", port=8000):
    global TOKEN
    if not _env("TOKEN"):
        from .ia import token_guardado
        TOKEN = token_guardado()  # estable entre arranques: los clientes MCP se configuran una sola vez
    OUTPUT.mkdir(parents=True, exist_ok=True)
    from .ops import recover_jobs; recover_jobs()
    srv = ThreadingHTTPServer((host, port), H)
    print(f"BySP Studios → http://localhost:{port}/?token={TOKEN}")
    print(f"VideoScope Studio → http://127.0.0.1:{port}/videoscope/#token={TOKEN}")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
    return srv

_BG = {}

def serve_background(port=8000):
    """Para Colab: arranca el servidor en un hilo y devuelve inmediatamente.
    Idempotente: si la celda se vuelve a ejecutar, reutiliza el servidor ya activo (mismo token)."""
    if port in _BG:
        return _BG[port]
    OUTPUT.mkdir(parents=True, exist_ok=True)
    from .ops import recover_jobs; recover_jobs()
    ThreadingHTTPServer.allow_reuse_address = True
    try:
        srv = ThreadingHTTPServer(("0.0.0.0", port), H)
    except OSError as e:
        if e.errno != 98:
            raise
        raise OSError(98, f"El puerto {port} lo ocupa otro proceso (¿una sesión anterior?). "
                          "Usa Entorno de ejecución → Reiniciar sesión, o serve_background(8001).") from None
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    srv.token = TOKEN
    _BG[port] = srv
    return srv
