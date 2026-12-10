"""Geometría procedural: ruido determinista, splines, polígonos orgánicos y parametrización de bandas
(epitelios, tubos, mesenterios) en coordenadas (s = longitud de arco, d = distancia con signo)."""
from __future__ import annotations
import cv2
import numpy as np


# ------------------------------------------------------------------ ruido determinista (anclado al mundo)
def _hash2(ix, iy, seed=0):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def hash1(i, seed=0):
    return float(_hash2(np.array([int(i)]), np.array([int(seed)]), 7)[0])


def value_noise(X, Y, scale, seed=0):
    x, y = X / scale, Y / scale
    ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash2(ix, iy, seed); b = _hash2(ix + 1, iy, seed); c = _hash2(ix, iy + 1, seed); d = _hash2(ix + 1, iy + 1, seed)
    return (a * (1 - ux) + b * ux) * (1 - uy) + (c * (1 - ux) + d * ux) * uy


def fbm(X, Y, scale, seed=0, oct=3):
    v, amp, tot = 0.0, 1.0, 0.0
    for o in range(oct):
        v = v + amp * value_noise(X, Y, scale / (2 ** o), seed + o * 17); tot += amp; amp *= 0.5
    return v / tot


def cellular(X, Y, scale, seed=0, jitter=0.8):
    """Ruido celular (Worley): distancia al punto característico más cercano y su id (células del mesénquima)."""
    x, y = X / scale, Y / scale
    ix, iy = np.floor(x), np.floor(y)
    best = np.full(X.shape, 9.0); bid = np.zeros(X.shape, np.int64); bdx = np.zeros(X.shape); bdy = np.zeros(X.shape)
    for oy in (-1, 0, 1):
        for ox in (-1, 0, 1):
            cx, cy = ix + ox, iy + oy
            px = cx + 0.5 + (_hash2(cx, cy, seed) - 0.5) * jitter
            py = cy + 0.5 + (_hash2(cx, cy, seed + 5) - 0.5) * jitter
            dx, dy = x - px, y - py; dd = dx * dx + dy * dy
            m = dd < best
            best = np.where(m, dd, best); bdx = np.where(m, dx, bdx); bdy = np.where(m, dy, bdy)
            bid = np.where(m, (cx.astype(np.int64) * 73856093) ^ (cy.astype(np.int64) * 19349663), bid)
    return np.sqrt(best) * scale, bid, bdx * scale, bdy * scale


# ------------------------------------------------------------------ curvas
def catmull(pts, n=24, closed=False):
    P = np.asarray(pts, np.float64)
    if closed:
        P = np.vstack([P[-1], P, P[0], P[1]])
    else:
        P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out = np.vstack(out)
    if not closed:
        out = np.vstack([out, P[-2]])
    return out


def arclen(P):
    return np.concatenate([[0], np.cumsum(np.hypot(*np.diff(P, axis=0).T))])


def resample(P, step):
    s = arclen(P); n = max(2, int(s[-1] / step) + 1); t = np.linspace(0, s[-1], n)
    return np.stack([np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])], 1)


def point_at(P, frac):
    s = arclen(P); t = np.clip(frac, 0, 1) * s[-1]
    x, y = np.interp(t, s, P[:, 0]), np.interp(t, s, P[:, 1])
    i = min(len(P) - 2, int(np.searchsorted(s, t)))
    d = P[i + 1] - P[max(0, i)]; nrm = np.hypot(*d) or 1
    return np.array([x, y]), d / nrm


def wobble(P, amp, scale, seed, closed=True):
    """Desplaza un contorno a lo largo de su normal con ruido (bordes orgánicos, deterministas)."""
    P = np.asarray(P, np.float64)
    T = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    N = np.stack([-T[:, 1], T[:, 0]], 1); N /= (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    n = value_noise(P[:, 0], P[:, 1], scale, seed) - 0.5
    return P + N * (n * 2 * amp)[:, None]


# ------------------------------------------------------------------ rasterización en pantalla
def poly_mask(pts_screen, box):
    x0, y0, x1, y1 = box
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    p = np.round(np.asarray(pts_screen) - [x0, y0]).astype(np.int32)
    cv2.fillPoly(m, [p], 1, lineType=cv2.LINE_8)
    return m.astype(bool)


def bbox(pts, pad=2):
    p = np.asarray(pts)
    return p[:, 0].min() - pad, p[:, 1].min() - pad, p[:, 0].max() + pad, p[:, 1].max() + pad


def band_coords(center_screen, box, max_d):
    """Para cada píxel del box: s (longitud de arco del punto más cercano de la curva, en px de pantalla),
    d (distancia con signo: + a la izquierda de la dirección de avance). Transformada de distancia exacta."""
    x0, y0, x1, y1 = box; W, H = x1 - x0, y1 - y0
    P = resample(np.asarray(center_screen) - [x0, y0], 0.5)
    s = arclen(P)
    ix = np.clip(np.round(P[:, 0]).astype(int), 0, W - 1); iy = np.clip(np.round(P[:, 1]).astype(int), 0, H - 1)
    inside = (P[:, 0] >= 0) & (P[:, 0] < W) & (P[:, 1] >= 0) & (P[:, 1] < H)
    seed = np.ones((H, W), np.uint8)
    seed[iy[inside], ix[inside]] = 0
    if not inside.any():
        return None, None
    sid = np.full((H, W), -1, np.int32); sid[iy[inside], ix[inside]] = np.nonzero(inside)[0]
    dist, lab = cv2.distanceTransformWithLabels(seed, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    # etiqueta → índice de muestra de la curva
    zy, zx = np.nonzero(seed == 0)
    lut = np.zeros(lab.max() + 1, np.int32); lut[lab[zy, zx]] = sid[zy, zx]
    k = lut[lab]
    S = s[k]
    T = np.gradient(P, axis=0); T /= (np.linalg.norm(T, axis=1, keepdims=True) + 1e-9)
    yy, xx = np.mgrid[0:H, 0:W]
    dx, dy = xx - P[k, 0], yy - P[k, 1]
    sign = np.sign(T[k, 0] * dy - T[k, 1] * dx); sign[sign == 0] = 1
    D = dist * -sign
    D[np.abs(D) > max_d] = np.sign(D[np.abs(D) > max_d]) * (max_d + 1)
    return S, D
