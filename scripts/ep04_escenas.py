"""EP04 «Señalización BMP» — escenas E1–E7 (1080×1920, 24 fps).

Lenguajes visuales (PROTOCOLO §5–§6):
  E1  pantalla dividida: huevo con plasma germinal (ilustración clásica, esquema) / epiblasto de ratón inducido (fluorescencia recreada)
  E2  visualización molecular 3D recreada: BMP → receptor → pSMAD1/5/8 → núcleo; BMP/NODAL → WNT3
  E3  competencia: la misma señal sobre una célula que responde y otra que no
  E4  explantes de epiblasto de cerdo por fase (fluorescencia recreada) y bloqueo de BMP: 0/5
  E5  modelo celular humano: curva cualitativa de competencia (12 h máximo, 18 h pérdida); WNT y ACTIVINA/NODAL
  E6  disco humano 3D con zona semitransparente «inferido» y la evidencia de procedencia
  E7  núcleo: circuito génico que se enciende; ratón ≠ humano
Uso: python3 scripts/ep04_escenas.py <trabajo> [E1,E2,...]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep03_escenas as e3
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, CIAN, TINTA, Vista, Lapiz, texto, tramo, Camara, rotulos, panel, plano, _esfera, cache, an
from ep03_escenas import fluo_base, celulas_marcadas, puntos_en, elip, zona, VERDE, MAG, AZUL, XX, YY

PLAN = json.loads((ROOT / "plans/ep04/ep04_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"] for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
BMPC = (255, 196, 70); NODC = (90, 220, 230); WNTC = (230, 110, 230); FOS = (255, 250, 200)


def fondo(): return Image.new("RGB", (W, H), (6, 8, 16))


# ── E1 · heredado frente a inducido ───────────────────────────────────────────────────────────────────────────
def _huevo():
    im = Image.new("RGBA", (520, 520), (0, 0, 0, 0)); im.alpha_composite(_esfera(480, 480, (214, 200, 170)), (20, 20))
    rng = np.random.default_rng(2); d = ImageDraw.Draw(im)
    for _ in range(260):                                                                     # plasma germinal en el polo vegetal
        a = rng.uniform(0.3 * np.pi, 0.7 * np.pi); r = rng.uniform(150, 228); x, y = 260 + r * np.cos(a), 260 + r * np.sin(a)
        s = rng.uniform(2, 5); d.ellipse((x - s, y - s, x + s, y + s), fill=(120, 70, 40, 230))
    return im.filter(ImageFilter.GaussianBlur(0.6))


def _epiblasto_raton():
    ring = elip(540, 1500, 200, 330) & ~elip(540, 1500, 150, 280); epi = ring & (YY > 1430); exe = ring & (YY <= 1430)
    base = fluo_base([(epi, 1.6, AZUL), (exe, 1.2, (60, 90, 220))], seed=31)
    return base, puntos_en(epi & (YY < 1520) & (np.abs(XX - 540) > 120), 8, 3, 22)


def E1(t, T):
    sid = "E1"; Te = dur(sid); tm = tv(sid, "En moscas"); ti = tv(sid, "se induce"); img = fondo()
    base, pts = cache("epr", _epiblasto_raton); ab = tramo(t, ti - 0.3, ti + 0.6)
    img.paste(base.crop((0, 960, 1080, 1920)), (0, 960))
    img = celulas_marcadas(img, pts, VERDE, tramo(t, ti + 0.6, ti + 1.6))
    L = Lapiz(); rng = np.random.default_rng(5)
    for k in range(26):                                                                       # BMP desde el tejido extraembrionario
        x0 = 540 + rng.uniform(-150, 150); y0 = 1200 + rng.uniform(-40, 40); u = ((t - ti) * 0.35 + k / 26) % 1
        if ab > 0: L.circ((x0 + 0.2 * (x0 - 540) * u, y0 + 200 * u), 6, BMPC, ab * (1 - u) * 0.9)
    L.linea([(0, 960), (1080, 960)], (40, 44, 60), 4, 1.0); img = L.sobre(img)
    ah = tramo(t, tm - 0.2, tm + 0.6); h = cache("huevo", _huevo).copy(); h.putalpha(h.getchannel("A").point(lambda p: int(p * ah))); img.paste(h, (280, 360), h)
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("plasma germinal", (540, 830), (1020, 900), "rm", tm + 0.6)], 0.8, tf, an.font(36))
    texto(T, (60, 330), "mosca · gusano · rana", 30, TINTA, ah * 0.9, "lm"); texto(T, (60, 1010), "mamíferos estudiados", 30, TINTA, ab * 0.9, "lm")
    rotulos(T, Vista(), t, [("inducción", (540, 1480), (60, 1840), "lm", ti + 0.8), ("BMP", (600, 1260), (1020, 1100), "rm", ti + 0.4)], 0.8, tf, an.font(36))
    texto(T, (1020, 330), "esquema", 28, TINTA, ah * 0.8, "rm")
    return img


# ── E2 · de la membrana al núcleo (molecular 3D recreado) ─────────────────────────────────────────────────────
YM, YN = 620.0, 1520.0                                                                       # membrana y envoltura nuclear (mundo)


def _membrana(w=2400):
    im = Image.new("RGBA", (w, 120), (0, 0, 0, 0)); cab = _esfera(22, 22, (210, 170, 150))
    for x in range(0, w, 20):
        im.alpha_composite(cab, (x, 8)); im.alpha_composite(cab, (x + 10, 88))
    d = ImageDraw.Draw(im); d.rectangle((0, 32, w, 88), fill=(120, 96, 90, 150)); return im


def mol(col, rx, ry=None): return cache(("mol", col, rx, ry), lambda: _esfera(int(2 * rx), int(2 * (ry or rx)), col))


def E2(t, T):
    sid = "E2"; Te = dur(sid); tb = tv(sid, "BMP procede"); tu = tv(sid, "Al unirse"); tf_ = tv(sid, "estos fosforilan")
    te = tv(sid, "Las SMAD fosforiladas"); tg = tv(sid, "activan los genes"); tw = tv(sid, "El equilibrio")
    cam = Camara([(0, 0, (540, 820), 1.25), (te - 0.3, te + 2.0, (540, 1320), 1.05)]); c, z, mov = cam(t); v = Vista(c, z)
    img = fondo(); L = Lapiz()
    mem = cache("mem", _membrana); ms = mem.resize((int(mem.width * z), int(mem.height * z))); q = v.s((-660, YM - 60)); img.paste(ms, (int(q[0]), int(q[1])), ms)
    nuc = cache("nucleo", lambda: _esfera(1500, 900, (70, 60, 140))); ns = nuc.resize((int(1500 * z), int(900 * z))); qn = v.s((540 - 750, YN - 60))
    img.paste(ns, (int(qn[0]), int(qn[1])), ns)
    for rx in (360, 720):                                                                     # receptores (dímeros que atraviesan la membrana)
        for dx in (-26, 26):
            r = mol((120, 170, 220), 24, 70).resize((int(48 * z), int(140 * z))); qq = v.s((rx + dx, YM)); img.paste(r, (int(qq[0] - r.width / 2), int(qq[1] - r.height / 2)), r)
    for i, rx in enumerate((360, 720)):                                                       # ligandos BMP (dímero) que bajan y se acoplan
        u = tramo(t, tb + 0.2 * i, tu + 0.4); y = YM - 520 + 440 * u
        for dx in (-16, 16):
            g = mol(BMPC, 20).resize((int(40 * z), int(40 * z))); qq = v.s((rx + dx, y)); img.paste(g, (int(qq[0] - g.width / 2), int(qq[1] - g.height / 2)), g)
    for i, rx in enumerate((360, 720)):                                                       # SMAD: fosforilación (destello) y entrada al núcleo
        fos = tramo(t, tf_, tf_ + 0.4); u = tramo(t, te + 0.2 * i, te + 2.2 + 0.2 * i)
        p0 = np.array((rx, YM + 130.0)); p1 = np.array((540 + (i - 0.5) * 160, YN + 140.0)); p = p0 + (p1 - p0) * u
        s = mol((130, 210, 150), 26).resize((int(52 * z), int(52 * z))); qq = v.s(p); img.paste(s, (int(qq[0] - s.width / 2), int(qq[1] - s.height / 2)), s)
        if fos > 0:
            L.circ(v.s(p + (24, -18)), 9 * z, FOS, fos); L.circ(v.s(p + (24, -18)), 26 * z * (1 - 0.6 * fos), FOS, 0.25 * fos * (1 - tramo(t, tf_ + 0.4, tf_ + 1.0)))
    ag = tramo(t, tg, tg + 0.8)                                                               # genes que se encienden
    for k in range(6):
        qq = v.s((300 + k * 95, YN + 260 + 30 * np.sin(k))); L.circ(qq, 14 * z, VERDE, 0.25 + 0.7 * ag * (0.7 + 0.3 * np.sin(5 * t + k)))
    aw = tramo(t, tw, tw + 0.8)
    if aw > 0:
        for k in range(5):
            qq = v.s((180 + k * 180, YM - 220 + 30 * np.sin(k + t))); L.circ(qq, 9 * z, NODC, aw * 0.9)
        qq = v.s((540, YN + 420)); L.circ(qq, 22 * z, WNTC, aw)
    img = L.sobre(img); tf = Te - 0.3
    rotulos(T, v, t, [("modelo: ratón", (540, YM), (60, 420), "lm")], 0.6, tf, an.font(36))
    rotulos(T, v, t, [("BMP4", (376, YM - 80), (60, 560), "lm", tu), ("receptor BMP", (746, YM), (1020, 560), "rm", tu + 0.3)], 0.6, te - 0.3, an.font(34))
    rotulos(T, v, t, [("pSMAD1/5/8", (460, YN + 140), (60, 900), "lm")], te + 2.0, tf, an.font(36))
    rotulos(T, v, t, [("WNT3", (540, YN + 420), (1020, 1640), "rm", tw + 0.6)], te + 2.0, tf, an.font(36))
    texto(T, (60, 1860), "recreación molecular · proporciones no a escala", 26, TINTA, 0.75, "lm")
    return img


# ── E3 · competencia ──────────────────────────────────────────────────────────────────────────────────────────
def E3(t, T):
    sid = "E3"; Te = dur(sid); tc = tv(sid, "La célula debe"); tv_ = tv(sid, "Y la competencia es"); img = fondo(); L = Lapiz()
    for i, (cx, resp) in enumerate(((290, True), (790, False))):
        c = mol((150, 170, 210) if resp else (110, 116, 130), 190, 180); img.paste(c, (cx - 190, 860 - 180), c)
        n = mol((90, 80, 170) if resp else (70, 70, 90), 72, 66); img.paste(n, (cx - 72, 860 - 66), n)
        rng = np.random.default_rng(3 + i)
        for k in range(16):
            ang = rng.uniform(0, 2 * np.pi); r = max(200, 520 - 120 * (t % 3.2) - 25 * k % 140); L.circ((cx + r * np.cos(ang), 860 + r * np.sin(ang)), 7, BMPC, 0.8)
        if resp: L.circ((cx, 860), 80, VERDE, 0.35 * tramo(t, tc + 0.4, tc + 1.2) * (0.8 + 0.2 * np.sin(5 * t)))
    aw = tramo(t, tv_, tv_ + 0.8); x0, x1, y = 140, 940, 1420                                     # ventana transitoria
    if aw > 0:
        xs = np.linspace(x0, x1, 80); ys = y - 260 * np.exp(-((xs - 560) / 150) ** 2)
        L.linea([(x0, y), (x1, y)], TINTA, 3, aw); L.linea(list(zip(xs[: max(2, int(80 * aw))], ys[: max(2, int(80 * aw))])), ORO, 5, aw)
        texto(T, (x1, y + 40), "tiempo", 28, TINTA, aw, "rm")
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("competencia", (560, 1160), (540, 1700), "mm", tv_ + 0.8)], 0.8, Te - 0.3, an.font(38))
    texto(T, (290, 1110), "responde", 30, VERDE, tramo(t, tc + 0.8, tc + 1.2)); texto(T, (790, 1110), "no responde", 30, (150, 156, 170), tramo(t, tc + 0.8, tc + 1.2))
    return img


# ── E4 · explantes de cerdo ───────────────────────────────────────────────────────────────────────────────────
def _explante(seed, n, w=300, h=230):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); rng = np.random.default_rng(seed)
    m = ((xx - w / 2) / (w * 0.42)) ** 2 + ((yy - h / 2) / (h * 0.40)) ** 2 + 0.15 * np.sin(xx / 17 + seed) * np.cos(yy / 13) < 1
    img = np.zeros((h, w, 3), np.float32); im = Image.new("L", (w, h)); d = ImageDraw.Draw(im); ys, xs = np.nonzero(m[::3, ::3])
    for k in rng.choice(len(xs), min(len(xs), 520), replace=False): x, y = xs[k] * 3, ys[k] * 3; d.ellipse((x - 4, y - 3, x + 4, y + 3), fill=int(rng.uniform(120, 230)))
    a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255; img += a[..., None] * np.array(AZUL)
    gm = Image.new("RGB", (w, h)); dg = ImageDraw.Draw(gm); ys2, xs2 = np.nonzero(m)
    for k in rng.choice(len(xs2), n, replace=False) if n else []: x, y = xs2[k], ys2[k]; dg.ellipse((x - 6, y - 6, x + 6, y + 6), fill=VERDE)
    img += np.asarray(gm.filter(ImageFilter.GaussianBlur(1.5)), np.float32) + 0.5 * np.asarray(gm.filter(ImageFilter.GaussianBlur(9)), np.float32)
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))


def E4(t, T):
    sid = "E4"; Te = dur(sid); t1 = tv(sid, "el epiblasto de la fase"); t2 = tv(sid, "Responde con eficacia"); t3 = tv(sid, "y esa capacidad")
    tb = tv(sid, "Si se bloquea"); t0 = tv(sid, "ninguno de cinco"); img = fondo()
    fases = [(t1, 0, "bilaminar temprana"), (t2, 26, "antes de la estría"), (t3, 7, "gastrulación")]
    ab = tramo(t, tb - 0.2, tb + 0.6)
    for i, (ti, n, nom) in enumerate(fases):
        a = tramo(t, ti, ti + 0.6) * (1 - 0.75 * ab); ex = cache(("ex", i), lambda: _explante(10 + i, n))
        e = ex.point(lambda p: int(p * a)); img.paste(e, (390, 430 + 330 * i)); texto(T, (360, 545 + 330 * i), nom, 30, TINTA, a, "rm")
    if ab > 0:
        for k in range(5):
            ex = cache(("exb", k), lambda: _explante(40 + k, 0, 180, 140)).point(lambda p: int(p * ab)); img.paste(ex, (40 + 205 * k, 1460))
        texto(T, (540, 1680), "0 / 5", 60, VERDE, tramo(t, t0, t0 + 0.6))
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("modelo: cerdo", (540, 540), (60, 330), "lm"), ("explantes", (700, 560), (1020, 330), "rm")], 0.8, tf, an.font(34))
    rotulos(T, Vista(), t, [("inhibición de BMP", (540, 1530), (540, 1410), "mm", tb + 0.4)], 0.8, tf, an.font(36))
    texto(T, (60, 1860), "recreación de inmunofluorescencia · explantes de epiblasto de cerdo cultivados", 26, TINTA, 0.75, "lm")
    return img


# ── E5 · modelo celular humano: ventana de 12–18 h ────────────────────────────────────────────────────────────
def E5(t, T):
    sid = "E5"; Te = dur(sid); t12 = tv(sid, "Hacia las doce horas"); t18 = tv(sid, "y hacia las dieciocho"); tw = tv(sid, "Para adquirir")
    ti = tv(sid, "Si se inhibe BMP"); img = fondo(); L = Lapiz()
    xa = lambda h: 140 + h / 24 * 820; ya = lambda v: 1300 - v * 520; ae = tramo(t, 0.4, 1.2)
    L.linea([(xa(0), ya(0)), (xa(24), ya(0))], TINTA, 3, ae); L.linea([(xa(0), ya(0)), (xa(0), ya(1.05))], TINTA, 3, ae)
    for h_ in range(0, 25, 6): L.linea([(xa(h_), ya(0) - 8), (xa(h_), ya(0) + 8)], TINTA, 2, ae); texto(T, (xa(h_), ya(0) + 40), f"{h_} h", 28, TINTA, ae)
    hs = np.linspace(0, 24, 120); cur = np.exp(-((hs - 12) / 4.2) ** 2)                       # curva cualitativa
    up = int(120 * tramo(t, t12 - 1.0, t18 + 0.6))
    if up > 1: L.linea([(xa(h_), ya(v)) for h_, v in zip(hs[:up], cur[:up])], ORO, 6, 1.0)
    a12 = tramo(t, t12, t12 + 0.5); a18 = tramo(t, t18, t18 + 0.5)
    if a12 > 0: L.circ((xa(12), ya(1)), 12, ORO, a12)
    if a18 > 0: L.circ((xa(18), ya(np.exp(-(6 / 4.2) ** 2))), 12, ORO, a18)
    ai = tramo(t, ti, ti + 0.8)
    if ai > 0: L.linea([(xa(h_), ya(0.12 * v)) for h_, v in zip(hs, cur)], (200, 90, 90), 4, ai)
    aw = tramo(t, tw, tw + 0.6)
    for k, (nom, col) in enumerate((("WNT", WNTC), ("ACTIVINA/NODAL", NODC))):
        if aw > 0:                                                                            # flechas hacia el tramo ascendente (adquisición)
            p0 = np.array((150 + 420 * k, 560.0)); p1 = np.array((xa(9.5), ya(0.75))); d_ = (p1 - p0) / np.linalg.norm(p1 - p0); n_ = np.array((-d_[1], d_[0]))
            L.linea([tuple(p0), tuple(p1 - d_ * 24)], col, 5, aw); L.poly([tuple(p1), tuple(p1 - d_ * 26 + n_ * 12), tuple(p1 - d_ * 26 - n_ * 12)], col, aw)
            texto(T, (150 + 420 * k, 520), nom, 34, col, aw, "lm")
    img = L.sobre(img); tf = Te - 0.3
    texto(T, (xa(12), ya(1) - 40), "12 h", 34, ORO, a12); texto(T, (xa(18) + 30, ya(0.32) - 20), "18 h", 34, ORO, a18, "lm")
    texto(T, (xa(0) - 10, ya(0) + 100), "competencia germinal (relativa) · horas de inducción", 28, TINTA, ae, "lm")
    texto(T, (60, 380), "modelo celular humano · in vitro", 34, TINTA, tramo(t, 1.0, 1.3) * (1 - tramo(t, tf, tf + 0.3)), "lm")
    rotulos(T, Vista(), t, [("inhibición de BMP", (xa(12), ya(0.12)), (1020, 1460), "rm", ti + 0.6)], 0.6, tf, an.font(34))
    texto(T, (60, 1860), "curva cualitativa · máximo y pérdida según Kobayashi et al., 2017", 26, TINTA, 0.75, "lm")
    return img


# ── E6 · en el embrión humano vivo: inferido ──────────────────────────────────────────────────────────────────
def E6(t, T):
    sid = "E6"; Te = dur(sid); ti = tv(sid, "Lo inferimos"); img = fondo()
    dsp = cache("dh", e3._disco_humano); img.paste(dsp, (230, 640), dsp)
    img = zona(img, (540, 1250), 200, BMPC, tramo(t, 0.8, 1.8) * 0.55 * (0.85 + 0.15 * np.sin(3 * t)), borde=True)
    for k, nom in enumerate(("ratón", "cerdo", "modelo humano")):
        a = tramo(t, ti + 0.4 * k, ti + 0.4 * k + 0.5); texto(T, (200 + 340 * k, 1600), nom, 34, TINTA, a)
        L = Lapiz(); L.linea([(200 + 340 * k, 1560), (540 + (k - 1) * 60, 1380)], TINTA, 2, a * 0.6); img = L.sobre(img)
    rotulos(T, Vista(), t, [("inferido", (540, 1250), (1020, 480), "rm")], 1.8, Te - 0.3, an.font(38))
    texto(T, (60, 1860), "recreación 3D · disco humano, vista dorsal · zona inferida, no observada", 26, TINTA, 0.75, "lm")
    return img


# ── E7 · circuito génico: ratón ≠ humano ──────────────────────────────────────────────────────────────────────
def E7(t, T):
    sid = "E7"; Te = dur(sid); th = tv(sid, "Y en el ser humano"); img = fondo()
    n = mol((70, 60, 140), 470, 470); img.paste(n, (70, 490), n); L = Lapiz(); rng = np.random.default_rng(4)
    P = [np.array((540 + 300 * np.cos(a), 960 + 300 * np.sin(a))) for a in np.linspace(0, 2 * np.pi, 7)[:-1]] + [np.array((540, 960))]
    A = [(6, k) for k in range(6)] + [(0, 2), (2, 4), (4, 0), (1, 3)]
    sep = tramo(t, th, th + 1.0)
    for lado, dx, edges in ((0, -1, A), (1, 1, [(6, k) for k in (0, 1, 3, 5)] + [(1, 5), (3, 2), (5, 4)])):
        if lado == 1 and sep <= 0: continue
        off = np.array((dx * 250 * sep, 0)); sc = 1 - 0.45 * sep
        Q = [(p - (540, 960)) * sc + (540, 960) + off for p in P]
        for i, j in edges: L.linea([tuple(Q[i]), tuple(Q[j])], VERDE if lado == 0 else (120, 220, 255), 4, 0.3 + 0.6 * tramo(t, 0.6 + 0.15 * i, 1.4 + 0.15 * i))
        for k, q in enumerate(Q): L.circ(tuple(q), 20 * sc, VERDE if lado == 0 else (120, 220, 255), 0.4 + 0.6 * tramo(t, 0.4 + 0.2 * k, 1.0 + 0.2 * k))
    img = L.sobre(img)
    texto(T, (540 - 250, 1420), "ratón", 34, TINTA, sep); texto(T, (540 + 250, 1420), "humano", 34, TINTA, sep)
    texto(T, (1020, 330), "esquema", 28, TINTA, 0.8, "rm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7}
b.ESC = ESC; b.HISTO = set(); b.PIE = {}
b.componer = lambda lim, tx, histo=False, sid=None: np.asarray(an._composite(lim, tx))
b.HISTO = {"E2"}                                                                         # velo superior: la membrana pasa bajo las marcas

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
