"""BySP · render de la apertura académica cinematográfica (9:16, 1080×1920, 24 fps) con diseño sonoro original.

    python3 scripts/apertura_cine_render.py <salida> [--res 1080x1920] [--fps 24]
"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.brand import apertura_cine as ac

# identificador único independiente del idioma + textos por idioma (sólo «es» mientras se valida la versión española)
ID = "EMB-C01-E00"
TEXTOS = {"es": {"asignatura": "Embriología", "capitulo": {"n": 1, "titulo": "Células germinales primordiales"},
                 "episodio": {"n": 0, "titulo": "Prólogo"}}}
JER = TEXTOS["es"]
SR = 48000


def _hz(nota):
    """'D4' → Hz (temperamento igual, La4 = 440)."""
    idx = {"C": -9, "D": -7, "E": -5, "F": -4, "G": -2, "A": 0, "B": 2}
    k = idx[nota[0]] + (1 if "#" in nota else 0) + 12 * (int(nota[-1]) - 4)
    return 440.0 * 2 ** (k / 12)


def _lp(x, a):
    """Paso bajo de un polo (a ∈ (0,1): menor = más oscuro)."""
    from scipy.signal import lfilter
    return lfilter([a], [1, a - 1], x)


def musica(D):
    """Identidad musical BySP (original): motivo de 5 notas en re menor (re–la–fa–sol–la → re agudo), cuerdas,
    trompas sintéticas, redoble de timbal hacia el acorde de re mayor del título y arpegio de arpa final."""
    n = int(D * SR); t = np.arange(n) / SR; out = np.zeros(n); rng = np.random.default_rng(9)
    def env(t0, dur, att=0.3, rel=0.8):
        u = t - t0; return np.clip(u / att, 0, 1) * np.clip((t0 + dur + rel - t) / rel, 0, 1) * (u > 0)
    def strings(notas, t0, dur, amp, att=1.2, rel=1.5):
        for nt in notas:
            f = _hz(nt); x = sum(((2 * ((t * f * (1 + d)) % 1) - 1)) for d in (-0.003, 0.0, 0.0035)) / 3
            out[:] += _lp(x, 0.08) * env(t0, dur, att, rel) * amp
    def horn(nt, t0, dur, amp, glide=None):
        f = _hz(nt); vib = 1 + 0.004 * np.sin(2 * np.pi * 5.2 * t) * np.clip((t - t0 - 0.25) / 0.4, 0, 1)
        ph = np.cumsum(f * vib) / SR; x = sum(np.sin(2 * np.pi * k * ph) / k ** 1.1 for k in range(1, 9))
        e = env(t0, dur, 0.12, 0.45); out[:] += (_lp(x, 0.15) * (1 - e) + _lp(x, 0.4) * e) * e * amp
    def timp(t0, amp, f=73.4):
        u = np.clip(t - t0, 0, None); x = np.sin(2 * np.pi * (f * u - 3 * u * u)) * np.exp(-u * 2.2) + rng.normal(0, 1, n) * np.exp(-u * 30) * 0.3
        out[:] += x * (t >= t0) * amp
    def harp(nt, t0, amp):
        f = _hz(nt); L = int(SR / f); buf = rng.uniform(-1, 1, L); m = int(2.5 * SR); y = np.zeros(m)
        for i in range(m): y[i] = buf[i % L]; buf[i % L] = 0.996 * 0.5 * (buf[i % L] + buf[(i + 1) % L])
        i0 = int(t0 * SR); k = min(m, n - i0); out[i0:i0 + k] += y[:k] * amp
    strings(["D2", "A2", "D3", "F3"], 0.0, 7.5, 0.10, 2.5, 2.0)                       # lecho en re menor
    motif = [("D4", 3.7, 0.85), ("A4", 4.6, 0.55), ("F4", 5.2, 0.45), ("G4", 5.7, 0.45), ("A4", 6.2, 0.75), ("D5", 7.0, 2.2)]
    for nt, t0, d in motif: horn(nt, t0, d, 0.16)
    strings(["A2", "E3", "A3", "C#4"], 7.2, 2.0, 0.09, 1.0, 0.6)                      # dominante: tensión
    for k, tt in enumerate(np.arange(7.9, 9.35, 0.09)): timp(tt, 0.05 + 0.25 * (k / 16) ** 2, 55.0)   # redoble
    timp(9.4, 0.9)
    strings(["D2", "A2", "D3", "F#3", "A3", "D4"], 9.4, 3.0, 0.10, 0.15, 1.6)            # re mayor: el título
    for nt in ("D3", "A3", "D4", "F#4"): horn(nt, 9.4, 1.8, 0.07)
    horn("A4", 9.45, 1.6, 0.06)
    for k, nt in enumerate(["D4", "A4", "D5", "F#5", "A5", "D6"]): harp(nt, 10.9 + k * 0.22, 0.10)   # hacia el embrión
    strings(["D3", "A3", "F#4"], 10.8, D - 11.2, 0.05, 1.0, 1.2)
    return out


def sonido(D, path):
    """Diseño sonoro procedural original (sin muestras de terceros): lecho grave, aire ligado al movimiento de cámara,
    brillo durante el barrido de luz sobre el título, impacto grave al completarse, campanas suaves para capítulo y
    episodio, ascenso final hacia el embrión. Reverberación por convolución."""
    n = int(D * SR); t = np.arange(n) / SR; rng = np.random.default_rng(5)
    R = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    env_in = R(0, 2.5) * (1 - R(D - 1.2, D))
    drone = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.07 * t * k)) * a
                for k, (f, a) in enumerate([(55, 0.5), (82.4, 0.3), (110, 0.18), (164.8, 0.08)], 1))
    drone *= env_in * (0.5 + 0.5 * R(6.5, 9.5)) * 0.5
    # aire: ruido filtrado cuya intensidad sigue la velocidad de la cámara
    sp = np.array([np.linalg.norm(ac._catmull(ac.EYE, min(D, x + 0.05)) - ac._catmull(ac.EYE, x)) / 0.05 for x in np.linspace(0, D, 200)])
    sp = np.interp(t, np.linspace(0, D, 200), sp / sp.max())
    noise = rng.normal(0, 1, n); air = np.convolve(noise, np.ones(40) / 40, "same") - np.convolve(noise, np.ones(400) / 400, "same")
    air *= 0.35 * sp ** 1.5
    # brillo (parciales agudos con trémolo) durante el barrido de luz
    sh = sum(np.sin(2 * np.pi * f * t) * (0.5 + 0.5 * np.sin(2 * np.pi * (3 + i) * t)) for i, f in enumerate([1318.5, 1760, 2093, 2637]))
    sh *= 0.045 * R(3.6, 5.0) * (1 - R(7.4, 9.0))
    # impacto grave + barrido inverso antes del título completo (9,4 s)
    ti = 9.4; u = np.clip(t - ti, 0, None)
    boom = np.sin(2 * np.pi * (48 * u - 8 * u * u)) * np.exp(-u * 1.6) * (t >= ti) * 0.9
    rev = rng.normal(0, 1, n); rev = np.convolve(rev, np.ones(25) / 25, "same") * R(7.9, ti) * (t < ti) * 0.25
    # campanas suaves: capítulo y episodio
    bell = np.zeros(n)
    for tb, f0 in ((8.5, 659.3), (9.45, 880.0)):
        u = np.clip(t - tb, 0, None); bell += (t >= tb) * sum(np.sin(2 * np.pi * f0 * r * u) * np.exp(-u * (1.2 + r)) * a
                                                         for r, a in ((1, 0.12), (2.76, 0.05), (5.4, 0.025)))
    rise = np.sin(2 * np.pi * (220 + 110 * R(10.8, D)) * t) * 0.05 * R(10.8, 12.0) * (1 - R(D - 0.8, D))
    x = drone * 0.35 + air * 0.8 + sh * 0.7 + boom * 0.7 + rev + bell + rise + musica(D) * 1.6
    ir = rng.normal(0, 1, int(2.2 * SR)) * np.exp(-np.arange(int(2.2 * SR)) / SR * 2.6)
    wet = np.convolve(x, ir, "full")[:n] / 60
    L = x + wet * 0.8; Rr = x * 0.96 + np.roll(wet, 331) * 0.8
    st = np.stack([L, Rr], 1); st /= np.abs(st).max() / 0.7
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--res", default="1080x1920"); ap.add_argument("--fps", type=int, default=24); ap.add_argument("--idioma", default="es")
    ap.add_argument("--episodio", type=int, default=None); ap.add_argument("--titulo", default=None)
    ap.add_argument("--ultimo", type=float, default=None, help="solo los últimos S segundos (intro corta, decisión 2026-12-17)")
    a = ap.parse_args(); out = Path(a.out); fr = out / "frames"; fr.mkdir(parents=True, exist_ok=True)
    W, H = map(int, a.res.split("x")); J = json.loads(json.dumps(TEXTOS[a.idioma]))
    global ID
    if a.episodio is not None:
        J["episodio"] = {"n": a.episodio, "titulo": a.titulo or J["episodio"]["titulo"]}; ID = f"EMB-C01-E{a.episodio:02d}"
    A = ac.Apertura(J, W=W, H=H); n = int(round(ac.DUR * a.fps))
    k0 = max(0, n - int(round(a.ultimo * a.fps))) if a.ultimo else 0
    for i in range(k0, n):
        f = fr / f"{i:04d}.png"
        if not f.exists(): Image.fromarray(A.frame(i / a.fps)).save(f)
        if i % 24 == 0: print(f"{i}/{n}", flush=True)
    sonido(ac.DUR, out / "sonido.wav")
    mp4 = out / f"BySP_apertura_{ID}_{a.idioma}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(a.fps), "-start_number", str(k0), "-i", str(fr / "%04d.png"),
                    "-ss", f"{k0 / a.fps:.3f}", "-i", str(out / "sonido.wav"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                    "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000", "-shortest", str(mp4)], check=True)
    (out / "apertura.json").write_text(json.dumps({"id": ID, "idioma": a.idioma, "jerarquia": J, "res": [W, H], "fps": a.fps, "dur": ac.DUR,
                                                   "eye": ac.EYE, "tgt": ac.TGT}, ensure_ascii=False, indent=1))
    print(mp4)


if __name__ == "__main__":
    main()
