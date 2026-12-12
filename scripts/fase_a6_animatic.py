"""Fase A.6 · animatic de baja resolución y hoja de contacto temporal.

    python3 scripts/fase_a6_animatic.py PLAN OUT_DIR [--fps 6] [--ss 1] [--cols 6]

Dibuja la secuencia completa a `fps` (por defecto 6) con supermuestreo `ss` (1 = rápido) a la resolución interna del
plan, guarda los fotogramas, un MP4 de baja resolución y `HOJA_TEMPORAL.png` (fotogramas ordenados en el tiempo).
"""
import argparse
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from studio.cine3d.director import Director  # noqa: E402


def sheet(frames, times, out, cols=6, w=180, title=""):
    h = int(w * frames[0].shape[0] / frames[0].shape[1]); rows = (len(frames) + cols - 1) // cols
    S = Image.new("RGB", (cols * (w + 6) + 6, rows * (h + 22) + 34), (6, 9, 20)); d = ImageDraw.Draw(S)
    d.text((8, 8), title, fill=(240, 220, 180))
    for i, (f, t) in enumerate(zip(frames, times)):
        x, y = 6 + (i % cols) * (w + 6), 30 + (i // cols) * (h + 22)
        S.paste(Image.fromarray(f).resize((w, h), Image.NEAREST), (x, y)); d.text((x, y + h + 3), f"{t:5.2f} s", fill=(180, 190, 210))
    S.save(out)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("out")
    ap.add_argument("--fps", type=float, default=6); ap.add_argument("--ss", type=int, default=1); ap.add_argument("--cols", type=int, default=6)
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    plan = json.loads(Path(a.plan).read_text())
    D = Director(plan, ss=a.ss); _, T = D.timeline(); n = int(round(T * a.fps))
    frames, times = [], []; t0 = time.time()
    for k in range(n):
        t = k / a.fps; img, _ = D.frame(t)
        Image.fromarray(img).save(out / f"{k:04d}.png"); frames.append(img); times.append(t)
    el = time.time() - t0
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(a.fps), "-i", str(out / "%04d.png"),
                    "-vf", "scale=540:960:flags=neighbor", "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out / "animatic.mp4")], check=True)
    step = max(1, len(frames) // 24)
    sheet(frames[::step], times[::step], out / "HOJA_TEMPORAL.png", a.cols, title=f"{plan.get('title')} · animatic {a.fps} fps · ss{a.ss}")
    print(json.dumps({"frames": n, "s": round(el, 1), "s_per_frame": round(el / n, 3)}))


if __name__ == "__main__":
    main()
