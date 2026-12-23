"""Offline dialogue stems. Run with V3 assets and es_ES-sharvard-medium.onnx + json."""

import json, wave
from pathlib import Path
from piper_tts import PiperVoice, SynthesisConfig

Path("out").mkdir(exist_ok=True)
voice = PiperVoice.load("es_ES-sharvard-medium.onnx")
for i, (start, speaker, line) in enumerate(json.load(open("key.json"))):
    with wave.open(f"out/{i}.wav", "wb") as f:
        voice.synthesize_wav(
            line,
            f,
            SynthesisConfig(
                speaker_id=speaker,
                length_scale=[1.03, 1.08, 1.05, 1.08, 1.06, 1.07, 1.24][i],
            ),
        )
        print(i, f.getnframes() / f.getframerate())
