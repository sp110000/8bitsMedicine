"""Prueba de concepto Blender · paso 1 (motor propio): exporta mallas y cámara del plano P02 del EP00.

    python3 scripts/blender/preparar_cs16.py <salida>
Escribe: motor_cs16.obj (SDF del motor, marching cubes), nih_cs16.obj (NIH 3D alineado, CC BY 4.0, si existe),
camara.json (ojo, blanco, fov, resolución) y anclas.json (rótulos aprobados en coordenadas de escena).
"""
import json, shutil, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT))
from studio.cine3d.director import Director, camera_at
from studio.cine3d.mechanisms import MECHANISMS
from studio.cine3d.renderer import export_obj

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
P = json.loads((ROOT / "plans/ep00/ep00_prologo.json").read_text(encoding="utf-8"))
D = Director(P); s = {x["id"]: x for x in D.plan["shots"]}["P02"]; ts = 4.0
root, A, _ = D.scene(s["scene"])
eye, tgt, fov, roll, up = camera_at(s["camera"], ts / s["dur"], A, {}, ts)
(out / "camara.json").write_text(json.dumps({"eye": eye.tolist(), "target": tgt.tolist(), "fov_v": fov, "up": up.tolist(),
                                             "res": [1080, 1920], "plano": "P02", "t": ts}))
(out / "anclas.json").write_text(json.dumps({"miembro superior": A["e.hand_plate"].tolist(), "miembro inferior": A["e.foot_plate"].tolist(),
                                             "mm_per_unit": float(A["e.mm_per_unit"])}))
print(export_obj(root, out / "motor_cs16.obj", [-20, -18, -12], [26, 22, 12], n=220))
nih = ROOT / "output/fase_a4/derivados/nih3d_cs16_alineada.obj"
if nih.exists(): shutil.copyfile(nih, out / "nih_cs16.obj"); print("nih ok")
