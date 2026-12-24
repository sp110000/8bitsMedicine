"""Fase A.6 · render final de una prueba (MP4 1080×1920, 24 fps, H.264, sin audio) con registro de tiempos/recursos.

    python3 scripts/fase_a6_render.py PLAN OUT_DIR [--ss 2]
"""
import argparse, json, resource, sys, time, platform
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.cine3d.director import render_plan  # noqa: E402

ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("out"); ap.add_argument("--ss", type=int, default=2)
a = ap.parse_args(); plan = json.loads(Path(a.plan).read_text()); t0 = time.time()
meta = render_plan(plan, a.out, ss=a.ss, upscale=int(plan.get("upscale", 4)), log=lambda m: print(m, flush=True))
meta["wall_s"] = round(time.time() - t0, 1)
meta["max_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
from studio.cine3d.renderer import context
meta["gl"] = context().info.get("GL_RENDERER"); meta["cpu"] = platform.processor() or platform.machine()
Path(a.out, "registro_render.json").write_text(json.dumps(meta, indent=2, ensure_ascii=False, default=str))
print(json.dumps({k: meta[k] for k in ("mp4", "rendered", "s_per_frame", "wall_s", "max_rss_mb", "gl")}))
