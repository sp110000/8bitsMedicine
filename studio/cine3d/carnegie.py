"""Espécimen embrionario por estadio de Carnegie (10–23) con aspecto fotográfico de colección (embrión fijado,
pálido, sobre negro). Original y procedimental: no copia fotografías. Morfología por estadio según la tabla de
estadios de Carnegie (Hill MA, UNSW Embryology) y Larsen/Langman: curvatura, cabeza, somitas, prominencia cardiaca,
arcos faríngeos, esbozos y placas de las extremidades, rayos digitales, ojo pigmentado, orejas, regresión de la cola.

    img = especimen(estadio, px_mm)   → RGBA (uint8), embrión a escala real (px por mm)
    TABLA[estadio] = (días_min, días_max, mm_min, mm_max)

Relieve: máscara del cuerpo → mapa de alturas (distancia al borde, abombado) + relieves locales → normales →
iluminación (difusa suave + translucidez + brillo especular tenue) en escala de grises cálida.
"""
from __future__ import annotations
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter

TABLA = {10: (22, 23, 2.0, 3.5), 11: (23, 26, 2.5, 4.5), 12: (26, 30, 3, 5), 13: (28, 32, 4, 6), 14: (31, 35, 5, 7),
         15: (35, 38, 7, 9), 16: (37, 42, 8, 11), 17: (42, 44, 11, 14), 18: (44, 48, 13, 17), 19: (48, 51, 16, 18),
         20: (51, 53, 18, 22), 21: (53, 54, 22, 24), 22: (54, 56, 23, 28), 23: (56, 60, 27, 31)}


def _interp(tab, s):
    k = sorted(tab); s = min(max(s, k[0]), k[-1])
    for a, b in zip(k, k[1:]):
        if a <= s <= b: return tab[a] + (tab[b] - tab[a]) * (s - a) / (b - a)
    return tab[k[-1]]


CURV = {10: 25, 11: 110, 12: 230, 13: 290, 14: 295, 15: 290, 16: 270, 17: 240, 18: 205, 19: 175, 20: 155, 21: 140, 22: 130, 23: 120}
CAB = {10: 0.09, 11: 0.12, 12: 0.15, 13: 0.18, 14: 0.21, 15: 0.24, 16: 0.27, 17: 0.30, 18: 0.33, 19: 0.36, 20: 0.38, 21: 0.40, 22: 0.41, 23: 0.42}
ANCHO = {10: 0.07, 12: 0.11, 14: 0.13, 16: 0.15, 18: 0.17, 20: 0.19, 23: 0.21}
COLA = {10: 1.0, 16: 1.0, 18: 0.6, 19: 0.35, 20: 0.15, 21: 0.0, 23: 0.0}
BRAZO = {11: 0.0, 12: 0.04, 13: 0.08, 14: 0.12, 15: 0.15, 16: 0.19, 17: 0.23, 18: 0.27, 19: 0.31, 20: 0.36, 21: 0.40, 22: 0.43, 23: 0.46}
PIERNA = {12: 0.0, 13: 0.04, 14: 0.08, 15: 0.11, 16: 0.14, 17: 0.18, 18: 0.22, 19: 0.26, 20: 0.31, 21: 0.36, 22: 0.40, 23: 0.44}


def _cuerpo(s, n=200):
    """Línea media (cabeza → cola) en unidades de longitud máxima ≈ 1, con radio local."""
    tot = np.radians(_interp(CURV, s)); u = np.linspace(0, 1, n)
    k = tot * (0.55 + 0.9 * u)                                                  # curvatura creciente hacia la cola
    ang = np.cumsum(k) / n; ang -= ang[0]; ang = ang - tot * 0.25 - np.pi / 2 * (s >= 18) * 0.0
    x = np.cumsum(np.cos(ang)) / n; y = np.cumsum(np.sin(ang)) / n
    cola = _interp(COLA, s); w = _interp(ANCHO, s)
    r = w * (0.8 + 0.35 * np.exp(-((u - 0.35) / 0.25) ** 2)) * np.clip((1.0 - u) / (0.28 * max(cola, 0.15)), 0, 1) ** 0.6
    keep = u <= 0.86 + 0.14 * cola
    return np.c_[x, y][keep], r[keep], u[keep], ang[keep]


def especimen(s, px_mm, seed=0, luz=(-0.55, -0.65, 0.52)):
    s = float(s); L = np.mean(TABLA[int(round(min(max(s, 10), 23)))][2:4])  # longitud máxima (mm)
    P, R, U, A = _cuerpo(s)
    lo, hi = P.min(0), P.max(0); ext = (hi - lo).max(); P = (P - lo) / ext; R = R / ext   # normaliza a ~1
    cab = _interp(CAB, s) / (ext ** 0.15)
    PR = []                                                                      # primitivas (x, y, r)
    def disco(cx, cy, r, z=0.0): PR.append((float(cx), float(cy), float(r), float(z)))
    rng = np.random.default_rng(seed)
    for (x, y), r in zip(P[::2], R[::2]): disco(x, y, max(r, 0.012))
    t0 = np.array([np.cos(A[0]), np.sin(A[0])]); nd = np.array([t0[1], -t0[0]])
    hc = P[0] + t0 * cab * 0.35 + nd * cab * 0.25; disco(*hc, cab)               # cabeza (lado dorsal de la curva)
    if s >= 14: disco(*(hc + nd * cab * 0.35 - t0 * cab * 0.1), cab * 0.75)    # prominencia mesencefálica / bóveda
    def idx(u): return int(np.argmin(np.abs(U - u)))
    def ventral(i): a = A[i]; return np.array([-np.sin(a), np.cos(a)])         # hacia el interior de la C
    # prominencia cardiaca y hepática
    if 11 <= s <= 19:
        i = idx(0.24); disco(*(P[i] + ventral(i) * R[i] * 0.9), R[i] * (0.75 if s < 17 else 0.6) * 1.2, R[i] * 0.2)
    if 13 <= s <= 20:
        i = idx(0.40); disco(*(P[i] + ventral(i) * R[i] * 0.7), R[i] * 0.85)
    # extremidades: esbozo → placa → rayos → dedos
    for (uu, tab, s0, brazo) in ((0.24, BRAZO, 12, True), (0.70, PIERNA, 13, False)):
        ln = _interp(tab, s)
        if ln <= 0.005: continue
        i = idx(uu); v = ventral(i); cau = np.array([np.cos(A[i]), np.sin(A[i])]); cra = -cau
        b = P[i] + v * R[i] * 0.45; rl = 0.045 + 0.03 * min(1, (s - s0) / 6); z = R[i] * 0.6
        if ln < 0.10:                                                          # esbozo: abultamiento en el flanco
            disco(*(b + v * ln * 0.3), 0.03 + ln * 0.6, R[i] * 0.55); continue
        nrm_ = lambda w: w / np.linalg.norm(w)
        f = min(1.0, max(0.0, (s - 17) / 4))                                   # flexión progresiva (codo / rodilla)
        d1 = nrm_(v * 0.75 + (cau if brazo else cra) * 0.65)                   # brazo hacia abajo; muslo hacia delante
        d2 = nrm_(d1 * (1 - f) + nrm_(v * 0.35 + (cra if brazo else cau) * 0.95) * f)   # antebrazo hacia la cara; pierna hacia abajo
        codo = b + d1 * ln * 0.5
        for k in np.linspace(0, 1, 40):
            q = b + d1 * ln * 0.5 * (k / 0.5) if k < 0.5 else codo + d2 * ln * (k - 0.5)
            disco(*q, rl * (1 - 0.25 * k), z)
        if s >= (15 if brazo else 16):                                         # placa de mano (CS15) / pie (CS16)
            pl = codo + d2 * ln * 0.5; disco(*pl, rl * 1.45, z)
            if s >= (17 if brazo else 18):                                     # rayos digitales: mano CS17, pie CS18
                for j in range(5):
                    a_ = np.arctan2(d2[1], d2[0]) + (j - 2) * 0.32
                    for k in np.linspace(0, 1, 12):
                        q = pl + np.array([np.cos(a_), np.sin(a_)]) * rl * (1.0 + (0.9 if s >= 21 else 0.5) * k)
                        disco(*q, rl * (0.30 if s >= 21 else 0.40), z + rl * 0.4)
    Q = np.array(PR)[:, :3]; lo2 = (Q[:, :2] - Q[:, 2:3]).min(0); hi2 = (Q[:, :2] + Q[:, 2:3]).max(0); ex2 = (hi2 - lo2).max()
    N = int(max(96, L * px_mm * 1.5)); pad = 6; S = (np.ceil((hi2 - lo2) / ex2 * N) + 2 * pad).astype(int)
    yy, xx = np.mgrid[0:S[1], 0:S[0]].astype(np.float32); X = lo2[0] + (xx - pad) / N * ex2; Y = lo2[1] + (yy - pad) / N * ex2
    hmap = np.zeros(X.shape, np.float32); mask = np.zeros(X.shape, bool)
    for cx, cy, r, z in PR:
        x0, x1 = int((cx - r - lo2[0]) / ex2 * N) + pad - 1, int((cx + r - lo2[0]) / ex2 * N) + pad + 2
        y0, y1 = int((cy - r - lo2[1]) / ex2 * N) + pad - 1, int((cy + r - lo2[1]) / ex2 * N) + pad + 2
        x0, y0 = max(x0, 0), max(y0, 0); sx, sy = X[y0:y1, x0:x1], Y[y0:y1, x0:x1]
        d2 = (sx - cx) ** 2 + (sy - cy) ** 2; hh = np.where(d2 < r * r, np.sqrt(np.clip(r * r - d2, 0, None)) + z, 0)
        np.maximum(hmap[y0:y1, x0:x1], hh, out=hmap[y0:y1, x0:x1]); mask[y0:y1, x0:x1] |= d2 < r * r
    N = N / ex2
    mask_f = mask.copy(); rel = np.zeros_like(hmap)
    if s <= 16.5:
        nso = int(np.clip((s - 9) * 6, 4, 40)); amp = 0.012 * (1 if s <= 15 else (16.5 - s) / 1.5)
        for k in range(nso):
            i = idx(0.12 + 0.75 * k / 40); q = P[i] - ventral(i) * R[i] * 0.62
            rel += amp * np.exp(-((X - q[0]) ** 2 + (Y - q[1]) ** 2) / (2 * (R[i] * 0.22) ** 2))
    if 11 <= s <= 16.5:
        for k in range(3):
            i = idx(0.10 + 0.045 * k); q = hc + ventral(0) * cab * (0.55 + 0.2 * k) + t0 * cab * (0.35 + 0.18 * k)
            rel += 0.018 * np.exp(-((X - q[0]) ** 2 + (Y - q[1]) ** 2) / (2 * (cab * 0.12) ** 2))
    ojo = hc + ventral(0) * cab * 0.25 + t0 * cab * 0.2 if s >= 13 else None
    hmap = hmap + rel * mask
    h = gaussian_filter(hmap, 1.6); h *= mask_f
    gy, gx = np.gradient(h * N * 1.1); nz = np.ones_like(h); nrm = np.sqrt(gx ** 2 + gy ** 2 + 1)
    nx, ny, nz = -gx / nrm, -gy / nrm, nz / nrm; lx, ly, lz = np.array(luz) / np.linalg.norm(luz)
    dif = np.clip(nx * lx + ny * ly + nz * lz, 0, 1)
    wrap = np.clip((nx * lx + ny * ly + nz * lz + 0.4) / 1.4, 0, 1)                # translucidez (luz envolvente)
    hv = np.array([lx, ly, lz + 1]); hv /= np.linalg.norm(hv); spec = np.clip(nx * hv[0] + ny * hv[1] + nz * hv[2], 0, 1) ** 24
    lum = 0.18 + 0.55 * dif + 0.30 * wrap + 0.18 * spec
    lum *= 0.9 + 0.1 * gaussian_filter(rng.standard_normal(h.shape).astype(np.float32), 3) * 0.5
    alpha = gaussian_filter(mask_f.astype(np.float32), 0.8)
    tono = np.stack([lum * 1.00, lum * 0.97, lum * 0.92], -1)
    if ojo is not None and s >= 15:                                                # pigmento retiniano
        d = np.sqrt((X - ojo[0]) ** 2 + (Y - ojo[1]) ** 2); r0 = cab * (0.11 + 0.05 * min(1, (s - 15) / 5))
        ring = np.clip(1 - np.abs(d - r0 * 0.75) / (r0 * 0.45), 0, 1) * (0.6 if s < 22 else 0.4)
        tono *= (1 - 0.7 * ring)[..., None]
    if s >= 16:                                                                    # montículos auriculares / oreja
        q = hc + ventral(0) * cab * 0.65 - t0 * cab * 0.25 * 0 - nd * cab * 0.05
        d = np.sqrt((X - q[0]) ** 2 + (Y - q[1]) ** 2); tono *= (1 - 0.25 * np.clip(1 - np.abs(d - cab * 0.09) / (cab * 0.03), 0, 1))[..., None]
    rgb = np.clip(tono * 245, 0, 255) * alpha[..., None]
    out = np.dstack([rgb, alpha * 255]).astype(np.uint8)
    im = Image.fromarray(out, "RGBA"); bb = im.getbbox(); im = im.crop(bb)
    f = L * px_mm / max(im.size); return im.resize((max(1, int(im.size[0] * f)), max(1, int(im.size[1] * f))), Image.LANCZOS)
