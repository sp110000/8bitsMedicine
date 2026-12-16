"""Manifiestos declarativos versionados: carga (JSON o YAML), validación con JSON Schema y resolución de referencias.

Seguridad: sólo datos. Las referencias `use` se limitan a archivos .json bajo projects/ o data/ del repositorio.
"""
from __future__ import annotations

import copy
import hashlib
import json
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMAS = ROOT / "data" / "schemas" / "v11"
KINDS = {"bysp.shot/1": "shot.schema.json", "bysp.episode/1": "episode.schema.json", "bysp.series/1": "series.schema.json"}


class ManifestError(ValueError):
    def __init__(self, problems):
        self.problems = problems if isinstance(problems, list) else [problems]
        super().__init__("; ".join(self.problems[:12]))


def canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha(x):
    return hashlib.sha256((x if isinstance(x, (bytes, bytearray)) else canon(x).encode())).hexdigest()


@lru_cache(None)
def _registry():
    from referencing import Registry, Resource
    res = []
    for fn in KINDS.values():
        doc = json.loads((SCHEMAS / fn).read_text(encoding="utf-8"))
        res.append((doc["$id"], Resource.from_contents(doc)))
    return Registry().with_resources(res)


@lru_cache(None)
def _validator(kind):
    from jsonschema import Draft202012Validator
    doc = json.loads((SCHEMAS / KINDS[kind]).read_text(encoding="utf-8"))
    return Draft202012Validator(doc, registry=_registry())


def _safe_path(rel):
    p = (ROOT / rel).resolve()
    if not (str(p).startswith(str((ROOT / "projects").resolve())) or str(p).startswith(str((ROOT / "data").resolve()))):
        raise ManifestError(f"ruta no permitida: {rel} (sólo projects/ o data/)")
    if p.suffix not in (".json", ".yaml", ".yml") or not p.exists():
        raise ManifestError(f"no existe: {rel}")
    return p


def load(src):
    """dict | ruta (relativa al repo o absoluta dentro de él) → dict."""
    if isinstance(src, dict):
        return copy.deepcopy(src)
    p = Path(src)
    p = _safe_path(p.relative_to(ROOT) if p.is_absolute() else p)
    txt = p.read_text(encoding="utf-8")
    if p.suffix in (".yaml", ".yml"):
        import yaml
        return yaml.safe_load(txt)
    return json.loads(txt)


def validate(doc, kind=None):
    """Lista de problemas legibles (vacía = válido)."""
    kind = kind or doc.get("schema")
    if kind not in KINDS:
        return [f"schema desconocido: {kind!r} (esperado uno de {sorted(KINDS)})"]
    errs = sorted(_validator(kind).iter_errors(doc), key=lambda e: list(e.absolute_path))
    return [f"{'/'.join(map(str, e.absolute_path)) or '(raíz)'}: {e.message[:240]}" for e in errs]


def deep_merge(a, b):
    out = copy.deepcopy(a)
    for k, v in (b or {}).items():
        out[k] = deep_merge(out[k], v) if isinstance(v, dict) and isinstance(out.get(k), dict) else copy.deepcopy(v)
    return out


def resolve_shot(item):
    """{use, override} → plano completo validado; un plano en línea se valida tal cual."""
    if "use" in item:
        base = load(item["use"])
        spec = deep_merge(base, item.get("override"))
        spec.setdefault("id", Path(item["use"]).stem.split(".")[0])
        src = item["use"]
    else:
        spec, src = copy.deepcopy(item), None
    spec.pop("schema", None)
    probs = validate(spec, "bysp.shot/1")
    if probs:
        raise ManifestError([f"plano {spec.get('id') or src}: {p}" for p in probs])
    return spec, src


def load_episode(src):
    doc = load(src)
    probs = validate(doc, "bysp.episode/1")
    if probs:
        raise ManifestError(probs)
    return doc


def load_series(src):
    doc = load(src)
    probs = validate(doc, "bysp.series/1")
    if probs:
        raise ManifestError(probs)
    return doc


def narration_text(ep):
    """Texto completo de la narración (orden de escenas) y su SHA-256: base del bloqueo de narraciones canónicas."""
    txt = "\n".join((s.get("narration") or "").strip() for s in ep["scenes"])
    return txt, hashlib.sha256(txt.encode("utf-8")).hexdigest()
