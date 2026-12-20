"""EP13 «Tumores germinales extragonadales» — escenas E1–E6 (1080×1920, 24 fps), estilo EP00–EP05 con más imagen y
menos texto: histología H-E e inmunohistoquímica (DAB) recreadas, siluetas anatómicas y animación.
Cifras solo del guion (≈ 1 de cada 35 000 nacimientos; 3–4 veces más en niñas).

  E1  las extraviadas mueren; una sobrevive y prolifera en el lugar equivocado
  E2  silueta: línea media; niños (sacrococcígea, cráneo) frente a adultos (mediastino, retroperitoneo, cráneo)
  E3  tipo I: teratoma (H-E: cartílago, epitelio escamoso, glándulas, rosetas neurales) y tumor del saco vitelino
      (cuerpo de Schiller-Duval); frecuencia y predominio en niñas; tipo II: seminoma (H-E + OCT4 nuclear DAB),
      GCNIS en el túbulo seminífero; mediastínicos → tipo II
  E4  teoría de la célula germinal (células detenidas en la línea media); los libros discrepan: CGP extraviadas
      frente a restos de la estría primitiva
  E5  alternativas: células madre embrionarias desplazadas, células madre neurales, población hipofisaria;
      objeción: sin CGP demostradas en el cerebro fetal humano
  E6  hipótesis; puente embrión ↔ patología: marcadores moleculares
Uso: python3 scripts/ep13_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep12_escenas as e12
import ep03_escenas as e3
import ep09_escenas as e9
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, mezcla, titulo, etiqueta, celula, pie,
                          ROJO, VERDE, CEL, cache)
from ep11_escenas import chip, elip

NN = "13"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e12.dur; tv = b.tv
HEMA = (70, 40, 120); EOS = (236, 150, 190); CART = (150, 130, 210); DAB = (130, 70, 25); NIÑO = (120, 200, 255); ADUL = (255, 170, 90)
VIDRIO = (246, 238, 242)
YY, XX = np.mgrid[0:H, 0:W]


# ── histología recreada ───────────────────────────────────────────────────────────────────────────────────────
def histo(capas, seed=0, fondo_=VIDRIO):
    """capas: [(máscara, color de matriz, densidad nuclear, color nuclear, radio)] → corte teñido recreado."""
    rng = np.random.default_rng(seed); acc = np.ones((H, W, 3), np.float32) * np.array(fondo_, np.float32)
    ruido = np.asarray(Image.fromarray((rng.random((H // 8, W // 8)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC), np.float32)[..., None] / 255
    for m, col, dens, ncol, r in capas:
        mm = m[..., None]; acc = acc * (1 - mm) + mm * (np.array(col, np.float32) * (0.88 + 0.24 * ruido))
    im = Image.fromarray(np.clip(acc, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    for m, col, dens, ncol, r in capas:
        if dens <= 0: continue
        P = e3.puntos_en(m, int(m.sum() * dens / (r * r * 12)), rng.integers(1e6), int(r * 2.2))
        for x, y in P:
            rx, ry = r * rng.uniform(0.8, 1.2), r * rng.uniform(0.6, 0.9); d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=tuple(int(c * rng.uniform(0.85, 1.1)) for c in ncol))
    return im.filter(ImageFilter.GaussianBlur(1.1))


def circ_m(cx, cy, r): return ((XX - cx) ** 2 + (YY - cy) ** 2) < r * r
def anillo(cx, cy, r0, r1): d = np.sqrt((XX - cx) ** 2 + (YY - cy) ** 2); return (d > r0) & (d < r1)


def _teratoma():
    cart = elip(330, 780, 190, 150); esc = anillo(780, 800, 120, 200); gl = np.zeros((H, W), bool)
    for cx, cy in ((300, 1250), (460, 1330), (360, 1440)): gl |= anillo(cx, cy, 40, 70)
    ros = np.zeros((H, W), bool)
    for cx, cy in ((760, 1300), (880, 1420)): ros |= anillo(cx, cy, 20, 70)
    estroma = np.ones((H, W), bool) & ~(cart | esc | gl | ros)
    return histo([(estroma.astype(np.float32) * 1.0, (236, 190, 210), 0.25, HEMA, 5), (cart.astype(np.float32), CART, 0.15, (90, 60, 150), 7),
                  (esc.astype(np.float32), (240, 140, 170), 0.9, HEMA, 7), (gl.astype(np.float32), (230, 160, 200), 1.2, HEMA, 6),
                  (ros.astype(np.float32), (200, 150, 210), 1.6, (60, 30, 110), 6)], seed=7)


def _schiller():
    vaso = circ_m(540, 1050, 60); cap = anillo(540, 1050, 60, 140); esp = anillo(540, 1050, 140, 190)
    red = np.ones((H, W), bool) & ~(vaso | cap | esp)
    return histo([(red.astype(np.float32), (232, 175, 205), 0.6, HEMA, 6), (esp.astype(np.float32), VIDRIO, 0, HEMA, 5),
                  (cap.astype(np.float32), (225, 150, 195), 1.4, HEMA, 7), (vaso.astype(np.float32), (230, 90, 110), 0.1, HEMA, 4)], seed=9)


def _seminoma(ihc=False):
    rng = np.random.default_rng(3); sept = np.zeros((H, W), bool)
    for _ in range(6):
        y0 = rng.uniform(500, 1600); sept |= np.abs(YY - (y0 + 0.35 * (XX - 540) + 40 * np.sin(XX / 90))) < 16
    cel = ~sept; fondo_c = (240, 228, 236) if not ihc else (238, 236, 240)
    im = histo([(cel.astype(np.float32), fondo_c, 0.0, HEMA, 9), (sept.astype(np.float32), (220, 140, 180) if not ihc else (200, 200, 220), 1.5, (60, 40, 120), 4)], seed=4)
    d = ImageDraw.Draw(im); P = e3.puntos_en(cel, 420, 11, 40)
    for x, y in P:                                                                       # células grandes de citoplasma claro
        d.ellipse((x - 26, y - 24, x + 26, y + 24), outline=(200, 170, 200), width=2)
        d.ellipse((x - 11, y - 10, x + 11, y + 10), fill=(DAB if ihc else HEMA))
    return im.filter(ImageFilter.GaussianBlur(0.8))


def _tubulo():
    luz = circ_m(540, 1050, 160); epi = anillo(540, 1050, 160, 360); mb = anillo(540, 1050, 360, 374); inter = ~(luz | epi | mb)
    im = histo([(inter.astype(np.float32), (238, 225, 232), 0.15, HEMA, 5), (mb.astype(np.float32), (200, 120, 170), 0, HEMA, 5),
                (epi.astype(np.float32), (232, 200, 220), 1.0, (90, 80, 150), 6), (luz.astype(np.float32), VIDRIO, 0, HEMA, 5)], seed=5)
    d = ImageDraw.Draw(im)
    for k in range(20):                                                                  # GCNIS: células atípicas OCT4+ en la base
        ang = 2 * np.pi * k / 20; x, y = 540 + 335 * np.cos(ang), 1050 + 335 * np.sin(ang)
        d.ellipse((x - 20, y - 18, x + 20, y + 18), fill=(250, 240, 245), outline=(180, 150, 180)); d.ellipse((x - 10, y - 9, x + 10, y + 9), fill=DAB)
    return im.filter(ImageFilter.GaussianBlur(0.8))


# ── silueta ───────────────────────────────────────────────────────────────────────────────────────────────────
def silueta(L, cx, top, esc, col, a):
    L.circ((cx, top + 70 * esc), 70 * esc, col, a)
    L.poly([(cx - 90 * esc, top + 150 * esc), (cx + 90 * esc, top + 150 * esc), (cx + 75 * esc, top + 480 * esc), (cx - 75 * esc, top + 480 * esc)], col, a)
    for s in (-1, 1):
        L.poly([(cx + s * 20 * esc, top + 470 * esc), (cx + s * 70 * esc, top + 470 * esc), (cx + s * 60 * esc, top + 800 * esc), (cx + s * 25 * esc, top + 800 * esc)], col, a)
        L.poly([(cx + s * 90 * esc, top + 160 * esc), (cx + s * 120 * esc, top + 170 * esc), (cx + s * 110 * esc, top + 450 * esc), (cx + s * 85 * esc, top + 440 * esc)], col, a)


def foco(L, q, col, a, t):
    if a <= 0.02: return
    p = 0.6 + 0.4 * np.sin(t * 4); L.circ(q, 34 * p + 10, col, 0.3 * a); L.circ(q, 14, col, a)


# ── E1 ────────────────────────────────────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); ts = tv(sid, "Pero si alguna"); img = fondo(); L = Lapiz()
    for i in range(5):
        q = (180 + 180 * i, 900 + 60 * np.sin(i * 2)); e9.apoptosis(L, q, 44, tramo(t, 0.6 + 0.3 * i, 2.6 + 0.3 * i)) if i != 2 else None
    g = tramo(t, ts + 0.8, Te - 0.8); n = 1 + int(12 * g); rng = np.random.default_rng(1)
    if t >= ts: L.circ((540, 1250), 90 + 160 * g, ROJO, 0.18 * tramo(t, ts + 1.5, ts + 2.2))
    for k in range(n):
        q = (540 + rng.normal(0, 60 * np.sqrt(g)), 1250 + rng.normal(0, 60 * np.sqrt(g))); celula(L, q, 40, (240, 200, 220), 1, k, nucleo=True)
    img = L.sobre(img)
    chip(T, (60, 760), "extraviadas: mueren", TINTA, tramo(t, 0.6, 1.2) * (1 - tramo(t, ts, ts + 0.5)), 30)
    texto(T, (540, 1640), "una sobrevive en el lugar equivocado", 32, ROJO, tramo(t, ts + 0.3, ts + 0.9))
    pie(T, "esquema")
    return img


# ── E2 · línea media ──────────────────────────────────────────────────────────────────────────────────────────
def E2(t, T):
    sid = "E2"; Te = dur(sid); tn = tv(sid, "En niños"); ta = tv(sid, "en adultos"); img = fondo(); L = Lapiz()
    silueta(L, 300, 640, 0.95, (60, 66, 96), tramo(t, 0.3, 0.9)); silueta(L, 780, 520, 1.25, (60, 66, 96), tramo(t, 0.3, 0.9))
    for cx, top, esc in ((300, 640, 0.95), (780, 520, 1.25)):
        L.linea([(cx, top + 20 * esc), (cx, top + 480 * esc)], ORO, 6, tramo(t, 1.0, 2.0) * 0.8)
    an_ = tramo(t, tn, tn + 0.6); aa = tramo(t, ta, ta + 0.6)
    foco(L, (300, 640 + 470 * 0.95), NIÑO, an_, t); foco(L, (300, 640 + 70 * 0.95), NIÑO, an_, t)
    for f in (230, 400, 70): foco(L, (780, 520 + f * 1.25), ADUL, aa, t)
    img = L.sobre(img)
    chip(T, (60, 430), "línea media", ORO, tramo(t, 1.0, 1.6), 34)
    texto(T, (300, 1500), "niños", 34, NIÑO, an_); texto(T, (300, 1550), "sacrococcígea · cráneo", 26, NIÑO, an_)
    texto(T, (780, 1600), "adultos", 34, ADUL, aa); texto(T, (780, 1650), "mediastino · retroperitoneo · cráneo", 26, ADUL, aa)
    pie(T, "esquema anatómico")
    return img


# ── E3 · tipos histológicos ───────────────────────────────────────────────────────────────────────────────────
def E3(t, T):
    sid = "E3"; Te = dur(sid); tt = tv(sid, "son los teratomas"); ty = tv(sid, "tumores del saco"); tsc = tv(sid, "Aquí se incluye")
    t2 = tv(sid, "Los de tipo dos"); tg = tv(sid, "lesión precursora"); tm = tv(sid, "Los tumores germinales mediastínicos")
    ks = [tramo(t, x - 0.4, x + 0.3) for x in (ty, tsc, t2, tg + 1.5, tm)]
    A = cache("terat", _teratoma); B = cache("schiller", _schiller)
    C = fondo(); L = Lapiz(); g = tramo(t, tsc + 0.5, tsc + 2.0)                       # frecuencia y sexo
    silueta(L, 300, 800, 0.7, (240, 150, 190), ks[1]); silueta(L, 780, 800, 0.7, (120, 160, 230), ks[1])
    L.rect(200, 1500, 200 + 200 * 1.0 * g, 1560, (240, 150, 190), ks[1]); L.rect(680, 1500, 680 + 200 * 0.29 * g, 1560, (120, 160, 230), ks[1])
    C = L.sobre(C)
    D = cache("semi", _seminoma); D2 = cache("semi_ihc", lambda: _seminoma(True)); E_ = cache("tub", _tubulo)
    sem = mezcla(D, D2, tramo(t, t2 + 3.0, t2 + 4.0))
    F = fondo(); L = Lapiz(); silueta(L, 540, 620, 1.2, (60, 66, 96), 1); foco(L, (540, 620 + 230 * 1.2), ADUL, 1, t); F = L.sobre(F)
    img = mezcla(mezcla(mezcla(mezcla(mezcla(A, B, ks[0]), C, ks[1]), sem, ks[2]), E_, ks[3]), F, ks[4])
    a0 = 1 - ks[0]
    chip(T, (60, 400), "tipo I · primera infancia", ORO, min(a0, 1) * tramo(t, 0.3, 0.9), 32)
    for txt_, q, ti in (("cartílago", (330, 560), tt + 0.4), ("epitelio escamoso", (780, 560), tt + 0.9), ("glándulas", (360, 1560), tt + 1.4), ("rosetas neurales", (820, 1560), tt + 1.9)):
        texto(T, q, txt_, 28, (30, 20, 50), a0 * tramo(t, ti, ti + 0.5))
    texto(T, (540, 1600), "tumor del saco vitelino · cuerpo de Schiller-Duval", 30, (30, 20, 50), ks[0] * (1 - ks[1]))
    a1 = ks[1] * (1 - ks[2])
    texto(T, (540, 470), "teratoma sacrococcígeo: el tumor más frecuente del recién nacido", 26, TINTA, a1)
    texto(T, (540, 640), "≈ 1 de cada 35 000 nacimientos".replace("≈", "aprox."), 38, ORO, a1)
    texto(T, (300, 1620), "niñas: 3–4 ×", 32, (240, 150, 190), a1 * g); texto(T, (780, 1620), "niños", 32, (120, 160, 230), a1 * g)
    a2 = ks[2] * (1 - ks[3])
    chip(T, (60, 400), "tipo II · desde la adolescencia", ORO, a2, 32)
    texto(T, (540, 1640), "seminoma · H-E → OCT4 (marrón, núcleo)", 30, (30, 20, 50), a2)
    a3 = ks[3] * (1 - ks[4])
    texto(T, (540, 1560), "GCNIS: células OCT4+ en la base del túbulo", 30, (30, 20, 50), a3)
    texto(T, (540, 1620), "mediastínicos de adolescentes y adultos → tipo II", 30, ADUL, ks[4])
    pie(T, "histología e inmunohistoquímica recreadas · esquema" if ks[1] < 0.5 or ks[2] > 0.5 else "esquema · cifras del guion")
    return img


# ── E4 · teoría germinal y discrepancia ──────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tl = tv(sid, "Pero incluso"); k = tramo(t, tl - 0.4, tl + 0.3); img = fondo(); L = Lapiz(); a = 1 - k
    silueta(L, 540, 560, 1.25, (60, 66, 96), a); L.linea([(540, 600), (540, 1160)], ORO, 6, a * 0.7)
    for i, f in enumerate((70, 230, 400, 560)):
        u = tramo(t, 0.8 + 0.5 * i, 2.0 + 0.5 * i); q = (540 + 200 * (1 - u), 560 + f * 1.25)
        celula(L, q, 26, CEL, a, i); L.circ(q, 44, ORO, 0.3 * a * u)
    if k > 0:
        for j, (col, nom) in enumerate(((ORO, "CGP"), ((120, 220, 255), "estría"))):
            x0 = 80 + 480 * j; L.rect(x0, 760, x0 + 440, 1320, (26, 30, 46), k); L.rect(x0, 760, x0 + 20, 1320, col, k)
        for i in range(6): celula(L, (300 + 30 * np.cos(i), 1050 + 50 * np.sin(i * 1.3)), 18, CEL, k, i, nucleo=False)
        L.poly([(780, 900), (850, 1200), (710, 1200)], (120, 220, 255), 0.5 * k)
    img = L.sobre(img)
    chip(T, (60, 400), "teoría de la célula germinal", ORO, a * tramo(t, 0.3, 0.9), 32)
    texto(T, (540, 1500), "detenidas: ni gónada ni eliminación", 30, TINTA, a * tramo(t, 2.5, 3.1))
    texto(T, (540, 700), "teratoma sacrococcígeo: los libros discrepan", 30, TINTA, k)
    texto(T, (300, 1380), "CGP extraviadas", 28, ORO, k); texto(T, (780, 1380), "restos de la estría primitiva", 28, (120, 220, 255), k)
    pie(T, "esquema")
    return img


# ── E5 · alternativas y objeción ─────────────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); tn = tv(sid, "células madre neurales"); th = tv(sid, "poblaciones residentes"); to = tv(sid, "Y hay una objeción")
    k = tramo(t, to - 0.4, to + 0.3); img = fondo(); L = Lapiz(); a = 1 - k
    L.circ((240, 900), 120, (90, 150, 220), a * tramo(t, 0.5, 1.1)); L.circ((240, 900), 40, ORO, a * tramo(t, 1.0, 1.6))      # disco + célula desplazada
    for i in range(7): L.circ((540 + 70 * np.cos(i), 900 + 70 * np.sin(i)), 34, (140, 230, 160), a * tramo(t, tn, tn + 0.6))   # neuroesfera
    L.circ((850, 880), 110, (170, 140, 200), a * tramo(t, th, th + 0.6)); L.circ((850, 1000), 28, (255, 140, 200), a * tramo(t, th + 0.4, th + 1.0))
    if k > 0:
        img = mezcla(img, cache("cerebro", lambda: e3.fluo_base([(elip(540, 1050, 420, 520), 1.2, (60, 110, 255))], seed=44)), k)
    img = L.sobre(img)
    texto(T, (240, 1080), "células madre embrionarias desplazadas", 24, (90, 150, 220), a * tramo(t, 1.0, 1.6))
    texto(T, (540, 1080), "células madre neurales", 24, (140, 230, 160), a * tramo(t, tn, tn + 0.6))
    texto(T, (850, 1080), "hipófisis", 24, (255, 140, 200), a * tramo(t, th, th + 0.6))
    texto(T, (540, 1680), "cerebro fetal humano: CGP no demostradas", 32, ROJO, k)
    pie(T, "esquema · inmunofluorescencia simulada sin señal germinal" if k > 0.5 else "esquema")
    return img


# ── E6 · hipótesis; puente hacia los marcadores ─────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); tp = tv(sid, "Para ponerla a prueba"); img = fondo(); L = Lapiz()
    k = tramo(t, tp, tp + 1.0)
    L.circ((220, 1050), 130, (90, 150, 220), 1); L.circ((220, 1050), 30, ORO, 1)
    img = L.sobre(img); sem = cache("semi_ihc", lambda: _seminoma(True)).crop((340, 850, 740, 1250)).resize((300, 300))
    m = Image.new("L", (300, 300), 0); ImageDraw.Draw(m).ellipse((0, 0, 300, 300), fill=255); img.paste(sem, (710, 900), m)
    L = Lapiz()
    for i in range(9):
        x = 360 + 38 * i; L.rect(x, 1040 - 8, x + 26, 1060 + 8, DAB if i % 2 else (90, 255, 140), k * tramo(t, tp + 0.1 * i, tp + 0.3 + 0.1 * i))
    img = L.sobre(img)
    etiqueta(T, (60, 420), "hipótesis plausible y predominante", ORO, tramo(t, 0.3, 0.9), 32)
    texto(T, (220, 1240), "desarrollo", 30, TINTA, 1); texto(T, (860, 1240), "patología", 30, TINTA, 1)
    texto(T, (540, 1420), "marcadores moleculares", 40, ORO, k)
    pie(T, "esquema · inmunohistoquímica recreada")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
