"""Fase A.2 · horneado del prototipo híbrido de la cabeza CS16 (determinista; sin servicios externos).
  1. SDF analítica v1.1 (superficie externa) → rejilla n³ en GPU (renderer.sample_volume)
  2. rejilla → malla (marching cubes) → OBJ editable (Blender u otra herramienta libre)
  3a. malla sin cambios → SDF (ida y vuelta: mide la fidelidad del canal)
  3b. malla refinada (Taubin + realce de relieve) → SDF
Uso: python scripts/fase_a2_hornear_cabeza.py OUT_DIR [--n 128]"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume
from studio.cine3d import volumes as V

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--n", type=int, default=128); a = ap.parse_args()
out = Path(a.out); out.mkdir(parents=True, exist_ok=True); n = a.n; T = {}
_, A = M.build({"heartbeat": False})
lo, hi = np.array(M.HEAD_BOX[0]) - 1.0, np.array(M.HEAD_BOX[1]) + 1.0
c = time.time(); D, _ = sample_volume(A["outer_node"], lo, hi, n); T["1_sdf_analitica_a_rejilla_gpu_s"] = round(time.time() - c, 2)
c = time.time(); v, f = V.grid_to_mesh(D, lo, hi); T["2_marching_cubes_s"] = round(time.time() - c, 2)
V.save_obj(out / f"cabeza_cs16_v11_n{n}_cruda.obj", v, f, "cabeza CS16 v1.1 · malla cruda (marching cubes)")
prov = {"license": "propio", "source": "8bitsMedicine · derivado de la SDF analítica embryo_cs16 v1.1 (sin activos externos)",
        "box": M.HEAD_BOX, "stage": "Carnegie 16"}
c = time.time(); S0 = V.mesh_to_sdf(v, f, lo, hi, n); T["3a_malla_a_sdf_s"] = round(time.time() - c, 2)
m0 = V.save(f"cs16_cabeza_idavuelta_n{n}", S0, lo, hi, {**prov, "method": "marching cubes → SDF (KD-tree + relleno)"})
c = time.time(); vr = V.refine_mesh(v, f, enhance=0.9); T["3b_refinado_malla_s"] = round(time.time() - c, 2)
V.save_obj(out / f"cabeza_cs16_v11_n{n}_refinada.obj", vr, f, "cabeza CS16 · refinado algorítmico (Taubin + realce)")
c = time.time(); S1 = V.mesh_to_sdf(vr, f, lo, hi, n); T["3b_malla_a_sdf_s"] = round(time.time() - c, 2)
m1 = V.save(f"cs16_cabeza_refinada_n{n}", S1, lo, hi, {**prov, "method": "marching cubes → Taubin(8; 0,5/−0,53) + realce 0,9 → SDF"})
err = np.abs(S0 - D)[np.abs(D) < (hi - lo).min() / n * 3]
res = {"n": n, "voxel_u": float((hi - lo).max() / (n - 1)), "voxel_um": float((hi - lo).max() / (n - 1) * M.build({})[1]["mm_per_unit"] * 1000),
       "vertices": int(len(v)), "triangles": int(len(f)), "tiempos": T, "bytes_textura_f32": int(n ** 3 * 4), "bytes_disco_f16": int(n ** 3 * 2),
       "error_idavuelta_cerca_superficie_u": {"medio": float(err.mean()), "p95": float(np.percentile(err, 95)), "max": float(err.max())},
       "volumenes": [m0["name"], m1["name"]]}
(out / f"horneado_n{n}.json").write_text(json.dumps(res, indent=1, ensure_ascii=False)); print(json.dumps(res, indent=1, ensure_ascii=False))
