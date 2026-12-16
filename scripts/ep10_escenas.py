"""EP10 «Colonización gonadal» — escenas E1–E7 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

  E1  corte 3D de EP06: llegada a la región gonadal (5.ª semana) e invasión de las crestas (6.ª) → acercamiento a la cresta
  E2  cresta gonadal 3D (fijo SDF) con y sin CGP: epitelio celómico y mesénquima; ratón sin CGP; ovario sin folículos
  E3  cresta con CGP activando genes germinales tardíos; gónada indiferenciada hasta la 7.ª semana
  E4  decisión meiótica (esquema de células y señales): fuera de la gónada → meiosis (ratón); Sertoli y CYP26B1 degradan
      ácido retinoico; sin receptores, STRA8 se activa igualmente; ovario humano en cultivo; «en estudio»
  E5  pantalla dividida: ovario (ovogonias en meiosis desde el 3.er mes; máximo hacia el 5.º) · testículo (reposo)
  E6  plano de transición (sin cartela)
  E7  regreso en el tiempo y descenso de escala hasta el ADN de una CGP
Uso: python3 scripts/ep10_escenas.py <trabajo> [E1,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep02_escenas as b
_COMP, _DUR = b.componer, b.dur                     # ep05 sustituye componer y dur al importarse: se restauran
import ep05_escenas as e5
import ep08_escenas as e8
b.componer, b.dur = _COMP, _DUR
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, Lapiz, texto, tramo, rotulos, an
import cap01_comun as cc

PLAN = json.loads((ROOT / "plans/ep10/ep10_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
Corte, cgp, ruta_pt = e8.Corte, e8.cgp, e8.ruta_pt
SC = cc.spec("projects/bysp/ep10/produccion/S_cresta_cgp.shot.json"); SS = cc.spec("projects/bysp/ep10/produccion/S_cresta_sin.shot.json")
PEACH = (242, 180, 140); SERT = (120, 160, 200); AR = (255, 214, 90); ENZ = (236, 120, 200)


def cresta(sp, z=1.0, c=(540, 960)):
    return b.vista_img(cc.plano3d(sp, 0), Vista(c, z), fondo=BG)


def E1(t, T):
    sid = "E1"; Te = dur(sid); t6 = tv(sid, "durante la sexta"); tz = t6 - 0.2
    if t < tz + 1.0:
        C = Corte(c=(0, 60), z=0.82 * (1 + 1.4 * tramo(t, tz - 1.6, tz + 1.0))); img = C.pinta(b.lienzo()); L = Lapiz()
        for i in range(10): cgp(L, ruta_pt(C, i, 0.55 + 0.45 * tramo(t, 0.4, tz)), C.z / 0.82 * 0.8)
        img = L.sobre(img)
    if t > tz:
        A = cc.anclas3d(SC, 0.0); k = tramo(t, tz, tz + 1.0); cr = cresta(SC, 1.0 + 0.06 * tramo(t, tz, Te))
        img = cr if k >= 1 else Image.blend(img, cr, k)
        rotulos(T, Vista(), t, [("cresta gonadal", A["cresta_gonadal"], (1020, 520), "rm")], tz + 0.8, Te - 0.3, an.font(36))
    L = Lapiz(); cc.etiqueta_tag(T, L, (60, 250), "5.ª semana", tramo(t, 0.4, 1.0) * (1 - tramo(t, t6 - 0.4, t6)))
    cc.etiqueta_tag(T, L, (60, 250), "6.ª semana", tramo(t, t6, t6 + 0.5)); img = L.sobre(img)
    texto(T, (60, 1860), "recreación CGI · geometría esquemática", 24, TINTA, 0.75, "lm")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); tf = Te - 0.3; tr, tl, td = tv(sid, "en ratones se desarrolla"), tv(sid, "Los libros de texto"), tv(sid, "Lo demostrado")
    A = cc.anclas3d(SC, 0.0); img = cresta(SC)
    if t > tr - 0.4:                                                                                 # comparación: con / sin CGP
        img = b.lienzo(); a = cresta(SC, 1.0).resize((540, 960), Image.LANCZOS); s_ = cresta(SS, 1.0).resize((540, 960), Image.LANCZOS)
        img.paste(a, (0, 480)); img.paste(s_, (540, 480)); k = tramo(t, tr - 0.4, tr + 0.4)
        img = Image.blend(cresta(SC), img, k)
        texto(T, (270, 440), "con CGP", 32, TINTA, k); texto(T, (810, 440), "sin CGP", 32, TINTA, k)
        L = Lapiz(); cc.etiqueta_tag(T, L, (60, 250), "modelo: ratón", k)
        texto(T, (540, 1560), "la cresta se forma igualmente", 30, TINTA, k * (1 - tramo(t, td - 0.4, td)))
        texto(T, (540, 1560), "sin CGP, el ovario no forma folículos y degenera", 30, TINTA, tramo(t, td, td + 0.6))
        cc.etiqueta_tag(T, L, (60, 330), "descrito en libros de texto", tramo(t, tl, tl + 0.6) * (1 - tramo(t, td - 0.4, td)), ORO)
        cc.etiqueta_tag(T, L, (60, 330), "demostrado en ratón", tramo(t, td, td + 0.6), cc.VERDE); img = L.sobre(img)
    else:
        rotulos(T, Vista(), t, [("epitelio celómico", A["epitelio_celomico"], (60, 1500), "lm", tv(sid, "a partir del epitelio")),
                                ("mesénquima", A["cresta_gonadal"], (1020, 1500), "rm", tv(sid, "y del tejido"))], 0.0, tr - 0.5, an.font(34))
    texto(T, (60, 1860), "recreación CGI · geometría esquemática", 24, TINTA, 0.75, "lm")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); tf = Te - 0.3; tg, t7 = tv(sid, "activan genes"), tv(sid, "hasta la séptima")
    img = cresta(SC, 1.0 + 0.05 * tramo(t, 0, Te)); A = cc.anclas3d(SC, 0.0); L = Lapiz()
    from studio.worlds.trunk_section import PGC_SITES
    _, P, _w = e8.e6._proy(SC); ag = tramo(t, tg, tg + 0.8) * (0.6 + 0.4 * np.sin(t * 4) ** 2)
    for x, y in PGC_SITES["5.5"][:4]:
        q = P([x, y, e8.HZ]); q = (q[0] * W / SC["size"][0], q[1] * H / SC["size"][1]); q = Vista((540, 960), 1.0 + 0.05 * tramo(t, 0, Te)).s(q)
        L.circ(q, 34, (255, 232, 140), 0.25 * ag); L.circ(q, 34, None, ag, (255, 232, 140), 3)
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("genes germinales tardíos", A["cgp_cresta"], (1020, 520), "rm", tg + 0.3)], 0.0, t7 - 0.2, an.font(34))
    rotulos(T, Vista(), t, [("gónada indiferenciada", A["cresta_gonadal"], (60, 1500), "lm", t7)], 0.0, tf, an.font(36))
    texto(T, (540, 380), "hasta la 7.ª semana: ¿ovario o testículo?", 32, TINTA, tramo(t, t7 + 0.4, t7 + 1.0))
    texto(T, (60, 1860), "recreación CGI · amarillo: actividad génica (convención)", 24, TINTA, 0.75, "lm")
    return img


def _celula(L, c, r, col, a=1.0, nuc=(150, 110, 190)):
    L.circ(tuple(c), r, col, 0.92 * a, tuple(min(255, v + 30) for v in col), 4); L.circ(tuple(c), r * 0.45, nuc, 0.85 * a)


def _meiosis(L, c, r, a):
    """Cromosomas condensándose en el núcleo (icono de entrada en meiosis)."""
    for k in range(4):
        an_ = k * 0.8 + 0.3; p = np.array(c) + np.array((np.cos(an_), np.sin(an_))) * r * 0.18
        L.linea([tuple(p - (r * 0.12, r * 0.1)), tuple(p + (r * 0.12, r * 0.1))], (255, 236, 160), 7, a)


def E4(t, T):
    sid = "E4"; Te = dur(sid); tf = Te - 0.3
    tq, tf_, ts, tc, tp, th, te = (tv(sid, x) for x in ("En el ratón", "En el testículo", "su enzima CYP26B1", "Se pensaba", "pero en ratones sin",
                                                         "En ovarios fetales humanos", "Su papel exacto"))
    img = Image.new("RGB", (W, H), (8, 10, 20)); L = Lapiz(); ph = 0 if t < tf_ - 0.3 else 1 if t < tp - 0.3 else 2 if t < th - 0.3 else 3
    if ph == 0:                                                                                       # fuera de la gónada: meiosis (XX o XY)
        a = tramo(t, tq, tq + 0.6)
        for k, x in enumerate((330, 750)):
            _celula(L, (x, 960), 150, PEACH, a); _meiosis(L, (x, 960), 150, tramo(t, tq + 1.5, tq + 2.5))
            texto(T, (x, 1180), ("XX", "XY")[k], 34, TINTA, a)
        texto(T, (540, 700), "fuera de la gónada", 34, TINTA, a)
    elif ph == 1:                                                                                     # Sertoli + CYP26B1 degrada AR
        a = tramo(t, tf_ - 0.3, tf_ + 0.3); _celula(L, (330, 960), 230, SERT, a, (90, 110, 150)); _celula(L, (760, 960), 140, PEACH, a)
        rng = np.random.default_rng(1); ad = tramo(t, ts, ts + 6.0)
        for k in range(16):
            p = np.array((rng.uniform(560, 1000), rng.uniform(640, 1300))); vivo = rng.uniform() > ad
            if vivo: L.poly([tuple(p + (0, -12)), tuple(p + (11, 8)), tuple(p + (-11, 8))], AR, 0.9 * a)
            else: L.circ(tuple(p), 4, (140, 130, 90), 0.6 * a)
        for k in range(6):
            an_ = -0.6 + k * 0.24; q = np.array((330, 960)) + 232 * np.array((np.cos(an_), np.sin(an_))); L.circ(tuple(q), 11, ENZ, ad)
        texto(T, (330, 1250), "célula de Sertoli", 32, TINTA, a); texto(T, (760, 1170), "célula germinal", 30, TINTA, a)
        rotulos(T, Vista(), t, [("CYP26B1", (562, 960), (1020, 470), "rm", ts)], 0.0, tp - 0.3, an.font(34))
        rotulos(T, Vista(), t, [("ácido retinoico", (900, 760), (1020, 560), "rm", ts + 0.6)], 0.0, tp - 0.3, an.font(34))
    elif ph == 2:                                                                                     # sin receptores: STRA8 igualmente
        a = tramo(t, tp - 0.3, tp + 0.3); _celula(L, (540, 960), 220, PEACH, a)
        g = tramo(t, tp + 2.0, tp + 2.8) * (0.6 + 0.4 * np.sin(t * 4) ** 2); L.circ((540, 960), 112, None, g, (255, 232, 140), 6)
        L.circ((540, 960), 140, (255, 232, 140), 0.12 * g)
        _meiosis(L, (540, 960), 220, tramo(t, tp + 3.0, tp + 3.8))
        texto(T, (540, 640), "sin receptores de ácido retinoico", 32, TINTA, a)
        rotulos(T, Vista(), t, [("STRA8", (560, 940), (1020, 1400), "rm", tp + 2.0)], 0.0, th - 0.3, an.font(36))
    else:                                                                                             # ovario humano en cultivo
        im = cc.placa_cultivo(t - th, seed=11, n=14, v=6.0); img = im; a = tramo(t, th - 0.3, th + 0.3)
        cc.etiqueta_tag(T, L, (60, 1590), "ovario fetal humano · in vitro", a)
        texto(T, (540, 1700), "el ácido retinoico estimula, pero no basta", 30, TINTA, tramo(t, th + 1.5, th + 2.1))
        cc.etiqueta_tag(T, L, (60, 330), "en estudio", tramo(t, te, te + 0.6), ORO)
    cc.etiqueta_tag(T, L, (60, 250), "modelo: ratón", tramo(t, tq, tq + 0.6) * (1 - tramo(t, th - 0.6, th - 0.3)))
    img = L.sobre(img); texto(T, (60, 1860), "esquema · células y moléculas no a escala", 24, TINTA, 0.75, "lm")
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); tt = tv(sid, "En el testículo"); t3, t5 = tv(sid, "a partir del tercer mes"), tv(sid, "hacia el quinto mes")
    img = b.lienzo(); L = Lapiz(); L.linea([(540, 300), (540, 1700)], TINTA, 2, 0.4)
    texto(T, (270, 330), "ovario", 36, TINTA, tramo(t, 0.4, 1.0)); texto(T, (810, 330), "testículo", 36, TINTA, tramo(t, tt - 0.4, tt + 0.2))
    rng = np.random.default_rng(3); nmax = 18; n = int(4 + (nmax - 4) * tramo(t, t3, t5 + 0.6))
    for k in range(n):
        p = (rng.uniform(90, 450), rng.uniform(520, 1250)); _celula(L, p, 30, PEACH)
        if k % 3 == 0: _meiosis(L, p, 30, tramo(t, t3, t3 + 1.0))
    for k in range(9):
        p = (rng.uniform(630, 990), rng.uniform(520, 1250)); _celula(L, p, 30, PEACH, tramo(t, tt - 0.4, tt + 0.2) * (0.8 + 0.1 * np.sin(t)))
    L.linea([(90, 1500), (450, 1500)], TINTA, 2, 0.6); xs = np.linspace(90, 450, 40); u = tramo(t, t3, t5 + 0.6)
    ys = 1500 - 160 * np.exp(-((np.linspace(1, 9, 40) - 5) / 2.2) ** 2)
    L.linea([(x, y) for x, y in zip(xs[: max(2, int(40 * u))], ys[: max(2, int(40 * u))])], ORO, 4, 0.9 * tramo(t, t3, t3 + 0.5))
    texto(T, (270, 1550), "meses 1–9 · máximo hacia el 5.º (curva ilustrativa)", 22, TINTA, tramo(t, t5, t5 + 0.6))
    img = L.sobre(img)
    texto(T, (270, 1300), "ovogonias: meiosis desde el 3.er mes", 26, TINTA, tramo(t, t3, t3 + 0.6))
    texto(T, (810, 1300), "reposo durante la vida fetal", 26, TINTA, tramo(t, tt + 0.6, tt + 1.2))
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); img = cresta(SC, 1.06 + 0.05 * tramo(t, 0, Te))
    return Image.blend(img, b.lienzo(), 0.55 * tramo(t, 0.5, Te))


def E7(t, T):
    sid = "E7"; Te = dur(sid); tv_, ta = tv(sid, "debemos volver"), tv(sid, "hasta su ADN")
    if t < ta - 0.6:
        A = cc.anclas3d(SC, 0.0); q = np.array(A["cgp_cresta"]); u = tramo(t, tv_ - 1.0, ta - 0.6)
        img = b.vista_img(cresta(SC), Vista(tuple(np.array((540, 960)) + (q - (540, 960)) * u), 1.0 + 5.0 * u ** 2)).filter(ImageFilter.GaussianBlur(4 * u))
        L = Lapiz(); fl = tramo(t, tv_ - 0.4, tv_ + 0.4) * (1 - tramo(t, ta - 1.0, ta - 0.6))
        texto(T, (540, 380), "unas semanas atrás", 34, TINTA, fl); img = L.sobre(img)
    else:
        img = Image.new("RGB", (W, H), (6, 8, 16)); L = Lapiz(); a = tramo(t, ta - 0.6, ta + 0.4)
        e5.helice(L, 60, 1020, 960, a, 0.4 * t); img = L.sobre(img)
        rotulos(T, Vista(), t, [("ADN", (700, 930), (1020, 640), "rm", ta)], 0.0, Te - 0.3, an.font(38))
    texto(T, (60, 1860), "recreación · escalas no proporcionales", 24, TINTA, 0.75, "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC; b.HISTO = {"E1", "E2", "E3", "E6"}; b.PIE = {k: "" for k in b.HISTO}


if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
