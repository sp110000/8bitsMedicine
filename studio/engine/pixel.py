"""Primitivas pixel art sobre un lienzo de baja resolución.

El mundo se dibuja directamente a la resolución nativa (360×640 por defecto) a
través de la cámara, y después se escala con *nearest neighbor* (×3 → 1080×1920).
Así cada píxel del arte mide siempre lo mismo en pantalla aunque la cámara haga
zoom: al acercarse no se amplía una imagen borrosa, se *redibuja* con más
detalle (niveles de detalle, LOD).

Pillow dibuja polígonos y elipses sin antialiasing, lo que da bordes de píxel
nítidos. Las sombras son escalonadas: capas concéntricas desplazadas hacia la
fuente de luz con colores de una rampa (sin degradados suaves).
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw

LIGHT = (-0.55, -0.7)
FRAME_CY = 0.445  # centro óptico: zona de animación entre HUD (arriba) y subtítulos (abajo)  # luz cenital desde arriba-izquierda

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


def bayer(w, h):
    """Matriz de tramado ordenado (Bayer 4×4) del tamaño del lienzo."""
    return np.tile(BAYER4, (h // 4 + 1, w // 4 + 1))[:h, :w]


def hashf(*a):
    """Ruido determinista en [0,1) a partir de enteros/flotantes."""
    x = math.sin(sum(v * k for v, k in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return x - math.floor(x)


class View:
    """Transformación mundo → pantalla para un instante dado de la cámara."""

    def __init__(self, img: Image.Image, cx, cy, zoom, focus_depth=1.0):
        self.img = img
        self.d = ImageDraw.Draw(img)
        self.w, self.h = img.size
        self.cx, self.cy, self.zoom = cx, cy, zoom
        self.focus_depth = focus_depth

    # --- transformaciones --------------------------------------------------
    def s(self, x, y, depth=1.0):
        """Mundo → pantalla. depth<1 se mueve menos (parallax de fondo)."""
        z = self.zoom * (depth ** 0.5)
        return ((x - self.cx * depth) * z + self.w / 2, (y - self.cy * depth) * z + self.h * FRAME_CY)

    def px(self, length, depth=1.0):
        return length * self.zoom * (depth ** 0.5)

    @property
    def ppu(self):
        """Píxeles de pantalla por unidad de mundo: guía de nivel de detalle."""
        return self.zoom

    def visible(self, x, y, r=0):
        sx, sy = self.s(x, y)
        rr = self.px(r)
        return -rr - 4 <= sx <= self.w + rr + 4 and -rr - 4 <= sy <= self.h + rr + 4

    # --- primitivas ---------------------------------------------------------
    def ellipse(self, x, y, rx, ry, fill, outline=None, depth=1.0):
        sx, sy = self.s(x, y, depth)
        a, b = max(0.5, self.px(rx, depth)), max(0.5, self.px(ry, depth))
        self.d.ellipse([round(sx - a), round(sy - b), round(sx + a), round(sy + b)], fill=fill, outline=outline)

    def rect(self, x0, y0, x1, y1, fill):
        a = self.s(x0, y0); b = self.s(x1, y1)
        self.d.rectangle([round(a[0]), round(a[1]), round(b[0]), round(b[1])], fill=fill)

    def poly(self, pts, fill, outline=None, depth=1.0):
        sp = [tuple(round(v) for v in self.s(x, y, depth)) for x, y in pts]
        if len(sp) >= 3:
            self.d.polygon(sp, fill=fill, outline=outline)

    def line(self, pts, fill, width=1, depth=1.0):
        sp = [tuple(round(v) for v in self.s(x, y, depth)) for x, y in pts]
        if len(sp) >= 2:
            self.d.line(sp, fill=fill, width=max(1, int(width)))

    def dot(self, x, y, fill, size=1):
        sx, sy = self.s(x, y)
        sx, sy = int(sx), int(sy)
        self.d.rectangle([sx, sy, sx + size - 1, sy + size - 1], fill=fill)

    # --- formas con volumen -------------------------------------------------
    def blob_pts(self, x, y, rx, ry, rot=0.0, wobble=0.0, seed=0, t=0.0, n=None, bulge=None):
        """Contorno orgánico: elipse con ruido radial determinista y animado.
        bulge=(ángulo, fuerza) deforma hacia una dirección (pseudópodo)."""
        n = n or max(10, min(64, int(self.px(max(rx, ry)) * 1.6)))
        pts = []
        cr, sr = math.cos(rot), math.sin(rot)
        for i in range(n):
            a = 2 * math.pi * i / n
            k = 1.0
            if wobble:
                k += wobble * (math.sin(3 * a + seed * 1.7 + t * 1.3) * 0.6 + math.sin(5 * a - seed + t * 0.9) * 0.4)
            if bulge:
                ba, bs = bulge
                da = math.atan2(math.sin(a - ba + rot), math.cos(a - ba + rot))
                k += bs * max(0.0, math.cos(da)) ** 6
            ex, ey = math.cos(a) * rx * k, math.sin(a) * ry * k
            pts.append((x + ex * cr - ey * sr, y + ex * sr + ey * cr))
        return pts

    def shaded_blob(self, x, y, rx, ry, rmp, rot=0.0, wobble=0.0, seed=0, t=0.0, steps=None, bulge=None,
                    outline=True, highlight=True, depth=1.0):
        """Volumen escalonado: contorno oscuro + capas concéntricas desplazadas hacia la luz."""
        steps = steps or len(rmp) - 1
        lx, ly = LIGHT
        r0 = 0 if outline else 1
        for k in range(r0, steps + 1):
            f = 1 - k / (steps + 1.6)
            off = (1 - f) * 0.55
            cx_, cy_ = x + lx * rx * off, y + ly * ry * off
            pts = self.blob_pts(cx_, cy_, rx * f, ry * f, rot, wobble * f, seed, t, bulge=bulge)
            self.poly(pts, fill=rmp[min(k, len(rmp) - 1)], depth=depth)
        if highlight and self.px(max(rx, ry), depth) > 5:
            self.ellipse(x + lx * rx * 0.5, y + ly * ry * 0.5, max(rx * 0.12, 0.6 / self.zoom),
                         max(ry * 0.1, 0.6 / self.zoom), fill=rmp[-1], depth=depth)

    def tube(self, pts, radius, rmp, lumen=None, samples_per_px=0.6, depth=1.0):
        """Tubo (vaso, intestino, alantoides) con sombreado cilíndrico escalonado.
        radius: número o función(s∈[0,1])→radio. lumen: (fracción, color)."""
        path = resample(pts, max(8, int(path_length(pts) * self.px(1, depth) * samples_per_px)))
        rf = radius if callable(radius) else (lambda s, r=radius: r)
        n = len(path)
        steps = len(rmp) - 1
        lx, ly = LIGHT
        for k in range(steps + 1):
            f = 1 - k / (steps + 1.4)
            col = rmp[k]
            for i, (x, y) in enumerate(path):
                r = rf(i / max(1, n - 1)) * f
                off = rf(i / max(1, n - 1)) * (1 - f) * 0.5
                self.ellipse(x + lx * off, y + ly * off, r, r, fill=col, depth=depth)
        if lumen:
            frac, col = lumen
            for i, (x, y) in enumerate(path):
                r = rf(i / max(1, n - 1)) * frac
                self.ellipse(x, y, r, r, fill=col, depth=depth)
        return path


# --- utilidades geométricas -----------------------------------------------------

def path_length(pts):
    return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def catmull(pts, n):
    """Curva Catmull-Rom suave a través de los puntos de control."""
    if len(pts) < 3:
        return resample(pts, n)
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    segs = len(P) - 3
    for i in range(n):
        u = i / max(1, n - 1) * segs
        j = min(segs - 1, int(u)); s = u - j
        p0, p1, p2, p3 = P[j], P[j + 1], P[j + 2], P[j + 3]
        out.append(tuple(0.5 * ((2 * p1[c]) + (-p0[c] + p2[c]) * s + (2 * p0[c] - 5 * p1[c] + 4 * p2[c] - p3[c]) * s * s
                                + (-p0[c] + 3 * p1[c] - 3 * p2[c] + p3[c]) * s ** 3) for c in (0, 1)))
    return out


def resample(pts, n):
    """n puntos equiespaciados por longitud de arco a lo largo de una polilínea."""
    pts = list(pts)
    if len(pts) == 1 or n <= 1:
        return pts[:1] * max(1, n)
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    tot = L[-1] or 1.0
    out, j = [], 0
    for i in range(n):
        d = tot * i / (n - 1)
        while j < len(L) - 2 and L[j + 1] < d:
            j += 1
        seg = (L[j + 1] - L[j]) or 1.0
        u = (d - L[j]) / seg
        a, b = pts[j], pts[j + 1]
        out.append((a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u))
    return out


def point_at(pts, u):
    """Punto y tangente a fracción u∈[0,1] de la longitud de una polilínea."""
    u = max(0.0, min(1.0, u))
    L = [0.0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    d = L[-1] * u
    for j in range(len(pts) - 1):
        if L[j + 1] >= d:
            seg = (L[j + 1] - L[j]) or 1.0
            v = (d - L[j]) / seg
            a, b = pts[j], pts[j + 1]
            tx, ty = b[0] - a[0], b[1] - a[1]; m = math.hypot(tx, ty) or 1
            return (a[0] + tx * v, a[1] + ty * v), (tx / m, ty / m)
    a, b = pts[-2], pts[-1]; tx, ty = b[0] - a[0], b[1] - a[1]; m = math.hypot(tx, ty) or 1
    return pts[-1], (tx / m, ty / m)


def lerp(a, b, u):
    return a + (b - a) * u


def lerp_pts(A, B, u):
    n = max(len(A), len(B))
    A, B = resample(A, n), resample(B, n)
    return [(lerp(a[0], b[0], u), lerp(a[1], b[1], u)) for a, b in zip(A, B)]


def ease(x, kind="inout"):
    x = max(0.0, min(1.0, x))
    if kind == "linear":
        return x
    if kind == "out":
        return 1 - (1 - x) ** 3
    if kind == "in":
        return x ** 3
    return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2


def dither_mask(w, h, amount):
    """Máscara booleana de disolución tramada (transiciones sin mezcla alfa)."""
    return bayer(w, h) < amount
