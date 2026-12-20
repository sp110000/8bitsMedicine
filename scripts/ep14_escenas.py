"""EP14 «Marcadores moleculares» — escenas E1–E6 (1080×1920, 24 fps), estilo EP00–EP05 con más imagen que texto:
inmunohistoquímica (DAB) e inmunofluorescencia recreadas, cariotipo esquemático de i(12p) y pruebas funcionales.

  E1  CGP y células tumorales comparten marcadores (inmunofluorescencia simulada); semejanza ≠ origen
  E2  panel IHQ: SOX17 (seminoma, nuclear), SOX2 y CD30 (carcinoma embrionario, nuclear / membrana);
      CD38 + SOX17 en TCam-2 y hPGCLC: hallazgo experimental
  E3  cromosoma 12 normal frente a isocromosoma 12p; GCNIS sin i(12p) → tumor invasivo con i(12p);
      teratoma / saco vitelino prepuberales: sin GCNIS
  E4  expresión no es función: OCT4/NANOG ≠ pluripotencia; prueba funcional de tres capas; CGP comprometida;
      reprogramación en cultivo (hPGCLC → líneas que dan tres capas); capacidad latente → tumor con tejidos diversos
  E5  sabemos · sospechamos · no sabemos
  E6  puente hacia el viaje completo
Uso: python3 scripts/ep14_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep13_escenas as e13
import ep03_escenas as e3
import ep09_escenas as e9
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, mezcla, etiqueta, celula, pie, ROJO, CEL, cache)
from ep11_escenas import chip, elip
from ep13_escenas import histo, silueta, HEMA, DAB, VIDRIO, XX, YY

NN = "14"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e13.dur; tv = b.tv
OCT = (80, 255, 120); NAN = (255, 80, 200); DAPI = (70, 110, 255); ECTO = (90, 170, 255); MESO = (255, 90, 90); ENDO = (255, 210, 70)


# ── histología IHQ recreada ───────────────────────────────────────────────────────────────────────────────────
def _ihq(seed, tipo):
    """tipo: 'sox17' seminoma núcleos DAB · 'sox2' carcinoma embrionario núcleos DAB · 'cd30' carcinoma membrana DAB."""
    rng = np.random.default_rng(seed)
    im = histo([(np.ones((H, W), np.float32), (240, 236, 240), 0.0, HEMA, 5)], seed=seed); d = ImageDraw.Draw(im)
    if tipo == "sox17":
        P = e3.puntos_en(np.ones((H, W), bool), 420, seed, 40)
        for x, y in P:
            d.ellipse((x - 26, y - 24, x + 26, y + 24), outline=(200, 185, 200), width=2); d.ellipse((x - 11, y - 10, x + 11, y + 10), fill=DAB)
    else:                                                                    # carcinoma embrionario: sábanas apiñadas, pleomorfas
        P = e3.puntos_en(np.ones((H, W), bool), 900, seed, 26)
        for x, y in P:
            rx, ry = rng.uniform(20, 30), rng.uniform(15, 24)
            if tipo == "cd30": d.ellipse((x - rx - 8, y - ry - 8, x + rx + 8, y + ry + 8), outline=(150, 85, 30), width=4)
            d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=(DAB if tipo == "sox2" else (110, 100, 170)))
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=(40, 20, 40))
    return im.filter(ImageFilter.GaussianBlur(0.9))


def _fluo(seed, cols, n=60):
    """inmunofluorescencia simulada: núcleos DAPI con señal(es) superpuestas."""
    rng = np.random.default_rng(seed); im = Image.new("RGB", (W, H), (4, 4, 10)); d = ImageDraw.Draw(im, "RGBA")
    P = e3.puntos_en(np.ones((H, W), bool), n, seed, 120)
    for x, y in P:
        r = rng.uniform(40, 55); d.ellipse((x - r, y - r, x + r, y + r), fill=DAPI + (150,))
        for c in cols: d.ellipse((x - r * 0.9, y - r * 0.9, x + r * 0.9, y + r * 0.9), fill=c + (110,))
    return im.filter(ImageFilter.GaussianBlur(6))


def disco(img, src, c, r):
    sub = src.crop((540 - r, 960 - r, 540 + r, 960 + r)); m = Image.new("L", (2 * r, 2 * r), 0)
    ImageDraw.Draw(m).ellipse((0, 0, 2 * r, 2 * r), fill=255); img.paste(sub, (int(c[0] - r), int(c[1] - r)), m)


def crom(L, x, y, brazo_p, brazo_q, col, a, w=46):
    """cromosoma metafásico: brazos p (arriba) y q (abajo) desde el centrómero en y; dos cromátidas."""
    for dx in (-w * 0.3, w * 0.3):
        L.linea([(x + dx, y - brazo_p), (x + dx, y - 6)], col, int(w * 0.55), a)
        L.linea([(x + dx, y + 6), (x + dx, y + brazo_q)], col, int(w * 0.55), a)
    L.circ((x, y), w * 0.32, (250, 250, 250), a)


# ── E1 ────────────────────────────────────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); tc = tv(sid, "Conocerlo"); ts = tv(sid, "pero exige")
    img = fondo(); A = cache("ep14_cgp", lambda: _fluo(21, [OCT], 40)); B = cache("ep14_tum", lambda: _fluo(22, [OCT, NAN], 90))
    disco(img, A, (300, 1000), int(220 * tramo(t, 0.3, 1.1)) + 1); disco(img, B, (780, 1000), int(220 * tramo(t, 0.8, 1.6)) + 1)
    L = Lapiz(); k = tramo(t, ts, ts + 0.6)
    L.linea([(520, 1000), (560, 1000)], ORO, 8, tramo(t, tc, tc + 0.5) * (1 - k))
    if k > 0: L.linea([(460, 1060), (620, 940)], ROJO, 10, k)
    img = L.sobre(img)
    texto(T, (300, 1290), "CGP", 34, OCT, tramo(t, 0.5, 1.1)); texto(T, (780, 1290), "tumor germinal", 34, NAN, tramo(t, 1.0, 1.6))
    texto(T, (540, 640), "mismo lenguaje molecular", 36, ORO, tramo(t, 1.2, 1.8) * (1 - k))
    texto(T, (540, 640), "semejanza ≠ origen".replace("≠", "no es"), 40, ROJO, k)
    pie(T, "inmunofluorescencia simulada · OCT4 verde · NANOG magenta · DAPI azul")
    return img


# ── E2 · panel diagnóstico ───────────────────────────────────────────────────────────────────────────────────
def E2(t, T):
    sid = "E2"; Te = dur(sid); t1 = tv(sid, "SOX17 ayuda"); t2 = tv(sid, "SOX2 y CD30"); t3 = tv(sid, "siempre interpretados")
    t4 = tv(sid, "CD38 es distinto"); t5 = tv(sid, "pero su utilidad")
    img = fondo(); k4 = tramo(t, t4 - 0.3, t4 + 0.5)
    pan = [("sox17", (300, 760), 0.5, "SOX17 · seminoma"), ("sox2", (780, 760), t2, "SOX2 · c. embrionario"),
           ("cd30", (540, 1280), t2 + 1.2, "CD30 · c. embrionario (membrana)")]
    for tipo, c, ti, nom in pan:
        a = tramo(t, ti, ti + 0.6) * (1 - k4)
        if a > 0.02:
            m = cache("ep14_" + tipo, lambda tipo=tipo: _ihq({"sox17": 31, "sox2": 32, "cd30": 33}[tipo], tipo))
            tmp = img.copy(); disco(tmp, m, c, 210); img = mezcla(img, tmp, a)
            texto(T, (c[0], c[1] + 250), nom, 26, TINTA, a)
    texto(T, (540, 1640), "siempre con la morfología y otros marcadores", 30, ORO, tramo(t, t3, t3 + 0.6) * (1 - k4))
    if k4 > 0:
        F = cache("ep14_tcam", lambda: _fluo(41, [(255, 120, 40), (80, 255, 120)], 70)); tmp = fondo(); disco(tmp, F, (540, 1000), 330)
        img = mezcla(img, tmp, k4)
        texto(T, (540, 560), "TCam-2 · células semejantes a germinales", 32, TINTA, k4)
        texto(T, (540, 1420), "CD38 (naranja) + SOX17 (verde)", 30, TINTA, k4)
        etiqueta(T, (540, 1560), "hallazgo experimental", ROJO, tramo(t, t5, t5 + 0.6), 34)
    pie(T, "inmunohistoquímica e inmunofluorescencia recreadas")
    return img


# ── E3 · i(12p) ──────────────────────────────────────────────────────────────────────────────────────────────
def E3(t, T):
    sid = "E3"; Te = dur(sid); tp = tv(sid, "Se piensa"); tt = tv(sid, "Los teratomas")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0) * (1 - tramo(t, tt - 0.3, tt + 0.4)); kt = tramo(t, tt - 0.3, tt + 0.4)
    crom(L, 220, 900, 90, 230, (200, 200, 230), a)                                      # cr. 12 normal: p corto, q largo
    ki = tramo(t, 1.5, 2.5); crom(L, 420, 900, 140, 140, (255, 170, 60), a * ki)          # i(12p): dos brazos p
    g = tramo(t, tp, tp + 3.0)
    for i, (x, inv) in enumerate(((680, False), (940, True))):
        al = a * tramo(t, 2.5 + 0.6 * i, 3.2 + 0.6 * i)
        L.circ((x, 900), 95, (232, 200, 220), al); L.circ((x, 900), 40, HEMA if not inv else (255, 170, 60), al)
    if g > 0.02: L.linea([(780, 900), (780 + 50 * g, 900)], ORO, 8, a); L.poly([(820 + 10 * g, 880), (850 + 10 * g, 900), (820 + 10 * g, 920)], ORO, a * g)
    img = L.sobre(img)
    if kt > 0:
        tmp = fondo(); disco(tmp, cache("terat", e13._teratoma), (300, 1000), 220); disco(tmp, cache("schiller", e13._schiller), (780, 1000), 220)
        img = mezcla(img, tmp, kt)
    texto(T, (220, 1180), "12 normal", 28, TINTA, a); texto(T, (420, 1180), "i(12p)", 32, (255, 170, 60), a * ki)
    texto(T, (680, 1060), "GCNIS", 28, TINTA, a * tramo(t, 2.5, 3.2)); texto(T, (680, 1100), "sin i(12p)", 24, TINTA, a * tramo(t, 2.5, 3.2))
    texto(T, (940, 1060), "invasivo", 28, (255, 170, 60), a * tramo(t, 3.1, 3.8)); texto(T, (940, 1100), "con i(12p)", 24, (255, 170, 60), a * tramo(t, 3.1, 3.8))
    texto(T, (540, 1400), "la alteración aparecería en la progresión", 30, ORO, a * tramo(t, tp, tp + 0.6))
    texto(T, (540, 640), "prepuberales: teratoma · saco vitelino", 32, TINTA, kt); texto(T, (540, 1320), "no asociados a GCNIS", 36, ROJO, kt)
    pie(T, "esquema · histología recreada" if kt > 0.5 else "esquema de cariotipo")
    return img


# ── E4 · expresión no es función ─────────────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tf = tv(sid, "La pluripotencia se comprueba"); tc = tv(sid, "Las células germinales primordiales están")
    tr = tv(sid, "Sin embargo"); tl = tv(sid, "Esa capacidad latente")
    img = fondo(); L = Lapiz()
    s1 = 1 - tramo(t, tf - 0.3, tf + 0.3); s2 = tramo(t, tf - 0.3, tf + 0.3) * (1 - tramo(t, tc - 0.3, tc + 0.3))
    s3 = tramo(t, tc - 0.3, tc + 0.3) * (1 - tramo(t, tl - 0.3, tl + 0.3)); s4 = tramo(t, tl - 0.3, tl + 0.3)
    if s1 > 0.02:                                                                            # célula con OCT4/NANOG
        L.circ((540, 1000), 210, (20, 40, 30), s1); L.circ((540, 1000), 150, OCT, 0.6 * s1); L.circ((540, 1000), 90, NAN, 0.6 * s1)
    def tres(c, a, g):
        L.circ(c, 60, ORO, a)
        for j, col in enumerate((ECTO, MESO, ENDO)):
            ang = -np.pi / 2 + (j - 1) * 0.9; q = (c[0] + 230 * g * np.cos(ang + np.pi), c[1] - 230 * g * np.sin(ang + np.pi) * -1)
            q = (c[0] + (j - 1) * 220 * g, c[1] + 260 * g); L.linea([c, q], col, 5, a * g); L.circ(q, 55, col, a * g)
    if s2 > 0.02: tres((540, 820), s2, tramo(t, tf + 0.5, tf + 2.0))
    if s3 > 0.02:                                                                            # CGP comprometida  vs  cultivo
        L.circ((260, 800), 60, ORO, s3); L.linea([(260, 870), (260, 1060)], ORO, 6, s3); L.circ((260, 1120), 55, (255, 230, 180), s3)
        g = tramo(t, tr + 1.0, tr + 3.5); L.rect(600, 680, 960, 1400, (20, 26, 40), s3 * tramo(t, tr, tr + 0.5))
        if t > tr: tres((780, 820), s3, g)
    img = L.sobre(img)
    if s4 > 0.02: tmp = fondo(); disco(tmp, cache("terat", e13._teratoma), (540, 1000), 330); img = mezcla(img, tmp, s4)
    texto(T, (540, 1300), "OCT4 + NANOG", 34, OCT, s1); texto(T, (540, 640), "expresión no es función", 40, ORO, s1)
    texto(T, (540, 600), "prueba funcional: tres capas germinales", 32, ORO, s2)
    for j, (nom, col) in enumerate((("ectodermo", ECTO), ("mesodermo", MESO), ("endodermo", ENDO))):
        texto(T, (320 + 220 * j, 1170), nom, 24, col, s2 * tramo(t, tf + 1.5, tf + 2.2))
    texto(T, (260, 1220), "CGP: destino comprometido", 26, TINTA, s3)
    texto(T, (780, 1460), "en cultivo: reprogramadas", 26, TINTA, s3 * tramo(t, tr, tr + 0.6))
    texto(T, (540, 600), "capacidad latente → tejidos diversos", 34, ORO, s4)
    pie(T, "esquema" if s4 < 0.5 else "esquema · histología recreada (teratoma)")
    return img


# ── E5 · sabemos / sospechamos / no sabemos ────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); t2 = tv(sid, "Sospechamos"); t3 = tv(sid, "Y todavía")
    img = fondo(); L = Lapiz(); a1 = tramo(t, 0.3, 0.9); a2 = tramo(t, t2, t2 + 0.6); a3 = tramo(t, t3, t3 + 0.6)
    silueta(L, 200, 700, 0.8, (60, 66, 96), a1); L.linea([(200, 720), (200, 1080)], ORO, 6, a1)
    celula(L, (540, 900), 70, CEL, a2, t); L.linea([(540, 990), (540, 1080)], ORO, 5, a2); L.circ((540, 1120), 40, ROJO, a2 * 0.8)
    for i in range(5):
        q = (790 + 60 * (i % 3), 860 + 70 * (i // 3))
        if i == 4: celula(L, (880, 1060), 40, (240, 200, 220), a3, t)
        else: e9.apoptosis(L, q, 26, tramo(t, t3 + 0.3 * i, t3 + 1.5 + 0.3 * i))
    img = L.sobre(img)
    texto(T, (200, 1300), "sabemos", 34, (120, 230, 140), a1); texto(T, (200, 1350), "ruta y línea media", 24, TINTA, a1)
    texto(T, (540, 1300), "sospechamos", 34, ORO, a2); texto(T, (540, 1350), "células extraviadas", 24, TINTA, a2)
    texto(T, (860, 1300), "no sabemos", 34, ROJO, a3); texto(T, (860, 1350), "por qué escapan", 24, TINTA, a3)
    pie(T, "esquema")
    return img


# ── E6 · el viaje completo ──────────────────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); img = fondo(); L = Lapiz()
    th = np.linspace(0, 1, 60); P = [(300 + 480 * u, 1400 - 700 * u + 180 * np.sin(u * 6)) for u in th]
    g = tramo(t, 0.4, Te - 0.6); n = max(2, int(60 * g)); L.linea(P[:n], ORO, 6, 0.8)
    L.circ(P[0], 50, (90, 150, 220), 0.9); L.circ(P[-1], 70, (230, 150, 190), tramo(t, Te - 1.5, Te - 0.8))
    celula(L, P[n - 1], 34, OCT, 1, t)
    img = L.sobre(img)
    texto(T, (300, 1500), "saco vitelino", 28, TINTA, 1); texto(T, (780, 600), "gónada", 28, TINTA, tramo(t, Te - 1.5, Te - 0.8))
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
