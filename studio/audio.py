"""Escritura y validación de audio (WAV PCM16 + MP3 normalizado a −16 LUFS)."""
import json, subprocess, wave
from pathlib import Path
import numpy as np
from .config import SAMPLE_RATE

def write_wav(path, audio, sr=SAMPLE_RATE):
    pcm = (np.clip(audio, -1, 1) * 32767).astype("<i2")
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    return Path(path)

def normalize_peak(audio, peak=0.89):
    m = float(np.max(np.abs(audio))) or 1.0
    return (audio * (peak / m)).astype(np.float32)

def to_mp3(wav, mp3, bitrate="160k"):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(wav), "-af", "loudnorm=I=-16:TP=-1.5:LRA=11",
                    "-ar", "44100", "-codec:a", "libmp3lame", "-b:a", bitrate, str(mp3)], check=True)
    return Path(mp3)

def probe(path):
    """Valida el archivo con ffprobe y devuelve métricas básicas."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,format_name:stream=codec_name,sample_rate,channels,width,height,r_frame_rate",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    return json.loads(r.stdout)
