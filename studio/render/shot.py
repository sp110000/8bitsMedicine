"""Compilador de PLANOS declarativos → fotogramas máster limpios (reanudables y direccionados por contenido).

Especificación (JSON; sin código):
{
 "id": "kin_F", "profile": "cinematic", "world": {"type": "kinesin_transport", "params": {...}},
 "duration": 13.2, "fps": 24, "size": [1080, 1920], "ss": 2, "steps": 200,
 "camera": {"follow": "com" | "<ancla>" | null, "up": [0,1,0],
            "keys": [{"t": 0, "eye": [x,y,z], "target": [x,y,z], "fov": 46, "roll": 0}, ...]},   # relativas a follow
 "lens": {"focal_mm": 85, "fstop": 5.6, "subject_mm": 2000, "focus_on": "<ancla>"},
 "env": {...luces/medio...}, "grade": {...},
 "labels": [{"text": "kinesina-1", "anchor": "cabeza_unida", "t": [1.0, 3.5]}],
 "notes": {"science": "...", "time_scale": "ralentizado ~200×"}
}
Salida: <out>/<hash>/master/f00000.png … (sin texto) + labels/ (capa de rótulos, opcional) + shot.json (informe).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import resource
import time
from pathlib import Path

import numpy as np
from PIL import Image

from .. import worlds
from . import post

CODE_FILES = ["sdf_pbr.py", "scenegen.py", "post.py", "shot.py", "materials.py"]


def _canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def code_version():
    """Huella del código que determina los píxeles del máster (render + mundos moleculares + biblioteca)."""
    root = Path(__file__).resolve().parents[1]
    h = hashlib.sha256()
    files = [root / "render" / f for f in CODE_FILES] + sorted((root / "molecular").glob("*.py")) + \
        sorted((root / "worlds").glob("*.py")) + [root / "cine3d" / "sdf.py", root / "cine3d" / "looks.py", root / "cine3d" / "library.py"] + \
        sorted((root / "cine3d" / "masters").glob("*.py")) + [root.parent / "data" / "materials" / "bio_pbr.json"] + \
        sorted((root.parent / "data" / "molecular").glob("*.json"))
    for f in files:
        if f.exists():
            h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()[:16]


def shot_hash(spec):
    """Sólo lo que cambia los píxeles del máster (los rótulos y las notas no invalidan el render)."""
    keep = {k: v for k, v in spec.items() if k not in ("labels", "captions", "notes", "id", "title")}
    return hashlib.sha256((_canon(keep) + code_version()).encode()).hexdigest()[:20]


def _smooth(u):
    return u * u * (3 - 2 * u)


def _interp_keys(keys, t, field, default=None):
    ks = [k for k in keys if field in k] or None
    if not ks:
        return default
    if t <= ks[0]["t"]:
        return np.asarray(ks[0][field], float)
    for a, b in zip(ks, ks[1:]):
        if a["t"] <= t <= b["t"]:
            u = _smooth((t - a["t"]) / max(b["t"] - a["t"], 1e-6))
            # Catmull-Rom con tangentes de los vecinos (movimiento continuo, sin esquinas)
            i = ks.index(a)
            p0 = np.asarray(ks[max(i - 1, 0)][field], float); p1 = np.asarray(a[field], float)
            p2 = np.asarray(b[field], float); p3 = np.asarray(ks[min(i + 2, len(ks) - 1)][field], float)
            if p1.ndim == 0:
                return p1 + (p2 - p1) * u
            return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return np.asarray(ks[-1][field], float)


def camera_at(spec, world, st, t):
    cam = spec["camera"]; keys = cam["keys"]
    base = np.zeros(3)
    fol = cam.get("follow")
    if fol == "com":
        base = np.array([getattr(world, "com_smooth", lambda t: st.get("com_nm", 0.0))(t), 0.0, 0.0])
    elif fol:
        base = np.asarray(world.anchors(st)[fol], float)
    eye = base + _interp_keys(keys, t, "eye"); tgt = base + _interp_keys(keys, t, "target")
    fov = float(_interp_keys(keys, t, "fov", 40.0)); roll = math.radians(float(_interp_keys(keys, t, "roll", 0.0)))
    return eye, tgt, fov, roll, tuple(cam.get("up", [0, 1, 0]))


def render_shot(spec, out_root, frames=None, log=print, labels=True):
    """Renderiza (o reanuda) un plano. frames: subconjunto de índices (lotes distribuidos). Devuelve el informe."""
    from .sdf_pbr import PBRRenderer
    from ..cine3d.director import project
    hsh = shot_hash(spec); out = Path(out_root) / hsh; m_dir = out / "master"; l_dir = out / "labels"
    m_dir.mkdir(parents=True, exist_ok=True)
    fps = float(spec.get("fps", 24)); n = int(round(float(spec["duration"]) * fps)); W, H = spec.get("size", [540, 960]); ss = int(spec.get("ss", 1))
    todo = [i for i in (frames if frames is not None else range(n)) if not (m_dir / f"f{i:05d}.png").exists()]
    rep_f = out / "shot.json"
    report = json.loads(rep_f.read_text()) if rep_f.exists() else {"hash": hsh, "frames": n, "times_s": {}}
    report.update({"id": spec.get("id"), "spec": spec, "code_version": code_version(), "size": [W, H], "fps": fps, "ss": ss})
    if todo:
        wdef = worlds.get(spec["world"]["type"]); world = worlds.build(spec["world"]["type"], spec["world"].get("params"))
        t0 = time.time()
        R = PBRRenderer(world.scene(), w=W, h=H, ss=ss, steps=int(spec.get("steps", 180)), feature=world.FEATURE,
                        meters_per_unit=world.METERS_PER_UNIT, env=spec.get("env"), far=spec.get("far"))
        report["compile_s"] = round(time.time() - t0, 2)
        report["classification"] = wdef["classification"]
        for i in todo:
            t = i / fps; st = world.state(t); world.apply(R, st)
            eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
            lens = dict(spec.get("lens") or {})
            if lens.get("focus_on"):
                lens["focus"] = float(np.linalg.norm(world.anchors(st)[lens.pop("focus_on")] - eye))
            t1 = time.time()
            aov = R.render(t, eye, tgt, fov=fov, roll=roll, up=up, cut=spec.get("cut"))
            img, info = post.finish(aov, ss=ss, lens=lens if lens.get("fstop") else None, grade=spec.get("grade"), frame=i)
            tmp = m_dir / f".f{i:05d}.tmp.png"; Image.fromarray(img).save(tmp); os.replace(tmp, m_dir / f"f{i:05d}.png")
            report["times_s"][str(i)] = round(time.time() - t1, 3)
            if labels and (spec.get("labels") or spec.get("captions")):
                _label_layer(spec, world, st, t, eye, tgt, fov, roll, up, W, H, l_dir, i, project)
            if i % 24 == 0:
                log(f"[{spec.get('id')}] {i + 1}/{n} t={t:.2f}s {report['times_s'][str(i)]}s/f eventos={st.get('events')}")
                report["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
                rep_f.write_text(json.dumps(report, ensure_ascii=False, indent=1))
        report["peak_rss_mb"] = round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)
    ts = list(report["times_s"].values())
    report["mean_s_per_frame"] = round(float(np.mean(ts)), 3) if ts else None
    report["complete"] = all((m_dir / f"f{i:05d}.png").exists() for i in range(n))
    rep_f.write_text(json.dumps(report, ensure_ascii=False, indent=1))
    report["dir"] = str(out)
    return report


def _label_layer(spec, world, st, t, eye, tgt, fov, roll, up, W, H, l_dir, i, project):
    """Capa de rótulos RGBA independiente (el máster queda limpio; se compone por idioma)."""
    from ..cine3d import anotaciones as an
    A = world.anchors(st); items = []
    for lb in spec["labels"]:
        a, b = lb.get("t", [0, 1e9])
        if not (a <= t <= b) or lb["anchor"] not in A:
            continue
        k = min(1.0, (t - a) / 0.4, (b - t) / 0.4)
        p = project(np.asarray(A[lb["anchor"]], float), eye, tgt, fov, roll, np.asarray(up, float), W, H)
        if p is not None and 0 <= p[0] < W and 0 <= p[1] < H:
            items.append((lb["text"], p, max(0.0, k)))
    l_dir.mkdir(parents=True, exist_ok=True)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if items:
        blank = np.zeros((H, W, 3), np.uint8)
        rgb = an.draw(blank, items)
        alpha = np.clip(rgb.max(-1).astype(np.float32) * 1.4, 0, 255).astype(np.uint8)
        lay = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    for cp in spec.get("captions", []):     # textos fijos (p. ej. «recreación CGI · tiempo ralentizado»)
        a, b = cp.get("t", [0, 1e9])
        if a <= t <= b:
            from PIL import ImageDraw
            d = ImageDraw.Draw(lay); size = W * float(cp.get("size", 0.022)); f = an.font(size)
            x, y = cp.get("pos", [0.07, 0.94]); txt = cp["text"]
            d.text((x * W, y * H), txt, font=f, fill=(236, 238, 242, int(200 * min(1.0, (t - a) / 0.4, (b - t) / 0.4))))
    lay.save(l_dir / f"f{i:05d}.png")


def encode(shot_dir, out_mp4, fps, with_labels=False, crf=16, audio=None):
    """Fotogramas → MP4 H.264 (yuv420p). Con rótulos: superpone la capa RGBA sobre el máster."""
    import subprocess
    d = Path(shot_dir)
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(d / "master" / "f%05d.png")]
    if with_labels and (d / "labels").exists():
        cmd += ["-framerate", str(fps), "-i", str(d / "labels" / "f%05d.png"), "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[v]", "-map", "[v]"]
    if audio:
        cmd += ["-i", str(audio), "-map", f"{2 if with_labels else 1}:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
        if not with_labels:
            cmd += ["-map", "0:v"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)]
    subprocess.run(cmd, check=True)
    return out_mp4
