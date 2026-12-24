"""EP01 · escenas E1, E2, E3, E5 y E6 (esquema 2D, mismo lenguaje visual que E4).

    python3 scripts/ep01_escenas.py <trabajo> [E1,E2,...] [--prueba]   → es/<id>.mp4 y limpio/<id>.mp4

E1 §1  organismo translúcido: linajes somáticos que se ramifican y se detienen con el individuo · travelling ascendente
E2 §2  un único linaje (dorado) continúa en los gametos y en la generación siguiente · plano de seguimiento
E3 §3  embrión de 4–6 semanas (esquema lateral): las CGP aparecen en la pared del saco vitelino, junto a la alantoides,
       antes que las gónadas; recorren intestino posterior y mesenterio dorsal hasta las crestas gonadales · grúa
E5 §5  CGP frente a célula pluripotente: ambas expresan OCT4/NANOG; sólo la pluripotente forma las tres capas
       (prueba funcional); la CGP va a gametos y, al llegar a la gónada, activa DAZL
E6 §6  calendario embrionario (semanas)
Rótulos sólo con la cámara en reposo (pausa 0,45 s, paso 0,40 s, fundido 0,30 s). Duraciones: voz A + márgenes.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import ImageDraw
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from studio.cine3d import anotaciones as an, celula2d as c2
from studio.cine3d.celula2d import ease, normal
from ep01_e4 import rotulos, tramo, Camara

W, H, FPS = 1080, 1920, 24
DUR = {"E1": 15.0, "E2": 14.0, "E3": 22.0, "E5": 25.0, "E6": 9.0}
ORO = (255, 208, 92); GRIS = (96, 104, 124); TEJ = {"piel": (214, 170, 130), "músculo": (214, 86, 78), "corazón": (190, 50, 82), "cerebro": (110, 150, 240)}
fs = an.font(W * 0.028); fsm = an.font(W * 0.024)
L, Rr = 60, 1020


def glow(d, cam, q, r, col, a=1.0):
    for k, f in ((2.4, 0.18), (1.6, 0.35)):
        c2._circ(d, cam, q, r * k, fill=tuple(int(c * f * a + b * (1 - f * a)) for c, b in zip(col, c2.BG)))
    c2._circ(d, cam, q, r, fill=col)


# ─────────────────────────── E1/E2: árbol de linajes ───────────────────────────
Z = np.array([540.0, 1650.0]); ORG = (np.array([540.0, 1150.0]), 430.0, 640.0)


def _arbol():
    """Árbol binario determinista: [(p0, p1, nivel, hoja, tejido)]; la primera división aparta la línea germinal."""
    rng = np.random.default_rng(3); ramas = []; tipos = list(TEJ)
    def crece(p, ang, nivel, largo, idx):
        q = p + largo * np.array([np.sin(ang), -np.cos(ang)])
        hoja = nivel == 5; ramas.append((p, q, nivel, hoja, tipos[idx % 4] if hoja else None))
        if not hoja:
            for s in (-1, 1): crece(q, ang + s * (0.36 - 0.045 * nivel) + rng.normal(0, 0.05), nivel + 1, largo * 0.8, idx * 2 + (s > 0))
    crece(Z + (0, -10), 0.0, 0, 265, 0)
    return ramas
ARBOL = _arbol()
GERM = [Z + (0, -40), (380, 1500), (300, 1250), (290, 980), (330, 720), (450, 520), (540, 430)]     # trayecto dorado


def _curva(pts, u, n=60):
    """Polilínea suavizada (Catmull-Rom) recorrida hasta la fracción u; devuelve (puntos, extremo)."""
    P = [np.asarray(p, float) for p in pts]; P = [P[0]] + P + [P[-1]]; out = []
    for i in range(1, len(P) - 2):
        for s in np.linspace(0, 1, n // (len(P) - 3), endpoint=False):
            a, b, c, d = P[i - 1], P[i], P[i + 1], P[i + 2]
            out.append(0.5 * (2 * b + (-a + c) * s + (2 * a - 5 * b + 4 * c - d) * s * s + (-a + 3 * b - 3 * c + d) * s ** 3))
    out.append(P[-2]); k = max(2, int(round(u * (len(out) - 1))) + 1)
    return out[:k], out[k - 1]


def tejido(d, cam, q, tipo, a, ang=0.0):
    col = tuple(int(c * a + b * (1 - a)) for c, b in zip(TEJ[tipo] if a > 0 else GRIS, GRIS))
    if tipo == "piel": c2._rot_ell(d, cam, q, 15, 7, ang + 1.57, col, None)
    elif tipo == "músculo": c2._rot_ell(d, cam, q, 21, 5, ang, col, None)
    elif tipo == "corazón":
        c2._rot_ell(d, cam, q, 13, 8, ang, col, None); c2._line(d, cam, [q, q + 16 * normal(ang + 0.9)], col, 4)
    else:
        c2._circ(d, cam, q, 8, fill=col)
        for k in range(4): c2._line(d, cam, [q, q + 20 * normal(ang + 1.57 * k + 0.4)], col, 2.5)


def dibuja_arbol(d, cam, t, crec, dif, para, atenua=0.0):
    """crec: niveles visibles (0–6); dif: diferenciación de hojas (0–1); para: fin del linaje (0–1)."""
    for p0, p1, nv, hoja, tp in ARBOL:
        u = np.clip(crec - nv, 0, 1)
        if u <= 0: continue
        q = p0 + (p1 - p0) * u; k = 1 - 0.55 * atenua
        col = tuple(int(k * (c * (1 - 0.6 * para) + g * 0.6 * para)) for c, g in zip((120, 190, 220), GRIS))
        c2._line(d, cam, [p0, q], col, 3.2 - 0.3 * nv)
        if u >= 1 and not hoja: c2._circ(d, cam, p1, 5.5, fill=col)
        if hoja and u >= 1:
            ang = np.arctan2(p1[0] - p0[0], -(p1[1] - p0[1]))
            tejido(d, cam, p1 + 14 * normal(ang - 1.57), tp, dif * (1 - para) * (1 - 0.55 * atenua), ang)
            if para > 0:                                                    # el linaje se detiene: barra terminal
                n = normal(ang); c2._line(d, cam, [p1 + 30 * normal(ang - 1.57) - 12 * n, p1 + 30 * normal(ang - 1.57) + 12 * n],
                                           tuple(int(g * para * k) for g in (170, 176, 196)), 3)
    c2._circ(d, cam, Z, 16, fill=(150, 200, 230))


def organismo(d, cam, a):
    if a <= 0: return
    c, rx, ry = ORG; th = np.linspace(0, 2 * np.pi, 160)
    pts = [c + (rx * (1 + 0.05 * np.sin(3 * u)) * np.cos(u), ry * np.sin(u)) for u in th]
    col = tuple(int(b + (x - b) * a) for x, b in zip((70, 110, 150), c2.BG))
    c2._line(d, cam, pts, col, 3); c2._line(d, cam, [c + 0.97 * (p - c) for p in pts], tuple(int(v * 0.6) for v in col), 1.5)


def E1(d, cam, t, T):
    cam.set(*Camara([(0, 0, (540, 1520), 1.45), (0.2, 5.0, (540, 1130), 0.98)])(t)[:2])
    organismo(d, cam, tramo(t, 0.5, 3.0) * (1 - 0.6 * tramo(t, 10.5, 13.0)))
    dibuja_arbol(d, cam, t, 6.2 * tramo(t, 0.1, 5.2), tramo(t, 5.6, 9.0), tramo(t, 10.6, 13.2))
    rotulos(T, cam, t, [("línea somática", (ARBOL[9][0] + ARBOL[9][1]) / 2, (Rr, 1640), "rm")], 5.0, DUR["E1"] - 0.3, fs)


def E2(d, cam, t, T):
    cc, z, _ = Camara([(0, 0, (540, 1130), 0.98), (1.0, 9.0, (540, 720), 0.85)])(t); cam.set(cc, z)
    organismo(d, cam, 0.4); dibuja_arbol(d, cam, t, 6.2, 1.0, 1.0, atenua=tramo(t, 0.2, 1.5))
    u = tramo(t, 0.6, 8.0); pts, cab = _curva(GERM, u)
    c2._line(d, cam, pts, ORO, 6); glow(d, cam, cab, 9, ORO)
    ov = np.array([540.0, 400.0]); ea = tramo(t, 7.4, 8.4)                 # ovocito (gameto de este linaje)
    if ea > 0:
        c2._circ(d, cam, ov, 46 * ea, fill=(60, 50, 30), outline=ORO, w=3); c2._circ(d, cam, ov + (8, -6), 15 * ea, fill=ORO)
    ue = tramo(t, 7.6, 9.6); sp = np.array([900 - 310 * ue, 250 + 110 * ue])   # espermatozoide de otro individuo
    if t > 7.6 and t < 10.4:
        dirv = np.array([-310.0, 110.0]) / np.hypot(310, 110); c2._rot_ell(d, cam, sp, 12, 7, np.arctan2(dirv[1], dirv[0]), (230, 225, 200))
        c2._line(d, cam, [sp - dirv * 10 - i * 7 * dirv + 6 * np.sin(i * 0.9 - 12 * t) * np.array([-dirv[1], dirv[0]]) for i in range(14)], (210, 205, 185), 2.2)
    zy = tramo(t, 10.2, 11.0)                                               # cigoto de la generación siguiente
    if zy > 0:
        z2 = np.array([540.0, 300.0]); c2._circ(d, cam, z2, 22 * zy, fill=(150, 200, 230))
        g = tramo(t, 11.0, 13.6)
        for k, (p0, p1, nv, hoja, tp) in enumerate(ARBOL[:15]):
            v = np.clip(3.2 * g - nv, 0, 1)
            if v <= 0: continue
            a0 = z2 + (p0 - Z) * 0.35; a1 = z2 + (p1 - Z) * 0.35; c2._line(d, cam, [a0, a0 + (a1 - a0) * v], (120, 190, 220), 2.2)
        p2, cab2 = _curva([z2, (480, 200), (470, 60), (520, -120)], g); c2._line(d, cam, p2, ORO, 4)
    rotulos(T, cam, t, [("línea germinal", (290, 980), (L, 820), "lm"), ("gametos", ov + (40, -30), (Rr, 300), "rm")], 9.0, DUR["E2"] - 0.3, fs)


# ─────────────────────────── E3: embrión de 4–6 semanas ───────────────────────────
EC = np.array([560.0, 1000.0]); ER = 300.0


def eje(s):                                                     # línea media del embrión (C), s: cabeza 0 → cola 1
    th = np.radians(-70 - 225 * s); return EC + ER * np.array([np.cos(th), np.sin(th)]), np.array([np.cos(th), np.sin(th)])


def ancho(s):
    return (110 + 120 * np.exp(-((s - 0.06) / 0.12) ** 2)) * (1 - 0.8 * np.clip((s - 0.72) / 0.28, 0, 1)) + 14


def pto(s, f):                                                  # f: −1 ventral (interior de la C) … +1 dorsal
    p, n = eje(s); return p + n * f * ancho(s) / 2


SACO = (np.array([905.0, 1010.0]), 175.0)
GON = [(s, 0.10) for s in np.linspace(0.47, 0.62, 8)]           # cresta gonadal: pared dorsal, medial al mesonefros


def embrion(d, cam, t, cresta):
    S = np.linspace(0, 1, 120); p0, n0 = eje(0.0); hc = p0 - np.array([n0[1], -n0[0]]) * 0
    c2._circ(d, cam, p0, ancho(0) / 2 + 4, fill=(120, 190, 220)); c2._circ(d, cam, p0, ancho(0) / 2, fill=(30, 44, 70))
    d.polygon(c2._poly(cam, [pto(s, 1) for s in S] + [pto(s, -1) for s in S[::-1]]), fill=(30, 44, 70))
    c2._line(d, cam, [pto(s, 1) for s in S] + [pto(s, -1) for s in S[::-1]] + [pto(0, 1)], (120, 190, 220), 3.5)
    c2._line(d, cam, [pto(s, 0.68) for s in S[4:110]], (110, 130, 200), 9)                       # tubo neural
    for k in range(16):                                                                           # somitas
        s = 0.22 + 0.04 * k
        if s < 0.9: c2._circ(d, cam, pto(s, 0.40), 11 - 4 * max(0, s - 0.7) * 3, fill=(70, 90, 140))
    c2._line(d, cam, [pto(s, 0.22) for s in np.linspace(0.40, 0.70, 30)], (150, 110, 160), 10)   # mesonefros
    if cresta > 0:                                                                                # crestas gonadales
        c2._line(d, cam, [pto(s, f) for s, f in GON], tuple(int(b + (x - b) * cresta) for x, b in zip((232, 108, 140), (30, 44, 70))), 14 * cresta + 1)
    gut = [pto(s, -0.30) for s in np.linspace(0.12, 0.88, 60)]
    c2._line(d, cam, gut, (205, 172, 92), 9)                                                      # intestino
    for s in np.linspace(0.44, 0.84, 9): c2._line(d, cam, [pto(s, -0.25), pto(s, 0.05)], (64, 74, 104), 2)  # mesenterio dorsal
    c, r = SACO; ma = pto(0.5, -0.32)
    c2._line(d, cam, _curva([ma, (ma + c) / 2 + (0, 40), c + r * normal(3.4)], 1)[0], (205, 172, 92), 14)               # conducto vitelino
    c2._circ(d, cam, c, r, fill=(44, 52, 66), outline=(205, 172, 92), w=4)
    for k in range(22): c2._circ(d, cam, c + (r - 12) * normal(k * 0.29), 5, fill=(120, 60, 60))   # islotes sanguíneos
    al = [pto(0.86, -0.30), pto(0.9, -1.4), (870, 1330), (930, 1420)]                             # alantoides
    c2._line(d, cam, _curva(al, 1)[0], (170, 150, 110), 6)
    c2._circ(d, cam, pto(0.02, -0.1) + (6, 30), 10, fill=(90, 120, 180))                           # placoda óptica


def ruta_cgp(i):
    rng = np.random.default_rng(40 + i); j = lambda s: rng.normal(0, s, 2)
    c, r = SACO; p0 = c + r * normal(2.25 + rng.uniform(-0.25, 0.25)) + j(6)
    destino = pto(*GON[i % len(GON)]) + j(4)
    return [p0, pto(0.80, -0.62) + j(10), pto(0.78, -0.30) + j(5), pto(0.70, -0.10) + j(8), pto(0.62, 0.02) + j(6), destino]


def E3(d, cam, t, T):
    cam.set(*Camara([(0, 0, (600, 420), 0.62), (0.2, 3.0, (640, 1080), 1.05)])(t)[:2])
    embrion(d, cam, t, tramo(t, 13.0, 16.5))
    n = 12
    for i in range(n):
        a = tramo(t, 1.2 + 0.08 * i, 2.0 + 0.08 * i); u = tramo(t, 10.3 + 0.25 * i, 15.8 + 0.35 * i)
        if a <= 0: continue
        _, q = _curva(ruta_cgp(i), u)
        q = q + 2.5 * np.array([np.sin(3 * t + i), np.cos(2.6 * t + 2 * i)])
        glow(d, cam, q, 7 * a, ORO, a)
    sem = 4 + 2 * tramo(t, 10.0, 18.0)
    al = tramo(t, 3.45, 3.75)
    if al > 0: T.text((L, 330), f"semana {int(sem)}", font=fsm, fill=an.INK + (int(220 * al),))
    rotulos(T, cam, t, [("células germinales primordiales", SACO[0] + SACO[1] * normal(2.25), (Rr, 1560), "rm")], 3.0, 10.2, fs)
    rotulos(T, cam, t, [("crestas gonadales", pto(0.55, 0.10), (L, 560), "lm", 17.0)], 3.0, DUR["E3"] - 0.3, fs)


# ─────────────────────────── E5: CGP frente a célula pluripotente ───────────────────────────
PG = np.array([300.0, 820.0]); PL = np.array([780.0, 820.0]); RC = 140.0


def cel_simple(d, cam, q, r, nuc_col, borde, tfs=0.0, dazl=0.0, t=0.0):
    c2._circ(d, cam, q, r, fill=(24, 38, 60)); c2._circ(d, cam, q, r, outline=borde, w=3)
    c2._circ(d, cam, q + (6, -4), r * 0.48, fill=nuc_col); c2._circ(d, cam, q + (6, -4), r * 0.48, outline=(150, 140, 220), w=2)
    if tfs > 0:
        for k, nm in enumerate(("OCT4", "NANOG", "OCT4", "NANOG")):
            p = q + (6, -4) + r * 0.26 * normal(1.57 * k + 0.6 + 0.2 * np.sin(t + k)); c2.factor(d, cam, nm, p, 0.0) if tfs > 0.5 else None
    if dazl > 0:                                                             # DAZL: proteína citoplásmica de unión a ARN
        for k in range(9):
            p = q + r * (0.66 + 0.12 * np.sin(k * 2.1)) * normal(0.7 * k + 0.3 + 0.1 * np.sin(t + k))
            c2._circ(d, cam, p, 7 * ease(np.clip(dazl * 9 - k * 0.6, 0, 1)), fill=(255, 140, 190))


def E5(d, cam, t, T):
    cam.set(np.array([540.0, 980.0]), 1.0)
    tf = tramo(t, 1.0, 2.0)
    # la CGP: hacia la gónada (desde «sobre todo después de colonizar la gónada») y activación de DAZL
    m = tramo(t, 15.0, 17.5); q = PG + (np.array([300.0, 1420.0]) - PG) * m
    gon = tramo(t, 14.2, 15.2)
    if gon > 0:                                                           # gónada (cresta) como territorio de llegada
        c2._rot_ell(d, cam, np.array([300.0, 1440.0]), 230 * gon, 120 * gon, 0.0, (60, 34, 52), (232, 108, 140), 2.5)
    cel_simple(d, cam, q, RC * (1 - 0.25 * m), (40, 36, 60), ORO, tf, tramo(t, 18.6, 20.0), t)
    cel_simple(d, cam, PL, RC, (34, 32, 68), (120, 190, 220), tf, 0, t)
    # prueba funcional: sólo la pluripotente forma las tres capas
    u = tramo(t, 7.0, 9.0)
    if u > 0:
        for k, (col, ang) in enumerate((((110, 150, 240), -2.4), ((214, 86, 78), -1.57), ((230, 200, 90), -0.74))):
            p = PL + np.array([(k - 1) * 210 * u, (RC + 60) + 260 * u])
            c2._line(d, cam, [PL + (0, RC), p], (120, 140, 170), 2); glow(d, cam, p, 30 * u, col)
    g = tramo(t, 10.5, 12.5)                                              # la CGP: un único destino, los gametos
    if g > 0 and m < 0.2:
        p = PG + np.array([0.0, RC + 220 * g]); c2._line(d, cam, [PG + (0, RC), p], ORO, 2.5)
        c2._circ(d, cam, p + (-50, 30), 40 * g, fill=(60, 50, 30), outline=ORO, w=2); c2._rot_ell(d, cam, p + (60, 30), 15 * g, 9 * g, 0.0, (230, 225, 200))
    T_ = T
    rotulos(T_, cam, t, [("CGP", PG + (0, -RC), (300, 520), "mm"), ("célula pluripotente", PL + (0, -RC), (780, 520), "mm")], 0.0, 14.8, fs)
    rotulos(T_, cam, t, [("expresión", PL + (-40, -40), (540, 640), "mm", 2.6)], 0.0, 6.6, fs)
    rotulos(T_, cam, t, [("pluripotencia", PL + (0, RC + 320), (780, 1500), "mm", 9.0)], 0.0, 14.8, fs)
    rotulos(T_, cam, t, [("DAZL", np.array([300.0, 1420.0]) + RC * 0.75 * normal(0.3), (720, 1520), "mm", 20.0)], 0.0, DUR["E5"] - 0.3, fs)


# ─────────────────────────── E6: calendario ───────────────────────────
def E6(d, cam, t, T):
    cam.set(np.array([540.0, 960.0]), 1.0); u = tramo(t, 0.4, 3.0); x0, x1, y = 120.0, 960.0, 1000.0
    c2._line(d, cam, [(x0, y), (x0 + (x1 - x0) * u, y)], (170, 180, 205), 4)
    for k in range(9):
        x = x0 + (x1 - x0) * k / 8; a = tramo(t, 0.4 + 2.6 * k / 8, 0.7 + 2.6 * k / 8)
        if a <= 0: continue
        c2._line(d, cam, [(x, y - 18 * a), (x, y + 18 * a)], (170, 180, 205), 3)
        if k: T.text((x, y + 40), str(k), font=fs, fill=an.INK + (int(225 * a),), anchor="mt")
    rotulos(T, cam, t, [("semanas", (x1, y), (x1, 860), "mm")], 3.0, DUR["E6"] - 0.3, fs)


ESC = {"E1": E1, "E2": E2, "E3": E3, "E5": E5, "E6": E6}


def render(trabajo, ids, prueba=False):
    out = Path(trabajo); (out / "es").mkdir(parents=True, exist_ok=True); (out / "limpio").mkdir(exist_ok=True)
    for sid in ids:
        ff = lambda p: subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                         "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
        pe, pl = ff(out / f"es/{sid}.mp4"), ff(out / f"limpio/{sid}.mp4"); n = int(round(DUR[sid] * FPS)); paso = 6 if prueba else 1
        cam = c2.Cam(W, H)
        for f in range(0, n, paso):
            t = f / FPS; cam.set((540, 960), 1.0); img = c2.lienzo(cam); d = ImageDraw.Draw(img)
            tx = an._layer(W, H); T = ImageDraw.Draw(tx); ESC[sid](d, cam, t, T)
            fade = tramo(t, 0, 0.4) * (1 - tramo(t, DUR[sid] - 0.3, DUR[sid]))
            lim = (c2.a_pantalla(img, cam).astype(np.float32) * fade + np.array(c2.BG) * (1 - fade)).astype(np.uint8)
            fe = np.asarray(an._composite(lim, tx))
            for _ in range(paso): pl.stdin.write(lim.tobytes()); pe.stdin.write(fe.tobytes())
        pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait(); print(sid, n, "fotogramas", flush=True)


if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    render(sys.argv[1], ids, "--prueba" in sys.argv)
