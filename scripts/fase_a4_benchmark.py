"""Fase A.4 · benchmark (CPU, llvmpipe). Mismo fotograma repetido tras calentamiento; 540×960, ss=2.
Línea A: superficie v1.1 analítica vs volumen NIH (n128, n192). Línea B: C-1 v1.1 vs multicapa (B), corte (C), revelación (D).
Uso: python scripts/fase_a4_benchmark.py OUT_JSON [reps]"""
import json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d import library
from studio.cine3d.renderer import Renderer3D, look_at_orbit, gl_info, MULTI_TRANS
reps = int(sys.argv[2]) if len(sys.argv) > 2 else 5
R = {"gl": gl_info(), "resolucion": "540x960 ss2", "repeticiones": reps}
def bench(root, eye, tgt, setup=None, cut=None, **kw):
    t = time.time(); r = Renderer3D(root, 540, 960, "neutro", ss=2, **kw); tc = time.time() - t
    if setup: setup(r)
    r.render(0.4, eye, tgt, cut=cut); ts = []
    for _ in range(reps):
        t = time.time(); r.render(0.4, eye, tgt, cut=cut); ts.append(time.time() - t)
    return {"s_fotograma_mediana": round(float(np.median(ts)), 3), "min": round(min(ts), 3), "max": round(max(ts), 3),
            "compilacion_s": round(tc, 2), "bytes_textura": int(r.vol_bytes)}
# --- Línea A
from studio.cine3d.masters import embryo_cs16 as M
_, A = M.build({"heartbeat": False}); tgt = A["center"].tolist(); eye = look_at_orbit(tgt, 62, 0, 0)
emb = lambda p: library.compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"heartbeat": False, **p}}]})[0]
R["linea_A"] = {"A_v11_completo": bench(emb({}), eye, tgt), "A_v11_superficie": bench(emb({"surface_only": True}), eye, tgt)}
for nm in ("nih3d_cs16_n128", "nih3d_cs16_n192", "nih3d_cs16_exacta_n192"):
    try: R["linea_A"][f"C_{nm}"] = bench(emb({"body_volume": nm}), eye, tgt)
    except Exception as e: R["linea_A"][f"C_{nm}"] = {"error": str(e)[:120]}
# --- Línea B
c1 = library.compose({"entities": [{"id": "b", "type": "tissue_block"}, {"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1", "max": 1}}]})[0]
it = [{"pos": [-2, 4, 0], "r": 6.0, "dir": [1, 0, 0.2], "phase": 1.3, "mot": 0.0}]
setup = lambda r: r.set_instances("c1", it)
for nm, cam in (("frontal", look_at_orbit([-2, 4, 0], 34, 15, 12)), ("primer_plano", look_at_orbit([-1.2, 3.7, 0.9], 15, 15, 12))):
    tg = [-2, 4, 0] if nm == "frontal" else [-1.2, 3.7, 0.9]
    R[f"linea_B_{nm}"] = {
        "A_v11_una_capa": bench(c1, cam, tg, setup),
        "B_multicapa_3": bench(c1, cam, tg, setup, layers=3, trans_override=MULTI_TRANS),
        "C_corte": bench(c1, cam, tg, setup, cut=[0, 0, 1, 0.89, -2, 4, 0, 7.2], layers=3, trans_override=MULTI_TRANS),
        "D_revelacion": bench(c1, cam, tg, setup, layers=3, trans_override=MULTI_TRANS, focus="nucleolus_peach"),
        "B_multicapa_2": bench(c1, cam, tg, setup, layers=2, trans_override=MULTI_TRANS)}
Path(sys.argv[1]).write_text(json.dumps(R, indent=1, ensure_ascii=False)); print(json.dumps(R, indent=1, ensure_ascii=False))
