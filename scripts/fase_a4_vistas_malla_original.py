"""Fase A.4 · B: malla NIH 3D ORIGINAL (sólo transformación rígida + escala, sin conversión a SDF) rasterizada
con las mismas cámaras del plan A/C. Sombreado neutro simple (otro renderer: la luz es comparable, no idéntica).
Uso: python scripts/fase_a4_vistas_malla_original.py PLAN DERIV_DIR OUT_DIR [ESCENA=A]"""
import json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fase_a4_malla_vista import render_mesh
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import look_at_orbit
plan = json.loads(Path(sys.argv[1]).read_text()); d = Path(sys.argv[2]); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
V = np.load(d / "nih3d_cs16_alineada_V.npy"); F = np.load(d / "nih3d_cs16_F.npy")
_, A = M.build({"heartbeat": False}); log = []; esc = sys.argv[4] if len(sys.argv) > 4 else "A"
for s in plan["shots"]:
    if s["scene"] != esc or not s["id"].startswith("N_"): continue
    c = s["camera"]; t = c["target"]; tgt = np.asarray(A[t.split(".", 1)[1]] if isinstance(t, str) else t, float)
    eye = np.asarray(look_at_orbit(tgt.tolist(), c["dist"], c["yaw"], c["pitch"]), float)
    t0 = time.time(); img = render_mesh(V, F, eye, tgt, (0, 1, 0), 540, 960, c.get("fov", 40), key=tuple(eye - tgt + np.array([0, 30, 0])))
    dt = time.time() - t0; name = s["id"][:-2] + "_B"; Image.fromarray(img).save(out / f"{name}.png")
    log.append({"still": name, "s": round(dt, 3)}); print(name, round(dt, 3), flush=True)
(out / "tiempos_raster.json").write_text(json.dumps(log, indent=1))
