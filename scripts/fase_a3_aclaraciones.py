"""Fase A.3 · aclaraciones medidas del benchmark híbrido (sin servicios externos).
- error de normales: ángulo entre el gradiente del volumen horneado y el de la SDF analítica de referencia (256³)
- desajuste en la costura de la caja cefálica (valor y normal a ambos lados)
- escala de resolución: memoria de textura y s/fotograma con volúmenes n = 64, 128, 192 (rejilla directa de GPU)
Uso: python scripts/fase_a3_aclaraciones.py OUT_JSON"""
import json, sys, time, tempfile
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume, Renderer3D, gl_info, look_at_orbit
from studio.cine3d import volumes as V

R = {"gl": gl_info()}
node0, A = M.build({"heartbeat": False}); mpu = A["mm_per_unit"] * 1000
blo, bhi = np.array(M.HEAD_BOX[0], float), np.array(M.HEAD_BOX[1], float)
glo, ghi = blo - 1, bhi + 1


def sampler(D, lo, hi):
    n = D.shape[0]; lo = np.asarray(lo, float); hi = np.asarray(hi, float)
    def f(P):  # D indexado [z,y,x]
        q = (P - lo) / (hi - lo) * (n - 1)
        return map_coordinates(D, [q[:, 2], q[:, 1], q[:, 0]], order=1, mode="nearest")
    return f


def grad(f, P, h):
    g = np.stack([(f(P + h * e) - f(P - h * e)) / (2 * h) for e in np.eye(3)], 1)
    return g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)


Dref, _ = sample_volume(A["outer_node"], glo, ghi, 256); fa = sampler(Dref, glo, ghi)
va, _ = V.grid_to_mesh(Dref, glo, ghi)
inner = va[np.all((va > blo + 0.5) & (va < bhi - 0.5), 1)]
rng = np.random.default_rng(0); P = inner[rng.choice(len(inner), min(40000, len(inner)), replace=False)]
R["normales"] = {}
for name in ["cs16_cabeza_idavuelta_n128", "cs16_cabeza_esculpida_n128"]:
    S, m = V.load(name); fb = sampler(S, m["lo"], m["hi"]); h = (ghi - glo).max() / 256
    ang = np.degrees(np.arccos(np.clip((grad(fa, P, h) * grad(fb, P, h)).sum(1), -1, 1)))
    R["normales"][name] = {"medio_grados": round(float(ang.mean()), 2), "p95_grados": round(float(np.percentile(ang, 95)), 2),
                           "max_grados": round(float(ang.max()), 2), "muestras": int(len(P))}
# costura: puntos de la superficie de referencia a < 1 vóxel de una cara de la caja cefálica
S, m = V.load("cs16_cabeza_idavuelta_n128"); fb = sampler(S, m["lo"], m["hi"]); vox = (ghi - glo).max() / 127
dface = np.minimum(np.abs(va - blo), np.abs(va - bhi)).min(1)
Q = va[(dface < vox) & np.all((va > blo - 0.01) & (va < bhi + 0.01), 1)]
if len(Q):
    dv = fb(Q) - fa(Q); h = (ghi - glo).max() / 256
    ang = np.degrees(np.arccos(np.clip((grad(fa, Q, h) * grad(fb, Q, h)).sum(1), -1, 1)))
    R["costura"] = {"puntos": int(len(Q)), "salto_distancia_medio_um": round(float(np.abs(dv).mean() * mpu), 1),
                    "salto_distancia_max_um": round(float(np.abs(dv).max() * mpu), 1),
                    "salto_normal_medio_grados": round(float(ang.mean()), 2), "salto_normal_max_grados": round(float(ang.max()), 2)}
# resolución: rejilla analítica directa (mismo coste de muestreo que cualquier volumen de igual n)
tmp = Path(tempfile.mkdtemp()); V.VOL_DIR = tmp
tgt = ((blo + bhi) / 2).tolist(); eye = look_at_orbit(tgt, 60.0, 90.0, 5.0)
def bench(root, reps=3):
    r = Renderer3D(root, w=270, h=480, look="neutro", ss=1); r.render(0.0, eye, tgt)
    c = time.time()
    for _ in range(reps): r.render(0.0, eye, tgt)
    return round((time.time() - c) / reps, 3), r.vol_bytes
R["resolucion"] = {"A_analitica": dict(zip(["s_fotograma_270x480_ss1", "bytes_textura"], bench(node0)))}
for n in (64, 128, 192):
    c = time.time(); D, _ = sample_volume(A["outer_node"], glo, ghi, n); tg = time.time() - c
    V.save(f"res{n}", D, glo, ghi, {"license": "propio", "source": "prueba de resolución"})
    root, _ = M.build({"heartbeat": False, "head_volume": f"res{n}"})
    s, b = bench(root)
    R["resolucion"][f"B_n{n}"] = {"s_fotograma_270x480_ss1": s, "bytes_textura_f32": b, "bytes_disco_f16": n ** 3 * 2,
                                 "voxel_um": round(float((ghi - glo).max() / (n - 1) * mpu), 1), "rejilla_gpu_s": round(tg, 2)}
Path(sys.argv[1]).write_text(json.dumps(R, indent=1, ensure_ascii=False)); print(json.dumps(R, indent=1, ensure_ascii=False))
