"""Matriz extracelular embrionaria: RED FIBRILAR horneada en una textura 3D periódica (caché de geometría).

Por qué una red y no «cables»:
  la matriz del mesénquima embrionario, en microscopía electrónica, es una malla tridimensional continua.
  · Gránulos de proteoglicano de 15–40 nm unidos por microfibrillas de ≈ 3 nm (rojo de rutenio; ácido hialurónico),
    más fibrillas de ≈ 10 nm y «cuerpos intersticiales» (embrión de ave).
  · Fibronectina abundante en el mesenterio dorsal durante la migración de las CGP, concentrada donde las
    prolongaciones de las CGP contactan con células somáticas (ratón).
  La malla se modela con las ARISTAS de una teselación de Voronoi 3D: líneas donde se encuentran tres regiones. Así la
  red queda conectada, ramificada en nodos y sin extremos sueltos (salvo donde la recortan las células). Las aristas
  se ondulan, y su grosor varía por fibrilla y engrosa en los nodos (haces).

Escala: una fibrilla individual (5–20 nm) no se resolvería a 35 nm/píxel. Lo que se ve son HACES de 80–200 nm de
diámetro, declarados como «haces de fibrillas». La densidad la modula en el sombreador un campo no periódico, y la
matriz es más densa junto a las células (matriz pericelular).

Caché: la textura (d² a la línea central, radio) se guarda en ~/bysp_cache/ecm (fuera del repositorio). Se usa d²
porque es suave junto al eje: su interpolación trilineal no «abaloria» fibrillas de 1–2 vóxeles.
"""
from __future__ import annotations

import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np

CACHE = Path(os.environ.get("BYSP_CACHE", Path.home() / "bysp_cache")) / "ecm"
VERSION = 1


def _edges(sites, tile):
    """Aristas de Voronoi (pares de vértices) de sitios periódicos: réplica 3×3×3 y recorte a la celda central."""
    from scipy.spatial import Voronoi
    off = np.array([[i, j, k] for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)], float) * tile
    P = (sites[None, :, :] + off[:, None, :]).reshape(-1, 3)
    vor = Voronoi(P)
    V = vor.vertices; E = set()
    for poly in vor.ridge_vertices:
        if -1 in poly or len(poly) < 3:
            continue
        for a, b in zip(poly, poly[1:] + poly[:1]):
            E.add((min(a, b), max(a, b)))
    E = np.array(sorted(E))
    A, B = V[E[:, 0]], V[E[:, 1]]
    mid = 0.5 * (A + B)
    keep = np.all((mid >= 0) & (mid < tile), axis=1) & (np.linalg.norm(B - A, axis=1) < 0.9 * tile)
    return A[keep], B[keep]


def bake(tile=16.0, n=320, spacing=3.0, keep=0.62, wave=0.18, r=(0.04, 0.085), node_boost=1.5, seed=7):
    """→ (G float16 [n,n,n,2] = (d² µm², radio µm), meta). Periódica en las tres direcciones."""
    from scipy.spatial import cKDTree
    rng = np.random.default_rng(seed)
    m = max(2, int(round(tile / spacing)))
    g = (np.stack(np.meshgrid(*[np.arange(m)] * 3, indexing="ij"), -1).reshape(-1, 3) + 0.5) * (tile / m)
    sites = (g + (rng.random(g.shape) - 0.5) * 0.85 * (tile / m)) % tile
    A, B = _edges(sites, tile)
    sel = rng.random(len(A)) < keep                        # malla irregular: no todas las aristas tienen fibrilla
    A, B = A[sel], B[sel]
    pts, rad = [], []
    for a, b in zip(A, B):
        L = float(np.linalg.norm(b - a)); k = max(8, int(L / 0.02))
        u = np.linspace(0.0, 1.0, k)[:, None]
        d = (b - a) / max(L, 1e-6); ref = np.array([0, 1, 0]) if abs(d[1]) < 0.9 else np.array([1, 0, 0])
        e1 = np.cross(d, ref); e1 /= np.linalg.norm(e1); e2 = np.cross(d, e1)
        ph = rng.random(2) * 6.283; fr = 1 + rng.integers(1, 3, 2)
        env = np.sin(np.pi * u)                            # los extremos (nodos) quedan fijos: la red sigue conectada
        off = wave * L / spacing * env * (np.sin(fr[0] * np.pi * u + ph[0]) * e1 + 0.7 * np.sin(fr[1] * np.pi * u + ph[1]) * e2)
        P = a + (b - a) * u + off
        r0 = rng.uniform(*r)
        rr = r0 * (1.0 + (node_boost - 1.0) * np.exp(-((u[:, 0] * L) / 0.35) ** 2) + (node_boost - 1.0) * np.exp(-(((1 - u[:, 0]) * L) / 0.35) ** 2))
        pts.append(P % tile); rad.append(rr)
    pts = np.concatenate(pts); rad = np.concatenate(rad).astype(np.float32)
    tr = cKDTree(pts, boxsize=tile)
    h = tile / n; ax = (np.arange(n) + 0.5) * h
    G = np.empty((n, n, n, 2), np.float16); cap = 1.2
    for z in range(n):                                     # por rebanadas: memoria acotada
        X, Y = np.meshgrid(ax, ax, indexing="xy")
        q = np.stack([X.ravel(), Y.ravel(), np.full(X.size, ax[z])], -1)
        d, i = tr.query(q, workers=-1)
        G[z, :, :, 0] = np.minimum(d * d, cap).reshape(n, n)
        G[z, :, :, 1] = rad[i].reshape(n, n)
    meta = {"version": VERSION, "tile_um": tile, "n": n, "voxel_um": h, "spacing_um": spacing, "keep": keep, "wave": wave,
            "radius_um": list(r), "node_boost": node_boost, "seed": seed, "fibrillas": int(len(A)),
            "muestras": int(len(pts)), "cap_d2": cap}
    return G, meta


# Dos escalas de la jerarquía observada (Lansky 2019): haces de 80–200 nm y filamentos finos (≈ 20 nm reales, mostrados a
# 40–70 nm para que existan a la resolución del plano; declarado). Celda de la red: 5 µm (haces) y 1,1 µm (fina).
PRESETS = {
    "haces": dict(tile=24.0, n=320, spacing=5.0, keep=0.6, wave=0.2, r=(0.045, 0.095), node_boost=1.45, seed=7),
    "fina": dict(tile=6.0, n=256, spacing=1.1, keep=0.55, wave=0.25, r=(0.02, 0.035), node_boost=1.3, seed=11),
    # mesénquima laxo (gel abundante, pocos haces): misma estadística de ramificación, malla más abierta
    "haces_ralos": dict(tile=24.0, n=320, spacing=6.5, keep=0.5, wave=0.25, r=(0.04, 0.09), node_boost=1.4, seed=13),
}


def key(**kw):
    p = dict(tile=16.0, n=320, spacing=3.0, keep=0.62, wave=0.18, r=(0.04, 0.085), node_boost=1.5, seed=7)
    p.update(kw); p["r"] = list(p["r"]); p["version"] = VERSION
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()[:16], p


def load(**kw):
    """Textura horneada (de la caché o recién horneada) → (G [n,n,n,2] float16, meta)."""
    k, p = key(**kw); CACHE.mkdir(parents=True, exist_ok=True)
    f = CACHE / f"malla_{k}.npy"; fm = CACHE / f"malla_{k}.json"
    if f.exists() and fm.exists():
        return np.load(f, mmap_mode="r"), json.loads(fm.read_text())
    t0 = time.time(); p.pop("version"); p["r"] = tuple(p["r"])
    G, meta = bake(**p); meta["bake_s"] = round(time.time() - t0, 1)
    tmp = f.with_suffix(".tmp.npy"); np.save(tmp, G); os.replace(tmp, f); fm.write_text(json.dumps(meta, indent=1))
    return G, meta
