"""EP08 «Quimiotaxis» — escenas E1–E7 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

Sin render 3D nuevo: reutiliza el corte transversal 3D de EP06 (fijo SDF) con capas 2D animadas.
  E1  gradiente químico en el mesénquima (resplandor desde los tejidos dorsales y el mesonefros) · «quimiotaxis»
  E2  CXCL12/CXCR4 (ratón): gradiente frente a CXCL12 uniforme (células dispersas en la línea media)
  E3  célula humana semejante a la germinal (in vitro): CXCR4 alto; CXCL12 activa genes de migración y supervivencia
  E4  KITLG en el epitelio del intestino posterior y a lo largo de la ruta (embrión humano); KIT en la CGP; «propuesto»
  E5  ratón sin WNT5A: CGP retenidas en el intestino posterior (normal / mutante)
  E6  controversia: CGP a lo largo de fibras simpáticas (humano, desde la 6.ª semana) frente a nervios tardíos
  E7  una célula se aparta del gradiente
Uso: python3 scripts/ep08_escenas.py <trabajo> [E1,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep06_escenas as e6
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, Lapiz, texto, tramo, rotulos, an
from studio.cine3d.celula2d import ease
import cap01_comun as cc

PLAN = json.loads((ROOT / "plans/ep08/ep08_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
SEN = (236, 120, 200); REC = (120, 200, 235); KITC = (150, 220, 150)          # convenciones de color (declaradas en pantalla)
HZ = e6.HZ


class Corte:
    """El corte 3D de EP06 dentro de un recuadro: centro c (mundo, µm) y zoom z; w(x, y) → pantalla."""
    def __init__(self, caja=(0, 0, W, H), c=(0, 60), z=0.82):
        _, self.P, _ = e6.A_ruta(); self.caja = caja; x0, y0, x1, y1 = caja; self.bc = np.array(((x0 + x1) / 2, (y0 + y1) / 2))
        self.cp = self.P([c[0], c[1], HZ]); self.z = z
    def w(self, x, y): return tuple((self.P([x, y, HZ]) - self.cp) * self.z + self.bc)
    def pinta(self, img):
        v = Vista(tuple(self.cp), self.z); full = b.vista_img(e6.ruta(), v, fondo=BG); x0, y0, x1, y1 = self.caja
        cx, cy = W / 2, H / 2; bw, bh = x1 - x0, y1 - y0
        img.paste(full.crop((int(cx - bw / 2), int(cy - bh / 2), int(cx - bw / 2) + bw, int(cy - bh / 2) + bh)), (x0, y0)); return img


def gradiente(L, C, a, fuentes, t, col=SEN):
    """Resplandor concéntrico pulsante desde cada fuente (mundo µm)."""
    for (x, y, r) in fuentes:
        q = C.w(x, y); R = r * C.z * 0.45
        for k in range(7, 0, -1): L.circ(q, R * k / 3, col, 0.045 * a)
        ph = (t * 0.6) % 1.0; L.circ(q, R * (0.6 + 2.2 * ph), None, a * 0.5 * (1 - ph), col, 3)


DORSAL = [(0, 420, 260), (-400, 230, 200), (400, 230, 200)]                      # tejidos dorsales y mesonefros (ratón)


def ruta_pt(C, i, u, uniforme=False):
    """Posición de la CGP i en la fracción u de su recorrido; con CXCL12 uniforme, se dispersan cerca de la línea media."""
    j = ((i * 0.37) % 1) - 0.5; s = -1 if i % 2 else 1
    if uniforme:
        pts = [(j * 60, -120), (j * 40, 40), (j * 160 + 40 * np.sin(i), 120 + 80 * ((i * 0.53) % 1))]
    else:
        pts = [(j * 60, -120), (j * 30, 60), (j * 20, 220), (s * 120, 200), (s * 175, 30 + 60 * j)]
    seg = np.clip(u * (len(pts) - 1), 0, len(pts) - 1.001); k = int(seg); f = ease(seg - k)
    x = pts[k][0] + (pts[k + 1][0] - pts[k][0]) * f; y = pts[k][1] + (pts[k + 1][1] - pts[k][1]) * f; return C.w(x, y)


def cgp(L, q, z=1.0, a=1.0, col=(242, 180, 140)):
    L.circ(q, 13 * z, ORO, 0.22 * a); L.circ(q, 9 * z, col, 0.95 * a, (255, 236, 210), 2)


def E1(t, T):
    sid = "E1"; Te = dur(sid); C = Corte(); img = C.pinta(b.lienzo()); L = Lapiz()
    gradiente(L, C, tramo(t, 0.6, 2.0), DORSAL, t)
    for i in range(9): cgp(L, ruta_pt(C, i, 0.15 + 0.35 * tramo(t, 1.0, Te)), C.z)
    img = L.sobre(img); tq = tv(sid, "quimiotaxis")
    texto(T, (540, 330), "quimiotaxis", 44, TINTA, tramo(t, tq, tq + 0.6))
    texto(T, (60, 1860), "esquema sobre recreación CGI · gradiente ilustrativo", 24, TINTA, 0.75, "lm")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); tf = Te - 0.3; tu = tv(sid, "Cuando se añade"); tsin = tv(sid, "En ratones y peces")
    img = b.lienzo(); L = Lapiz()
    Ca = Corte((40, 230, 1040, 1060), (0, 120), 0.62); Cb = Corte((40, 1090, 1040, 1820), (0, 120), 0.62)
    Ca.pinta(img); a_b = tramo(t, tu - 0.4, tu + 0.4)
    if a_b > 0.02: Cb.pinta(img)
    gradiente(L, Ca, tramo(t, tv(sid, "se expresa en los tejidos"), tv(sid, "se expresa en los tejidos") + 1.0), DORSAL, t)
    u = tramo(t, tv(sid, "las células germinales expresan"), tu + 2.0)
    for i in range(10): cgp(L, ruta_pt(Ca, i, u), 0.8)
    if a_b > 0.02:
        x0, y0, x1, y1 = Cb.caja; L.rect(x0, y0, x1, y1, SEN, 0.10 * a_b)                                  # CXCL12 uniforme
        ub = tramo(t, tu + 0.4, tsin)
        for i in range(10): cgp(L, ruta_pt(Cb, i, ub, uniforme=True), 0.8, a_b)
    for (C, txt, a) in ((Ca, "gradiente de CXCL12", tramo(t, 1.0, 1.6)), (Cb, "CXCL12 uniforme", a_b)):
        if a > 0.02: L.rect(C.caja[0], C.caja[1], C.caja[0] + 420, C.caja[1] + 60, BG, 0.62 * a); texto(T, (C.caja[0] + 20, C.caja[1] + 31), txt, 32, SEN, a, "lm")
    cc.etiqueta_tag(T, L, (640, 160), "modelo: ratón", tramo(t, tv(sid, "En el ratón"), tv(sid, "En el ratón") + 0.6))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("mesonefros", Ca.w(-400, 230), (60, 1170 if a_b < 0.02 else 140), "lm", tv(sid, "en el mesonefros"))], 0.0, tu - 0.5, an.font(32))
    rotulos(T, Vista(), t, [("CXCR4 en las CGP", ruta_pt(Ca, 0, u), (1020, 1170 if a_b < 0.02 else 140), "rm", tv(sid, "expresan CXCR4"))], 0.0, tu - 0.5, an.font(32))
    texto(T, (540, 1855), "esquema · magenta: CXCL12 (convención de color)", 24, TINTA, 0.75)
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); img = Image.new("RGB", (W, H), (8, 10, 20)); L = Lapiz(); tf = Te - 0.3
    tx, tg = tv(sid, "expresan intensamente CXCR4"), tv(sid, "activan genes")
    z = 1 + 0.35 * tramo(t, tg - 0.6, tg + 1.2); c = np.array((540, 980)); R = 330 * z; Rn = 150 * z
    cn = c + np.array((0, 0)) * z
    L.circ(tuple(c), R, (242, 180, 140), 0.92, (255, 226, 196), 6); L.circ(tuple(cn), Rn, (150, 110, 190), 0.9, (200, 170, 230), 4)
    ar = tramo(t, tx, tx + 1.0)
    for k in range(40):                                                                                   # CXCR4 en la membrana
        an_ = k * 2 * np.pi / 40; p = c + R * np.array((np.cos(an_), np.sin(an_)))
        L.linea([tuple(p), tuple(p + 26 * z * np.array((np.cos(an_), np.sin(an_))))], REC, 6, ar)
    al = tramo(t, tg - 1.2, tg); rng = np.random.default_rng(4)
    for k in range(60):                                                                                   # CXCL12 que llega
        an_ = rng.uniform(0, 2 * np.pi); d = R + 260 - 220 * ((t * 0.3 + rng.uniform()) % 1.0); p = c + d * np.array((np.cos(an_), np.sin(an_)))
        L.circ(tuple(p), 7, SEN, 0.8 * al)
    ag = tramo(t, tg, tg + 0.8)
    for k, (gx, gy, nom) in enumerate(((-60, -40, "migración"), (60, 40, "supervivencia"))):
        q = cn + np.array((gx, gy)) * z; L.circ(tuple(q), 22 * z, (255, 232, 140), ag * (0.6 + 0.4 * np.sin(t * 5 + k) ** 2))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("CXCR4", tuple(c + (R * 0.72, -R * 0.72)), (1020, 420), "rm", tx)], 0.0, tf, an.font(36))
    rotulos(T, Vista(), t, [("genes de migración", tuple(cn + np.array((-60, -40)) * z), (60, 1600), "lm", tg + 0.3),
                            ("genes de supervivencia", tuple(cn + np.array((60, 40)) * z), (60, 1680), "lm", tg + 0.6)], 0.0, tf, an.font(32))
    L2 = Lapiz(); cc.etiqueta_tag(T, L2, (60, 250), "modelo celular humano", tramo(t, 0.6, 1.2)); cc.etiqueta_tag(T, L2, (60, 330), "in vitro", tramo(t, 1.0, 1.6))
    img = L2.sobre(img); texto(T, (60, 1860), "esquema · célula humana semejante a la germinal; magenta: CXCL12, cian: CXCR4", 24, TINTA, 0.75, "lm")
    return img


def E4(t, T):
    sid = "E4"; Te = dur(sid); tf = Te - 0.3; C = Corte(c=(0, 40), z=0.95); img = C.pinta(b.lienzo()); L = Lapiz()
    th, tr = tv(sid, "en el epitelio del intestino"), tv(sid, "a lo largo de la ruta")
    ah = tramo(t, th, th + 0.8)
    for k in range(24):                                                                                   # KITLG en el epitelio intestinal
        an_ = k * 2 * np.pi / 24; L.circ(C.w(118 * np.cos(an_) * 0.62, -120 + 118 * np.sin(an_) * 0.62), 7, KITC, 0.9 * ah)
    ru = tramo(t, tr, tr + 2.0)
    for s in (-1, 1): cc.polilinea(L, [C.w(0, -60), C.w(0, 220), C.w(s * 120, 200), C.w(s * 175, 30)], ru, KITC, cabeza=False, ancho=0.7)
    for i in range(7): cgp(L, ruta_pt(C, i, 0.2 + 0.5 * tramo(t, 1.0, Te)), C.z)
    cc.etiqueta_tag(T, L, (60, 250), "embrión humano", tramo(t, tv(sid, "En embriones humanos"), tv(sid, "En embriones humanos") + 0.6))
    cc.etiqueta_tag(T, L, (60, 330), "propuesto", tramo(t, tv(sid, "se propone"), tv(sid, "se propone") + 0.6), ORO)
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("KIT", ruta_pt(C, 0, 0.2 + 0.5 * tramo(t, 1.0, Te)), (1020, 520), "rm", 0.6)], 0.0, tf, an.font(36))
    rotulos(T, Vista(), t, [("KITLG", C.w(-60, -150), (60, 1500), "lm", th)], 0.0, tf, an.font(36))
    texto(T, (540, 1855), "esquema sobre recreación CGI · verde: KITLG (convención de color)", 24, TINTA, 0.75)
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); tf = Te - 0.3; tw = tv(sid, "sin WNT5A")
    img = b.lienzo(); L = Lapiz(); Ca = Corte((40, 230, 1040, 1000), (0, 60), 0.6); Cb = Corte((40, 1060, 1040, 1830), (0, 60), 0.6)
    Ca.pinta(img); Cb.pinta(img); u = tramo(t, 0.8, Te - 1.0)
    for i in range(10):
        cgp(L, ruta_pt(Ca, i, u), 0.8)
        j = ((i * 0.37) % 1) - 0.5; q = Cb.w(70 * np.cos(i * 1.3) * 0.7, -120 + 70 * np.sin(i * 1.3) * 0.7 + 4 * np.sin(t * 2 + i) + j)
        cgp(L, q, 0.8, tramo(t, tw - 0.6, tw))
    for (C, txt, a) in ((Ca, "normal", tramo(t, 0.6, 1.2)), (Cb, "sin WNT5A", tramo(t, tw - 0.6, tw))):
        L.rect(C.caja[0], C.caja[1], C.caja[0] + 300, C.caja[1] + 60, BG, 0.62 * a); texto(T, (C.caja[0] + 20, C.caja[1] + 31), txt, 32, TINTA, a, "lm")
    cc.etiqueta_tag(T, L, (640, 160), "modelo: ratón", tramo(t, 0.6, 1.2))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("retenidas en el intestino posterior", Cb.w(0, -120), (1020, 1780), "rm", tw + 0.6)], 0.0, tf, an.font(30))
    texto(T, (60, 140), "WNT5A → ROR2", 34, TINTA, tramo(t, tv(sid, "que actúa sobre"), tv(sid, "que actúa sobre") + 0.6), "lm")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); tf = Te - 0.3; ts = tv(sid, "Sin embargo")
    img = b.lienzo(); L = Lapiz(); Ca = Corte((40, 230, 1040, 1000), (0, 200), 0.75); Ca.pinta(img)
    af = tramo(t, tv(sid, "a lo largo de fibras"), tv(sid, "a lo largo de fibras") + 1.0)
    for s in (-1, 1):                                                                                     # fibras simpáticas (esquema)
        pts = [Ca.w(s * 108, 365), Ca.w(s * 120, 250), Ca.w(s * 150, 140), Ca.w(s * 175, 40)]
        cc.polilinea(L, pts, af, (200, 210, 255), cabeza=False, ancho=0.5)
        for k in range(3):
            u = 0.25 + 0.25 * k; q = np.array(pts[1]) * (1 - u) + np.array(pts[2]) * u; cgp(L, tuple(q), 0.75, af)
    ab = tramo(t, ts - 0.4, ts + 0.4); y = 1400
    if ab > 0.02:                                                                                         # cronología comparada
        texto(T, (80, 1160), "otros primates y ratón", 32, TINTA, ab, "lm")
        L.linea([(100, y), (980, y)], TINTA, 3, 0.6 * ab)
        L.circ((380, y), 16, (242, 180, 140), ab); texto(T, (380, y + 50), "llegan las CGP", 28, TINTA, ab)
        L.circ((760, y), 16, (200, 210, 255), ab * tramo(t, ts + 1.0, ts + 1.6)); texto(T, (760, y + 50), "llegan los nervios", 28, TINTA, ab * tramo(t, ts + 1.0, ts + 1.6))
    cc.etiqueta_tag(T, L, (640, 160), "controversia", tramo(t, 0.4, 1.0), ORO)
    cc.etiqueta_tag(T, L, (60, 160), "embrión humano", tramo(t, tv(sid, "En embriones humanos"), tv(sid, "En embriones humanos") + 0.6))
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("fibras simpáticas", Ca.w(150, 140), (1020, 1060), "rm", tv(sid, "fibras nerviosas"))], 0.0, ts, an.font(32))
    texto(T, (540, 1700), "la pregunta sigue abierta", 34, TINTA, tramo(t, tv(sid, "La pregunta"), tv(sid, "La pregunta") + 0.6))
    return img


def E7(t, T):
    sid = "E7"; Te = dur(sid); C = Corte(); img = C.pinta(b.lienzo()); L = Lapiz(); gradiente(L, C, 1.0, DORSAL, t)
    for i in range(1, 9): cgp(L, ruta_pt(C, i, 0.55), C.z)
    u = tramo(t, 0.5, Te - 0.5); q = np.array(C.w(0, 0)) + np.array((10, 260)) * u                   # se aparta hacia la línea media ventral
    cgp(L, tuple(q), C.z, 1.0 - 0.55 * u)
    img = L.sobre(img); texto(T, (60, 1860), "esquema sobre recreación CGI", 24, TINTA, 0.75, "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC; b.HISTO = {"E1", "E2", "E4", "E5", "E6", "E7"}; b.PIE = {k: "" for k in b.HISTO}          # pies propios en cada escena

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
