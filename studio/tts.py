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
    # Narrador documental castellano: grave, pausado, con «presencia» de locución de radio.
    "narrador_es": {"engine": "kokoro", "voice": "em_alex+em_santa", "lang": "es", "speed": 0.93, "fx": "natural", "pause": 0.45,
                    "label": "Narrador documental · España (grave)", "license": "Apache-2.0"},
    "narrador_es_piper": {"engine": "piper", "voice": "es_ES-davefx-medium", "speed": 0.95, "fx": "narrador",
                    "label": "Narrador · España · Piper (alternativa)", "license": "CC0"},
    # IA femenina: dicción limpia y serena con brillo sintético sutil (estilo asistente de nave).
    "ia_femenina": {"engine": "kokoro", "voice": "ef_dora", "lang": "es", "speed": 0.97, "fx": "ia",
                    "label": "IA femenina · España (serena, sintética)", "license": "Apache-2.0"},
    "ia_femenina_piper": {"engine": "piper", "voice": "es_ES-sharvard-medium", "speaker": 1, "fx": "ia",
                    "label": "IA femenina · Piper (alternativa)", "license": "CC-BY-3.0 (citar sharvard)"},
    # Femeninas naturales latinas, sin efecto sintético (diálogo dramático y narración).
    "f_natural":  {"engine": "kokoro", "voice": "ef_dora", "lang": "es-419", "speed": 0.98, "fx": "natural", "pause": 0.35, "label": "Femenina natural latina", "license": "Apache-2.0"},
    "f_calida":   {"engine": "kokoro", "voice": "ef_dora+if_sara", "lang": "es-419", "speed": 0.95, "fx": "natural", "pause": 0.4, "label": "Femenina cálida latina", "license": "Apache-2.0"},
    # Tonos masculinos naturales: mezclas de estilos Kokoro con fonética española (sin pitch-shift).
    "m_grave":    {"engine": "kokoro", "voice": "im_nicola", "lang": "es", "speed": 0.95, "fx": "natural", "pause": 0.4, "label": "Masculina grave (89 Hz)", "license": "Apache-2.0"},
    "m_calida":   {"engine": "kokoro", "voice": "em_alex+im_nicola", "lang": "es", "speed": 0.95, "fx": "natural", "pause": 0.4, "label": "Masculina cálida media-grave (107 Hz)", "license": "Apache-2.0"},
    "m_serena":   {"engine": "kokoro", "voice": "em_alex+bm_lewis", "lang": "es", "speed": 0.95, "fx": "natural", "pause": 0.4, "label": "Masculina serena (112 Hz)", "license": "Apache-2.0"},
    "m_amable":   {"engine": "kokoro", "voice": "em_alex+am_puck", "lang": "es", "speed": 0.95, "fx": "natural", "pause": 0.4, "label": "Masculina amable (117 Hz)", "license": "Apache-2.0"},
    "m_clara":    {"engine": "kokoro", "voice": "em_santa+bm_george", "lang": "es", "speed": 0.95, "fx": "natural", "pause": 0.4, "label": "Masculina clara (134 Hz)", "license": "Apache-2.0"},
    # Arquetipo: latino grave, lento y contenido, con un matiz de acento portugués (no es clon de nadie).
    "m_pausada":  {"engine": "kokoro", "voice": "em_santa+pm_santa+im_nicola", "lang": "es-419", "speed": 0.86, "fx": "natural", "pause": 0.65, "label": "Masculina latina grave y pausada", "license": "Apache-2.0"},
    # Arquetipo «patriarca»: anciano, muy grave, lento, voz baja y algo ronca (no es clon de nadie).
    "m_patriarca": {"engine": "kokoro", "voice": "im_nicola+im_nicola+em_santa", "lang": "es", "speed": 0.80, "fx": "patriarca", "pause": 0.8, "label": "Masculina patriarca: anciana, grave y ronca", "license": "Apache-2.0"},
    "edge:es-CO-GonzaloNeural": {"engine": "edge", "voice": "es-CO-GonzaloNeural", "label": "Gonzalo · Edge · colombiano (online, no comercial)", "license": "propietaria"},
}
# Voz oficial A (selección del director, 2026-12-11): Qwen3-TTS 1.7B Base clonando la referencia fija
# (voz/8BM_Voice_V1/oficial). El modelo vive en un entorno aislado: las frases se generan con
# scripts/voz_a_generar.py y Studio las lee de la caché. Sin caché → error (nunca se sustituye por otra voz).
VOICES["voz_a"] = {"engine": "qwen_a", "voice": "8BM_Voice_V1", "pause": 0.38, "raw": True,
                   "label": "Voz oficial A · Qwen3-TTS 1.7B (clon de la referencia fija)", "license": "Apache-2.0"}
VOZ_A_REEMPLAZOS = {"ADN": "a de ene", "OCT4": "oc-tó cuatro", "NANOG": "nánog", "SOX17": "sox diecisiete",
                    "TFAP2C": "te efe a pe dos ce", "KIT": "kit", "DAZL": "dázel", "Carnegie": "cárnegui", "Prdm1": "pe erre de eme uno",
                    "BMP": "be eme pe", "SMAD": "esmad", "WNT3": "doble uve ene te tres", "WNT": "doble uve ene te", "NODAL": "nodal", "ACTIVINA": "activina",
                    "Prdm14": "pe erre de eme catorce", "Tfap2c": "te efe a pe dos ce", "PRDM1": "pe erre de eme uno",
                    "BLIMP1": "blimp uno", "HOX": "hache o equis", "KLF4": "ka ele efe cuatro", "GATA3": "gata tres",
                    "CD38": "ce de treinta y ocho", "SOX2": "sox dos"}  # capa 2 (texto para síntesis); diccionario fonético, entradas del guion de 2 min


def voz_a_clave(frase: str) -> str:
    import hashlib
    return hashlib.sha256(("voz_a|fd4b2543|" + frase).encode("utf-8")).hexdigest()[:20]


def voz_a_sintesis(frase: str) -> str:
    import re
    for k in sorted(VOZ_A_REEMPLAZOS, key=len, reverse=True):
        frase = re.sub(r"(?<![\w])" + re.escape(k) + r"(?![\w])", VOZ_A_REEMPLAZOS[k], frase)
    return frase


def _synth_qwen_a(text, voice, speed, spec=None):
    import soundfile as sf
    from .config import OUTPUT
    f = OUTPUT / "voz_a" / "cache" / f"{voz_a_clave(text)}.wav"
    if not f.exists():
        raise RuntimeError(f"voz A: frase sin generar en la caché ({text[:60]}…). Ejecute scripts/ep00_voz.py; "
                           "no se sustituye por otra voz.")
    if abs(speed - 1.0) > 1e-6:
        raise RuntimeError("voz A: velocidad natural obligatoria (sin time-stretch)")
    a, sr = sf.read(f, dtype="float32")
    return _resample(a, sr)

# Predeterminada masculina natural (coincide con la documentación). Cambiar sólo con aprobación del responsable.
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

def _synth_kokoro(text, voice, speed, spec=None):
    k = _kokoro()
    if "+" in voice:  # mezcla de estilos de Kokoro: voz intermedia natural, sin efectos de tono
        names = voice.split("+"); voice = sum(k.get_voice_style(n) for n in names) / len(names)
    a, sr = k.create(text, voice=voice, speed=speed, lang=(spec or {}).get("lang", "es-419"))
    return _resample(a, sr)

def _synth_piper(text, voice, speed, spec=None):
    from piper import SynthesisConfig
    v = _piper(voice)
    cfg = SynthesisConfig(length_scale=1.0 / speed, speaker_id=(spec or {}).get("speaker"), noise_scale=0.5, noise_w_scale=0.6)
    chunks = [c.audio_float_array for c in v.synthesize(text, syn_config=cfg)]
    return _resample(np.concatenate(chunks), v.config.sample_rate)

def _synth_edge(text, voice, speed, spec=None):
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

# Cadenas FFmpeg de postproducción (no alteran la duración → las marcas siguen válidas).
FX = {
    # −2 semitonos manteniendo tempo, cuerpo en graves, presencia en 3 kHz, compresión de locutor
    # Natural: sin cambio de tono (era la causa del timbre robótico); sólo calidez y compresión suave.
    "natural": "highpass=f=60,equalizer=f=110:t=q:w=1:g=2.5,equalizer=f=3000:t=q:w=1.2:g=1.5,"
               "acompressor=threshold=-22dB:ratio=2.5:attack=10:release=200:makeup=2",
    # Patriarca: voz oscura y cercana; saturación suave para un leve carraspeo, sin cambiar el tono.
    "patriarca": "highpass=f=55,lowpass=f=6500,equalizer=f=150:t=q:w=1:g=3,equalizer=f=2500:t=q:w=1:g=-2,"
                 "volume=2.2,asoftclip=type=atan,volume=0.5,acompressor=threshold=-26dB:ratio=3:attack=15:release=250:makeup=2",
    # Documental (experimental, puede sonar procesado): −3 semitonos, efecto proximidad (graves cálidos), menos «caja» en 400 Hz,
    # presencia y aire, de-esser suave, compresión de locución y una sala grande muy discreta.
    "narrador": "rubberband=pitch=0.84:formant=preserved,highpass=f=50,"
                "equalizer=f=95:t=q:w=0.9:g=5,equalizer=f=220:t=q:w=1:g=2,equalizer=f=420:t=q:w=1.4:g=-3,"
                "equalizer=f=3200:t=q:w=1.2:g=2.5,equalizer=f=7000:t=q:w=1:g=-2.5,treble=g=1.5:f=11000,"
                "acompressor=threshold=-24dB:ratio=4:attack=8:release=180:makeup=4,"
                "aecho=0.85:0.5:60|95:0.08|0.05,alimiter=limit=0.95",
    # leve doblado (chorus), brillo en 6 kHz, recorte de graves y una sala corta y limpia
    "ia": "highpass=f=140,equalizer=f=6000:t=q:w=1:g=3,chorus=0.7:0.8:22:0.25:0.3:1.6,"
          "aecho=0.8:0.6:28:0.18,acompressor=threshold=-18dB:ratio=3:makeup=2",
}

def apply_fx(audio, name):
    import subprocess
    if not name: return audio
    r = subprocess.run(["ffmpeg", "-v", "error", "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "1", "-i", "pipe:0",
                        "-af", FX[name], "-f", "f32le", "-ar", str(SAMPLE_RATE), "-ac", "1", "pipe:1"],
                       input=audio.astype(np.float32).tobytes(), capture_output=True, check=True)
    out = np.frombuffer(r.stdout, np.float32).copy()
    return np.pad(out, (0, max(0, len(audio) - len(out))))[:len(audio)]

_CACHE: dict = {}
_ENGINES = {"kokoro": _synth_kokoro, "piper": _synth_piper, "edge": _synth_edge, "qwen_a": _synth_qwen_a}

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
    speed = speed * spec.get("speed", 1.0)
    sentence_pause = spec.get("pause", sentence_pause)
    out, marks, t = [], [], 0.0
    def cached(s):
        key = (s, voice, round(speed, 3))
        if key not in _CACHE:
            if len(_CACHE) > 512: _CACHE.clear()
            _CACHE[key] = _trim_silence(fn(s if spec.get("raw") else normalize(s), spec["voice"], speed, spec))
        return _CACHE[key]
    gap = np.zeros(int(sentence_pause * SAMPLE_RATE), np.float32)
    for s in split_sentences(text):
        a = cached(s)
        d = len(a) / SAMPLE_RATE
        marks.append({"text": s, "start": round(t, 3), "end": round(t + d, 3)})
        out += [a, gap]; t += d + len(gap) / SAMPLE_RATE
    audio = np.concatenate(out) if out else np.zeros(1, np.float32)
    return apply_fx(audio, spec.get("fx")), marks
