"""Operaciones del motor para directores externos (ChatGPT, Claude, CLI, REST, MCP).

Una sola implementación; CLI (`python -m studio op <nombre> ...`), REST (`/api/v1/<nombre>`)
y MCP (`/mcp`) son envoltorios finos de este módulo.

Proyectos aceptados (`project`): dict o ruta dentro de projects/ con
  - MKR 1.0  (clave "mkr")       → se compila a BioScene 2.0
  - BioScene 0.1 / 2.0           → se migra y valida
  - Remaster {"remaster": "1.0"} → vídeo original + guion nuevo (ver remaster.py)

Trabajos largos (narración, render) son asíncronos: devuelven `job_id`; el estado se guarda en
output/jobs/<id>.json (sobrevive a reinicios del servidor; un trabajo interrumpido queda «interrupted»
y al relanzarlo reaprovecha audio y segmentos ya renderizados).
"""
from __future__ import annotations
import base64, json, threading, time, traceback, uuid
from pathlib import Path
from .config import OUTPUT, ROOT

JOBS_DIR = OUTPUT / "jobs"
MAX_PROJECT_BYTES = 2_000_000
_LOCK = threading.Lock()          # un render pesado a la vez (RAM de Colab gratuito)
_JL = threading.Lock()


class OpError(ValueError):
    pass


# ------------------------------------------------------------------ proyectos
def _read_project(project):
    if isinstance(project, str):
        p = (ROOT / project).resolve() if not Path(project).is_absolute() else Path(project).resolve()
        allowed = [(ROOT / "projects").resolve(), (OUTPUT / "uploads").resolve()]
        if not any(a in p.parents for a in allowed) or not p.is_file():
            raise OpError("ruta no permitida: sólo archivos dentro de projects/ o output/uploads/")
        if p.stat().st_size > MAX_PROJECT_BYTES:
            raise OpError("proyecto demasiado grande")
        project = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(project, dict):
        raise OpError("el proyecto debe ser un objeto JSON")
    if len(json.dumps(project)) > MAX_PROJECT_BYTES:
        raise OpError("proyecto demasiado grande")
    return project


def resolve(project):
    """→ (kind, bioscene_doc | remaster_doc, info). Lanza OpError con problemas legibles."""
    d = _read_project(project)
    if "remaster" in d:
        from . import remaster
        probs = remaster.validate(d)
        if probs:
            raise OpError("; ".join(probs))
        return "remaster", d, {}
    if "mkr" in d:
        from .knowledge import mkr
        from .knowledge.compiler import compile_mkr, CompileError
        probs = mkr.validate(d)
        if probs:
            raise OpError("MKR inválido: " + "; ".join(probs))
        logs = []
        try:
            bs = compile_mkr(d, log=logs.append)
        except CompileError as e:
            raise OpError(str(e))
        return "bioscene", bs, {"compiled_from": "mkr", "science": mkr.science_report(d), "direction_log": logs[-40:]}
    from .engine import dsl
    bs = dsl.migrate(json.loads(json.dumps(d)))
    probs = dsl.validate(bs)
    if probs:
        raise OpError("BioScene inválido: " + "; ".join(probs))
    return "bioscene", bs, {}


def _slug(kind, doc):
    if kind == "remaster":
        return "remaster_" + "".join(c if c.isalnum() else "_" for c in doc.get("id", "episodio"))[:40]
    from .bioscene import _slug as s
    return s(doc)


# ------------------------------------------------------------------ trabajos
def _job_path(jid):
    if not jid or not all(c in "0123456789abcdef" for c in jid):
        raise OpError("job_id inválido")
    return JOBS_DIR / f"{jid}.json"


def _save(job):
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    with _JL:
        tmp = _job_path(job["id"]).with_suffix(".tmp")
        tmp.write_text(json.dumps(job, ensure_ascii=False, indent=1), encoding="utf-8"); tmp.replace(_job_path(job["id"]))


def _load(jid):
    p = _job_path(jid)
    if not p.exists():
        raise OpError("trabajo inexistente")
    return json.loads(p.read_text(encoding="utf-8"))


def _start(kind, fn, meta):
    jid = uuid.uuid4().hex[:12]
    job = {"id": jid, "kind": kind, "status": "queued", "progress": [], "created": time.time(), **meta}
    _save(job)

    def run():
        def log(m):
            job["progress"].append(str(m)[:400]); job["progress"] = job["progress"][-80:]; _save(job)
        try:
            with _LOCK:
                job["status"] = "running"; job["started"] = time.time(); _save(job)
                job["result"] = fn(log)
            job["status"] = "done"
        except Exception as e:
            job["status"] = "error"; job["error"] = str(e); job["trace"] = traceback.format_exc()[-2000:]
        job["finished"] = time.time(); _save(job)

    threading.Thread(target=run, daemon=True).start()
    return {"job_id": jid, "status": "queued"}


def recover_jobs():
    if not JOBS_DIR.exists():
        return
    for p in JOBS_DIR.glob("*.json"):
        j = json.loads(p.read_text(encoding="utf-8"))
        if j["status"] in ("queued", "running"):
            j["status"] = "interrupted"; p.write_text(json.dumps(j, ensure_ascii=False, indent=1), encoding="utf-8")


def _rel(p):
    try:
        return "/out/" + str(Path(p).resolve().relative_to(OUTPUT.resolve())).replace("\\", "/")
    except ValueError:
        return str(p)


# ------------------------------------------------------------------ operaciones
def list_voices():
    from .tts import VOICES, DEFAULT_VOICE
    out = []
    for k, v in VOICES.items():
        if k.startswith("espeak"):
            continue  # eSpeak nunca como voz audible
        out.append({"id": k, **({kk: vv for kk, vv in v.items() if isinstance(vv, (str, int, float, bool))} if isinstance(v, dict) else {"label": str(v)})})
    return {"default": DEFAULT_VOICE, "voices": out}


def preview_voice(text, voice=None, speed=1.0):
    from .tts import synthesize, DEFAULT_VOICE
    from .audio import write_wav, to_mp3, normalize_peak
    text = str(text)[:600]
    if not text.strip():
        raise OpError("texto vacío")
    speed = min(1.3, max(0.7, float(speed)))
    d = OUTPUT / "_say"; d.mkdir(parents=True, exist_ok=True); name = uuid.uuid4().hex[:8]
    t0 = time.time()
    audio, _ = synthesize(text, voice or DEFAULT_VOICE, speed)
    w = write_wav(d / f"{name}.wav", normalize_peak(audio)); m = to_mp3(w, d / f"{name}.mp3")
    return {"voice": voice or DEFAULT_VOICE, "mp3": _rel(m), "path": str(m), "seconds": round(len(audio) / 24000, 2),
            "synth_seconds": round(time.time() - t0, 2)}


def validate_project(project):
    try:
        kind, doc, info = resolve(project)
    except OpError as e:
        return {"valid": False, "problems": [s.strip() for s in str(e).split(";") if s.strip()]}
    res = {"valid": True, "kind": kind, "problems": []}
    if kind == "bioscene":
        from .bioscene import estimate_timeline
        tl = estimate_timeline(doc)
        res.update({"title": doc.get("meta", {}).get("title"), "scenes": [s["id"] for s in doc["scenes"]],
                    "estimated_seconds": tl["duration"], "review": doc.get("review", {}).get("status", "borrador")})
        if "science" in info:
            res["science"] = {k: info["science"].get(k) for k in ("errors", "warnings", "medical_approval")}
    else:
        from . import remaster
        res.update(remaster.describe(doc))
    return res


def generate_narration(project, outdir=None):
    kind, doc, _ = resolve(project)
    out = Path(outdir) if outdir else OUTPUT / "api" / _slug(kind, doc)

    def fn(log):
        out.mkdir(parents=True, exist_ok=True)
        if kind == "remaster":
            from . import remaster
            return remaster.narrate(doc, out, log)
        from .bioscene import produce
        r = produce(doc, out, video=False, qa=False, log=log)
        return {k: _rel(r[k]) for k in ("mp3", "srt", "timeline") if k in r}
    return _start("narration", fn, {"outdir": str(out)})


def render_preview(project, t=None, times=None):
    """Fotogramas PNG inmediatos (síncrono, duraciones estimadas si aún no hay narración)."""
    kind, doc, _ = resolve(project)
    out = OUTPUT / "api" / _slug(kind, doc) / "preview"; out.mkdir(parents=True, exist_ok=True)
    if kind == "remaster":
        from . import remaster
        return remaster.preview(doc, out, times)
    from .bioscene import estimate_timeline, preview_png
    tl_p = OUTPUT / "api" / _slug(kind, doc) / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8")) if tl_p.exists() else estimate_timeline(doc)
    times = [float(t)] if t is not None else (times or [round(tl["duration"] * k / 6 + 1, 1) for k in range(6)])
    files = []
    for x in times[:12]:
        p = out / f"t{x:05.1f}.png"; preview_png(doc, x, p, tl); files.append({"t": x, "png": _rel(p), "path": str(p)})
    return {"frames": files, "timeline": "medido" if tl_p.exists() else "estimado"}


def render_video(project, quality="final", outdir=None, persist=True, public_links=None):
    kind, doc, _ = resolve(project)
    quality = "final" if quality == "final" else "preview"
    out = Path(outdir) if outdir else OUTPUT / "api" / _slug(kind, doc)

    def fn(log):
        res = _render(log)
        if persist:  # V7.3: guardado automático en Drive (no bloquea la entrega si falla)
            try:
                from . import storage
                res["persistent"] = _persist_summary(storage.persist(out, doc=doc, job={"id": None, "quality": quality, "result": res},
                                                                     public_links=public_links, log=log))
            except Exception as e:
                res["persistent"] = {"persistence": "error", "detail": str(e)}; log(f"[drive] error: {e}")
        return res

    def _render(log):
        out.mkdir(parents=True, exist_ok=True)
        (out / "proyecto.json").write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")
        if kind == "remaster":
            from . import remaster
            return remaster.render(doc, out, log, quality=quality)
        from .bioscene import produce
        r = produce(doc, out, quality=quality, log=log)
        res = {k: _rel(r[k]) for k in ("mp4", "mp3", "srt", "timeline", "bioscene") if k in r}
        res.update({"paths": {k: r[k] for k in ("mp4", "mp3") if k in r}, "qa": r.get("qa"), "perf": r.get("perf"),
                    "review": r.get("review")})
        if r.get("qa"):
            res["contact_sheet"] = _rel(r["qa"]["sheet"])
        return res
    return _start("render", fn, {"outdir": str(out), "quality": quality})


def get_render_status(job_id):
    j = _load(job_id)
    return {k: j.get(k) for k in ("id", "kind", "status", "error", "created", "started", "finished")} | {"progress": j["progress"][-8:]}


def _public(result):
    """Quita rutas internas del servidor (Colab) del resultado."""
    return {k: v for k, v in (result or {}).items() if k not in ("paths",) and not (isinstance(v, str) and v.startswith("/out/"))}


def _persist_summary(man):
    """Campos que necesita el director (ChatGPT) de un manifest persistente."""
    if man.get("persistence") in ("no_configurada", "error"):
        return man
    vid = next((k for k in ("video.mp4", "video_preview.mp4") if k in man["files"]), None)
    f = man["files"].get(vid, {})
    return {"persistence": man["persistence"], "backend": man.get("backend"), "production_id": man["production_id"],
            "version": man["version"], "path": man.get("path"), "drive_file_id": f.get("drive_id"),
            "view_url": f.get("view_url"), "download_url": f.get("download_url"), "bytes": f.get("bytes"),
            "duration_seconds": man.get("duration_seconds"), "sha256": f.get("sha256"), "public": bool(f.get("public")),
            "visibility": "pública (cualquiera con el enlace)" if f.get("public") else "privada (requiere tu cuenta de Google)",
            "other_files": {k: {x: v.get(x) for x in ("drive_id", "view_url", "download_url", "bytes", "sha256")}
                            for k, v in man["files"].items() if k != vid},
            "technical_validation": man.get("technical_validation"),
            "academic_review": man.get("academic_review")}


def get_render_result(job_id, expires_hours=24, include_mp4_base64=False, public_links=None):
    """Resultado de un trabajo: enlaces permanentes de Google Drive (si está montado) + enlaces temporales
    del túnel + fragmentos MCP como alternativa. Si la producción aún no está en Drive, la guarda ahora (sin re-render)."""
    from . import delivery, storage
    j = _load(job_id)
    if j["status"] != "done":
        return {"status": j["status"], "error": j.get("error"), "downloads": None}
    pers = (j.get("result") or {}).get("persistent")
    if not pers or pers.get("persistence") not in ("guardado",) or not pers.get("drive_file_id"):
        try:
            pers = _persist_summary(storage.persist(j["outdir"], job=j, public_links=public_links, log=lambda *_: None))
            j.setdefault("result", {})["persistent"] = pers; _save(j)
        except Exception as e:
            pers = {"persistence": "error", "detail": str(e)}
    files = delivery.package(j["outdir"], ttl=float(expires_hours) * 3600)
    res = {"status": "done", "job_id": job_id, "persistent": pers, "downloads": files, "summary": _public(j["result"]),
           "technical_validation": ((j.get("result") or {}).get("qa") or {}).get("passed"),
           "academic_review": pers.get("academic_review") or {"status": (j.get("result") or {}).get("review", "pendiente")},
           "how_to_deliver": "Entrega persistent.view_url (permanente, Google Drive). downloads.mp4.url es temporal "
                             "(depende del túnel). Respaldo: get_file_chunk(file_id). La validación técnica NO es "
                             "aprobación científica."}
    mp4 = files.get("mp4")
    if include_mp4_base64 and mp4 and mp4["bytes"] < 4_000_000:
        res["mp4_base64"] = delivery.chunk(mp4["file_id"], 0)["data_base64"]
    return res


def persist_render(job_id, public_links=None):
    """Guarda (o confirma) en Drive un trabajo ya renderizado, sin volver a producirlo."""
    from . import storage
    j = _load(job_id)
    if j["status"] != "done":
        raise OpError("el trabajo no ha terminado")
    pers = _persist_summary(storage.persist(j["outdir"], job=j, public_links=public_links, log=lambda *_: None))
    j.setdefault("result", {})["persistent"] = pers; _save(j)
    return pers


def list_productions(subject=None):
    """Producciones persistentes en Google Drive (sobreviven a Colab)."""
    from . import storage
    if storage.root() is None:
        return {"persistence": "no_configurada", "productions": []}
    return {"backend": storage.backend_name(), "productions": [
        {"production_id": d["production_id"], "version": d["version"], "episode": d["episode"], "path": d["path"],
         "duration_seconds": d.get("duration_seconds"), "academic_review": d.get("academic_review", {}).get("status"),
         "integrity": d.get("integrity")} for d in storage.find(subject=subject)]}


def find_production(query=None, subject=None, number=None):
    from . import storage
    return {"matches": [{"production_id": d["production_id"], "version": d["version"], "path": d["path"],
                         "title": d["episode"]["title"]} for d in storage.find(query, subject, number)]}


def get_production(production_id, version="latest", verify_integrity=False, temporary_link=False):
    """Enlaces permanentes de una producción guardada (sin re-render). Con temporary_link, también la sirve
    por el túnel actual y habilita get_file_chunk."""
    from . import storage, delivery
    try:
        man = storage.get(production_id, version, verify=bool(verify_integrity))
    except FileNotFoundError as e:
        raise OpError(str(e))
    res = _persist_summary(man)
    if "integrity_check" in man:
        res["integrity_check"] = man["integrity_check"]
    if temporary_link:
        res["downloads"] = delivery.package(storage.import_to_output(man))
    return res


def list_renders(limit=20):
    """Producciones ya terminadas (sin repetir el render) con sus job_id, para recuperar enlaces."""
    out = []
    if JOBS_DIR.exists():
        for p in sorted(JOBS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
            j = json.loads(p.read_text(encoding="utf-8"))
            if j.get("status") == "done" and j.get("kind") == "render" and Path(j.get("outdir", "")).exists():
                out.append({"job_id": j["id"], "name": Path(j["outdir"]).name, "quality": j.get("quality"),
                            "finished": time.strftime("%Y-%m-%d %H:%M", time.localtime(j.get("finished", 0))),
                            "duration": (j.get("result") or {}).get("duration")})
            if len(out) >= int(limit):
                break
    return {"renders": out}


def get_file_chunk(file_id, index=0):
    """Transferencia del archivo por el propio MCP, en trozos base64 de ≤ 4 MB (respaldo del enlace)."""
    from . import delivery
    try:
        return delivery.chunk(file_id, index)
    except FileNotFoundError as e:
        raise OpError(str(e))


OPS = {
    "list_voices": (list_voices, "Voces neuronales disponibles (Kokoro por defecto, masculina em_alex).", {}),
    "preview_voice": (preview_voice, "Sintetiza un texto corto (≤600 caracteres) y devuelve un MP3 de prueba.",
                      {"text": "string*", "voice": "string", "speed": "number"}),
    "validate_project": (validate_project, "Valida un proyecto (MKR, BioScene 0.1/2.0 o remaster) y devuelve problemas legibles.",
                         {"project": "object|string*"}),
    "generate_narration": (generate_narration, "Genera la narración neuronal + alineación por palabras (asíncrono → job_id).",
                           {"project": "object|string*"}),
    "render_preview": (render_preview, "Devuelve fotogramas PNG de previsualización (síncrono).",
                       {"project": "object|string*", "t": "number", "times": "array"}),
    "render_video": (render_video, "Produce el MP4 1080×1920 con voz, subtítulos y QA (asíncrono → job_id).",
                     {"project": "object|string*", "quality": "string", "persist": "boolean", "public_links": "boolean"}),
    "get_render_status": (get_render_status, "Estado y progreso de un trabajo.", {"job_id": "string*"}),
    "get_render_result": (get_render_result, "Enlaces HTTPS de descarga firmados y temporales (MP4, MP3, SRT, hoja de contacto, "
                          "fotogramas). Entrega downloads.mp4.url al usuario.", {"job_id": "string*", "expires_hours": "number",
                                                                                   "include_mp4_base64": "boolean", "public_links": "boolean"}),
    "persist_render": (persist_render, "Guarda en Google Drive un trabajo ya renderizado (sin re-render); public_links opcional.",
                       {"job_id": "string*", "public_links": "boolean"}),
    "list_productions": (list_productions, "Producciones guardadas en Google Drive (persisten aunque Colab se apague).",
                         {"subject": "string"}),
    "find_production": (find_production, "Busca producciones guardadas por texto, asignatura o número de episodio.",
                        {"query": "string", "subject": "string", "number": "number"}),
    "get_production": (get_production, "Enlaces permanentes (Drive), tamaño, duración, SHA-256 y revisión de una producción "
                       "guardada; verify_integrity recalcula SHA-256; temporary_link la sirve también por el túnel.",
                       {"production_id": "string*", "version": "string", "verify_integrity": "boolean", "temporary_link": "boolean"}),
    "list_renders": (list_renders, "Vídeos ya producidos y sus job_id (recuperar enlaces sin volver a renderizar).", {"limit": "number"}),
    "get_file_chunk": (get_file_chunk, "Descarga por MCP un archivo entregable (file_id de get_render_result) en trozos de ≤ 4 MB.",
                       {"file_id": "string*", "index": "number"}),
}


def call(name, args=None):
    if name not in OPS:
        raise OpError(f"operación desconocida: {name}")
    fn, _, schema = OPS[name]
    args = dict(args or {})
    for k in list(args):
        if k not in schema and k != "outdir":
            args.pop(k)
    args.pop("outdir", None)  # las rutas de salida las decide el servidor
    missing = [k for k, v in schema.items() if v.endswith("*") and k not in args]
    if missing:
        raise OpError("faltan argumentos: " + ", ".join(missing))
    return fn(**args)


def wait(job_id, timeout=3600, poll=2.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        s = get_render_status(job_id)
        if s["status"] in ("done", "error", "interrupted"):
            return s
        time.sleep(poll)
    return get_render_status(job_id)
