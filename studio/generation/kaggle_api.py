"""Ejecutor Kaggle: cuadernos SIEMPRE privados con la cuota gratuita de la cuenta del usuario.

Credencial: ~/.kaggle/kaggle.json o KAGGLE_USERNAME/KAGGLE_KEY. Sin credencial la petición va sin cabecera
(entornos donde un proxy autentica). Nunca se guarda ni se imprime la clave.
"""
from __future__ import annotations
import base64
import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://www.kaggle.com/api/v1/"
REINTENTOS = 8


def _auth():
    u, k = os.environ.get("KAGGLE_USERNAME"), os.environ.get("KAGGLE_KEY")
    f = Path.home() / ".kaggle" / "kaggle.json"
    if not (u and k) and f.is_file():
        d = json.loads(f.read_text()); u, k = d["username"], d["key"]
    return {"Authorization": "Basic " + base64.b64encode(f"{u}:{k}".encode()).decode()} if u and k else {}


def _call(path, body=None, raw=False, **q):
    url = API + path + ("?" + urllib.parse.urlencode(q) if q else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data, {"Content-Type": "application/json", **_auth()})
    for i in range(REINTENTOS + 1):
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                b = r.read()
            break
        except urllib.error.HTTPError as e:
            espera = e.headers.get("Retry-After", "") if e.code == 429 and body is None else ""
            if i < REINTENTOS and espera.isdigit() and int(espera) <= 120:
                time.sleep(int(espera) + 2 * i)     # la espera que pide Kaggle, algo mayor cada vez; solo en lecturas
                continue
            raise RuntimeError(f"Kaggle {e.code}: {e.read()[:400].decode('utf8', 'replace')}") from None
    return b if raw else json.loads(b)


def lanzar(usuario, nombre, codigo, fuentes=(), gpu=True):
    """Sube un script privado con GPU T4 y devuelve la respuesta. `fuentes`: salidas de otros kernels."""
    r = _call("kernels/push", {"slug": f"{usuario}/{nombre}", "newTitle": nombre, "text": codigo, "language": "python",
                               "kernelType": "script", "isPrivate": True, "enableGpu": gpu, "enableInternet": True,
                               "machineShape": "NvidiaTeslaT4" if gpu else "", "datasetDataSources": [],
                               "competitionDataSources": [], "kernelDataSources": list(fuentes), "categoryIds": []})
    if r.get("error"):
        raise RuntimeError("Kaggle: " + r["error"])
    return r


def estado(usuario, nombre):
    return _call("kernels/status", userName=usuario, kernelSlug=nombre)


def salida(usuario, nombre, destino):
    """Descarga los archivos de la última versión. Devuelve (rutas, log)."""
    destino = Path(destino); destino.mkdir(parents=True, exist_ok=True)
    rutas, log, tok = [], "", None
    while True:
        q = {"userName": usuario, "kernelSlug": nombre, "pageSize": 100}
        if tok:
            q["pageToken"] = tok
        r = _call("kernels/output", **q)
        log = r.get("log") or log
        for f in r.get("files", []):
            p = (destino / f["fileName"]).resolve()
            if destino.resolve() not in p.parents:
                raise RuntimeError("ruta de salida no permitida")
            p.parent.mkdir(parents=True, exist_ok=True)
            with urllib.request.urlopen(f["url"], timeout=300) as h:
                p.write_bytes(h.read())
            rutas.append(p)
        tok = r.get("nextPageToken")
        if not tok:
            return rutas, log


def esperar(usuario, nombre, limite_s=540, cada_s=20):
    t = time.time()
    while True:
        e = estado(usuario, nombre)
        if str(e.get("status", "")).lower() in ("complete", "error", "cancelacknowledged") or time.time() - t > limite_s:
            return e
        time.sleep(cada_s)
