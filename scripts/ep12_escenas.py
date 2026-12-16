"""EP12 «Impronta genómica» — escenas E1–E6 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

Convención de color declarada en pantalla: magenta = copia materna, cian = copia paterna; dorado = metilación.
  E1  par de homólogos: expresión monoalélica controlada por regiones de control (ICR) metiladas de forma distinta
  E2  esquema generacional: borrar y reescribir según el sexo de quien formará los gametos
  E3  contador: 22 ICR → 6 con > 20 % a las 5,5 semanas; hacia la 7.ª casi todas borradas (excepciones IGF2R, PEG10)
  E4  línea temporal masculina: remetilación desde el 2.º trimestre; espermatozoide alrededor del 87 %
  E5  cariotipo estilizado: deleción 15q11-q13 (Prader-Willi paterna / Angelman materna); 11p15 (Beckwith-Wiedemann)
  E6  flexibilidad y riesgo: una célula extraviada (hipótesis)
Uso: python3 scripts/ep12_escenas.py <trabajo> [E1,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep02_escenas as b
import ep08_escenas as e8
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, Lapiz, texto, tramo, rotulos, an
import cap01_comun as cc

PLAN = json.loads((ROOT / "plans/ep12/ep12_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
MAT, PAT, METIL = (236, 120, 200), (120, 200, 235), (255, 214, 90)
PIE_COL = "esquema · magenta: copia materna; cian: copia paterna; dorado: metilación (convención)"


def fondo(): return Image.new("RGB", (W, H), (6, 8, 16))


def cromosoma(L, x, y0, y1, col, a, w=70, cen=0.4):
    yc = y0 + (y1 - y0) * cen
    L.linea([(x, y0 + w / 2), (x, yc - w * 0.35)], col, w, a); L.linea([(x, yc + w * 0.35), (x, y1 - w / 2)], col, w, a)
    L.circ((x, y0 + w / 2), w / 2, col, a); L.circ((x, y1 - w / 2), w / 2, col, a); L.circ((x, yc), w * 0.32, col, a)


def icr(L, x, y, metil, a, w=70):
    L.rect(x - w / 2 - 4, y - 18, x + w / 2 + 4, y + 18, (40, 40, 56), 0.9 * a)
    for k in range(4):
        if metil > (k + 0.5) / 4: L.circ((x - w / 2 + 10 + k * 17, y - 26), 8, METIL, a)


def E1(t, T):
    sid = "E1"; Te = dur(sid); tf = Te - 0.3; tg, ti, tc = tv(sid, "Pero en un grupo"), tv(sid, "impronta genómica"), tv(sid, "regiones de control")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0)
    cromosoma(L, 380, 520, 1460, MAT, a); cromosoma(L, 700, 520, 1460, PAT, a)
    ac = tramo(t, tc, tc + 0.6); icr(L, 380, 1100, 1.0 * ac, a); icr(L, 700, 1100, 0.0, a)
    ag = tramo(t, tg, tg + 0.8)
    L.circ((700, 1180), 30, (255, 240, 160), ag * (0.6 + 0.4 * np.sin(t * 4) ** 2)); L.linea([(380 - 40, 1180), (380 + 40, 1180)], (150, 150, 160), 6, ag)
    img = L.sobre(img)
    texto(T, (380, 470), "alelo materno", 30, MAT, a); texto(T, (700, 470), "alelo paterno", 30, PAT, a)
    texto(T, (540, 330), "impronta genómica", 40, TINTA, tramo(t, ti, ti + 0.6))
    rotulos(T, Vista(), t, [("ICR", (380, 1100), (60, 1250), "lm", tc + 0.3)], 0.0, tf, an.font(36))
    texto(T, (850, 1180), "se expresa", 28, (255, 240, 160), ag, "lm"); texto(T, (230, 1180), "silenciada", 28, (170, 170, 180), ag, "rm")
    texto(T, (60, 1860), PIE_COL, 22, TINTA, 0.75, "lm")
    return img


def par(L, x, y, cm, cp, a, s=0.45):
    cromosoma(L, x - 40 * s * 2, y - 220 * s, y + 220 * s, cm, a, 70 * s); cromosoma(L, x + 40 * s * 2, y - 220 * s, y + 220 * s, cp, a, 70 * s)


def E2(t, T):
    sid = "E2"; Te = dur(sid); tm, tv_, tsol = tv(sid, "Una mujer"), tv(sid, "En el varón"), tv(sid, "La única solución")
    img = fondo(); L = Lapiz(); a = tramo(t, tm - 0.3, tm + 0.4)
    L.circ((540, 520), 90, None, a, TINTA, 4); texto(T, (540, 520), "mujer", 30, TINTA, a)
    par(L, 540, 760, MAT, PAT, a)
    borr = tramo(t, tsol + 0.5, tsol + 2.5); re = tramo(t, tsol + 2.5, tsol + 4.5)
    for k, x in enumerate((240, 440, 640, 840)):                                                      # óvulos
        y = 1250; L.circ((x, y), 80, (242, 200, 170), 0.25 * a, (242, 200, 170), 3)
        cp = tuple(int(c1 * (1 - re) + c2 * re) for c1, c2 in zip(tuple(int(v * (1 - borr) + 150 * borr) for v in PAT), MAT))
        cm = tuple(int(v * (1 - borr) + 150 * borr + (m - 150) * re) for v, m in zip(MAT, MAT))
        par(L, x, y, cm, cp, tramo(t, tm + 2.0, tm + 2.8), 0.22)
        L.linea([(540, 900), (x, y - 100)], TINTA, 2, 0.4 * tramo(t, tm + 2.0, tm + 2.8))
    img = L.sobre(img)
    texto(T, (540, 1450), "todos sus óvulos: improntas maternas", 30, TINTA, tramo(t, tm + 2.4, tm + 3.0))
    texto(T, (540, 1560), "en el varón, a la inversa", 28, TINTA, tramo(t, tv_, tv_ + 0.6))
    texto(T, (300, 1680), "borrado", 36, ORO, tramo(t, tsol + 0.5, tsol + 1.1)); texto(T, (780, 1680), "reescritura", 36, ORO, tramo(t, tsol + 2.5, tsol + 3.1))
    texto(T, (60, 1860), PIE_COL, 22, TINTA, 0.75, "lm")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); t55, t7, th = tv(sid, "A las cinco semanas"), tv(sid, "Hacia la séptima"), tv(sid, "En humanos, por tanto")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0); seis = {1, 4, 8, 12, 15, 19}; exc = {4: "IGF2R", 15: "PEG10"}
    for k in range(22):
        x = 150 + (k % 6) * 156; y = 560 + (k // 6) * 190
        on = 1.0 if t < t55 else (1.0 if k in seis else 1 - tramo(t, t55, t55 + 1.0))
        if t > t7 and k in seis and k not in exc: on = 1 - tramo(t, t7, t7 + 1.0)
        L.rect(x - 60, y - 60, x + 60, y + 60, (40, 44, 60), 0.9 * a); L.rect(x - 60, y + 60 - 120 * on, x + 60, y + 60, METIL, 0.85 * a * max(on, 0.0))
        if k in exc: texto(T, (x, y + 90), exc[k], 26, TINTA, tramo(t, t7 + 0.6, t7 + 1.2))
    img = L.sobre(img)
    texto(T, (540, 330), "22 regiones de control (ICR)", 36, TINTA, a)
    texto(T, (540, 1400), "5,5 semanas: solo 6 con más del 20 % de metilación", 30, TINTA, tramo(t, t55 + 0.5, t55 + 1.1) * (1 - tramo(t, t7 - 0.3, t7)))
    texto(T, (540, 1400), "7.ª semana: casi todas borradas", 30, TINTA, tramo(t, t7, t7 + 0.6))
    texto(T, (540, 1500), "antes que en el ratón", 30, ORO, tramo(t, th, th + 0.6))
    L2 = Lapiz(); cc.etiqueta_tag(T, L2, (60, 250), "embriones humanos", tramo(t, 0.6, 1.2)); img = L2.sobre(img)
    texto(T, (60, 1860), "datos: Tang et al. 2015 (Cell) · altura dorada: metilación (ilustrativa)", 22, TINTA, 0.75, "lm")
    return img


def E4(t, T):
    sid = "E4"; Te = dur(sid); tm, te = tv(sid, "la remetilación se observa"), tv(sid, "el espermatozoide maduro")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0); X0, X1, Y0 = 120, 960, 1300
    L.linea([(X0, Y0), (X1, Y0)], TINTA, 3, 0.7 * a)
    for k, nom in enumerate(("1.er trim.", "2.º trim.", "3.er trim.", "adulto")):
        x = X0 + (X1 - X0) * (k + 0.5) / 4; texto(T, (x, Y0 + 44), nom, 26, TINTA, a)
    u = tramo(t, tm, te + 1.0); xs = np.linspace(X0, X1, 60); ys = []
    for x in xs:
        f = (x - X0) / (X1 - X0); m = 0.05 if f < 0.25 else 0.05 + 0.82 * min(1, (f - 0.25) / 0.6); ys.append(Y0 - m * 700)
    n = max(2, int(60 * max(tramo(t, tm - 1.0, tm), u)))
    L.linea([(x, y) for x, y in zip(xs[:n], ys[:n])], PAT, 5, 0.95 * a)
    img = L.sobre(img)
    texto(T, (540, 330), "línea masculina", 36, TINTA, a); texto(T, (540, 420), "remetilación", 34, ORO, tramo(t, tm, tm + 0.6))
    texto(T, (X1, Y0 - 0.87 * 700 - 40), "espermatozoide: alrededor del 87 %", 28, PAT, tramo(t, te, te + 0.6), "rm")
    texto(T, (60, 1860), "esquema · forma de la curva ilustrativa; valor final del guion", 22, TINTA, 0.75, "lm")
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); tf = Te - 0.3; tp, ta, tb = tv(sid, "síndrome de Prader-Willi"), tv(sid, "el síndrome de Angelman"), tv(sid, "Las alteraciones de la región")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0)
    for k, (x, col, borrar_t) in enumerate(((300, PAT, tp), (500, MAT, ta))):
        cromosoma(L, x, 520, 1200, col, a, 64, 0.18); hole = tramo(t, borrar_t - 0.6, borrar_t)
        L.rect(x - 40, 690, x + 40, 760, (6, 8, 16), hole)
    cromosoma(L, 780, 520, 1300, MAT, tramo(t, tb - 0.6, tb), 64, 0.3); cromosoma(L, 900, 520, 1300, PAT, tramo(t, tb - 0.6, tb), 64, 0.3)
    L.circ((840, 560), 70, None, tramo(t, tb, tb + 0.6), ORO, 4)
    img = L.sobre(img)
    texto(T, (400, 460), "cromosoma 15", 30, TINTA, a); texto(T, (840, 460), "cromosoma 11", 30, TINTA, tramo(t, tb - 0.6, tb))
    rotulos(T, Vista(), t, [("15q11-q13", (300, 725), (60, 1330), "lm", tp - 1.5)], 0.0, tf, an.font(32))
    texto(T, (300, 1430), "deleción paterna → Prader-Willi", 28, PAT, tramo(t, tp, tp + 0.6), "mm")
    texto(T, (500, 1500), "deleción materna → Angelman", 28, MAT, tramo(t, ta, ta + 0.6), "mm")
    texto(T, (840, 1400), "11p15 →", 28, ORO, tramo(t, tb, tb + 0.6)); texto(T, (840, 1450), "Beckwith-Wiedemann", 28, ORO, tramo(t, tb, tb + 0.6))
    texto(T, (60, 1860), "cariotipo estilizado · magenta: copia materna; cian: paterna", 22, TINTA, 0.75, "lm")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); tr = tv(sid, "se ha propuesto"); C = e8.Corte(); img = C.pinta(b.lienzo()); L = Lapiz()
    for i in range(1, 9): e8.cgp(L, e8.ruta_pt(C, i, 0.8), C.z)
    u = tramo(t, tr, Te - 0.4); q = np.array(C.w(0, 0)) + np.array((10, 240)) * u; e8.cgp(L, tuple(q), C.z)
    cc.etiqueta_tag(T, L, (60, 250), "hipótesis", tramo(t, tr, tr + 0.6), ORO); img = L.sobre(img)
    texto(T, (60, 1860), "esquema sobre recreación CGI", 24, TINTA, 0.75, "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC; b.HISTO = {"E6"}; b.PIE = {"E6": ""}

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
