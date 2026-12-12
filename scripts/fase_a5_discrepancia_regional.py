"""Fase A.5 · discrepancia regional v1.x frente a la referencia NIH CS16 (en el marco alineado de A.4).
Para cada punto de la superficie del maestro se lee la SDF del volumen NIH (exacta n192): d>0 = el maestro sobresale
de la referencia (más voluminoso), d<0 = queda dentro. Se agrupa por la región v1.x más cercana (centros de anclas).
Las cifras son proporciones a igual longitud máxima (supuesto 10 mm): NO medidas absolutas del espécimen.
Uso: python scripts/fase_a5_discrepancia_regional.py [version] > json"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume
from studio.cine3d import volumes as Vol

ver = sys.argv[1] if len(sys.argv) > 1 else "1.1"
_, A = M.build({"heartbeat": False, "version": ver})
lo, hi = np.array([-26.0, -24.0, -14.0]), np.array([26.0, 28.0, 14.0]); n = 160
D, _ = sample_volume(A["outer_node"], lo, hi, n)
v, f = Vol.grid_to_mesh(D, lo, hi)
N = np.load("data/volumes/nih3d_cs16_exacta_n192.npy").astype(np.float32); m = Vol.meta("nih3d_cs16_exacta_n192")
nlo, nhi, nn = np.array(m["lo"]), np.array(m["hi"]), m["n"]
q = (v - nlo) / (nhi - nlo) * (nn - 1)
d = map_coordinates(N, [q[:, 2], q[:, 1], q[:, 0]], order=1, mode="nearest")
reg = {k: np.asarray(A[k], float) for k in ("mesencephalon", "forebrain", "hindbrain", "face", "heart", "liver", "hand_plate",
                                             "foot_plate", "tail", "dorsum", "cord")}
reg["trunk_dorsal_lumbar"] = np.asarray(A["cut_center"], float)
keys = list(reg); C = np.array([reg[k] for k in keys])
lab = np.argmin(((v[:, None, :] - C[None]) ** 2).sum(-1), 1)
mpu = A["mm_per_unit"]; out = {"version": ver, "mm_por_unidad": mpu, "global": {"media_mm": float(d.mean() * mpu),
       "frac_fuera_de_NIH": float((d > 0).mean())}, "regiones": {}}
for i, k in enumerate(keys):
    s = d[lab == i]
    out["regiones"][k] = {"n": int(s.size), "media_mm": round(float(s.mean() * mpu), 3), "p90_mm": round(float(np.percentile(s, 90) * mpu), 3),
                          "media_u": round(float(s.mean()), 2)}
print(json.dumps(out, indent=1, ensure_ascii=False))
