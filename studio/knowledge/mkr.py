"""MKR — Medical Knowledge Representation (v1.0).

Representación semántica *educativa* de un mecanismo médico: entidades,
relaciones (espaciales, causales, temporales), estados, eventos, escalas,
afirmaciones con nivel de evidencia, incertidumbres y simplificaciones.
NO es un modelo matemático ni predictivo: describe qué se explica y cómo se
justifica, para que el compilador lo convierta en escenas.

Estructura mínima:
{
  "mkr": "1.0",
  "episode": {series, unit, number, title, topic, audience, objectives[], prerequisites[], duration, version},
  "entities": [{"id": "8bm:..."} | {"id": "local:...", "is_a": "8bm:...", "label": ...}],
  "relations": [{"s", "p", "o", "claims": [...]}],
  "claims": [{"id", "text", "evidence": humano|primate|animal|experimental|consenso|hipótesis, "refs": [], "uncertainty"}],
  "references": [{"id", "cite", "type": libro|artículo, "year", "doi"?, "verify": bool}],
  "simplifications": [{"id", "text"}],
  "mechanism": [beat, ...],   ← secuencia temporal; cada beat = una escena
  "narration": {voice, speed, max_speed},
  "review": {status, approved_by, date}
}
beat = {"id", "setting": escenario, "scale", "stage", "narration", "claims": [...],
        "focus": ancla, "actors": [...], "events": [...], "states": {...}, "outcome": "...",
        "direction": {opcional: transición, cámara manual}}
"""
from __future__ import annotations
import json
import re
from pathlib import Path

VERSION = "1.0"
EVIDENCE = {"humano", "primate", "animal", "experimental", "consenso", "hipótesis"}
HEDGES = ("se estudia", "en estudio", "modelos", "animales", "ratón", "primates", "se propone", "propuesto", "puede",
          "pueden", "suelen", "apunta", "probablemente", "se ha", "hipótesis", "no está", "aún")

SCHEMA = {
    "type": "object", "required": ["mkr", "episode", "mechanism", "claims", "references"],
    "properties": {
        "mkr": {"const": VERSION},
        "episode": {"type": "object", "required": ["series", "number", "title", "topic"], "properties": {
            "series": {"type": "string"}, "unit": {"type": "string"}, "number": {"type": "integer", "minimum": 1},
            "title": {"type": "string"}, "topic": {"type": "string"}, "duration": {"type": "number", "minimum": 10, "maximum": 300},
            "objectives": {"type": "array", "items": {"type": "string"}}, "prerequisites": {"type": "array"}}},
        "claims": {"type": "array", "items": {"type": "object", "required": ["id", "text", "evidence"], "properties": {
            "evidence": {"enum": sorted(EVIDENCE)}, "refs": {"type": "array", "items": {"type": "string"}}}}},
        "references": {"type": "array", "items": {"type": "object", "required": ["id", "cite"]}},
        "mechanism": {"type": "array", "minItems": 1, "maxItems": 30, "items": {"type": "object",
            "required": ["id", "setting", "narration"], "properties": {
                "narration": {"type": "string", "maxLength": 600},
                "events": {"type": "array", "maxItems": 40},
                "actors": {"type": "array", "maxItems": 20}}}},
    },
}


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(doc, graph=None, scenarios=None):
    probs = []
    try:
        import jsonschema
        for e in jsonschema.Draft202012Validator(SCHEMA).iter_errors(doc):
            probs.append(f"{'/'.join(map(str, e.path)) or '(raíz)'}: {e.message[:160]}")
    except ImportError:
        pass
    if probs:
        return probs
    from .graph import Graph
    graph = graph or Graph.load()
    scenarios = scenarios or load_scenarios()
    claims = {c["id"] for c in doc["claims"]}
    for ent in doc.get("entities", []):
        if ent["id"].startswith("8bm:") and ent["id"] not in graph.entities:
            probs.append(f"entidad {ent['id']} no existe en el grafo (añádela a data/kg/entities.json)")
    for b in doc["mechanism"]:
        if b["setting"] not in scenarios:
            probs.append(f"beat {b['id']}: escenario '{b['setting']}' desconocido ({sorted(scenarios)})")
        for c in b.get("claims", []):
            if c not in claims:
                probs.append(f"beat {b['id']}: afirmación '{c}' no definida")
        from .events import EVENTS
        for ev in b.get("events", []):
            if ev.get("type") not in EVENTS:
                probs.append(f"beat {b['id']}: evento '{ev.get('type')}' desconocido ({sorted(EVENTS)})")
    return probs


def load_scenarios():
    from ..config import ROOT
    return json.loads((ROOT / "data" / "scenarios.json").read_text(encoding="utf-8"))["scenarios"]


def science_report(doc):
    """Trazabilidad científica: cada frase narrada ↔ afirmaciones ↔ referencias.
    Marca: afirmaciones sin referencias, referencias inexistentes o por verificar,
    frases sin afirmación asociada, y frases asertivas apoyadas sólo en evidencia
    animal/primate o en hipótesis (posible sobreafirmación)."""
    from ..textnorm import split_sentences
    refs = {r["id"]: r for r in doc["references"]}
    claims = {c["id"]: c for c in doc["claims"]}
    flags, trace = [], []
    for c in doc["claims"]:
        if not c.get("refs"):
            flags.append({"level": "error", "where": c["id"], "msg": "afirmación sin referencia"})
        for r in c.get("refs", []):
            if r not in refs:
                flags.append({"level": "error", "where": c["id"], "msg": f"referencia '{r}' inexistente"})
    for r in doc["references"]:
        if r.get("verify", True):
            flags.append({"level": "aviso", "where": r["id"], "msg": "referencia pendiente de verificación humana (posible cita de memoria)"})
    used = set()
    for b in doc["mechanism"]:
        cl = [claims[c] for c in b.get("claims", []) if c in claims]
        used.update(c["id"] for c in cl)
        for sent in split_sentences(b["narration"]):
            entry = {"beat": b["id"], "sentence": sent, "claims": [c["id"] for c in cl],
                     "evidence": sorted({c["evidence"] for c in cl})}
            trace.append(entry)
            if not cl:
                flags.append({"level": "error", "where": b["id"], "msg": f"frase sin afirmación respaldada: «{sent}»"})
            weak = [c for c in cl if c["evidence"] in ("animal", "primate", "hipótesis", "experimental")]
            if weak and len(weak) == len(cl) and not any(h in sent.lower() for h in HEDGES):
                flags.append({"level": "aviso", "where": b["id"],
                              "msg": f"frase asertiva apoyada sólo en evidencia {sorted({c['evidence'] for c in weak})}: «{sent}»"})
    for cid in set(claims) - used:
        flags.append({"level": "aviso", "where": cid, "msg": "afirmación definida pero no usada en la narración"})
    rv = doc.get("review", {})
    approved = rv.get("status") == "aprobado" and rv.get("approved_by")
    return {"trace": trace, "flags": flags, "errors": sum(f["level"] == "error" for f in flags),
            "warnings": sum(f["level"] == "aviso" for f in flags),
            "medical_approval": bool(approved),
            "note": "Superar estas comprobaciones NO equivale a aprobación científica: la decide el médico responsable."}
