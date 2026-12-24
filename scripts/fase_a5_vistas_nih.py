"""Fase A.5 · referencia NIH (malla ORIGINAL, sólo transformaciones rígidas + escala) en el marco de la v1.2:
colocación del ajuste (giro z y traslación alrededor del centroide) y escala inversa del factor de igual longitud.
Rasteriza las mismas cámaras de los planos *_v12 (anclas de la v1.2). Luz neutra simple (otro renderer).
Uso: python scripts/fase_a5_vistas_nih.py PLAN AJUSTE.json OUT_DIR"""
import json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent)); sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from fase_a4_malla_vista import render_mesh
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import look_at_orbit
plan = json.loads(Path(sys.argv[1]).read_text()); aj = json.loads(Path(sys.argv[2]).read_text()); out = Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True)
V = np.load("output/fase_a4/derivados/nih3d_cs16_alineada_V.npy"); F = np.load("output/fase_a4/derivados/nih3d_cs16_F.npy")
c = aj["colocacion_referencia"]; g = np.radians(c["giro_z"]); C0 = V.mean(0)
Rz = np.array([[np.cos(g), -np.sin(g), 0], [np.sin(g), np.cos(g), 0], [0, 0, 1]])
V = ((V - C0) @ Rz.T + C0 + np.array([c["tx"], c["ty"], 0.0])) / aj["v12"]["size_igual_longitud"]
np.save(out / "nih_marco_v12_V.npy", V)
_, A = M.build({"heartbeat": False, "version": "1.2"}); log = []
for s in plan["shots"]:
    if not s["id"].endswith("_v12"): continue
    cam = s["camera"]; t = cam["target"]; tgt = np.asarray(A[t.split(".", 1)[1]] if isinstance(t, str) else t, float)
    eye = np.asarray(look_at_orbit(tgt.tolist(), cam["dist"], cam["yaw"], cam["pitch"]), float)
    t0 = time.time(); img = render_mesh(V, F, eye, tgt, (0, 1, 0), 540, 960, cam.get("fov", 40), key=tuple(eye - tgt + np.array([0, 30, 0])))
    name = s["id"].replace("_v12", "_nih"); Image.fromarray(img).resize((1080, 1920), Image.NEAREST).save(out / f"{name}.png")
    log.append({"still": name, "s": round(time.time() - t0, 3)}); print(name, flush=True)
(out / "tiempos_raster.json").write_text(json.dumps(log, indent=1))
