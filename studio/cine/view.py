"""Vista de cámara: transforma mundo → pantalla (resolución interna) con capas de parallax."""
from __future__ import annotations
import numpy as np


class View:
    def __init__(self, W, H, cx, cy, z, focus=0.0):
        self.W, self.H = W, H
        # encaje a la rejilla de píxel: el desplazamiento de cámara es un entero de píxeles → sin «nadado» del tramado
        self.ox = round(cx * z); self.oy = round(cy * z)
        self.cx, self.cy, self.z, self.focus = self.ox / z, self.oy / z, z, focus

    def s(self, x, y, par=1.0):
        """par: 1 = plano principal; <1 = fondo (se mueve menos, se ve más pequeño); >1 = primer plano."""
        k = self.z * (0.55 + 0.45 * par) if par != 1.0 else self.z
        return (np.asarray(x) - self.cx * par) * k + self.W / 2 + (self.cx * par - self.cx * par) * 0, \
               (np.asarray(y) - self.cy * par) * k + self.H / 2

    def pts(self, P, par=1.0):
        P = np.asarray(P, np.float64)
        x, y = self.s(P[:, 0], P[:, 1], par)
        return np.stack([x, y], 1)

    def world_grid(self, box, par=1.0):
        x0, y0, x1, y1 = box
        k = self.z * (0.55 + 0.45 * par) if par != 1.0 else self.z
        xs = (np.arange(x0, x1) - self.W / 2) / k + self.cx * par
        ys = (np.arange(y0, y1) - self.H / 2) / k + self.cy * par
        return np.meshgrid(xs, ys)

    def px(self, world_len):
        return world_len * self.z

    @property
    def dither_offset(self):
        return (int(self.ox) % 4, int(self.oy) % 4)
