"""Campo histológico procedimental continuo (tinción H&E) para transiciones «del corte a la célula».

Original: no copia ninguna micrografía. El tejido es una función de coordenadas físicas (µm), así que se
puede evaluar en cualquier ventana y a cualquier resolución sin perder detalle al acercar la cámara:

    T = Tejido(seed)                                   # nidos de células grandes, tabiques fibrosos, linfocitos
    rgb = T.render(cx, cy, ancho_um, W, H)             # «microscopio»: ventana centrada en (cx, cy)
    T.objetivo                                          # (x, y, r_célula, (nx, ny, r_núcleo)) en µm, centrado en 0,0

Color por absorción (Lambert-Beer) con vectores de tinción H y E: blanco del portaobjetos atenuado por la
densidad óptica de hematoxilina (núcleos, cromatina) y eosina (citoplasma, colágeno).
"""
from __future__ import annotations
import numpy as np
from scipy.spatial import cKDTree
from scipy.ndimage import gaussian_filter

OD_H = np.array([0.65, 0.70, 0.29], np.float32)      # hematoxilina
OD_E = np.array([0.10, 0.92, 0.42], np.float32)      # eosina


def _hash(ix, iy, s):
    h = (ix.astype(np.int64) * 374761393 + iy.astype(np.int64) * 668265263 + s * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float32) / 65535.0


def noise(x, y, s=0):
    ix, iy = np.floor(x), np.floor(y); fx, fy = x - ix, y - iy
    ux, uy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a, b = _hash(ix, iy, s), _hash(ix + 1, iy, s); c, d = _hash(ix, iy + 1, s), _hash(ix + 1, iy + 1, s)
    return (a + (b - a) * ux) * (1 - uy) + (c + (d - c) * ux) * uy


def fbm(x, y, s=0, oct=4):
    v, a, f, t = 0.0, 0.5, 1.0, 0.0
    for o in range(oct):
        v = v + a * noise(x * f, y * f, s + o); t += a; a *= 0.5; f *= 2.03
    return v / t


class Tejido:
    def __init__(self, seed=11, ext=(1400, 2400), celula=19.0):
        rng = np.random.default_rng(seed); ex, ey = ext; self.seed = seed
        # nidos (túbulos/lóbulos) — semillas gruesas; la (0,0) contiene la célula objetivo
        n = int(ex * ey / 170 ** 2); self.nid = np.c_[rng.uniform(-ex / 2, ex / 2, n), rng.uniform(-ey / 2, ey / 2, n)]
        self.nid[0] = (8.0, -4.0); self.tn = cKDTree(self.nid)
        self.vacio = rng.uniform(size=n) < 0.10; self.vacio[0] = False           # algunos espacios laxos (luz)
        # células: rejilla hexagonal con jitter → teselación de Voronoi apretada
        g = celula; xs = np.arange(-ex / 2, ex / 2, g); ys = np.arange(-ey / 2, ey / 2, g * 0.866)
        P = np.array([(x + (0.5 * g if j % 2 else 0), y) for j, y in enumerate(ys) for x in xs], np.float32)
        P += rng.normal(0, g * 0.18, P.shape).astype(np.float32)
        k = int(np.argmin((P ** 2).sum(1)))                                      # célula objetivo: la más próxima al origen
        self.cel = P; self.tc = cKDTree(P); m = len(P)
        ang = rng.uniform(0, 2 * np.pi, m); off = rng.uniform(0, 0.09, m) * g
        self.nuc = P + np.c_[np.cos(ang), np.sin(ang)] * off[:, None]; self.nuc[k] = P[k] + (0.03 * g, -0.02 * g)
        self.rn = (rng.uniform(0.26, 0.32, m) * g).astype(np.float32); self.rn[k] = 0.33 * g
        self.nl = self.nuc + rng.normal(0, 0.10 * g, (m, 2)); self.nl[k] = self.nuc[k] + (0.06 * g, -0.08 * g)
        self.dens = rng.uniform(0.75, 1.15, m).astype(np.float32)                 # variación de tinción por célula
        # células del estroma: linfocitos (redondos) y fibroblastos (alargados)
        q = int(ex * ey / 22 ** 2); self.est = np.c_[rng.uniform(-ex / 2, ex / 2, q), rng.uniform(-ey / 2, ey / 2, q)].astype(np.float32)
        self.te = cKDTree(self.est); self.tipo = rng.uniform(size=q) < 0.55; self.eang = rng.uniform(0, np.pi, q)
        self.tnu = cKDTree(self.nuc); self.g = g; self.objetivo = (float(P[k, 0]), float(P[k, 1]), 0.5 * g, (*self.nuc[k], float(self.rn[k])))

    def render(self, cx, cy, ancho, W, H):
        h = ancho * H / W; px = ancho / W
        x = (cx - ancho / 2 + (np.arange(W, dtype=np.float32) + 0.5) * px)[None, :].repeat(H, 0)
        y = (cy - h / 2 + (np.arange(H, dtype=np.float32) + 0.5) * px)[:, None].repeat(W, 1)
        Q = np.c_[x.ravel(), y.ravel()]; s = self.seed; aa = max(px, 0.25)       # anchura de borde ~ 1 píxel
        # nidos y tabiques (distancia a la frontera de Voronoi grueso, deformada por ruido)
        wx = x + 25 * (fbm(x / 90, y / 90, s + 1, 3) - 0.5); wy = y + 25 * (fbm(x / 90, y / 90, s + 2, 3) - 0.5)
        dn, inn = self.tn.query(np.c_[wx.ravel(), wy.ravel()], k=2)
        borde = ((dn[:, 1] - dn[:, 0]) / 2).reshape(H, W); vac = self.vacio[inn[:, 0]].reshape(H, W)
        ancho_t = 7 + 9 * fbm(x / 60, y / 60, s + 3, 3)
        estroma = np.clip((ancho_t - borde) / (2 * aa + 1.5), 0, 1)               # 1 en el tabique
        # células germinales (teselación fina)
        dc, ic = self.tc.query(Q, k=2); d1, d2 = dc[:, 0].reshape(H, W), dc[:, 1].reshape(H, W)
        memb = np.clip(1 - ((d2 - d1) / 2) / (0.45 + aa), 0, 1)                    # membrana entre vecinas
        dk, ik = self.tnu.query(Q, k=1); i1 = ik.reshape(H, W); nv = self.nuc[i1]; rx, ry = x - nv[..., 0], y - nv[..., 1]; rr = np.sqrt(rx * rx + ry * ry)
        th = np.arctan2(ry, rx); rn = self.rn[i1] * (1 + 0.05 * np.sin(3 * th + i1) + 0.04 * np.sin(5 * th + 2 * i1))
        nucleo = np.clip((rn - rr) / (aa + 0.15), 0, 1); env = np.clip(1 - np.abs(rr - rn) / (0.35 + aa), 0, 1)
        cro = fbm(x / 0.9, y / 0.9, s + 4, 3); cro2 = fbm(x / 2.6, y / 2.6, s + 5, 2)
        nlv = self.nl[i1]; dnl = np.hypot(x - nlv[..., 0], y - nlv[..., 1])
        nucleolo = np.clip((0.085 * self.g - dnl) / (aa + 0.2), 0, 1) * nucleo
        hebra = fbm(x / 0.7, y / 0.7, s + 6, 3); vacu = fbm(x / 2.2, y / 2.2, s + 7, 2)
        cito = 0.07 + 0.38 * np.clip((hebra - 0.55) * 4, 0, 1) * (1 - np.clip((vacu - 0.55) * 6, 0, 1))
        dd = self.dens[i1]
        Hc = (nucleo * (0.95 + 1.1 * np.clip((cro - 0.45) * 2.4, 0, 1) + 0.3 * cro2) + 0.9 * env + 0.9 * nucleolo) * dd + 0.08 * memb
        Ec = (cito * (1 - nucleo) + 0.55 * memb + 0.15 * nucleo + 0.7 * nucleolo) * dd
        # estroma: colágeno ondulado + células alargadas/linfocitos
        fib = 0.5 + 0.5 * np.sin(borde * 1.3 + 3 * fbm(x / 20, y / 20, s + 8, 3))
        Es = 0.85 + 0.35 * fib * fbm(x / 2, y / 2, s + 9, 3)
        de, ie = self.te.query(Q, k=1); de = de.reshape(H, W); ie = ie.reshape(H, W); ev = self.est[ie]
        a = self.eang[ie]; ux, uy = x - ev[..., 0], y - ev[..., 1]; u = ux * np.cos(a) + uy * np.sin(a); v = -ux * np.sin(a) + uy * np.cos(a)
        lin = self.tipo[ie]; rad = np.where(lin, np.hypot(u, v) / 3.6, np.hypot(u / 6.5, v / 1.5))
        ncel = np.clip((1 - rad) / (aa / 3 + 0.1), 0, 1); Hs = ncel * np.where(lin, 1.9, 1.3)
        # composición: nidos vs tabique vs espacio laxo
        cel = (1 - estroma) * (~vac); lax = (1 - estroma) * vac
        Hd = cel * Hc + estroma * (Hs + 0.05) + lax * Hs * (fbm(x / 30, y / 30, s + 12, 2) > 0.62) * 0.8
        Ed = cel * Ec + estroma * Es + lax * (0.08 + 0.25 * np.clip((fbm(x / 2, y / 2, s + 10, 3) - 0.55) * 4, 0, 1))
        od = Hd[..., None] * OD_H * 1.05 + Ed[..., None] * OD_E * 0.62
        rgb = 252 * np.exp(-od * 1.15); rgb *= (0.97 + 0.03 * fbm(x / 40, y / 40, s + 11, 2))[..., None]
        return np.clip(rgb, 0, 255).astype(np.uint8)


# ───────────────────────── cortes H&E por regiones (embrión, gónadas) ─────────────────────────
# tipo: (separación media de núcleos en µm, radio nuclear µm, alargamiento, H nuclear, E fondo, E citoplasma, nucléolo)
TIPOS = {
    "epitelio_col": (4.2, 2.0, 1.8, 1.25, 0.10, 0.30, 0.0),   # epiblasto / neuroepitelio (seudoestratificado)
    "epitelio_cub": (4.0, 1.9, 1.0, 1.20, 0.12, 0.40, 0.0),   # hipoblasto / endodermo / mesotelio
    "mesenquima": (15.0, 1.9, 1.7, 0.95, 0.22, 0.10, 0.0),    # mesénquima laxo
    "mesodermo": (6.5, 2.1, 1.5, 1.05, 0.22, 0.16, 0.0),      # mesodermo intraembrionario / somitas
    "notocorda": (9.0, 2.6, 1.0, 0.85, 0.05, 0.15, 0.0),
    "sangre": (5.0, 0.0, 1.0, 0.00, 0.10, 0.95, 0.0),         # eritrocitos (sin núcleo aparente)
    "germinal": (14.0, 4.6, 1.0, 0.85, 0.08, 0.10, 0.9),      # CGP / gonocitos: grandes, citoplasma claro
    "cordon": (4.6, 2.2, 1.3, 1.15, 0.15, 0.45, 0.0),         # cordones sexuales (células de Sertoli)
    "estroma_gonada": (13.0, 1.9, 2.0, 0.95, 0.30, 0.15, 0.0),
    "meiosis": (13.0, 4.4, 1.0, 1.10, 0.08, 0.12, 0.0),       # ovocitos en profase I (cromatina en filamentos)
    "cavidad": (0, 0, 1, 0, 0.02, 0, 0),
}


def pintar(regiones, W, H, um_px, seed=3, fondo=0.015):
    """regiones: lista ordenada de (máscara bool H×W, tipo). Devuelve RGB uint8 con aspecto H&E (Lambert-Beer)."""
    rng = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32); x, y = xx * um_px, yy * um_px
    Hd = np.zeros((H, W), np.float32); Ed = np.full((H, W), fondo, np.float32)
    for mask, tipo in regiones:
        sep, rn, el, hn, ef, ec, nl = TIPOS[tipo]
        m = mask.astype(np.float32)
        if tipo == "cavidad":
            Ed = Ed * (1 - m) + m * (fondo + 0.05 * np.clip((fbm(x / 6, y / 6, seed + 1, 3) - 0.6) * 4, 0, 1)); Hd *= 1 - m; continue
        ys, xs = np.nonzero(mask)
        if len(xs) == 0: continue
        area = len(xs) * um_px ** 2; n = int(area / (sep * sep * 0.9)) + 1
        k = rng.integers(0, len(xs), n); pts = np.c_[xs[k] + rng.uniform(-0.5, 0.5, n), ys[k] + rng.uniform(-0.5, 0.5, n)] * um_px
        tex = fbm(x / 1.2, y / 1.2, seed + 2, 3)
        if tipo == "sangre":
            t = cKDTree(pts); d, _ = t.query(np.c_[x[mask], y[mask]]); e = np.zeros_like(Ed); e[mask] = np.clip(1 - d / 3.6, 0, 1) * 0.9
            Ed = Ed * (1 - m) + m * (ef + e); Hd *= 1 - m; continue
        t = cKDTree(pts); d, i = t.query(np.c_[x[mask], y[mask]], k=2); i1 = i[:, 0]
        q = np.c_[x[mask], y[mask]] - pts[i1]; ang = np.full(len(i1), np.pi / 2) if tipo == "epitelio_col" else (i1 * 2.39996) % np.pi
        u = q[:, 0] * np.cos(ang) + q[:, 1] * np.sin(ang); v = -q[:, 0] * np.sin(ang) + q[:, 1] * np.cos(ang)
        rr = np.sqrt((u / el) ** 2 + v ** 2) / rn * (0.85 + 0.3 * ((i1 * 0.618) % 1))
        nuc = np.clip((1 - rr) / 0.12, 0, 1)
        if tipo == "meiosis":                                                  # filamentos de cromatina (paquiteno)
            fil = np.abs(np.sin(u * 2.2 + 3 * np.sin(v * 0.9 + i1))) < 0.25
            hh = nuc * (0.25 + 1.2 * fil)
        else:
            hh = nuc * (hn * (0.7 + 0.6 * tex[mask]))
        if nl > 0: hh += nl * np.clip((1 - np.sqrt(u ** 2 + v ** 2) / (rn * 0.22)) / 0.2, 0, 1)
        memb = np.clip(1 - (d[:, 1] - d[:, 0]) / 0.9, 0, 1) if tipo in ("germinal", "meiosis", "cordon", "epitelio_cub") else 0
        hfull = np.zeros_like(Hd); efull = np.zeros_like(Ed)
        hfull[mask] = hh; efull[mask] = ef + ec * (1 - nuc) * (0.6 + 0.8 * tex[mask]) + 0.35 * memb
        if tipo == "mesenquima": efull[mask] += 0.10 * np.clip((fbm(x[mask] / 2.5, y[mask] / 2.5, seed + 4, 3) - 0.5) * 3, 0, 1)
        Hd = Hd * (1 - m) + hfull; Ed = Ed * (1 - m) + efull
    od = Hd[..., None] * OD_H * 1.05 + Ed[..., None] * OD_E * 0.62
    rgb = 252 * np.exp(-od * 1.15); rgb *= (0.97 + 0.03 * fbm(x / 40, y / 40, seed + 11, 2))[..., None]
    return np.clip(gaussian_filter(rgb, (0.6, 0.6, 0)), 0, 255).astype(np.uint8)
