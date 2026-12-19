"""EP11 «Borrar la memoria» — escenas E1–E7 (1080×1920, 24 fps), estilo EP00–EP05 con más imagen y menos texto
(directriz del director 2026-12-19): microscopía de inmunofluorescencia recreada y animación molecular.
Cifras solo del guion (> 79 %; 16 % → 4,5 %; ~6 días por división; ~4 semanas frente a ~5 días).

  E1  doble hélice: grupos metilo sobre citosinas; campo de inmunofluorescencia (DAPI azul, 5mC magenta) de células
      somáticas de gónada y colonia de células madre, muy metiladas (> 79 %)
  E2  la célula germinal migra y, mientras avanza, su ADN pierde las marcas
  E3  inmunofluorescencia en serie 5,5 → 7 → 9 semanas: células germinales (anillo verde) pierden el 5mC mientras las
      somáticas lo conservan; barras 16 % → 4,5 %
  E4  horquilla de replicación: UHRF1 desaparece, DNMT3A/B reprimidas, la hebra nueva nace sin metilo; TET1/2 oxidan;
      árbol de divisiones que diluye la marca; ~4 semanas (humano) frente a ~5 días (ratón)
  E5  núcleo femenino: el X inactivo (compacto, marca represiva roja) pierde la marca y se descompacta
  E6  cromosoma: casi todo se borra; resisten regiones repetidas (> 100 000); elemento móvil bloqueado; hipótesis
  E7  pocos embriones; anuncio de la impronta (alelo materno y paterno marcados)
Uso: python3 scripts/ep11_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep10_escenas as e10                                                     # dibujo con mezcla alfa
import ep03_escenas as e3
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, mezcla, titulo, etiqueta, celula, pie,
                          ROJO, VERDE, CEL, cache)

NN = "11"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e10.dur; tv = b.tv
DAPI = (60, 110, 255); MC = (255, 40, 180); GERM = (60, 255, 120); MET = (255, 200, 60); TETC = (90, 240, 240)
HEB1 = (120, 170, 240); HEB2 = (240, 150, 120); XR = (255, 60, 60)
elip = e3.elip


# ── utilidades ────────────────────────────────────────────────────────────────────────────────────────────────
def helice(L, x0, x1, y, a, fase=0.0, amp=70, per=170, metil=None, col_m=MET, grosor=9):
    """Doble hélice horizontal; metil(i) → intensidad [0,1] del metilo en el peldaño i."""
    xs = np.linspace(x0, x1, 260); f = lambda s: amp * np.sin(2 * np.pi * (xs - x0) / per + fase + s)
    for k, x in enumerate(xs[::8]):
        i = k * 8; L.linea([(x, y + f(0)[i]), (x, y + f(np.pi)[i])], (200, 200, 220), 3, 0.35 * a)
        m = metil(k) if metil else 0
        if m > 0.02: L.circ((x, y + f(0)[i] - 16), 10, col_m, a * m)
    L.linea([(x, y + v) for x, v in zip(xs, f(0))], HEB1, grosor, a); L.linea([(x, y + v) for x, v in zip(xs, f(np.pi))], HEB2, grosor, a)


def campo_if(seed, germ_pts, k_germ, mc_soma=1.0, mc_germ=1.0, zona=None):
    """Inmunofluorescencia recreada: DAPI (todos los núcleos), 5mC (magenta), marcador germinal (anillo verde)."""
    m = zona if zona is not None else elip(540, 1080, 470, 600)
    base = cache(("if11", seed), lambda: e3.fluo_base([(m, 1.3, DAPI)], seed=seed))
    som = cache(("som11", seed), lambda: e3.puntos_en(m, 160, seed + 1, 30))
    img = e3.celulas_marcadas(base, som, MC, 0.75 * mc_soma, 10)
    img = e3.celulas_marcadas(img, germ_pts, MC, 0.9 * mc_germ, 16)
    lay = Lapiz()
    for q in germ_pts: lay.circ(tuple(q), 32, None, k_germ, GERM, 7)
    return lay.sobre(img).filter(ImageFilter.GaussianBlur(0.6))


def germ(seed, n=9):
    rng = np.random.default_rng(seed); return np.stack([rng.uniform(260, 820, n), rng.uniform(700, 1450, n)], 1)


def chip(T, xy, s, col, a, px=30): texto(T, xy, s, px, col, a, "lm")


# ── E1 · la memoria química ───────────────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); tm = tv(sid, "la adición de grupos"); te_ = tv(sid, "En el estudio"); k = tramo(t, te_ - 0.4, te_ + 0.4)
    A = fondo(); L = Lapiz()
    helice(L, 40, 1040, 1050, 1.0, t * 1.2, 110, 260, lambda i: tramo(t, tm + 0.08 * (i % 30), tm + 0.4 + 0.08 * (i % 30)) * (i % 3 == 0))
    A = L.sobre(A)
    B = campo_if(11, germ(1, 0), 0, 1.0) if k > 0 else A
    img = mezcla(A, B, k)
    chip(T, (60, 1650), "grupo metilo sobre citosina", MET, tramo(t, tm, tm + 0.6) * (1 - k))
    chip(T, (60, 1600), "células somáticas · gónada de 7 semanas", TINTA, k, 28)
    chip(T, (60, 1650), "5-metilcitosina (5mC)", MC, k); chip(T, (60, 1700), "núcleos (DAPI)", DAPI, k)
    texto(T, (1020, 1650), "> 79 %", 56, MC, tramo(t, Te - 4.0, Te - 3.4), "rm")
    pie(T, "recreación · molécula esquemática e inmunofluorescencia simulada" if k > 0.5 else "esquema · ADN no a escala")
    return img


# ── E2 · debe borrarla mientras migra ────────────────────────────────────────────────────────────────────────
def E2(t, T):
    sid = "E2"; Te = dur(sid); tb = tv(sid, "Debe borrarla"); img = fondo(); L = Lapiz()
    u = tramo(t, 0.4, Te - 0.6); pts = [(140 + 800 * s, 1300 - 500 * s + 120 * np.sin(5 * s)) for s in np.linspace(0, 1, 60)]
    L.linea(pts, (200, 160, 150), 22, 0.25)
    q = pts[int(u * 59)]; celula(L, q, 120, CEL, 1, t * 2, [(0, 0.2)])
    borra = tramo(t, tb, Te - 0.8)
    helice(L, q[0] - 90, q[0] + 90, q[1], 1, t * 3, 26, 70, lambda i: (1 - borra) if i % 2 == 0 else 0, grosor=5)
    L.circ((940, 760), 110, (200, 160, 150), tramo(t, Te - 3, Te - 2))
    img = L.sobre(img); pie(T, "esquema · ADN ampliado dentro del núcleo")
    return img


# ── E3 · la caída: inmunofluorescencia 5,5 → 7 → 9 semanas ───────────────────────────────────────────────────
def E3(t, T):
    sid = "E3"; Te = dur(sid); t55 = tv(sid, "en células femeninas de cinco"); t7 = tv(sid, "A las siete"); t9 = tv(sid, "a las nueve")
    ta = tv(sid, "Para sus autores"); G = germ(3)
    mc = 1.0 - 0.55 * tramo(t, t55 - 1.5, t55) - 0.40 * tramo(t, t7, t7 + 1.2)
    img = campo_if(31, G, tramo(t, 0.5, 1.2), 1.0, mc)
    kb = tramo(t, t55, t55 + 0.6); L = Lapiz(); L.rect(0, 1480, W, 1900, (6, 8, 16), 0.85 * kb)
    y = 1760
    for j, (v, lab, tt) in enumerate(((16, "16 %", t55), (4.5, "4,5 %", t7), (4.5, "4,5 %", t9))):
        g = tramo(t, tt, tt + 0.8); x0 = 160 + 300 * j; h = 230 * v / 16 * g
        L.rect(x0, y - h, x0 + 160, y, MC, kb * (0.4 + 0.6 * g))
    img = L.sobre(img)
    for j, (lab, sem, tt) in enumerate((("16 %", "5,5 sem", t55), ("4,5 %", "7 sem", t7), ("4,5 %", "9 sem", t9))):
        g = tramo(t, tt, tt + 0.8); x = 240 + 300 * j; h = 230 * (16 if j == 0 else 4.5) / 16 * g
        texto(T, (x, y - h - 34), lab, 38, MC, kb * g); texto(T, (x, y + 40), sem, 28, TINTA, kb * g)
    chip(T, (60, 400), "células germinales (anillo verde) · 5mC magenta", TINTA, tramo(t, 0.6, 1.2) * (1 - kb), 28)
    etiqueta(T, (60, 400), "la ola de desmetilación más completa conocida en humanos", ORO, tramo(t, ta, ta + 0.6), 26)
    pie(T, "inmunofluorescencia simulada · mediana de tramos del genoma (cifras del guion)")
    return img


# ── E4 · mecanismo: replicación sin copia + TET; dilución por divisiones ───────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tu = tv(sid, "la proteína UHRF1"); td = tv(sid, "DNMT3A"); tt = tv(sid, "TET1 y TET2")
    tp = tv(sid, "Los autores proponen"); ts = tv(sid, "Y como cada división"); k = tramo(t, tp - 0.4, tp + 0.4); k2 = tramo(t, ts - 0.4, ts + 0.4)
    img = fondo(); L = Lapiz(); a = 1 - k
    if a > 0:                                                                              # horquilla de replicación
        u = tramo(t, 0.5, tp - 1.0); xf = 150 + 700 * u; y = 1000
        L.linea([(60, y), (xf, y)], HEB1, 10, a)                                            # parental (arriba, metilada)
        for i in range(12):
            x = 90 + 80 * i
            if x < xf: L.circ((x, y - 22), 11, MET, a)
        L.linea([(xf, y), (1020, y - 120)], HEB1, 10, a); L.linea([(xf, y + 30), (1020, y + 150)], HEB2, 10, a)
        L.linea([(xf + 30, y - 20), (1020, y - 90)], (170, 170, 190), 6, a * tramo(t, 0.8, 1.6))   # hebras nuevas
        L.linea([(xf + 30, y + 50), (1020, y + 120)], (170, 170, 190), 6, a * tramo(t, 0.8, 1.6))
        ub = 1 - tramo(t, tu + 0.6, tu + 1.6); L.circ((xf + 90, y - 120), 46, (160, 120, 255), a * max(ub, 0)); texto(T, (xf + 90, y - 120), "UHRF1", 22, TINTA, a * ub)
        for j, nm in enumerate(("DNMT3A", "DNMT3B")):
            q = (xf + 180 + 120 * j, y + 230); al = 1 - 0.8 * tramo(t, td + 0.5, td + 1.5)
            L.circ(q, 44, (120, 160, 255), a * al); texto(T, q, nm, 20, TINTA, a * al)
        if t > tt:                                                                          # TET oxida metilos
            for i in range(4):
                q = (100 + 80 * i * 3, y - 22); L.circ(q, 30, TETC, a * 0.5 * tramo(t, tt + 0.3 * i, tt + 0.6 + 0.3 * i)); L.circ(q, 11, TETC, a * tramo(t, tt + 0.3 * i, tt + 0.6 + 0.3 * i))
            texto(T, (100, y - 110), "TET1 · TET2", 30, TETC, a * tramo(t, tt, tt + 0.5), "lm")
    if k > 0 and k2 < 1:                                                                   # árbol de divisiones
        aa = k * (1 - k2); g = tramo(t, tp, ts - 0.5) * 4
        for n in range(5):
            if g < n: break
            cnt = 2 ** n; y = 600 + 230 * n
            for i in range(cnt):
                x = 540 + (i - (cnt - 1) / 2) * min(200, 1000 / cnt)
                celula(L, (x, y), max(14, 60 - 10 * n), CEL, aa * tramo(t, tp + n * 0.8, tp + n * 0.8 + 0.5), i, nucleo=False)
                L.circ((x, y), max(6, 22 - 4 * n), MC, aa * tramo(t, tp + n * 0.8, tp + n * 0.8 + 0.5) * 0.5 ** n)
    if k2 > 0:                                                                              # cronologías (cifras del guion)
        y = 1000; L.rect(120, y - 60, 120 + 840 * tramo(t, ts + 0.5, ts + 2.0), y, MC, k2)
        L.rect(120, y + 140, 120 + 840 * (5 / 28) * tramo(t, ts + 2.5, ts + 3.2), y + 200, ORO, k2)
    img = L.sobre(img)
    texto(T, (120, 900), "humano: ~6 días por división → unas 4 semanas", 30, MC, k2, "lm")
    texto(T, (120, 1100), "ratón: unos 5 días", 30, ORO, k2 * tramo(t, ts + 2.5, ts + 3.0), "lm")
    if 0 < k < 1 or (k >= 1 and k2 < 1): texto(T, (540, 1800), "la marca se diluye en cada división", 30, MC, k * (1 - k2))
    pie(T, "esquema molecular · proteínas no a escala · propuesta de los autores")
    return img


# ── E5 · reactivación del X inactivo ─────────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); tp = tv(sid, "pierde una marca"); u = tramo(t, tp, Te - 1.0)
    m = elip(540, 1050, 380, 380); base = cache("nucx", lambda: e3.fluo_base([(m, 0.6, DAPI)], seed=5))
    img = base.copy(); L = Lapiz(); rng = np.random.default_rng(2)
    xa = [(380 + 30 * np.sin(s * 6), 900 + 300 * s) for s in np.linspace(0, 1, 40)]
    L.linea(xa, (110, 150, 255), 16, 0.9)                                                    # X activo (laxo)
    comp = 1 - u; c = np.array([700, 1100])
    pts = [tuple(c + np.array([np.cos(s * 9) * (30 + 90 * u) * (1 + 0.3 * np.sin(s * 3)), s * (80 + 260 * u) - (40 + 130 * u)])) for s in np.linspace(0, 1, 50)]
    L.linea(pts, (110, 150, 255), 16, 0.9)
    L.circ(tuple(c), 120, XR, 0.55 * comp); L.circ(tuple(c), 60, XR, 0.8 * comp)              # marca represiva
    img = L.sobre(img).filter(ImageFilter.GaussianBlur(1.2))
    chip(T, (60, 1600), "X activo", (110, 150, 255), tramo(t, 0.5, 1.1)); chip(T, (60, 1650), "X inactivo · marca represiva", XR, tramo(t, 0.9, 1.5) * comp)
    chip(T, (60, 1700), "reactivación", GERM, u)
    pie(T, "núcleo de célula germinal femenina · inmunofluorescencia simulada")
    return img


# ── E6 · lo que resiste ──────────────────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); tm = tv(sid, "Más de cien mil"); tq = tv(sid, "quizá para impedir"); th = tv(sid, "Que algunas")
    img = fondo(); L = Lapiz(); y = 1000; rep = [(180, 300), (520, 600), (800, 900)]
    L.rect(60, y - 40, 1020, y + 40, (70, 80, 110), 1)
    for x0, x1 in (rep if t > tm else []):
        for x in range(x0, x1, 24): L.rect(x, y - 40, x + 18, y + 40, (150, 120, 220), tramo(t, tm, tm + 0.6))
    rng = np.random.default_rng(4)
    for i in range(48):
        x = 70 + 20 * i; en_rep = any(x0 <= x < x1 for x0, x1 in rep)
        L.circ((x, y - 62), 9, MET, 1 if en_rep else 1 - tramo(t, 0.3 + 0.03 * i, 1.6 + 0.03 * i))
    if t > tq:                                                                               # elemento móvil que intenta saltar
        s = tramo(t, tq, tq + 2.0); p0 = np.array([250, y]); p1 = np.array([700, y - 400]); q = p0 + (p1 - p0) * min(s, 0.35)
        L.rect(q[0] - 40, q[1] - 20, q[0] + 40, q[1] + 20, (150, 120, 220), 0.9); L.linea([(q[0] - 50, q[1] - 40), (q[0] + 50, q[1] + 40)], ROJO, 6, tramo(t, tq + 0.7, tq + 1.0))
    img = L.sobre(img)
    texto(T, (540, 700), "> 100 000 regiones resisten", 46, (190, 160, 255), tramo(t, tm, tm + 0.6))
    chip(T, (60, 1200), "secuencias repetidas", (150, 120, 220), tramo(t, tm + 1.0, tm + 1.6))
    etiqueta(T, (60, 1650), "herencia entre generaciones: hipótesis", ORO, tramo(t, th, th + 0.6), 30)
    pie(T, "esquema · cromosoma lineal simplificado")
    return img


# ── E7 · pocos embriones; impronta ───────────────────────────────────────────────────────────────────────────
def E7(t, T):
    sid = "E7"; Te = dur(sid); ti = tv(sid, "Y entre las memorias"); k = tramo(t, ti - 0.4, ti + 0.4); img = fondo(); L = Lapiz()
    for i in range(4):
        e = b.emb3d(10.3) if False else None
        L.circ((220 + 210 * i, 1050), 70, (230, 190, 170), (1 - k) * tramo(t, 0.3 + 0.3 * i, 0.8 + 0.3 * i))
    for j, col in enumerate(((240, 140, 190), (110, 160, 255))):
        y = 900 + 260 * j; L.linea([(160, y), (920, y)], col, 16, k)
        for x in (420, 520, 620): L.circ((x, y - 34), 13, MET, k * tramo(t, ti + 1.0, ti + 1.6))
    img = L.sobre(img)
    texto(T, (540, 1250), "pocos embriones", 34, TINTA, (1 - k) * tramo(t, 0.6, 1.2))
    texto(T, (540, 1500), "impronta genómica", 46, ORO, tramo(t, ti + 0.6, ti + 1.2))
    chip(T, (160, 840), "alelo materno", (240, 140, 190), k, 28); chip(T, (160, 1100), "alelo paterno", (110, 160, 255), k, 28)
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
