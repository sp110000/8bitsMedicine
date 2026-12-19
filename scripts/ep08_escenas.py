"""EP08 «Seguir las señales» — escenas E1–E7 (1080×1920, 24 fps), estilo EP00–EP05: una imagen por oración del guion
canónico, sincronizada con la voz A.

  E1  gradiente químico (densidad de ligando) y célula que extiende su prolongación hacia la concentración alta
  E2  CXCL12 (ligando, dorado) y CXCR4 (receptor, azul); corte de ratón con tejidos dorsales y mesonefros que lo expresan;
      experimento de CXCL12 uniforme (salen pero se dispersan en la línea media); ratón y pez cebra sin ligando/receptor
  E3  células humanas semejantes a germinales: mucho CXCR4; CXCL12 enciende genes de migración y supervivencia (in vitro)
  E4  KIT y KITLG (factor de células madre); epitelio del intestino posterior y ruta migratoria; propuesto, no demostrado
  E5  WNT5A → ROR2; sin WNT5A las células quedan retenidas en el intestino posterior (ratón)
  E6  controversia: células a lo largo de fibras simpáticas (≥ 6 semanas); en primates y ratón los nervios llegan después
  E7  la célula que se aparta de las señales queda expuesta
Uso: python3 scripts/ep08_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep07_escenas as e7
from ep07_escenas import (b, W, H, ORO, TINTA, Vista, Lapiz, texto, tramo, Camara, rotulos, cache, an, vista_img,
                          fondo, mezcla, titulo, etiqueta, celula, pie, FONDO, ROJO, VERDE)

NN = "08"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e7.dur; tv = b.tv
LIG = (255, 200, 80); REC = (90, 150, 255); KITC = (120, 230, 170); WNTC = (240, 130, 200); NERV = (250, 250, 180)
CEL = (240, 214, 230)                                   # célula germinal (clara) para que el ligando dorado contraste


def gradiente(L, a, x_alto=1000, n=420, seed=1, uniforme=False, y0=520, y1=1700):
    rng = np.random.default_rng(seed)
    for _ in range(n):
        x = rng.uniform(0, W) if uniforme else W * (1 - np.sqrt(rng.uniform(0, 1)))
        x = x if uniforme else (x if x_alto > 540 else W - x)
        L.circ((x if x_alto > 540 else x, rng.uniform(y0, y1)), 4, LIG, 0.8 * a)


def receptor(L, q, ang, col, a, s=1.0):
    """Receptor en Y anclado en la membrana (q), apuntando hacia fuera (ang)."""
    d = np.array([np.cos(ang), np.sin(ang)]); n = np.array([-d[1], d[0]]); q = np.array(q, float)
    p = q + d * 18 * s; L.linea([tuple(q - d * 6 * s), tuple(p)], col, 5 * s, a)
    L.linea([tuple(p), tuple(p + (d + n * 0.7) * 14 * s)], col, 5 * s, a); L.linea([tuple(p), tuple(p + (d - n * 0.7) * 14 * s)], col, 5 * s, a)


def celula_rec(L, q, r, a, col_rec, n=10, unidos=0.0, t=0.0, prolong=None):
    celula(L, q, r, CEL, a, t, prolong)
    for i in range(n):
        ang = 2 * np.pi * i / n + 0.2; m = (q[0] + r * np.cos(ang), q[1] + r * np.sin(ang)); receptor(L, m, ang, col_rec, a)
        if i < unidos * n: L.circ((m[0] + 40 * np.cos(ang), m[1] + 40 * np.sin(ang)), 8, LIG, a)


def _transv(): return b._transversal()
def S(k): return b.R2(k)


def corte(t, z=1.0, c=(540, 960)):
    v = Vista(c, z); return vista_img(cache("transv8", _transv), v, fondo=(246, 238, 242)), v


def cgp(L, q, a, r=11):
    L.circ(q, r * 1.5, REC, 0.25 * a); L.circ(q, r, CEL, a, (60, 80, 160), 2)


# ── E1 · quimiotaxis ──────────────────────────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); tq = tv(sid, "Este proceso"); img = fondo(); L = Lapiz()
    gradiente(L, tramo(t, 0.4, 1.4))
    u = tramo(t, tq - 0.5, Te - 0.6); celula(L, (260 + 300 * u, 1100), 70, CEL, 1, t * 2, [(0.0, 0.25 + 0.4 * tramo(t, 1.5, 2.5))])
    L.rect(80, 1760, 1000, 1772, LIG, 0.3); L.poly([(1000, 1750), (1030, 1766), (1000, 1782)], LIG, 0.8)
    img = L.sobre(img)
    titulo(T, "leer un gradiente", tramo(t, 0.3, 0.9) * (1 - tramo(t, tq - 0.4, tq)))
    titulo(T, "quimiotaxis", tramo(t, tq, tq + 0.5))
    texto(T, (60, 450), "movimiento dirigido por una señal química", 32, TINTA, tramo(t, tq + 0.6, tq + 1.2), "lm")
    texto(T, (80, 1730), "baja", 28, TINTA, tramo(t, 1, 1.6), "lm"); texto(T, (1000, 1730), "alta concentración", 28, LIG, tramo(t, 1, 1.6), "rm")
    pie(T, "esquema · moléculas aumentadas · colores convencionales")
    return img


# ── E2 · CXCL12 / CXCR4 ───────────────────────────────────────────────────────────────────────────────────────
def E2(t, T):
    sid = "E2"; Te = dur(sid); tr = tv(sid, "En el ratón"); tu = tv(sid, "Cuando se añade"); tk = tv(sid, "En ratones y peces")
    k1, k2, k3 = tramo(t, tr - 0.4, tr + 0.3), tramo(t, tu - 0.4, tu + 0.3), tramo(t, tk - 0.4, tk + 0.3)
    # 1) ligando y receptor
    A = fondo(); L = Lapiz(); gradiente(L, 1.0, n=200); celula_rec(L, (540, 1100), 150, 1.0, REC, 14, tramo(t, 1.5, tr - 0.8), t); A = L.sobre(A)
    # 2) corte del ratón: tejidos dorsales y mesonefros (CXCL12) · CGP con CXCR4
    B, v = corte(t, 1.5, (540, 900)); L = Lapiz()
    for k, r in (("mesonefros", 90), ("aorta", 70), ("notocorda", 60)):
        for q in ([S(k), S(k) * (-1, 1) + (W, 0)] if k == "mesonefros" else [S(k)]): L.circ(v.s(q), r, LIG, 0.35 * k2 if False else 0.35)
    for i in range(7): cgp(L, v.s(S("intestino") + ((i - 3) * 16, -40 + 10 * (i % 2))), 1.0)
    B = L.sobre(B)
    # 3) CXCL12 uniforme en cultivo de intestino: salen y se dispersan
    C = fondo(); L = Lapiz()
    for j, (nom, unif) in enumerate((("gradiente normal", False), ("CXCL12 uniforme", True))):
        x0 = 60 + 500 * j; L.rect(x0, 720, x0 + 460, 1500, (26, 30, 46), 1)
        gx = np.random.default_rng(j); [L.circ((x0 + gx.uniform(10, 450), gx.uniform(730, 1490)), 3, LIG, 0.7) for _ in range(150 if unif else 0)]
        if not unif:
            for yy in range(730, 1490, 14):
                for xx in (x0 + 40, x0 + 420): L.circ((xx + gx.normal(0, 14), yy), 3, LIG, 0.7)
        L.circ((x0 + 230, 1350), 60, (200, 150, 130), 0.9)                                         # intestino
        u = tramo(t, tu + 1.0, tk - 0.8)
        for i in range(8):
            fin = (x0 + 230 + gx.normal(0, 90), 1000 + gx.normal(0, 140)) if unif else (x0 + (60 if i % 2 else 400), 820 + 20 * i)
            q = (x0 + 230 + (fin[0] - x0 - 230) * u, 1350 + (fin[1] - 1350) * u); cgp(L, q, 1.0, 10)
        texto(T, (x0 + 230, 690), nom, 30, TINTA, k2 * (1 - k3))
        texto(T, (x0 + 230, 1530), "dirigidas a las crestas" if not unif else "dispersas: sin dirección", 28, VERDE if not unif else ROJO, k2 * (1 - k3) * tramo(t, tu + 2.5, tu + 3.0))
    C = L.sobre(C)
    # 4) sin ligando o sin receptor
    D = fondo(); L = Lapiz()
    for j, nom in enumerate(("ratón", "pez cebra")):
        x0 = 60 + 500 * j; L.rect(x0, 800, x0 + 460, 1450, (26, 30, 46), 1); L.circ((x0 + 230, 950), 70, (200, 160, 150), 0.9)
        rng = np.random.default_rng(7 + j)
        for i in range(9): cgp(L, (x0 + 230 + rng.normal(0, 120), 1180 + rng.normal(0, 110)), 1.0, 10)
        texto(T, (x0 + 230, 770), nom, 32, TINTA, k3); texto(T, (x0 + 230, 1060), "gónada", 26, TINTA, k3)
    texto(T, (540, 1520), "sin CXCL12 o sin CXCR4: migración alterada", 32, ROJO, k3)
    D = L.sobre(D)
    img = mezcla(mezcla(mezcla(A, B, k1), C, k2), D, k3)
    a1 = 1 - k1
    titulo(T, "CXCL12 y CXCR4", a1 * tramo(t, 0.3, 0.9))
    texto(T, (60, 1500), "CXCL12 · quimiocina (ligando)", 32, LIG, a1 * tramo(t, 0.8, 1.4), "lm"); texto(T, (60, 1560), "CXCR4 · su receptor", 32, REC, a1 * tramo(t, 1.4, 2.0), "lm")
    if 0 < k1 and k2 < 1:
        a = k1 * (1 - k2); titulo(T, "en el ratón", a)
        texto(T, (60, 1500), "CXCL12: tejidos dorsales y mesonefros (dorado)", 30, LIG, a, "lm"); texto(T, (60, 1560), "CXCR4: células germinales", 30, REC, a, "lm")
        pie(T, "recreación histológica · corte transversal · expresión esquemática")
    titulo(T, "experimento en cultivo", k2 * (1 - k3)); titulo(T, "sin ligando o sin receptor", k3)
    if k3 > 0: texto(T, (540, 1580), "esquema cualitativo", 26, TINTA, k3 * 0.8)
    if k1 <= 0 or k2 >= 1: pie(T, "esquema · moléculas aumentadas · colores convencionales")
    return img


# ── E3 · células humanas ──────────────────────────────────────────────────────────────────────────────────────
def E3(t, T):
    sid = "E3"; Te = dur(sid); ti = tv(sid, "Las células humanas"); te_ = tv(sid, "al exponerlas"); tev = tv(sid, "Es una evidencia")
    img = fondo(); L = Lapiz(); a = tramo(t, ti - 0.2, ti + 0.6)
    celula_rec(L, (540, 1050), 220, a, REC, 26, tramo(t, te_, te_ + 1.2), t)
    g = tramo(t, te_ + 1.4, te_ + 2.2)
    for i, (nom, y) in enumerate((("migración", 980), ("supervivencia", 1080))):
        L.rect(380, y - 22, 700, y + 22, VERDE, a * (0.25 + 0.6 * g))
    img = L.sobre(img)
    titulo(T, "¿y en el ser humano?", tramo(t, 0.2, 0.8))
    texto(T, (60, 450), "células humanas semejantes a germinales", 32, TINTA, a, "lm")
    texto(T, (60, 510), "mucho CXCR4 en su membrana", 32, REC, tramo(t, ti + 1.5, ti + 2.1), "lm")
    for nom, y in (("genes de migración", 980), ("genes de supervivencia", 1080)): texto(T, (540, y), nom, 28, (20, 30, 20), g)
    texto(T, (60, 1450), "+ CXCL12", 34, LIG, tramo(t, te_, te_ + 0.5), "lm")
    etiqueta(T, (60, 1600), "evidencia sólida · modelos celulares (in vitro)", TINTA, tramo(t, tev, tev + 0.6), 30)
    pie(T, "esquema · in vitro · moléculas aumentadas")
    return img


# ── E4 · KIT / KITLG ──────────────────────────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); th = tv(sid, "En embriones humanos"); tf_ = tv(sid, "Su función"); k = tramo(t, th - 0.4, th + 0.3)
    A = fondo(); L = Lapiz(); celula(L, (540, 1050), 180, CEL, 1, t)
    for i in range(12):
        ang = 2 * np.pi * i / 12; m = (540 + 180 * np.cos(ang), 1050 + 180 * np.sin(ang)); receptor(L, m, ang, KITC, 1, 1.3)
        if t > 2.5: L.circ((m[0] + 52 * np.cos(ang), m[1] + 52 * np.sin(ang)), 11, LIG, tramo(t, 2.5 + 0.1 * i, 3 + 0.1 * i))
    A = L.sobre(A)
    B, v = corte(t); L = Lapiz()
    L.circ(v.s(S("intestino")), 72, LIG, 0.45 * k)                                                   # epitelio del intestino posterior
    for u in np.linspace(0, 1, 14):
        q = S("intestino") + (S("cresta_d") - S("intestino")) * u + (0, -60 * np.sin(np.pi * u)); L.circ(v.s(q), 14, LIG, 0.45 * tramo(t, th + 1.5 + u, th + 2 + u))
    B = L.sobre(B); img = mezcla(A, B, k)
    titulo(T, "segundo eje: KIT", (1 - k) * tramo(t, 0.2, 0.8))
    texto(T, (60, 1450), "KIT · receptor de la membrana", 32, KITC, (1 - k) * tramo(t, 0.6, 1.2), "lm")
    texto(T, (60, 1510), "KITLG · ligando (factor de células madre)", 32, LIG, (1 - k) * tramo(t, 2.5, 3.1), "lm")
    titulo(T, "embriones humanos", k)
    texto(T, (60, 1550), "KITLG: epitelio del intestino posterior y ruta migratoria", 30, LIG, k, "lm")
    etiqueta(T, (60, 1660), "función quimiotáctica: propuesta, no demostrada", ORO, tramo(t, tf_, tf_ + 0.6), 30)
    pie(T, "recreación histológica · expresión esquemática" if k > 0.5 else "esquema · moléculas aumentadas")
    return img


# ── E5 · WNT5A / ROR2 ─────────────────────────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); ts = tv(sid, "sin WNT5A"); k = tramo(t, ts - 0.4, ts + 0.3)
    A = fondo(); L = Lapiz(); celula(L, (540, 1050), 180, CEL, 1, t)
    for i in range(10):
        ang = 2 * np.pi * i / 10 + 0.3; m = (540 + 180 * np.cos(ang), 1050 + 180 * np.sin(ang)); receptor(L, m, ang, WNTC, 1, 1.3)
        L.circ((m[0] + 52 * np.cos(ang), m[1] + 52 * np.sin(ang)), 11, (255, 170, 220), tramo(t, 1.5 + 0.1 * i, 2 + 0.1 * i))
    A = L.sobre(A)
    B, v = corte(t, 2.0, tuple(S("intestino") + (0, -60))); L = Lapiz()
    for i in range(9): cgp(L, v.s(S("intestino") + (np.cos(i * 0.7) * 50, np.sin(i * 0.7) * 50)), 1.0, 20)
    B = L.sobre(B); img = mezcla(A, B, k)
    titulo(T, "tercer eje (ratón): WNT5A", (1 - k) * tramo(t, 0.2, 0.8))
    texto(T, (60, 1450), "WNT5A · ligando", 32, (255, 170, 220), (1 - k) * tramo(t, 1.4, 2.0), "lm")
    texto(T, (60, 1510), "ROR2 · receptor", 32, WNTC, (1 - k) * tramo(t, 0.6, 1.2), "lm")
    titulo(T, "sin WNT5A", k); texto(T, (60, 1550), "retenidas en el intestino posterior", 32, ROJO, k, "lm")
    pie(T, "recreación histológica · ratón · esquema cualitativo" if k > 0.5 else "esquema · moléculas aumentadas")
    return img


# ── E6 · controversia de los nervios ──────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); th = tv(sid, "En embriones humanos"); tp = tv(sid, "se propuso"); ts = tv(sid, "Sin embargo"); ta = tv(sid, "La pregunta")
    k = tramo(t, ts - 0.4, ts + 0.3); A = fondo(); L = Lapiz()
    for j in range(5):                                                                               # fibras simpáticas
        y = 700 + 200 * j; pts = [(x, y + 40 * np.sin(x / 140 + j)) for x in range(40, 1060, 20)]
        L.linea(pts, NERV, 5, 0.75 * tramo(t, th, th + 0.8))
        for i in range(3):
            x = 200 + 300 * i + 40 * j; cgp(L, (x, y + 40 * np.sin(x / 140 + j) - 16), tramo(t, th + 1.0, th + 1.6), 12)
    A = L.sobre(A)
    B = fondo(); L = Lapiz()
    for j, (nom, nerv_x) in enumerate((("ratón", 760), ("otros primates", 800))):
        y = 900 + 300 * j; L.linea([(120, y), (980, y)], TINTA, 3, k)
        L.rect(120, y - 60, 520, y - 30, REC, k); L.rect(nerv_x, y - 20, 980, y + 10, NERV, k * tramo(t, ts + 1.5, ts + 2.2))
        texto(T, (120, y - 100), nom, 32, TINTA, k, "lm")
    texto(T, (120, 1500), "células germinales", 28, REC, k, "lm"); texto(T, (980, 1500), "nervios: llegan después", 28, NERV, k * tramo(t, ts + 1.5, ts + 2.2), "rm")
    B = L.sobre(B); img = mezcla(A, B, k)
    etiqueta(T, (60, 380), "CONTROVERSIA", ORO, tramo(t, 0.2, 0.8), 36)
    texto(T, (60, 470), "humano, desde la 6.ª semana: CGP junto a fibras simpáticas", 30, TINTA, (1 - k) * tramo(t, th, th + 0.6), "lm")
    texto(T, (60, 1700), "¿los nervios las guían?", 34, NERV, (1 - k) * tramo(t, tp, tp + 0.6), "lm")
    texto(T, (540, 1650), "esquema cualitativo del orden de llegada", 26, TINTA, k * 0.8)
    etiqueta(T, (60, 1740), "pregunta abierta", ORO, tramo(t, ta, ta + 0.6), 34)
    pie(T, "esquema · fibras nerviosas en color claro convencional")
    return img


# ── E7 · fuera de las señales ─────────────────────────────────────────────────────────────────────────────────
def E7(t, T):
    sid = "E7"; Te = dur(sid); tq = tv(sid, "la célula que se aparta"); img = fondo(); L = Lapiz()
    for i in range(6): cgp(L, (200 + 120 * i + 30 * t, 900 + 10 * np.sin(i + t)), 1.0, 16)
    L.linea([(60, 900), (1020, 900)], LIG, 40, 0.15)
    u = tramo(t, tq, Te - 0.5); q = (400 + 120 * u, 900 + 600 * u)
    L.circ(q, 60, ROJO, 0.25 * u); celula(L, q, 30, CEL, 1 - 0.3 * u, t * 2)
    img = L.sobre(img)
    titulo(T, "seguir las señales", tramo(t, 0.2, 0.8)); texto(T, (60, 840), "ruta de señales", 28, LIG, tramo(t, 0.5, 1.0), "lm")
    texto(T, (1020, 1560), "fuera de la ruta: expuesta", 32, ROJO, tramo(t, tq + 1.0, tq + 1.6), "rm")
    texto(T, (60, 1710), "próximo episodio: la supervivencia", 28, TINTA, tramo(t, Te - 2.0, Te - 1.4), "lm")
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
