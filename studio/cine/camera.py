"""Cámara cinematográfica programable.

Plano = lista de claves {t, x, y, zoom, ease} y movimientos con nombre que ChatGPT puede pedir en JSON:
  establish (plano general fijo con deriva), dolly_in / dolly_out (zoom con avance), track (seguir una entidad con
  suavizado críticamente amortiguado), crane (desplazamiento vertical con zoom), pan, orbit (pseudo-órbita 2.5D por
  parallax), reveal (alejamiento que descubre el contexto), push_to (acercamiento a un ancla).
Interpolación: curvas de Bézier cúbicas (CSS-like) — nunca lineales; la escala se interpola en logaritmo
(el zoom percibido es uniforme). Micro-deriva de «cámara en mano» opcional y determinista.
"""
from __future__ import annotations
import math
import numpy as np

EASES = {"linear": (0, 0, 1, 1), "inout": (0.42, 0, 0.58, 1), "in": (0.42, 0, 1, 1), "out": (0, 0, 0.58, 1),
         "cine": (0.65, 0, 0.35, 1), "soft": (0.25, 0.1, 0.25, 1), "snap": (0.2, 0.9, 0.3, 1)}
MOVES = ["establish", "dolly_in", "dolly_out", "track", "crane", "pan", "orbit", "reveal", "push_to", "hold"]


def bezier_ease(u, p):
    """Bézier cúbica (0,0)-(p1)-(p2)-(1,1): resuelve x(s)=u por Newton y devuelve y(s)."""
    u = min(1.0, max(0.0, u)); x1, y1, x2, y2 = p
    s = u
    for _ in range(8):
        x = 3 * (1 - s) ** 2 * s * x1 + 3 * (1 - s) * s * s * x2 + s ** 3 - u
        dx = 3 * (1 - s) ** 2 * x1 + 6 * (1 - s) * s * (x2 - x1) + 3 * s * s * (1 - x2)
        if abs(dx) < 1e-6:
            break
        s = min(1.0, max(0.0, s - x / dx))
    return 3 * (1 - s) ** 2 * s * y1 + 3 * (1 - s) * s * s * y2 + s ** 3


class Camera:
    def __init__(self, keys, track=None, handheld=0.0, seed=0):
        """keys: [{t, x, y, zoom, ease}] ordenadas; track: función t → (x, y) o None; handheld: amplitud (px)."""
        self.keys = sorted(keys, key=lambda k: k["t"]); self.track = track; self.hh = handheld; self.seed = seed

    def at(self, t):
        K = self.keys
        if t <= K[0]["t"]:
            a = b = K[0]; u = 0.0
        elif t >= K[-1]["t"]:
            a = b = K[-1]; u = 1.0
        else:
            i = max(j for j in range(len(K)) if K[j]["t"] <= t)
            a, b = K[i], K[i + 1]
            u = bezier_ease((t - a["t"]) / max(1e-6, b["t"] - a["t"]), EASES.get(b.get("ease", "cine"), EASES["cine"])
                            if isinstance(b.get("ease", "cine"), str) else b["ease"])
        x = a["x"] + (b["x"] - a["x"]) * u; y = a["y"] + (b["y"] - a["y"]) * u
        z = math.exp(math.log(a["zoom"]) + (math.log(b["zoom"]) - math.log(a["zoom"])) * u)
        w = (a.get("track_w", 0) + (b.get("track_w", 0) - a.get("track_w", 0)) * u) if self.track else 0
        if w > 0:
            tx, ty = self.track(t)
            x, y = x + (tx - x) * w, y + (ty - y) * w
        if self.hh:
            x += self.hh / z * (math.sin(t * 0.73 + self.seed) * 0.6 + math.sin(t * 1.31 + 2 * self.seed) * 0.4)
            y += self.hh / z * (math.sin(t * 0.61 + 1 + self.seed) * 0.6 + math.sin(t * 1.17 + 3 * self.seed) * 0.4)
        return x, y, z


def smooth_track(sim, ids, fps, omega=2.2):
    """Seguimiento con resorte críticamente amortiguado del centroide de `ids` (sin tirones)."""
    pos = sim["pos"][:, ids, :]; alive = sim["alive"][:, ids]
    c = np.array([pos[f][alive[f]].mean(0) if alive[f].any() else pos[f].mean(0) for f in range(len(pos))])
    out = np.zeros_like(c); x = c[0].copy(); v = np.zeros(2); dt = 1.0 / fps
    for f in range(len(c)):
        a = omega * omega * (c[f] - x) - 2 * omega * v
        v += a * dt; x += v * dt; out[f] = x
    t0 = sim["t0"]

    def f(t):
        k = int(np.clip(round((t - t0) * fps), 0, len(out) - 1)); return out[k]
    return f
