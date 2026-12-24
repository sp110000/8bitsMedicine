"""Fase A.5 · superposición de siluetas (lateral y ventral) del maestro vX frente a la referencia NIH alineada.
Rojo = silueta del maestro; negro = vértices NIH proyectados; azul = anclas. Diagnóstico, no imagen de producción.
Uso: python scripts/fase_a5_silueta.py VERSION OUT.png"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import binary_erosion
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume

ver, out = sys.argv[1], sys.argv[2]
import json
aj = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else None   # opcional: JSON del ajuste (parámetros + colocación)
prm = {"heartbeat": False, "version": ver}
if aj: prm.update(aj["parametros"]); prm["size"] = aj["v12"]["size_igual_longitud"]
_, A = M.build(prm)
lo, hi = np.array([-26., -24, -14]), np.array([26., 28, 14]); n = 160
D, _ = sample_volume(A["outer_node"], lo, hi, n)
N = np.load("output/fase_a4/derivados/nih3d_cs16_alineada_V.npy")
if aj:
    c = aj["colocacion_referencia"]; g = np.radians(c["giro_z"]); C0 = N.mean(0)
    Rz = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]])
    N = (N - C0) @ Rz.T + C0 + np.array([c["tx"], c["ty"], 0.0])
K = 14  # px por unidad
def panel(ax_h, ax_v, mask, w, h):
    im = Image.new("RGB", (w, h), "white"); dr = ImageDraw.Draw(im)
    def P(x, y): return (int((x - lo[ax_h]) * K), int(h - (y - lo[ax_v]) * K))
    for p in N[::3]: dr.point(P(p[ax_h], p[ax_v]), fill=(0, 0, 0))
    edge = mask & ~binary_erosion(mask)
    ys, xs = np.nonzero(edge)
    for y, x in zip(ys, xs):
        X = lo[ax_h] + x / (n - 1) * (hi[ax_h] - lo[ax_h]); Y = lo[ax_v] + y / (n - 1) * (hi[ax_v] - lo[ax_v])
        q = P(X, Y); dr.rectangle([q[0] - 1, q[1] - 1, q[0] + 1, q[1] + 1], fill=(220, 0, 0))
    return im, dr, P
w0, h = int((hi[0] - lo[0]) * K), int((hi[1] - lo[1]) * K); w1 = int((hi[2] - lo[2]) * K)
a, dr, P = panel(0, 1, (D < 0).any(0), w0, h)
for k in ("mesencephalon", "forebrain", "hindbrain", "face", "eye", "heart", "liver", "hand_plate", "foot_plate", "tail"):
    p = np.asarray(A[k]); q = P(p[0], p[1]); dr.line([q[0] - 5, q[1], q[0] + 5, q[1]], fill=(0, 0, 255)); dr.line([q[0], q[1] - 5, q[0], q[1] + 5], fill=(0, 0, 255)); dr.text((q[0] + 4, q[1]), k, fill=(0, 0, 255))
b, _, _ = panel(2, 1, (D < 0).any(2).T, w1, h)
im = Image.new("RGB", (w0 + w1 + 20, h + 24), "white"); im.paste(a, (0, 24)); im.paste(b, (w0 + 20, 24))
ImageDraw.Draw(im).text((6, 6), f"v{ver} (rojo) vs NIH 3DPX-016953 alineada (negro) - lateral | frontal; igual longitud maxima (supuesto)", fill=(0, 0, 0))
im.save(out)
