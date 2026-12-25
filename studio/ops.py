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
    if d.get("engine") == "cine":
        from .cine import schema as cine_schema
        probs = cine_schema.validate(d)
        if probs:
            raise OpError("BioScene 2.1 (cine) inválido: " + "; ".join(probs))
        return "bioscene", d, {"engine": "cine", "warnings": cine_schema.warnings(d),
                               "fidelity": cine_schema.fidelity_report(d)}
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
        if info.get("engine") == "cine":
            res.update({"engine": "cine", "warnings": info["warnings"], "fidelity": info["fidelity"]})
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
    st = man.get("storage_state")
    return {"persistence": man["persistence"], "storage_state": st, "permanent_links": bool(man.get("permanent_links")),
            "storage_state_meaning": {
                "drive_api_verified": "verificado por la API de Drive (ID auténtico, tamaño y SHA-256 coinciden): enlace permanente",
                "drive_mount_unverified": "escrito en el montaje de Drive pero aún sin ID auténtico verificado: SIN enlace; reintenta verify_persistence",
                "simulated": "carpeta local de pruebas (no es Google Drive): SIN enlace permanente",
                "local": "sólo en el disco del servidor: SIN persistencia"}.get(st),
            "backend": man.get("backend"), "production_id": man["production_id"],
            "version": man["version"], "path": man.get("path"), "drive_file_id": f.get("drive_id"),
            "view_url": f.get("view_url"), "download_url": f.get("download_url"), "bytes": f.get("bytes"),
            "duration_seconds": man.get("duration_seconds"), "sha256": f.get("sha256"), "public": bool(f.get("public")),
            "visibility": "pública (cualquiera con el enlace)" if f.get("public") else "privada (requiere tu cuenta de Google)",
            "remote_check": f.get("remote_check"),
            "other_files": {k: {x: v.get(x) for x in ("state", "drive_id", "view_url", "download_url", "bytes", "sha256")}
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
    if not pers or pers.get("storage_state") != "drive_api_verified":
        try:
            pers = _persist_summary(storage.persist(j["outdir"], job=j, public_links=public_links, log=lambda *_: None))
            j.setdefault("result", {})["persistent"] = pers; _save(j)
        except Exception as e:
            pers = {"persistence": "error", "detail": str(e)}
    files = delivery.package(j["outdir"], ttl=float(expires_hours) * 3600)
    res = {"status": "done", "job_id": job_id, "persistent": pers, "downloads": files, "summary": _public(j["result"]),
           "technical_validation": ((j.get("result") or {}).get("qa") or {}).get("passed"),
           "academic_review": pers.get("academic_review") or {"status": (j.get("result") or {}).get("review", "pendiente")},
           "how_to_deliver": "Entrega persistent.view_url SOLO si persistent.storage_state == 'drive_api_verified' "
                             "(permanente, Google Drive verificado). Si no, NO presentes ningún enlace como permanente. downloads.mp4.url es temporal "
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


def verify_persistence(production_id=None, version=None, path=None, job_id=None, timeout=60):
    """Re-verifica en la API de Drive una versión guardada: ID auténtico (nunca `local-…`), existencia, papelera,
    tamaño, SHA-256 y permisos. Úsala cuando storage_state sea 'drive_mount_unverified'."""
    from . import storage
    if job_id:
        j = _load(job_id); pers = (j.get("result") or {}).get("persistent") or {}
        path = path or pers.get("path")
        if not path:
            raise OpError("el trabajo no tiene una versión persistente; usa persist_render")
    try:
        man = storage.verify(production_id, version, path, timeout=min(float(timeout), 300))
    except FileNotFoundError as e:
        raise OpError(str(e))
    out = _persist_summary(man)
    if job_id:
        j.setdefault("result", {})["persistent"] = out; _save(j)
    return out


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



# ============================================================================ V8 — motor cinematográfico
def _system_info():
    """Hardware y bibliotecas disponibles (decide GPU/CPU; nunca promete lo que no hay)."""
    import os, shutil as _sh
    info = {"cpus": os.cpu_count(), "ffmpeg": bool(_sh.which("ffmpeg")), "gpu": None, "gl_context": False, "libs": {}}
    for mod in ("numpy", "scipy", "cv2", "numba", "moderngl", "torch", "taichi"):
        try:
            m = __import__(mod); info["libs"][mod] = getattr(m, "__version__", "sí")
        except Exception:
            info["libs"][mod] = None
    if _sh.which("nvidia-smi"):
        try:
            import subprocess
            info["gpu"] = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"],
                                         capture_output=True, text=True, timeout=10).stdout.strip() or None
        except Exception:
            pass
    if info["libs"].get("moderngl"):
        try:
            import moderngl
            ctx = moderngl.create_standalone_context(backend="egl"); ctx.release(); info["gl_context"] = True
        except Exception:
            info["gl_context"] = False
    info["renderer"] = "cpu: NumPy + OpenCV (rasterizador de píxel diferido)" + (" · GPU detectada (no requerida)" if info["gpu"] else "")
    return info


def get_capabilities(section=None):
    """Catálogo real del motor V8: mundos, entidades, mecanismos, materiales, cámara, transiciones, fidelidad,
    límites, perfiles de render, hardware y capacidades que FALTAN."""
    from .cine import schema
    cap = schema.capabilities()
    cap["render_profiles"] = RENDER_PROFILES
    cap["system"] = _system_info()
    cap["legacy_engines"] = {"bioscene_0.1/2.0": "motor V6/V7 (compatible)", "mkr": "compilador de conocimiento V7",
                             "remaster": "remasterización de vídeos existentes"}
    if section:
        if section not in cap:
            raise OpError(f"sección '{section}' no existe ({sorted(cap)})")
        return {section: cap[section]}
    return cap


RENDER_PROFILES = {
    "preview": {"internal": [270, 480], "final": [540, 960], "fps": 15, "crf": 26, "audio": True,
                "use": "comprobar encuadres y ritmo en segundos"},
    "draft": {"internal": [540, 960], "final": [1080, 1920], "fps": 15, "crf": 22, "audio": True,
              "use": "revisión de movimiento y textos a resolución final"},
    "cinematic": {"internal": [540, 960], "final": [1080, 1920], "fps": 30, "crf": 16, "audio": True,
                  "use": "entrega (H.264 High, AAC 192 kbps, duración exacta)", "default": True},
}


def _world_list(world=None):
    from .cine.worlds import WORLDS
    if world and world not in WORLDS:
        raise OpError(f"mundo '{world}' no existe ({sorted(WORLDS)})")
    return {k: W for k, W in WORLDS.items() if not world or k == world}


def list_entities(world=None):
    return {k: {"title": W.title, "entities": W.entities} for k, W in _world_list(world).items()}


def list_mechanisms(world=None):
    from .cine.schema import FIDELITY, SIMULATION_PARAMS
    return {"worlds": {k: {"mechanisms": W.mechanisms, "routes": getattr(W, "routes", [])} for k, W in _world_list(world).items()},
            "fidelity": FIDELITY, "params": SIMULATION_PARAMS}


def list_materials():
    from .cine.materials import describe
    return {"materials": describe(),
            "note": "rampas de paleta cuantizadas con tramado anclado al mundo; luz clave, borde, oclusión y emisión por material"}


def list_cameras():
    from .cine.schema import capabilities
    c = capabilities()
    return {"camera": c["camera"], "transitions": c["transitions"],
            "example_shot": {"at": {"word": "mesenterio"}, "anchor": "dorsal_mesentery", "zoom": 2.6, "ease": "cine", "track_w": 0.6}}


def list_simulations():
    from .cine.schema import FIDELITY, SIMULATION_PARAMS
    return {"agent_simulation": {"model": "paseo aleatorio persistente (Ornstein-Uhlenbeck) + guía de contacto + quimiotaxis + "
                                          "confinamiento al corredor + repulsión + división conservativa + apoptosis",
                                 "classification": "aproximada", "params": SIMULATION_PARAMS, "deterministic": True},
            "fidelity": FIDELITY}


def create_project(title, subject="embriologia", unit="", episode=1, topic="", scenes=None, duration=60):
    """Esqueleto BioScene 2.1 (engine cine) validado. Las escenas las define el director (ChatGPT): este
    servidor NO inventa guion científico."""
    doc = {"bioscene": "2.1", "engine": "cine",
           "meta": {"series": subject, "unit": unit, "episode": int(episode), "topic": topic or title, "title": title, "lang": "es"},
           "output": {"internal": [540, 960], "duration": float(duration)},
           "narration": {"voice": "kokoro:em_alex", "speed": 1.0},
           "science": {"references": []}, "review": {"status": "pendiente"},
           "scenes": scenes or []}
    probs = []
    if scenes:
        from .cine.schema import validate
        probs = validate(doc)
    return {"project": doc, "valid": not probs and bool(scenes), "problems": probs or (["añade escenas"] if not scenes else [])}


def _set_path(doc, path, value, op):
    parts = [int(x) if x.isdigit() else x for x in str(path).strip("/").split("/") if x != ""]
    if not parts:
        raise OpError("ruta vacía")
    cur = doc
    for k in parts[:-1]:
        cur = cur[k]
    k = parts[-1]
    if op == "set":
        cur[k] = value
    elif op == "append":
        cur[k].append(value)
    elif op == "remove":
        del cur[k]
    elif op == "insert":
        cur.insert(int(k), value)
    else:
        raise OpError(f"operación '{op}' desconocida (set, append, insert, remove)")


def request_changes(project, changes):
    """Aplica cambios estructurados a un proyecto y lo revalida. changes = [{"op":"set|append|insert|remove",
    "path":"scenes/2/shots/0/zoom","value":3.0}, …]. No se ejecuta nada: sólo se editan datos."""
    doc = json.loads(json.dumps(_read_project(project)))
    if not isinstance(changes, list) or len(changes) > 200:
        raise OpError("changes debe ser una lista (≤ 200)")
    applied, errors = 0, []
    for i, c in enumerate(changes):
        try:
            _set_path(doc, c["path"], c.get("value"), c.get("op", "set")); applied += 1
        except (KeyError, IndexError, TypeError, ValueError, OpError) as e:
            errors.append(f"cambio {i} ({c.get('path')}): {e}")
    v = validate_project(doc)
    return {"project": doc, "applied": applied, "errors": errors, "valid": v["valid"] and not errors, "problems": v["problems"],
            "warnings": v.get("warnings", [])}


def inspect_scene(project, scene, times=None):
    """Inspección de una escena: mundo, entidades visibles (ids persistentes), agentes, cámara, mecanismos con
    tiempos resueltos y fotogramas PNG. Sirve para que el director compruebe lo que se verá."""
    kind, doc, _ = resolve(project)
    if doc.get("engine") != "cine":
        raise OpError("inspect_scene requiere un proyecto BioScene 2.1 (engine cine)")
    from .bioscene import estimate_timeline
    from .cine.episode import CineEpisode
    tl_p = OUTPUT / "api" / _slug(kind, doc) / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8")) if tl_p.exists() else estimate_timeline(doc)
    ids = [s["id"] for s in doc["scenes"]]
    k = ids.index(scene) if scene in ids else (int(scene) if str(scene).isdigit() else None)
    if k is None or not 0 <= k < len(ids):
        raise OpError(f"escena '{scene}' no existe ({ids})")
    ep = CineEpisode(doc, tl)
    st = ep.stl[k]; t0, t1 = st["start"], st["end"]
    times = [float(x) for x in (times or [t0 + (t1 - t0) * f for f in (0.1, 0.5, 0.9)])][:6]
    out = OUTPUT / "api" / _slug(kind, doc) / "inspect"; out.mkdir(parents=True, exist_ok=True)
    rows = []
    for t in times:
        img, low = ep.frame(t)
        p = out / f"{ids[k]}_{t:05.1f}.png"; img.save(p)
        rows.append({"t": round(t, 2), "png": _rel(p), "report": ep.entity_report(t, low)})
    W = ep.worlds[k]
    return {"scene": ids[k], "world": W.id, "start": round(t0, 2), "end": round(t1, 2),
            "timeline": "medido" if tl_p.exists() else "estimado",
            "mechanisms": [{x: m.get(x) for x in ("type", "route", "ligand", "receptor", "evidence", "count")} |
                           {"t0": round(m["_t0"], 2), "t1": round(m["_t1"], 2)} for m in W.mech],
            "camera_keys": ep.cams[k].keys if hasattr(ep.cams[k], "keys") else None, "samples": rows}


def render_sequence(project, scene=None, t0=None, t1=None, profile="draft"):
    """Clip MP4 corto (≤ 12 s) de una escena o intervalo, sin narración nueva (usa la medida si existe). Síncrono."""
    kind, doc, _ = resolve(project)
    if doc.get("engine") != "cine":
        raise OpError("render_sequence requiere un proyecto BioScene 2.1 (engine cine)")
    from .bioscene import estimate_timeline
    from .cine.episode import CineEpisode
    import subprocess
    prof = RENDER_PROFILES.get(profile) or RENDER_PROFILES["draft"]
    tl_p = OUTPUT / "api" / _slug(kind, doc) / "timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8")) if tl_p.exists() else estimate_timeline(doc)
    ep = CineEpisode(doc, tl)
    if scene is not None:
        ids = [s["id"] for s in doc["scenes"]]
        if scene not in ids:
            raise OpError(f"escena '{scene}' no existe ({ids})")
        st = ep.stl[ids.index(scene)]; a, b = st["start"], st["end"]
    else:
        a, b = float(t0 or 0), float(t1 if t1 is not None else (t0 or 0) + 6)
    b = min(b, a + 12.0, tl["duration"])
    fps = prof["fps"]; W, H = prof["final"]
    out = OUTPUT / "api" / _slug(kind, doc) / "secuencias"; out.mkdir(parents=True, exist_ok=True)
    mp4 = out / f"{scene or 'tramo'}_{a:05.1f}-{b:05.1f}_{profile}.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-",
           "-c:v", "libx264", "-preset", "medium", "-crf", str(prof["crf"]), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    import time as _t
    t_start = _t.time(); n = 0
    from PIL import Image
    for i in range(int((b - a) * fps)):
        img, _ = ep.frame(a + i / fps)
        if img.size != (W, H):
            img = img.resize((W, H), Image.NEAREST)
        p.stdin.write(img.convert("RGB").tobytes()); n += 1
    p.stdin.close(); p.wait()
    return {"mp4": _rel(mp4), "path": str(mp4), "seconds": [round(a, 2), round(b, 2)], "frames": n, "profile": profile,
            "render_seconds": round(_t.time() - t_start, 1), "timeline": "medido" if tl_p.exists() else "estimado"}


def get_quality_metrics(job_id=None, path=None):
    """Métricas objetivas del MP4 (SI/TI, nitidez, rejilla de píxel, colores, fotogramas repetidos, shimmer,
    bloqueo de compresión, estáticos, negros) + el informe QA del render."""
    from .cine.metrics import analyze
    if job_id:
        j = _load(job_id); outdir = Path(j["outdir"])
        mp4 = next((outdir / n for n in ("video.mp4", "preview.mp4") if (outdir / n).exists()), None)
        qa_p = outdir / "qa" / "qa_report.json"
    elif path:
        mp4 = (OUTPUT / path).resolve()
        if OUTPUT.resolve() not in mp4.parents:
            raise OpError("ruta fuera de output/")
        qa_p = None
    else:
        raise OpError("indica job_id o path")
    if not mp4 or not mp4.exists():
        raise OpError("no hay MP4")
    m = analyze(mp4, samples=10, windows=2); m.pop("per_sample", None); m["file"] = mp4.name
    if qa_p and qa_p.exists():
        rep = json.loads(qa_p.read_text(encoding="utf-8"))
        m["qa"] = {"passed": rep["passed"], "failed": [c["check"] for c in rep["checks"] if not c["pass"]]}
    m["note"] = "Métricas reproducibles; no sustituyen la revisión visual humana ni la aprobación médica."
    return m



# ============================================================================ V8.1 — motor 3D «cine3d» (plan de rodaje)
def _plan_slug(d):
    return "plan_" + "".join(c if c.isalnum() else "_" for c in str(d.get("title", "plan")))[:40]


def _plan(plan):
    d = _read_project(plan)
    if d.get("engine") != "cine3d":
        raise OpError("se esperaba un plan con engine='cine3d' (ver docs/v81/DIRECCION_3D.md)")
    return d


def get_capabilities_3d():
    """Biblioteca anatómica por escala (con fuentes/licencias/fidelidad), mecanismos, looks, tipos de plano,
    movimientos, transiciones, límites, contexto GL y escalas sin cobertura."""
    from .cine3d import library, director, mechanisms, looks, renderer
    return {"engine": "cine3d", "library": library.catalog(),
            "mechanisms": {k: {kk: vv for kk, vv in v.items() if kk != "fn"} for k, v in mechanisms.MECHANISMS.items()},
            "looks": sorted(looks.LOOKS), "materials": looks.NAMES,
            "shot_types": sorted(director.SHOT_TYPES), "camera_moves": sorted(director.MOVES), "eases": sorted(director.EASES),
            "transitions": sorted(director.TRANSITIONS), "limits": director.LIMITS, "gl": renderer.gl_thread(renderer.gl_info),
            "default_look": "atlas", "looks_detail": {k: {"title": v["title"], "desc": v["desc"]} for k, v in looks.LOOKS.items()},
            "rules": ["El plan no contiene código: sólo entidades, mecanismos y parámetros de las listas.",
                      "Lo que no existe se informa en missing_capabilities; no se sustituye por geometría genérica.",
                      "Declara 'time_note: tiempo comprimido' cuando el plano comprima la escala temporal biológica."]}


def validate_plan(plan):
    from .cine3d.director import validate, PlanError
    try:
        _, rep = validate(_plan(plan))
    except PlanError as e:
        return {"valid": False, "problems": [str(e)]}
    return {"valid": True, **rep}


def preview_plan(plan, times=None, look=None):
    from .cine3d.renderer import gl_thread
    return gl_thread(_preview_plan, plan, times, look)


def _preview_plan(plan, times=None, look=None):
    """Fotogramas PNG finales (con rótulos) en los tiempos pedidos (≤ 8). Síncrono; render interno sin supermuestreo."""
    from .cine3d.director import Director, PlanError
    from PIL import Image
    d = _plan(plan)
    try:
        D = Director(d, look=look, ss=1)
    except PlanError as e:
        raise OpError(str(e))
    _, T = D.timeline()
    times = [float(x) for x in (times or [T * (k + 0.5) / 4 for k in range(4)])][:8]
    out = OUTPUT / "api" / "cine3d" / _plan_slug(d) / "preview"; out.mkdir(parents=True, exist_ok=True)
    files = []
    for x in times:
        img, (i, sid) = D.frame(min(max(0.0, x), T - 1e-3))
        p = out / f"{D.plan['look']}_t{x:05.2f}.png"; Image.fromarray(img).save(p)
        files.append({"t": x, "shot": sid, "png": _rel(p), "path": str(p)})
    return {"frames": files, "report": D.report}


def _deliver_plan(d, m, preview=False):
    """Carpeta de entrega con los nombres estándar de storage.persist (video.mp4, narracion.mp3, subtitulos.srt,
    proyecto.json): el plan 3D se guarda en Drive con el MISMO mecanismo ya verificado que los episodios V7/V8."""
    import shutil
    from .audio import to_mp3
    e = Path(m["mp4"]).parent / f"entrega_{m['look']}"
    if e.exists():
        shutil.rmtree(e)
    e.mkdir(parents=True)
    shutil.copyfile(m["mp4"], e / ("preview.mp4" if preview else "video.mp4"))
    if m.get("srt"):
        shutil.copyfile(m["srt"], e / "subtitulos.srt")
    wav = Path(m["mp4"]).parent / f"voz_{m['look']}.wav"
    if m.get("narration") and wav.exists():
        to_mp3(wav, e / "narracion.mp3")
    (e / "proyecto.json").write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    return e


def render_plan(plan, look=None, profile="auto", t0=None, t1=None, persist=True, public_links=None):
    """Render del plan por fotogramas PNG reanudables (máster sin pérdida) + MP4 H.264 High (asíncrono → job_id).
    Perfiles (studio/hardware.py): auto (GPU real → gpu_cinematic; si no → cinematic) · preview · cinematic ·
    master4k · gpu_cinematic · gpu_master4k. Un perfil GPU sin GPU real se degrada a su equivalente CPU."""
    from .cine3d.director import render_plan as _rp, PlanError, validate
    from . import hardware
    d = _plan(plan)
    try:
        validate(d)
    except PlanError as e:
        raise OpError(str(e))
    try:
        name, prof, why = hardware.resolve(profile)
    except ValueError as e:
        raise OpError(str(e))
    out = OUTPUT / "api" / "cine3d" / _plan_slug(d)
    rng = (float(t0), float(t1)) if t0 is not None and t1 is not None else None

    def fn(log):
        from .cine3d.renderer import gl_thread
        log(f"perfil {name} ({why}): ss={prof['ss']} pasos={prof['steps']} ×{prof['upscale']}")
        m = gl_thread(_rp, d, out, look=look, ss=prof["ss"], fps=prof["fps"], upscale=prof["upscale"], crf=prof["crf"],
                      t_range=rng, log=log, steps=prof["steps"])
        m["mp4_url"] = _rel(m["mp4"]); m["profile"] = name; m["profile_reason"] = why
        if persist and rng is None:  # sólo piezas completas; un tramo t0/t1 es una prueba
            from . import storage
            try:
                e = _deliver_plan(d, m, preview=name == "preview")
                m["persistent"] = _persist_summary(storage.persist(e, doc=d, job={"id": None, "quality": name, "result": m},
                                                                   public_links=public_links, log=log))
            except Exception as ex:  # no bloquea la entrega local
                m["persistent"] = {"persistence": "error", "detail": str(ex)}; log(f"[drive] error: {ex}")
        return m
    return _start("render3d", fn, {"outdir": str(out), "quality": name})


def get_brand():
    """Identidad corporativa efectiva (brand.json + ajustes de la sesión), parámetros editables y caja de la marca
    de agua en 1080×1920."""
    from . import brand
    cfg = brand.config()
    return {"config": cfg, "editable": {k: (list(v) if isinstance(v, tuple) else "bool") for k, v in brand.EDITABLE.items()},
            "watermark_box_1080x1920": brand.watermark_layout(1080, 1920, cfg)["box"],
            "per_production": "un plan o proyecto puede llevar \"brand\": {\"watermark\": {...}, \"end_card\": {...}} "
                              "con los mismos parámetros; \"brand\": false la desactiva en un proyecto 2.5D"}


def set_brand(watermark=None, end_card=None, reset=False):
    """Cambia la marca para las próximas producciones de la sesión (posición, tamaño, opacidad, activar/desactivar,
    duración del cierre). No toca producciones ya renderizadas. reset=true vuelve a brand.json."""
    from . import brand
    if reset:
        return {"config": brand.reset_session()}
    ch = {k: v for k, v in (("watermark", watermark), ("end_card", end_card)) if v}
    try:
        return {"config": brand.set_session(ch)}
    except brand.BrandError as e:
        raise OpError(str(e))


def preview_brand(background=None, t_card=None, watermark=None, end_card=None, t_mark=None):
    """PNG 1080×1920 de verificación: marca de agua sobre el fondo corporativo o sobre un PNG de output/ y,
    con t_card (0–2 s), el cierre en ese instante. watermark/end_card: ajustes a probar sin guardarlos."""
    from . import brand
    try:
        cfg = brand.config({k: v for k, v in (("watermark", watermark), ("end_card", end_card)) if v} or None)
    except brand.BrandError as e:
        raise OpError(str(e))
    bg = None
    if background:
        bp = (ROOT / background).resolve() if not Path(background).is_absolute() else Path(background).resolve()
        if OUTPUT.resolve() not in bp.parents or bp.suffix.lower() != ".png" or not bp.exists():
            raise OpError("background: un PNG existente dentro de output/ (p. ej. el de preview_plan)")
        bg = bp
    out = OUTPUT / "api" / "marca"; out.mkdir(parents=True, exist_ok=True)
    tm = None if t_mark is None else min(10.0, max(0.0, float(t_mark)))
    p = out / (f"cierre_t{float(t_card):.2f}.png" if t_card is not None else
               (f"marca_t{tm:.2f}.png" if tm is not None else "marca_de_agua.png"))
    brand.preview(1080, 1920, bg, cfg, None if t_card is None else min(2.0, max(0.0, float(t_card))), t_mark=tm).save(p)
    return {"png": _rel(p), "path": str(p), "watermark_box": brand.watermark_layout(1080, 1920, cfg)["box"]}


def get_render_profiles():
    """Hardware detectado (OpenGL real o Mesa/CPU, NVIDIA, CPUs, RAM) y perfiles de render; «auto_profile» es el que
    usará render_plan con profile='auto'."""
    from . import hardware
    return hardware.summary()


def export_mesh(plan, scene, resolution=128):
    """Exporta una escena del plan como malla OBJ por material (marching cubes): Blender, visores web, impresión 3D."""
    from .cine3d.library import compose
    from .cine3d.renderer import export_obj
    import numpy as np
    d = _plan(plan)
    if scene not in d.get("scenes", {}):
        raise OpError(f"escena '{scene}' no existe")
    n = int(min(224, max(48, resolution)))
    root, A, _ = compose(d["scenes"][scene])
    pts = [v for v in A.values() if hasattr(v, "shape") and getattr(v, "shape", None) == (3,)]
    lo = (np.min(pts, 0) - 40).tolist() if pts else [-60, -60, -40]
    hi = (np.max(pts, 0) + 40).tolist() if pts else [60, 60, 40]
    out = OUTPUT / "api" / "cine3d" / "mallas"; out.mkdir(parents=True, exist_ok=True)
    p = out / f"{_plan_slug(d)}_{scene}.obj"
    from .cine3d.renderer import gl_thread
    info = gl_thread(export_obj, root, p, lo, hi, n)
    return {"obj": _rel(p), "path": str(p), "bytes": p.stat().st_size, **info, "bounds": [lo, hi]}


def drive_acceptance(phase="escribir"):
    """Prueba de aceptación REAL de Google Drive en dos fases (escribir → reiniciar Colab → recuperar).
    Sólo `accepted: true` en la fase «recuperar» certifica persistencia real."""
    from . import storage
    if phase not in ("escribir", "recuperar"):
        raise OpError("fase: escribir | recuperar")
    return storage.acceptance(phase)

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
    # ---- V8
    "get_capabilities": (get_capabilities, "Catálogo real del motor V8 (mundos, entidades, mecanismos, materiales, cámara, "
                         "fidelidad, perfiles, hardware) y lo que FALTA. Consúltalo antes de escribir un proyecto.",
                         {"section": "string"}),
    "list_entities": (list_entities, "Entidades anatómicas (ids de ancla) de cada mundo.", {"world": "string"}),
    "list_mechanisms": (list_mechanisms, "Mecanismos biológicos por mundo, rutas y su clasificación de fidelidad.", {"world": "string"}),
    "list_materials": (list_materials, "Materiales de píxel (rampa, difusa, translucidez, emisión).", {}),
    "list_cameras": (list_cameras, "Movimientos, easings, campos de plano y transiciones de cámara.", {}),
    "list_simulations": (list_simulations, "Modelo de simulación de agentes y parámetros.", {}),
    "create_project": (create_project, "Crea un esqueleto BioScene 2.1 (engine cine); las escenas las aporta el director.",
                       {"title": "string*", "subject": "string", "unit": "string", "episode": "number", "topic": "string",
                        "scenes": "scenes", "duration": "number"}),
    "request_changes": (request_changes, "Aplica cambios estructurados (set/append/insert/remove por ruta) y revalida.",
                        {"project": "object|string*", "changes": "changes*"}),
    "inspect_scene": (inspect_scene, "Fotogramas + entidades visibles, agentes, cámara y mecanismos de una escena.",
                      {"project": "object|string*", "scene": "string*", "times": "array"}),
    "render_sequence": (render_sequence, "Clip MP4 corto (≤ 12 s) de una escena o intervalo (perfil preview/draft/cinematic).",
                        {"project": "object|string*", "scene": "string", "t0": "number", "t1": "number", "profile": "string"}),
    "get_quality_metrics": (get_quality_metrics, "Métricas objetivas de calidad del MP4 de un trabajo.",
                            {"job_id": "string", "path": "string"}),
    "verify_persistence": (verify_persistence, "Re-verifica en la API de Drive (ID auténtico, SHA-256, permisos) una versión "
                           "guardada; sólo entonces hay enlace permanente.",
                           {"production_id": "string", "version": "string", "path": "string", "job_id": "string", "timeout": "number"}),
    # ---- V8.1 (motor 3D cine3d)
    "get_capabilities_3d": (get_capabilities_3d, "Catálogo del motor 3D: biblioteca anatómica por escala (fuente, licencia, fidelidad), "
                            "mecanismos, looks, tipos de plano, movimientos, transiciones, límites y escalas sin cobertura.", {}),
    "validate_plan": (validate_plan, "Valida un plan de rodaje 3D y devuelve las capacidades que faltan (nunca las sustituye).",
                      {"plan": "object|string*"}),
    "preview_plan": (preview_plan, "Fotogramas PNG con rótulos de un plan 3D en los tiempos indicados (≤ 8, síncrono).",
                     {"plan": "object|string*", "times": "array", "look": "string"}),
    "render_plan": (render_plan, "Renderiza un plan 3D (PNG máster reanudable + MP4 H.264) — asíncrono → job_id. "
                    "profile: auto (por defecto, según hardware) | preview | cinematic | master4k | gpu_cinematic | gpu_master4k; "
                    "t0/t1 para un tramo. Reanudable: los fotogramas ya hechos de cada plano se reutilizan. Con 'narration' "
                    "por plano añade voz Kokoro + subtítulos. Las piezas completas se guardan en Google Drive (persist).",
                    {"plan": "object|string*", "look": "string", "profile": "string", "t0": "number", "t1": "number",
                     "persist": "boolean", "public_links": "boolean"}),
    "export_mesh": (export_mesh, "Exporta una escena del plan como malla OBJ (Blender/visores web).",
                    {"plan": "object|string*", "scene": "string*", "resolution": "number"}),
    "get_brand": (get_brand, "Identidad corporativa BySP Studios: textos, colores, tipografías, marca de agua y cierre; "
                  "qué parámetros se pueden cambiar y con qué límites.", {}),
    "set_brand": (set_brand, "Cambia la marca de agua (enabled, position top_left|top_right|bottom_left|bottom_right, width, "
                  "max_height, opacity, márgenes, shadow, logo_plate) o el cierre (enabled, duration 1,5–2 s) para las "
                  "próximas producciones de la sesión; reset=true restaura brand.json.",
                  {"watermark": "object", "end_card": "object", "reset": "boolean"}),
    "preview_brand": (preview_brand, "PNG 1080×1920 para verificar la marca de agua (sobre un PNG de output/, p. ej. de preview_plan) "
                      "o el cierre en el instante t_card; t_mark = instante de la marca animada (0–3 s identidad completa, 3–4 s "
                      "transición, después 8BM); admite ajustes de prueba sin guardarlos.",
                      {"background": "string", "t_card": "number", "watermark": "object", "end_card": "object", "t_mark": "number"}),
    "get_render_profiles": (get_render_profiles, "Hardware detectado (GPU real o CPU) y perfiles de render disponibles; "
                            "indica el perfil que se usará con profile='auto'.", {}),
    "drive_acceptance": (drive_acceptance, "Prueba de aceptación real de Google Drive: fase 'escribir' y, tras reiniciar Colab, 'recuperar'.",
                         {"phase": "string"}),
}


def _editor(accion):
    from . import ia
    return lambda **k: ia.CANAL.pedir(accion, k)


def _registrar_editor():
    from .ia import ACCIONES
    OPS.update({"editor_" + k: (_editor(k), "Editor de vídeo abierto. " + d, dict(a)) for k, (d, a) in ACCIONES.items()})


_registrar_editor()


def _novela(nombre, *args):
    def f(**k):
        from . import novela
        try:
            if nombre == "guia": return {"guide": novela.GUIA}
            if nombre == "guardar":
                n = k["novel"]; n = novela.leer(n) if isinstance(n, str) else n
                return novela.guardar({**n, "id": k["novel_id"]} if k.get("novel_id") else n)
            if nombre == "listar": return {"novels": novela.listar()}
            if nombre == "abrir": novela.refrescar(k["novel_id"]); return novela.abrir(k["novel_id"])
            if nombre == "producir": return novela.producir(k["novel_id"], k["stage"])    # Kaggle solo si la persona ya indicó su usuario
        except (KeyError, TypeError, AttributeError) as e: raise OpError(f"novela no válida: {e}") from None
        except ValueError as e: raise OpError(str(e)) from None
    return f


OPS.update({
    "novel_guide": (_novela("guia"), "Cómo se escribe una novela para el estudio: formato JSON, estructura dramática y voces. Léelo antes de novel_save.", {}),
    "novel_save": (_novela("guardar"), "Guarda una novela y planifica sus planos. Con novel_id, sustituye la existente y conserva lo ya generado de los planos que no cambian.", {"novel": "object|string*", "novel_id": "string"}),
    "novel_list": (_novela("listar"), "Novelas guardadas y cuánto hay producido de cada una.", {}),
    "novel_get": (_novela("abrir"), "Una novela completa: texto, planos, etapas y trabajos en marcha.", {"novel_id": "string*"}),
    "novel_produce": (_novela("producir"), "Lanza una etapa, en este orden: voces, retratos, claves (imágenes de los planos), video, labios. Si la novela va por fases, la persona aprueba cada una en el editor. Imágenes y vídeo usan la cuota gratuita de Kaggle de la persona.", {"novel_id": "string*", "stage": "string*"}),
})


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
