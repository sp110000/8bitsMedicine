"""Producción de planos GÉNESIS: manifiesto JSON -> fotogramas PNG reanudables -> MP4 H.264 9:16 24 fps.

Uso:
    PYTHONPATH=. python3 -m studio.genesis render series/genesis/manifests/phase3_tests.json [--only A] [--preview]
    PYTHONPATH=. python3 -m studio.genesis qa     series/genesis/manifests/phase3_tests.json

Cada plano del manifiesto declara: escena (shader), duración, resolución interna, fotogramas clave de cámara
(t, eye, target, fov, roll) interpolados con Catmull-Rom (continuidad C1: sin tirones de velocidad),
desfase de tiempo de simulación, «look» de posproducción y la justificación narrativa del movimiento.
El render es determinista: mismo manifiesto + mismo código -> mismos fotogramas (salvo diferencias de driver GL).
"""
from __future__ import annotations
import json, time, subprocess, hashlib, os, zlib
from pathlib import Path
import numpy as np
import cv2

from .render import SceneRenderer, shader_source
from .post import finish

FPS = 24
OUT_W, OUT_H = 1080, 1920


def catmull(keys, t):
    """Interpola listas de floats en fotogramas clave [{t:..., v:[...]}] con Catmull-Rom uniforme."""
    ts = [k["t"] for k in keys]
    if t <= ts[0]:
        return np.array(keys[0]["v"], float)
    if t >= ts[-1]:
        return np.array(keys[-1]["v"], float)
    i = max(j for j in range(len(ts) - 1) if ts[j] <= t)
    p0 = np.array(keys[max(i - 1, 0)]["v"], float); p1 = np.array(keys[i]["v"], float)
    p2 = np.array(keys[i + 1]["v"], float); p3 = np.array(keys[min(i + 2, len(keys) - 1)]["v"], float)
    u = (t - ts[i]) / (ts[i + 1] - ts[i])
    u = u * u * (3 - 2 * u) if keys[i].get("ease") else u
    return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)


def camera_at(shot, t):
    v = catmull([{"t": k["t"], "v": k["eye"] + k["target"] + [k.get("fov", 40), k.get("roll", 0)], "ease": k.get("ease", False)}
                 for k in shot["camera"]], t)
    return v[0:3], v[3:6], float(v[6]), float(v[7])


def despeckle(img, thresh=0.25):
    """Sustituye píxeles aislados que difieren mucho de su mediana local (fallos de marcha de rayos)."""
    med = cv2.medianBlur(img, 3)
    bad = np.abs(img.astype(np.int16) - med.astype(np.int16)).max(-1) > int(thresh * 255)
    img[bad] = med[bad]
    return img


def render_shot(shot: dict, out_dir: Path, preview=False, log=print):
    out_dir = Path(out_dir); fdir = out_dir / ("frames_preview" if preview else "frames") / shot["id"]; fdir.mkdir(parents=True, exist_ok=True)
    w, h = shot.get("internal", [540, 960])
    if preview:
        w, h = w // 2, h // 2
    n = int(round(shot["duration"] * FPS))
    look = shot.get("look", {})
    r = SceneRenderer(shot["scene"], w, h)
    times, done = [], 0
    for i in range(n):
        fp = fdir / f"{i:05d}.png"
        if fp.exists():          # reanudación: los fotogramas ya terminados no se recalculan
            done += 1; continue
        t = i / FPS
        eye, tgt, fov, roll = camera_at(shot, t)
        t0 = time.time()
        raw = r.render(t + shot.get("time_offset", 0.0), eye, tgt, fov, roll, tuple(shot.get("params", [0, 0, 0])), ss=shot.get("ss", 1))
        img = finish(raw, look, OUT_W, OUT_H, seed=i + 1000 * (zlib.crc32(shot["id"].encode()) % 997))
        if shot.get("despeckle", True):
            img = despeckle(img)
        tmp = fdir / f".{i:05d}.tmp.png"
        cv2.imwrite(str(tmp), img[:, :, ::-1]); os.replace(tmp, fp)   # escritura atómica
        times.append(time.time() - t0)
        if i % 24 == 0:
            log(f"[{shot['id']}] {i+1}/{n}  {times[-1]:.2f}s/f")
    return {"frames": n, "resumed": done, "rendered": len(times),
            "sec_per_frame_mean": round(float(np.mean(times)), 3) if times else None,
            "sec_per_frame_max": round(float(np.max(times)), 3) if times else None,
            "internal_res": [w, h], "shader_sha1": hashlib.sha1(shader_source(shot["scene"]).encode()).hexdigest()[:12]}


def encode(shot_id: str, out_dir: Path, mp4: Path, crf=17, preview=False):
    fdir = Path(out_dir) / ("frames_preview" if preview else "frames") / shot_id
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(fdir / "%05d.png"),
           "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart",
           "-r", str(FPS), str(mp4)]
    subprocess.run(cmd, check=True)
    return mp4


def run_manifest(manifest_path, only=None, preview=False, log=print):
    man = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    out = Path(man["output_dir"]); out.mkdir(parents=True, exist_ok=True)
    bench_p = out / "benchmark.json"
    bench = json.loads(bench_p.read_text()) if bench_p.exists() else {}
    from studio.cine3d.renderer import gl_info
    for shot in man["shots"]:
        if only and shot["id"] not in only:
            continue
        t0 = time.time()
        stats = render_shot(shot, out, preview, log)
        mp4 = out / f"{man['prefix']}_{shot['id']}_1080x1920.mp4"
        encode(shot["id"], out, mp4, preview=preview)
        stats.update({"wall_sec": round(time.time() - t0, 1), "mp4": mp4.name, "mp4_bytes": mp4.stat().st_size,
                      "gl": gl_info(), "cpu_count": os.cpu_count(), "preview": preview})
        bench[shot["id"]] = stats
        bench_p.write_text(json.dumps(bench, indent=2, ensure_ascii=False))
        log(f"[{shot['id']}] listo -> {mp4.name} ({stats['wall_sec']} s)")
    return bench
