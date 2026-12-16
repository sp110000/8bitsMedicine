"""Lecho musical procedural original (síntesis propia, sin muestras ni servicios de terceros).

Determinista: (semilla, duración, progresión, tempo) → mismo audio. Se usa sólo como lecho bajo la voz (≈ −28 LUFS
antes de la mezcla). Las músicas aprobadas del canal (p. ej. la identidad de EP00) siguen en scripts/ y no se tocan.
"""
from __future__ import annotations

import numpy as np

SR = 48000
NOTES = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6, "Gb": 6, "G": 7, "G#": 8,
         "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
PROGRESSIONS = {
    "contemplativo_re": [["D2", "A2", "D3", "F3"], ["Bb1", "F2", "Bb2", "D3"], ["F2", "C3", "F3", "A3"], ["C2", "G2", "C3", "E3"]],
    "mecanico_la": [["A1", "E2", "A2", "C3"], ["F1", "C2", "F2", "A2"], ["G1", "D2", "G2", "B2"], ["E1", "B1", "E2", "G#2"]],
    "sereno_fa": [["F2", "C3", "F3", "A3"], ["D2", "A2", "D3", "F3"], ["Bb1", "F2", "Bb2", "D3"], ["C2", "G2", "C3", "E3"]],
}
VERSION = 1


def hz(n):
    name, octv = (n[:-1], int(n[-1]))
    return 440.0 * 2 ** ((NOTES[name] + 12 * (octv + 1) - 69) / 12)


def _lp(x, a):
    """Paso bajo de un polo (vectorizado por bloques con lfilter de scipy)."""
    from scipy.signal import lfilter
    return lfilter([a], [1, -(1 - a)], x)


def bed(duration, progression="contemplativo_re", chord_s=4.0, seed=7, level_db=-28.0):
    """→ estéreo float32 (n, 2) a 48 kHz."""
    prog = PROGRESSIONS[progression]
    n = int((duration + 0.5) * SR); t = np.arange(n) / SR; out = np.zeros((n, 2))
    rng = np.random.default_rng(seed)
    k = 0; t0 = 0.0
    while t0 < duration:
        ch = prog[k % len(prog)]
        i0, i1 = int(max(0, t0 - 0.5) * SR), min(n, int((t0 + chord_s + 3.0) * SR)); tt = t[i0:i1]
        u = tt - t0
        env = np.clip(u / 1.8, 0, 1) * np.clip((chord_s + 2.2 - u) / 2.2, 0, 1) * (u > 0)
        for j, nt in enumerate(ch):
            f = hz(nt)
            x = sum(2 * ((tt * f * (1 + d) + rng.random()) % 1) - 1 for d in (-0.003, 0.0, 0.0035)) / 3
            x = _lp(x, 0.04) * env * (0.5 if j == 0 else 0.33)
            pan = (j - 1.5) * 0.22
            out[i0:i1, 0] += x * (1 - pan) * 0.5; out[i0:i1, 1] += x * (1 + pan) * 0.5
        # campana suave (quinta superior) al inicio de cada acorde
        fb = hz(ch[-1]) * 2
        e2 = np.exp(-np.clip(u, 0, None) / 1.6) * (u > 0)
        b = np.sin(2 * np.pi * fb * tt) * e2 * 0.05
        out[i0:i1, 0] += b * 0.8; out[i0:i1, 1] += b * 1.2
        t0 += chord_s; k += 1
    fade = np.clip((duration - t) / 1.5, 0, 1) * np.clip(t / 0.8, 0, 1)
    out *= fade[:, None]
    rms = np.sqrt(np.mean(out ** 2) + 1e-12)
    out *= 10 ** (level_db / 20) / rms * 0.7
    return out[: int(duration * SR)].astype(np.float32)
