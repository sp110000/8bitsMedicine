"""EP01 · E4: pista de voz A del §4 con silencios de montaje (sin cambiar voz, velocidad ni texto).

    python3 scripts/ep01_e4_voz.py <trabajo>   → <trabajo>/voz_E4.wav (desde t=0 de E4) y marcas_E4.json

Cada silencio de PAUSAS (ep01_e4.py) se inserta en la pausa natural de la locución más próxima al final de la
palabra clave (ventana ±0,45 s), de modo que nunca se corta una sílaba. Las marcas se devuelven SIN las pausas
y con la lista de cortes reales; ep01_e4.tiempos() aplica los mismos desplazamientos a la imagen.
"""
import json, sys
from pathlib import Path
import numpy as np
import soundfile as sf
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from studio.tts import synthesize
from studio.config import SAMPLE_RATE as SR
import ep01_e4 as e4

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
audio, marcas = synthesize(e4.TXT, voice="voz_a", speed=1.0)
env = np.sqrt(np.convolve(audio.astype(np.float64) ** 2, np.ones(480) / 480, "same"))   # RMS 20 ms
cortes = []
for k, g in e4.PAUSAS.items():
    t0 = e4._t_char(marcas, e4.TXT.find(k) + len(k)); a, b = int((t0 - 0.45) * SR), int((t0 + 0.45) * SR)
    i = a + int(np.argmin(env[max(0, a):b])); cortes.append((i / SR, g))
pista = []; prev = 0
for ts, g in sorted(cortes):
    i = int(ts * SR); pista += [audio[prev:i], np.zeros(int(g * SR), np.float32)]; prev = i
pista.append(audio[prev:])
lead = np.zeros(int((e4.PRE + 0.35) * SR), np.float32)
sf.write(out / "voz_E4.wav", np.concatenate([lead] + pista), SR)
(out / "marcas_E4.json").write_text(json.dumps({"marcas": marcas, "cortes": [(round(a, 3), b) for a, b in cortes]}, ensure_ascii=False, indent=1), encoding="utf-8")
print("voz E4:", round(len(audio) / SR, 2), "s +", sum(g for _, g in cortes), "s de pausas; cortes", cortes)
