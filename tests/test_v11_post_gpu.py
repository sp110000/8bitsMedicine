"""La posproducción en GPU reproduce la de CPU (sin grano: el grano usa otro generador, misma distribución)."""
import json
from pathlib import Path

import numpy as np
from PIL import Image

from studio import worlds
from studio.render import post
from studio.render.post_gpu import GPUPost
from studio.render.sdf_pbr import PBRRenderer
from studio.render.shot import camera_at

ROOT = Path(__file__).resolve().parents[1]


def test_post_gpu_equivale_a_cpu():
    spec = json.loads((ROOT / "projects/bysp/molecular/B1_bicapa.shot.json").read_text())
    W, H = 108, 192; w = worlds.build(spec["world"]["type"], spec["world"]["params"])
    R = PBRRenderer(w.scene(), w=54, h=96, ss=1, steps=120, feature=w.FEATURE, meters_per_unit=w.METERS_PER_UNIT, env=spec["env"],
                    far=spec["far"], material_override=spec["material_override"])
    G = GPUPost(R, W, H); st = w.state(1.0); eye, tgt, fov, roll, up = camera_at(spec, w, st, 1.0)
    lens = {"focal_mm": 50, "subject_mm": 3000, "fstop": 4.0, "focus": float(np.linalg.norm(np.subtract(tgt, eye)))}
    g = dict(spec.get("grade") or {}, grain=0)
    a = R.render(1.0, eye, tgt, fov=fov, roll=roll, up=up)
    cpu = np.asarray(Image.fromarray(post.finish(a, lens=lens, grade=g, frame=24)[0]).resize((W, H), Image.LANCZOS)).astype(int)
    gpu = G.finish(R.render(1.0, eye, tgt, fov=fov, roll=roll, up=up, readback=False), lens=lens, grade=g, frame=24)[0].astype(int)
    assert gpu.shape == cpu.shape and np.abs(gpu - cpu).mean() < 0.5 and np.abs(gpu - cpu).max() <= 8
