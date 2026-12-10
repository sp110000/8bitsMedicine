"""Cámara virtual independiente del mundo biológico.

Fotogramas clave {t, x, y, zoom, ease} interpolados con curvas de aceleración;
admite seguimiento de entidades («follow»), sacudida nula por defecto (nada de
movimiento gratuito) y enfoque selectivo simulado (profundidad de foco).
"""
from __future__ import annotations
from dataclasses import dataclass, field
from .pixel import ease, lerp


@dataclass
class Key:
    t: float
    x: float
    y: float
    zoom: float
    ease: str = "inout"
    follow: str | None = None   # id de entidad/grupo a seguir
    focus: float = 1.0          # profundidad enfocada (1 = plano principal)


@dataclass
class Camera:
    keys: list = field(default_factory=list)

    def add(self, **kw):
        self.keys.append(Key(**kw)); self.keys.sort(key=lambda k: k.t); return self

    def at(self, t, tracker=None):
        """Devuelve (x, y, zoom, focus) en el instante t. tracker(id)→(x,y) para seguimiento."""
        ks = self.keys
        if not ks:
            return 180.0, 320.0, 1.0, 1.0

        def pos(k):
            if k.follow and tracker:
                p = tracker(k.follow)
                if p:
                    return p
            return k.x, k.y

        if t <= ks[0].t:
            x, y = pos(ks[0]); return x, y, ks[0].zoom, ks[0].focus
        for a, b in zip(ks, ks[1:]):
            if a.t <= t <= b.t:
                u = ease((t - a.t) / max(1e-6, b.t - a.t), b.ease)
                (ax, ay), (bx, by) = pos(a), pos(b)
                # el zoom se interpola en escala logarítmica: acercamiento perceptivamente uniforme
                import math
                z = math.exp(lerp(math.log(a.zoom), math.log(b.zoom), u))
                return lerp(ax, bx, u), lerp(ay, by, u), z, lerp(a.focus, b.focus, u)
        x, y = pos(ks[-1]); return x, y, ks[-1].zoom, ks[-1].focus
