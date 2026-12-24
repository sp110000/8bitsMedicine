"""Interpretación vocal: texto → audio 24 kHz con tiempos REALES de fonema y visemas suavizables.

Los tiempos salen de las duraciones que predice el propio modelo (Kokoro: salida Clip del predictor; Piper: Ceil),
expuestas en memoria sin modificar los archivos de pesos. No son estimaciones por longitud ni por volumen.

La «emoción» es dirección prosódica (velocidad, pausas, intensidad y, en Piper, variabilidad): estos modelos no
tienen un control emocional neuronal y no se presenta como tal.

Marcas admitidas en el guion:  [pausa 0.8]   [respira]
"""
from __future__ import annotations
import functools
import re

import numpy as np

from . import tts
from .config import MODELS, SAMPLE_RATE as SR
from .textnorm import normalize, split_sentences

# vel: factor de velocidad · pausa: factor de silencios · db: nivel relativo · var: variabilidad (solo Piper)
EMOCIONES = {
    "neutral":   {"vel": 1.00, "pausa": 1.0, "db": 0.0,  "var": 0.55, "label": "Neutral"},
    "intima":    {"vel": 0.93, "pausa": 1.3, "db": -3.5, "var": 0.50, "label": "Íntima, contenida"},
    "triste":    {"vel": 0.86, "pausa": 1.7, "db": -3.0, "var": 0.45, "label": "Triste, pausada"},
    "tensa":     {"vel": 1.05, "pausa": 0.8, "db": 0.5,  "var": 0.70, "label": "Tensa"},
    "enfadada":  {"vel": 1.12, "pausa": 0.6, "db": 2.5,  "var": 0.80, "label": "Enfadada"},
    "alegre":    {"vel": 1.08, "pausa": 0.8, "db": 1.5,  "var": 0.75, "label": "Alegre"},
    "solemne":   {"vel": 0.90, "pausa": 1.5, "db": 0.0,  "var": 0.45, "label": "Solemne, documental"},
}

# Visemas (forma visible de la boca): apertura, redondeo, estiramiento en 0..1
VISEMAS = {"sil": (0.0, 0.0, 0.0), "PBM": (0.0, 0.1, 0.0), "FV": (0.12, 0.0, 0.15), "A": (1.0, 0.0, 0.15),
           "E": (0.58, 0.0, 0.55), "I": (0.32, 0.0, 0.85), "O": (0.62, 0.8, 0.0), "U": (0.30, 1.0, 0.0),
           "LNT": (0.26, 0.0, 0.2), "S": (0.16, 0.0, 0.4), "KG": (0.30, 0.0, 0.1), "R": (0.28, 0.1, 0.1),
           "CH": (0.24, 0.55, 0.0), "J": (0.26, 0.0, 0.5)}
_GRUPOS = {"PBM": "pbmβ", "FV": "fvɱ", "A": "aɐɑæʌ", "E": "eɛəɜ", "I": "iɪ", "O": "oɔ", "U": "uʊw",
           "LNT": "lnɲŋʎtdðθ", "S": "szʝ", "KG": "kgɣxhɡ", "R": "rɾɹ", "CH": "ʃʒʧʤ", "J": "jy"}
_DE_FONEMA = {c: v for v, cs in _GRUPOS.items() for c in cs}
_IGNORAR = set("ˈˌːˑ̩̯̃͡ ʲʰ̪^$_\u200d")


# Corrección medida (s) entre la duración que declara el modelo y la señal: máximo contraste de energía entre
# vocales y oclusivas sordas sobre 4 frases por voz (tests/test_interpretacion.py lo vuelve a comprobar).
DESFASE = {"kokoro": -0.07, "es_ES-sharvard-medium": -0.03, "es_MX-ald-medium": -0.01}


def _calibrar(eventos, spec, dur):
    """Aplica el desfase y une la marca de acento «ˈ» al fonema que sigue (así lo muestra la señal)."""
    d = DESFASE.get(spec["voice"], DESFASE.get(spec["engine"], 0.0)); out, ini = [], None
    for f, a, b in eventos:
        if f in "ˈˌ":
            ini = a if ini is None else ini
            continue
        out.append([f, min(dur, max(0.0, (a if ini is None else ini) + d)), min(dur, max(0.0, b + d))]); ini = None
    return out


def visema(fonema: str) -> str | None:
    """Visema de un símbolo IPA; None si es una marca sin boca propia; 'sil' si es pausa."""
    if fonema and all(c in _IGNORAR for c in fonema):
        return "sil" if fonema in (" ", "^", "$", "_") else None
    for c in fonema:
        if c in _DE_FONEMA:
            return _DE_FONEMA[c]
    return "sil"


@functools.lru_cache(maxsize=1)
def _kokoro():
    """Kokoro con la salida `duration` activada. Requiere onnx + kokoro-onnx>=0.6.1."""
    import onnx
    import onnxruntime as ort
    from kokoro_onnx import Kokoro
    ruta = str(MODELS / "kokoro-v1.0.onnx")
    m = onnx.load(ruta)
    clip = [n.output[0] for n in m.graph.node if n.name == "/encoder/Clip"]
    if len(clip) != 1:
        raise RuntimeError("Grafo Kokoro desconocido: no se localiza la duración por fonema")
    m.graph.node.append(onnx.helper.make_node("Identity", clip, ["duration"]))
    m.graph.output.append(onnx.helper.make_empty_tensor_value_info("duration"))
    s = ort.InferenceSession(m.SerializeToString(), providers=["CPUExecutionProvider"])
    s._model_path = ruta
    return Kokoro.from_session(s, str(MODELS / "voices-v1.0.bin"))


@functools.lru_cache(maxsize=3)
def _piper(nombre):
    import onnx
    import onnxruntime as ort
    from piper_tts import PiperVoice
    ruta = str(MODELS / f"{nombre}.onnx")
    m = onnx.load(ruta)
    ceil = [n.output[0] for n in m.graph.node if n.op_type == "Ceil"]
    if len(ceil) != 1:
        raise RuntimeError("Grafo Piper desconocido: no se localiza la duración por fonema")
    m.graph.output.append(onnx.helper.make_tensor_value_info(ceil[0], onnx.TensorProto.FLOAT, [1, 1, None]))
    v = PiperVoice.load(ruta)
    v.session = ort.InferenceSession(m.SerializeToString(), providers=["CPUExecutionProvider"])
    return v


def _frase(texto, spec, vel, var):
    """→ (audio 24 kHz, [[fonema, ini, fin]…]) de una frase."""
    texto = normalize(texto)
    if spec["engine"] == "kokoro":
        k = _kokoro(); voz = spec["voice"]
        if "+" in voz:
            ns = voz.split("+"); voz = sum(k.get_voice_style(n) for n in ns) / len(ns)
        a, _, tim = k.create_timed(texto, voice=voz, speed=float(np.clip(vel, 0.5, 2)), lang=spec.get("lang", "es-419"))
        return a.astype(np.float32), [[t.phoneme, float(t.start), float(t.end)] for t in tim]
    if spec["engine"] == "piper":
        from piper_tts import SynthesisConfig
        v = _piper(spec["voice"]); sr = v.config.sample_rate; partes, ev, n = [], [], 0
        cfg = SynthesisConfig(length_scale=1 / vel, speaker_id=spec.get("speaker"), noise_scale=var, noise_w_scale=0.6)
        for c in v.synthesize(texto, cfg, include_alignments=True):
            if not c.phoneme_alignments:
                raise RuntimeError("Piper no devolvió duraciones por fonema")
            for p in c.phoneme_alignments:
                ev.append([p.phoneme, n / sr, (n + int(p.num_samples)) / sr]); n += int(p.num_samples)
            partes.append(c.audio_float_array); n = sum(map(len, partes))
        return tts._resample(np.concatenate(partes), sr), ev
    raise ValueError("Esta voz no ofrece tiempos de fonema: usa Kokoro o Piper")


def _respiracion(rng, dur=0.34):
    """Inspiración suave sintetizada (ruido filtrado con envolvente); nivel muy bajo."""
    from scipy.signal import butter, sosfilt
    n = int(dur * SR); x = rng.standard_normal(n)
    y = sosfilt(butter(2, [700, 4200], "bandpass", fs=SR, output="sos"), x)
    u = np.linspace(0, 1, n); env = np.sin(np.pi * u ** 0.7) ** 2
    y = y * env
    return (0.014 * y / (np.abs(y).max() or 1) * 1.8).astype(np.float32)


def a_visemas(eventos):
    """Fonemas → [{v, start, end}] contiguos, fusionando repeticiones y marcas sin boca propia."""
    out = []
    for f, a, b in eventos:
        v = visema(f)
        if v is None:
            if out:
                out[-1]["end"] = b
            continue
        if out and out[-1]["v"] == v and a - out[-1]["end"] < 0.01:
            out[-1]["end"] = b
        elif b > a:
            out.append({"v": v, "start": a, "end": b})
    return [{"v": x["v"], "start": round(x["start"], 4), "end": round(x["end"], 4)} for x in out]


def boca(visemas, t):
    """(apertura, redondeo, estiramiento) en t con coarticulación: transición de coseno centrada en cada frontera."""
    if not visemas or t < visemas[0]["start"] - 0.05 or t > visemas[-1]["end"] + 0.05:
        return (0.0, 0.0, 0.0)
    peso, acc = 0.0, np.zeros(3)
    for x in visemas:
        borde = min(0.045, max(0.02, (x["end"] - x["start"]) * 0.5))
        d = max(x["start"] - t, t - x["end"])
        if d < borde:
            w = 1.0 if d <= -borde else 0.5 + 0.5 * np.cos(np.pi * (d + borde) / (2 * borde))
            acc += w * np.array(VISEMAS[x["v"]]); peso += w
    return tuple(float(z) for z in acc / max(peso, 1.0))


def palabras(texto, fonemas):
    """[[palabra, inicio, fin]] para subtítulos palabra a palabra. None si el fonemizador unió o separó palabras (cifras, siglas)."""
    tk = [w for w in re.sub(r"\[[^\]]*\]", " ", texto).split() if re.search(r"\w", w)]; g, abierta = [], False
    for f, a, b in fonemas:
        if not re.search(r"[^\W\d_]", f): abierta = abierta and not (f.isspace() or f in ".?!…;:"); continue
        if g and a - g[-1][1] > .25: abierta = False              # pausa entre frases
        if abierta: g[-1][1] = b
        else: g.append([a, b]); abierta = True
    return [[w, *t] for w, t in zip(tk, g)] if len(tk) == len(g) else None


def interpretar(texto, voz=tts.DEFAULT_VOICE, velocidad=1.0, emocion="neutral", intensidad=1.0, respirar=False, semilla=0):
    """Devuelve dict: audio (float32, 24 kHz), marks (frases), phonemes, visemes y método de alineación."""
    if voz not in tts.VOICES:
        raise ValueError(f"Voz desconocida: {voz}")
    if emocion not in EMOCIONES:
        raise ValueError(f"Emoción desconocida: {emocion}")
    if not 0.6 <= velocidad <= 1.6 or not 0 <= intensidad <= 1.5:
        raise ValueError("velocidad debe estar en 0.6–1.6 e intensidad en 0–1.5")
    if len(texto) > 5000:
        raise ValueError("Divide el diálogo: máximo 5000 caracteres por toma")
    spec, em = tts.VOICES[voz], EMOCIONES[emocion]
    vel = velocidad * spec.get("speed", 1.0) * (1 + (em["vel"] - 1) * intensidad)
    base = spec.get("pause", 0.28) * (1 + (em["pausa"] - 1) * intensidad)
    rng = np.random.default_rng(semilla)
    partes, marcas, fon, n = [], [], [], 0

    def poner(a):
        nonlocal n
        partes.append(a); n += len(a)
    trozos = re.split(r"\[(pausa(?:\s+[\d.,]+)?|respira)\]", texto)
    for i, tr in enumerate(trozos):
        if i % 2:
            if tr == "respira":
                poner(_respiracion(rng)); poner(np.zeros(int(0.05 * SR), np.float32))
            else:
                m = re.search(r"[\d.,]+", tr); s = float(m.group().replace(",", ".")) if m else 0.6
                poner(np.zeros(int(min(5.0, s) * SR), np.float32))
            continue
        for fr in split_sentences(tr) if tr.strip() else []:
            if not re.search(r"\w", fr):
                continue
            if respirar and marcas:
                poner(_respiracion(rng))
            a, ev = _frase(fr, spec, vel, em["var"])
            ev = _calibrar(ev, spec, len(a) / SR)
            t0 = n / SR
            marcas.append({"text": fr, "start": round(t0, 3), "end": round(t0 + len(a) / SR, 3)})
            fon += [[f, round(t0 + x, 4), round(t0 + y, 4)] for f, x, y in ev]
            poner(a); poner(np.zeros(int(base * SR), np.float32))
    if not marcas:
        raise ValueError("No hay texto pronunciable")
    audio = tts.apply_fx(np.concatenate(partes), spec.get("fx"))
    pico = float(np.abs(audio).max()) or 1.0
    audio = audio * min(0.89 / pico, 10 ** (em["db"] * intensidad / 20) * 0.63 / pico)
    return {"audio": audio.astype(np.float32), "marks": marcas, "phonemes": fon, "visemes": a_visemas(fon), "words": palabras(texto, fon) or [],
            "alignment": "duraciones del modelo", "duration": round(len(audio) / SR, 4)}


def disponibilidad():
    """Estado real de cada voz con lo instalado ahora: no basta con figurar en el catálogo."""
    from .production.compiler import _voice_ok
    out = {}
    for k, v in tts.VOICES.items():
        if v["engine"] == "edge":
            ok, por = False, "servicio en línea propietario; excluido de producción"
        elif v["engine"] == "qwen_a":
            ok, por = False, "requiere el modelo Qwen3-TTS en su entorno; solo reproduce frases ya generadas"
        else:
            ok, por = _voice_ok(k)
        out[k] = {**v, "available": bool(ok), "reason": por, "phonemes": v["engine"] in ("kokoro", "piper")}
    return out
