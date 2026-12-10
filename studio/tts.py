"""Motor TTS unificado: texto → audio float32 mono 24 kHz.

Motores (todos gratuitos, sin créditos):
  kokoro  — Kokoro-82M (Apache-2.0). Voz por defecto: em_alex, acento latino (es-419).
  piper   — Piper VITS (es_MX-ald, Unlicense). Muy rápido; respaldo para CPU débil.
  edge    — Microsoft Edge TTS (es-CO-GonzaloNeural). Opcional: requiere internet y
            NO es código abierto ni tiene licencia comercial explícita. Sólo para pruebas.
"""
from __future__ import annotations
import functools
import numpy as np
from .config import MODELS, SAMPLE_RATE
from .textnorm import normalize, split_sentences

VOICES = {
    "kokoro:em_alex":  {"engine": "kokoro", "voice": "em_alex",  "label": "Alex · Kokoro · latino (recomendada)", "license": "Apache-2.0"},
    "kokoro:em_santa": {"engine": "kokoro", "voice": "em_santa", "label": "Santa · Kokoro · latino grave", "license": "Apache-2.0"},
    "piper:es_MX-ald-medium": {"engine": "piper", "voice": "es_MX-ald-medium", "label": "Ald · Piper · mexicano (rápida)", "license": "Unlicense"},
    "edge:es-CO-GonzaloNeural": {"engine": "edge", "voice": "es-CO-GonzaloNeural", "label": "Gonzalo · Edge · colombiano (online, no comercial)", "license": "propietaria"},
}
DEFAULT_VOICE = "kokoro:em_alex"

def _resample(a: np.ndarray, sr: int, target: int = SAMPLE_RATE) -> np.ndarray:
    if sr == target:
        return a.astype(np.float32)
    n = int(round(len(a) * target / sr))
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)

@functools.lru_cache(maxsize=1)
def _kokoro():
    from kokoro_onnx import Kokoro
    return Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))

@functools.lru_cache(maxsize=4)
def _piper(name):
    from piper import PiperVoice
    return PiperVoice.load(str(MODELS / f"{name}.onnx"))

def _synth_kokoro(text, voice, speed):
    a, sr = _kokoro().create(text, voice=voice, speed=speed, lang="es-419")
    return _resample(a, sr)

def _synth_piper(text, voice, speed):
    from piper import SynthesisConfig
    v = _piper(voice)
    chunks = [c.audio_float_array for c in v.synthesize(text, syn_config=SynthesisConfig(length_scale=1.0 / speed))]
    return _resample(np.concatenate(chunks), v.config.sample_rate)

def _synth_edge(text, voice, speed):
    import asyncio, subprocess, edge_tts
    rate = f"{int(round((speed - 1) * 100)):+d}%"
    async def run():
        buf = b""
        async for ch in edge_tts.Communicate(text, voice, rate=rate).stream():
            if ch["type"] == "audio":
                buf += ch["data"]
        return buf
    mp3 = asyncio.run(run())
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", "pipe:0", "-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "pipe:1"],
                         input=mp3, capture_output=True, check=True).stdout
    return np.frombuffer(pcm, np.float32).copy()

_CACHE: dict = {}
_ENGINES = {"kokoro": _synth_kokoro, "piper": _synth_piper, "edge": _synth_edge}

def _trim_silence(a, thr=0.01, pad=0.04):
    idx = np.where(np.abs(a) > thr)[0]
    if not len(idx):
        return a
    p = int(pad * SAMPLE_RATE)
    return a[max(0, idx[0] - p): idx[-1] + p]

def synthesize(text: str, voice: str = DEFAULT_VOICE, speed: float = 1.0, sentence_pause: float = 0.28):
    """Devuelve (audio, frases) donde frases = [{text, start, end}] en segundos.
    Se sintetiza frase a frase: da marcas temporales exactas para subtítulos."""
    spec = VOICES.get(voice) or {"engine": voice.split(":")[0], "voice": voice.split(":", 1)[1]}
    fn = _ENGINES[spec["engine"]]
    out, marks, t = [], [], 0.0
    def cached(s):
        key = (s, voice, round(speed, 3))
        if key not in _CACHE:
            if len(_CACHE) > 512: _CACHE.clear()
            _CACHE[key] = _trim_silence(fn(normalize(s), spec["voice"], speed))
        return _CACHE[key]
    gap = np.zeros(int(sentence_pause * SAMPLE_RATE), np.float32)
    for s in split_sentences(text):
        a = cached(s)
        d = len(a) / SAMPLE_RATE
        marks.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
        out += [a, gap]; t += d + len(gap) / SAMPLE_RATE
    audio = np.concatenate(out) if out else np.zeros(1, np.float32)
    return audio, marks
