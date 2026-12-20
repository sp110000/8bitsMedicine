"""EP15 «El viaje completo» — escenas E1–E6 (1080×1920, 24 fps), estilo EP00–EP05: recapitulación animada con
dibujos nuevos (corte sagital esquemático, epiblasto posterior, inmunofluorescencia simulada de 5mC).

  E1  embrión de cinco semanas y media; el reloj retrocede
  E2  semana 2–3: región posterior, ventana de BMP, trío SOX17 · TFAP2C · BLIMP1; programa somático silenciado
  E3  corte sagital: saco vitelino → intestino posterior (plegamiento) → mesenterio dorsal (señales, según modelos)
      → crestas gonadales (semana 5)
  E4  borrado de metilación e improntas durante el viaje; extraviadas mueren, alguna quizá sobrevive en la línea media
  E5  preguntas abiertas: origen exacto, señales guía, destino de las perdidas
  E6  dos linajes germinales: madre y padre; el comienzo de otra generación
Uso: python3 scripts/ep15_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep14_escenas as e14
import embrion_cs16 as cs16
import ep09_escenas as e9
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, etiqueta, celula, pie, ROJO, CEL)
from ep13_escenas import silueta

NN = "15"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e14.dur; tv = b.tv
GERM = (255, 200, 60); BMP = (90, 200, 255); SOX = (80, 255, 120); TFA = (255, 120, 60); BLI = (200, 120, 255)
EMB = (230, 150, 170); SACO = (250, 210, 120); TUBO = (240, 120, 120); CRESTA = (150, 220, 160); MC = (255, 60, 200)
MADRE = (255, 140, 190); PADRE = (110, 170, 255)


def curva(p0, p1, p2, n=60):
    u = np.linspace(0, 1, n)[:, None]; p0, p1, p2 = map(np.array, (p0, p1, p2))
    return [tuple(x) for x in (1 - u) ** 2 * p0 + 2 * u * (1 - u) * p1 + u ** 2 * p2]


def embrion_c(L, c, s, a, col=EMB):
    """embrión en C (vista lateral) hacia la quinta semana."""
    th = np.linspace(-0.4 * np.pi, 1.25 * np.pi, 70)
    P = [(c[0] + s * 200 * np.cos(x), c[1] + s * 260 * np.sin(x)) for x in th]
    for i, q in enumerate(P): L.circ(q, s * (70 - 40 * abs(i / 70 - 0.35)), col, a)
    L.circ((c[0] + s * 30, c[1] + s * 300), s * 60, SACO, 0.85 * a)                       # saco vitelino
    for k in range(4): L.circ((c[0] - s * (60 + 40 * k), c[1] - s * 120), s * 22, (250, 190, 200), 0.6 * a)


# ── E1 ────────────────────────────────────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); tr = tv(sid, "y recorramos"); img = fondo(); L = Lapiz()
    s = 1.0 + 0.12 * tramo(t, 0, Te); emb = cs16.render(-0.35 + 0.5 * tramo(t, 0, Te), 0.0, (W, H), 430 * s, (540, 930))
    a_ = tramo(t, 0.2, 0.9); emb.putalpha(emb.getchannel("A").point(lambda v: int(v * a_))); img.paste(emb, (0, 0), emb)
    k = tramo(t, tr, Te - 0.4)
    for i in range(12):                                                                   # reloj que retrocede
        ang = -2 * np.pi * i / 12 - 2 * np.pi * k
        L.circ((540 + 120 * np.cos(ang), 1600 + 120 * np.sin(ang)), 8, ORO, k * (0.3 + 0.7 * (i == 0)))
    img = L.sobre(img)
    texto(T, (540, 300), "5,5 semanas", 40, ORO, tramo(t, 0.6, 1.2) * (1 - k))
    texto(T, (540, 1600), f"semana {5.5 - 3 * k:.1f}".replace(".", ","), 34, ORO, k)
    pie(T, cs16.ATRIB)
    return img


# ── E2 · especificación ─────────────────────────────────────────────────────────────────────────────────────
def E2(t, T):
    sid = "E2"; Te = dur(sid); tb = tv(sid, "Necesita la señal"); tt = tv(sid, "el trío"); ts = tv(sid, "y silencia")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.2, 0.8); k = tramo(t, tt - 0.3, tt + 0.5)
    if k < 1:                                                                             # disco embrionario, polo posterior abajo
        for y in range(700, 1300, 34):
            for x in range(80, 1000, 34):
                if ((x - 520) / 420) ** 2 + ((y - 1000) / 230) ** 2 < 1:
                    post = x > 800 and abs(y - 1000) < 110
                    g = tramo(t, tb + 0.8, tb + 2.5) if post else 0
                    col = tuple(int(c1 * (1 - g) + c2 * g) for c1, c2 in zip((120, 130, 170), GERM))
                    L.circ((x, y), 14, col, a * (1 - k))
        ventana = tramo(t, tb, tb + 0.4) * (1 - tramo(t, tb + 3.0, tb + 3.6))
        for j in range(6): L.linea([(1060, 1000 + 50 * (j - 2.5)), (970, 1000 + 35 * (j - 2.5))], BMP, 6, ventana * (1 - k))
    if k > 0:                                                                             # núcleo: trío y genes somáticos
        L.rect(120, 720, 960, 1280, (30, 34, 60), k); L.rect(130, 730, 950, 1270, (44, 52, 90), k)
        for j, col in enumerate((SOX, TFA, BLI)):
            u = tramo(t, tt + 0.4 * j, tt + 1.4 + 0.4 * j); q = (540 + (j - 1) * 160, 760 + 140 * u)
            L.circ(q, 50, col, k * u)
        sil = tramo(t, ts, ts + 1.5)
        for i in range(5): L.rect(300 + 100 * i, 1100, 370 + 100 * i, 1240, (170, 170, 190), k * (1 - 0.8 * sil))
    img = L.sobre(img)
    texto(T, (540, 430), "semana 2–3 · región posterior", 32, ORO, a * (1 - k))
    texto(T, (540, 1400), "BMP · ventana breve de competencia", 30, BMP, tramo(t, tb, tb + 0.5) * (1 - k))
    for j, (nom, col) in enumerate((("SOX17", SOX), ("TFAP2C", TFA), ("BLIMP1", BLI))):
        texto(T, (540 + (j - 1) * 220, 560), nom, 32, col, k * tramo(t, tt + 0.4 * j, tt + 1.0 + 0.4 * j))
    texto(T, (540, 1300), "programa somático", 28, TINTA, k * (1 - 0.6 * tramo(t, ts, ts + 1.5)))
    texto(T, (540, 1400), "silenciado", 34, ROJO, tramo(t, ts + 0.6, ts + 1.2))
    pie(T, "esquema · células humanas")
    return img


# ── E3 · la ruta, corte sagital ───────────────────────────────────────────────────────────────────────────────
RUTA = curva((260, 1380), (300, 1000), (520, 980)) + curva((520, 980), (700, 960), (760, 720)) + curva((760, 720), (800, 600), (840, 560))


def E3(t, T):
    sid = "E3"; Te = dur(sid); tp = tv(sid, "El plegamiento"); tm = tv(sid, "Atraviesan"); tq = tv(sid, "y hacia la quinta")
    img = fondo(); L = Lapiz()
    L.circ((260, 1440), 170, SACO, tramo(t, 0.3, 0.9))                                     # saco vitelino
    L.linea(curva((200, 1000), (520, 1040), (900, 960)), TUBO, 46, tramo(t, tp, tp + 0.8))   # intestino posterior
    L.linea(curva((520, 980), (680, 820), (760, 640)), (200, 160, 200), 30, tramo(t, tm, tm + 0.8))  # mesenterio dorsal
    L.linea(curva((780, 520), (860, 560), (900, 700)), CRESTA, 40, tramo(t, tq - 1.0, tq))     # cresta gonadal
    hitos = [(0.3, 0), (tp + 0.4, 60), (tm + 0.6, 120), (tq + 0.4, 179)]
    pos = 0
    for (t0, i0), (t1, i1) in zip(hitos, hitos[1:]): pos = i0 + (i1 - i0) * tramo(t, t0, t1) if t >= t0 else pos
    pos = int(pos)
    for k in range(6):
        i = max(0, min(179, pos - 6 * k)); q = RUTA[i]; celula(L, (q[0] + 14 * np.sin(k), q[1] + 14 * np.cos(k)), 18, GERM, 1, t + k, nucleo=False)
    if t > tm + 0.3:
        for j in range(5): L.circ((760 + 30 * j, 600 - 25 * j), 10 + 4 * j, BMP, 0.12 * tramo(t, tm + 0.3, tm + 1.0))
    img = L.sobre(img)
    texto(T, (260, 1660), "saco vitelino", 28, SACO, tramo(t, 0.5, 1.1))
    texto(T, (440, 1120), "intestino posterior", 28, TUBO, tramo(t, tp, tp + 0.6))
    texto(T, (540, 760), "mesenterio dorsal", 28, (220, 180, 220), tramo(t, tm, tm + 0.6))
    texto(T, (540, 690), "señales químicas (modelos)", 24, BMP, tramo(t, tm + 1.5, tm + 2.1))
    texto(T, (880, 450), "cresta gonadal · semana 5", 28, CRESTA, tramo(t, tq, tq + 0.6))
    pie(T, "esquema sagital")
    return img


# ── E4 · borrado y extravío ──────────────────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tx = tv(sid, "Las que se extravían"); img = fondo(); L = Lapiz()
    k = tramo(t, tx - 0.3, tx + 0.4); a = 1 - k
    if a > 0.02:
        u = tramo(t, 0.4, tx - 0.5); c = (240 + 600 * u, 1000 - 80 * np.sin(u * 3))
        L.circ(c, 170, (30, 40, 80), a); L.circ(c, 150, (60, 90, 220), a)
        rng = np.random.default_rng(5)
        for j in range(60):
            q = (c[0] + rng.normal(0, 70), c[1] + rng.normal(0, 70))
            if (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2 < 140 ** 2: L.circ(q, 10, MC, a * (1 - u) * (1 if j > 5 else 1 - 0.7 * u))
    if k > 0.02:
        silueta(L, 540, 560, 1.25, (60, 66, 96), k); L.linea([(540, 600), (540, 1160)], ORO, 6, k * 0.6)
        for i, q in enumerate(((330, 760), (760, 820), (300, 1060), (780, 1150))): e9.apoptosis(L, q, 30, tramo(t, tx + 0.5 + 0.3 * i, tx + 1.8 + 0.3 * i))
        s_ = tramo(t, tx + 2.5, tx + 3.2); L.circ((540, 980), 60, GERM, 0.25 * k * s_); celula(L, (540, 980), 26, GERM, k * s_, t)
    img = L.sobre(img)
    texto(T, (540, 520), "5mC: la metilación se borra", 34, MC, a); texto(T, (540, 1300), "y la memoria de las improntas", 28, TINTA, a * tramo(t, 2.0, 2.6))
    texto(T, (540, 1560), "algunas, quizá, sobreviven en la línea media", 28, ORO, tramo(t, tx + 2.5, tx + 3.1))
    pie(T, "inmunofluorescencia simulada · 5mC magenta · DAPI azul" if a > 0.5 else "esquema · hipótesis")
    return img


# ── E5 · preguntas abiertas ──────────────────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); img = fondo(); L = Lapiz()
    temas = (("origen exacto", (270, 900)), ("señales guía", (540, 1150)), ("destino de las perdidas", (810, 900)))
    for i, (nom, q) in enumerate(temas):
        a = tramo(t, 0.5 + 1.2 * i, 1.2 + 1.2 * i); r = 110 + 8 * np.sin(t * 2 + i)
        L.circ(q, r, (40, 50, 80), a); L.circ(q, r - 10, (25, 30, 50), a)
        celula(L, q, 30, GERM, a * 0.4, t + i, nucleo=False)
    img = L.sobre(img)
    for i, (nom, q) in enumerate(temas):
        a = tramo(t, 0.5 + 1.2 * i, 1.2 + 1.2 * i); texto(T, (q[0], q[1] - 10), "?", 120, ORO, a); texto(T, (q[0], q[1] + 150), nom, 26, TINTA, a)
    etiqueta(T, (540, 1500), "preguntas abiertas", ORO, tramo(t, Te - 3.0, Te - 2.4), 36)
    pie(T, "esquema")
    return img


# ── E6 · dos linajes ─────────────────────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); tp = tv(sid, "el otro"); tb = tv(sid, "Sus células"); tm = tv(sid, "Mucho antes"); tf = tv(sid, "Este fue")
    img = fondo(); L = Lapiz(); kf = tramo(t, tf - 0.3, tf + 0.6)
    am = tramo(t, 0.5, 1.2) * (1 - kf); ap = tramo(t, tp, tp + 0.7) * (1 - kf)
    silueta(L, 270, 520, 1.0, (70, 50, 80), am); silueta(L, 810, 520, 1.0, (50, 60, 90), ap)
    g = tramo(t, tb, tm)
    for x0, col, a in ((270, MADRE, am), (810, PADRE, ap)):
        P = curva((x0, 600), (x0 + (540 - x0) * 0.2, 900), (x0, 930)); n = max(2, int(60 * g)); L.linea(P[:n], col, 5, a)
        celula(L, P[n - 1], 22, col, a * tramo(t, tb, tb + 0.5), t)
    if t > tm:
        c = tramo(t, tm, tf)
        for x0, col in ((270, MADRE), (810, PADRE)):
            q = (x0 + (540 - x0) * c, 930 + 600 * c); celula(L, q, 24, col, 1 - kf, t)
        L.circ((540, 1560), 90 * c, GERM, 0.3 * c * (1 - kf))
    if kf > 0:
        P = curva((200, 1500), (540, 600), (880, 1300), 80); n = max(2, int(80 * tramo(t, tf, Te - 0.5)))
        L.linea(P[:n], GERM, 7, kf); celula(L, P[n - 1], 30, GERM, kf, t)
    img = L.sobre(img)
    texto(T, (270, 1400), "linaje materno", 28, MADRE, am); texto(T, (810, 1400), "linaje paterno", 28, PADRE, ap)
    texto(T, (540, 1720), "otra generación", 34, ORO, tramo(t, tm + 1.5, tm + 2.2) * (1 - kf))
    texto(T, (540, 520), "el viaje de las células", 44, ORO, kf); texto(T, (540, 580), "germinales primordiales", 44, ORO, kf)
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
