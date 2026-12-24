"""EP07 «De pasajera a viajera» — escenas E1–E6 (1080×1920, 24 fps), estilo de EP00–EP05: cada oración del guion
canónico tiene su imagen, sincronizada con la voz A (tv), pensada para estudiantes de medicina.

  E1  esquema sagital del plegamiento: las CGP viajan fijas a la pared (pasajeras) del saco vitelino al intestino posterior
  E2  corte transversal (H-E recreado): intestino → membrana basal → mesenterio dorsal; esquema de la transición
      epitelio-mesénquima (uniones, polaridad, lámina basal); rótulo HIPÓTESIS y «¿otro mecanismo?»
  E3  migración ameboide sobre la matriz: prolongaciones, adhesión, integrinas (membrana, actina, fibra);
      ratón sin integrina beta 1 (esquema cualitativo); laminina y tenascina como sustratos propuestos
  E4  placa de cultivo → células humanas semejantes a germinales con trayectorias sobre matriz de membrana basal
  E5  ¿activa o pasiva? → combinación en el tiempo: pasiva (plegamiento) y activa (mesenterio)
  E6  moverse no basta: la célula ante varias rutas necesita orientarse (anuncia EP08)
Uso: python3 scripts/ep07_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep02_escenas as b
import ep03_escenas as e3
from ep02_escenas import W, H, ORO, CIAN, TINTA, Vista, Lapiz, texto, tramo, Camara, rotulos, panel, cache, an, vista_img
from studio.cine3d.celula2d import ease

NN = "07"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
_dur0 = b.dur
def dur(sid, cola=0.9): return _dur0(sid, cola)
b.dur = dur; tv = b.tv
FONDO = (8, 10, 20); ROSA = (214, 150, 170); LAM = (120, 200, 230); TEN = (190, 140, 240); MATRIZ = (150, 120, 100)
ACT = (240, 120, 90); INTEG = (110, 230, 190); ROJO = (240, 110, 110); VERDE = (120, 220, 140)


def fondo(): return Image.new("RGB", (W, H), FONDO)
def mezcla(a, b_, k): return a if k <= 0 else (b_ if k >= 1 else Image.blend(a, b_, float(k)))


def titulo(T, s, a, y=380):
    texto(T, (60, y), s, 46, TINTA, a, "lm")


def etiqueta(T, xy, s, col, a, px=34):
    """Etiqueta en caja (p. ej. HIPÓTESIS)."""
    if a <= 0.02: return
    f = an.font(px); x, y = xy; w = f.getlength(s)
    T.rounded_rectangle((x - 14, y - px * 0.8, x + w + 14, y + px * 0.8), 10, outline=tuple(col) + (int(230 * a),), width=3)
    texto(T, (x, y), s, px, col, a, "lm")


def celula(L, q, r, col, a, fase=0.0, prolong=None, nucleo=True, borde=(255, 240, 220)):
    """Célula de contorno orgánico; `prolong`: lista (ángulo, longitud relativa) de prolongaciones (pseudópodos)."""
    if a <= 0.02: return
    th = np.linspace(0, 2 * np.pi, 120, endpoint=False)
    rr = r * (1 + 0.06 * np.sin(3 * th + fase) + 0.04 * np.sin(5 * th - 1.3 * fase))
    for ang, lon in (prolong or []):
        d = np.angle(np.exp(1j * (th - ang))); rr = rr + r * lon * np.exp(-(d / 0.32) ** 2)
    pts = [(q[0] + x * np.cos(t_), q[1] + x * np.sin(t_)) for t_, x in zip(th, rr)]
    L.poly(pts, col, 0.92 * a); L.linea(pts + [pts[0]], borde, 2, 0.8 * a)
    if nucleo: L.circ((q[0] - r * 0.15, q[1] - r * 0.1), r * 0.42, (110, 70, 130), 0.85 * a)


def pie(T, s): texto(T, (60, 1860), s, 26, TINTA, 0.75, "lm")


# ── E1 · pasajeras del plegamiento ────────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); tp = tv(sid, "Durante el plegamiento"); tq = tv(sid, "como pasajeras")
    f = 0.08 + 0.9 * tramo(t, tp - 0.4, Te - 1.2); s, P, Nd = b._plegado(f); img = fondo(); L = Lapiz()
    off = lambda k: P + Nd * k; a_neck = 0.85 * (1 - f) + 0.10 * f
    L.poly(list(map(tuple, off(46))) + list(map(tuple, off(-6)[::-1])), (196, 150, 170), 0.95)
    L.linea(list(map(tuple, off(30))), (150, 110, 190), 10, 0.8)
    L.linea(list(map(tuple, off(-6))), (236, 200, 96), 6, 1.0)
    for lado in (s < -a_neck, s > a_neck):
        if lado.sum() > 2:
            L.linea(list(map(tuple, off(-44)[lado])), (236, 200, 96), 6, 1.0); L.linea(list(map(tuple, off(-60)[lado])), (196, 150, 170), 14, 0.95)
    iA, iB = np.searchsorted(s, -a_neck), np.searchsorted(s, a_neck) - 1; A, B = off(-6)[iA], off(-6)[iB]
    mid = (A + B) / 2; nrm = -(Nd[iA] + Nd[iB]) / 2; nrm /= np.linalg.norm(nrm) + 1e-9
    R = 210 - 90 * f; Cs = mid + nrm * (R * 0.85 + 330 * f); ang = np.linspace(0, 2 * np.pi, 160)
    circ = Cs + R * np.stack([np.cos(ang), np.sin(ang)], 1); L.linea(list(map(tuple, circ)) + [tuple(circ[0])], (236, 200, 96), 6, 0.95)
    for p in (A, B):
        j = np.argmin(np.linalg.norm(circ - p, axis=1)); L.linea([tuple(p), tuple(circ[j])], (236, 200, 96), 6, 0.95)
    # CGP fijas a la pared: su posición es un punto material del tejido (no se desplazan respecto a él)
    for k in range(7):
        sk = 0.55 + 0.05 * k; ih = np.searchsorted(s, sk)
        q = off(-26)[ih] if sk > a_neck else circ[np.argmin(np.linalg.norm(circ - off(-6)[ih], axis=1))] + nrm * 0
        L.circ(tuple(q), 9, ORO, 0.95, (255, 240, 200), 2)
    img = L.sobre(img); tf = Te - 0.3
    titulo(T, "transporte pasivo", tramo(t, tp, tp + 0.6))
    texto(T, (60, 450), "las CGP se mueven con el tejido, no por sí mismas", 32, TINTA, tramo(t, tq, tq + 0.6), "lm")
    rotulos(T, Vista(), t, [("saco vitelino", tuple(Cs + (-R * 0.7, R * 0.5)), (60, 1400), "lm"),
                            ("intestino posterior", tuple(off(-26)[np.searchsorted(s, 0.7)]), (1020, 1500), "rm")], 0.8, tf, an.font(34))
    texto(T, (60, 1770), "CGP (dorado)", 30, ORO, tramo(t, 0.8, 1.4), "lm")
    pie(T, "esquema sagital · plegamiento de la 4.ª semana · colores convencionales")
    return img


# ── E2 · salida del epitelio y transición epitelio-mesénquima ─────────────────────────────────────────────────
def _transv(): return b._transversal()


def _emt(t, k_mov, hip):
    """Esquema de la TEM: fila de células epiteliales sobre la lámina basal; una pierde uniones y pasa al mesénquima."""
    img = fondo(); L = Lapiz(); y0 = 980
    L.rect(60, y0 + 70, 1020, y0 + 82, LAM, 0.9)                                                       # lámina basal
    for i in range(7):
        x = 150 + 130 * i; sale = i == 3
        if sale:
            u = ease(k_mov); qx, qy = x + 40 * u, y0 + 10 + 260 * u
            pro = [(np.pi / 2, 0.5 * u), (np.pi * 0.9, 0.35 * u)] if u > 0.05 else None
            celula(L, (qx, qy), 52 - 6 * u, ORO, 1.0, t * 2, pro)
        else:
            L.rect(x - 60, y0 - 60, x + 60, y0 + 66, ROSA, 0.9); L.circ((x, y0 - 4), 22, (110, 70, 130), 0.9)
            a_un = 1 - (k_mov if i in (2, 4) else 0) * 0.8
            L.rect(x + 56, y0 - 56, x + 66, y0 - 36, TINTA, 0.9 * a_un)                              # uniones apicales
    return L.sobre(img)


def E2(t, T):
    sid = "E2"; Te = dur(sid); tm = tv(sid, "En embriones humanos"); tt = tv(sid, "transición epitelio"); th = tv(sid, "Es una hipótesis")
    to = tv(sid, "otro mecanismo"); tf = Te - 0.3
    # 1) corte transversal: intestino → mesenterio dorsal
    m = b.R2("mesenterio") + (0, 60); cam = Camara([(0, 0, (540, 960), 1.0), (1.0, 3.2, tuple(m), 2.2)])
    c, z, _ = cam(t); v = Vista(c, z); A = vista_img(cache("transv7", _transv), v, fondo=(246, 238, 242)); L = Lapiz()
    for i in range(6):
        u = tramo(t, 1.6 + 0.3 * i, tm - 0.6 + 0.2 * i)
        q0 = b.R2("intestino") + ((i - 2.5) * 14, -36); q1 = b.R2("mesenterio") + ((i - 2.5) * 10, 70 - 12 * i)
        q = v.s(q0 + (q1 - q0) * u); L.circ(q, 10 * z, ORO, 0.95, (255, 240, 200), 2)
    A = L.sobre(A)
    # 2) esquema TEM
    k_emt = tramo(t, tm - 0.4, tm + 0.4); Bm = _emt(t, tramo(t, tt, tt + 3.0), t > th)
    img = mezcla(A, Bm, k_emt)
    if k_emt < 0.5:
        rotulos(T, v, t, [("intestino", tuple(b.R2("intestino")), (60, 1500), "lm"),
                          ("mesenterio dorsal", tuple(b.R2("mesenterio") + (0, 60)), (1020, 1500), "rm")], 3.2, tm - 0.4, an.font(34))
        titulo(T, "salir del epitelio", tramo(t, 0.6, 1.2) * (1 - tramo(t, tm - 0.6, tm - 0.2)))
        pie(T, "recreación histológica · corte transversal ~4 semanas · CGP en dorado")
    else:
        a = tramo(t, tm, tm + 0.6)
        titulo(T, "transición epitelio-mesénquima", a)
        texto(T, (60, 450), "embriones humanos de 4–5 semanas", 30, TINTA, a, "lm")
        texto(T, (60, 820), "epitelio: uniones y polaridad", 30, TINTA, a, "lm")
        texto(T, (60, 1080), "membrana basal", 28, LAM, a, "lm")
        texto(T, (1020, 1380), "mesénquima: célula móvil", 30, ORO, tramo(t, tt + 2.0, tt + 2.6), "rm")
        etiqueta(T, (60, 1560), "HIPÓTESIS", ORO, tramo(t, th, th + 0.5), 38)
        texto(T, (60, 1650), "¿no son epiteliales típicas?", 32, TINTA, tramo(t, th + 1.2, th + 1.8), "lm")
        texto(T, (60, 1710), "¿otro mecanismo?", 32, TINTA, tramo(t, to - 0.3, to + 0.3), "lm")
        pie(T, "esquema · propuesta de los autores, no demostrada")
    return img


# ── E3 · migración activa sobre la matriz ────────────────────────────────────────────────────────────────────
def _fibras(seed=3, n=26, col=MATRIZ):
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        p = np.array([rng.uniform(-100, W + 100), rng.uniform(500, 1750)]); a = rng.uniform(-0.5, 0.5) + (np.pi / 2 if rng.random() < 0.3 else 0)
        d = np.array([np.cos(a), np.sin(a)]); out.append((p - d * 700, p + d * 700))
    return out


def red(L, fibras, a, col=MATRIZ, w=5):
    for p0, p1 in fibras: L.linea([tuple(p0), tuple(p1)], col, w, a)


def E3(t, T):
    sid = "E3"; Te = dur(sid); tad = tv(sid, "Se adhieren"); tin = tv(sid, "Las integrinas"); tko = tv(sid, "En el ratón")
    tla = tv(sid, "Otras moléculas"); tf = Te - 0.3; img = fondo(); L = Lapiz(); F = cache("fibras7", _fibras)
    if t < tin - 0.3 or t > tko + 0.2 and False:
        pass
    k1 = tramo(t, tin - 0.5, tin + 0.3); k2 = tramo(t, tko - 0.5, tko + 0.3); k3 = tramo(t, tla - 0.5, tla + 0.3)
    if k1 < 1:                                                                     # 1) ameboide sobre la red
        red(L, F, 0.25 + 0.55 * tramo(t, tad, tad + 0.8))
        x = 300 + 260 * np.sin(t * 0.35); fase = t * 2.4; ext = 0.55 * (0.5 + 0.5 * np.sin(fase))
        celula(L, (x, 1080), 80, ORO, 1 - k1, fase, [(0.0, ext), (-0.5, 0.3 * ext)])
        for k in range(4):                                                         # puntos de adhesión
            q = (x + 60 * np.cos(0.6 * k - 0.9), 1080 + 76 * np.sin(0.6 * k - 0.9) + 20)
            L.circ(q, 8, INTEG, tramo(t, tad + 0.4 * k, tad + 0.4 * k + 0.4) * (1 - k1))
    if 0 < k1 and k2 < 1:                                                          # 2) integrinas: actina–membrana–fibra
        a = k1 * (1 - k2); ym = 1000
        L.rect(60, ym - 8, 1020, ym + 8, (255, 220, 190), a)                                         # membrana
        L.linea([(60, ym + 260), (1020, ym + 230)], MATRIZ, 16, a)                                     # fibra de matriz
        for i in range(5):
            x = 180 + 180 * i
            L.linea([(x, ym - 260), (x + 20, ym - 30)], ACT, 6, a)                                       # actina
            L.linea([(x - 12, ym - 30), (x - 12, ym + 240)], INTEG, 9, a); L.linea([(x + 12, ym - 30), (x + 12, ym + 236)], (80, 190, 160), 9, a)
        texto(T, (60, 700), "citoplasma · actina", 32, ACT, a, "lm"); texto(T, (60, 960), "membrana", 30, (255, 220, 190), a, "lm")
        texto(T, (60, 1150), "integrina (dímero alfa · beta)", 32, INTEG, a, "lm"); texto(T, (60, 1330), "matriz extracelular", 32, MATRIZ, a, "lm")
    if 0 < k2 and k3 < 1:                                                          # 3) ratón sin integrina beta 1
        a = k2 * (1 - k3)
        for j, (nom, n_ok, col) in enumerate((("control", 14, VERDE), ("sin integrina beta 1", 3, ROJO))):
            x0 = 80 + 480 * j; L.rect(x0, 820, x0 + 440, 1420, (30, 34, 52), a)
            L.circ((x0 + 220, 1000), 120, (200, 160, 150), a * 0.8)                                       # gónada
            rng = np.random.default_rng(j)
            for i in range(14):
                dentro = i < n_ok; q = (x0 + 220 + rng.normal(0, 55), 1000 + rng.normal(0, 55)) if dentro else (x0 + rng.uniform(40, 400), rng.uniform(1180, 1380))
                L.circ(q, 11, ORO, a)
            texto(T, (x0 + 220, 790), nom, 32, col, a); texto(T, (x0 + 220, 1150), "gónada", 26, TINTA, a)
        texto(T, (540, 1500), "entran en la línea germinal, pero colonizan peor la gónada", 30, TINTA, a)
        texto(T, (540, 1560), "esquema cualitativo · ratón", 26, TINTA, a * 0.8)
    if k3 > 0:                                                                      # 4) laminina y tenascina
        red(L, F[:13], k3, LAM, 6); red(L, F[13:], k3, TEN, 6)
        celula(L, (540, 1100), 70, ORO, k3, t * 2, [(0.3, 0.4)])
        texto(T, (60, 1650), "laminina", 34, LAM, k3, "lm"); texto(T, (60, 1710), "tenascina", 34, TEN, k3, "lm")
        etiqueta(T, (700, 1680), "propuestos", TINTA, tramo(t, tla + 1.2, tla + 1.8), 30)
    img = L.sobre(img)
    titulo(T, "migración activa", tramo(t, 0.3, 0.9) * (1 - k1))
    texto(T, (60, 450), "prolongaciones · movimiento ameboide", 32, TINTA, tramo(t, 0.8, 1.4) * (1 - k1), "lm")
    texto(T, (60, 1650), "matriz extracelular: soporte", 32, TINTA, tramo(t, tad, tad + 0.6) * (1 - k1), "lm")
    titulo(T, "integrinas", k1 * (1 - k2)); titulo(T, "ratón sin integrina beta 1", k2 * (1 - k3)); titulo(T, "sustratos de la matriz", k3)
    pie(T, "esquema · moléculas no a escala · colores convencionales")
    return img


# ── E4 · in vitro ─────────────────────────────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tc = tv(sid, "se desplazan"); tf = Te - 0.3
    k = tramo(t, 0.3, tc + 0.5); z = 1 + 1.2 * k; v = Vista((540, 960), z)
    img = vista_img(cache("placa", e3._placa), v, fondo=(14, 14, 18)); L = Lapiz(); rng = np.random.default_rng(4)
    for i in range(9):
        p0 = np.array([rng.uniform(240, 840), rng.uniform(620, 1300)]); ang = rng.uniform(0, 2 * np.pi); pts = [p0]
        for j in range(40): ang += rng.normal(0, 0.35); pts.append(pts[-1] + 9 * np.array([np.cos(ang), np.sin(ang)]))
        u = tramo(t, tc, Te - 0.6); n = max(1, int(u * 40)); tray = [v.s(p) for p in pts[:n + 1]]
        if len(tray) > 1: L.linea(tray, ORO, 3, 0.7 * k)
        celula(L, tray[-1], 14 * z, ORO, k, t * 2 + i, [(ang, 0.4)], nucleo=z > 2)
    img = L.sobre(img); L2 = Lapiz(); L2.rect(0, 330, W, 500, FONDO, 0.8); L2.rect(0, 1550, W, 1900, FONDO, 0.8); img = L2.sobre(img)
    titulo(T, "en el laboratorio", tramo(t, 0.3, 0.9))
    texto(T, (60, 450), "células humanas semejantes a germinales", 32, TINTA, tramo(t, 0.8, 1.4), "lm")
    texto(T, (60, 1600), "sobre matriz de membrana basal", 32, LAM, tramo(t, tc, tc + 0.6), "lm")
    texto(T, (60, 1660), "capacidad intrínseca de moverse", 32, ORO, tramo(t, tc + 1.4, tc + 2.0), "lm")
    pie(T, "recreación · cultivo in vitro · trayectorias ilustrativas")
    return img


# ── E5 · activa o pasiva: combinación ─────────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); th = tv(sid, "Hoy se entiende"); tp = tv(sid, "primero"); ta = tv(sid, "después"); tf = Te - 0.3
    img = fondo(); L = Lapiz(); k = tramo(t, th - 0.3, th + 0.4)
    # debate: balanza
    a0 = 1 - k; inc = 0.18 * np.sin(t * 1.6)
    c = np.array([540, 1050]); d = np.array([np.cos(inc), np.sin(inc)]) * 300
    L.linea([tuple(c - d), tuple(c + d)], TINTA, 6, a0); L.linea([(540, 1050), (540, 1350)], TINTA, 6, a0)
    for sgn, nom in ((-1, "pasiva"), (1, "activa")):
        q = c + sgn * d; L.circ(tuple(q + (0, 60)), 70, (60, 66, 90), a0); texto(T, tuple(q + (0, 60)), nom, 34, TINTA, a0)
    # combinación: eje temporal
    y = 1050; L.linea([(100, y), (980, y)], TINTA, 4, k)
    kp, ka = tramo(t, tp, tp + 0.8), tramo(t, ta, ta + 0.8)
    L.rect(100, y - 40, 100 + 420 * kp, y - 10, CIAN, k); L.rect(540, y - 40, 540 + 440 * ka, y - 10, ORO, k)
    for i in range(5): celula(L, (140 + 80 * i * kp, y - 110), 22, ORO, k * kp, 0, nucleo=False)
    celula(L, (600 + 330 * ka, y - 110), 26, ORO, k * ka, t * 3, [(0, 0.5)], nucleo=False)
    img = L.sobre(img)
    titulo(T, "¿activa o pasiva?", tramo(t, 0.3, 0.9) * (1 - k)); texto(T, (540, 1500), "décadas de debate", 32, TINTA, a0 * tramo(t, 0.8, 1.4))
    titulo(T, "una combinación", k)
    texto(T, (100, y + 50), "pasivo · plegamiento", 30, CIAN, k * kp, "lm"); texto(T, (980, y + 50), "activo · mesenterio", 30, ORO, k * ka, "rm")
    texto(T, (540, y + 160), "tiempo →", 28, TINTA, k * 0.8)
    pie(T, "esquema cualitativo")
    return img


# ── E6 · orientarse ───────────────────────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); to = tv(sid, "necesita orientarse"); tf = Te - 0.3; img = fondo(); L = Lapiz()
    c = np.array([300, 1100]); rutas = [(-0.7, (120, 130, 150)), (0.0, ORO), (0.7, (120, 130, 150))]
    for ang, col in rutas:
        d = np.array([np.cos(ang), np.sin(ang)]); L.linea([tuple(c), tuple(c + d * 650)], col if t > to else (120, 130, 150), 8, 0.85)
    destino = c + np.array([650, 0]); L.circ(tuple(destino), 60, (200, 160, 150), tramo(t, to, to + 0.6), TINTA, 3)
    duda = 0.6 * np.sin(t * 3) * (1 - tramo(t, to, to + 0.8)); celula(L, tuple(c), 60, ORO, 1, t * 2, [(duda, 0.5)])
    img = L.sobre(img)
    titulo(T, "moverse no basta", tramo(t, 0.3, 0.9))
    for ang, _ in rutas: texto(T, tuple(c + np.array([np.cos(ang), np.sin(ang)]) * 700 + (0, -40)), "?", 48, TINTA, 1 - tramo(t, to, to + 0.6))
    texto(T, tuple(destino + (0, 110)), "destino: la gónada", 30, TINTA, tramo(t, to, to + 0.6))
    texto(T, (60, 1650), "la célula necesita orientarse", 34, ORO, tramo(t, to, to + 0.6), "lm")
    texto(T, (60, 1710), "próximo episodio: las señales", 28, TINTA, tramo(t, Te - 2.0, Te - 1.4), "lm")
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC; b.PIE = {}; b.HISTO = set()
b.componer = lambda lim, tx, histo=False, sid=None: np.asarray(an._composite(lim, tx))

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
