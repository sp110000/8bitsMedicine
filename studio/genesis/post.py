"""Posproducción fotográfica de GÉNESIS (numpy + OpenCV, CPU).

Orden físico: radiancia lineal -> DOF (CoC de lente delgada) -> exposición -> ACES -> gradación -> viñeta/CA ->
reescalado Lanczos a 1080x1920 -> grano (después del reescalado, para que tenga tamaño de grano de película).
"""
from __future__ import annotations
import numpy as np
import cv2


def aces(x):
    """Ajuste analítico de Narkowicz (2015) a la curva ACES RRT+ODT."""
    a, b, c, d, e = 2.51, 0.03, 2.43, 0.59, 0.14
    return np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)


def thin_lens_coc(depth, focus, aperture, flen=0.05):
    """Círculo de confusión de lente delgada (relativo): |A f (d - s)| / (d (s - f)), normalizado."""
    d = np.maximum(depth, 1e-3)
    return np.abs(aperture * (d - focus) / d)


def dof(rgb, depth, focus, aperture, max_px=10):
    """Profundidad de campo por capas: se mezclan 4 versiones desenfocadas según el CoC de cada píxel."""
    if aperture <= 0:
        return rgb
    coc = np.clip(thin_lens_coc(depth, focus, aperture) * max_px, 0, max_px)
    levels = [0, max_px / 3, 2 * max_px / 3, max_px]
    blurs = [rgb] + [cv2.GaussianBlur(rgb, (0, 0), max(l * 0.5, 0.1)) for l in levels[1:]]
    out = np.zeros_like(rgb)
    wsum = np.zeros(coc.shape, np.float32)
    for l, b in zip(levels, blurs):
        w = np.clip(1 - np.abs(coc - l) / (max_px / 3), 0, 1)
        out += b * w[..., None]
        wsum += w
    return out / np.maximum(wsum, 1e-4)[..., None]


def grade(img, lift=(0, 0, 0), gain=(1, 1, 1), sat=1.0):
    lum = (img * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    img = lum + (img - lum) * sat
    img = img * np.array(gain, np.float32) + np.array(lift, np.float32) * (1 - img)
    return np.clip(img, 0, 1)


def vignette(img, strength=0.25):
    h, w = img.shape[:2]
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / 1.414
    return img * (1 - strength * r ** 2)[..., None]


def finish(frame, look: dict, out_w=1080, out_h=1920, seed=0):
    """frame: float32 HxWx4 lineal -> uint8 out_h x out_w x 3 sRGB."""
    rgb, depth = frame[..., :3], frame[..., 3]
    rgb = np.nan_to_num(rgb, nan=0.0, posinf=50.0)
    rgb = dof(rgb, depth, look.get("focus", 10.0), look.get("aperture", 0.0), look.get("dof_px", 8))
    rgb = aces(rgb * 2 ** look.get("exposure", 0.0))
    rgb = grade(rgb, look.get("lift", (0, 0, 0)), look.get("gain", (1, 1, 1)), look.get("sat", 1.0))
    rgb = vignette(rgb, look.get("vignette", 0.22))
    srgb = np.where(rgb <= 0.0031308, 12.92 * rgb, 1.055 * np.power(rgb, 1 / 2.4) - 0.055)
    srgb = cv2.resize(srgb.astype(np.float32), (out_w, out_h), interpolation=cv2.INTER_LANCZOS4)
    g = look.get("grain", 0.012)
    if g:
        rng = np.random.default_rng(seed)
        n = rng.normal(0, g, (out_h // 2, out_w // 2, 1)).astype(np.float32)
        srgb = srgb + cv2.resize(n, (out_w, out_h), interpolation=cv2.INTER_LINEAR)[..., None]
    return (np.clip(srgb, 0, 1) * 255 + 0.5).astype(np.uint8)
