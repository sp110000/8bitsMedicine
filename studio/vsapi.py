"""Rutas /api/vs/* de VideoScope Studio (las llama server.py ya autenticadas)."""
from __future__ import annotations
import re
import uuid

from .config import OUTPUT


def get(ruta, q):
    if ruta == "status":
        from .perfiles import detectar
        return detectar()
    if ruta == "voices":
        from .interpretacion import EMOCIONES, disponibilidad
        from .tts import DEFAULT_VOICE
        return {"default": DEFAULT_VOICE, "voices": disponibilidad(), "emotions": {k: v["label"] for k, v in EMOCIONES.items()}}
    if ruta == "models":
        from .generation.registro import MODELOS, elegir
        from .perfiles import detectar
        if "task" in q:
            h = detectar(); return {"models": elegir(q["task"], h["vram_gb"], h["ram_gb"], q.get("all") != "1")}
        return {"models": [{"id": k, **v} for k, v in MODELOS.items()]}
    if ruta == "jobs":
        return {"jobs": trabajos()}
    if ruta == "ai":
        from . import ia
        return ia.estado()
    if ruta == "actors":
        from . import actores
        return {"actors": actores.listar()}
    m = re.fullmatch(r"actors/(act_[0-9a-f]{12})/([0-9a-f]{10}\.jpg)", ruta)
    if m:
        from . import actores
        return actores.imagen(m[1], m[2])
    if ruta.startswith("novels"):
        from . import novela
        if ruta == "novels": return {"novels": novela.listar(), "guide": novela.GUIA}
        m = re.fullmatch(r"novels/(nov_[0-9a-f]{12})(?:/(state|project|short|image/([a-z0-9_]+)))?", ruta)
        if m:
            if m[3]: return novela.imagen(m[1], m[3])
            return {None: novela.abrir, "state": novela.refrescar, "project": novela.montar, "short": lambda i: novela.montar(i, True)}[m[2]](m[1])
    raise LookupError(ruta)


def trabajos(n=12):
    """Últimas producciones del motor, las pida quien las pida: agente por MCP o persona desde la interfaz."""
    import json
    from urllib.parse import quote
    from .ops import JOBS_DIR
    from .server import JOBS
    out = []
    for p in sorted(JOBS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True)[:40] if JOBS_DIR.exists() else []:
        try: out.append(json.loads(p.read_text(encoding="utf-8")))
        except (OSError, ValueError): continue                    # se está escribiendo en este instante
    vistos = {j.get("id") for j in out}; out += [j for j in list(JOBS.values()) if j["id"] not in vistos]; r = []
    for j in sorted(out, key=lambda j: j.get("created") or 0, reverse=True)[:n]:
        res = j.get("result") if isinstance(j.get("result"), dict) else {}; mp4 = res.get("mp4"); base = OUTPUT.resolve()
        if j.get("status") == "done" and not str(mp4 or "").startswith("/out/"):
            c = [x for x in ([OUTPUT / str(mp4)] if mp4 else []) + sorted(_carpeta(j).glob("*.mp4")) if x.is_file() and base in x.resolve().parents] if _carpeta(j) else []
            mp4 = "/out/" + quote(c[0].resolve().relative_to(base).as_posix()) if c else None
        pasos = j.get("progress") or j.get("log") or []
        r.append({"id": j.get("id"), "kind": j.get("kind") or "render", "name": str(j.get("title") or (_carpeta(j).name if _carpeta(j) else "") or j.get("id"))[:80], "status": j.get("status"),
                  "step": str(pasos[-1])[:200] if pasos else "", "error": str(j.get("error") or "")[:300], "created": j.get("created"), "video": mp4 if j.get("status") == "done" else None})
    return r


def _carpeta(j):
    from pathlib import Path
    return Path(j["outdir"]) if j.get("outdir") else None


def post(ruta, d, url):
    if ruta == "perform":
        from .audio import write_wav
        from .interpretacion import interpretar
        r = interpretar(str(d["text"]), d.get("voice", "kokoro:em_alex"), float(d.get("speed", 1)), d.get("emotion", "neutral"),
                        float(d.get("intensity", 1)), bool(d.get("breaths", False)))
        c = OUTPUT / "_say"; c.mkdir(parents=True, exist_ok=True)
        w = write_wav(c / f"{uuid.uuid4().hex[:8]}.wav", r.pop("audio"))
        return {**r, "wav": url(w)}
    if ruta == "export/start":
        from .exportacion import abrir
        e = abrir(d); return {"id": e.id, "frame_bytes": e.bytes_cuadro}
    m = re.fullmatch(r"export/([0-9a-f]{12})/(finish|cancel)", ruta)
    if m:
        from .exportacion import SESIONES, sesion
        if m[2] == "cancel":
            e = SESIONES.get(m[1])
            if e:
                e.cancelar()
            return {"cancelled": True}
        r = sesion(m[1]).terminar(); return {"url": url(r["file"]), "name": r["file"].name, "report": r["report"]}
    if ruta.startswith(("ai/", "canal/")):
        from . import ia
        if ruta == "ai/connect": return ia.conectar(d)
        if ruta == "ai/ask": return ia.preguntar(d)
        if ruta == "ai/forget": return ia.olvidar()
        if ruta == "canal/next": return ia.CANAL.siguiente(str(d["editor"])[:64])
        if ruta == "canal/result": return ia.CANAL.resultado(str(d["editor"])[:64], str(d["id"]), d.get("data"), d.get("error"))
        if ruta == "canal/close": return ia.CANAL.cerrar(str(d["editor"])[:64])
    if ruta.startswith("novels/"):
        from . import novela
        op = ruta[7:]
        if op == "save": return novela.guardar(d["novel"])
        if op == "import": return novela.guardar(novela.leer(str(d["text"])))
        if op == "write": return novela.guardar(novela.escribir(d["idea"], d.get("minutes", 3)))
        if op == "take": return novela.elegir(d["id"], str(d["shot"]), str(d["take"]))
        if op == "produce": return novela.producir(d["id"], d["stage"], d.get("user"), d.get("shots"))
        if op == "approve": return novela.aprobar(d["id"], str(d["phase"]), d.get("ok") is not False)
        if op == "cancel": return novela.cancelar(d["id"])
        if op == "delete": return novela.borrar(d["id"])
    if ruta.startswith("actors/"):
        from . import actores
        op = ruta[7:]
        if op == "save": return actores.guardar(d)
        if op == "reference": return actores.referencia(d["id"], d["data"])
        if op == "use": return actores.usar(d["id"], d["project"])
        if op == "delete": return actores.borrar(d["id"])
    raise LookupError(ruta)
