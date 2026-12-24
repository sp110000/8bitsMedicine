"""Embrión humano realista CS16 (≈5,5 semanas): malla NIH 3D 3DPX-016953 (Carnegie Collection, CC BY 4.0), leída de
~/bysp_cache/mallas (nunca en el repo) y rasterizada con pintor ordenado por profundidad y sombreado Lambert + borde.
render(yaw, pitch, escala, centro, tam) → imagen RGBA."""
import struct
from functools import lru_cache
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

STL = Path.home() / "bysp_cache/mallas/fuente/stage_16-repaired-nih3d.stl"
ATRIB = "embrión CS16 · NIH 3D 3DPX-016953 (Carnegie Collection) · CC BY 4.0"


@lru_cache(1)
def malla():
    f = open(STL, "rb"); f.read(80); n = struct.unpack("<I", f.read(4))[0]
    d = np.frombuffer(f.read(n * 50), dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
    v = d["v"].astype(np.float64); c = v.reshape(-1, 3); v = v - (c.min(0) + c.max(0)) / 2
    return v / np.abs(v).max()


def render(yaw, pitch=0.0, tam=(1080, 1920), escala=520, centro=None, base=(232, 170, 160), luz=(-0.4, -0.5, 0.75)):
    W, H = tam; c = centro or (W / 2, H / 2); v = malla()
    cy, sy, cp, sp = np.cos(yaw), np.sin(yaw), np.cos(pitch), np.sin(pitch)
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    Rb = np.eye(3)                                                     # eje largo de la malla → vertical de pantalla
    p = v @ (Rx @ Ry @ Rb).T
    nrm = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); nrm /= np.linalg.norm(nrm, axis=1, keepdims=True) + 1e-9
    L = np.array(luz); L = L / np.linalg.norm(L)
    lam = np.abs(nrm @ L); rim = (1 - np.abs(nrm[:, 2])) ** 3
    sh = 0.28 + 0.72 * lam
    col = np.clip(np.array(base)[None] * sh[:, None] + np.array([255, 220, 200])[None] * 0.35 * rim[:, None], 0, 255).astype(int)
    orden = np.argsort(p[:, :, 2].mean(1))                                 # lejos primero (z menor = lejos)
    S = 2; im = Image.new("RGBA", (W * S, H * S), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    xy = np.stack([(c[0] + escala * p[:, :, 0]) * S, (c[1] - escala * p[:, :, 1]) * S], -1)
    for i in orden:
        d.polygon([tuple(q) for q in xy[i]], fill=tuple(col[i]) + (255,))
    return im.resize((W, H), Image.LANCZOS)
