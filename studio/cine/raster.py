"""Rasterizador pixel art con iluminación diferida.

Cada primitiva se dibuja como MÁSCARA (sin antialiasing) + material + modulación de detalle. Su relieve se
obtiene de la transformada de distancia de la propia máscara (bisel orgánico) y de un campo de altura opcional;
la normal sale del gradiente. La luz se evalúa en el momento de dibujar (clave direccional con «wrap» para
translucidez, contorno/rim, oclusión de contacto) y el resultado es un NIVEL continuo por píxel. Al final,
`resolve()` cuantiza cada nivel a la rampa de su material con un tramado Bayer anclado al mundo (no «nada»
al desplazar la cámara) y aplica contornos selectivos de un píxel: bordes nítidos, sin desenfoque.
"""
from __future__ import annotations
import cv2
import numpy as np
from .materials import INDEX, LUT, LEVELS, PROPS

BAYER4 = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]], np.float32) + 0.5) / 16.0

KEY = np.array([-0.55, -0.62, 0.56], np.float32); KEY /= np.linalg.norm(KEY)   # luz clave: arriba-izquierda, hacia el espectador
RIM = np.array([0.75, 0.55, 0.35], np.float32); RIM /= np.linalg.norm(RIM)     # contraluz: abajo-derecha


DITHER = 0.0  # amplitud del tramado ordenado (0 = bandas de paleta limpias; 0,9 = tramado completo)


class Canvas:
    def __init__(self, w, h, dither_offset=(0, 0), ss=1):
        self.w, self.h = w, h
        self.ss = ss  # factor de supermuestreo: los parámetros en píxeles (bisel, sombra, contorno) se escalan
        self.mat = np.full((h, w), INDEX["void"], np.int16)
        self.lev = np.zeros((h, w), np.float32)        # nivel de luz 0..1
        self.edge = np.zeros((h, w), np.int8)          # 1 = contorno oscuro, 2 = contorno de luz (rim)
        self.z = np.full((h, w), -1e9, np.float32)     # profundidad (mayor = más cerca)
        self.emit = np.zeros((h, w), np.float32)
        ox, oy = dither_offset
        yy, xx = np.mgrid[0:h, 0:w]
        self.bayer = BAYER4[(yy + oy) % 4, (xx + ox) % 4]
        self.dither = DITHER
        self.ids = {}                                  # id de entidad → bbox (para QA / registro)

    # ------------------------------------------------------------------ utilidades
    def clip(self, x0, y0, x1, y1):
        x0, y0 = max(0, int(np.floor(x0))), max(0, int(np.floor(y0)))
        x1, y1 = min(self.w, int(np.ceil(x1))), min(self.h, int(np.ceil(y1)))
        return (x0, y0, x1, y1) if x1 > x0 and y1 > y0 else None

    def fill(self, material, level=0.5):
        self.mat[:] = INDEX[material]; self.lev[:] = level

    # ------------------------------------------------------------------ primitiva genérica
    def paint(self, mask, box, material, z=0.0, bevel=4.0, height=None, detail=None, level=None,
              light=1.0, shadow=0.0, outline=True, rim=0.6, ao=0.35, emit=0.0, eid=None, flat=False):
        """mask: bool[h,w] dentro de box=(x0,y0,x1,y1). detail: float[h,w] sumado al nivel (texturas, núcleos…).
        height: float[h,w] 0..1 adicional (cúpulas). shadow: desplazamiento (px) de la sombra proyectada."""
        if box is None or not mask.any():
            return
        x0, y0, x1, y1 = box
        m = INDEX[material]; dif, has_out, wrap, em = PROPS[m]
        k = self.ss
        bevel, shadow = bevel * k, shadow * k
        zr = self.z[y0:y1, x0:x1]
        vis = mask & (zr <= z)
        if not vis.any():
            return
        # sombra proyectada y oclusión de contacto sobre lo que ya hay debajo
        if shadow > 0 or ao > 0:
            pad = int(max(shadow, 2) + 4)
            X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(self.w, x1 + pad), min(self.h, y1 + pad)
            big = np.zeros((Y1 - Y0, X1 - X0), np.float32)
            big[y0 - Y0:y1 - Y0, x0 - X0:x1 - X0] = mask
            occ = np.zeros_like(big)
            if shadow > 0:
                M = np.float32([[1, 0, -KEY[0] * shadow * 1.4], [0, 1, -KEY[1] * shadow * 1.4]])
                occ = np.maximum(occ, 0.55 * cv2.warpAffine(big, M, (big.shape[1], big.shape[0]), flags=cv2.INTER_NEAREST))
            if ao > 0:
                occ = np.maximum(occ, ao * cv2.GaussianBlur(big, (0, 0), 1.6 + bevel * 0.25))
            under = self.lev[Y0:Y1, X0:X1]
            behind = self.z[Y0:Y1, X0:X1] < z
            under[behind] *= (1 - occ[behind])
        # relieve: bisel desde el borde + cúpula opcional
        d = cv2.distanceTransform(np.pad(mask, 1).astype(np.uint8), cv2.DIST_L2, 3)[1:-1, 1:-1]
        h = 1.0 - (1.0 - np.minimum(1.0, d / max(bevel, 0.5))) ** 2
        if height is not None:
            h = h * 0.45 + height * 0.55
        if flat:
            nx = np.zeros_like(h); ny = np.zeros_like(h); nz = np.ones_like(h)
        else:
            gy, gx = np.gradient(h * bevel * 0.9 / k)
            nz = np.ones_like(h); n = np.sqrt(gx * gx + gy * gy + 1)
            nx, ny, nz = -gx / n, -gy / n, nz / n
        ndl = nx * KEY[0] + ny * KEY[1] + nz * KEY[2]
        diff = np.clip((ndl + wrap) / (1 + wrap), 0, 1)
        base = 0.22 + 0.7 * diff * dif * light + (1 - dif) * 0.45
        if level is not None:
            base = base * 0.4 + level * 0.6 if dif > 0 else np.full_like(h, level)
        if detail is not None:
            base = base + detail
        rimt = np.clip(nx * RIM[0] + ny * RIM[1], 0, 1) * (d <= 1.5 * k) * rim
        lev = np.clip(base + rimt * 0.6, 0, 1)
        sl = (slice(y0, y1), slice(x0, x1))
        self.mat[sl][vis] = m
        self.lev[sl][vis] = lev[vis]
        self.z[sl][vis] = z + h[vis] * 0.01
        self.emit[sl][vis] = max(em, emit)
        if outline and has_out:
            border = vis & (d <= 1.0 * k)
            e = self.edge[sl]
            e[vis] = 0
            e[border & (ndl < 0.35)] = 1
            e[border & (rimt > 0.25)] = 2
        if eid:
            self.ids[eid] = (x0, y0, x1, y1)

    # ------------------------------------------------------------------ supermuestreo
    def downsample(self):
        """V8.1 — pixelización temporalmente coherente. Reduce un lienzo supermuestreado (ss×ss) a la rejilla
        final por COBERTURA: material = el mayoritario del bloque; nivel de luz = media de las muestras de ese
        material; contorno si alguna muestra es contorno; emisión media. Así un borde o una textura que se
        desplaza una fracción de píxel cambia el nivel de forma gradual (umbral cruzado una sola vez) en vez de
        alternar valores (A→B→A)."""
        k = self.ss
        if k == 1:
            return self
        h, w = self.h // k, self.w // k
        out = Canvas(w, h, (0, 0), 1)
        M = self.mat[:h * k, :w * k].reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, k * k)
        L = self.lev[:h * k, :w * k].reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, k * k)
        cnt = (M[..., :, None] == M[..., None, :]).sum(-1)          # votos de cada muestra
        best = np.take_along_axis(M, cnt.argmax(-1)[..., None], -1)[..., 0]
        same = M == best[..., None]
        out.mat = best.astype(np.int16)
        out.lev = ((L * same).sum(-1) / np.maximum(1, same.sum(-1))).astype(np.float32)
        E = self.edge[:h * k, :w * k].reshape(h, k, w, k).transpose(0, 2, 1, 3).reshape(h, w, k * k)
        out.edge = np.where((E == 1).any(-1), 1, np.where((E == 2).sum(-1) * 2 >= k * k, 2, 0)).astype(np.int8)
        out.emit = self.emit[:h * k, :w * k].reshape(h, k, w, k).mean((1, 3)).astype(np.float32)
        out.z = self.z[:h * k, :w * k].reshape(h, k, w, k).max((1, 3))
        out.dither = self.dither; out.ids = {i: tuple(v / k for v in b) for i, b in self.ids.items()}
        ox, oy = getattr(self, "_doff", (0, 0))
        yy, xx = np.mgrid[0:h, 0:w]
        out.bayer = BAYER4[(yy + oy) % 4, (xx + ox) % 4]
        return out

    # ------------------------------------------------------------------ salida
    def resolve(self, fog=None):
        """Cuantiza a rampas de paleta con tramado; contornos selectivos. fog: (máscara, cantidad) opcional."""
        n = LEVELS[self.mat].astype(np.float32)
        # V8: el tramado ordenado está DESACTIVADO por defecto (dither = 0). Medido: con cámara en movimiento o zoom
        # continuo, el patrón Bayer produce parpadeo A→B→A en el 13–24 % de los píxeles; sin él, 0,9–1,9 %.
        q = np.floor(self.lev * n + (self.bayer - 0.5) * self.dither).astype(np.int16)
        q = np.clip(q, 0, (n - 1).astype(np.int16))
        q[self.edge == 1] = np.maximum(0, q[self.edge == 1] - 3).astype(np.int16) * 0
        q[self.edge == 2] = np.minimum((n - 1)[self.edge == 2], q[self.edge == 2] + 2).astype(np.int16)
        img = LUT[self.mat, q]
        return img

    def add_glow(self, img, strength=0.5):
        """Halo de emisión cuantizado (no difumina los bordes: se suma en pasos y en la rejilla de píxel)."""
        if self.emit.max() <= 0:
            return img
        e = (self.emit * (self.lev > 0.55)).astype(np.float32)
        g = cv2.GaussianBlur(e, (0, 0), 6) * strength
        g = np.floor(g * 6 + (0.5 + (self.bayer - 0.5) * self.dither)) / 6
        out = img.astype(np.int16) + (g[..., None] * np.array([120, 110, 70])).astype(np.int16)
        return np.clip(out, 0, 255).astype(np.uint8)
