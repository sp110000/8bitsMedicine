"""EP06 · efectos sonoros originales (procedurales, sin muestras de terceros): lecho tisular grave, transiciones de
plano (respiración filtrada), «barrido» del corte (E4), pulsos suaves de la ruta luminosa (E6) y descenso de escala (E8).

    python3 scripts/ep06_sonido.py <trabajo>      → <trabajo>/stems/sfx.wav (estéreo 48 kHz)
Convención declarada: el interior del embrión no tiene este sonido; es diseño sonoro, como el color convencional.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
SR = 48000; R = np.random.default_rng(606)
ROOT = Path(__file__).resolve().parents[1]
W0 = Path(sys.argv[1]); PLAN = json.loads((ROOT / "plans/ep06/ep06_narracion.json").read_text(encoding="utf-8"))
dur = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)
IDS = [s["id"] for s in PLAN["shots"]]; D = {k: dur(W0 / f"limpio/{k}.mp4") for k in IDS}
T0, acc = {}, 0.0
for k in IDS: T0[k] = acc; acc += D[k]
N = int(acc * SR); out = np.zeros((N, 2))
bp = lambda x, a, b: sosfilt(butter(2, [a, b], "band", fs=SR, output="sos"), x, axis=0)
lp = lambda x, f: sosfilt(butter(2, f, "low", fs=SR, output="sos"), x, axis=0)
def add(t, x, g=1.0):
    i = int(t * SR); x = x[: max(0, N - i)]; out[i:i + len(x)] += g * x
def env(n, a, r): e = np.ones(n); na, nr = int(a * SR), int(r * SR); e[:na] = np.linspace(0, 1, na) ** 2; e[n - nr:] *= np.linspace(1, 0, nr) ** 2; return e
# lecho: ruido rosa muy grave + latido lento de presión (convención)
t = np.arange(N) / SR
bed = lp(np.cumsum(R.normal(size=(N, 2)), 0) * 0.002, 180); bed -= lp(bed, 8)
bed *= 0.6 + 0.4 * np.sin(2 * np.pi * 0.11 * t)[:, None]
out += bed / (np.abs(bed).max() + 1e-9) * 0.05
for k in IDS[1:]:                                    # transición: soplo filtrado que sube hacia el corte
    n = int(1.6 * SR); x = bp(R.normal(size=(n, 2)), 300, 2400) * env(n, 1.1, 0.5)[:, None]; add(T0[k] - 1.1, x, 0.05)
n = int(3.0 * SR); x = bp(R.normal(size=(n, 2)), 1200, 6000) * env(n, 0.2, 2.4)[:, None]; add(T0["E4"] + 0.2, x, 0.04)   # barrido del corte
for j in range(6):                                   # ruta luminosa: pulsos tonales suaves
    n = int(1.2 * SR); tt = np.arange(n) / SR; f = 392 * 2 ** (j / 12 * 2)
    x = (np.sin(2 * np.pi * f * tt) * np.exp(-tt * 3))[:, None] * np.r_[0.8, 1.0]; add(T0["E6"] + 1.5 + j * 2.6, x, 0.025)
n = int(D["E8"] * SR); tt = np.arange(n) / SR; f = 110 * 2 ** (-tt / 4)            # descenso de escala
x = (np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 2.0, 1.5))[:, None] * np.r_[1.0, 0.9]
add(T0["E8"], x + bp(R.normal(size=(n, 2)), 80, 600) * env(n, 2.5, 1.5)[:, None] * 0.6, 0.05)
(W0 / "stems").mkdir(parents=True, exist_ok=True); sf.write(W0 / "stems/sfx.wav", out.astype(np.float32), SR, subtype="FLOAT"); print("sfx", round(acc, 2), "s")
