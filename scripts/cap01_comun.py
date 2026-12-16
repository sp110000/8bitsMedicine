"""Capítulo 01 · componentes compartidos de escenas (EP06–EP15): planos 3D V11, proyección de anclas, gráficos 2D.

Mecanismos agrupados (reutilizables entre episodios):
  plano3d / anclas3d     fotogramas de un plano SDF ya renderizado y anclas proyectadas en cualquier instante
  polilinea              trazo de luz progresivo (rutas, flechas de señal)
  placa_cultivo          vista cenital de cultivo (contraste de fase) con células que se desplazan y dejan estela
  linea_tiempo           eje temporal con tramos rotulados
  etiqueta_tag           marca de naturaleza de la evidencia («hipótesis», «modelo: ratón», «in vitro»…)
  integrinas             esquema de adhesión: membrana, heterodímeros, fibras de matriz, laminina, tenascina
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, TINTA, Lapiz, texto, tramo
from studio import worlds
from studio.cine3d.director import project
from studio.render.shot import shot_hash, camera_at

ROOT = Path(__file__).resolve().parents[1]; SHOTS = ROOT / "output/v11/shots"
GRIS = (150, 158, 176); MAG = (236, 120, 200); CIAN = (120, 200, 235); VERDE = (140, 220, 150)


def spec(ruta):
    return json.loads((ROOT / ruta).read_text(encoding="utf-8"))


def nfot(sp): return int(round(float(sp["duration"]) * float(sp.get("fps", 24))))


def plano3d(sp, i):
    p = SHOTS / shot_hash(sp) / "master" / f"f{min(max(0, int(i)), nfot(sp) - 1):05d}.png"
    if not p.exists(): raise FileNotFoundError(f"falta el máster 3D {p}")
    return b.cache(("p3d", str(p)), lambda: Image.open(p).convert("RGB")) if nfot(sp) == 1 else Image.open(p).convert("RGB")


_MUNDOS = {}


def anclas3d(sp, t):
    """Anclas del mundo proyectadas (píxeles del plano) en el tiempo local t."""
    k = shot_hash(sp)
    if k not in _MUNDOS: _MUNDOS[k] = worlds.build(sp["world"]["type"], sp["world"].get("params"))
    wd = _MUNDOS[k]; st = wd.state(float(sp.get("t0", 0.0)) + t); eye, tgt, fov, roll, up = camera_at(sp, wd, st, t); w, h = sp["size"]
    out = {}
    for n, v in wd.anchors(st).items():
        q = project(np.asarray(v, float), eye, tgt, fov, roll, np.asarray(up, float), w, h)
        if q is not None: out[n] = (float(q[0]) * W / w, float(q[1]) * H / h)
    return out


def polilinea(L, pts, u, col=ORO, cabeza=True, ancho=1.0):
    pts = [np.asarray(p, float) for p in pts]; seg = [np.linalg.norm(q - p) for p, q in zip(pts[:-1], pts[1:])]
    lim = u * sum(seg); out = [pts[0]]; acc = 0.0
    for (p, q), s in zip(zip(pts[:-1], pts[1:]), seg):
        if acc + s <= lim: out.append(q); acc += s
        else: out.append(p + (q - p) * (lim - acc) / max(s, 1e-6)); break
    if len(out) < 2 or u <= 0: return
    P = [tuple(p) for p in out]; L.linea(P, col, 22 * ancho, 0.16); L.linea(P, col, 10 * ancho, 0.35); L.linea(P, (255, 244, 214), 4 * ancho, 0.95)
    if cabeza: L.circ(P[-1], 12 * ancho, (255, 246, 220), 0.95); L.circ(P[-1], 28 * ancho, col, 0.22)


def etiqueta_tag(T, L, xy, txt, a, col=GRIS, fs=28):
    """Marca discreta de la naturaleza de la evidencia (cápsula con borde)."""
    if a <= 0.02: return
    from studio.cine3d import anotaciones as an
    f = an.font(fs); x, y = xy; w = f.getlength(txt) + 36; L.d.rounded_rectangle((2 * x, 2 * (y - 26), 2 * (x + w), 2 * (y + 26)), 52,
                                                                                 fill=BG + (int(190 * a),), outline=tuple(col) + (int(230 * a),), width=4)
    texto(T, (x + w / 2, y), txt, fs, col, a)


def _textura_fase(seed, w=W, h=H):
    rng = np.random.default_rng(seed); n = rng.normal(0, 1, (h // 8, w // 8)).astype(np.float32)
    im = Image.fromarray(np.uint8(np.clip(128 + 40 * n, 0, 255))).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(10))
    g = np.asarray(im, np.float32) / 255.0
    return (np.stack([0.42 + 0.06 * g, 0.46 + 0.07 * g, 0.44 + 0.06 * g], -1) * 255).astype(np.uint8)


def placa_cultivo(t, seed=3, n=22, v=26.0, caja=(60, 360, 1020, 1500)):
    """Cultivo visto desde arriba (estilo contraste de fase, recreación): células redondas con halo claro que se
    desplazan con persistencia sobre la matriz y dejan estela. v en px/s (velocidad ilustrativa)."""
    x0, y0, x1, y1 = caja; base = Image.fromarray(b.cache(("fase", seed), lambda: _textura_fase(seed))).crop(caja)
    L = Lapiz(); rng = np.random.default_rng(seed); dt = 1 / 12
    for k in range(n):
        p = rng.uniform((x0 + 40, y0 + 40), (x1 - 40, y1 - 40)); ang = rng.uniform(0, 6.28); tr = [p.copy()]
        r2 = np.random.default_rng(seed * 100 + k)
        for i in range(int(t / dt)):
            ang += r2.normal(0, 0.35); p = p + v * dt * np.array([np.cos(ang), np.sin(ang)])
            if not (x0 + 30 < p[0] < x1 - 30): ang = np.pi - ang
            if not (y0 + 30 < p[1] < y1 - 30): ang = -ang
            p = np.clip(p, (x0 + 30, y0 + 30), (x1 - 30, y1 - 30)); tr.append(p.copy())
        if len(tr) > 1: L.linea([tuple(q) for q in tr[-60:]], (255, 214, 120), 3, 0.55)
        q = tuple(tr[-1]); L.circ(q, 21, (238, 244, 236), 0.55); L.circ(q, 16, (70, 82, 76), 0.85); L.circ(q, 7, (40, 50, 46), 0.8)
    img = b.lienzo(); img.paste(base, (x0, y0)); return L.sobre(img)


def linea_tiempo(L, T, a, tramos, y=960, x0=110, x1=970, fs=34):
    """tramos: [(u0, u1, texto, color, alfa)] en fracciones del eje."""
    if a <= 0.02: return
    L.linea([(x0, y), (x1, y)], TINTA, 3, 0.6 * a)
    for u0, u1, txt, col, al in tramos:
        if al <= 0.02: continue
        xa, xb = x0 + (x1 - x0) * u0, x0 + (x1 - x0) * u1; L.rect(xa, y - 16, xb, y + 16, col, 0.85 * al * a)
        texto(T, ((xa + xb) / 2, y - 64), txt, fs, col, al * a)


def integrinas(t, a_lam=0.0, a_ten=0.0, ciclo=2.6):
    """Esquema de adhesión (no a escala): membrana de la CGP arriba, heterodímeros de integrina que se unen y
    sueltan de las fibras de matriz en ciclos; laminina (cruz) y tenascina (seis brazos) como sustratos propuestos."""
    img = Image.new("RGB", (W, H), (8, 10, 20)); L = Lapiz(); xs = np.linspace(-20, W + 20, 90)
    ym = 700 + 28 * np.sin(xs / 140 + 0.3)
    L.poly([(x, y) for x, y in zip(xs, ym)] + [(W + 20, 300), (-20, 300)], (242, 180, 140), 0.9)              # citoplasma CGP (durazno)
    L.linea(list(zip(xs, ym)), (255, 222, 190), 8, 1.0)
    for k, yf in enumerate((1130, 1240, 1360)):                                                                # fibras de matriz
        L.linea([(x, yf + 18 * np.sin(x / 90 + k)) for x in xs], (200, 196, 186), 7, 0.75)
    pos = []
    for i, x in enumerate(np.arange(110, 1000, 130)):
        y0 = 700 + 28 * np.sin(x / 140 + 0.3); fase = ((t / ciclo) + i * 0.37) % 1.0; un = np.clip(np.sin(np.pi * fase) * 1.6, 0, 1)
        y1 = y0 + 120 + 290 * un                                                                              # extendida y unida / plegada
        L.linea([(x - 9, y0 - 30), (x - 9, y1)], (235, 120, 200), 9, 0.95); L.linea([(x + 9, y0 - 30), (x + 9, y1)], (120, 200, 235), 9, 0.95)
        L.circ((x, y1 + 6), 16, (255, 236, 160), 0.9 * un); pos.append((x, y1))
    for x, y in ((240, 1450), (720, 1480)):                                                                   # laminina (cruz)
        L.linea([(x - 70, y), (x + 70, y)], (150, 220, 160), 8, a_lam); L.linea([(x, y - 90), (x, y + 60)], (150, 220, 160), 8, a_lam)
    for x, y in ((480, 1560), (900, 1580)):                                                                   # tenascina (seis brazos)
        for k in range(6):
            an_ = k * np.pi / 3; L.linea([(x, y), (x + 70 * np.cos(an_), y + 70 * np.sin(an_))], (240, 200, 110), 7, a_ten)
        L.circ((x, y), 12, (240, 200, 110), a_ten)
    return L.sobre(img), pos
