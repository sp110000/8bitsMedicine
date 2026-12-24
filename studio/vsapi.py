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
    raise LookupError(ruta)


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
    if ruta.startswith("actors/"):
        from . import actores
        op = ruta[7:]
        if op == "save": return actores.guardar(d)
        if op == "reference": return actores.referencia(d["id"], d["data"])
        if op == "use": return actores.usar(d["id"], d["project"])
        if op == "delete": return actores.borrar(d["id"])
    raise LookupError(ruta)
