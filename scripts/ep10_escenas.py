"""EP10 «Llegada a la gónada» — escenas E1–E7 (1080×1920, 24 fps), estilo EP00–EP05: una imagen por oración del guion
canónico, sincronizada con la voz A.

  E1  acercamiento a la cresta gonadal (corte H-E recreado): llegada en la 5.ª semana, invasión en la 6.ª
  E2  la cresta se forma del epitelio celómico y del tejido subyacente; se desarrolla sin CGP (ratón); «estimulan»
      (libros de texto) frente a lo demostrado: sin CGP el ovario no forma folículos y degenera
  E3  genes germinales tardíos → destino consolidado; gónada indiferenciada hasta la 7.ª semana
  E4  meiosis: fuera de la gónada XX y XY entran en meiosis (ratón); Sertoli con CYP26B1 degrada el ácido retinoico;
      sin receptores ni enzimas STRA8 se activa igual; ovario humano en cultivo: estimula pero no basta; en estudio
  E5  línea de meses: meiosis desde el 3.er mes en el ovario, máximo de células germinales hacia el 5.º; testículo en reposo
  E6  lo que viene: meiosis, gametos, determinación del sexo
  E7  «no llegan iguales»: retroceso en el tiempo y descenso de la célula al núcleo y al ADN
Uso: python3 scripts/ep10_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep09_escenas as e9
from ep08_escenas import (b, W, H, ORO, TINTA, Lapiz, texto, tramo, fondo, mezcla, titulo, etiqueta, celula, pie,
                          ROJO, VERDE, CEL, cgp, corte, S, Camara, Vista, rotulos, an)

from PIL import Image, ImageDraw


def _lapiz_init(self):                       # dibujo con mezcla alfa (los elementos translúcidos no perforan los de debajo)
    self.im = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im, "RGBA")
Lapiz.__init__ = _lapiz_init
# Pillow no mezcla al dibujar sobre RGBA: un elemento invisible (alfa ≈ 0) borraría lo que hay debajo. Se omiten.
for _m in ("linea", "circ", "rect", "poly"):
    def _guard(f):
        def g(self, *a, **k):
            al = k.get("a", a[{"linea": 2, "circ": 3, "rect": 5, "poly": 2}[f.__name__]] if len(a) > {"linea": 2, "circ": 3, "rect": 5, "poly": 2}[f.__name__] else 1.0)
            if al > 0.02: f(self, *a, **k)
        return g
    setattr(Lapiz, _m, _guard(getattr(Lapiz, _m)))

NN = "10"
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
dur = e9.dur; tv = b.tv
EPI = (214, 150, 170); MES = (170, 120, 110); RA = (255, 170, 80); SERT = (120, 170, 220); OVA = (230, 150, 190); TES = (120, 170, 230)


def E1(t, T):
    sid = "E1"; Te = dur(sid); t6 = tv(sid, "durante la sexta"); cr = S("cresta_d")
    cam = Camara([(0, 0, tuple(S("mesenterio") + (0, 40)), 1.6), (t6 - 0.8, t6 + 0.6, tuple(cr + (0, 10)), 3.2)])
    c, z, _ = cam(t); img, v = corte(t, z, c); L = Lapiz()
    for i in range(8):
        lado = S("cresta_d") if i % 2 else S("cresta_i"); u = tramo(t, 0.5 + 0.2 * i, t6 - 0.6); w = tramo(t, t6, t6 + 2.0)
        q0 = S("mesenterio") + ((i - 4) * 8, 30); q1 = lado + (0, 30); q2 = lado + ((i % 3 - 1) * 14, -(i % 4) * 9)
        q = q0 + (q1 - q0) * u + (q2 - q1) * w; cgp(L, v.s(q), 1.0, 7 * z)
    img = L.sobre(img)
    titulo(T, "llegada a la gónada", tramo(t, 0.2, 0.8))
    texto(T, (60, 1600), "5.ª semana: región de las gónadas", 32, TINTA, tramo(t, 0.8, 1.4) * (1 - tramo(t, t6 - 0.4, t6)), "lm")
    texto(T, (60, 1600), "6.ª semana: invaden las crestas gonadales", 32, ORO, tramo(t, t6, t6 + 0.6), "lm")
    pie(T, "recreación histológica · corte transversal · CGP con halo azul")
    return img


def E2(t, T):
    sid = "E2"; Te = dur(sid); tr = tv(sid, "y en ratones"); tl = tv(sid, "Los libros de texto"); td = tv(sid, "Lo demostrado")
    k = tramo(t, td - 0.4, td + 0.3); img = fondo(); L = Lapiz(); a = 1 - k
    if a > 0:
        g = tramo(t, 0.8, tr - 0.5); y = 1000
        for i in range(9):                                                                   # epitelio celómico que prolifera
            x = 130 + 100 * i; h = 70 + 130 * g * np.exp(-((i - 4) / 2.2) ** 2)
            L.rect(x - 46, y - h, x + 46, y, EPI, 0.9 * a); L.circ((x, y - h / 2), 18, (110, 70, 130), 0.9 * a)
        L.rect(80, y, 1000, y + 260, MES, 0.6 * a)                                           # tejido bajo el epitelio
        L.linea([(80, y - 5), (1000, y - 5)], TINTA, 2, 0.5 * a)
        sin = tramo(t, tr, tr + 0.6)
        for i in range(5): cgp(L, (300 + 110 * i, y + 120), a * (1 - sin), 14)
        if t > tl: L.linea([(540, y + 120), (540, y - 200)], ORO, 4, a * tramo(t, tl, tl + 0.6))
    if k > 0:
        for j, (nom, con) in enumerate((("con células germinales", True), ("sin células germinales", False))):
            x0 = 80 + 480 * j; L.rect(x0, 760, x0 + 440, 1400, (26, 30, 46), k); L.circ((x0 + 220, 1080), 180, OVA, k * (1 if con else 0.35))
            rng = np.random.default_rng(j)
            for i in range(9 if con else 0):
                q = (x0 + 220 + rng.normal(0, 90), 1080 + rng.normal(0, 90)); L.circ(q, 26, (250, 220, 200), k, (180, 140, 120), 3); L.circ(q, 9, CEL, k)
            texto(T, (x0 + 220, 730), nom, 28, TINTA, k); texto(T, (x0 + 220, 1440), "folículos" if con else "sin folículos · degenera", 28, VERDE if con else ROJO, k)
    img = L.sobre(img)
    titulo(T, "la gónada no la construyen ellas", a * tramo(t, 0.2, 0.8))
    texto(T, (60, 1360), "epitelio que reviste la cavidad corporal", 30, EPI, a * tramo(t, 0.8, 1.4), "lm")
    texto(T, (60, 1420), "+ tejido bajo él", 30, MES, a * tramo(t, 1.4, 2.0), "lm")
    texto(T, (60, 1500), "ratón: se forma aunque falten las CGP", 30, TINTA, a * tramo(t, tr, tr + 0.6), "lm")
    etiqueta(T, (60, 1600), "libros de texto: su llegada estimula al epitelio", TINTA, a * tramo(t, tl, tl + 0.6), 28)
    titulo(T, "lo demostrado (ratón): ovario", k)
    pie(T, "esquema · ratón · colores convencionales")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); ta = tv(sid, "Aun así"); k = tramo(t, ta - 0.4, ta + 0.3); img = fondo(); L = Lapiz(); a = 1 - k
    if a > 0:
        celula(L, (540, 1050), 220, CEL, a, t)
        for i in range(4): L.rect(380, 960 + 50 * i, 700, 995 + 50 * i, VERDE, a * tramo(t, 0.6 + 0.4 * i, 1.0 + 0.4 * i))
    if k > 0:
        L.circ((540, 1050), 170, (200, 170, 170), k)
        for sgn, col in ((-1, OVA), (1, TES)):
            L.linea([(540 + sgn * 180, 1050), (540 + sgn * 380, 1050)], col, 6, k); L.circ((540 + sgn * 420, 1050), 40, col, k)
    img = L.sobre(img)
    titulo(T, "dentro de la gónada", a * tramo(t, 0.2, 0.8))
    texto(T, (60, 1400), "genes germinales tardíos: activos", 32, VERDE, a * tramo(t, 1.0, 1.6), "lm")
    texto(T, (60, 1460), "destino de precursora de gametos: consolidado", 30, TINTA, a * tramo(t, 2.5, 3.1), "lm")
    titulo(T, "hasta la 7.ª semana: gónada indiferenciada", k)
    texto(T, (120, 1150), "¿ovario?", 32, OVA, k, "lm"); texto(T, (960, 1150), "¿testículo?", 32, TES, k, "rm")
    pie(T, "esquema · colores convencionales")
    return img


def ra(L, q, a): L.circ(q, 9, RA, a)


def E4(t, T):
    sid = "E4"; Te = dur(sid); tr = tv(sid, "En el ratón"); ts = tv(sid, "En el testículo"); tp = tv(sid, "Se pensaba")
    tk = tv(sid, "pero en ratones sin"); th = tv(sid, "En ovarios fetales"); te_ = tv(sid, "Su papel exacto")
    k1, k2, k3, k4 = (tramo(t, x - 0.4, x + 0.3) for x in (ts, tp, th, 1e9))
    img = fondo(); L = Lapiz(); a0 = 1 - k1
    if a0 > 0:                                                                          # fuera de la gónada: XX y XY
        L.circ((780, 1000), 150, (200, 160, 150), a0 * 0.6)
        for j, nom in enumerate(("XX", "XY")):
            q = (260, 900 + 260 * j); celula(L, q, 80, CEL, a0, t + j)
            for m in range(3): L.linea([(q[0] - 30 + 20 * m, q[1] - 30), (q[0] - 10 + 20 * m, q[1] + 20)], (110, 60, 140), 7, a0 * tramo(t, tr + 1.0, tr + 2.0))
            texto(T, (q[0] + 120, q[1]), nom, 34, TINTA, a0 * tramo(t, tr, tr + 0.6), "lm")
    if 0 < k1 and k2 < 1:                                                               # Sertoli + CYP26B1 degrada AR
        a = k1 * (1 - k2); celula(L, (540, 1050), 90, CEL, a, t)
        for i in range(5):
            ang = 2 * np.pi * i / 5; celula(L, (540 + 250 * np.cos(ang), 1050 + 250 * np.sin(ang)), 80, SERT, a, i, nucleo=True)
        rng = np.random.default_rng(1); dg = tramo(t, ts + 2.0, tp - 0.5)
        for i in range(40):
            p = np.array([rng.uniform(100, 980), rng.uniform(650, 1450)]); ra(L, tuple(p), a * (1 - dg * (np.linalg.norm(p - (540, 1050)) < 380)))
    if 0 < k2 and k3 < 1:                                                               # hipótesis y prueba con ratones sin AR
        a = k2 * (1 - k3); y = 1050
        L.circ((260, y), 80, RA, a * (1 - tramo(t, tk, tk + 0.8)))
        L.linea([(360, y), (560, y)], TINTA, 5, a); L.poly([(560, y - 14), (590, y), (560, y + 14)], TINTA, a)
        L.rect(620, y - 40, 900, y + 40, VERDE, a * (0.3 + 0.6 * tramo(t, tk + 1.5, tk + 2.5)))
        texto(T, (760, y), "STRA8", 34, (20, 30, 20), a)
    if k3 > 0:                                                                          # ovario humano en cultivo
        L.circ((540, 1050), 220, OVA, k3 * 0.7)
        for i in range(25): ra(L, (540 + 300 * np.cos(i), 1050 + 300 * np.sin(i * 1.3)), k3)
    img = L.sobre(img)
    titulo(T, "¿qué decide la meiosis?", a0 * tramo(t, 0.2, 0.8))
    texto(T, (60, 1500), "ratón: fuera de la gónada entran en meiosis, XX o XY", 30, TINTA, a0 * tramo(t, tr, tr + 0.6), "lm")
    titulo(T, "testículo: las células de Sertoli lo impiden", k1 * (1 - k2))
    texto(T, (60, 1560), "su enzima CYP26B1 degrada el ácido retinoico (naranja)", 30, RA, k1 * (1 - k2) * tramo(t, ts + 1.5, ts + 2.1), "lm")
    titulo(T, "¿el ácido retinoico desencadena la meiosis?", k2 * (1 - k3))
    texto(T, (60, 1450), "ratón sin sus receptores o sin las enzimas que lo fabrican:", 28, TINTA, k2 * (1 - k3) * tramo(t, tk, tk + 0.6), "lm")
    texto(T, (60, 1510), "ovario fetal: STRA8 se activa igual y la meiosis empieza", 28, VERDE, k2 * (1 - k3) * tramo(t, tk + 1.5, tk + 2.1), "lm")
    titulo(T, "ovario fetal humano en cultivo", k3)
    texto(T, (60, 1450), "el ácido retinoico la estimula, pero no basta", 30, RA, k3 * tramo(t, th + 1.0, th + 1.6), "lm")
    etiqueta(T, (60, 1600), "papel exacto: en estudio", ORO, tramo(t, te_, te_ + 0.6), 32)
    pie(T, "esquema · ácido retinoico en naranja (color convencional)")
    return img


def E5(t, T):
    sid = "E5"; Te = dur(sid); t5 = tv(sid, "hacia el quinto mes"); tt = tv(sid, "En el testículo"); img = fondo(); L = Lapiz()
    x = lambda m: 120 + (m - 1) * 95; y = 900
    L.linea([(x(1), y), (x(9), y)], TINTA, 3, 1)
    L.rect(x(3), y - 60, x(3) + (x(9) - x(3)) * tramo(t, 0.8, 2.0), y - 30, OVA, 1)
    m = np.linspace(1, 9, 80); cur = np.exp(-((m - 5) / 1.8) ** 2); g = tramo(t, t5 - 0.3, t5 + 1.2)
    pts = [(x(mm), y + 420 - 300 * c) for mm, c in zip(m, cur)][: max(2, int(80 * g))]
    L.linea(pts, ORO, 5, g); L.rect(x(1), 1550, x(9) * tramo(t, tt, tt + 1.2) + x(1) * (1 - tramo(t, tt, tt + 1.2)), 1580, TES, tramo(t, tt, tt + 0.5))
    img = L.sobre(img)
    for mm in range(1, 10): texto(T, (x(mm), y + 40), str(mm), 26, TINTA, 0.8)
    texto(T, (x(9), y + 80), "mes", 26, TINTA, 0.8, "rm")
    titulo(T, "ovario humano", tramo(t, 0.2, 0.8))
    texto(T, (x(3), y - 100), "desde el 3.er mes: algunas ovogonias inician la meiosis", 28, OVA, tramo(t, 0.8, 1.4), "lm")
    texto(T, (x(5), y + 90), "máximo hacia el 5.º mes", 28, ORO, g, "mm"); texto(T, (60, 1360), "número de células germinales · esquema cualitativo", 26, TINTA, g, "lm")
    texto(T, (60, 1520), "testículo: en reposo el resto de la vida fetal", 30, TES, tramo(t, tt, tt + 0.6), "lm")
    pie(T, "esquema · meses de gestación")
    return img


def E6(t, T):
    sid = "E6"; Te = dur(sid); img = fondo(); L = Lapiz()
    for i, (nom, col) in enumerate((("meiosis", ORO), ("formación de los gametos", OVA), ("determinación del sexo", TES))):
        a = tramo(t, 0.5 + 0.8 * i, 1.0 + 0.8 * i); L.rect(100, 760 + 230 * i, 980, 940 + 230 * i, (26, 30, 46), a); L.rect(100, 760 + 230 * i, 116, 940 + 230 * i, col, a)
        texto(T, (150, 850 + 230 * i), nom, 40, col, a, "lm")
    img = L.sobre(img); titulo(T, "en los capítulos siguientes", tramo(t, 0.2, 0.8)); pie(T, "BySP · capítulo 01")
    return img


def E7(t, T):
    sid = "E7"; Te = dur(sid); ti = tv(sid, "invisible al microscopio"); tv_ = tv(sid, "Para verla"); img = fondo(); L = Lapiz()
    z = 1 + 4 * tramo(t, tv_ + 0.5, Te - 0.8)
    r = 90 * z; celula(L, (540, 1050), min(r, 2200), CEL, 1 - tramo(t, Te - 2.0, Te - 1.2), 0)
    if z > 2.5:
        a = tramo(t, Te - 2.2, Te - 1.2)
        xs = np.linspace(80, 1000, 200); L.linea([(x, 1050 + 60 * np.sin(x / 40)) for x in xs], (120, 170, 240), 8, a)
        L.linea([(x, 1050 - 60 * np.sin(x / 40)) for x in xs], (240, 150, 120), 8, a)
        for x in xs[::14]: L.circ((x, 1050 + 60 * np.sin(x / 40) - 24), 9, ORO, a)
    reloj = tramo(t, tv_, tv_ + 1.0); c = (900, 560)
    L.circ(c, 70, None, reloj, TINTA, 4); ang = -np.pi / 2 - 4 * np.pi * reloj; L.linea([c, (c[0] + 55 * np.cos(ang), c[1] + 55 * np.sin(ang))], ORO, 5, reloj)
    img = L.sobre(img)
    titulo(T, "no llegan iguales", tramo(t, 0.2, 0.8))
    texto(T, (60, 450), "una transformación invisible al microscopio", 30, TINTA, tramo(t, ti, ti + 0.6), "lm")
    texto(T, (900, 680), "semanas atrás", 26, TINTA, reloj)
    texto(T, (60, 1650), "hasta su ADN", 34, ORO, tramo(t, Te - 2.2, Te - 1.6), "lm")
    pie(T, "esquema")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
    (Path(sys.argv[1]) / "escenas.json").write_text(json.dumps({"ep": NN, "estilo": "escenas por oración (EP00–EP05)"}))
