"""python -m pytest -q tests   (o: python tests/test_studio.py)"""
import json, subprocess, sys, wave
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio import tts, narration
from studio.textnorm import normalize, split_sentences
from studio.config import SAMPLE_RATE, MODELS

def fake(text, voice, speed, spec=None):  # 0.06 s por carácter: rápido y determinista
    return (0.3 * np.sin(np.arange(int(len(text) * 0.06 / speed * SAMPLE_RATE)) / 9)).astype(np.float32)

def test_normalize():
    assert normalize("Las PGCs expresan c-KIT en la 6.ª sem.") == "Las células germinales primordiales expresan ce kit en la sexta semana"
    assert "12 a 20 micras" in normalize("miden 12-20 µm")
    assert "37 coma 5" in normalize("37,5 °C")
    assert split_sentences("Uno. ¿Dos? Tres!") == ["Uno.", "¿Dos?", "Tres!"]

def test_timeline_fit_and_srt(monkeypatch=None):
    tts._ENGINES["fake"] = fake
    proj = {"voice": "fake:x", "duration": 20, "scenes": [{"text": "a" * 100 + ". " + "b" * 80 + "."}, {"text": "c" * 120 + "."}]}
    audio, tl = narration.narrate(proj, log=lambda m: None)
    assert len(audio) == 20 * SAMPLE_RATE
    assert tl["speed"] > 1.0                       # se aceleró para caber
    s = tl["scenes"]
    assert s[0]["start"] == 0 and s[-1]["end"] == 20 and s[0]["end"] == s[1]["start"]
    sents = [x for sc in s for x in sc["sentences"]]
    assert all(a["end"] <= b["start"] for a, b in zip(sents, sents[1:]))
    assert sents[-1]["end"] <= 20
    assert narration.to_srt(tl).count("-->") == 3

def test_real_pgc_audio(tmp_path=Path("/tmp")):
    """Narración real con Kokoro: archivo válido, 24 kHz, sin clipping, con voz."""
    if not (MODELS / "kokoro-v1.0.onnx").exists():
        raise AssertionError("Faltan modelos: ejecuta python tools/download_models.py")
    from studio.audio import write_wav, to_mp3, normalize_peak, probe
    a, marks = tts.synthesize("Las células germinales primordiales migran hacia las crestas gonadales.")
    a = normalize_peak(a)
    w = write_wav(tmp_path / "pgc.wav", a); m = to_mp3(w, tmp_path / "pgc.mp3")
    with wave.open(str(w)) as f:
        assert f.getframerate() == 24000 and f.getnchannels() == 1 and f.getnframes() > 24000 * 2
    assert 0.05 < float(np.sqrt(np.mean(a ** 2))) and np.max(np.abs(a)) <= 1
    assert float(probe(m)["format"]["duration"]) > 2

if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"): f(); print("✓", k)
