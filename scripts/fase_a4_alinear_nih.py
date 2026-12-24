"""Fase A.4 · alineación reproducible de la malla NIH 3D CS16 al marco del embrión maestro v1.1.
NO modifica el original. Pasos (deterministas):
  1. rotación 180° sobre Y (la vista −Z de la malla coincide con la lateral +Z de v1.1: cara a −X, dorso a +X)
  2. escala uniforme: longitud mayor (diámetro de la envolvente convexa) = la de v1.1 (supuesto: 10 mm;
     la longitud real del espécimen NO consta en la ficha)
  3. búsqueda en rejilla de rotación sobre Z (±40°, paso 2°) y traslación que minimiza la distancia media |SDF v1.1|
     en 20 000 puntos de la superficie NIH (alineación de forma, no anatómica)
Salida: OBJ alineado (derivado, CC BY 4.0 con atribución) + JSON con la transformación exacta.
Uso: python scripts/fase_a4_alinear_nih.py STL OUT_DIR"""
import hashlib, json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import ConvexHull
from scipy.spatial.distance import pdist
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fase_a4_auditar_malla import read_stl, weld
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume
from studio.cine3d import volumes as Vol

stl, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
_, _, T = read_stl(stl); V, F = weld(T)
_, A = M.build({"heartbeat": False})
lo, hi = np.array([-26.0, -24.0, -14.0]), np.array([26.0, 28.0, 14.0]); n = 160
D, _ = sample_volume(A["outer_node"], lo, hi, n)


def sdf(P):
    q = (P - lo) / (hi - lo) * (n - 1)
    return map_coordinates(D, [q[:, 2], q[:, 1], q[:, 0]], order=1, mode="nearest")


def diam(P):
    H = P[ConvexHull(P).vertices]; return float(pdist(H).max())


Ry = np.diag([-1.0, 1.0, -1.0])
V1 = V @ Ry.T
gl_nih = diam(V1); s = A["greatest_length_units"] / gl_nih
V1 = (V1 - V1.mean(0)) * s
rng = np.random.default_rng(0); S = V1[rng.choice(len(V1), 20000, replace=False)]
best = (1e9, None)
for ang in np.arange(-40, 41, 2.0):
    a = np.radians(ang); Rz = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
    P = S @ Rz.T
    t = A["center"] - P.mean(0)
    for _ in range(25):  # descenso por coordenadas sobre la traslación
        for k in range(3):
            for d in (-0.5, 0.5, -0.1, 0.1):
                tt = t.copy(); tt[k] += d
                if np.abs(sdf(P + tt)).mean() < np.abs(sdf(P + t)).mean(): t = tt
    e = float(np.abs(sdf(P + t)).mean())
    if e < best[0]: best = (e, (ang, t, Rz))
e, (ang, t, Rz) = best
Va = (V1 @ Rz.T) + t
mpu = A["mm_per_unit"]
d = sdf(Va)
res = {"origen": str(stl), "sha256_origen": hashlib.sha256(stl.read_bytes()).hexdigest(),
       "paso1_rotacion_Y_grados": 180, "diametro_original_unidades_stl": gl_nih, "escala": s,
       "supuesto_longitud_mm": round(A["greatest_length_units"] * mpu, 3), "paso3_rotacion_Z_grados": float(ang),
       "traslacion": t.tolist(), "centrado_previo": "restar centroide de vértices",
       "mm_por_unidad_stl_si_supuesto_correcto": round(s * mpu, 5),
       "distancia_media_superficie_NIH_a_v11_mm": round(float(np.abs(d).mean() * mpu), 3),
       "p95_mm": round(float(np.percentile(np.abs(d), 95) * mpu), 3), "max_mm": round(float(np.abs(d).max() * mpu), 3),
       "fraccion_NIH_fuera_de_v11": round(float((d > 0).mean()), 3)}
Vol.save_obj(out / "nih3d_cs16_alineada.obj", Va, F, "Derivado de NIH 3D 3DPX-016953 v3.02 (CC BY 4.0). Atribución: Carnegie Collection of "
             "Embryology, Archives of the Human Developmental Anatomy Center, National Museum of Health and Medicine, Silver Spring, MD; "
             "modelo de kbrowne (NIH 3D). Cambios: rotación, escala uniforme y traslación (ver alineacion.json).")
np.save(out / "nih3d_cs16_alineada_V.npy", Va); np.save(out / "nih3d_cs16_F.npy", F)
(out / "alineacion.json").write_text(json.dumps(res, indent=1, ensure_ascii=False)); print(json.dumps(res, indent=1, ensure_ascii=False))
