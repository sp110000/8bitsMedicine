"""Control de calidad de lo generado: caras que deben verse, parecido con el retrato del personaje, nitidez, movimiento y labios.

YuNet (MIT) detecta caras y SFace (Apache-2.0) compara; ambos corren en CPU. Solo compara personajes inventados entre sí.
No juzga manos, objetos ni actuación: eso se mira. Una nota alta no sustituye ver el plano.

    python -m studio.generation.control retratos/ imagen.png|video.mp4 --esperados ines,leo
"""
from __future__ import annotations
import functools
import hashlib
import json
import sys
import urllib.request
from pathlib import Path

import numpy as np

ZOO = "https://media.githubusercontent.com/media/opencv/opencv_zoo/main/models/"
PESOS = {"face_detection_yunet_2023mar.onnx": ("face_detection_yunet/", "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"),
         "face_recognition_sface_2021dec.onnx": ("face_recognition_sface/", "0ba9fbfa01b5270c96627c4ef784da859931e02f04419c829e83484087c34e79")}
CARPETA = Path(__file__).resolve().parents[2] / "models/control"
MISMA = .363            # umbral de «misma persona» publicado por OpenCV para el coseno de SFace
MARGEN = .1             # con caras sintéticas ese umbral no basta (dos personajes distintos dieron 0,48): además debe ganar al resto por este margen


@functools.lru_cache(maxsize=1)
def _redes():
    import cv2
    CARPETA.mkdir(parents=True, exist_ok=True)
    for n, (sub, h) in PESOS.items():
        f = CARPETA / n
        if not f.is_file():
            t = f.with_suffix(".part"); urllib.request.urlretrieve(ZOO + sub + n, t)
            if hashlib.sha256(t.read_bytes()).hexdigest() != h: t.unlink(); raise RuntimeError(f"Descarga alterada: {n}")
            t.replace(f)
    a, b = (str(CARPETA / n) for n in PESOS)
    return cv2.FaceDetectorYN.create(a, "", (320, 320), .75), cv2.FaceRecognizerSF.create(b, "")


def caras(rgb):
    """[(x, y, ancho, alto, vector unitario)] de mayor a menor. `rgb`: uint8 (alto, ancho, 3)."""
    d, r = _redes(); im = np.ascontiguousarray(rgb[:, :, ::-1]); d.setInputSize((im.shape[1], im.shape[0])); fs = d.detect(im)[1]; out = []
    for f in sorted(fs if fs is not None else [], key=lambda f: -f[2] * f[3]):
        v = r.feature(r.alignCrop(im, f)).ravel().astype(float); out.append((*map(float, f[:4]), v / np.linalg.norm(v)))
    return out


def nitidez(rgb):
    import cv2
    g = cv2.cvtColor(np.ascontiguousarray(rgb), cv2.COLOR_RGB2GRAY); return float(cv2.Laplacian(cv2.resize(g, (640, round(640 * g.shape[0] / g.shape[1]))), cv2.CV_64F).var())


def _reparto(cs, refs):
    """Asigna cada personaje a una cara distinta maximizando el parecido total → {personaje: (parecido, índice)}."""
    from scipy.optimize import linear_sum_assignment
    if not cs or not refs: return {}
    k = list(refs); m = np.array([[float(c[4] @ refs[p]) for c in cs] for p in k]); a, b = linear_sum_assignment(-m); return {k[i]: (float(m[i, j]), int(j)) for i, j in zip(a, b)}


def evaluar(rgb, refs, otros=(), maximo=None):
    """`refs`: {personaje: vector} que deben verse. `otros`: vectores de personajes que NO deben confundirse con ellos.
    `maximo`: caras admisibles (en un plano sobre el hombro la segunda persona puede verse o no)."""
    maximo = len(refs) if maximo is None else maximo
    cs = caras(rgb); h = rgb.shape[0]; grandes = [c for c in cs if c[3] > .06 * h]; r = _reparto(cs, refs); avisos = []
    for p in refs:
        if p not in r: avisos.append(f"no se ve la cara de {p}")
        elif r[p][0] < MISMA: avisos.append(f"{p} no se parece a su retrato")
        elif any(float(cs[r[p][1]][4] @ o) > r[p][0] - MARGEN for o in [*otros, *(v for k, v in refs.items() if k != p)]): avisos.append(f"{p} se confunde con otro personaje")
    if len(grandes) > maximo: avisos.append(f"{len(grandes)} caras visibles, se esperaban {maximo}")
    par = {p: round(v[0], 3) for p, v in r.items()}
    return {"parecido": par, "caras": len(grandes), "nitidez": round(nitidez(rgb), 1), "avisos": avisos,
            "nota": round(max(0.0, (float(np.mean([min(1, max(0, par.get(p, 0)) / .7) for p in refs])) if refs else 1.0) - .25 * len(avisos)), 3)}


def retrato(rgb):
    cs = caras(rgb)
    if not cs: raise ValueError("El retrato no muestra una cara")
    return cs[0][4]


def evaluar_video(frames, refs, cada=6):
    """Parecido mínimo y mediano en el tiempo, cambio de cara respecto al primer fotograma y movimiento real."""
    import cv2
    fs = frames[::cada]; m = [_reparto(caras(f), refs) for f in fs]; ini = caras(frames[0]); av = []; par = {}
    for p in refs:
        v = [x[p][0] for x in m if p in x]
        if len(v) < .7 * len(fs): av.append(f"{p} solo se ve en {len(v)} de {len(fs)} muestras")
        if v:
            par[p] = {"min": round(min(v), 3), "mediana": round(float(np.median(v)), 3)}
            if np.median(v) < MISMA: av.append(f"{p} pierde el parecido")
            elif ini and p in m[0] and m[0][p][0] - min(v) > .3: av.append(f"la cara de {p} cambia durante el plano")
    g = [cv2.resize(cv2.cvtColor(np.ascontiguousarray(f), cv2.COLOR_RGB2GRAY), (320, 180)).astype(np.float32) for f in frames[::3]]; mov = [float(np.abs(b - a).mean()) for a, b in zip(g, g[1:])]
    if np.median(mov) < .25: av.append("casi no hay movimiento")
    if max(mov) > 8 * (np.median(mov) + .5): av.append("salto brusco de imagen")
    return {"parecido": par, "movimiento": round(float(np.median(mov)), 2), "salto": round(max(mov), 2), "nitidez": round(float(np.median([nitidez(f) for f in fs])), 1), "avisos": av}


def sincronia(frames, fps, wav, modelo, inicio=0.0):
    """Correlación entre la apertura de la boca y la energía de la voz, y el desfase que la maximiza (positivo: la boca va tarde)."""
    from scipy.io import wavfile
    from scipy.ndimage import gaussian_filter1d
    from .labios import puntos
    P = puntos(frames, fps, modelo); ap = np.linalg.norm(P[:, 13] - P[:, 14], axis=1) / np.linalg.norm(P[:, 10] - P[:, 152], axis=1)
    sr, a = wavfile.read(wav); a = a.astype(float) / (np.iinfo(a.dtype).max if a.dtype.kind == "i" else 1); a = a.mean(1) if a.ndim > 1 else a; e = np.zeros(len(frames))
    for i in range(len(e)):
        s = a[max(0, int(((i - .5) / fps - inicio) * sr)): max(0, int(((i + .5) / fps - inicio) * sr))]; e[i] = np.sqrt((s ** 2).mean()) if len(s) else 0
    e = gaussian_filter1d(np.sqrt(e), .8); habla = e > .25 * e.max(); r = {}
    for d in range(-8, 9):
        x, y = (ap[d:], e[:len(e) - d]) if d >= 0 else (ap[:d], e[-d:]); r[d] = float(np.corrcoef(x, y)[0, 1]) if x.std() > 1e-6 else 0.0
    m = max(r, key=r.get); return {"correlacion": round(r[0], 3), "mejor": round(r[m], 3), "desfase_ms": round(m / fps * 1000), "apertura_hablando": round(float(ap[habla].mean()), 4), "apertura_callada": round(float(ap[~habla].mean()), 4) if (~habla).any() else None}


if __name__ == "__main__":
    from PIL import Image
    ref = {f.stem[4:]: retrato(np.array(Image.open(f).convert("RGB"))) for f in sorted(Path(sys.argv[1]).glob("ref_*.png"))}
    es = sys.argv[sys.argv.index("--esperados") + 1].split(",") if "--esperados" in sys.argv else list(ref); r = {k: ref[k] for k in es if k}
    if sys.argv[2].endswith(".mp4"):
        from .labios import leer
        print(json.dumps(evaluar_video(leer(sys.argv[2])[0], r), ensure_ascii=False))
    else: print(json.dumps(evaluar(np.array(Image.open(sys.argv[2]).convert("RGB")), r, [v for k, v in ref.items() if k not in r]), ensure_ascii=False))
