"""EP05 «Especificación molecular» — escenas E1–E8 (1080×1920, 24 fps).

Lenguajes visuales (PROTOCOLO §5–§6):
  E1  esquema comparativo de circuitos: ratón (Prdm1, Prdm14, Tfap2c) frente a humano (?)
  E2  molecular 3D recreado: doble hélice; SOX17 se une y enciende PRDM1 (BLIMP1); sin SOX17 → agregado sin CGP (fluorescencia)
  E3  tablero de loci somáticos (endodermo, mesodermo, HOX): BLIMP1 los mantiene apagados; sin BLIMP1 se encienden (920 · 68 %)
  E4  cromatina: nucleosomas que se abren en el potenciador de OCT4 al unirse TFAP2C; KLF4; sin TFAP2C → sin CGP
  E5  trío interdependiente (triángulo), GATA3 como efector de BMP; orden «sin consenso»
  E6  célula 3D con su identidad: OCT4, NANOG, pérdida de SOX2, CD38 en la superficie
  E7  naturaleza de la evidencia: cultivo (in vitro) frente a embrión (correlación)
  E8  retroceso a escala embrionaria: CGP en la región posterior junto al saco vitelino (embrión 3D CS10)
Uso: python3 scripts/ep05_escenas.py <trabajo> [E1,E2,...]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep03_escenas as e3
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, CIAN, TINTA, Vista, Lapiz, texto, tramo, Camara, rotulos, panel, _esfera, cache, an
from ep03_escenas import celulas_marcadas, zona, VERDE, MAG, AZUL

PLAN = json.loads((ROOT / "plans/ep05/ep05_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"] for s in PLAN["shots"]}; b._MARCAS.clear()
_dur0 = b.dur
def dur(sid, cola=0.5): return _dur0(sid, 0.5)                                         # margen final 0,5 s (duración < 3 min)
b.dur = dur; tv = b.tv
GRIS = (90, 96, 112); SOXC = (255, 150, 80); BLC = (120, 200, 255); TFC = (200, 130, 255); GAC = (255, 210, 90)


def fondo(): return Image.new("RGB", (W, H), (6, 8, 16))
def mol(col, rx, ry=None): return cache(("mol5", col, rx, ry), lambda: _esfera(int(2 * rx), int(2 * (ry or rx)), col))
def pega(img, spr, q): img.paste(spr, (int(q[0] - spr.width / 2), int(q[1] - spr.height / 2)), spr)


def nodo(L, T, q, nom, col, a, r=58, fs=30):
    if a <= 0.02: return
    L.circ(q, r, col, 0.18 * a, col, 4); texto(T, q, nom, fs, col, a)


def flecha(L, p0, p1, col, a, w=5, r0=62, r1=62, inhibe=False):
    if a <= 0.02: return
    p0, p1 = np.array(p0, float), np.array(p1, float); d = (p1 - p0) / np.linalg.norm(p1 - p0); n = np.array((-d[1], d[0]))
    q0, q1 = p0 + d * r0, p1 - d * r1; L.linea([tuple(q0), tuple(q1)], col, w, a)
    if inhibe: L.linea([tuple(q1 + n * 18), tuple(q1 - n * 18)], col, w + 1, a)
    else: L.poly([tuple(q1 + d * 4), tuple(q1 - d * 24 + n * 12), tuple(q1 - d * 24 - n * 12)], col, a)


# ── E1 · circuito del ratón frente al humano ──────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); t3 = tv(sid, "Prdm1, Prdm14"); th = tv(sid, "Los modelos celulares") - 0.6; tm = tv(sid, "Los modelos celulares")
    img = fondo(); L = Lapiz(); a = tramo(t, t3, t3 + 0.8)
    tri = [np.array(p) for p in ((300, 760), (180, 980), (420, 980))]
    for (q, nom) in zip(tri, ("Prdm1", "Prdm14", "Tfap2c")): nodo(L, T, tuple(q), nom, VERDE, a)
    for i in range(3): flecha(L, tri[i], tri[(i + 1) % 3], VERDE, a * 0.7, 3)
    ah = tramo(t, th, th + 0.8); tri2 = [q + (480, 0) for q in tri]
    for q in tri2: nodo(L, T, tuple(q), "?", (150, 160, 180), ah * (1 - 0.6 * tramo(t, tm, tm + 0.8)))
    img = L.sobre(img); tf = Te - 0.3
    texto(T, (300, 640), "ratón", 36, TINTA, a); texto(T, (780, 640), "humano", 36, TINTA, ah)
    rotulos(T, Vista(), t, [("modelo: ratón", (300, 760), (60, 420), "lm", t3)], 0.6, tf, an.font(34))
    texto(T, (1020, 1860), "esquema", 26, TINTA, 0.75, "rm")
    return img


# ── E2 · SOX17 → PRDM1 (BLIMP1) ───────────────────────────────────────────────────────────────────────────────
def helice(L, x0, x1, y, a, fase, col1=(110, 130, 190), col2=(150, 120, 200), resaltar=None):
    xs = np.linspace(x0, x1, 260); amp = 34
    for k, (c, f) in enumerate(((col1, 0), (col2, np.pi))):
        ys = y + amp * np.sin(xs / 38 + fase + f); L.linea(list(zip(xs, ys)), c, 9, a)
    for x in xs[::9]:
        y1 = y + amp * np.sin(x / 38 + fase); y2 = y + amp * np.sin(x / 38 + fase + np.pi)
        on = resaltar is not None and resaltar[0] < x < resaltar[1]
        L.linea([(x, y1), (x, y2)], resaltar[2] if on else (80, 90, 120), 4, a * (1 if on else 0.6))


def E2(t, T):
    sid = "E2"; Te = dur(sid); ts = tv(sid, "El primer protagonista"); tn = tv(sid, "Sin SOX17"); tp = tv(sid, "y SOX17 es necesario")
    img = fondo(); L = Lapiz(); fase = 0.4 * t; ap = tramo(t, tp, tp + 0.8)
    helice(L, 60, 1020, 820, 1.0, fase, resaltar=(620, 900, BLC) if ap > 0 else None)
    if ap > 0: L.rect(620, 760, 900, 880, BLC, 0.14 * ap)
    img = L.sobre(img)
    u = tramo(t, ts + 0.3, ts + 1.6); pega(img, mol(SOXC, 52, 44), (380 + 0 * u, 560 + 230 * u))           # SOX17 se une
    an_ = tramo(t, tn, tn + 0.6)                                                                    # sin SOX17: agregado sin CGP
    fb, pts = cache("agreg5", e3._agregado)
    if an_ > 0:
        ag = celulas_marcadas(fb.copy(), pts, VERDE, 1 - tramo(t, tn + 0.6, tn + 1.6), r=10).crop((240, 700, 840, 1300)).resize((420, 420))
        ag = Image.blend(Image.new("RGB", ag.size, (6, 8, 16)), ag, an_); img.paste(ag, (330, 1180))
        texto(T, (540, 1640), "sin SOX17", 34, SOXC, an_)
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("SOX17", (380, 790), (60, 520), "lm", ts + 1.2)], 0.6, tf, an.font(36))
    rotulos(T, Vista(), t, [("PRDM1 (BLIMP1)", (760, 820), (1020, 520), "rm", tp + 0.6)], 0.6, tf, an.font(36))
    texto(T, (60, 420), "modelo celular humano · in vitro", 32, TINTA, tramo(t, 1.0, 1.4) * (1 - tramo(t, tf, tf + 0.3)), "lm")
    texto(T, (60, 1860), "recreación molecular · proporciones no a escala", 26, TINTA, 0.75, "lm")
    return img


# ── E3 · BLIMP1, el guardián ──────────────────────────────────────────────────────────────────────────────────
def E3(t, T):
    sid = "E3"; Te = dur(sid); tg = tv(sid, "BLIMP1 actúa"); tf_ = tv(sid, "Cuando falta"); t9 = tv(sid, "más de novecientos")
    img = fondo(); L = Lapiz(); filas = (("endodermo", (240, 200, 90)), ("mesodermo", (230, 90, 90)), ("HOX", (120, 220, 200)))
    des = tramo(t, tf_, tf_ + 1.6); rng = np.random.default_rng(3)
    for i, (nom, col) in enumerate(filas):
        y = 760 + 230 * i; texto(T, (60, y), nom, 32, col, tramo(t, 0.6, 1.2), "lm")
        for k in range(12):
            x = 330 + 58 * k; on = des * (rng.uniform() < 0.8)
            L.rect(x - 20, y - 26, x + 20, y + 26, col if on > 0.5 else GRIS, 0.35 + 0.6 * on)
    ab = tramo(t, tg, tg + 0.6) * (1 - des)                                                         # BLIMP1 cubre los loci
    img = L.sobre(img)
    if ab > 0:
        for i in range(3):
            g = mol(BLC, 44, 40); g.putalpha(g.getchannel("A").point(lambda p: int(p * ab))); pega(img, g, (300 + 0, 760 + 230 * i))
    a9 = tramo(t, t9, t9 + 0.6)
    texto(T, (540, 1520), "920 genes alterados", 44, TINTA, a9); texto(T, (540, 1590), "68 % desreprimidos", 44, ORO, tramo(t, t9 + 1.2, t9 + 1.8))
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("BLIMP1", (300, 760), (60, 520), "lm", tg + 0.4), ("genes somáticos", (650, 760), (1020, 520), "rm", tg + 0.8)], 0.6, tf_ + 0.2, an.font(36))
    texto(T, (60, 1860), "esquema · datos de Irie et al., 2015 (células humanas en cultivo)", 26, TINTA, 0.75, "lm")
    return img


# ── E4 · TFAP2C abre la cromatina ─────────────────────────────────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); tt = tv(sid, "El tercer protagonista"); tk = tv(sid, "la formación de células germinales desaparece")
    to = tv(sid, "TFAP2C ayuda a abrir"); tkl = tv(sid, "favorece la expresión"); img = fondo(); L = Lapiz()
    ab = tramo(t, to, to + 1.6); xs = np.linspace(80, 1000, 15)
    pts = []
    for i, x in enumerate(xs):
        dc = abs(i - 7); sep = ab * max(0, 3 - dc) * 22                                               # el potenciador (centro) se abre
        pts.append((x + np.sign(i - 7) * sep, 820 + 40 * np.sin(i * 1.3) * (1 - 0.6 * ab * (dc < 3))))
    L.linea(pts, (150, 130, 200), 4, 1.0)
    if ab > 0: L.rect(470, 760, 610, 880, (255, 220, 120), 0.14 * ab)
    img = L.sobre(img)
    for i, q in enumerate(pts):
        if ab > 0.5 and abs(i - 7) < 2: continue
        pega(img, mol((200, 150, 170), 30, 26), q)
    pega(img, mol(TFC, 40, 36), (540, 600 + 200 * tramo(t, to - 0.2, to + 1.0)))
    ak = tramo(t, tkl, tkl + 0.6)
    if ak > 0: L2 = Lapiz(); L2.circ((540, 1100), 46, (120, 255, 200), 0.3 * ak, (120, 255, 200), 4); img = L2.sobre(img); texto(T, (540, 1100), "KLF4", 30, (120, 255, 200), ak)
    akn = tramo(t, tk - 0.4, tk + 0.4) * (1 - tramo(t, to - 0.6, to))
    if akn > 0:
        fb, pts2 = cache("agreg5", e3._agregado); ag = fb.crop((240, 700, 840, 1300)).resize((420, 420)); img.paste(Image.blend(Image.new("RGB", ag.size, (6, 8, 16)), ag, akn), (330, 1250))
        texto(T, (540, 1710), "sin TFAP2C", 34, TFC, akn)
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("TFAP2C", (540, 600 + 200 * tramo(t, to - 0.2, to + 1.0)), (60, 520), "lm", tt + 0.4)], 0.6, tf, an.font(36))
    rotulos(T, Vista(), t, [("potenciador de OCT4", (540, 820), (1020, 1000), "rm", to + 1.2)], 0.6, tf, an.font(34))
    texto(T, (60, 1860), "recreación molecular · cromatina y nucleosomas no a escala", 26, TINTA, 0.75, "lm")
    return img


# ── E5 · un trío interdependiente ─────────────────────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); tc = tv(sid, "Aquí no hay consenso"); ta = tv(sid, "Algunos estudios"); tpar = tv(sid, "otros lo describen")
    tt = tv(sid, "Lo más prudente"); tg = tv(sid, "como GATA3"); img = fondo(); L = Lapiz()
    A, B_, C = np.array((540, 760)), np.array((300, 1160)), np.array((780, 1160)); G = np.array((540, 1500))
    for q, nom, col in ((A, "TFAP2C", TFC), (B_, "SOX17", SOXC), (C, "BLIMP1", BLC)): nodo(L, T, tuple(q), nom, col, tramo(t, 0.5, 1.2), 72, 28)
    a1 = tramo(t, ta, ta + 0.6) * (1 - tramo(t, tpar, tpar + 0.5)); flecha(L, A, B_, ORO, a1, r0=76, r1=76)
    a2 = tramo(t, tt, tt + 0.8)
    for p, q in ((A, B_), (B_, C), (C, A)):
        flecha(L, p, q, TINTA, a2 * 0.8, 4, 76, 76); flecha(L, q, p, TINTA, a2 * 0.8, 4, 76, 76)
    ag = tramo(t, tg, tg + 0.6); nodo(L, T, tuple(G), "GATA3", GAC, ag, 64, 28)
    for q in (A, B_, C): flecha(L, G, q, GAC, ag * 0.7, 3, 68, 76)
    if ag > 0: texto(T, (540, 1720), "BMP", 34, (255, 196, 70), ag); flecha(L, (540, 1700), G, (255, 196, 70), ag, 4, 20, 66)
    img = L.sobre(img); tf = Te - 0.3
    texto(T, (540, 480), "sin consenso", 40, ORO, tramo(t, tc, tc + 0.6) * (1 - tramo(t, tf, tf + 0.3)))
    texto(T, (1020, 1860), "esquema", 26, TINTA, 0.75, "rm")
    return img


# ── E6 · la identidad resultante ──────────────────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); to = tv(sid, "expresa OCT4"); ts = tv(sid, "pierde SOX2"); tc = tv(sid, "la proteína CD38")
    img = fondo(); ang = 0.25 * t
    cel = cache("cel6", lambda: _esfera(620, 600, (160, 176, 214))); pega(img, cel, (540, 1000))
    nuc = cache("nuc6", lambda: _esfera(260, 240, (88, 76, 160))); pega(img, nuc, (540 + 30 * np.cos(ang), 1000 + 10 * np.sin(ang)))
    L = Lapiz(); ac = tramo(t, tc, tc + 1.0)
    for k in range(28):
        a_ = k / 28 * 2 * np.pi + ang; q = (540 + 302 * np.cos(a_), 1000 + 292 * np.sin(a_))
        if np.cos(a_ - 0.3) > -0.9: L.circ(q, 11, (255, 120, 180), ac * (0.6 + 0.4 * np.cos(a_)))
    for k, (nom, col, t0, sale) in enumerate((("OCT4", VERDE, to, False), ("NANOG", (120, 255, 220), to + 0.5, False), ("SOX2", (230, 230, 120), ts, True))):
        a = tramo(t, t0, t0 + 0.5) * ((1 - tramo(t, t0 + 0.4, t0 + 1.6)) if sale else 1)
        q = (470 + 70 * k, 980 + 30 * (k % 2)); L.circ(q, 16, col, a)
    img = L.sobre(img); tf = Te - 0.3
    rotulos(T, Vista(), t, [("OCT4", (470, 980), (60, 520), "lm", to), ("NANOG", (540, 1010), (60, 600), "lm", to + 0.5)], 0.6, tf, an.font(36))
    rotulos(T, Vista(), t, [("SOX2", (610, 980), (1020, 520), "rm", ts)], 0.6, ts + 2.4, an.font(36))
    rotulos(T, Vista(), t, [("CD38", (540 + 302 * np.cos(ang + 0.0), 1000 + 292 * np.sin(ang + 0.0)), (1020, 1460), "rm", tc + 0.6)], 0.6, tf, an.font(36))
    texto(T, (60, 1860), "recreación 3D · célula germinal humana; proteínas no a escala", 26, TINTA, 0.75, "lm")
    return img


# ── E7 · cultivo frente a embrión ─────────────────────────────────────────────────────────────────────────────
def E7(t, T):
    sid = "E7"; Te = dur(sid); tc = tv(sid, "casi todo procede"); te_ = tv(sid, "En el embrión humano"); img = fondo()
    ac = tramo(t, tc - 0.2, tc + 0.6); ae = tramo(t, te_ - 0.2, te_ + 0.6)
    p = cache("placa", e3._placa).crop((90, 510, 990, 1410)).resize((460, 460)); img.paste(Image.blend(Image.new("RGB", p.size, (6, 8, 16)), p, ac), (310, 420))
    d = cache("dh5", e3._disco_humano); d2 = d.resize((300, 368)); d2.putalpha(d2.getchannel("A").point(lambda v: int(v * ae))); img.paste(d2, (390, 1150), d2)
    tf = Te - 0.3
    texto(T, (540, 920), "modelo celular humano · in vitro", 34, TINTA, ac); texto(T, (540, 1560), "embrión humano · correlaciones", 34, TINTA, ae)
    texto(T, (60, 1860), "recreaciones · placa de cultivo y disco embrionario humano", 26, TINTA, 0.75, "lm")
    return img


# ── E8 · de vuelta al embrión: junto al saco vitelino ─────────────────────────────────────────────────────────
def E8(t, T):
    sid = "E8"; Te = dur(sid); img = fondo(); z = 2.2 - 0.6 * tramo(t, 0.2, 2.6)
    e = b.emb3d(10.3); w, h = int(e.width * z * 0.9), int(e.height * z * 0.9); es = e.resize((w, h)); pega(img, es, (540, 1000))
    L = Lapiz(); rng = np.random.default_rng(8)
    for k in range(12):                                                                              # CGP en la pared posterior del saco
        q = (540 + w * 0.06 + rng.normal(0, 18) * z, 1000 + h * 0.08 + rng.normal(0, 14) * z); L.circ(q, 6 * z, ORO, tramo(t, 1.0, 1.6), (255, 240, 200), 1)
    img = L.sobre(img); tf = Te - 0.3
    rotulos(T, Vista(), t, [("saco vitelino", (540, 1000 + h * 0.2), (60, 1500), "lm")], 2.6, tf, an.font(36))
    texto(T, (60, 1860), "recreación 3D · embrión de ~4 semanas con su saco vitelino", 26, TINTA, 0.75, "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7, "E8": E8}
b.ESC = ESC; b.PIE = {}
b.componer = lambda lim, tx, histo=False, sid=None: np.asarray(an._composite(lim, tx)); b.HISTO = set()

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
