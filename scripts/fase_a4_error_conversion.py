"""Fase A.4 · error de conversión malla NIH (alineada) → volumen SDF n128/n192: distancia entre superficies (mm),
Hausdorff, error angular de normales y pérdida de relieve (curvatura media discreta: percentil 95). Uso: python … DERIV_DIR OUT_JSON"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d import volumes as V
from studio.cine3d.masters import embryo_cs16 as M
d = Path(sys.argv[1]); Va = np.load(d / "nih3d_cs16_alineada_V.npy"); F = np.load(d / "nih3d_cs16_F.npy")
mpu = M.build({"heartbeat": False})[1]["mm_per_unit"]
def normals(Vx, Fx): return V.vertex_normals(Vx, Fx)
def curv(Vx, Fx):  # |laplaciano uniforme| / longitud media de arista ≈ curvatura (relativa)
    nb = [[] for _ in range(len(Vx))]
    for a, b in ((0, 1), (1, 2), (2, 0)):
        for i, j in zip(Fx[:, a], Fx[:, b]): nb[i].append(j); nb[j].append(i)
    L = np.array([Vx[list(set(n))].mean(0) - Vx[i] for i, n in enumerate(nb)])
    return np.linalg.norm(L, axis=1)
Na = normals(Va, F); ta = cKDTree(Va); ca = curv(Va, F); res = {}
for nm in ("nih3d_cs16_n128", "nih3d_cs16_n192", "nih3d_cs16_paridad_n192", "nih3d_cs16_exacta_n192"):
    S, m = V.load(nm); n = m["n"]; vb, fb = V.grid_to_mesh(S, m["lo"], m["hi"]); Nb = normals(vb, fb)
    d1, i1 = ta.query(vb); d2, _ = cKDTree(vb).query(Va)
    ang = np.degrees(np.arccos(np.clip((Nb * Na[i1]).sum(1), -1, 1)))
    cb = curv(vb, fb); vox = (np.array(m["hi"]) - np.array(m["lo"])).max() / (n - 1)
    res[nm] = {"voxel_um": round(vox * mpu * 1000, 1), "media_um": round(float(d1.mean() * mpu * 1000), 1),
              "p95_um": round(float(np.percentile(d1, 95) * mpu * 1000), 1), "hausdorff_um": round(float(max(d1.max(), d2.max()) * mpu * 1000), 1),
              "normal_media_grados": round(float(ang.mean()), 2), "normal_p95_grados": round(float(np.percentile(ang, 95)), 2),
              "curvatura_p95_original_rel": round(float(np.percentile(ca / np.median(ca), 95)), 2),
              "curvatura_p95_volumen_rel": round(float(np.percentile(cb / np.median(cb), 95)), 2),
              "vertices_superficie_volumen": int(len(vb)),
              "nota": "distancias a VÉRTICES del original (arista media ≈ 77 µm): suelo de medida ≈ 20–30 µm; curvatura relativa no comparable entre teselaciones"}
    print(nm, res[nm], flush=True)
Path(sys.argv[2]).write_text(json.dumps(res, indent=1))
