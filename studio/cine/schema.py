"""BioScene 2.1 (engine = "cine"): esquema, validación y catálogo de capacidades del motor V8.

Reglas:
- Un documento es datos puros (JSON). No hay claves ejecutables, rutas de archivo ni expresiones.
- Cada mundo, mecanismo, ancla, material, movimiento de cámara y transición se comprueba contra el catálogo real
  del motor. Lo que no existe se informa como «capacidad faltante»: nunca se sustituye en silencio por un
  sprite genérico.
- Los mecanismos con base experimental limitada exigen el campo `evidence` (p. ej., «modelos animales»).
- Límites de recursos: tamaño del documento, nº de escenas, de rótulos, de agentes y de planos.
"""
from __future__ import annotations
import json
from .worlds import WORLDS
from .camera import EASES, MOVES
from .materials import MATERIALS
from . import VERSION

LIMITS = {"bytes": 400_000, "scenes": 40, "labels": 16, "shots": 24, "mechanisms": 16, "agents": 64,
          "narration_chars": 1200, "duration": 180}
TRANSITIONS = {"cut": "corte seco", "section": "plano de corte anatómico que barre el encuadre (cambio de orientación)",
               "dither": "fundido por tramado ordenado (sin mezcla de color, mantiene la paleta)"}
LABEL_STYLES = {"name", "process", "evidence", "alert"}
LABEL_SIDES = {"left", "right", "up", "down"}
EVIDENCE_REQUIRED = {"chemotaxis", "ligand_receptor"}
FIDELITY = {
    "migration": "aproximada: agentes con paseo aleatorio persistente, guía de contacto por el corredor tisular y quimiotaxis a un campo gaussiano analítico; parámetros cualitativos, no medidos",
    "chemotaxis": "aproximada: gradiente analítico, no difusión-reacción resuelta",
    "proliferation": "esquemática: división al alcanzar la diana, conserva el número de células (cada madre → 2 hijas)",
    "apoptosis": "esquemática: condensación, burbujas de membrana y fragmentación con tiempos ilustrativos",
    "folding": "esquemática: interpolación de puntos de control entre disco plano y embrión plegado (sin mecánica de tejidos)",
    "specification": "esquemática: cambio de estado visual de células del epiblasto posterior",
    "blood_flow": "esquemática: perfil laminar parabólico cualitativo",
    "ligand_receptor": "esquemática: receptores en la membrana que se iluminan al unirse ligando",
    "differentiation": "esquemática: cambio de morfología según el destino gonadal",
    "ectopic": "esquemática: posición de CGP extraviadas; origen tumoral en estudio",
}
SIMULATION_PARAMS = {
    "count": "nº de CGP (≤ 64)", "route": "ruta con nombre del mundo", "speed": "velocidad (µm esquemáticos/s)",
    "persistence": "persistencia de la dirección (0–1)", "chemo": "peso de la quimiotaxis (0–2)",
    "guidance": "peso de la guía de contacto (0–2)", "at/until": "tiempo: segundos, {'word':…}, {'sentence':…}, {'pct':…}, 'start', 'end'",
}


def capabilities():
    return {
        "engine": "cine", "version": VERSION, "bioscene": "2.1",
        "worlds": {k: W.describe() for k, W in WORLDS.items()},
        "materials": sorted(MATERIALS),
        "camera": {"eases": sorted(EASES), "moves": MOVES,
                   "shot_fields": ["at", "anchor | x,y", "dx", "dy", "zoom", "ease", "track_w (0–1 seguimiento amortiguado)", "track"],
                   "scene_fields": ["track (ancla seguida)", "handheld (amplitud de deriva, 0 = trípode)"]},
        "transitions": TRANSITIONS, "label_styles": sorted(LABEL_STYLES), "label_sides": sorted(LABEL_SIDES),
        "fidelity": FIDELITY, "simulation_params": SIMULATION_PARAMS, "limits": LIMITS,
        "render": {"internal": [540, 960], "final": [1080, 1920], "scale": "×2 vecino más cercano (píxel nítido)",
                   "text": "compuesto a resolución final, sin antialiasing", "fps": 30},
        "missing": [
            "mundos para órganos fuera de la embriología de las CGP (se añaden como clases World)",
            "difusión-reacción resuelta numéricamente (la quimiotaxis usa un campo analítico)",
            "mecánica de tejidos en el plegamiento (morfología interpolada)",
            "aceleración GPU del rasterizador (CPU/NumPy/OpenCV; ModernGL sólo si hay contexto GL)",
        ],
    }


def _time_ok(v):
    if v in ("start", "end") or isinstance(v, (int, float)):
        return True
    return isinstance(v, dict) and len(v) >= 1 and set(v) <= {"word", "sentence", "pct", "occurrence", "offset"}


def _walk(o, path, out, depth=0):
    if depth > 30:
        out.append("anidamiento excesivo"); return
    if isinstance(o, dict):
        for k, v in o.items():
            kl = str(k).lower()
            if kl in ("exec", "eval", "command", "cmd", "shell", "script", "import", "__class__", "python", "path", "file"):
                out.append(f"{path}/{k}: clave no permitida (los documentos son datos, no código ni rutas)")
            _walk(v, f"{path}/{k}", out, depth + 1)
    elif isinstance(o, list):
        if len(o) > 2000:
            out.append(f"{path}: lista demasiado larga")
        for i, v in enumerate(o[:2000]):
            _walk(v, f"{path}/{i}", out, depth + 1)
    elif isinstance(o, str):
        if len(o) > 4000:
            out.append(f"{path}: texto demasiado largo")


def validate(doc: dict) -> list[str]:
    """Problemas que impiden el render (lista vacía = válido)."""
    p = []
    try:
        size = len(json.dumps(doc, ensure_ascii=False).encode())
    except (TypeError, ValueError):
        return ["el documento no es JSON serializable"]
    if size > LIMITS["bytes"]:
        return [f"documento demasiado grande ({size} > {LIMITS['bytes']} bytes)"]
    _walk(doc, "", p)
    if str(doc.get("bioscene")) != "2.1":
        p.append("bioscene debe ser '2.1' para engine='cine'")
    if doc.get("engine") != "cine":
        p.append("engine debe ser 'cine'")
    for k in ("meta", "scenes"):
        if k not in doc:
            p.append(f"falta '{k}'")
    if p:
        return p
    meta = doc["meta"]
    if not meta.get("title"):
        p.append("meta.title vacío")
    if not (meta.get("series") or meta.get("subject")):
        p.append("meta.series (asignatura) vacío")
    out = doc.get("output", {})
    if out.get("duration") and not (5 <= float(out["duration"]) <= LIMITS["duration"]):
        p.append(f"output.duration fuera de rango (5–{LIMITS['duration']} s)")
    sc = doc["scenes"]
    if not isinstance(sc, list) or not sc:
        return p + ["scenes debe ser una lista no vacía"]
    if len(sc) > LIMITS["scenes"]:
        p.append(f"demasiadas escenas ({len(sc)} > {LIMITS['scenes']})")
    ids = set()
    for i, s in enumerate(sc):
        sid = s.get("id", f"#{i}")
        if sid in ids:
            p.append(f"escena {sid}: id duplicado")
        ids.add(sid)
        if not s.get("narration"):
            p.append(f"escena {sid}: sin narración")
        elif len(s["narration"]) > LIMITS["narration_chars"]:
            p.append(f"escena {sid}: narración demasiado larga")
        W = WORLDS.get(s.get("world"))
        if W is None:
            p.append(f"escena {sid}: capacidad faltante — mundo '{s.get('world')}' no existe (disponibles: {sorted(WORLDS)})")
            continue
        anchors = set(W.entities) | {"pgc", "kit", "scf", "pgc_stray"}
        if s.get("continue") and (i == 0 or sc[i - 1].get("world") != s.get("world")):
            p.append(f"escena {sid}: 'continue' exige que la escena anterior use el mismo mundo")
        tr = (s.get("transition") or {}).get("type", "dither") if isinstance(s.get("transition"), dict) else s.get("transition", "dither")
        if tr not in TRANSITIONS:
            p.append(f"escena {sid}: transición '{tr}' desconocida ({sorted(TRANSITIONS)})")
        mechs = s.get("mechanisms", [])
        if len(mechs) > LIMITS["mechanisms"]:
            p.append(f"escena {sid}: demasiados mecanismos")
        for m in mechs:
            t = m.get("type")
            if t not in W.mechanisms:
                p.append(f"escena {sid}: capacidad faltante — el mundo '{W.id}' no implementa el mecanismo '{t}' "
                         f"(implementados: {sorted(W.mechanisms)})")
            if t in EVIDENCE_REQUIRED and not m.get("evidence") and not any(
                    x.get("evidence") for x in mechs if x.get("ligand") == m.get("ligand")):
                p.append(f"escena {sid}: el mecanismo '{t}' requiere 'evidence' (nivel de evidencia explícito)")
            if int(m.get("count", 0)) > LIMITS["agents"]:
                p.append(f"escena {sid}: count {m['count']} > {LIMITS['agents']} agentes")
            for k in ("at", "until"):
                if k in m and not _time_ok(m[k]):
                    p.append(f"escena {sid}: mecanismo {t}.{k} con referencia temporal inválida")
            if t == "migration" and m.get("route") and m["route"] not in getattr(W, "routes", []):
                p.append(f"escena {sid}: ruta de migración '{m['route']}' no declarada por '{W.id}'")
        shots = s.get("shots", [])
        if len(shots) > LIMITS["shots"]:
            p.append(f"escena {sid}: demasiados planos")
        for sh in shots:
            if "anchor" in sh and sh["anchor"] not in anchors:
                p.append(f"escena {sid}: plano con ancla inexistente '{sh['anchor']}'")
            if sh.get("ease", "cine") not in EASES:
                p.append(f"escena {sid}: easing '{sh.get('ease')}' desconocido ({sorted(EASES)})")
            z = float(sh.get("zoom", 1.0))
            if not 0.3 <= z <= 12:
                p.append(f"escena {sid}: zoom {z} fuera de rango (0.3–12)")
            if not _time_ok(sh.get("at", "start")):
                p.append(f"escena {sid}: plano con 'at' inválido")
        if s.get("track") and s["track"] not in anchors:
            p.append(f"escena {sid}: track sobre ancla inexistente '{s['track']}'")
        labels = s.get("labels", [])
        if len(labels) > LIMITS["labels"]:
            p.append(f"escena {sid}: demasiados rótulos")
        for lb in labels:
            if not lb.get("text") or len(lb["text"]) > 48:
                p.append(f"escena {sid}: rótulo vacío o > 48 caracteres")
            if lb.get("anchor") not in anchors:
                p.append(f"escena {sid}: rótulo '{lb.get('text')}' con ancla inexistente '{lb.get('anchor')}'")
            if lb.get("style", "name") not in LABEL_STYLES:
                p.append(f"escena {sid}: estilo de rótulo '{lb.get('style')}' desconocido")
            if lb.get("side", "right") not in LABEL_SIDES:
                p.append(f"escena {sid}: lado de rótulo '{lb.get('side')}' desconocido")
    return p


def warnings(doc: dict) -> list[str]:
    """Advertencias no bloqueantes: fidelidad, revisión, coherencia."""
    w = []
    if (doc.get("review") or {}).get("status") != "aprobado":
        w.append("guion no aprobado por el médico responsable: no publicar")
    seen = set()
    for s in doc.get("scenes", []):
        for m in s.get("mechanisms", []):
            t = m.get("type")
            if t in FIDELITY and t not in seen:
                seen.add(t); w.append(f"{t}: {FIDELITY[t]}")
    if not (doc.get("science") or {}).get("references"):
        w.append("sin referencias declaradas en science.references")
    return w


def fidelity_report(doc: dict) -> dict:
    """Clasificación explícita de cada mecanismo usado: fisicamente basada / aproximada / esquemática."""
    out = {}
    for s in doc.get("scenes", []):
        for m in s.get("mechanisms", []):
            t = m.get("type"); txt = FIDELITY.get(t, "no clasificado")
            out.setdefault(t, {"class": txt.split(":")[0], "detail": txt, "scenes": []})["scenes"].append(s.get("id"))
    return out
