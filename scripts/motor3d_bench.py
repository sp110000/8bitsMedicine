"""Banco de rendimiento reproducible del motor 3D: el mismo fotograma de un plano, renderizado varias veces, con
variantes declaradas (entorno, parámetros del mundo) → mediana de s/fotograma sin la compilación JIT, pasos de SDF
por píxel y carga de CPU al medir. Sirve para comparar antes/después con el mismo plano y la misma cámara.

    python3 scripts/motor3d_bench.py SPEC --frame 96 --scale 0.5 --reps 3 [--variants '[{"name":..,"env":{..},"params":{..}}]']
                                     [--png salida.png]
Resultado: una línea JSON por variante (y en output/v11/state/motor3d_bench.jsonl).
"""
import argparse
import json
import os
import statistics
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio import worlds  # noqa: E402
from studio.render import post  # noqa: E402
from studio.render.sdf_pbr import PBRRenderer  # noqa: E402
from studio.render.shot import camera_at  # noqa: E402

LOG = ROOT / "output/v11/state/motor3d_bench.jsonl"


def bench(spec, frame, scale, reps, var):
    p = dict(spec["world"].get("params") or {}, **var.get("params", {}))
    world = worlds.build(spec["world"]["type"], p)
    W, H = [max(16, int(round(x * scale))) for x in spec.get("size", [540, 960])]
    env = dict(spec.get("env") or {}, **var.get("env", {}))
    t0 = time.time()
    R = PBRRenderer(world.scene(), w=W, h=H, ss=int(var.get("ss", spec.get("ss", 1))), steps=int(spec.get("steps", 180)),
                    feature=world.FEATURE, meters_per_unit=world.METERS_PER_UNIT, env=env, far=spec.get("far"),
                    trans_override=spec.get("transparency"), prepass=int(var.get("prepass", spec.get("prepass", 0))),
                    material_override=spec.get("material_override"))
    fps = float(spec.get("fps", 24)); t = frame / fps; tw = float(spec.get("t0", 0.0)) + t
    st = world.state(tw); world.apply(R, st); eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
    times, la = [], []
    for k in range(reps + 2):                       # 2 primeras: compilación JIT de las dos variantes del sombreador
        a = time.time(); aov = R.render(tw, eye, tgt, fov=fov, roll=roll, up=up, cut=spec.get("cut")); d = time.time() - a
        if k >= 2 or reps <= 0:                     # reps 0: vista previa (tiempo con JIT incluido, no comparable)
            times.append(d); la.append(os.getloadavg()[0])
        if reps <= 0:
            break
    lens = dict(spec.get("lens") or {})
    if lens.get("focus_on"):
        fo = lens.pop("focus_on")
        lens["focus"] = float(np.linalg.norm((np.asarray(tgt, float) if fo == "target" else world.anchors(st)[fo]) - eye))
    img, _ = post.finish(aov, ss=int(var.get("ss", spec.get("ss", 1))), lens=lens if lens.get("fstop") else None,
                         grade=spec.get("grade"), frame=frame)
    return {"spec": spec["id"], "variante": var.get("name", "base"), "fotograma": frame, "tam": [W, H],
            "s_mediana": round(statistics.median(times), 3), "s": [round(x, 3) for x in times],
            "pasos_sdf_px": round(R.last_steps, 1), "carga": round(float(np.mean(la)), 2), "init_s": round(time.time() - t0, 1),
            "fecha": time.strftime("%Y-%m-%dT%H:%M:%S")}, img


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("spec"); ap.add_argument("--frame", type=int, default=0); ap.add_argument("--scale", type=float, default=0.5)
    ap.add_argument("--reps", type=int, default=3); ap.add_argument("--variants", default='[{"name": "base"}]')
    ap.add_argument("--png", default=None)
    a = ap.parse_args()
    spec = json.loads(Path(a.spec).read_text(encoding="utf-8")); imgs = []
    LOG.parent.mkdir(parents=True, exist_ok=True)
    for var in json.loads(a.variants):
        rec, img = bench(spec, a.frame, a.scale, a.reps, var); imgs.append(img)
        print(json.dumps(rec, ensure_ascii=False), flush=True)
        with LOG.open("a") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    if a.png:
        Image.fromarray(np.concatenate(imgs, 1)).save(a.png)


if __name__ == "__main__":
    main()
