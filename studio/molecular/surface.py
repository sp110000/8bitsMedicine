"""Superficies moleculares → campos de distancia con signo (SDF) etiquetados.

Método (determinista y documentado en la ficha de cada activo):
1. Densidad gaussiana de los átomos pesados (σ configurable; 2 Å ≈ mapa de ~5 Å de resolución).
2. Umbral elegido para que el volumen encerrado coincida con el volumen físico de la proteína: masa (Da) ×
   1,21 Å³/Da (volumen específico parcial ≈ 0,73 cm³/g). No es un umbral arbitrario.
3. Distancia con signo: transformada de distancia euclídea lejos de la superficie y (umbral − ρ)/|∇ρ| cerca de ella
   (superficie suave, sin escalones de vóxel).
4. Canal de etiqueta por vóxel = etiqueta del átomo más cercano (p. ej. α/β-tubulina, núcleo motor/conector del cuello).

Unidades de salida: nanómetros, en el marco local del activo (no en el del archivo PDB).
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

import numpy as np

from . import pdb as P

MASS = {"C": 12.011, "N": 14.007, "O": 15.999, "S": 32.06, "P": 30.974, "MG": 24.305, "F": 18.998, "AL": 26.982,
        "ZN": 65.38, "CA": 40.078, "FE": 55.845, "NA": 22.99, "CL": 35.45, "K": 39.098}
H_FACTOR = 1.075          # masa de los hidrógenos implícitos (proteína: ≈ 7,5 % de la masa de los átomos pesados)
VBAR_A3_PER_DA = 1.21     # volumen específico parcial de proteínas (Å³/Da)
STORE = Path(os.environ.get("BYSP_CACHE", Path.home() / "bysp_cache")) / "molecular"
CARDS = Path(__file__).resolve().parents[2] / "data" / "molecular"


def frame_from(x_dir, y_hint, origin):
    """Marco ortonormal: x = x_dir, y = y_hint ⟂ x, z = x × y. → (R filas = ejes, origen)."""
    x = np.asarray(x_dir, float); x /= np.linalg.norm(x)
    y = np.asarray(y_hint, float); y = y - x * (y @ x); y /= np.linalg.norm(y)
    z = np.cross(x, y)
    return np.stack([x, y, z]), np.asarray(origin, float)


def to_local(xyz_A, R, origin_A):
    """Coordenadas PDB (Å) → marco local (nm)."""
    return (np.asarray(xyz_A) - origin_A) @ R.T / 10.0


def bake(xyz_nm, elements, labels, spacing=0.15, sigma=0.2, pad=1.0, vbar=VBAR_A3_PER_DA):
    """→ (G[nz,ny,nx,2] float32: distancia nm, etiqueta), lo, hi, info."""
    from scipy import ndimage
    from scipy.spatial import cKDTree
    xyz = np.asarray(xyz_nm, float)
    lo = xyz.min(0) - pad; hi = xyz.max(0) + pad
    n = np.ceil((hi - lo) / spacing).astype(int) + 1
    hi = lo + (n - 1) * spacing
    w = np.array([MASS.get(e, 12.0) for e in elements])
    rho = np.zeros(n[::-1], np.float64)                         # (z, y, x)
    g = (xyz - lo) / spacing
    i0 = np.floor(g).astype(int); f = g - i0
    for dz in (0, 1):
        for dy in (0, 1):
            for dx in (0, 1):
                wt = w * np.where(dx, f[:, 0], 1 - f[:, 0]) * np.where(dy, f[:, 1], 1 - f[:, 1]) * np.where(dz, f[:, 2], 1 - f[:, 2])
                np.add.at(rho, (i0[:, 2] + dz, i0[:, 1] + dy, i0[:, 0] + dx), wt)
    rho = ndimage.gaussian_filter(rho, sigma / spacing, mode="constant")
    mass_da = float(w.sum() * H_FACTOR)
    target = mass_da * vbar / 1000.0                             # nm³
    vox = spacing ** 3
    a, b = 0.0, float(rho.max())
    for _ in range(60):                                          # umbral que reproduce el volumen físico
        m = 0.5 * (a + b)
        if (rho > m).sum() * vox > target:
            a = m
        else:
            b = m
    thr = 0.5 * (a + b)
    inside = rho > thr
    d_out = ndimage.distance_transform_edt(~inside) * spacing
    d_in = ndimage.distance_transform_edt(inside) * spacing
    sdf = np.where(inside, -(d_in - 0.5 * spacing), d_out - 0.5 * spacing)
    gz, gy, gx = np.gradient(rho, spacing)
    gn = np.sqrt(gx * gx + gy * gy + gz * gz) + 1e-9
    near = (thr - rho) / gn
    blend = np.clip(1.0 - np.abs(sdf) / (2.5 * spacing), 0.0, 1.0)
    sdf = blend * np.clip(near, -3 * spacing, 3 * spacing) + (1 - blend) * sdf
    zz, yy, xx = np.meshgrid(*[np.arange(k) for k in n[::-1]], indexing="ij")
    pts = np.stack([xx, yy, zz], -1).reshape(-1, 3) * spacing + lo
    _, idx = cKDTree(xyz).query(pts)
    lab = np.asarray(labels, np.float32)[idx].reshape(n[::-1])
    G = np.stack([sdf.astype(np.float32), lab], -1)
    info = {"mass_da": round(mass_da, 1), "target_volume_nm3": round(target, 2),
            "volume_nm3": round(float(inside.sum() * vox), 2), "threshold": thr, "shape_zyx": [int(k) for k in n[::-1]],
            "spacing_nm": spacing, "sigma_nm": sigma, "vbar_A3_per_Da": vbar, "h_factor": H_FACTOR,
            "atoms": int(len(xyz))}
    return G, lo, hi, info


def save(name, G, lo, hi, card):
    STORE.mkdir(parents=True, exist_ok=True); CARDS.mkdir(parents=True, exist_ok=True)
    f = STORE / f"{name}.npz"
    np.savez_compressed(f, G=G.astype(np.float32), lo=np.asarray(lo, np.float32), hi=np.asarray(hi, np.float32))
    card = dict(card, name=name, lo=[round(float(x), 4) for x in lo], hi=[round(float(x), 4) for x in hi],
                grid_sha256=hashlib.sha256(np.ascontiguousarray(G.astype(np.float32)).tobytes()).hexdigest())
    (CARDS / f"{name}.json").write_text(json.dumps(card, ensure_ascii=False, indent=1), encoding="utf-8")
    return card


def card(name):
    f = CARDS / f"{name}.json"
    if not f.exists():
        raise KeyError(f"activo molecular '{name}' sin ficha en data/molecular/")
    return json.loads(f.read_text(encoding="utf-8"))


def load(name):
    """→ (G[z,y,x,2], lo, hi). Si falta en la caché, se reconstruye desde la receta (PDB + parámetros)."""
    f = STORE / f"{name}.npz"
    if not f.exists():
        from .assets import build
        build(name)
    z = np.load(f)
    return z["G"], z["lo"], z["hi"]
