"""Métricas objetivas de calidad visual (V8): auditoría, QA y comparación V7.3 ↔ V8.

Todas se calculan sobre el MP4 final decodificado (no sobre la intención del motor):
- SI / TI (ITU-T P.910): información espacial (desv. típica de Sobel) y temporal (desv. típica de la diferencia).
- nitidez: varianza del laplaciano; densidad de bordes (fracción de píxeles con |Sobel| alto).
- resolución efectiva: tamaño del bloque de píxel-arte (k×k uniformes) y fracción de bloques coherentes.
- colores distintos por fotograma.
- fotogramas repetidos (idénticos al anterior a la cadencia nativa), periodos estáticos.
- inestabilidad temporal («shimmer»): píxeles que cambian y vuelven al valor previo en 3 fotogramas (A→B→A).
- bloques de compresión (8×8): salto en bordes de macrobloque respecto al interior.
- fotogramas negros.
Nada de esto certifica calidad ni rigor: es una medida reproducible para comparar versiones.
"""
from __future__ import annotations
import json
import subprocess
import numpy as np
import cv2


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", str(path)],
                         capture_output=True, text=True, check=True).stdout
    return json.loads(out)


def frames(path, t0=0.0, dur=None, fps=None, scale=None):
    """Generador de fotogramas RGB uint8 decodificados con FFmpeg (sin cargarlos todos en memoria)."""
    pr = probe(path); vs = next(s for s in pr["streams"] if s.get("width"))
    W, H = int(vs["width"]), int(vs["height"])
    vf = []
    if fps:
        vf.append(f"fps={fps}")
    if scale:
        vf.append(f"scale={scale[0]}:{scale[1]}:flags=neighbor"); W, H = scale
    cmd = ["ffmpeg", "-v", "error", "-ss", str(t0), "-i", str(path)] + (["-t", str(dur)] if dur else []) + \
          (["-vf", ",".join(vf)] if vf else []) + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    n = W * H * 3
    try:
        while True:
            b = p.stdout.read(n)
            if len(b) < n:
                break
            yield np.frombuffer(b, np.uint8).reshape(H, W, 3)
    finally:
        p.stdout.close(); p.wait()


def spatial(img, region=None):
    """Métricas de un fotograma. region = (x0, y0, x1, y1) para excluir HUD/subtítulos."""
    a = img if region is None else img[region[1]:region[3], region[0]:region[2]]
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float32)
    sx = cv2.Sobel(g, cv2.CV_32F, 1, 0, ksize=3); sy = cv2.Sobel(g, cv2.CV_32F, 0, 1, ksize=3)
    mag = np.hypot(sx, sy)
    lap = cv2.Laplacian(g, cv2.CV_32F)
    q = (a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2]
    # bloqueo 8×8 (artefactos de compresión): salto medio en fronteras de bloque / salto medio interior
    # se compara con columnas de la MISMA paridad (1, 3, 5 mod 8): con píxel-arte ×2 las fronteras pares son
    # siempre bordes de píxel y sesgarían la medida (≈2 sin ningún artefacto)
    dh = np.abs(np.diff(g, axis=1))
    edge_cols = dh[:, 7::8].mean() if dh.shape[1] > 8 else 0.0
    inner = np.mean([dh[:, j::8].mean() for j in (1, 3, 5)]) + 1e-6
    return {"si": float(mag.std()), "laplacian_var": float(lap.var()), "edge_density": float((mag > 60).mean()),
            "unique_colors": int(len(np.unique(q))), "blockiness": float(edge_cols / inner),
            "mean_luma": float(g.mean())}


def pixel_grid(img, region=None, tol=10):
    """Resolución efectiva del píxel-arte: para k ∈ {1..4}, fracción de bloques k×k (alineados) cuyo rango de
    valores ≤ tol. El k mayor con fracción alta es el tamaño de «píxel» real; una fracción baja con k=2/3 indica
    reescalado con filtrado (pérdida de definición) o geometría sub-píxel."""
    a = img if region is None else img[region[1]:region[3], region[0]:region[2]]
    g = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.int16)
    res = {}
    for k in (2, 3, 4):
        H, W = (g.shape[0] // k) * k, (g.shape[1] // k) * k
        b = g[:H, :W].reshape(H // k, k, W // k, k)
        rng = b.max((1, 3)) - b.min((1, 3))
        res[k] = float((rng <= tol).mean())
    return res


def temporal(path, t0, dur=2.0, region=None):
    """Métricas a cadencia nativa en una ventana: TI, fotogramas repetidos, shimmer (A→B→A)."""
    F = [f if region is None else f[region[1]:region[3], region[0]:region[2]] for f in frames(path, t0, dur)]
    if len(F) < 3:
        return {}
    G = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in F]).astype(np.int16)
    d = np.diff(G, axis=0)
    ti = float(np.std(d, axis=(1, 2)).max())
    rep = float(np.mean(np.abs(d).max(axis=(1, 2)) <= 2))
    ch1 = np.abs(d[:-1]) > 12; ch2 = np.abs(d[1:]) > 12
    back = np.abs(G[2:] - G[:-2]) <= 4
    shimmer = float((ch1 & ch2 & back).mean())
    motion = float(np.mean(np.abs(d) > 12))
    return {"ti": ti, "repeated_frames": rep, "shimmer": shimmer, "moving_pixels": motion, "frames": len(F)}


def analyze(path, samples=12, region=None, windows=3, log=None):
    """Informe completo de un MP4. region excluye HUD/pie/subtítulos (coordenadas a resolución final)."""
    pr = probe(path); vs = next(s for s in pr["streams"] if s.get("width"))
    W, H = int(vs["width"]), int(vs["height"]); D = float(pr["format"]["duration"])
    if region is None:  # zona del mundo: sin cabecera (≈8 %) ni banda de subtítulos/pie (≈22 %)
        region = (0, int(H * 0.085), W, int(H * 0.78))
    times = [D * (i + 0.5) / samples for i in range(samples)]
    S, P, black = [], [], 0
    for t in times:
        f = next(frames(path, t, 0.05), None)
        if f is None:
            continue
        s = spatial(f, region); S.append(s); P.append(pixel_grid(f, region))
        black += s["mean_luma"] < 6
    T = [temporal(path, D * (i + 1) / (windows + 1), 2.0, region) for i in range(windows)]
    T = [x for x in T if x]
    agg = lambda L, k: round(float(np.mean([x[k] for x in L])), 4) if L else None
    # periodos estáticos (2 fps, toda la duración, en baja resolución)
    small = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.int16) for f in frames(path, 0, None, 2, (180, 320))]
    diffs = [float(np.abs(b - a).mean()) for a, b in zip(small, small[1:])]
    run = worst = 0
    for dv in diffs:
        run = run + 1 if dv < 0.4 else 0; worst = max(worst, run)
    return {"file": str(path), "resolution": [W, H], "fps": vs.get("r_frame_rate"), "duration": round(D, 3),
            "bytes": int(pr["format"].get("size", 0)), "bitrate_kbps": round(int(pr["format"].get("bit_rate", 0)) / 1000),
            "region": region, "samples": len(S),
            "spatial": {k: agg(S, k) for k in ("si", "laplacian_var", "edge_density", "unique_colors", "blockiness")},
            "pixel_grid": {f"{k}x{k}": round(float(np.mean([p[k] for p in P])), 3) for k in (2, 3, 4)},
            "temporal": {k: agg(T, k) for k in ("ti", "repeated_frames", "shimmer", "moving_pixels")},
            "static_max_seconds": worst / 2, "black_frames": int(black),
            "per_sample": [{"t": round(t, 2), **s} for t, s in zip(times, S)]}
