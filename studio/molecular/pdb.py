"""Descarga, caché y lectura de estructuras del Protein Data Bank (RCSB).

Licencia de los datos: los archivos del PDB se distribuyen bajo CC0 1.0 (dominio público), sin restricción de uso
(https://www.rcsb.org/pages/usage-policy). Se registra la URL, la fecha y el SHA-256 de cada descarga; si el archivo
cambia en el servidor, el SHA-256 deja constancia y el activo derivado se recalcula.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.request
from pathlib import Path

import numpy as np

CACHE = Path(os.environ.get("BYSP_CACHE", Path.home() / "bysp_cache")) / "pdb"
URL = "https://files.rcsb.org/download/{id}.pdb"
LICENSE = {"id": "CC0-1.0", "holder": "wwPDB / RCSB PDB", "policy": "https://www.rcsb.org/pages/usage-policy"}


class PDBError(RuntimeError):
    pass


def fetch(pdb_id: str) -> Path:
    pdb_id = pdb_id.upper()
    if not (len(pdb_id) == 4 and pdb_id.isalnum()):
        raise PDBError(f"código PDB inválido: {pdb_id}")
    CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"{pdb_id}.pdb"
    if not f.exists() or f.stat().st_size < 1000:
        tmp = f.with_suffix(".part")
        urllib.request.urlretrieve(URL.format(id=pdb_id), tmp)
        tmp.replace(f)
        (CACHE / f"{pdb_id}.fetch.json").write_text(json.dumps(
            {"url": URL.format(id=pdb_id), "fetched": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
    return f


def sha256(path: Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def header(path: Path) -> dict:
    """Título, método experimental y resolución (registros TITLE, EXPDTA, REMARK 2)."""
    title, method, res = [], None, None
    for line in Path(path).read_text(errors="replace").splitlines():
        if line.startswith("TITLE"):
            title.append(line[10:].strip())
        elif line.startswith("EXPDTA"):
            method = line[10:].strip()
        elif line.startswith("REMARK   2 RESOLUTION.") and res is None:
            try:
                res = float(line.split()[3])
            except (IndexError, ValueError):
                pass
        elif line.startswith("ATOM"):
            break
    return {"title": " ".join(title), "method": method, "resolution_A": res}


def atoms(path: Path, chains=None, hetero=False, hydrogens=False):
    """→ dict de arrays: chain, resseq, resname, name, element, xyz (Å). Primer modelo; altloc ' ' o 'A'."""
    rows = []
    for line in Path(path).read_text(errors="replace").splitlines():
        rec = line[:6]
        if rec == "ENDMDL":
            break
        if rec != "ATOM  " and not (hetero and rec == "HETATM"):
            continue
        ch = line[21]
        if chains and ch not in chains:
            continue
        if line[16] not in (" ", "A"):
            continue
        el = (line[76:78].strip() or line[12:14].strip()[0]).upper()
        if el == "H" and not hydrogens:
            continue
        resname = line[17:20].strip()
        if rec == "HETATM" and resname == "HOH":
            continue
        rows.append((ch, int(line[22:26]), resname, line[12:16].strip(), el,
                     float(line[30:38]), float(line[38:46]), float(line[46:54]), rec == "HETATM"))
    if not rows:
        raise PDBError(f"sin átomos para cadenas {chains} en {path}")
    a = list(zip(*rows))
    return {"chain": np.array(a[0]), "resseq": np.array(a[1]), "resname": np.array(a[2]), "name": np.array(a[3]),
            "element": np.array(a[4]), "xyz": np.stack([a[5], a[6], a[7]], 1).astype(np.float64), "het": np.array(a[8])}
