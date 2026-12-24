"""Capas independientes del máster: rótulos por idioma y codificación.

El máster (studio/render/shot.py) queda limpio y direccionado por el contenido de lo que cambia los píxeles; los
rótulos, leyendas y avisos son una capa RGBA aparte, con su propio hash por idioma. Cambiar un rótulo o traducirlo
regenera sólo esta capa (sin GPU/GL: proyecta las anclas del mundo con la misma cámara), nunca la geometría.
"""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def _text(x, lang):
    """Texto de un rótulo: cadena (idioma único) o {"es": …, "en": …}. «≈» → «aprox.» (la tipografía no lo tiene)."""
    if isinstance(x, dict):
        x = x.get(lang) or x.get("es") or next(iter(x.values()))
    return x.replace("≈ ", "≈").replace("≈", "aprox. ")


def missing_glyphs(text):
    """Caracteres sin glifo en la tipografía aprobada (se dibujarían como cajas vacías)."""
    from PIL import ImageFont
    from ..cine3d.anotaciones import FONT
    f = ImageFont.truetype(str(FONT), 32); nd = f.getmask("\uffff"); nd = (nd.size, bytes(nd))
    out = []
    for ch in sorted(set(_text(text, "es"))):
        if ch.isspace():
            continue
        m = f.getmask(ch)
        if (m.size, bytes(m)) == nd:
            out.append(ch)
    return out


def label_hash(spec, lang="es"):
    from .shot import shot_hash
    keep = {"labels": spec.get("labels", []), "captions": spec.get("captions", []), "lang": lang,
            "master": shot_hash(spec), "v": 3}
    return hashlib.sha256(json.dumps(keep, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]


HALO_ALPHA = 0.62     # velo oscuro bajo el texto: legible sobre fondos claros (EP06-B, rosa pálido)


def _halo(lay, W):
    """Contorno oscuro difuso alrededor de trazos y textos claros (contraste ≥ 4.5:1 sobre fondos pálidos)."""
    from PIL import ImageFilter
    a = lay.getchannel("A"); bb = a.getbbox()
    if bb is None:
        return lay
    k = max(3, int(W * 0.005) | 1)
    pad = 4 * k                                     # el halo solo existe cerca de los trazos: se calcula en su recuadro
    box = (max(0, bb[0] - pad), max(0, bb[1] - pad), min(lay.size[0], bb[2] + pad), min(lay.size[1], bb[3] + pad))
    if box != (0, 0, *lay.size):
        full = Image.new("RGBA", lay.size, (0, 0, 0, 0)); full.paste(_halo_full(lay.crop(box), k), box[:2]); return full
    return _halo_full(lay, k)


def _halo_full(lay, k):
    from PIL import ImageFilter
    a = lay.getchannel("A")
    halo = a.filter(ImageFilter.MaxFilter(k)).filter(ImageFilter.GaussianBlur(k * 0.6))
    ha = np.asarray(halo, np.float32) * HALO_ALPHA
    ta = np.asarray(a, np.float32) / 255.0
    rgb = np.asarray(lay.convert("RGB"), np.float32) * ta[..., None] + np.full(3, 12.0) * (1 - ta[..., None])
    out_a = np.clip(ta * 255 + ha * (1 - ta), 0, 255)
    return Image.fromarray(np.dstack([rgb.clip(0, 255), out_a]).astype(np.uint8), "RGBA")


def _visible(lb, p, W, H, aux_f, dist):
    """Control de oclusión: el rótulo solo se dibuja si su entidad se ve en el píxel del ancla (o en su entorno).
    `mat`: materiales esperados (nombres); si no se declaran, basta con que nada esté claramente delante del ancla
    (profundidad < distancia − `r`, con `r` = radio declarado de la entidad o 25 % de la distancia)."""
    if not aux_f.exists():
        return True                                   # sin AOV guardados (planos antiguos): no se puede comprobar
    from ..cine3d.looks import INDEX
    z = np.load(aux_f); dep, mat = z["depth"].astype(np.float32), z["mat"].astype(np.float32)
    h, w = dep.shape; x, y = int(p[0] * w / W), int(p[1] * h / H)
    win = (slice(max(0, y - 2), y + 3), slice(max(0, x - 2), x + 3))
    if lb.get("mat"):
        ids = [INDEX[m] for m in lb["mat"] if m in INDEX]
        return bool(np.isin(np.rint(mat[win]), ids).any())
    r = float(lb.get("r", 0.25 * dist))
    return bool((dep[win] >= dist - r).any())


def _qa_log(l_dir, i, lb):
    Path(l_dir).mkdir(parents=True, exist_ok=True)
    with (Path(l_dir) / "qa_oclusion.jsonl").open("a") as f:
        f.write(json.dumps({"fotograma": i, "ancla": lb["anchor"], "texto": lb["text"], "resultado": "oculto: rótulo omitido"},
                           ensure_ascii=False) + "\n")


def label_layer(spec, world, st, t, eye, tgt, fov, roll, up, W, H, l_dir, i, project, lang="es", save=True):
    """Una imagen RGBA de rótulos (anclados a entidades) y leyendas fijas para el fotograma i."""
    from ..cine3d import anotaciones as an
    A = world.anchors(st); items = []
    for lb in spec.get("labels", []):
        a, b = lb.get("t", [0, 1e9])
        if not (a <= t <= b) or lb["anchor"] not in A:
            continue
        k = min(1.0, (t - a) / 0.4, (b - t) / 0.4)
        p = project(np.asarray(A[lb["anchor"]], float), eye, tgt, fov, roll, np.asarray(up, float), W, H)
        if p is not None and 0 <= p[0] < W and 0 <= p[1] < H:
            if not _visible(lb, p, W, H, Path(l_dir).parent / "master" / "aux" / f"a{i:05d}.npz",
                            float(np.linalg.norm(np.asarray(A[lb["anchor"]], float) - np.asarray(eye, float)))):
                _qa_log(l_dir, i, lb)
                continue
            items.append((_text(lb["text"], lang), p, max(0.0, k)))
    Path(l_dir).mkdir(parents=True, exist_ok=True)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if items:
        blank = np.zeros((H, W, 3), np.uint8)
        rgb = an.draw(blank, items)
        alpha = np.clip(rgb.max(-1).astype(np.float32) * 1.4, 0, 255).astype(np.uint8)
        lay = Image.fromarray(np.dstack([rgb, alpha]), "RGBA")
    for cp in spec.get("captions", []):     # textos fijos (p. ej. «recreación CGI · tiempo ralentizado»)
        a, b = cp.get("t", [0, 1e9])
        if a <= t <= b:
            d = ImageDraw.Draw(lay); f = an.font(W * float(cp.get("size", 0.022)))
            x, y = cp.get("pos", [0.07, 0.94])
            d.text((x * W, y * H), _text(cp["text"], lang), font=f,
                   fill=(236, 238, 242, int(200 * max(0.0, min(1.0, (t - a) / 0.4, (b - t) / 0.4)))))
    lay = _halo(lay, W)
    if not save:
        return lay
    tmp = Path(l_dir) / f".f{i:05d}.tmp.png"; lay.save(tmp); tmp.replace(Path(l_dir) / f"f{i:05d}.png")
    return lay


def render_labels(spec, shot_dir, lang="es", log=print):
    """Capa de rótulos de un plano ya renderizado (o en curso). Reanudable; no necesita el renderizador."""
    from .. import worlds
    from ..cine3d.director import project
    from .shot import camera_at
    d = Path(shot_dir) / f"labels_{lang}_{label_hash(spec, lang)}"
    fps = float(spec.get("fps", 24)); n = int(round(float(spec["duration"]) * fps)); W, H = spec.get("size", [540, 960])
    todo = [i for i in range(n) if not (d / f"f{i:05d}.png").exists()]
    if todo and (spec.get("labels") or spec.get("captions")):
        world = worlds.build(spec["world"]["type"], spec["world"].get("params"))
        for i in todo:
            t = i / fps; st = world.state(float(spec.get("t0", 0.0)) + t)
            eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
            label_layer(spec, world, st, t, eye, tgt, fov, roll, up, W, H, d, i, project, lang)
        log(f"[{spec.get('id')}] rótulos {lang}: {len(todo)} capas")
    return d if d.exists() else None


def encode(shot_dir, out_mp4, fps, with_labels=False, crf=16, audio=None, labels_dir=None):
    """Fotogramas → MP4 H.264 (yuv420p). Con rótulos: superpone la capa RGBA (labels_dir o labels/) sobre el máster."""
    d = Path(shot_dir)
    lab = Path(labels_dir) if labels_dir else d / "labels"
    use_lab = (with_labels or labels_dir) and lab.exists()
    cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", str(d / "master" / "f%05d.png")]
    if use_lab:
        cmd += ["-framerate", str(fps), "-i", str(lab / "f%05d.png"),
                "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto[v]", "-map", "[v]"]
    else:
        cmd += ["-map", "0:v"]
    if audio:
        cmd += ["-i", str(audio), "-map", f"{2 if use_lab else 1}:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(out_mp4)]
    subprocess.run(cmd, check=True)
    return out_mp4
