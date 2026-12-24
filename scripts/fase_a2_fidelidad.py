"""Fidelidad geométrica del canal híbrido: distancia entre las superficies cero de A (SDF analítica, malla de
referencia a 2× resolución) y B (volumen horneado), restringida a la caja de la cabeza. Uso: python … VOL_NAME..."""
import json, sys
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from scipy.spatial import cKDTree
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume
from studio.cine3d import volumes as V
_, A = M.build({"heartbeat": False}); lo, hi = np.array(M.HEAD_BOX[0]), np.array(M.HEAD_BOX[1])
glo, ghi = lo - 1, hi + 1
Dref, _ = sample_volume(A["outer_node"], glo, ghi, 256)  # referencia a 2× resolución
va, fa = V.grid_to_mesh(Dref, glo, ghi)
inbox = lambda P: np.all((P > lo + 0.5) & (P < hi - 0.5), 1)
Pa = va[inbox(va)]; ta = cKDTree(Pa); res = {}
for name in sys.argv[1:]:
    S, m = V.load(name); vb, fb = V.grid_to_mesh(S, m["lo"], m["hi"]); Pb = vb[inbox(vb)]
    d1, _ = ta.query(Pb); d2, _ = cKDTree(Pb).query(Pa); mpu = A["mm_per_unit"] * 1000
    res[name] = {"B_a_A_medio_um": round(float(d1.mean() * mpu), 1), "B_a_A_p95_um": round(float(np.percentile(d1, 95) * mpu), 1),
                 "Hausdorff_um": round(float(max(d1.max(), d2.max()) * mpu), 1), "voxel_um": round(float((ghi - glo).max() / (m["n"] - 1) * mpu), 1)}
    print(name, res[name], flush=True)
Path("output/fase_a2/fidelidad.json").write_text(json.dumps(res, indent=1))
