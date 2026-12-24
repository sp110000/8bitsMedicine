"""Fase A.4 · hornea la malla NIH 3D CS16 ALINEADA (derivado reproducible) a volúmenes SDF (canal A.2).
Uso: python scripts/fase_a4_hornear_nih.py DERIV_DIR --n 128 [--n 192]"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d import volumes as V
ap = argparse.ArgumentParser(); ap.add_argument("d"); ap.add_argument("--n", type=int, action="append"); ap.add_argument("--signo", default="pseudonormal"); ap.add_argument("--exacta", action="store_true"); a = ap.parse_args()
d = Path(a.d); Va = np.load(d / "nih3d_cs16_alineada_V.npy"); F = np.load(d / "nih3d_cs16_F.npy"); al = json.loads((d / "alineacion.json").read_text())
lo = Va.min(0) - 1.0; hi = Va.max(0) + 1.0; side = (hi - lo).max(); c = (lo + hi) / 2; lo, hi = c - side / 2, c + side / 2  # caja cúbica: vóxel isótropo
res = {}
for n in a.n or [128]:
    t = time.time(); S = V.mesh_to_sdf(Va, F, lo, hi, n, sign=a.signo, exact=a.exacta); dt = time.time() - t
    nm = f"nih3d_cs16_n{n}" if a.signo == "pseudonormal" else (f"nih3d_cs16_{a.signo}_exacta_n{n}" if a.signo != "paridad" and a.exacta else (f"nih3d_cs16_exacta_n{n}" if a.exacta else f"nih3d_cs16_{a.signo}_n{n}"))
    m = V.save(nm, S, lo, hi, {
        "license": "CC-BY-4.0", "source": "NIH 3D 3DPX-016953 v3.02 «Carnegie Human Embryo Stage 16» (kbrowne); segmentación del embrión "
        "de estadio 16 de la Carnegie Collection of Embryology, Archives of the Human Developmental Anatomy Center, National Museum of "
        "Health and Medicine, Silver Spring, MD", "url": "https://3d.nih.gov/entries/3DPX-016953",
        "sha256_stl_original": al["sha256_origen"], "transformacion": "alineacion.json (rotación Y 180°, escala, rotación Z, traslación)",
        "cambios": f"alineación rígida + escala uniforme; conversión malla→SDF (signo: {a.signo}; distancia exacta a triángulos cerca de la superficie: {a.exacta}); sin edición de forma", "stage": "Carnegie 16"})
    res[nm] = {"malla_a_sdf_s": round(dt, 1), "voxel_u": float(side / (n - 1)), "bytes_f16": n ** 3 * 2, "bytes_textura_f32": n ** 3 * 4, "sha256": m["sha256"]}
    print(nm, res[nm], flush=True)
fp = d / "horneado_nih.json"; old = json.loads(fp.read_text()) if fp.exists() else {}; old.update({str(k): v for k, v in res.items()}); fp.write_text(json.dumps(old, indent=1))
