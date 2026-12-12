"""Fase A.5 · ajuste ACOTADO de 8 parámetros de proporción del maestro CS16 frente a la referencia NIH alineada.
Parámetros (y cotas): escala cefálica [0.70, 1.10], giro cefálico sagital [-25°, 25°], traslación cefálica ±6 u,
grosor del tronco [0.80, 1.15], radio de la curvatura en C [0.85, 1.15], extensión del arco caudal [0.75, 1.10], prominencia mesencefálica [0.75, 1.10], fracción con que la cara y los arcos siguen a la región cefálica [0, 1]. Todos los detalles regionales de v1.1
(arcos, montículos, fositas, ojo, miembros, corazón) se conservan y se mueven con su región: NO se copian
relieves de la malla. A cada evaluación el maestro se reescala a la misma longitud máxima que la referencia (proporciones, no tamaño). Objetivo = distancia superficial simétrica media + penalización de alejarse de v1.1
(intervención mínima). Determinista (Nelder-Mead desde v1.1). Uso: python scripts/fase_a5_ajuste_v12.py OUT.json [colocacion]   (colocacion = control con v1.1 fija)"""
import json, sys, time
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.optimize import minimize
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume
from studio.cine3d import volumes as Vol

KEYS = ["head_scale", "head_rot", "head_dx", "head_dy", "trunk_k", "R_k", "tail_k", "mes_k", "face_k"]
# + 3 grados de libertad de la colocación rígida de la referencia (giro z, traslación x, y): la alineación de A.4 se
# ajustó a v1.1 y no debe sesgar la corrección. No forman parte de v1.2.
X0 = np.array([1.0, 0.0, 0.0, 0.0, 1.0, 1.0, 1.0, 1.0, 1.0, 0.0, 0.0, 0.0]); SC = np.array([0.1, 10.0, 3.0, 3.0, 0.1, 0.1, 0.1, 0.1, 0.3, 8.0, 2.0, 2.0])
LO = np.array([0.70, -25, -6, -6, 0.80, 0.85, 0.75, 0.75, 0.0, -60, -6, -6]); HI = np.array([1.10, 25, 6, 6, 1.15, 1.15, 1.10, 1.10, 1.0, 60, 6, 6])
N = np.load("data/volumes/nih3d_cs16_exacta_n192.npy").astype(np.float32); m = Vol.meta("nih3d_cs16_exacta_n192")
nlo, nhi, nn = np.array(m["lo"]), np.array(m["hi"]), m["n"]
VN = np.load("output/fase_a4/derivados/nih3d_cs16_alineada_V.npy")[::4]
C0 = np.load("output/fase_a4/derivados/nih3d_cs16_alineada_V.npy").mean(0)
GL11 = M.build({"heartbeat": False})[1]["greatest_length_units"]
lo, hi, n = np.array([-26.0, -24.0, -14.0]), np.array([26.0, 28.0, 14.0]), 96


def interp(G, glo, ghi, gn, P):
    q = (P - glo) / (ghi - glo) * (gn - 1)
    return map_coordinates(G, [q[:, 2], q[:, 1], q[:, 0]], order=1, mode="nearest")


def evaluate(x):
    prm = {"heartbeat": False}; prm.update(dict(zip(KEYS, map(float, x[:9]))))
    g = np.radians(x[9]); Rz = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]]); t = np.array([x[10], x[11], 0.0])
    _, A1 = M.build(prm)  # igual longitud máxima que la referencia (= v1.1): la comparación es de PROPORCIONES
    prm["size"] = GL11 / A1["greatest_length_units"]
    _, A = M.build(prm); D, _ = sample_volume(A["outer_node"], lo, hi, n)
    v, _ = Vol.grid_to_mesh(D, lo, hi)
    a = np.abs(interp(N, nlo, nhi, nn, (v - C0 - t) @ Rz + C0)).mean()   # punto del maestro → marco de la referencia
    b = np.abs(interp(D, lo, hi, n, (VN - C0) @ Rz.T + C0 + t)).mean()     # referencia recolocada → maestro
    return float(a), float(b), float(prm["size"])


SOLO = len(sys.argv) > 2 and sys.argv[2] == "colocacion"  # control: v1.1 fija, sólo se optimiza la colocación


def obj(z):
    if SOLO: z = np.concatenate([np.zeros(9), z[9:]])
    x = np.clip(X0 + z * SC, LO, HI)
    a, b, _ = evaluate(x)
    return 0.5 * (a + b) + 0.05 * float(np.sum(z[:9] ** 2))  # sin penalizar la colocación de la referencia  # regularización: intervención mínima


t = time.time()
a0, b0, mpu0 = evaluate(X0)
# 1) rejilla gruesa (evita el mínimo local junto a v1.1); 2) Nelder-Mead desde el mejor punto
import itertools
grid = []
for hs_, hr_, hx_, hy_, fk_, rg_ in (itertools.product([1.0], [0], [0], [0], [1.0], [15, 25, 35, 45, 55]) if SOLO else
                                     itertools.product([0.9, 1.0], [-15, 0, 15], [0, 3, 6], [-3, 0, 3, 6], [0.3, 1.0], [25, 35, 45])):
    xg = X0.copy(); xg[[0, 1, 2, 3, 8, 9]] = [hs_, hr_, hx_, hy_, fk_, rg_]; zg = (xg - X0) / SC
    grid.append((obj(zg), zg))
grid.sort(key=lambda q: q[0]); runs = []
for _, z0 in grid[:3]:  # multiarranque desde los 3 mejores puntos de la rejilla
    sim = np.vstack([z0, z0 + np.eye(12)])
    runs.append(minimize(obj, z0, method="Nelder-Mead", options={"maxfev": 500, "xatol": 0.01, "fatol": 1e-4, "initial_simplex": sim}))
r = min(runs, key=lambda q: q.fun); r.nfev = sum(q.nfev for q in runs) + len(grid)
zz = np.concatenate([np.zeros(9), r.x[9:]]) if SOLO else r.x
x = np.clip(X0 + zz * SC, LO, HI); a1, b1, mpu1 = evaluate(x)
res = {"parametros": dict(zip(KEYS, [round(float(v), 3) for v in x[:9]])),
       "colocacion_referencia": {"giro_z": round(float(x[9]), 2), "tx": round(float(x[10]), 3), "ty": round(float(x[11]), 3)}, "cotas": {k: [float(l), float(h)] for k, l, h in zip(KEYS + ["ref_giro", "ref_tx", "ref_ty"], LO, HI)},
       "v11": {"maestro_a_NIH_u": a0, "NIH_a_maestro_u": b0, "size_igual_longitud": mpu0},
       "v12": {"maestro_a_NIH_u": a1, "NIH_a_maestro_u": b1, "size_igual_longitud": mpu1},
       "evaluaciones": int(r.nfev), "s": round(time.time() - t, 1), "regularizacion": 0.05,
       "nota": "Distancias en unidades del modelo con la referencia escalada a igual longitud máxima (supuesto 10 mm)."}
Path(sys.argv[1]).write_text(json.dumps(res, indent=1, ensure_ascii=False)); print(json.dumps(res, indent=1, ensure_ascii=False))
