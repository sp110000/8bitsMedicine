"""Arquitectura híbrida: mallas anatómicas externas → volumen SDF (sistema de volúmenes de la Fase A.2/A.4).

Una malla (STL/OBJ/GLB) se convierte en distancia con signo exacta cerca de la superficie (volumes.mesh_to_sdf) y
se muestrea como primitiva `volume`: se combina con primitivas procedurales, cortes, materiales biológicos, rótulos
anclados y toda la ruta industrial GPU (V5).

Licencias: solo se aceptan entradas del registro `data/mallas/registro.json` con licencia compatible con uso
comercial (LICENCIAS_OK). Las mallas viven en ~/bysp_cache/mallas y los volúmenes en data/volumes/*.npy (ignorados por git; solo se
versiona su ficha JSON de procedencia). En una sesión nueva (Kaggle) se regeneran descargando de la fuente oficial.

    python3 -m studio.render.malla_sdf carnegie_cs16_nih3d [--res 192]
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
import urllib.request
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
REG = ROOT / "data" / "mallas" / "registro.json"
CACHE = Path(os.environ.get("BYSP_CACHE", Path.home() / "bysp_cache")) / "mallas"
LICENCIAS_OK = {"CC-BY-4.0", "CC-BY-3.0", "CC0-1.0", "dominio público"}


def registro():
    return {k: v for k, v in json.loads(REG.read_text()).items() if not k.startswith("_")}


def ficha(nombre):
    r = registro()
    if nombre not in r:
        raise KeyError(f"malla no registrada: {nombre}")
    f = r[nombre]
    if f["licencia"] not in LICENCIAS_OK:
        raise PermissionError(f"{nombre}: licencia {f['licencia']} no compatible con uso comercial")
    return f


def descargar(nombre):
    """Descarga la malla de su fuente oficial (API pública de NIH 3D) si no está en la caché."""
    f = ficha(nombre); dst = CACHE / "fuente" / f["fichero"]
    if dst.exists():
        return dst
    dst.parent.mkdir(parents=True, exist_ok=True)
    e = json.load(urllib.request.urlopen(f["api"], timeout=60)); s = e["submissions"][-1]; run = s["workflowRuns"][0]
    of = [o for o in run["outputFiles"] if o["name"] == f["fichero"]][0]
    url = f"https://3d.nih.gov/api/submissions/{s['submissionId']}/runs/{run['prefectRunId']}/output-files/{of['s3Location'].split('/')[-2]}"
    tmp = dst.with_suffix(".part"); urllib.request.urlretrieve(url, tmp); os.replace(tmp, dst)
    return dst


def leer_stl(path):
    """STL binario o ASCII → (vértices únicos float64, caras int) sin dependencias externas."""
    b = Path(path).read_bytes()
    n = int(np.frombuffer(b[80:84], np.uint32)[0]) if len(b) > 84 else 0
    if len(b) == 84 + 50 * n:
        T = np.frombuffer(b[84:], np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))["v"].reshape(-1, 3)
    else:
        T = np.array([list(map(float, ln.split()[1:4])) for ln in b.decode("latin-1").splitlines() if ln.strip().startswith("vertex")])
    V, inv = np.unique(np.round(T.astype(np.float64), 6), axis=0, return_inverse=True)
    return V, inv.reshape(-1, 3)


def hornear(nombre, n=160, lado=40.0, signo="paridad", exacta=True):
    """Malla registrada → volumen SDF del sistema existente (studio/cine3d/volumes.py, prototipo Fase A.2/A.4), con
    procedencia y licencia. Normaliza: centrada en el origen y lado mayor = `lado` unidades del modelo (40 = mismo
    encuadre que la biblioteca procedural). Devuelve el nombre del volumen (prim {"prim": "volume", "name": …})."""
    from ..cine3d import volumes as V
    nv = f"{nombre}_n{n}"
    if (V.VOL_DIR / f"{nv}.npy").exists():         # la ficha JSON se versiona; el .npy se regenera en cada sesión
        try:
            V.meta(nv); return nv
        except V.VolumeError:
            pass
    src = descargar(nombre); V0, F = leer_stl(src); f = ficha(nombre)
    lo, hi = V0.min(0), V0.max(0); c = (lo + hi) / 2; k = lado / float((hi - lo).max())
    v = (V0 - c) * k
    blo = v.min(0) - 1.0; bhi = v.max(0) + 1.0; side = (bhi - blo).max(); cc = (blo + bhi) / 2
    blo, bhi = cc - side / 2, cc + side / 2                  # caja cúbica: vóxel isótropo
    D = V.mesh_to_sdf(v, F, blo, bhi, n, sign=signo, exact=exacta)
    V.save(nv, D, blo, bhi, {"license": f["licencia"], "source": f["atribucion"], "url": f["api"], "stage": f"Carnegie {f['estadio']}",
                             "sha256_stl_original": hashlib.sha256(src.read_bytes()).hexdigest(),
                             "cambios": f"centrado + escala uniforme (lado mayor {lado} u); malla→SDF (signo {signo}, exacta {exacta}); sin edición de forma",
                             "triangulos": int(len(F))})
    return nv


if __name__ == "__main__":
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument("nombre"); ap.add_argument("--res", type=int, default=160); a = ap.parse_args()
    print(hornear(a.nombre, a.res))
