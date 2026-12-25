"""Voces inventadas a partir de una descripción (Qwen3-TTS, Apache-2.0), para personajes que las voces de catálogo no cubren.

Cada voz vive en la carpeta privada: ~/.videoscope/voces/<id>/{ref.wav, voz.json}; en una novela se escribe «creada:<id>».
De cada frase se hacen varias tomas y se queda la más parecida a la muestra elegida. El modelo no da tiempos de fonema:
se toman de la misma frase dicha por Kokoro y se trasladan alineando las dos señales. Sin emoción dirigida: no se simula.
"""
from __future__ import annotations
import functools
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

import numpy as np

SR, PASO, TOMAS = 24000, 240, 3


def carpeta():
    from .actores import raiz
    return raiz().parent / "voces"


def ficha(voz):
    m = re.fullmatch(r"creada:([a-z0-9_]{1,40})", voz or ""); f = carpeta() / m[1] / "voz.json" if m else None
    return {**json.loads(f.read_text("utf-8")), "ref": str(f.with_name("ref.wav"))} if f and f.is_file() else None


def _leer(f):
    import soundfile as sf
    from .tts import _resample
    a, sr = sf.read(f, dtype="float32"); return _resample(a if a.ndim == 1 else a.mean(1), sr)


def recortar(a, margen=.05):
    """Sin silencio al principio ni al final."""
    if len(a) < 480: return a
    e = np.sqrt(np.convolve(a * a, np.ones(480) / 480, "same")); i = np.flatnonzero(e > max(.004, e.max() * .03)); m = int(margen * SR)
    return a[max(0, i[0] - m):i[-1] + m] if len(i) else a


@functools.lru_cache(1)
def _filtros(n=1024, k=40):
    mel = lambda f: 2595 * np.log10(1 + f / 700); c = 700 * (10 ** (np.linspace(mel(80), mel(8000), k + 2) / 2595) - 1); f = np.fft.rfftfreq(n, 1 / SR)
    return np.maximum(0, np.minimum((f - c[:-2, None]) / (c[1:-1] - c[:-2])[:, None], (c[2:, None] - f) / (c[2:] - c[1:-1])[:, None]))


def rasgos(a, n=1024):
    """Timbre por instante (cepstro de 13 coeficientes, normalizado) y nivel."""
    from scipy.fft import dct
    x = np.pad(a, n // 2); m = np.stack([x[i:i + n] for i in range(0, len(x) - n + 1, PASO)]) * np.hanning(n)
    c = dct(np.log(np.abs(np.fft.rfft(m)) ** 2 @ _filtros().T + 1e-6), norm="ortho", axis=1)[:, :13]
    return (c - c.mean(0)) / (c.std(0) + 1e-6) * np.r_[1.5, np.ones(12)]


def alinear(guia, voz):
    """Función que lleva un instante de la guía al mismo sonido en la otra voz (alineación dinámica)."""
    x, y = rasgos(guia), rasgos(voz); D = np.sqrt(np.maximum(0, (x * x).sum(1)[:, None] + (y * y).sum(1) - 2 * x @ y.T)); N, M = D.shape
    C = np.full((N + 1, M + 1), np.inf); C[0, 0] = 0
    for i in range(1, N + 1):
        for j in range(1, M + 1): C[i, j] = D[i - 1, j - 1] + min(C[i - 1, j - 1], C[i - 1, j] + .5, C[i, j - 1] + .5)
    i, j, camino = N, M, []
    while i and j:
        camino.append((i - 1, j - 1)); k = np.argmin((C[i - 1, j - 1], C[i - 1, j], C[i, j - 1])); i, j = i - (k != 2), j - (k != 1)
    p = np.array(camino[::-1]); u = np.unique(p[:, 0]); v = np.array([p[p[:, 0] == q, 1].mean() for q in u])
    return lambda t: float(np.interp(t * SR / PASO, u, v) * PASO / SR)


def tono(a):
    """Altura mediana de la voz, en Hz."""
    r = []
    for i in range(0, len(a) - 2048, 480):
        s = a[i:i + 2048]
        if np.sqrt((s * s).mean()) < .02: continue
        c = np.fft.irfft(np.abs(np.fft.rfft((s - s.mean()) * np.hanning(2048), 4096)) ** 2)[:1024]; k = SR // 450 + int(c[SR // 450:SR // 70].argmax())
        if c[k] > .45 * c[0]: r.append(SR / k)
    return float(np.median(r)) if r else 0.


def _color(a):
    from scipy.fft import dct
    n = 1024; m = np.stack([a[i:i + n] for i in range(0, max(1, len(a) - n), PASO)]); m = m[np.sqrt((m * m).mean(1)) > .02] if len(a) > n else m
    return dct(np.log(np.abs(np.fft.rfft(m * np.hanning(n))) ** 2 @ _filtros().T + 1e-6), norm="ortho", axis=1)[:, 1:13].mean(0) if len(m) else np.zeros(12)


def distancia(a, ref, esperado):
    """0 = igual que la muestra. Suma la diferencia de altura (semitonos), la de timbre y lo que se aparte de la duración normal."""
    t, r = tono(a), tono(ref)
    if not t or not r: return 99.
    d = len(a) / SR / max(.2, esperado); return abs(12 * np.log2(t / r)) + float(np.linalg.norm(_color(a) - _color(ref))) / 4 + 4 * max(0., d - 2.2, .45 - d)


def interpretar(texto, voz, tomas):
    """Elige toma y devuelve lo mismo que interpretacion.interpretar."""
    from .interpretacion import a_visemas, interpretar as guia, palabras
    f = ficha(voz); ref = recortar(_leer(f["ref"])); g = guia(texto, f["guia"]); ini, fin = g["phonemes"][0][1], g["phonemes"][-1][2]; m0 = max(0, int((ini - .05) * SR)); ga = g["audio"][m0:int((fin + .05) * SR)]
    c = [(distancia(a, ref, fin - ini), k, a) for k, a in enumerate(recortar(_leer(t)) for t in tomas)]; dist, k, a = min(c, key=lambda x: x[:2])
    lleva = alinear(ga, a); fon = [[s, round(lleva(x - m0 / SR), 4), round(lleva(y - m0 / SR), 4)] for s, x, y in g["phonemes"]]
    a = a * (.63 / (float(np.abs(a).max()) or 1)); a = np.concatenate([a, np.zeros(int(.1 * SR), np.float32)]).astype(np.float32)
    return {"audio": a, "phonemes": fon, "visemes": a_visemas(fon), "words": palabras(texto, fon) or [], "duration": len(a) / SR, "alignment": "alineada con una guía", "toma": k, "distancia": round(dist, 2), "distancias": [round(x[0], 2) for x in c]}


def generar(frases, destino, semilla=7):
    """frases: [(id, texto, voz)] → {id: [tomas]}. Si la frase es la de la muestra aprobada, se usa la propia muestra."""
    destino = Path(destino); destino.mkdir(parents=True, exist_ok=True); r, voces = {}, {}
    for i, texto, voz in frases:
        f = ficha(voz)
        if not f: raise ValueError(f"No encuentro la voz «{voz}» en este equipo.")
        if texto.strip() == f["texto"].strip(): r[i] = [f["ref"]]; continue
        r[i] = [str(destino / f"{i}_{k}.wav") for k in range(TOMAS)]; faltan = [x for x in r[i] if not Path(x).is_file()]
        if faltan: voces.setdefault(voz, {"ref": f["ref"], "ref_texto": f["texto"], "frases": []})["frases"].append({"texto": texto, "salidas": faltan})
    if voces:
        py = os.environ.get("VIDEOSCOPE_QWEN")
        if not py: raise ValueError("Las voces creadas necesitan Qwen3-TTS: indica en VIDEOSCOPE_QWEN el Python de su entorno (docs/NOVELAS.md).")
        with tempfile.TemporaryDirectory() as t:
            e = Path(t) / "e.json"; e.write_text(json.dumps({"semilla": semilla, "voces": list(voces.values())}, ensure_ascii=False), "utf-8")
            p = subprocess.run([py, str(Path(__file__).parent / "generation/voz_qwen.py"), str(e)], capture_output=True, text=True)
        if p.returncode: raise RuntimeError("Qwen3-TTS: " + p.stderr.strip()[-300:])
    return r
