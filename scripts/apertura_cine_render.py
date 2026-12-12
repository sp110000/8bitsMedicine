"""BySP · render de la apertura académica cinematográfica (9:16, 1080×1920, 24 fps) con diseño sonoro original.

    python3 scripts/apertura_cine_render.py <salida> [--res 1080x1920] [--fps 24]
"""
import argparse, json, subprocess, sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.brand import apertura_cine as ac

JER = {"asignatura": "Embriología", "capitulo": {"n": 1, "titulo": "Células germinales primordiales"},
       "episodio": {"n": 0, "titulo": "Prólogo"}}
SR = 48000


def sonido(D, path):
    """Diseño sonoro procedural original (sin muestras de terceros): lecho grave, aire ligado al movimiento de cámara,
    brillo durante el barrido de luz sobre el título, impacto grave al completarse, campanas suaves para capítulo y
    episodio, ascenso final hacia el embrión. Reverberación por convolución."""
    n = int(D * SR); t = np.arange(n) / SR; rng = np.random.default_rng(5)
    R = lambda a, b: np.clip((t - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((t - a) / (b - a), 0, 1))
    env_in = R(0, 2.5) * (1 - R(D - 1.2, D))
    drone = sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 0.07 * t * k)) * a
                for k, (f, a) in enumerate([(55, 0.5), (82.4, 0.3), (110, 0.18), (164.8, 0.08)], 1))
    drone *= env_in * (0.5 + 0.5 * R(6.5, 9.5))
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
    x = drone * 0.35 + air + sh + boom + rev + bell + rise
    ir = rng.normal(0, 1, int(2.2 * SR)) * np.exp(-np.arange(int(2.2 * SR)) / SR * 2.6)
    wet = np.convolve(x, ir, "full")[:n] / 60
    L = x + wet * 0.8; Rr = x * 0.96 + np.roll(wet, 331) * 0.8
    st = np.stack([L, Rr], 1); st /= np.abs(st).max() / 0.7
    import wave
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--res", default="1080x1920"); ap.add_argument("--fps", type=int, default=24)
    a = ap.parse_args(); out = Path(a.out); fr = out / "frames"; fr.mkdir(parents=True, exist_ok=True)
    W, H = map(int, a.res.split("x")); A = ac.Apertura(JER, W=W, H=H); n = int(round(ac.DUR * a.fps))
    for i in range(n):
        f = fr / f"{i:04d}.png"
        if not f.exists(): Image.fromarray(A.frame(i / a.fps)).save(f)
        if i % 24 == 0: print(f"{i}/{n}", flush=True)
    sonido(ac.DUR, out / "sonido.wav")
    mp4 = out / "BySP_apertura_Embriologia_C01_E00.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(a.fps), "-i", str(fr / "%04d.png"), "-i", str(out / "sonido.wav"),
                    "-c:v", "libx264", "-preset", "slow", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                    "-af", "loudnorm=I=-16:TP=-1.5", "-ar", "48000", "-shortest", str(mp4)], check=True)
    (out / "apertura.json").write_text(json.dumps({"jerarquia": JER, "res": [W, H], "fps": a.fps, "dur": ac.DUR,
                                                   "eye": ac.EYE, "tgt": ac.TGT}, ensure_ascii=False, indent=1))
    print(mp4)


if __name__ == "__main__":
    main()
