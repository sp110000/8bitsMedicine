"""Compilador de PLANOS declarativos → fotogramas máster limpios (reanudables y direccionados por contenido).

Especificación (JSON; sin código):
{
 "id": "kin_F", "profile": "cinematic", "world": {"type": "kinesin_transport", "params": {...}},
 "duration": 13.2, "t0": 0.0, "fps": 24, "size": [1080, 1920], "ss": 2, "steps": 200,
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

# Código que determina los píxeles del máster (el registro de mundos, los rótulos y la codificación no cuentan).
CODE_FILES = ["sdf_pbr.py", "scenegen.py", "post.py", "shot.py", "materials.py"]
COMMON = ["cine3d/sdf.py", "cine3d/looks.py", "../data/materials/bio_pbr.json"]


def _canon(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def code_version(world_type=None):
    """Huella del código que determina los píxeles del máster: render común + las fuentes que declara el mundo
    (worlds.register(..., sources=[…])). Así, editar un mundo no invalida los planos de los demás.
    Sin mundo (o mundo sin fuentes declaradas): huella conservadora con todos los mundos."""
    root = Path(__file__).resolve().parents[1]
    pats = list(COMMON)
    try:
        src = worlds.get(world_type).get("sources") if world_type else None
    except KeyError:                 # mundo aún no implementado (capacidad faltante): huella conservadora
        src = None
    if src:
        pats += src
    else:
        pats += ["render/microscopy.py", "molecular/*.py", "worlds/[!_]*.py", "cine3d/library.py", "cine3d/masters/*.py",
                 "../data/molecular/*.json"]
    files = [root / "render" / f for f in CODE_FILES]
    for p in pats:
        files += sorted(root.glob(p)) if any(ch in p for ch in "*?[") else [root / p]
    h = hashlib.sha256()
    for f in files:
        if f.exists():
            h.update(f.name.encode()); h.update(f.read_bytes())
    return h.hexdigest()[:16]


def shot_hash(spec):
    """Sólo lo que cambia los píxeles del máster (los rótulos y las notas no invalidan el render)."""
    keep = {k: v for k, v in spec.items() if k not in ("labels", "captions", "notes", "id", "title")}
    wt = (spec.get("world") or {}).get("type")
    return hashlib.sha256((_canon(keep) + code_version(wt)).encode()).hexdigest()[:20]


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
            u = (t - a["t"]) / max(b["t"] - a["t"], 1e-6)
            i = ks.index(a)
            # arranque y parada suaves sólo en los extremos; en las llaves intermedias la cámara no se detiene
            first, last = i == 0, i + 2 == len(ks)
            if first and last:
                u = _smooth(u)
            elif first:
                u = u * u * (2 - u)
            elif last:
                v = 1 - u; u = 1 - v * v * (2 - v)
            # Catmull-Rom con tangentes de los vecinos (movimiento continuo, sin esquinas)
            p0 = np.asarray(ks[max(i - 1, 0)][field], float); p1 = np.asarray(a[field], float)
            p2 = np.asarray(b[field], float); p3 = np.asarray(ks[min(i + 2, len(ks) - 1)][field], float)
            if p1.ndim == 0:
                return p1 + (p2 - p1) * u
            return 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u * u + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    return np.asarray(ks[-1][field], float)


def camera_at(spec, world, st, t):
    """t = tiempo local del plano (llaves de cámara); el mundo usa t0 + t (continuidad entre planos)."""
    cam = spec["camera"]; keys = cam["keys"]
    base = np.zeros(3)
    fol = cam.get("follow"); tw = float(spec.get("t0", 0.0)) + t
    if fol == "com":
        base = np.array([getattr(world, "com_smooth", lambda t: st.get("com_nm", 0.0))(tw), 0.0, 0.0])
    elif fol:
        base = np.asarray(world.anchors(st)[fol], float)
    eye = base + _interp_keys(keys, t, "eye"); tgt = base + _interp_keys(keys, t, "target")
    fov = float(_interp_keys(keys, t, "fov", 40.0)); roll = math.radians(float(_interp_keys(keys, t, "roll", 0.0)))
    return eye, tgt, fov, roll, tuple(cam.get("up", [0, 1, 0]))


def render_shot(spec, out_root, frames=None, log=print, labels=True, should_stop=None):
    """Renderiza (o reanuda) un plano. frames: subconjunto de índices (lotes distribuidos). Devuelve el informe."""
    if spec.get("profile") == "microscopy":      # microscopía simulada: otro modelo físico, mismo contrato de salida
        from .microscopy import render_shot_micro
        return render_shot_micro(spec, out_root, frames=frames, log=log, should_stop=should_stop)
    from .sdf_pbr import PBRRenderer
    from ..cine3d.director import project
    hsh = shot_hash(spec); out = Path(out_root) / hsh; m_dir = out / "master"; l_dir = out / "labels"
    m_dir.mkdir(parents=True, exist_ok=True)
    fps = float(spec.get("fps", 24)); n = int(round(float(spec["duration"]) * fps)); W, H = spec.get("size", [540, 960]); ss = int(spec.get("ss", 1))
    isc = float(spec.get("internal_scale", 1.0))    # render interno reducido + Lanczos (medido: 0,5 → 3,5× más rápido, SSIM 0,95)
    if not 0.25 <= isc <= 1.0:
        raise ValueError("internal_scale fuera de [0,25, 1]")
    RW, RH = max(16, int(round(W * isc))), max(16, int(round(H * isc)))
    todo = [i for i in (frames if frames is not None else range(n)) if not (m_dir / f"f{i:05d}.png").exists()]
    rep_f = out / "shot.json"
    report = json.loads(rep_f.read_text()) if rep_f.exists() else {"hash": hsh, "frames": n, "times_s": {}}
    report.update({"id": spec.get("id"), "spec": spec, "code_version": code_version(spec["world"]["type"]), "size": [W, H], "fps": fps, "ss": ss})
    if todo:
        wdef = worlds.get(spec["world"]["type"]); world = worlds.build(spec["world"]["type"], spec["world"].get("params"))
        t0 = time.time()
        R = PBRRenderer(world.scene(), w=RW, h=RH, ss=ss, steps=int(spec.get("steps", 180)), feature=world.FEATURE,
                        meters_per_unit=world.METERS_PER_UNIT, env=spec.get("env"), far=spec.get("far"),
                        trans_override=spec.get("transparency"), prepass=int(spec.get("prepass", 0)),
                        material_override=spec.get("material_override"))
        report["compile_s"] = round(time.time() - t0, 2)
        report["classification"] = wdef["classification"]
        for i in todo:
            if should_stop and should_stop():
                log(f"[{spec.get('id')}] cancelado en el fotograma {i} (lo hecho queda en caché)"); break
            t = i / fps; tw = float(spec.get("t0", 0.0)) + t; st = world.state(tw); world.apply(R, st)
            eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
            lens = dict(spec.get("lens") or {})
            if lens.get("focus_on"):                  # «target»: el foco sigue al objetivo de la cámara (tirón de foco)
                fo = lens.pop("focus_on")
                lens["focus"] = float(np.linalg.norm((np.asarray(tgt, float) if fo == "target" else world.anchors(st)[fo]) - eye))
            t1 = time.time()
            aov = R.render(tw, eye, tgt, fov=fov, roll=roll, up=up, cut=spec.get("cut"))
            img, info = post.finish(aov, ss=ss, lens=lens if lens.get("fstop") else None, grade=spec.get("grade"), frame=i)
            im = Image.fromarray(img)
            if (RW, RH) != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            tmp = m_dir / f".f{i:05d}.tmp.png"; im.save(tmp); os.replace(tmp, m_dir / f"f{i:05d}.png")
            if spec.get("labels"):                    # profundidad y material (¼) para el control de oclusión de rótulos
                (m_dir / "aux").mkdir(exist_ok=True); q = max(1, int(round(ss * 4 * isc)))
                np.savez_compressed(m_dir / "aux" / f"a{i:05d}.npz", depth=aov["depth"][::q, ::q].astype(np.float16),
                                    mat=aov["mat"][::q, ::q].astype(np.float16))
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


from .layers import encode, render_labels, label_layer as _label_layer  # noqa: E402 (compatibilidad)
