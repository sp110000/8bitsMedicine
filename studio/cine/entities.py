"""Biblioteca de entidades biomédicas procedurales (V8).

Cada entidad: forma identificable, material, relieve, identificador persistente y estado biológico.
Coordenadas en unidades de mundo (µm esquemáticos, no a escala real salvo que el proyecto lo declare).
Nivel de detalle (LOD) según el tamaño en pantalla: núcleos/nucléolos/orgánulos sólo cuando se distinguen.
"""
from __future__ import annotations
import math
import numpy as np
from . import geom as G
from .materials import INDEX


def _box(cv, pts, pad=3):
    return cv.clip(*G.bbox(pts, pad))


# ====================================================================== entorno
def background(cv, view, t, seed=1, shafts=True, nebula=True):
    """Fondo azul marino con profundidad: nebulosa de matriz lejana (parallax), haces de luz volumétricos
    cuantizados y partículas en suspensión (las cercanas, grandes y desenfocadas «en píxel»)."""
    W, H = cv.w, cv.h
    X, Y = view.world_grid((0, 0, W, H), par=0.35)
    n = G.fbm(X, Y, 90, seed, 3)
    lev = 0.15 + 0.55 * np.clip((n - 0.35) * 2.2, 0, 1)
    cv.mat[:] = INDEX["fluid"]; cv.lev[:] = lev; cv.z[:] = -100
    if shafts:  # haces diagonales desde la luz clave (arriba-izquierda), lentos
        yy, xx = np.mgrid[0:H, 0:W]
        u = (xx * 0.62 + yy * 0.78) / 40.0 + t * 0.05
        band = (np.sin(u * 1.7) * 0.5 + 0.5) ** 6 * (np.sin(u * 0.43 + 1.3) * 0.5 + 0.5)
        fall = np.clip(1.2 - (xx * 0.4 + yy * 0.9) / (H * 0.9), 0, 1)
        cv.lev += band * fall * 0.45
    if nebula:
        rng = np.random.default_rng(seed)
        P = rng.random((70, 3))
        for i, (a, b, d) in enumerate(P):  # partículas de deriva (mundo lejano, envolventes)
            par = 0.3 + d * 0.5
            wx = (a * 1400 + t * (4 + 6 * d)) % 1400 - 700 + view.cx * par
            wy = (b * 2400 + math.sin(t * 0.5 + i) * 8) % 2400 - 1200 + view.cy * par
            x, y = view.s(wx, wy, par)
            r = 1 + int(d * 2)
            if 0 <= x < W - r and 0 <= y < H - r:
                cv.mat[int(y):int(y) + r, int(x):int(x) + r] = INDEX["fluid_light"]
                cv.lev[int(y):int(y) + r, int(x):int(x) + r] = 0.4 + d * 0.5


def tissue(cv, view, outline_world, material, z=0.0, seed=0, cells=True, cell_size=14.0, bevel=7, shadow=4,
           eid=None, wob=(3.0, 40.0), texture=0.18, par=1.0, level=None):
    """Región tisular cerrada (cuerpo embrionario, mesénquima, saco…): contorno orgánico + textura celular
    (ruido de Worley anclado al mundo: núcleos y prolongaciones del mesénquima)."""
    P = G.wobble(G.catmull(outline_world, 16, closed=True), wob[0], wob[1], seed) if wob else G.catmull(outline_world, 16, True)
    S = view.pts(P, par)
    box = _box(cv, S)
    if box is None:
        return None
    m = G.poly_mask(S, box)
    detail = None
    if cells:
        X, Y = view.world_grid(box, par)
        dist, cid, _, _ = G.cellular(X, Y, cell_size, seed)
        nuc = dist < cell_size * 0.22
        mem = G.fbm(X, Y, cell_size * 0.6, seed + 3, 2)
        detail = (mem - 0.5) * texture * 1.5 - nuc * 0.28 + ((cid % 7) / 7.0 - 0.5) * texture * 0.5
        if view.px(cell_size) < 5:  # LOD: a escala de órgano, sólo textura suave
            detail = (mem - 0.5) * texture
    cv.paint(m, box, material, z=z, bevel=bevel, detail=detail, shadow=shadow, eid=eid, level=level)
    return S


def epithelium(cv, view, center_world, thickness, material, z=0.0, cell_w=8.0, seed=0, nucleus="nucleus",
               apical=+1, eid=None, closed=False, shadow=3, cells_highlight=None, par=1.0, n_samples=18):
    """Epitelio (cilíndrico/cúbico) a lo largo de una curva: membranas laterales, núcleos basales,
    superficie apical más clara. cells_highlight: {índice_célula: material} (p. ej., CGP incrustadas)."""
    C = G.catmull(center_world, n_samples, closed=closed)
    S = view.pts(C, par)
    th = view.px(thickness) / 2
    box = _box(cv, S, pad=th + 3)
    if box is None:
        return
    s, d = G.band_coords(S if not closed else np.vstack([S, S[:1]]), box, th + 2)
    if s is None:
        return
    m = np.abs(d) <= th
    cw = max(1.0, view.px(cell_w))
    ci = np.floor(s / cw).astype(int); u = s / cw - ci
    jit = G._hash2(ci, np.zeros_like(ci), seed)
    across = (d * apical) / max(th, 1e-3)          # -1 basal … +1 apical
    dome = 1 - np.minimum(1, np.abs(u - 0.5) * 2) ** 2
    detail = 0.18 * across + (jit - 0.5) * 0.12
    if cw >= 4:
        memb = (u < 1.0 / cw) | (u > 1 - 1.0 / cw)
        detail = detail - memb * 0.35
        nu_c = -0.35 + (jit - 0.5) * 0.3
        nuc = ((u - 0.5) / 0.32) ** 2 + ((across - nu_c) / 0.36) ** 2 < 1
        if cw >= 7:
            cv.paint(m, box, material, z=z, bevel=max(2, th * 0.6), height=dome * 0.8, detail=detail, shadow=shadow, eid=eid)
            cv.paint(m & nuc, box, nucleus, z=z + 0.02, bevel=2, outline=cw >= 10, ao=0.15)
        else:
            cv.paint(m, box, material, z=z, bevel=max(2, th * 0.6), height=dome * 0.6, detail=detail - nuc * 0.25, shadow=shadow, eid=eid)
    else:
        cv.paint(m, box, material, z=z, bevel=max(1.5, th * 0.6), detail=detail, shadow=shadow, eid=eid)
    if cells_highlight:
        for k, mat in cells_highlight.items():
            mk = m & (ci == k)
            if mk.any():
                cv.paint(mk, box, mat, z=z + 0.03, bevel=3, height=dome, ao=0.2)


def tube(cv, view, center_world, r_lumen, wall, wall_mat, lumen_mat="coelom", z=0.0, seed=0, cell_w=7.0,
         eid=None, nucleus="nucleus", blood=None, t=0.0, flow=0.0):
    """Tubo (intestino, alantoides, vaso): pared epitelial a ambos lados de una luz. blood: nº de eritrocitos
    que fluyen por la luz (velocidad `flow` en unidades/s) — flujo laminar esquemático (más rápido en el centro)."""
    C = G.catmull(center_world, 18)
    S = view.pts(C)
    R = view.px(r_lumen + wall)
    box = _box(cv, S, pad=R + 3)
    if box is None:
        return
    s, d = G.band_coords(S, box, R + 2)
    if s is None:
        return
    rl = view.px(r_lumen)
    outer = np.abs(d) <= R
    cv.paint(outer, box, wall_mat, z=z, bevel=max(2, view.px(wall) * 0.5), shadow=4, eid=eid)
    lum = np.abs(d) <= rl
    cv.paint(lum, box, lumen_mat, z=z + 0.01, bevel=1, outline=False, ao=0.0, level=0.35, flat=True)
    cw = max(1.0, view.px(cell_w)); ci = np.floor(s / cw).astype(int); u = s / cw - ci
    if cw >= 4:
        memb = ((u < 1 / cw) | (u > 1 - 1 / cw)) & outer & ~lum
        cv.lev[box[1]:box[3], box[0]:box[2]][memb] *= 0.6
        mid = rl + (R - rl) * 0.55
        jit = G._hash2(ci, np.sign(d).astype(int), seed)
        nuc = (((u - 0.5) / 0.3) ** 2 + ((np.abs(d) - mid - (jit - 0.5) * (R - rl) * 0.3) / ((R - rl) * 0.28)) ** 2 < 1) & outer & ~lum
        cv.paint(nuc, box, nucleus, z=z + 0.02, bevel=1.5, outline=cw >= 9, ao=0.1)
    if blood:
        L = G.arclen(C)[-1]
        rng = np.random.default_rng(seed)
        for i in range(blood):
            lane = (rng.random() - 0.5) * 1.5 * r_lumen
            v = flow * (1 - (2 * lane / (1.5 * r_lumen)) ** 2 * 0.6)
            f = ((rng.random() * L + v * t) % L) / L
            p, tg = G.point_at(C, f)
            nrm = np.array([-tg[1], tg[0]])
            q = p + nrm * lane
            rbc(cv, view, q[0], q[1], 3.2, angle=math.atan2(tg[1], tg[0]) + math.sin(t * 3 + i) * 0.3, z=z + 0.03)


def rbc(cv, view, x, y, r, angle=0.0, z=0.0):
    """Eritrocito: disco bicóncavo (palidez central), de canto o de frente según el ángulo."""
    sx, sy = view.s(x, y); R = view.px(r)
    if R < 0.8:
        return
    box = cv.clip(sx - R - 2, sy - R - 2, sx + R + 2, sy + R + 2)
    if box is None:
        return
    X, Y = np.meshgrid(np.arange(box[0], box[2]) - sx, np.arange(box[1], box[3]) - sy)
    ca, sa = math.cos(angle), math.sin(angle)
    u, v = X * ca + Y * sa, -X * sa + Y * ca
    q = (u / R) ** 2 + (v / (R * 0.62)) ** 2
    m = q <= 1
    detail = -0.25 * (q < 0.25) if R >= 3 else None
    cv.paint(m, box, "blood", z=z, bevel=max(1, R * 0.4), detail=detail, shadow=1.5, ao=0.15)


# ====================================================================== células
class CellShape:
    """Forma celular deformable: radio angular r(θ) con lóbulos (seudópodos) orientados al movimiento,
    estados de división (surco de segmentación) y apoptosis (condensación, burbujas, fragmentos)."""

    def __init__(self, r=6.0, material="pgc", nucleus="pgc_nucleus", nuc_ratio=0.5, seed=0, nucleoli=2):
        self.r, self.mat, self.nuc, self.nuc_ratio, self.seed, self.nucleoli = r, material, nucleus, nuc_ratio, seed, nucleoli

    def radius(self, th, t, heading=0.0, motility=0.0, phase=0.0):
        rr = 1 + 0.06 * np.sin(3 * th + t * 1.3 + self.seed) + 0.04 * np.sin(5 * th - t * 0.9 + self.seed * 2)
        if motility > 0:  # seudópodo frontal que se extiende y retrae (ciclo protrusión/retracción)
            cyc = 0.5 + 0.5 * math.sin(t * 2.2 + phase)
            a = np.cos(th - heading)
            rr = rr + motility * (0.55 * cyc * np.clip(a, 0, 1) ** 6 - 0.12 * np.clip(-a, 0, 1) ** 2)
            side = heading + (0.9 if (int(t * 0.7 + phase) % 2) else -0.9)
            rr = rr + motility * 0.25 * (1 - cyc) * np.clip(np.cos(th - side), 0, 1) ** 10
        return rr * self.r

    def draw(self, cv, view, x, y, t, z=0.0, heading=0.0, motility=0.0, phase=0.0, divide=0.0, apoptosis=0.0,
             eid=None, receptors=0, bound=0.0, glow=0.0):
        sx, sy = view.s(x, y); R = view.px(self.r) * (1 + motility * 0.6 + divide * 0.5)
        if R < 1.0:
            return
        box = cv.clip(sx - R - 4, sy - R - 4, sx + R + 4, sy + R + 4)
        if box is None:
            return
        X, Y = np.meshgrid(np.arange(box[0], box[2]) + 0.5 - sx, np.arange(box[1], box[3]) + 0.5 - sy)
        X, Y = X / view.z, Y / view.z
        if apoptosis > 0.55:  # fragmentación en cuerpos apoptóticos
            f = (apoptosis - 0.55) / 0.45
            m = np.zeros(X.shape, bool)
            for k in range(5):
                a = self.seed + k * 1.3
                cx, cy = math.cos(a) * self.r * (0.3 + 0.9 * f), math.sin(a) * self.r * (0.3 + 0.9 * f)
                rb = self.r * (0.42 - 0.12 * k / 5) * (1 - 0.3 * f)
                m |= (X - cx) ** 2 + (Y - cy) ** 2 < rb * rb
            cv.paint(m, box, "apoptotic", z=z, bevel=2, shadow=1.5, eid=eid)
            dark = m & (((X) ** 2 + (Y) ** 2) < (self.r * 0.3) ** 2)
            cv.paint(dark, box, "nucleolus", z=z + 0.02, bevel=1)
            return
        th = np.arctan2(Y, X); rad = np.hypot(X, Y)
        if divide > 0:  # citocinesis: dos esferas que se separan con surco
            sep = self.r * 0.95 * divide
            ca, sa = math.cos(heading), math.sin(heading)
            u = X * ca + Y * sa; v = -X * sa + Y * ca
            r1 = self.r * (1 - 0.18 * divide)
            k = self.r * 0.6 * (1 - divide) + 0.3
            d1 = np.hypot(u - sep, v) - r1; d2 = np.hypot(u + sep, v) - r1
            h = np.clip(0.5 + 0.5 * (d2 - d1) / k, 0, 1)
            dd = d2 * (1 - h) + d1 * h - k * h * (1 - h)
            m = dd <= 0
            height = np.clip(-dd / r1, 0, 1) ** 0.5
        else:
            rr = self.radius(th, t, heading, motility, phase)
            if apoptosis > 0:  # condensación + burbujas de membrana
                rr = rr * (1 - 0.3 * apoptosis) + apoptosis * 0.9 * self.r * np.clip(np.sin(7 * th + t * 6 + self.seed), 0, 1) ** 4
            m = rad <= rr
            height = np.sqrt(np.clip(1 - (rad / np.maximum(rr, 1e-3)) ** 2, 0, 1))
        mat = "apoptotic" if apoptosis > 0.25 else self.mat
        cv.paint(m, box, mat, z=z, bevel=max(1.5, R * 0.35), height=height, shadow=max(1, R * 0.18), ao=0.3,
                 eid=eid, emit=glow)
        if R < 3.5:
            return
        # núcleo(s), nucléolos (LOD)
        nr = self.r * self.nuc_ratio * (1 - 0.45 * apoptosis)
        centers = [(0.0, 0.0)] if divide <= 0 else [(math.cos(heading) * s * self.r * 0.95 * divide,
                                                     math.sin(heading) * s * self.r * 0.95 * divide) for s in (1, -1)]
        off = -0.18 * motility
        for (ncx, ncy) in centers:
            ncx += math.cos(heading) * off * self.r; ncy += math.sin(heading) * off * self.r
            q = (X - ncx) ** 2 + (Y - ncy) ** 2
            nm = m & (q < nr * nr)
            hn = np.sqrt(np.clip(1 - q / (nr * nr), 0, 1))
            cv.paint(nm, box, self.nuc if apoptosis < 0.25 else "nucleolus", z=z + 0.02, bevel=max(1, R * 0.2),
                     height=hn, ao=0.2, outline=R > 7)
            if R > 9 and apoptosis < 0.2:
                for j in range(self.nucleoli):
                    a = self.seed * 2.1 + j * 2.4
                    jx, jy = ncx + math.cos(a) * nr * 0.38, ncy + math.sin(a) * nr * 0.38
                    rn = nr * (0.26 if j == 0 else 0.17)
                    cv.paint(m & ((X - jx) ** 2 + (Y - jy) ** 2 < rn * rn), box, "nucleolus", z=z + 0.03, bevel=1, outline=False, ao=0.05)
        if R > 12 and apoptosis < 0.2 and divide <= 0:  # orgánulos (mitocondrias) en el citoplasma
            for j in range(6):
                a = self.seed + j * 1.05 + t * 0.15
                rr0 = self.r * (0.68 + 0.12 * math.sin(j * 3.1))
                ox, oy = math.cos(a) * rr0, math.sin(a) * rr0
                ca, sa = math.cos(a + 1.2), math.sin(a + 1.2)
                u = (X - ox) * ca + (Y - oy) * sa; v = -(X - ox) * sa + (Y - oy) * ca
                mm = m & ((u / (self.r * 0.14)) ** 2 + (v / (self.r * 0.07)) ** 2 < 1)
                cv.paint(mm, box, "mesen_cell", z=z + 0.02, bevel=1, outline=False, ao=0.05)
        if receptors and R > 6:  # receptores de membrana (p. ej., KIT): se iluminan al unirse el ligando
            for j in range(receptors):
                a = j * 2 * math.pi / receptors + self.seed
                rr = float(self.radius(np.array([a]), t, heading, motility, phase)[0])
                rx, ry = math.cos(a) * rr, math.sin(a) * rr
                rm = ((X - rx) ** 2 + (Y - ry) ** 2) < (self.r * 0.11) ** 2
                lit = (j / receptors) < bound
                cv.paint(rm, box, "signal" if lit else "receptor", z=z + 0.04, bevel=1, ao=0.0, emit=0.6 if lit else 0.0)
