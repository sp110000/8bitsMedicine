"""Actores digitales persistentes en una carpeta PRIVADA del usuario, nunca dentro de un repositorio Git.

Ubicación: BYSP_PRIVATE o ~/.videoscope. Las referencias se recodifican (sin EXIF ni GPS). Una persona real exige
autorización expresa y solo se puede usar en los proyectos que figuran en `allowed_projects`.
"""
from __future__ import annotations
import base64
import io
import json
import os
import re
import shutil
import threading
import time
import uuid
from pathlib import Path

from .config import env

CAMPOS = {"name": 80, "description": 1200, "face": 1200, "body": 1200, "hair": 600, "hands": 600, "wardrobe": 1200, "voice": 80, "emotion": 40, "notes": 2000}
_LOCK = threading.RLock()


def raiz():
    r = Path(env("PRIVATE") or Path.home() / ".videoscope").expanduser().resolve()
    if any((p / ".git").exists() for p in (r, *r.parents)):
        raise ValueError("La carpeta privada no puede estar dentro de un repositorio Git")
    d = r / "actores"; d.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(r, 0o700)
    except OSError:
        pass
    return d


def _dir(i):
    if not re.fullmatch(r"act_[0-9a-f]{12}", str(i)):
        raise ValueError("Identificador de actor inválido")
    d = raiz() / i
    if not (d / "actor.json").is_file():
        raise ValueError("Actor inexistente")
    return d


def _leer(i):
    return json.loads((_dir(i) / "actor.json").read_text(encoding="utf-8"))


def _escribir(a):
    d = raiz() / a["id"]; d.mkdir(exist_ok=True); t = d / "actor.json.tmp"
    t.write_text(json.dumps(a, ensure_ascii=False, indent=1), encoding="utf-8"); t.replace(d / "actor.json")


def listar():
    with _LOCK:
        return sorted((json.loads(f.read_text(encoding="utf-8")) for f in raiz().glob("act_*/actor.json")), key=lambda a: a["name"].lower())


def guardar(d):
    with _LOCK:
        a = _leer(d["id"]) if d.get("id") else {"id": "act_" + uuid.uuid4().hex[:12], "schema": "videoscope.actor/1", "created": time.time(), "references": [], "history": [],
                                                "kind": "synthetic", "consent": False, "allowed_projects": [], **{k: "" for k in CAMPOS}}
        for k, n in CAMPOS.items():
            if k in d:
                if not isinstance(d[k], str) or len(d[k]) > n:
                    raise ValueError(f"{k}: texto de hasta {n} caracteres")
                a[k] = d[k].strip()
        if d.get("kind", a["kind"]) not in ("synthetic", "real"):
            raise ValueError("Tipo de actor inválido")
        a["kind"] = d.get("kind", a["kind"]); a["consent"] = bool(d.get("consent", a["consent"]))
        p = d.get("allowed_projects", a["allowed_projects"])
        if not isinstance(p, list) or not all(isinstance(x, str) and 0 < len(x) <= 120 for x in p):
            raise ValueError("Lista de proyectos inválida")
        a["allowed_projects"] = p
        if not a["name"]:
            raise ValueError("El actor necesita un nombre")
        if a["kind"] == "real" and not (a["consent"] and p):
            raise ValueError("Una persona real exige autorización y al menos un proyecto permitido")
        a["updated"] = time.time(); _escribir(a)
        return a


def referencia(i, data):
    from PIL import Image, ImageOps
    m = re.fullmatch(r"data:image/(?:png|jpeg|webp);base64,(.+)", data or "", re.S)
    if not m or len(m[1]) > 28_000_000:
        raise ValueError("Referencia PNG, JPG o WebP de hasta 20 MB")
    with _LOCK:
        a = _leer(i)
        if len(a["references"]) >= 12:
            raise ValueError("Máximo 12 referencias")
        try:
            im = Image.open(io.BytesIO(base64.b64decode(m[1], validate=True)))
            if im.width * im.height > 36_000_000:
                raise ValueError("Imagen demasiado grande")
            im = ImageOps.exif_transpose(im).convert("RGB")
        except ValueError:
            raise
        except Exception:
            raise ValueError("Imagen ilegible") from None
        im.thumbnail((2048, 2048)); n = uuid.uuid4().hex[:10] + ".jpg"
        im.save(_dir(i) / n, "JPEG", quality=94); a["references"].append(n); _escribir(a)
        return a


def imagen(i, n):
    if not re.fullmatch(r"[0-9a-f]{10}\.jpg", n) or n not in _leer(i)["references"]:
        raise ValueError("Referencia inexistente")
    return (_dir(i) / n).read_bytes()


def usar(i, proyecto):
    """Autoriza y registra la participación en un proyecto."""
    if not isinstance(proyecto, str) or not 0 < len(proyecto) <= 120:
        raise ValueError("Indica el nombre del proyecto")
    with _LOCK:
        a = _leer(i)
        if a["kind"] == "real" and (not a["consent"] or proyecto not in a["allowed_projects"]):
            raise ValueError(f"{a['name']} no está autorizado para el proyecto «{proyecto}»")
        if proyecto not in [h["project"] for h in a["history"]]:
            a["history"].append({"project": proyecto, "at": time.time()}); _escribir(a)
        return a


def borrar(i):
    with _LOCK:
        shutil.rmtree(_dir(i))
        return {"deleted": i}
