"""Fase A.2 · variante B2 «esculpida por guion» de la cabeza CS16: pinceles de malla reproducibles sobre la malla
cruda del canal híbrido. NO es el trabajo de un escultor: demuestra que el canal admite edición de malla.
  - surco nasolagrimal (UNSW CS16, literal: «nasolacrimal groove»), del ángulo medial del ojo a la fosita nasal;
  - surco faríngeo 2 (entre arcos 2 y 3), extremo dorsal.
Uso: python scripts/fase_a2_esculpir_cabeza.py OUT_DIR [--n 128]"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d import volumes as V
ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--n", type=int, default=128); a = ap.parse_args()
out = Path(a.out); n = a.n
v, f = V.load_obj(out / f"cabeza_cs16_v11_n{n}_cruda.obj"); _, A = M.build({"heartbeat": False})
eye, nas = A["eye"], A["nasal_pit"]; T = {}
c = time.time()
for sg in (1, -1):
    e = eye * [1, 1, sg]; p = nas * [1, 1, sg]
    mid = (e + p) / 2 + np.array([0.6, 0.0, 0.5 * sg])  # la curva sigue la superficie entre maxilar y nasal lateral
    v = V.brush_curve(v, f, [e + [-1.2, -1.0, 0], mid, p + [0.6, 0.6, 0]], depth=-0.45, width=0.42)
    g23 = [np.array([-6.9, 0.0, 4.7 * sg]), np.array([-5.4, 3.0, 4.95 * sg]), np.array([-3.9, 5.4, 4.6 * sg])]
    v = V.brush_curve(v, f, g23, depth=-0.4, width=0.38)
T["pinceles_s"] = round(time.time() - c, 3)
V.save_obj(out / f"cabeza_cs16_v11_n{n}_esculpida.obj", v, f, "cabeza CS16 · pinceles: surco nasolagrimal + surco faríngeo 2")
lo, hi = np.array(M.HEAD_BOX[0]) - 1.0, np.array(M.HEAD_BOX[1]) + 1.0
c = time.time(); S = V.mesh_to_sdf(v, f, lo, hi, n); T["malla_a_sdf_s"] = round(time.time() - c, 2)
m = V.save(f"cs16_cabeza_esculpida_n{n}", S, lo, hi, {"license": "propio", "stage": "Carnegie 16", "box": M.HEAD_BOX,
           "source": "8bitsMedicine · malla cruda de embryo_cs16 v1.1 + pinceles de guion (sin activos externos)",
           "method": "brush_curve: surco nasolagrimal (UNSW CS16 literal) y surco faríngeo 2 ⚑ geometría aproximada"})
print(json.dumps({"tiempos": T, "volumen": m["name"]}, ensure_ascii=False))
