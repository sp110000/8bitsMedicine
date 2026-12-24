"""Posproducción del backend CINEMATIC: resolución del supermuestreo, profundidad de campo de lente fina, floración,
mapeo tonal fílmico (ACES ajustado) y gradación. Todo determinista; el grano usa una semilla por fotograma.

Profundidad de campo: modelo de lente fina con parámetros explícitos (focal_mm, fstop, sensor_mm) y una escala de
mundo para la lente (`lens_scale_m`: metros por unidad de mundo «vistos» por la lente virtual). En escalas
nanométricas o celulares la profundidad de campo es una CONVENCIÓN cinematográfica (una lente real no forma
esa imagen); el informe del plano lo declara.
"""
from __future__ import annotations

import cv2
import numpy as np

GRADE_DEFAULT = {"exposure": 1.0, "saturation": 1.0, "contrast": 1.0, "lift": [0.0, 0.0, 0.0], "gain": [1.0, 1.0, 1.0],
                 "vignette": 0.22, "grain": 1.2, "bloom": 0.06, "bloom_threshold": 1.5}


def resolve(aov, ss):
    """Supermuestreo ss×ss → resolución final (promedio en lineal; profundidad: mínimo del bloque)."""
    rgb = aov["rgb"]; H, W = rgb.shape[:2]; h, w = H // ss, W // ss
    out = dict(aov)
    out["rgb"] = cv2.resize(rgb, (w, h), interpolation=cv2.INTER_AREA)
    d = aov["depth"][:h * ss, :w * ss].reshape(h, ss, w, ss).min(axis=(1, 3))
    out["depth"] = d
    out["hit"] = cv2.resize(aov["hit"], (w, h), interpolation=cv2.INTER_AREA)
    out["ao"] = cv2.resize(aov["ao"], (w, h), interpolation=cv2.INTER_AREA)
    out["normal"] = cv2.resize(aov["normal"], (w, h), interpolation=cv2.INTER_AREA)
    out["mat"] = aov["mat"][::ss, ::ss]
    return out


def coc_px(depth, focus, focal_mm, fstop, sensor_mm, lens_scale_m, height_px):
    """Círculo de confusión (píxeles) de una lente fina. Distancias de mundo → mm con lens_scale_m."""
    f = float(focal_mm); A = f / float(fstop)
    S1 = max(focus * lens_scale_m * 1000.0, f * 1.01); S2 = np.maximum(depth * lens_scale_m * 1000.0, 1e-6)
    c = A * np.abs(S2 - S1) / S2 * f / (S1 - f)
    return c / float(sensor_mm) * height_px


COC_MAX = 1 / 56   # radio máximo del círculo de confusión (fracción del ancho). v5: antes 1/40 → desenfoque excesivo
                   # en primer plano; se puede fijar por plano con lens.coc_max.


def dof(rgb, depth, focus, lens, max_px=None):
    """lens: focal_mm, fstop, sensor_mm y, o bien lens_scale_m (metros por unidad), o bien subject_mm: distancia
    equivalente del sujeto enfocado en mm (la escala se deduce de la distancia de enfoque → comportamiento de una
    lente real a esa distancia, sea cual sea la escala del mundo)."""
    H, W = depth.shape
    focus = float(lens.get("focus", focus))
    scale = lens["subject_mm"] / 1000.0 / max(focus, 1e-9) if "subject_mm" in lens else lens["lens_scale_m"]
    coc = coc_px(depth, focus, lens["focal_mm"], lens["fstop"], lens.get("sensor_mm", 24.0), scale, H)
    mx = float(max_px or W * float(lens.get("coc_max", COC_MAX)))
    coc = np.clip(coc, 0, mx)
    if coc.max() < 0.6:
        return rgb, coc
    levels = [0.0, mx * 0.15, mx * 0.35, mx * 0.65, mx]
    # cada nivel promedia solo píxeles que también están desenfocados a ese nivel (peso por CoC normalizado): un sujeto
    # enfocado no se derrama sobre el fondo desenfocado (sin aureolas); un primer plano desenfocado sí se extiende
    stack = [rgb]
    for r in levels[1:]:
        sg = max(r / 2.0, 0.5)
        w = np.clip((coc - 0.3 * r) / max(0.4 * r, 1e-3), 0.0, 1.0).astype(np.float32)[..., None]
        num = cv2.GaussianBlur(rgb * w, (0, 0), sg); den = cv2.GaussianBlur(w[..., 0], (0, 0), sg)[..., None]
        plain = cv2.GaussianBlur(rgb, (0, 0), sg)
        stack.append(np.where(den > 0.02, num / np.maximum(den, 1e-6), plain))
    out = np.zeros_like(rgb)
    idx = np.interp(coc, levels, np.arange(len(levels)))
    i0 = np.floor(idx).astype(int); f = (idx - i0)[..., None]; i1 = np.minimum(i0 + 1, len(levels) - 1)
    for k in range(len(levels)):
        out += stack[k] * (((i0 == k)[..., None] * (1 - f)) + ((i1 == k)[..., None] * f))
    return out, coc


def aces(x):
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def linear_to_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, 12.92 * c, 1.055 * np.power(c, 1 / 2.4) - 0.055)


def _outline(a, strength):
    """→ factor [0,1] por píxel: 0 en los bordes (cambio de material o salto de profundidad relativo)."""
    mat, dep, hit = a["mat"], a["depth"], a.get("hit", np.ones_like(a["depth"]))
    m = np.where(hit > 0.5, np.rint(mat), -1.0); d = np.where(hit > 0.5, dep, 1e4)
    e = np.zeros(m.shape, bool)
    for ax in (0, 1):
        dm = np.diff(m, axis=ax) != 0; dd = np.abs(np.diff(d, axis=ax)) > 0.04 * np.minimum(np.delete(d, -1, ax), np.delete(d, 0, ax))
        k = dm | dd
        if ax == 0:
            e[:-1] |= k; e[1:] |= k
        else:
            e[:, :-1] |= k; e[:, 1:] |= k
    w = max(1.0, a["rgb"].shape[1] / 540.0)
    soft = cv2.GaussianBlur(e.astype(np.float32), (0, 0), 0.6 * w)
    return 1.0 - strength * np.clip(soft * 2.2, 0, 1)


def finish(aov, ss=1, lens=None, grade=None, frame=0):
    """AOV del renderer → (imagen sRGB uint8, datos de diagnóstico)."""
    g = dict(GRADE_DEFAULT, **(grade or {}))
    a = resolve(aov, ss) if ss > 1 else aov
    rgb = a["rgb"].astype(np.float32)
    info = {}
    if lens and lens.get("fstop"):
        rgb, coc = dof(rgb, a["depth"], aov["focus"], lens)
        info["coc_max_px"] = round(float(coc.max()), 2)
    if g["bloom"] > 0:
        H, W = rgb.shape[:2]
        hi = np.clip(rgb - g["bloom_threshold"], 0, None)
        rgb = rgb + cv2.GaussianBlur(hi, (0, 0), W / 80) * g["bloom"]
    x = rgb * g["exposure"]
    lum = x.mean(-1, keepdims=True)
    x = lum + (x - lum) * g["saturation"]
    col = aces(np.maximum(x, 0))
    if g["contrast"] != 1.0:
        col = np.clip(0.5 + (col - 0.5) * g["contrast"], 0, 1)
    col = col * np.array(g["gain"]) + np.array(g["lift"]) * (1 - col)
    col = linear_to_srgb(col)
    H, W = col.shape[:2]
    if g.get("outline"):                          # contorno ilustrativo (perfil «convencional», estilo de lámina científica):
        col = col * _outline(a, float(g["outline"]))[..., None]   # bordes de material y de profundidad, en negro
    if g["vignette"]:
        yy, xx = np.mgrid[0:H, 0:W]
        r = np.hypot((xx + 0.5) / W - 0.5, ((yy + 0.5) / H - 0.5) * H / W * 0.6) * 2
        col = col * (1 - g["vignette"] * np.clip(r - 0.45, 0, 1) ** 1.6)[..., None]
    out = col * 255.0
    if g["grain"]:
        out = out + np.random.default_rng(1000 + int(frame)).normal(0, 1, (H, W, 1)).astype(np.float32) * g["grain"]
    return np.clip(out + 0.5, 0, 255).astype(np.uint8), info
