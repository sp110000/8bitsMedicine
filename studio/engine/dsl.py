"""BioScene DSL — lenguaje declarativo de escenas médicas (versión 0.1).

Un archivo BioScene (JSON) describe mundos biológicos, estructuras anatómicas,
entidades, comportamientos, cámaras, etiquetas y narración. El motor lo valida
contra un JSON Schema versionado y lo convierte en video.

Referencias temporales (relativas al inicio de la escena):
  2.5                          segundos
  "start" | "end"              bordes de la escena
  {"pct": 0.5}                 fracción de la escena
  {"sentence": 1, "edge": "start"|"end", "offset": 0.2}
  {"word": "alantoides", "nth": 0, "offset": -0.1}   ← alineación por palabras
Referencias espaciales:
  "emb.pgc_zone"   anclaje de una estructura   ·   "@pgc"  centroide de un grupo
  [x, y]           coordenadas de mundo
"""
from __future__ import annotations
import json
from pathlib import Path

VERSION = "2.0"
SUPPORTED = {"0.1", "2.0"}
LIMITS = {"scenes": 40, "structures": 60, "labels": 60, "events": 80, "bytes": 2_000_000, "duration": 600}

_TIME = {"oneOf": [
    {"type": "number"},
    {"enum": ["start", "end"]},
    {"type": "object", "properties": {"pct": {"type": "number"}}, "required": ["pct"]},
    {"type": "object", "properties": {"sentence": {"type": "integer", "minimum": 0},
                                      "edge": {"enum": ["start", "end"]}, "offset": {"type": "number"}},
     "required": ["sentence"]},
    {"type": "object", "properties": {"word": {"type": "string"}, "nth": {"type": "integer"},
                                      "offset": {"type": "number"}}, "required": ["word"]},
]}
_REF = {"oneOf": [{"type": "string"}, {"type": "array", "items": {"type": "number"}, "minItems": 2, "maxItems": 2}]}

SCHEMA = {
    "$schema": "https://json-schema.org/draft/2020-12/schema",
    "title": "BioScene", "type": "object",
    "required": ["bioscene", "meta", "worlds", "scenes"],
    "properties": {
        "bioscene": {"type": "string"},
        "meta": {"type": "object", "required": ["series", "episode", "topic"], "properties": {
            "series": {"type": "string"}, "unit": {"type": "string"}, "episode": {"type": "integer"},
            "topic": {"type": "string"}, "title": {"type": "string"}, "lang": {"type": "string"}}},
        "science": {"type": "object", "properties": {
            "objective": {"type": "string"}, "audience": {"type": "string"}, "mechanism": {"type": "string"},
            "claims": {"type": "array", "items": {"type": "object", "required": ["text", "evidence"], "properties": {
                "text": {"type": "string"}, "evidence": {"enum": ["humano", "primate", "animal", "experimental", "consenso", "hipótesis"]},
                "refs": {"type": "array", "items": {"type": "string"}}}}},
            "simplifications": {"type": "array", "items": {"type": "string"}},
            "references": {"type": "array", "items": {"type": "object", "required": ["id", "cite"]}},
            "structures": {"type": "array", "items": {"type": "string"}},
            "sequence": {"type": "array", "items": {"type": "string"}},
            "clinical": {"type": "string"}}},
        "review": {"type": "object", "properties": {
            "status": {"enum": ["borrador", "pendiente", "aprobado", "rechazado"]},
            "approved_by": {"type": ["string", "null"]}, "date": {"type": ["string", "null"]},
            "notes": {"type": "array"}}},
        "output": {"type": "object", "properties": {
            "duration": {"type": "number", "minimum": 5, "maximum": 600}, "fps": {"type": "integer"},
            "pixel_scale": {"type": "integer", "minimum": 1, "maximum": 8},
            "internal": {"enum": [[270, 480], [360, 640], [540, 960]]}}},
        "narration": {"type": "object", "properties": {
            "voice": {"type": "string"}, "speed": {"type": "number", "minimum": 0.7, "maximum": 1.3},
            "max_speed": {"type": "number", "minimum": 0.8, "maximum": 1.3},
            "align": {"enum": ["auto", "whisper", "estimate"]}}},
        "worlds": {"type": "object", "additionalProperties": {"type": "object", "required": ["structures"], "properties": {
            "background": {"type": "object"},
            "structures": {"type": "array", "items": {"type": "object", "required": ["id", "type"], "properties": {
                "id": {"type": "string"}, "type": {"type": "string"}, "layer": {"type": "integer", "minimum": 1, "maximum": 11},
                "depth": {"type": "number"}}}}}}},
        "scenes": {"type": "array", "minItems": 1, "items": {"type": "object", "required": ["id", "world", "narration"], "properties": {
            "id": {"type": "string"}, "world": {"type": "string"}, "narration": {"type": "string"},
            "hud": {"type": "object", "properties": {"stage": {"type": "string"}, "scale": {"type": "string"}}},
            "transition": {"type": "object", "properties": {"type": {"enum": ["cut", "dither", "section", "iris"]},
                                                            "duration": {"type": "number"}}},
            "set": {"type": "object"},
            "camera": {"type": "array", "items": {"type": "object", "required": ["at"], "properties": {
                "at": _TIME, "x": {"type": "number"}, "y": {"type": "number"}, "target": _REF, "zoom": {"type": "number", "exclusiveMinimum": 0},
                "ease": {"enum": ["inout", "in", "out", "linear"]}, "follow": {"type": "string"}, "focus": {"type": "number"}}}},
            "animate": {"type": "array", "items": {"type": "object", "required": ["structure", "param", "to"], "properties": {
                "structure": {"type": "string"}, "param": {"type": "string"}, "from": {}, "to": {},
                "start": _TIME, "end": _TIME, "ease": {"type": "string"}}}},
            "entities": {"type": "array", "items": {"type": "object", "required": ["id"], "properties": {
                "id": {"type": "string"}, "type": {"type": "string"}, "count": {"type": "integer", "minimum": 1, "maximum": 400},
                "at": _REF, "spread": {"type": "number"}, "r": {"type": "number"}, "seed": {"type": "integer"},
                "from_previous": {"type": "boolean"}, "appear": _TIME, "state": {"type": "object"}}}},
            "events": {"type": "array", "items": {"type": "object", "required": ["at", "group", "do"], "properties": {
                "at": _TIME, "group": {"type": "string"}, "do": {"type": "string"},
                "subset": {"type": "array", "items": {"type": "integer"}}}}},
            "fields": {"type": "array", "items": {"type": "object", "required": ["source"], "properties": {
                "source": _REF, "rate": {"type": "number"}, "life": {"type": "number"}, "start": _TIME, "end": _TIME,
                "bind_to": {"type": "string"}}}},
            "labels": {"type": "array", "items": {"type": "object", "required": ["text", "anchor"], "properties": {
                "text": {"type": "string", "maxLength": 40}, "anchor": _REF, "at": _TIME, "until": _TIME,
                "text_from": {"type": "string", "pattern": "^[A-Za-z0-9_]+\\.[a-z_]+$"}, "entity": {"type": "string"},
                "side": {"enum": ["left", "right", "up", "down"]}, "style": {"enum": ["name", "evidence", "process", "alert", "readout"]}}}},
            "camera_drift": {"type": "number", "minimum": 0, "maximum": 0.3},
        }}},
    },
}

BEHAVIOR_NAMES = {"attach", "rest", "follow_path", "chemotaxis", "divide", "differentiate", "apoptosis", "bind"}


class BioSceneError(ValueError):
    pass


def migrate(doc: dict) -> dict:
    """Compatibilidad: convierte documentos 0.1 a 2.0 (superset; sin pérdida)."""
    if str(doc.get("bioscene")) == "0.1":
        doc = json.loads(json.dumps(doc)); doc["bioscene"] = "2.0"
        doc.setdefault("output", {}).setdefault("internal", [360, 640])
        doc.setdefault("meta", {})["migrated_from"] = "0.1"
    return doc


def _limits(doc):
    p = []
    try:
        size = len(json.dumps(doc, ensure_ascii=False).encode())
    except (TypeError, ValueError):
        return ["el documento no es JSON serializable"]
    if size > LIMITS["bytes"]:
        p.append(f"documento demasiado grande ({size} bytes > {LIMITS['bytes']})")
    sc = doc.get("scenes", []) if isinstance(doc.get("scenes"), list) else []
    if len(sc) > LIMITS["scenes"]:
        p.append(f"demasiadas escenas ({len(sc)} > {LIMITS['scenes']})")
    for s in sc:
        if isinstance(s, dict):
            for k in ("labels", "events"):
                if len(s.get(k, [])) > LIMITS[k]:
                    p.append(f"escena {s.get('id')}: demasiados {k}")
    def walk(o, path="", depth=0):  # sin rutas de archivo ni claves ejecutables
        if depth > 40:
            p.append("anidamiento excesivo"); return
        if isinstance(o, dict):
            for k, v in o.items():
                if k in ("image", "file", "path_file", "exec", "command", "script", "__import__"):
                    p.append(f"{path}/{k}: clave no permitida en BioScene (no se aceptan archivos ni código)")
                walk(v, f"{path}/{k}", depth + 1)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}/{i}", depth + 1)
    walk(doc)
    return p


def validate(doc: dict) -> list[str]:
    """Devuelve la lista de problemas (vacía si el documento es válido)."""
    if isinstance(doc, dict) and doc.get("engine") == "cine":  # V8: BioScene 2.1 del motor cinematográfico
        from ..cine.schema import validate as cine_validate
        return cine_validate(doc)
    problems = _limits(doc)
    if problems:
        return problems
    v = str(doc.get("bioscene", ""))
    if v not in SUPPORTED:
        problems.append(f"versión BioScene '{v}' no soportada (soportadas: {sorted(SUPPORTED)})")
    try:
        import jsonschema
        for e in sorted(jsonschema.Draft202012Validator(SCHEMA).iter_errors(doc), key=lambda e: list(e.path)):
            problems.append(f"{'/'.join(map(str, e.path)) or '(raíz)'}: {e.message[:160]}")
    except ImportError:  # validación mínima sin dependencia
        for k in SCHEMA["required"]:
            if k not in doc:
                problems.append(f"falta '{k}'")
    if problems:
        return problems
    from .components import REGISTRY, ENTITY_TYPES
    for wid, w in doc["worlds"].items():
        for s in w["structures"]:
            if s["type"] not in REGISTRY:
                problems.append(f"mundo {wid}: estructura '{s['type']}' desconocida (disponibles: {sorted(REGISTRY)})")
    ids = {wid: {s["id"] for s in w["structures"]} for wid, w in doc["worlds"].items()}
    for i, sc in enumerate(doc["scenes"]):
        if sc["world"] not in doc["worlds"]:
            problems.append(f"escena {sc['id']}: mundo '{sc['world']}' no definido"); continue
        groups = {e["id"] for e in sc.get("entities", [])}
        for e in sc.get("entities", []):
            if not e.get("from_previous") and e.get("type") not in ENTITY_TYPES:
                problems.append(f"escena {sc['id']}: tipo de entidad '{e.get('type')}' desconocido")
            if e.get("from_previous") and i == 0:
                problems.append(f"escena {sc['id']}: from_previous en la primera escena")
        for ev in sc.get("events", []):
            if ev["do"] not in BEHAVIOR_NAMES:
                problems.append(f"escena {sc['id']}: comportamiento '{ev['do']}' desconocido ({sorted(BEHAVIOR_NAMES)})")
            if ev["group"] not in groups:
                problems.append(f"escena {sc['id']}: grupo '{ev['group']}' no declarado en entities")
        for a in sc.get("animate", []):
            if a["structure"] not in ids[sc["world"]]:
                problems.append(f"escena {sc['id']}: animate sobre estructura inexistente '{a['structure']}'")
        for lb in sc.get("labels", []):
            ref = lb["anchor"]
            if isinstance(ref, str) and not ref.startswith("@") and ref.split(".")[0] not in ids[sc["world"]]:
                problems.append(f"escena {sc['id']}: etiqueta '{lb['text']}' ancla a estructura inexistente '{ref}'")
    return problems


def load(path) -> dict:
    raw = json.loads(Path(path).read_text(encoding="utf-8"))
    doc = raw if isinstance(raw, dict) and raw.get("engine") == "cine" else migrate(raw)
    probs = validate(doc)
    if probs:
        raise BioSceneError("BioScene inválido:\n  - " + "\n  - ".join(probs))
    return doc


def resolve_time(spec, scene_tl: dict, default=0.0) -> float:
    """Convierte una referencia temporal en segundos absolutos del video."""
    s0, s1 = scene_tl["start"], scene_tl["end"]
    if spec is None:
        return s0 + default
    if isinstance(spec, (int, float)):
        return s0 + float(spec)
    if spec == "start":
        return s0
    if spec == "end":
        return s1
    if "pct" in spec:
        return s0 + (s1 - s0) * spec["pct"]
    sents = scene_tl["sentences"]
    if "sentence" in spec:
        k = min(spec["sentence"], len(sents) - 1)
        base = sents[k]["end" if spec.get("edge") == "end" else "start"]
        return base + spec.get("offset", 0.0)
    if "word" in spec:
        target = _norm(spec["word"]); nth = spec.get("nth", 0)
        for s in sents:
            for w in s.get("words", []):
                if _norm(w["w"]).startswith(target):
                    if nth == 0:
                        return w["start"] + spec.get("offset", 0.0)
                    nth -= 1
        raise BioSceneError(f"palabra '{spec['word']}' no encontrada en la narración de la escena")
    raise BioSceneError(f"referencia temporal no válida: {spec}")


def _norm(w):
    import unicodedata, re
    w = unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", w)
