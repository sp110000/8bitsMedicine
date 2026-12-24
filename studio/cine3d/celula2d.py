"""Célula germinal primordial en 2D (esquema didáctico) y sus acciones moleculares.

Todo se dibuja en coordenadas de «mundo» (lienzo 1080×1920 a zoom 1) a través de una cámara (centro, zoom)
sobre un lienzo supermuestreado. Estructuras: membrana plasmática (bicapa) con pseudópodo, núcleo con envoltura
y poros, cromatina, nucléolo, mitocondrias con crestas, retículo endoplásmico rugoso, aparato de Golgi, ribosomas.
Moléculas: OCT4 (dos lóbulos, dominio POU), NANOG (homeodominio), SOX17 (caja HMG, forma en L),
TFAP2C (dímero), ARN polimerasa II y ARNm, KIT (5 dominios Ig + TM + cinasa partida), KITLG (dímero),
fosfatos (P), TNAP (dímero anclado por GPI), sustrato fosforilado y Pi.
Las formas son esquemáticas (didácticas), no estructuras atómicas.
"""
from __future__ import annotations
import numpy as np
from PIL import Image, ImageDraw

SS = 2                                        # supermuestreo
BG = (10, 14, 28)
COL = dict(cito=(24, 38, 60), memb=(120, 190, 220), memb2=(80, 140, 175), nuc=(34, 32, 68), env=(150, 140, 220),
           poro=(205, 195, 255), cro=(66, 60, 118), nucleolo=(118, 88, 170), mito=(150, 70, 62), cresta=(232, 140, 110),
           rer=(90, 140, 190), ribo=(185, 212, 240), golgi=(205, 172, 92), adn1=(120, 170, 230), adn2=(150, 210, 200),
           OCT4=(84, 140, 255), NANOG=(70, 214, 232), SOX17=(92, 212, 122), TFAP2C=(196, 222, 84), pol=(168, 170, 192),
           arnm=(242, 160, 80), KIT=(232, 108, 140), KITLG=(255, 208, 92), P=(255, 236, 120), TNAP=(182, 122, 232),
           sus=(150, 160, 182))
ease = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)

C = np.array([540.0, 960.0]); RX, RY = 410.0, 462.0          # célula
N = np.array([575.0, 915.0]); RN = 185.0                      # núcleo
NL = N + (58, -78); RNL = 40.0                                # nucléolo
PSEUDO = -2.35                                                # ángulo del pseudópodo (arriba-izquierda)
PORO_IMP, PORO_EXP = 2.75, 2.15                               # ángulos de poros usados (importación / exportación)
ADN_Y = N[1] + 70; ADN_X0, ADN_X1 = N[0] - 150, N[0] + 150
SITIOS = {"OCT4": N[0] - 105, "SOX17": N[0] - 45, "NANOG": N[0] + 20, "TFAP2C": N[0] + 82}
ANG_KIT, ANG_TNAP = -0.05, 1.62                               # posición en la membrana


def r_cel(th, t):
    """Radio polar de la membrana (elipse + pseudópodo que se extiende lentamente)."""
    base = RX * RY / np.sqrt((RY * np.cos(th)) ** 2 + (RX * np.sin(th)) ** 2)
    d = np.angle(np.exp(1j * (th - PSEUDO)))
    ps = (0.16 + 0.05 * np.sin(0.5 * t)) * np.exp(-d * d / 0.05)
    return base * (1 + ps + 0.012 * np.sin(5 * th + 0.7 * t))


def membrana(th, t, dr=0.0):
    r = r_cel(th, t) + dr; return C + r * np.array([np.cos(th), np.sin(th)])


def normal(th):
    return np.array([np.cos(th), np.sin(th)])


class Cam:
    def __init__(self, W=1080, H=1920):
        self.W, self.H = W, H

    def set(self, centro, zoom):
        self.c, self.z = np.asarray(centro, float), float(zoom)

    def p(self, q):                                                   # mundo → lienzo supermuestreado
        q = np.asarray(q, float); return ((q - self.c) * self.z + (self.W / 2, self.H / 2)) * SS

    def s(self, q):                                                   # mundo → pantalla (1080×1920)
        return self.p(q) / SS

    def k(self, r):
        return r * self.z * SS


def _poly(cam, pts):
    return [tuple(cam.p(q)) for q in pts]


def _circ(d, cam, q, r, fill=None, outline=None, w=1.0):
    x, y = cam.p(q); rr = cam.k(r)
    d.ellipse((x - rr, y - rr, x + rr, y + rr), fill=fill, outline=outline, width=max(1, int(cam.k(w))) if outline else 0)


def _rot_ell(d, cam, q, a, b, ang, fill, outline=None, w=1.0, n=28):
    t = np.linspace(0, 2 * np.pi, n, endpoint=False); ca, sa = np.cos(ang), np.sin(ang)
    pts = [(q[0] + a * np.cos(u) * ca - b * np.sin(u) * sa, q[1] + a * np.cos(u) * sa + b * np.sin(u) * ca) for u in t]
    d.polygon(_poly(cam, pts), fill=fill, outline=outline, width=max(1, int(cam.k(w))) if outline else 0)


def _line(d, cam, pts, col, w):
    d.line(_poly(cam, pts), fill=col, width=max(1, int(cam.k(w))), joint="curve")


# ─────────────────────────────── estructuras celulares ───────────────────────────────
_rng = np.random.default_rng(5)
CRO = [(N + q * RN * 0.88 * np.array([np.cos(a), np.sin(a)]), s) for q, a, s in
       zip(np.sqrt(_rng.uniform(size=140)), _rng.uniform(0, 2 * np.pi, 140), _rng.uniform(3, 9, 140))]
MITO = [((300, 1180), 0.5), ((395, 1290), -0.3), ((760, 1220), 0.9), ((805, 640), -0.7), ((330, 760), 1.3), ((680, 1330), 0.1)]
RIBO = [C + q * np.array([np.cos(a) * RX, np.sin(a) * RY]) * 0.92 for q, a in
        zip(np.sqrt(_rng.uniform(0.55, 1.0, 120)), _rng.uniform(0, 2 * np.pi, 120))]


def celula(d, cam, t):
    th = np.linspace(-np.pi, np.pi, 240, endpoint=False)
    d.polygon(_poly(cam, [membrana(a, t) for a in th]), fill=COL["cito"])
    for q in RIBO:
        if np.linalg.norm(q - N) > RN + 30: _circ(d, cam, q, 2.6, fill=COL["ribo"] + ())
    for k in range(4):                                                  # RER: cisternas concéntricas con ribosomas
        r = RN + 38 + 20 * k; a0, a1 = 2.35 - 0.04 * k, 3.35 + 0.05 * k; u = np.linspace(a0, a1, 40)
        pts = [N + (r + 4 * np.sin(9 * v + k)) * normal(v) for v in u]; _line(d, cam, pts, COL["rer"], 4.5)
        for v in u[::2]: _circ(d, cam, N + (r + 4 * np.sin(9 * v + k) + 5.5) * normal(v), 2.6, fill=COL["ribo"])
    for k in range(5):                                                  # Golgi: cisternas aplanadas curvas
        r = RN + 55 + 15 * k; u = np.linspace(-1.05 + 0.03 * k, -0.45 - 0.03 * k, 24)
        _line(d, cam, [N + r * normal(v) for v in u], COL["golgi"], 6.5)
    for j in range(4): _circ(d, cam, N + (RN + 140 + 12 * (j % 2)) * normal(-0.95 + 0.17 * j), 6, fill=COL["golgi"])
    for (x, y), a in MITO:                                              # mitocondrias con crestas
        q = np.array([x, y], float); _rot_ell(d, cam, q, 46, 20, a, COL["mito"], COL["cresta"], 2.5)
        ca, sa = np.cos(a), np.sin(a)
        for i in range(-3, 4):
            o = q + i * 11 * np.array([ca, sa]); n = np.array([-sa, ca])
            _line(d, cam, [o - 13 * n, o + 9 * n], COL["cresta"], 2.2)
    for dr, col, w in ((0, COL["memb"], 5.5), (-11, COL["memb2"], 3.5)):  # bicapa
        _line(d, cam, [membrana(a, t, dr) for a in np.r_[th, th[:1]]], col, w)


def nucleo(d, cam, t, brillo_adn=None):
    _circ(d, cam, N, RN, fill=COL["nuc"])
    for q, s in CRO:
        if abs(q[1] - ADN_Y) > 26: _circ(d, cam, q, s, fill=COL["cro"])
    _circ(d, cam, NL, RNL, fill=COL["nucleolo"])
    for k in range(10): _circ(d, cam, NL + 22 * normal(0.63 * k), 7, fill=(150, 118, 200))
    u = np.linspace(0, 2 * np.pi, 160)
    for dr in (0, 9): _line(d, cam, [N + (RN + dr) * normal(v) for v in u], COL["env"], 3.0)
    for a in np.linspace(0, 2 * np.pi, 14, endpoint=False):           # complejos del poro nuclear
        q = N + (RN + 4.5) * normal(a); _circ(d, cam, q, 7.5, fill=COL["nuc"]); _circ(d, cam, q, 7.5, outline=COL["poro"], w=2.2)
    adn(d, cam, t, brillo_adn or {})


def adn(d, cam, t, brillo):
    xs = np.linspace(ADN_X0, ADN_X1, 90); ph = 0.6 * t
    y1 = ADN_Y + 13 * np.sin(xs / 14 + ph); y2 = ADN_Y - 13 * np.sin(xs / 14 + ph)
    for i in range(0, 90, 3): _line(d, cam, [(xs[i], y1[i]), (xs[i], y2[i])], (150, 160, 190), 1.6)
    for nombre, x in SITIOS.items():
        b = brillo.get(nombre, 0.0)
        if b > 0: _circ(d, cam, (x, ADN_Y), 18 * (0.6 + 0.4 * b), fill=tuple(int(c * (0.35 + 0.3 * b)) for c in COL[nombre]))
    _line(d, cam, list(zip(xs, y1)), COL["adn1"], 4.5); _line(d, cam, list(zip(xs, y2)), COL["adn2"], 4.5)


# ─────────────────────────────── moléculas ───────────────────────────────
def factor(d, cam, nombre, q, a=0.0):
    c = COL[nombre]; o = (235, 240, 250)
    if nombre == "OCT4":                                                # POU: dos subdominios unidos por un conector
        _line(d, cam, [q + (-10, 0), q + (10, 0)], c, 4); _rot_ell(d, cam, q + (-13, -3), 13, 10, a, c, o, 1.2); _rot_ell(d, cam, q + (13, -3), 12, 10, -a, c, o, 1.2)
    elif nombre == "NANOG":                                             # homeodominio
        _rot_ell(d, cam, q, 15, 12, a, c, o, 1.2)
    elif nombre == "SOX17":                                             # caja HMG en L
        _rot_ell(d, cam, q + (-6, -2), 17, 8, 0.25 + a, c, o, 1.2); _rot_ell(d, cam, q + (9, -12), 8, 13, a, c, o, 1.2)
    elif nombre == "TFAP2C":                                            # dímero
        _rot_ell(d, cam, q + (-9, -4), 10, 13, 0.3 + a, c, o, 1.2); _rot_ell(d, cam, q + (9, -4), 10, 13, -0.3 - a, c, o, 1.2)


def fosfato(d, cam, q, r=8.0):
    _circ(d, cam, q, r, fill=COL["P"], outline=(120, 90, 30), w=1.0)
    x, y = cam.p(q); h = cam.k(r) * 0.55; lw = max(1, int(cam.k(1.6)))                  # «P» trazada (símbolo químico)
    d.line([(x - h * 0.45, y + h), (x - h * 0.45, y - h)], fill=(90, 60, 10), width=lw)
    d.arc((x - h * 0.95, y - h, x + h * 0.65, y + h * 0.1), -90, 90, fill=(90, 60, 10), width=lw)


def kit(d, cam, t, sep, fosfo, ligando):
    """Par de receptores KIT en la membrana (ángulo ANG_KIT). sep: 1 separados → 0 dímero. ligando: posición del dímero KITLG."""
    n = normal(ANG_KIT); tg = np.array([-n[1], n[0]]); m = membrana(ANG_KIT, t, -5)
    for s in (-1, 1):
        o = m + s * tg * (12 + 26 * sep)
        _line(d, cam, [o - n * 26, o + n * 18], COL["KIT"], 6)                            # hélice transmembrana
        for k in range(5): _rot_ell(d, cam, o + n * (30 + 17 * k) + s * tg * 4 * np.sin(k), 9, 7.5, ANG_KIT, COL["KIT"], (250, 220, 230), 1)
        for k, rr in enumerate((15, 13)): _circ(d, cam, o - n * (46 + 26 * k), rr, fill=COL["KIT"], outline=(250, 220, 230), w=1)
        if fosfo > 0:
            for k in range(2): fosfato(d, cam, o - n * (44 + 30 * k) + s * tg * (22 + 4 * k), 7.5 * ease(fosfo))
    if ligando is not None:
        for s in (-1, 1): _circ(d, cam, ligando + s * tg * 11, 12, fill=COL["KITLG"], outline=(120, 90, 30), w=1)


def tnap(d, cam, t, sustrato, fase):
    """Dímero de fosfatasa alcalina anclado por GPI a la hoja externa; sustrato fosforilado que llega, se hidroliza y libera Pi."""
    n = normal(ANG_TNAP); tg = np.array([-n[1], n[0]]); m = membrana(ANG_TNAP, t, 0)
    _line(d, cam, [m - n * 3, m + n * 18], (190, 200, 150), 3)                           # ancla GPI (glicolípido)
    for s in (-1, 1): _rot_ell(d, cam, m + n * 36 + s * tg * 13, 15, 19, ANG_TNAP, COL["TNAP"], (240, 225, 255), 1.2)
    return m + n * 58, n, tg                                                             # centro activo, normal, tangente


def sustrato_fosf(d, cam, q, conP=True, ang=0.0):
    u = np.linspace(0, 2 * np.pi, 7)[:-1] + ang; pts = [q + 11 * normal(v) for v in u]
    d.polygon(_poly(cam, pts), fill=COL["sus"], outline=(230, 235, 245))
    if conP: fosfato(d, cam, q + 18 * normal(ang + 0.5), 7)


def receptor_bezier(p0, p1, p2, u):
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * p1 + u * u * p2


def lienzo(cam):
    return Image.new("RGB", (cam.W * SS, cam.H * SS), BG)


def a_pantalla(img, cam):
    return np.asarray(img.resize((cam.W, cam.H), Image.LANCZOS))
