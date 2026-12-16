"""EP13 «Tumores extragonadales» — escenas E1–E6 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

  E1  una CGP extraviada que sobrevive (semitransparente) · «hipótesis»
  E2  figura corporal translúcida: línea media; sitios por edad (niños: sacrococcígeo, cráneo; adultos: mediastino,
      retroperitoneo, cráneo)
  E3  esquema comparativo tipo I / tipo II; teratoma sacrococcígeo (1 de cada 35 000; 3–4 veces más en niñas); GCNIS
  E4  pantalla dividida: teoría de la célula germinal frente a restos de la estría primitiva (los libros discrepan)
  E5  alternativas (células madre embrionarias desplazadas, neurales, poblaciones hipofisarias) y la objeción
  E6  puente hacia los marcadores moleculares
Uso: python3 scripts/ep13_escenas.py <trabajo> [E1,...] [--prueba]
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

PLAN = json.loads((ROOT / "plans/ep13/ep13_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
PIEL = (200, 170, 190); LM = (160, 210, 255); TUM = (255, 140, 110)


def fondo(): return Image.new("RGB", (W, H), (6, 8, 16))


def cuerpo(L, cx, top, h, a):
    """Silueta humana frontal translúcida (proporciones esquemáticas; altura h)."""
    s = h / 1000.0; c = PIEL
    L.circ((cx, top + 70 * s), 70 * s, c, 0.16 * a, c, 3)                                          # cabeza
    L.linea([(cx, top + 140 * s), (cx, top + 175 * s)], c, 46 * s, 0.16 * a)                       # cuello
    L.d.rounded_rectangle((2 * (cx - 120 * s), 2 * (top + 175 * s), 2 * (cx + 120 * s), 2 * (top + 560 * s)), int(90 * s),
                          fill=c + (int(40 * a),), outline=c + (int(255 * a),), width=6)               # tronco
    for sx in (-1, 1):
        L.linea([(cx + sx * 125 * s, top + 200 * s), (cx + sx * 175 * s, top + 470 * s), (cx + sx * 190 * s, top + 650 * s)], c, 52 * s, 0.16 * a)
        L.linea([(cx + sx * 60 * s, top + 560 * s), (cx + sx * 75 * s, top + 790 * s), (cx + sx * 80 * s, top + 990 * s)], c, 70 * s, 0.16 * a)
    return {"intracraneal": (cx, top + 70 * s), "mediastino": (cx, top + 270 * s), "retroperitoneo": (cx, top + 430 * s),
            "sacrococcigeo": (cx, top + 560 * s), "techo": (cx, top), "pie": (cx, top + 990 * s)}


def sitio(L, q, a, r=22):
    L.circ(q, r * 2.2, TUM, 0.18 * a); L.circ(q, r, TUM, 0.9 * a, (255, 220, 200), 2)


def E1(t, T):
    sid = "E1"; Te = dur(sid); ts = tv(sid, "si alguna sobrevive"); C = e8.Corte(c=(0, 20), z=0.95); img = C.pinta(b.lienzo()); L = Lapiz()
    for i in range(1, 8): e8.cgp(L, e8.ruta_pt(C, i, 0.95), C.z)
    q = C.w(10, -380); e8.cgp(L, q, C.z, 0.25 + 0.4 * tramo(t, ts, ts + 1.0))
    L.circ(q, 40, None, tramo(t, ts, ts + 1.0) * (0.6 + 0.4 * np.sin(t * 3) ** 2), TUM, 3)
    cc.etiqueta_tag(T, L, (60, 250), "hipótesis", tramo(t, ts, ts + 0.6), ORO); img = L.sobre(img)
    texto(T, (60, 1860), "esquema sobre recreación CGI", 24, TINTA, 0.75, "lm")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); tf = Te - 0.3; tl, tn, ta = tv(sid, "en la línea media"), tv(sid, "En niños"), tv(sid, "en adultos")
    img = fondo(); L = Lapiz(); a = tramo(t, 0.3, 1.0)
    n = cuerpo(L, 290, 760, 700, a); A = cuerpo(L, 780, 470, 1000, a)
    al = tramo(t, tl, tl + 0.8) * (0.7 + 0.3 * np.sin(t * 2.5) ** 2)
    for f in (n, A): L.linea([f["techo"], (f["pie"][0], f["sacrococcigeo"][1] + 30)], LM, 6, 0.85 * al)
    for k, s_ in enumerate(("sacrococcigeo", "intracraneal")): sitio(L, n[s_], tramo(t, tn + 0.6 * k, tn + 0.6 * k + 0.5))
    for k, s_ in enumerate(("mediastino", "retroperitoneo", "intracraneal")): sitio(L, A[s_], tramo(t, ta + 0.6 * k, ta + 0.6 * k + 0.5))
    img = L.sobre(img)
    texto(T, (290, 1520), "niños", 32, TINTA, a); texto(T, (780, 1500), "adultos", 32, TINTA, a)
    rotulos(T, Vista(), t, [("línea media", A["techo"], (1020, 380), "rm", tl)], 0.0, tf, an.font(34))
    rotulos(T, Vista(), t, [("sacrococcígeo", n["sacrococcigeo"], (60, 1300), "lm", tn), ("intracraneal", n["intracraneal"], (60, 640), "lm", tn + 0.6)], 0.0, tf, an.font(32))
    rotulos(T, Vista(), t, [("mediastino", A["mediastino"], (1020, 820), "rm", ta), ("retroperitoneo", A["retroperitoneo"], (1020, 990), "rm", ta + 0.6)], 0.0, tf, an.font(32))
    texto(T, (60, 1860), "esquema · silueta y sitios no a escala", 24, TINTA, 0.75, "lm")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); t1, ts, tfq, t2, tg, tm = (tv(sid, x) for x in ("Los de tipo uno", "Aquí se incluye", "su frecuencia", "Los de tipo dos", "neoplasia de células", "Los tumores germinales mediastínicos"))
    img = fondo(); L = Lapiz(); a1, a2 = tramo(t, t1, t1 + 0.6), tramo(t, t2, t2 + 0.6)
    for x, a in ((290, a1), (790, a2)): L.d.rounded_rectangle((2 * (x - 230), 2 * 330, 2 * (x + 230), 2 * 1600), 36, outline=TINTA + (int(140 * a),), width=4)
    img = L.sobre(img)
    texto(T, (290, 400), "tipo I", 40, ORO, a1); texto(T, (790, 400), "tipo II", 40, ORO, a2)
    filas1 = [("primera infancia", t1 + 0.6), ("teratomas", t1 + 1.6), ("tumores del saco vitelino", t1 + 2.2), ("prepuberales", t1 + 2.6),
              ("teratoma sacrococcígeo", ts), ("1 de cada 35 000 nacimientos", tfq + 0.8), ("3–4 veces más en niñas", tfq + 3.5)]
    filas2 = [("desde la adolescencia", t2 + 0.6), ("seminomas", t2 + 1.8), ("carcinomas embrionarios", t2 + 2.4), ("testículo: precursora GCNIS", tg),
              ("mediastínicos de adolescentes", tm + 0.8), ("y adultos", tm + 1.2)]
    for k, (s, tt) in enumerate(filas1): texto(T, (290, 520 + k * 120), s, 28 if k < 5 else 26, TINTA if k != 4 else TUM, tramo(t, tt, tt + 0.5))
    for k, (s, tt) in enumerate(filas2): texto(T, (790, 520 + k * 120), s, 28, TINTA if k != 3 else TUM, tramo(t, tt, tt + 0.5))
    texto(T, (290, 1680), "frecuencia estimada; varía entre poblaciones", 22, TINTA, tramo(t, tfq + 1.5, tfq + 2.1))
    texto(T, (60, 1860), "esquema comparativo · clasificación por edad y origen", 24, TINTA, 0.75, "lm")
    return img


def E4(t, T):
    sid = "E4"; Te = dur(sid); tt_, tl, t1, t2 = tv(sid, "la teoría de la célula germinal"), tv(sid, "Pero incluso los libros"), tv(sid, "uno propone"), tv(sid, "y otro, en restos")
    img = fondo(); L = Lapiz(); L.linea([(540, 300), (540, 1700)], TINTA, 2, 0.4 * tramo(t, tl, tl + 0.6))
    C = e8.Corte((0, 300, 540 if t > tl else W, 1700), (0, 40), 0.6 if t > tl else 0.82); C.pinta(img)
    u = tramo(t, tt_, tt_ + 3.0)
    for i in range(6): e8.cgp(L, e8.ruta_pt(C, i, 0.6 + 0.4 * u), C.z / 0.82 * 0.8)
    q = C.w(10, -300); e8.cgp(L, q, C.z / 0.82 * 0.8, 0.6); L.circ(q, 30, None, u, TUM, 3)
    if t > tl:                                                                                        # disco con estría primitiva (esquema)
        a = tramo(t, t2 - 0.4, t2 + 0.4); L.d.ellipse((2 * 610, 2 * 700, 2 * 1010, 2 * 1300), fill=(196, 150, 170, int(200 * a)), outline=(230, 200, 214, int(255 * a)), width=4)
        L.linea([(810, 1020), (810, 1280)], (120, 70, 110), 14, a); L.circ((810, 1020), 18, (120, 70, 110), a)
        texto(T, (810, 1400), "restos de la estría primitiva", 28, TINTA, a)
        texto(T, (270, 1650), "células germinales extraviadas", 28, TINTA, tramo(t, t1, t1 + 0.6))
        texto(T, (540, 330), "los libros discrepan (teratoma sacrococcígeo)", 30, ORO, tramo(t, tl, tl + 0.6))
    else:
        texto(T, (540, 330), "teoría de la célula germinal", 36, TINTA, tramo(t, tt_, tt_ + 0.6))
    img = L.sobre(img); texto(T, (60, 1860), "esquemas · no a escala", 24, TINTA, 0.75, "lm")
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); tl = [tv(sid, x) for x in ("células madre embrionarias", "células madre neurales", "poblaciones residentes")]; to = tv(sid, "Y hay una objeción")
    img = fondo(); L = Lapiz()
    for k, (nom, tt) in enumerate(zip(("células madre embrionarias desplazadas", "células madre neurales", "poblaciones de la hipófisis (intracraneales)"), tl)):
        y = 560 + k * 300; a = tramo(t, tt, tt + 0.6) * (1 - 0.5 * tramo(t, to, to + 0.6))
        for j in range(3): L.circ((180 + j * 46, y + (j % 2) * 30), 30, (170, 190, 230), 0.85 * a, (220, 230, 255), 2)
        texto(T, (340, y + 15), nom, 30, TINTA, a, "lm")
    img = L.sobre(img); texto(T, (540, 380), "otras explicaciones", 36, TINTA, tramo(t, 0.4, 1.0))
    texto(T, (540, 1520), "objeción: no se han demostrado CGP", 32, ORO, tramo(t, to, to + 0.6))
    texto(T, (540, 1580), "en el cerebro fetal humano", 32, ORO, tramo(t, to, to + 0.6))
    texto(T, (1020, 1860), "esquema", 24, TINTA, 0.75, "rm")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); tm = tv(sid, "los marcadores moleculares"); img = fondo(); L = Lapiz(); a = 1 - tramo(t, tm - 1.0, tm)
    A = cuerpo(L, 540, 420, 1100, a); L.linea([A["techo"], (540, A["sacrococcigeo"][1] + 30)], LM, 6, 0.85 * a)
    cc.etiqueta_tag(T, L, (60, 250), "hipótesis plausible y predominante", tramo(t, 0.4, 1.0) * a, ORO)
    img = L.sobre(img); texto(T, (540, 960), "marcadores moleculares", 40, TINTA, tramo(t, tm, tm + 0.6))
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC; b.HISTO = {"E1"}; b.PIE = {"E1": ""}

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
