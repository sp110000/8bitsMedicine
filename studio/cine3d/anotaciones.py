"""EP00 v3 · sistema de anotaciones documental.

Una sola familia tipográfica (Instrument Sans), minúsculas, cuerpo pequeño pero legible, líneas indicadoras finas
con un punto en el ancla, sin recuadros ni bordes de color. Barra de escala sólo si está calibrada (mm_per_unit).
El registro de evidencia NO se dibuja: permanece en los metadatos del plano.
"""
from __future__ import annotations

import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FONT = Path(__file__).resolve().parents[1] / "brand" / "assets" / "InstrumentSans-SemiBold.ttf"
INK = (236, 238, 242)


def font(px):
    return ImageFont.truetype(str(FONT), int(round(px)))


def minus(text):
    """Minúsculas salvo siglas (≥2 mayúsculas seguidas: CGP, ADN) y símbolos de unidad."""
    text = text.replace("≈ ", "≈").replace("≈", "aprox. ")  # la familia aprobada no tiene el glifo ≈
    def sigla(w):  # CGP, ADN, CS16, E9,5 se conservan; prefijos en mayúsculas («MODELO ANIMAL», «NO SE CONOCE») no
        x = w.strip(".,;:()«»")
        if x[:1].isupper() and any(c.isdigit() for c in x): return True  # E9,5 · CS16
        return sum(c.isupper() for c in x) >= 2 and len(x) <= 4 and x not in ("NO", "SE", "EL", "LA", "DE", "LOS", "LAS")
    return " ".join(w if sigla(w) else w.lower() for w in text.split(" "))


def _layer(W, H):
    return Image.new("RGBA", (W, H), (0, 0, 0, 0))


def _composite(img, lay, shadow=True):
    base = Image.fromarray(img).convert("RGBA") if isinstance(img, np.ndarray) else img.convert("RGBA")
    if shadow:  # sombra difusa muy tenue para legibilidad sobre tejido claro, sin caja
        a = lay.split()[3].filter(ImageFilter.GaussianBlur(max(2, base.width // 360)))
        sh = Image.new("RGBA", lay.size, (0, 0, 0, 0)); sh.putalpha(a.point(lambda v: int(v * 0.55)))
        base = Image.alpha_composite(base, sh)
    return Image.alpha_composite(base, lay).convert("RGB")


def place(items, W, H, size, margin=None):
    """items: [(texto, (x, y) ancla)] → [(texto, ancla, (tx, ty) texto, lado)]: el texto se sitúa hacia el borde más
    cercano, fuera del sujeto, apilado sin solapes."""
    f = font(size); margin = margin or W * 0.07; out = []; used = []
    for text, a in items:
        if a is None: continue
        ax, ay = a; side = -1 if ax < W / 2 else 1
        tw = f.getlength(text); th = size * 1.25
        tx = margin if side < 0 else W - margin - tw
        ty = ay - th / 2 - size * 1.2
        for _ in range(40):
            box = (tx, ty, tx + tw, ty + th)
            if all(box[3] + size * 0.6 < u[1] or box[1] - size * 0.6 > u[3] or box[2] < u[0] or box[0] > u[2] for u in used): break
            ty += th * 0.9
        used.append((tx, ty, tx + tw, ty + th)); out.append((text, a, (tx, ty), side))
    return out


def draw(img, labels, scale=None, size=None, alpha=1.0):
    """labels: [(texto, (x, y))] en píxeles de img. scale: (longitud_px, "0,5 mm"). Devuelve RGB."""
    W, H = (img.shape[1], img.shape[0]) if isinstance(img, np.ndarray) else img.size
    size = size or W * 0.024; lw = max(1, round(W / 900)); f = font(size)
    lay = _layer(W, H); d = ImageDraw.Draw(lay); a8 = int(235 * alpha); ink = INK + (a8,)
    al = [x[2] if len(x) > 2 else 1.0 for x in labels]  # alfa por rótulo (opcional): disposición estable, aparición secuencial
    for j, (text, (ax, ay), (tx, ty), side) in enumerate(place([(minus(x[0]), x[1]) for x in labels], W, H, size)):
        if al[j] <= 0.01: continue
        a8 = int(235 * alpha * al[j]); ink = INK + (a8,)
        tw = f.getlength(text); bb = f.getbbox(text)
        yb = ty + (bb[3] + bb[1]) / 2  # línea a media altura del texto
        x0 = tx + tw + size * 0.5 if side < 0 else tx - size * 0.5
        d.line([(x0, yb), (ax + (-1 if side < 0 else 1) * 0, ay)], fill=INK + (int(a8 * 0.8),), width=lw)
        r = max(2.0, W / 360); d.ellipse([ax - r, ay - r, ax + r, ay + r], fill=ink)
        d.text((tx, ty), text, font=f, fill=ink)
    a8 = int(235 * alpha); ink = INK + (a8,)
    if scale and scale[0] > 4:
        L, txt = scale; x0 = W * 0.07; y0 = H * 0.86
        d.line([(x0, y0), (x0 + L, y0)], fill=ink, width=lw + 1)
        for x in (x0, x0 + L): d.line([(x, y0 - size * 0.25), (x, y0 + size * 0.25)], fill=ink, width=lw)
        d.text((x0, y0 + size * 0.45), txt, font=font(size * 0.85), fill=ink)
    return np.asarray(_composite(img, lay))


def scale_px(mm, mm_per_unit, eye, tgt, fov, roll, up, W, H, project):
    """Longitud en píxeles de `mm` milímetros reales medidos en el plano del blanco (perpendicular a la vista)."""
    eye, tgt, up = (np.asarray(v, float) for v in (eye, tgt, up))
    fw = (tgt - eye) / np.linalg.norm(tgt - eye); rt = np.cross(fw, up / np.linalg.norm(up)); rt /= np.linalg.norm(rt)
    a = project(tgt, eye, tgt, fov, roll, up, W, H); b = project(tgt + rt * (mm / mm_per_unit), eye, tgt, fov, roll, up, W, H)
    return None if a is None or b is None else math.hypot(b[0] - a[0], b[1] - a[1])
