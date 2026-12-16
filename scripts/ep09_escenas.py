"""EP09 «Supervivencia y apoptosis» — escenas E1–E7 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

Sin render 3D nuevo: corte transversal 3D de EP06 (fijo) + esquemas 2D.
  E1  población de CGP en la ruta con su entorno · «nicho»
  E2  KITLG soluble y de membrana (ratón): nicho móvil que acompaña a la CGP
  E3  célula que se desvía a la línea media, pierde KITLG y entra en apoptosis (BAX); NANOS3 en las que migran bien
  E4  célula humana semejante a la germinal (in vitro): CXCL12 → genes antiapoptóticos
  E5  relojes paralelos de división: humano unos 6 días · ratón unas 12 horas
  E6  balanza proliferación / apoptosis; «supuesto en humanos»
  E7  las que siguen la ruta llegan a la cresta
Uso: python3 scripts/ep09_escenas.py <trabajo> [E1,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep08_escenas as e8
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, Lapiz, texto, tramo, rotulos, an
import cap01_comun as cc

PLAN = json.loads((ROOT / "plans/ep09/ep09_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
Corte, cgp, ruta_pt, KITC, SEN = e8.Corte, e8.cgp, e8.ruta_pt, e8.KITC, e8.SEN
PEACH = (242, 180, 140); SOMA = (196, 150, 170); MUERTE = (120, 110, 120)


def E1(t, T):
    sid = "E1"; Te = dur(sid); C = Corte(c=(0, 60), z=0.9); img = C.pinta(b.lienzo()); L = Lapiz()
    for i in range(12):
        q = ruta_pt(C, i, 0.25 + 0.4 * ((i * 0.29) % 1) + 0.15 * tramo(t, 0, Te)); cgp(L, q, C.z)
        L.circ(q, 44 * C.z, KITC, 0.10 * tramo(t, 1.0, 2.0))
    img = L.sobre(img); tn = tv(sid, "de su entorno")
    rotulos(T, Vista(), t, [("nicho", ruta_pt(C, 3, 0.25 + 0.4 * ((3 * 0.29) % 1) + 0.15 * tramo(t, 0, Te)), (1020, 520), "rm", tn)], 0.0, Te - 0.3, an.font(36))
    texto(T, (60, 1860), "esquema sobre recreación CGI", 24, TINTA, 0.75, "lm")
    return img


def celula(L, c, r, col, a=1.0, nucleo=(150, 110, 190)):
    L.circ(tuple(c), r, col, 0.92 * a, tuple(min(255, v + 30) for v in col), 4); L.circ(tuple(c), r * 0.45, nucleo, 0.85 * a)


def E2(t, T):
    sid = "E2"; Te = dur(sid); tf = Te - 0.3; ts, tm = tv(sid, "una soluble"), tv(sid, "otra anclada"); tn = tv(sid, "un nicho")
    img = Image.new("RGB", (W, H), (8, 10, 20)); L = Lapiz(); dx = 140 * tramo(t, tn - 0.5, Te) - 70
    c = np.array((540 + dx, 1000)); celula(L, c, 120, PEACH)
    vec = [(-250, -170), (240, -190), (-270, 160), (250, 180), (0, -300), (10, 300)]
    am = tramo(t, tm, tm + 0.8)
    for k, (x, y) in enumerate(vec):
        q = c + np.array((x, y)) * (1 + 0.03 * np.sin(t * 2 + k)); celula(L, q, 95, SOMA)
        d = (c - q) / np.linalg.norm(c - q)
        for j in range(-2, 3):                                                                            # KITLG de membrana (vecinas)
            nn = np.array((-d[1], d[0])); p = q + d * 95 + nn * j * 22; L.circ(tuple(p), 7, KITC, am)
    asl = tramo(t, ts, ts + 0.8); rng = np.random.default_rng(2)
    for k in range(26):                                                                                   # KITLG soluble
        p = np.array((rng.uniform(80, 1000), rng.uniform(560, 1450))) + 20 * np.array((np.sin(t + k), np.cos(t * 1.3 + k)))
        L.circ(tuple(p), 6, (190, 240, 190), 0.7 * asl)
    cc.etiqueta_tag(T, L, (60, 250), "modelo: ratón", tramo(t, tv(sid, "En el ratón"), tv(sid, "En el ratón") + 0.6))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("KITLG soluble", (160, 620), (60, 470), "lm", ts)], 0.0, tf, an.font(34))
    rotulos(T, Vista(), t, [("KITLG de membrana", tuple(c + np.array((-250, -170)) + np.array((0.82, 0.57)) * 95), (1020, 470), "rm", tm)], 0.0, tf, an.font(34))
    texto(T, (60, 1860), "esquema · durazno: CGP; rosa: células vecinas; verde: KITLG (convención de color)", 24, TINTA, 0.75, "lm")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); tf = Te - 0.3; C = Corte(c=(0, 80), z=0.95); img = C.pinta(b.lienzo()); L = Lapiz()
    ta, tb, tbx, tn = tv(sid, "activa la apoptosis"), tv(sid, "a través de la proteína Bax"), tv(sid, "Si se elimina Bax"), tv(sid, "NANOS3")
    for i in (0, 1, 2, 3, 5, 6):
        q = ruta_pt(C, i, 0.85); cgp(L, q, C.z); L.circ(q, 24 * C.z, (255, 236, 160), 0.5 * tramo(t, tn, tn + 0.6))        # NANOS3
    u = tramo(t, 0.6, ta); q0 = np.array(C.w(0, 40)); q1 = np.array(C.w(15, -330)); q = q0 + (q1 - q0) * u          # se aparta hacia ventral
    m = tramo(t, ta, ta + 2.5)
    if m < 0.98:
        cgp(L, tuple(q), C.z * (1 - 0.4 * m), 1.0 - 0.3 * m, tuple(int(a_ * (1 - m) + b_ * m) for a_, b_ in zip(PEACH, MUERTE)))
    for k in range(6):                                                                                    # cuerpos apoptóticos
        an_ = k * 1.05 + 0.3; p = q + 26 * m * np.array((np.cos(an_), np.sin(an_)))
        L.circ(tuple(p), 6 * C.z, MUERTE, 0.9 * tramo(t, ta + 1.5, ta + 2.5) * (1 - tramo(t, tbx - 0.4, tbx)))
    lm = tramo(t, tv(sid, "de la línea media"), tv(sid, "de la línea media") + 0.6)
    L.discont(C.w(0, -640), C.w(0, 900), (205, 232, 255), 3, 0.7 * lm, 18)
    cc.etiqueta_tag(T, L, (60, 250), "modelo: ratón", tramo(t, 0.4, 1.0))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("apoptosis", tuple(q), (60, 1560), "lm", ta + 0.4)], 0.0, tbx, an.font(36))
    rotulos(T, Vista(), t, [("BAX", tuple(q), (60, 1640), "lm", tb)], 0.0, tbx, an.font(36))
    rotulos(T, Vista(), t, [("línea media", C.w(0, 600), (1020, 470), "rm", tv(sid, "de la línea media"))], 0.0, tf, an.font(34))
    rotulos(T, Vista(), t, [("NANOS3", ruta_pt(C, 1, 0.85), (1020, 1560), "rm", tn)], 0.0, tf, an.font(36))
    tc = tv(sid, "casi cuatro veces")
    texto(T, (540, 380), "línea media: casi 4 veces más apoptosis", 32, TINTA, tramo(t, tc, tc + 0.6) * (1 - tramo(t, tbx - 0.4, tbx)))
    texto(T, (540, 380), "sin Bax: más células ectópicas, que también desaparecen", 30, TINTA, tramo(t, tbx, tbx + 0.6) * (1 - tramo(t, tn - 0.4, tn)))
    texto(T, (60, 1860), "esquema sobre recreación CGI", 24, TINTA, 0.75, "lm")
    return img


def E4(t, T):
    sid = "E4"; Te = dur(sid); tf = Te - 0.3; tc, tg = tv(sid, "CXCL12 induce"), tv(sid, "genes antiapoptóticos")
    img = Image.new("RGB", (W, H), (8, 10, 20)); L = Lapiz(); c = np.array((540, 980)); z = 1 + 0.3 * tramo(t, tg - 0.4, tg + 1.0)
    L.circ(tuple(c), 330 * z, PEACH, 0.92, (255, 226, 196), 6); L.circ(tuple(c), 150 * z, (150, 110, 190), 0.9, (200, 170, 230), 4)
    rng = np.random.default_rng(5); al = tramo(t, tc - 0.6, tc + 0.4)
    for k in range(50):
        an_ = rng.uniform(0, 2 * np.pi); d = 330 * z + 240 - 200 * ((t * 0.3 + rng.uniform()) % 1.0); L.circ(tuple(c + d * np.array((np.cos(an_), np.sin(an_)))), 7, SEN, 0.8 * al)
    ag = tramo(t, tg, tg + 0.8)
    for k in range(3): L.circ(tuple(c + np.array((-50 + 50 * k, 20 * (k % 2))) * z), 20 * z, (255, 232, 140), ag)
    cc.etiqueta_tag(T, L, (60, 250), "modelo celular humano", tramo(t, 0.4, 1.0)); cc.etiqueta_tag(T, L, (60, 330), "in vitro", tramo(t, 0.8, 1.4))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("genes antiapoptóticos", tuple(c + np.array((50, 0)) * z), (60, 1600), "lm", tg + 0.3)], 0.0, tf, an.font(34))
    rotulos(T, Vista(), t, [("CXCL12", tuple(c + np.array((250 * z, -420))), (1020, 470), "rm", tc)], 0.0, tf, an.font(34))
    texto(T, (60, 1860), "esquema · magenta: CXCL12 (convención de color)", 24, TINTA, 0.75, "lm")
    return img


def reloj(L, T, c, frac, nom, a):
    L.circ(c, 150, None, a, TINTA, 4); ang = -np.pi / 2 + 2 * np.pi * frac
    L.linea([c, (c[0] + 120 * np.cos(ang), c[1] + 120 * np.sin(ang))], ORO, 7, a); texto(T, (c[0], c[1] + 200), nom, 32, TINTA, a)


def E5(t, T):
    sid = "E5"; Te = dur(sid); th, tr = tv(sid, "En el ser humano"), tv(sid, "en el ratón")
    img = b.lienzo(); L = Lapiz(); tt = tramo(t, th, Te - 0.6)                                           # tiempo de la animación
    ah, ar = tramo(t, th, th + 0.6), tramo(t, tr, tr + 0.6)
    reloj(L, T, (300, 760), tt, "humano: unos 6 días", ah); reloj(L, T, (780, 760), (tt * 12) % 1, "ratón: unas 12 horas", ar)
    nh = 1 if tt < 1 else 2; nr = int(min(5, 1 + tt * 12 // 1))                                          # divisiones visibles (ilustrativo)
    for k in range(nh): celula(L, np.array((300 + (k - (nh - 1) / 2) * 110, 1250)), 48, PEACH, ah)
    for k in range(min(nr, 5)):
        celula(L, np.array((690 + (k % 3) * 90, 1210 + (k // 3) * 100)), 40, PEACH, ar)
    img = L.sobre(img); texto(T, (540, 1500), "durante unos 6 días: 1 división humana; unas 12 en el ratón", 28, TINTA, ar * tramo(t, tr + 1.0, tr + 1.6))
    texto(T, (1020, 1860), "esquema · tiempos medios publicados; recuento de células ilustrativo", 24, TINTA, 0.75, "rm")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); tf = Te - 0.3; img = b.lienzo(); L = Lapiz(); ts = tv(sid, "se supone")
    ang = 0.08 * np.sin(t * 0.9); c = np.array((540, 900)); d = np.array((np.cos(ang), np.sin(ang)))
    L.linea([(540, 900), (540, 1300)], TINTA, 6, 0.8); L.poly([(470, 1300), (610, 1300), (540, 1240)], TINTA, 0.8)
    p0, p1 = c - d * 330, c + d * 330; L.linea([tuple(p0), tuple(p1)], TINTA, 6, 0.9)
    for p, col in ((p0, PEACH), (p1, MUERTE)):
        L.linea([tuple(p), tuple(p + (0, 140))], TINTA, 2, 0.6); L.rect(p[0] - 110, p[1] + 140, p[0] + 110, p[1] + 150, TINTA, 0.8)
        for k in range(5): L.circ((p[0] - 80 + k * 40, p[1] + 120), 17, col, 0.9)
    cc.etiqueta_tag(T, L, (60, 250), "modelo: ratón", tramo(t, tv(sid, "En el ratón"), tv(sid, "En el ratón") + 0.6))
    cc.etiqueta_tag(T, L, (60, 330), "supuesto en humanos", tramo(t, ts, ts + 0.6), ORO)
    img = L.sobre(img)
    texto(T, (tuple(p0)[0], 1150), "proliferación", 34, TINTA, tramo(t, 0.6, 1.2)); texto(T, (tuple(p1)[0], 1150), "apoptosis", 34, TINTA, tramo(t, 0.9, 1.5))
    texto(T, (540, 1500), "células que llegan a la gónada", 30, TINTA, tramo(t, 1.5, 2.1))
    texto(T, (1020, 1860), "esquema", 24, TINTA, 0.75, "rm")
    return img


def E7(t, T):
    sid = "E7"; Te = dur(sid); C = Corte(c=(0, 40), z=0.9); img = C.pinta(b.lienzo()); L = Lapiz()
    for i in range(10): cgp(L, ruta_pt(C, i, 0.55 + 0.45 * tramo(t, 0.3, Te - 0.5)), C.z)
    img = L.sobre(img); texto(T, (60, 1860), "esquema sobre recreación CGI", 24, TINTA, 0.75, "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC; b.HISTO = {"E1", "E3", "E7"}; b.PIE = {k: "" for k in b.HISTO}

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
