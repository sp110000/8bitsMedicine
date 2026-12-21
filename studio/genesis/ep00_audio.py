"""EP00: voz del Testigo (Kokoro, Apache-2.0, voz sintética no clonada), banda sonora sintetizada y subtítulos SRT.

Uso: PYTHONPATH=. python -m studio.genesis.ep00_audio
"""
from __future__ import annotations
import json
from pathlib import Path
import numpy as np, soundfile as sf
from studio.tts import synthesize
from studio.config import SAMPLE_RATE as SR

VOICE = "kokoro:em_alex"  # misma voz que la serie de Embriología (petición del productor)
LINES = [
    ("P01", 0.6, "¿Qué sucedería si reiniciáramos la civilización humana desde cero?"),
    ("P02", 6.6, "Diez mil seres humanos. Sin tecnología. Sin historia."),
    ("P03", 13.1, "Sin recuerdos de nuestra civilización. Un planeta distante, con océanos, continentes, minerales y las mismas leyes físicas que gobiernan nuestro universo."),
    ("P04", 23.8, "Nadie les explicará cómo transformar la materia."),
    ("P05", 28.4, "Nadie les enseñará matemáticas. Nadie les revelará los secretos de la electricidad."),
    ("P06", 36.6, "Durante miles de generaciones tendrán que descubrirlo todo nuevamente."),
    ("P07", 44.8, "Pero alguien está observando."),
    ("P08A", 47.6, "Porque este experimento no pretende descubrir únicamente si los humanos pueden sobrevivir."),
    ("P08B", 54.4, "Pretende responder una pregunta mucho más profunda. ¿La inteligencia artificial fue un accidente de nuestra historia?"),
    ("P09", 63.4, "¿O es el destino hacia el que tiende toda civilización inteligente?"),
    ("P10", 70.8, "El experimento acaba de comenzar."),
]
DUR = 75.0


def score(n):
    """Pad grave en re menor con respiración lenta, pulso de 'observador' desde 44 s y un silencio antes del final."""
    t = np.arange(n) / SR
    out = np.zeros(n)
    rng = np.random.default_rng(7)
    for f, a in [(36.71, .5), (55.0, .3), (73.42, .25), (87.31, .15), (110.0, .12)]:
        out += a * np.sin(2 * np.pi * f * t + rng.uniform(0, 6)) * (0.7 + 0.3 * np.sin(2 * np.pi * t / (9 + f % 5)))
    noise = np.convolve(rng.standard_normal(n), np.ones(400) / 400, "same") * 3  # viento
    out += noise * 0.25
    pulse = (t > 44) & (t < 69.5)
    beat = np.exp(-((t % 1.6) * 9)) * np.sin(2 * np.pi * 55 * t)
    out += 0.6 * beat * pulse
    env = np.clip(t / 4, 0, 1) * np.where(t > 69.5, np.clip((70.3 - t) / 0.8, 0, 1), 1) + np.where(t > 70.8, np.clip((t - 70.8) / 1.5, 0, 1) * 0.8, 0)
    env *= np.clip((DUR - t) / 2.5, 0, 1)
    out *= env
    return out / np.abs(out).max() * 0.22


def srt_time(s):
    ms = int(round(s * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); se, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{se:02d},{ms:03d}"


def main(out="output/genesis/ep00/audio"):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    n = int(DUR * SR); vo = np.zeros(n); subs = []; timing = []
    starts = [l[1] for l in LINES] + [DUR]
    for i, (sid, t0, text) in enumerate(LINES):
        a, marks = synthesize(text, VOICE)
        d = len(a) / SR
        room = starts[i + 1] - t0 - 0.2
        if d > room:
            raise SystemExit(f"{sid}: la locución dura {d:.2f}s y sólo hay {room:.2f}s")
        s = int(t0 * SR); vo[s:s + len(a)] += a
        subs += [(t0 + mk['start'], t0 + mk['end'] + 0.15, mk['text']) for mk in marks]; timing.append({"shot": sid, "start": t0, "dur": round(d, 2), "slack": round(room - d, 2)})
    mix = vo * 0.95 + score(n) * (1 - 0.55 * (np.convolve(np.abs(vo), np.ones(SR // 4) / (SR // 4), "same") > 0.01))
    mix = mix / max(1.0, np.abs(mix).max() / 0.95)
    sf.write(out / "EP00_mix.wav", mix.astype(np.float32), SR)
    sf.write(out / "EP00_vo.wav", vo.astype(np.float32), SR)
    with open(out / "EP00.srt", "w") as f:
        for i, (a, b, tx) in enumerate(subs, 1):
            f.write(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{tx}\n\n")
    json.dump({"voice": VOICE, "engine": "Kokoro-82M (Apache-2.0)", "lines": timing}, open(out / "timing.json", "w"), indent=1, ensure_ascii=False)
    print(json.dumps(timing, ensure_ascii=False))


if __name__ == "__main__":
    main()
