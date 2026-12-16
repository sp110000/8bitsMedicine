"""EP07 «Motilidad celular» — escenas E1–E6 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

  E1  plegamiento (esquema sagital de EP06): las CGP viajan como pasajeras → «transporte pasivo»
  E2  plano 3D SDF: la CGP atraviesa la membrana basal (fase «salida»); reposo; «membrana basal», «hipótesis»
  E3  plano 3D SDF de seguimiento (16 s): migración ameboide en el mesénquima → esquema de adhesión (integrinas beta 1,
      laminina, tenascina) con ciclos de unión; «modelo: ratón»
  E4  cultivo visto desde arriba: células humanas semejantes a las germinales con estelas (recreación, in vitro)
  E5  línea temporal: pasivo → activo
  E6  la célula se detiene ante una bifurcación (último fotograma del plano 3D + dos caminos de luz)
Uso: python3 scripts/ep07_escenas.py <trabajo> [E1,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep06_escenas as e6
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, Lapiz, texto, tramo, rotulos, an
import cap01_comun as cc

PLAN = json.loads((ROOT / "plans/ep07/ep07_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
S2 = cc.spec("projects/bysp/ep07/produccion/E2_salida.shot.json"); S3 = cc.spec("projects/bysp/ep07/produccion/E3_ameboide.shot.json")
V = Vista()


def E1(t, T):
    sid = "E1"; Te = dur(sid); tp = tv(sid, "Durante el plegamiento"); f = 0.08 + 0.92 * tramo(t, 0.6, Te - 1.6)
    img, L, q = e6.plegado(t, T, f, tramo(t, 0.6, Te - 1.6)); img = L.sobre(img); tf = Te - 0.3
    rotulos(T, V, t, [("transporte pasivo", q["cgp"], (1020, 560), "rm", tp)], 0.6, tf, an.font(36))
    rotulos(T, V, t, [("esquema", (1000, 330), (1020, 330), "rm")], 0.5, tf, an.font(30))
    img = b.panel(img, (60, 1300, 1020, 1800), b.emb3d(10 + 2.3 * (f - 0.08) / 0.92), tramo(t, 0.6, 1.2), T, "recreación 3D · CS10 → CS12")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); ta = tv(sid, "deben atravesar") - 1.0; n = cc.nfot(S2)
    i = int(np.clip((t - ta) * 24, 0, n - 1)); img = cc.plano3d(S2, i)
    tend = ta + n / 24
    if t > tend:                                                                               # reposo: acercamiento lento 2D
        z = 1 + 0.10 * tramo(t, tend, Te); img = b.vista_img(img, Vista((540, 1000), z))
    A = cc.anclas3d(S2, min(t - ta, n / 24 - 0.01) if t > ta else 0.0); tf = Te - 0.3
    L = Lapiz(); cc.etiqueta_tag(T, L, (60, 300), "hipótesis", tramo(t, tv(sid, "Es una hipótesis"), tv(sid, "Es una hipótesis") + 0.6), ORO)
    cc.etiqueta_tag(T, L, (60, 380), "tipo transición epitelio-mesénquima", tramo(t, tv(sid, "semejante a la transición"), tv(sid, "semejante a la transición") + 0.6) *
                    (1 - tramo(t, tv(sid, "Es una hipótesis") - 0.4, tv(sid, "Es una hipótesis"))))
    img = L.sobre(img)
    if t > tend and "membrana_basal" in A:
        rotulos(T, V, t, [("membrana basal", A["membrana_basal"], (1020, 1300), "rm")], tend, tf, an.font(36))
    texto(T, (60, 1860), "recreación CGI · forma, trayectoria y tiempos ilustrativos", 24, TINTA, 0.75, "lm")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); n = cc.nfot(S3); ti = tv(sid, "Las integrinas") - 0.6; tf = Te - 0.3
    if t < ti + 0.8:
        img = cc.plano3d(S3, int(t * 24)); A = cc.anclas3d(S3, min(t, n / 24 - 0.01))
        rotulos(T, V, t, [("pseudópodos", A["protrusion"], (1020, 520), "rm", tv(sid, "emiten prolongaciones"))], 0.0, ti, an.font(36))
        rotulos(T, V, t, [("matriz extracelular", A["matriz_extracelular"], (60, 1500), "lm", tv(sid, "matriz extracelular"))], 0.0, ti, an.font(36))
    if t > ti:
        tl, tt = tv(sid, "como la laminina"), tv(sid, "o la tenascina")
        sch, pos = cc.integrinas(t - ti, tramo(t, tl, tl + 0.6), tramo(t, tt, tt + 0.6)); k = tramo(t, ti, ti + 0.8)
        img = sch if t >= ti + 0.8 else Image.blend(img, sch, k)
        rotulos(T, V, t, [("integrina beta 1", pos[3], (1020, 470), "rm")], ti + 0.6, tf, an.font(36))
        rotulos(T, V, t, [("matriz extracelular", (540, 1240), (60, 1050), "lm")], ti + 1.0, tf, an.font(32))
        rotulos(T, V, t, [("laminina", (240, 1450), (60, 1700), "lm", tl)], 0.0, tf, an.font(34))
        rotulos(T, V, t, [("tenascina", (900, 1580), (1020, 1720), "rm", tt)], 0.0, tf, an.font(34))
        L = Lapiz(); tr = tv(sid, "En el ratón")
        cc.etiqueta_tag(T, L, (60, 300), "modelo: ratón", tramo(t, tr, tr + 0.6) * (1 - tramo(t, tl - 0.6, tl)), cc.GRIS)
        cc.etiqueta_tag(T, L, (60, 300), "propuestos", tramo(t, tl, tl + 0.6), cc.GRIS)
        img = L.sobre(img); texto(T, (60, 1860), "esquema · moléculas no a escala", 24, TINTA, 0.75 * k, "lm")
    else:
        texto(T, (60, 1860), "recreación CGI · locomoción ameboide descrita en ratón; tiempo acelerado", 24, TINTA, 0.75, "lm")
    return img


def E4(t, T):
    sid = "E4"; Te = dur(sid); img = cc.placa_cultivo(t, seed=7); L = Lapiz(); tf = Te - 0.3
    cc.etiqueta_tag(T, L, (60, 250), "modelo celular humano", tramo(t, 0.6, 1.2)); cc.etiqueta_tag(T, L, (60, 1590), "in vitro", tramo(t, 1.0, 1.6))
    img = L.sobre(img); texto(T, (60, 1860), "recreación · cultivo sobre matriz de membrana basal; trayectorias ilustrativas", 24, TINTA, 0.75, "lm")
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); tp, ta = tv(sid, "primero, transporte pasivo"), tv(sid, "después, desplazamiento activo")
    img = b.lienzo(); L = Lapiz()
    cc.linea_tiempo(L, T, tramo(t, 0.4, 1.0), [(0.0, 0.45, "pasivo", (130, 160, 210), tramo(t, tp, tp + 0.6)),
                                                (0.5, 1.0, "activo", ORO, tramo(t, ta, ta + 0.6))])
    u = tramo(t, tp, ta + 1.2); x = 110 + 860 * u
    if tramo(t, tp, tp + 0.3) > 0: L.circ((x, 960), 18, (242, 180, 140), 0.95, (255, 230, 200), 3)
    texto(T, (540, 1120), "plegamiento", 30, TINTA, 0.8 * tramo(t, tp, tp + 0.6), "mm")
    texto(T, (760, 1120), "mesénquima", 30, TINTA, 0.8 * tramo(t, ta, ta + 0.6), "mm")
    img = L.sobre(img); texto(T, (1020, 1860), "esquema", 26, TINTA, 0.75, "rm")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); img = cc.plano3d(S3, cc.nfot(S3) - 1); A = cc.anclas3d(S3, cc.nfot(S3) / 24 - 0.01); L = Lapiz()
    c = np.array(A["centro"]); u = tramo(t, tv(sid, "necesita orientarse") - 0.8, Te - 0.8)
    for s in (-1, 1): cc.polilinea(L, [c + (60, 0), c + (220, 0), c + (420, s * 260), c + (520, s * 420)], u, (205, 232, 255), cabeza=False, ancho=0.6)
    img = L.sobre(img); texto(T, (60, 1860), "recreación CGI · caminos ilustrativos", 24, TINTA, 0.75, "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6}
b.ESC = ESC; b.HISTO = set(); b.PIE = {}

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
