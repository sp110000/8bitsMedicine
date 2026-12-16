"""Almacén direccionado por contenido (SHA-256) para entregables y productos intermedios.

    put_file(path)  → sha256 (copia atómica a <CAS>/ab/cdef…; idempotente)
    path(sha)       → ruta del blob          verify(sha) → recalcula el hash
Los fotogramas máster ya viven en carpetas direccionadas por el hash del plano (studio/render/shot.py); aquí van
audios, subtítulos, vídeos finales y hojas de contacto. Fuera de git (output/ está en .gitignore).
"""
from __future__ import annotations

import hashlib
import os
import shutil
from pathlib import Path

from .manifest import ROOT

CAS = Path(os.environ.get("BYSP_CAS_DIR", ROOT / "output" / "v11" / "cas"))


def file_sha(p, chunk=1 << 20):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""):
            h.update(b)
    return h.hexdigest()


def path(sha, ext=""):
    return CAS / sha[:2] / (sha[2:] + ext)


def put_file(p, ext=None):
    p = Path(p); s = file_sha(p); ext = p.suffix if ext is None else ext
    dst = path(s, ext)
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part")
        shutil.copyfile(p, tmp); os.replace(tmp, dst)
    return {"sha256": s, "path": str(dst), "bytes": dst.stat().st_size}


def put_bytes(b, ext=""):
    s = hashlib.sha256(b).hexdigest(); dst = path(s, ext)
    if not dst.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        tmp = dst.with_name(dst.name + ".part"); tmp.write_bytes(b); os.replace(tmp, dst)
    return {"sha256": s, "path": str(dst), "bytes": len(b)}


def verify(sha, ext=""):
    p = path(sha, ext)
    return p.exists() and file_sha(p) == sha
