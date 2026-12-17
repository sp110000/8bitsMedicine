"""Calidad temporal de una secuencia frente a una referencia (p. ej. render interno 0,5 frente a Full HD nativo).

El SSIM por fotograma no ve el parpadeo: dos secuencias pueden tener SSIM 0,95 en cada fotograma y una de ellas
centellear. Aquí se mide además la DERIVADA TEMPORAL (diferencia entre fotogramas consecutivos):
- ssim_f: SSIM por fotograma (media, mín).
- tssim: SSIM entre las derivadas temporales de prueba y referencia (1 = misma dinámica).
- parpadeo: energía media |d_t prueba| / |d_t referencia| (>1 = más centelleo que la referencia; 1 ideal).
- err_temporal: media |d_t prueba − d_t referencia| en niveles de 8 bits.
Todo en luminancia (Rec. 709) a la resolución de la referencia.
"""
import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim


def _y(p, size=None):
    im = Image.open(p).convert("RGB")
    if size and im.size != size:
        im = im.resize(size, Image.LANCZOS)
    a = np.asarray(im, np.float32); return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def comparar(ref_paths, test_paths):
    n = min(len(ref_paths), len(test_paths)); assert n >= 2, "hacen falta ≥ 2 fotogramas"
    size = Image.open(ref_paths[0]).size
    R = [_y(p) for p in ref_paths[:n]]; T = [_y(p, size) for p in test_paths[:n]]
    sf = [ssim(r, t, data_range=255) for r, t in zip(R, T)]
    ts, fl, et = [], [], []
    for i in range(1, n):
        dr, dt = R[i] - R[i - 1], T[i] - T[i - 1]
        ts.append(ssim(dr, dt, data_range=510)); et.append(float(np.mean(np.abs(dt - dr))))
        fl.append(float(np.mean(np.abs(dt))) / max(1e-6, float(np.mean(np.abs(dr)))))
    return {"fotogramas": n, "ssim_f_media": round(float(np.mean(sf)), 4), "ssim_f_min": round(float(np.min(sf)), 4),
            "tssim_media": round(float(np.mean(ts)), 4), "tssim_min": round(float(np.min(ts)), 4),
            "parpadeo": round(float(np.mean(fl)), 3), "err_temporal": round(float(np.mean(et)), 3)}
