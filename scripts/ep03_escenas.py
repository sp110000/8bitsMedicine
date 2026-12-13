"""EP03 «El origen celular» — escenas E1–E8 (1080×1920, 24 fps).

Lenguajes visuales (PROTOCOLO §5–§6), nivel de realismo por plano:
  E1, E7  ilustración médica clásica (corte sagital del disco humano con amnios y saco vitelino) — rotulado «esquema»
  E2      inmunofluorescencia recreada: corte sagital del cilindro embrionario de ratón (E6,5 → E7,25), Prdm1 en verde
  E3      inmunofluorescencia recreada: disco de cerdo en montaje completo (vista dorsal), recuento ~60 → >300
  E4      inmunofluorescencia recreada: corte sagital de disco de macaco con amnios naciente y frontera amnios-epiblasto
  E5      macrofotografía 3D recreada del disco humano en gastrulación (CS7, n = 1) + marco de 14 días
  E6      macrofotografía recreada de placa de cultivo → agregado en fluorescencia (hPGCLC)
  E8      señal que llega desde fuera a la célula competente (transición a EP04)
Todas las recreaciones llevan pie con el tipo de imagen y de corte, y recuadro de localización cuando es un corte.

Uso: python3 scripts/ep03_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep02_escenas as b
from ep02_escenas import (W, H, BG, ORO, CIAN, TINTA, Vista, Lapiz, texto, tramo, Camara, rotulos, panel, plano, _esfera, cache, an)

PLAN = json.loads((ROOT / "plans/ep03/ep03_narracion.json").read_text())
b.TXT = {s["id"]: s["narration"] for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
VERDE = (90, 255, 140); MAG = (255, 80, 200); AZUL = (70, 110, 255)
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)


# ── microscopía de fluorescencia recreada ─────────────────────────────────────────────────────────────────────
def _nucleos(masc, dens, rng, r=7.0):
    ys, xs = np.nonzero(masc[::3, ::3]); n = int(len(xs) * 9 * dens / (r * r * 3.2))
    i = rng.choice(len(xs), min(n, len(xs)), replace=False); return np.stack([xs[i] * 3 + rng.uniform(0, 3, len(i)), ys[i] * 3 + rng.uniform(0, 3, len(i))], 1)


def fluo_base(capas, seed=0):
    """capas: [(máscara, densidad, color)] → campo de núcleos (DAPI u otros canales) sobre fondo negro, con desenfoque óptico."""
    rng = np.random.default_rng(seed); acc = np.zeros((H, W, 3), np.float32)
    for m, dens, col in capas:
        P = _nucleos(m, dens, rng); im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
        for x, y in P:
            rx, ry = rng.uniform(5, 8), rng.uniform(4, 6.5); a = rng.uniform(0, np.pi)
            d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=int(rng.uniform(120, 230)))
        a = np.asarray(im.filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
        acc += a[..., None] * np.array(col, np.float32)[None, None]
        acc += np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6)), np.float32)[..., None] / 255 * np.array(col) * 0.10
    ruido = rng.normal(0, 3.5, (H, W, 1)); return Image.fromarray(np.clip(acc + 6 + ruido, 0, 255).astype(np.uint8))


def celulas_marcadas(img, pts, col, a, r=11):
    """Células positivas (citoplasma marcado + halo) sobre el campo, intensidad a∈[0,1]."""
    if a <= 0.02 or len(pts) == 0: return img
    lay = Image.new("RGB", (W, H), (0, 0, 0)); d = ImageDraw.Draw(lay)
    for x, y in pts: d.ellipse((x - r, y - r, x + r, y + r), fill=tuple(int(c * a) for c in col))
    g = lay.filter(ImageFilter.GaussianBlur(2.2)); h = lay.filter(ImageFilter.GaussianBlur(14))
    out = np.asarray(img, np.float32) + np.asarray(g, np.float32) + 0.6 * np.asarray(h, np.float32)
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def puntos_en(masc, n, seed, sep=20):
    rng = np.random.default_rng(seed); ys, xs = np.nonzero(masc); P = []
    for _ in range(n * 40):
        if len(P) >= n: break
        k = rng.integers(len(xs)); p = np.array((xs[k], ys[k]), float)
        if all(np.hypot(*(p - q)) > sep for q in P): P.append(p)
    return np.array(P)


def elip(cx, cy, rx, ry): return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 < 1


PIE = {"E2": "recreación de inmunofluorescencia · corte sagital de embrión de ratón",
       "E3": "recreación de inmunofluorescencia · disco de cerdo, montaje completo (vista dorsal)",
       "E4": "recreación de inmunofluorescencia · corte sagital de disco de macaco",
       "E5": "recreación 3D · disco embrionario humano en gastrulación (vista dorsal)",
       "E6": "recreación · placa de cultivo y agregado celular (fluorescencia)"}


# ── ilustración clásica: corte sagital del disco humano (E1, E7) ──────────────────────────────────────────────
def _ilustracion():
    """Corte sagital esquemático (craneal a la izquierda, caudal a la derecha) en estilo de ilustración médica clásica."""
    sc = 2; im = Image.new("RGB", (W * sc, H * sc), (238, 230, 214)); d = ImageDraw.Draw(im); S = lambda *v: tuple(x * sc for x in v)
    papel = np.asarray(im, np.float32) + np.random.default_rng(3).normal(0, 4, (H * sc, W * sc, 1))
    im = Image.fromarray(np.clip(papel, 0, 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.ellipse(S(160, 560, 920, 1090), fill=(214, 226, 236), outline=(90, 110, 140), width=6)              # cavidad amniótica
    d.ellipse(S(170, 1010, 910, 1620), fill=(246, 226, 168), outline=(150, 120, 60), width=6)              # saco vitelino
    d.rounded_rectangle(S(170, 1000, 910, 1052), 40, fill=(126, 150, 214), outline=(60, 80, 140), width=4)  # epiblasto
    d.rounded_rectangle(S(180, 1052, 900, 1078), 20, fill=(236, 200, 110), outline=(150, 120, 60), width=3)  # hipoblasto
    d.polygon(S(700, 1000, 760, 1000, 745, 1060, 715, 1060), fill=(108, 128, 200))                        # estría primitiva (posterior)
    d.ellipse(S(880, 980, 1010, 1100), fill=(214, 186, 196), outline=(120, 90, 110), width=4)             # pedículo de fijación
    im = im.filter(ImageFilter.GaussianBlur(1.2)).resize((W, H), Image.LANCZOS)
    return im


REF_H = {"epiblasto_post": (800, 1026), "amnios_post": (845, 800), "frontera": (895, 1004), "estria": (730, 1030),
         "amnios": (540, 600), "epiblasto": (400, 1026)}


def zona(img, q, r, col, a, borde=True):
    if a <= 0.02: return img
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).ellipse((q[0] - r, q[1] - r, q[0] + r, q[1] + r), fill=255)
    m = m.filter(ImageFilter.GaussianBlur(r * 0.45)).point(lambda p: int(p * 0.6 * a))
    img = Image.composite(Image.new("RGB", (W, H), col), img, m)
    if borde:
        L = Lapiz(); th = np.linspace(0, 2 * np.pi, 41)
        for k in range(0, 40, 2): L.linea([(q[0] + r * np.cos(th[k]), q[1] + r * np.sin(th[k])), (q[0] + r * np.cos(th[k + 1]), q[1] + r * np.sin(th[k + 1]))], col, 3, a)
        img = L.sobre(img)
    return img


def E1(t, T):
    sid = "E1"; img = cache("ilus", _ilustracion).copy(); Te = dur(sid)
    img = zona(img, (840, 960), 120, (200, 120, 60), tramo(t, 1.2, 2.2) * (0.85 + 0.15 * np.sin(5 * t)), borde=True)
    rotulos(T, Vista(), t, [("origen no observado", (840, 960), (1020, 1260), "rm")], 2.2, Te - 0.3, an.font(36))
    texto(T, (540, 440), "esquema", 34, TINTA, tramo(t, 0.9, 1.2) * (1 - tramo(t, Te - 0.3, Te)))
    return img


# ── E2 · ratón: cilindro embrionario (corte sagital) ──────────────────────────────────────────────────────────
def _raton():
    ext = elip(540, 1050, 250, 540) & ~elip(540, 1050, 232, 522)                           # endodermo visceral
    ring = elip(540, 1050, 232, 522) & ~elip(540, 1050, 172, 462)
    epi = ring & (YY > 960); exe = ring & (YY <= 960)
    base = fluo_base([(ext, 0.9, (60, 80, 200)), (epi, 1.6, AZUL), (exe, 1.2, (60, 90, 220))], seed=5)
    prox_post = epi & (XX > 650) & (YY < 1080); estria = epi & (XX > 640) & (YY > 1000)
    alant = elip(760, 905, 60, 48)
    seis = puntos_en(prox_post, 6, 1, 26); cuarenta = puntos_en(elip(760, 930, 85, 70) & (ring | alant | ext), 45, 2, 14)
    return base, seis, cuarenta, estria, alant


def loc_raton():
    """Cilindro embrionario de ratón (3D, vista lateral) con el plano sagital."""
    im = Image.new("RGBA", (300, 420), (0, 0, 0, 0)); im.alpha_composite(_esfera(170, 380, (226, 204, 196)), (65, 20)); return plano(im, (0.5, 0.02), (0.5, 0.98))


def E2(t, T):
    sid = "E2"; base, seis, cuarenta, estria, alant = cache("raton", _raton); Te = dur(sid)
    t6 = tv(sid, "unas seis células"); t45 = tv(sid, "Después, un grupo"); tes = tv(sid, "La estría primitiva es")
    cam = Camara([(0, 0, (540, 1050), 0.95), (t45 - 0.6, t45 + 0.8, (740, 960), 1.7)]); c, z, mov = cam(t); v = Vista(c, z)
    img = base.copy()
    a6 = tramo(t, t6, t6 + 0.8) * (1 - tramo(t, t45, t45 + 0.8)); img = celulas_marcadas(img, seis, VERDE, a6)
    a45 = tramo(t, t45 + 0.4, t45 + 1.4); n = int(np.clip((t - t45 - 0.4) / 1.2, 0, 1) * 45)
    img = celulas_marcadas(img, cuarenta[:max(n, 0)], VERDE, a45, r=9)
    if tramo(t, t45, t45 + 1) > 0:
        img = Image.composite(Image.new("RGB", (W, H), (160, 60, 60)), img, Image.fromarray((alant * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(10)).point(lambda p: int(p * 0.35 * tramo(t, t45, t45 + 1))))
    ae = tramo(t, tes, tes + 0.8)
    if ae > 0:
        img = Image.composite(Image.new("RGB", (W, H), (200, 200, 255)), img, Image.fromarray((estria * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(4)).point(lambda p: int(p * 0.28 * ae)))
    img = b.vista_img(img, v, fondo=(6, 6, 10))
    img = panel(img, (760, 400, 1020, 700), cache("loc_raton", loc_raton), tramo(t, 0.6, 1.2), T, "E6,5")
    tf = Te - 0.3
    rotulos(T, v, t, [("modelo: ratón", (540, 1550), (60, 420), "lm")], 0.9, tf, an.font(36))
    rotulos(T, v, t, [("Prdm1", tuple(seis[0]), (60, 760), "lm", t6 + 0.6), ("~6 células", tuple(seis[0]), (60, 820), "lm", t6 + 0.9)], 0.9, t45 - 0.6, an.font(36))
    rotulos(T, v, t, [("~45 precursores", (760, 930), (60, 760), "lm"), ("alantoides", (760, 905), (60, 1400), "lm")], t45 + 0.8, tf, an.font(36))
    rotulos(T, v, t, [("estría primitiva", (700, 1150), (1020, 1500), "rm")], max(t45 + 0.8, tes + 0.6), tf, an.font(36))
    return img


# ── E3 · cerdo: disco plano (montaje completo) ────────────────────────────────────────────────────────────────
def _cerdo():
    disco = elip(540, 1040, 330, 420); post = disco & (YY > 1240)
    base = fluo_base([(disco, 1.5, AZUL), (elip(540, 1040, 400, 490) & ~disco, 0.35, (50, 70, 170))], seed=7)
    return base, puntos_en(post, 60, 3, 22), puntos_en(disco & (YY > 1160), 300, 4, 11)


def loc_cerdo():
    im = Image.new("RGBA", (360, 300), (0, 0, 0, 0)); im.alpha_composite(_esfera(330, 150, (226, 206, 190)), (15, 75))
    d = ImageDraw.Draw(im); d.ellipse((150, 115, 210, 185), fill=(150, 90, 110, 255)); d.rectangle((140, 105, 220, 195), outline=ORO + (255,), width=3); return im


def E3(t, T):
    sid = "E3"; base, sesenta, trescientas = cache("cerdo", _cerdo); Te = dur(sid)
    t60 = tv(sid, "primero, alrededor"); t300 = tv(sid, "pocos días después")
    img = base.copy(); a1 = tramo(t, t60 - 0.2, t60 + 0.6)
    k = int(np.clip((t - t300) / 1.4, 0, 1) * 300); pts = trescientas[:k] if k > 60 else sesenta
    img = celulas_marcadas(img, pts, VERDE, a1, r=6 if k > 60 else 10)
    img = panel(img, (760, 400, 1020, 640), cache("loc_cerdo", loc_cerdo), tramo(t, 0.6, 1.2), T, "disco sobre el blastocisto")
    tf = Te - 0.3; ne = "~60" if k <= 60 else (f"{k}" if k < 300 else ">300")
    if a1 > 0: texto(T, (540, 1610), ne + " células germinales", 40, VERDE, a1)
    rotulos(T, Vista(), t, [("modelo: cerdo", (540, 650), (60, 420), "lm"), ("disco plano", (220, 1040), (60, 760), "lm"),
                            ("epiblasto posterior", (540, 1330), (1020, 1520), "rm", t60)], 1.0, tf, an.font(36))
    return img


# ── E4 · macaco: amnios naciente y frontera ───────────────────────────────────────────────────────────────────
def _macaco():
    yc = 1040; epi = (np.abs(YY - (yc + 0.0004 * (XX - 540) ** 2)) < 26) & (np.abs(XX - 540) < 330)
    hip = (np.abs(YY - (yc + 40 + 0.0004 * (XX - 540) ** 2)) < 12) & (np.abs(XX - 540) < 320)
    amn = elip(540, yc - 30, 345, 300) & ~elip(540, yc - 30, 330, 285) & (YY < yc - 10)
    base = fluo_base([(epi, 1.7, AZUL), (hip, 1.1, (80, 100, 210)), (amn, 1.0, (70, 100, 230))], seed=9)
    amn_post = amn & (XX > 640) & (YY > 820); front = elip(868, 1012, 40, 40) & (epi | amn)
    return base, puntos_en(amn_post, 14, 5, 18), puntos_en(front, 7, 6, 14)


def loc_macaco():
    im = Image.new("RGBA", (380, 380), (0, 0, 0, 0)); im.alpha_composite(_esfera(340, 340, (226, 214, 200)), (20, 20))
    d = ImageDraw.Draw(im); d.ellipse((150, 150, 230, 230), fill=(170, 120, 140, 255)); return plano(im, (0.25, 0.5), (0.75, 0.5))


def E4(t, T):
    sid = "E4"; base, amn_pts, fr_pts = cache("macaco", _macaco); Te = dur(sid)
    ta = tv(sid, "en el amnios naciente"); tf_ = tv(sid, "Y en la frontera")
    cam = Camara([(0, 0, (540, 980), 1.0), (tf_ - 0.4, tf_ + 1.0, (840, 960), 1.8)]); c, z, mov = cam(t); v = Vista(c, z)
    img = celulas_marcadas(base.copy(), amn_pts, VERDE, tramo(t, ta, ta + 0.8)); img = celulas_marcadas(img, fr_pts, MAG, tramo(t, tf_ + 0.8, tf_ + 1.6), r=10)
    img = b.vista_img(img, v, fondo=(6, 6, 10))
    img = panel(img, (760, 400, 1020, 660), cache("loc_macaco", loc_macaco), tramo(t, 0.6, 1.2), T, "blastocisto implantado")
    tf = Te - 0.3
    rotulos(T, v, t, [("modelo: macaco", (540, 700), (60, 420), "lm"), ("amnios", (760, 830), (60, 760), "lm", ta)], 1.0, tf_ - 0.4, an.font(36))
    rotulos(T, v, t, [("frontera amnios-epiblasto", (868, 1012), (60, 1400), "lm")], tf_ + 1.0, tf, an.font(36))
    return img


# ── E5 · humano: 14 días; un único embrión (CS7) ──────────────────────────────────────────────────────────────
def _disco_humano():
    """Disco humano CS7 en vista dorsal: superficie 3D sombreada con textura celular fina y estría primitiva."""
    w, h = 620, 760; yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X = (xx - w / 2) / (w / 2); Y = (yy - h / 2) / (h / 2)
    r2 = X ** 2 + Y ** 2; m = r2 < 1; Z = np.sqrt(np.clip(1 - r2, 0, 1)) * 0.35
    rng = np.random.default_rng(11); tex = np.asarray(Image.fromarray((rng.uniform(0, 255, (h // 3, w // 3))).astype(np.uint8)).resize((w, h), Image.BICUBIC).filter(ImageFilter.GaussianBlur(1.2)), np.float32) / 255
    surco = np.exp(-((X) / 0.035) ** 2) * (Y > 0.0) * (Y < 0.85); nodo = np.exp(-((X) ** 2 + (Y - 0.0) ** 2) / 0.004)
    Z = Z - 0.06 * surco + 0.04 * nodo + 0.012 * tex
    gy, gx = np.gradient(Z); n = np.dstack([-gx * 60, -gy * 60, np.ones_like(Z)]); n /= np.linalg.norm(n, axis=2, keepdims=True)
    L = np.array([-0.45, -0.55, 0.7]); L /= np.linalg.norm(L); dif = np.clip((n * L).sum(2), 0, 1)
    col = np.array((232, 204, 192), np.float32); rgb = col * (0.30 + 0.70 * dif)[..., None] + 255 * 0.25 * dif[..., None] ** 30
    a = np.clip((1 - r2) * 25, 0, 1) * 255 * m
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")


def E5(t, T):
    sid = "E5"; Te = dur(sid); img = Image.new("RGB", (W, H), (8, 10, 16)); L = Lapiz()
    t14 = tv(sid, "a catorce días"); tu = tv(sid, "En un único embrión")
    x = lambda d: 120 + d / 21 * 840; ya = 560; ae = tramo(t, 0.6, 1.3)                                    # eje de días 0–21
    L.linea([(x(0), ya), (x(21), ya)], TINTA, 3, ae)
    for d in range(0, 22, 7): L.linea([(x(d), ya - 10), (x(d), ya + 10)], TINTA, 2, ae); texto(T, (x(d), ya + 40), str(d), 30, TINTA, ae)
    texto(T, (x(21) + 10, ya), "días", 28, TINTA, ae * 0.9, "lm")
    a14 = tramo(t, t14, t14 + 0.6)
    if a14 > 0: L.rect(x(14), ya - 70, x(21), ya + 12, (200, 70, 70), 0.30 * a14); L.linea([(x(14), ya - 80), (x(14), ya + 20)], (230, 90, 90), 5, a14)
    img = L.sobre(img)
    ad = tramo(t, tu - 0.4, tu + 0.6)
    if ad > 0:
        dsp = cache("dh", _disco_humano).copy(); dsp.putalpha(dsp.getchannel("A").point(lambda p: int(p * ad))); img.paste(dsp, (230, 860), dsp)
        img = zona(img, (540, 1450), 95, (255, 170, 80), tramo(t, tu + 1.2, tu + 2.2) * (0.85 + 0.15 * np.sin(4 * t)), borde=False)
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("14 días", (x(14), ya - 40), (x(14), 430), "mm", t14)], 1.0, tf, an.font(36))
    rotulos(T, Vista(), t, [("embrión humano · n = 1", (540, 1000), (60, 800), "lm"), ("estría primitiva", (540, 1400), (1020, 1720), "rm")], tu + 0.6, tf, an.font(36))
    return img


# ── E6 · modelo celular: placa de cultivo → agregado (hPGCLC) ────────────────────────────────────────────────
def _placa():
    rng = np.random.default_rng(13); im = Image.new("RGB", (W, H), (14, 14, 18)); d = ImageDraw.Draw(im)
    d.ellipse((90, 510, 990, 1410), fill=(196, 92, 108)); d.ellipse((110, 530, 970, 1390), fill=(214, 120, 128))      # placa con medio
    for _ in range(26):
        x, y = rng.uniform(220, 860), rng.uniform(640, 1280)
        if (x - 540) ** 2 + (y - 960) ** 2 > 400 ** 2: continue
        r = rng.uniform(10, 20); d.ellipse((x - r, y - r, x + r, y + r), fill=(236, 214, 200)); d.ellipse((x - r * 0.4, y - r * 0.6, x, y - r * 0.2), fill=(255, 245, 236))
    im = im.filter(ImageFilter.GaussianBlur(1.0)); L = Lapiz(); L.circ((540, 960), 452, None, 1.0, (235, 235, 245), 4); return L.sobre(im)


def _agregado():
    ag = elip(540, 1000, 300, 300); base = fluo_base([(ag, 1.6, AZUL)], seed=15)
    return base, puntos_en(elip(540, 1000, 270, 270), 70, 8, 18)


def E6(t, T):
    sid = "E6"; Te = dur(sid); tz = tv(sid, "generan células"); tl = tv(sid, "Son un modelo poderoso")
    u = tramo(t, tz - 0.6, tz + 0.8)
    if u < 1:
        v = Vista((540 + 70 * u, 960 - 30 * u), 1 + 5 * u); img = b.vista_img(cache("placa", _placa), v, fondo=(14, 14, 18))
    else: img = Image.new("RGB", (W, H), (0, 0, 0))
    if u > 0:
        fb, pts = cache("agreg", _agregado); f = celulas_marcadas(fb.copy(), pts, VERDE, tramo(t, tz + 0.4, tz + 1.2), r=10)
        img = Image.blend(img, f, u)
        img = panel(img, (760, 400, 1020, 660), cache("loc_placa", lambda: _placa().resize((260, 462)).crop((0, 80, 260, 380)).convert("RGBA")), u, T, "placa de cultivo")
    tf = Te - 0.3
    rotulos(T, Vista(), t, [("modelo celular humano · in vitro", (540, 1300), (60, 420), "lm")], 1.0, tf, an.font(36))
    rotulos(T, Vista(), t, [("hPGCLC", (600, 980), (1020, 1460), "rm")], tz + 1.2, tf, an.font(38))
    return img


# ── E7 · tres hipótesis sobre la ilustración ──────────────────────────────────────────────────────────────────
HIP = [("epiblasto posterior", "epiblasto_post", "un origen en el epiblasto"), ("amnios", "amnios_post", "un origen en el amnios"),
       ("frontera", "frontera", "un progenitor compartido")]


def E7(t, T):
    sid = "E7"; img = cache("ilus", _ilustracion).copy(); Te = dur(sid); tc = tv(sid, "La evidencia actual"); tf = Te - 0.3
    cols = [(70, 110, 220), (60, 160, 150), (200, 100, 40)]
    for i, (nom, ref, frase) in enumerate(HIP):
        t0 = tv(sid, frase); a = tramo(t, t0, t0 + 0.6) * (1 - 0.6 * tramo(t, tc, tc + 0.8))
        img = zona(img, REF_H[ref], 70, cols[i], a)
        rotulos(T, Vista(), t, [(nom, REF_H[ref], (60, 540 + 70 * i) if i < 2 else (1020, 1250), "lm" if i < 2 else "rm", t0)], 0.5, tf, an.font(34))
    ac = tramo(t, tc, tc + 1.0)
    if ac > 0:
        img = zona(img, (850, 950), 140, (210, 110, 50), ac * (0.85 + 0.15 * np.sin(4 * t)), borde=True)
        L = Lapiz()
        for (x0, y0) in ((420, 760), (540, 1300), (1000, 700)):
            p0, p1 = np.array((x0, y0), float), np.array((850, 950), float); p = p0 + (p1 - p0) * (0.15 + 0.6 * ac)
            L.linea([tuple(p0 + (p1 - p0) * 0.15), tuple(p)], (120, 60, 40), 6, ac)
            dv = (p1 - p0) / np.linalg.norm(p1 - p0); nv = np.array((-dv[1], dv[0]))
            L.poly([tuple(p + dv * 22), tuple(p - nv * 12), tuple(p + nv * 12)], (120, 60, 40), ac)
        img = L.sobre(img)
    texto(T, (540, 440), "hipótesis", 40, TINTA, tramo(t, 0.9, 1.2) * (1 - tramo(t, tf, tf + 0.3)))      # título, sin línea guía
    return img


# ── E8 · una señal llega desde fuera ──────────────────────────────────────────────────────────────────────────
def E8(t, T):
    sid = "E8"; Te = dur(sid); img = Image.new("RGB", (W, H), (6, 8, 16)); td = tv(sid, "Y una de ellas")
    cel = cache("cel", lambda: _esfera(420, 400, (150, 170, 210))); nuc = cache("nuc", lambda: _esfera(170, 160, (90, 80, 170)))
    img.paste(cel, (330, 760), cel); img.paste(nuc, (455, 880), nuc)
    L = Lapiz(); rng = np.random.default_rng(21)
    for k in range(40):
        ang = rng.uniform(-0.8, 0.8) + (0 if k % 2 else np.pi); r0 = 700 + rng.uniform(0, 300); sp = rng.uniform(0.25, 0.4)
        r = max(225, r0 - sp * 420 * t); q = (540 + r * np.cos(ang), 960 + r * np.sin(ang))
        hl = k % 7 == 0; L.circ(q, 9 if hl else 6, ORO if hl and t > td else (150, 160, 190), 0.95 if hl else 0.45)
    return L.sobre(img)


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7, "E8": E8}
b.ESC = ESC; b.HISTO = set(PIE); b.PIE = PIE


_ORIG = b.componer
CLAROS = {"E1", "E7"}                                                                   # ilustración sobre papel claro


def _componer(lim, tx, histo=False, sid=None):
    if sid in CLAROS:
        o = b.PIE; b.PIE = {sid: "ilustración esquemática · corte sagital del disco embrionario humano (semanas 2–3)"}
        r = _ORIG(lim, tx, True, sid); b.PIE = o; return r
    if sid in PIE: ImageDraw.Draw(tx).text((60, 1860), PIE[sid], font=an.font(26), fill=an.INK + (190,), anchor="lm")
    return np.asarray(an._composite(lim, tx))


_VELO0 = b.velo
b.componer = _componer; b.HISTO = set(PIE) | CLAROS
b.velo = lambda lim: lim                                                                # fondos oscuros: sin velo
_render0 = b.render


def _velo_sel(sid):
    b.velo = _VELO0 if sid in CLAROS else (lambda lim: lim)


if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    for sid in ids: _velo_sel(sid); b.render(sys.argv[1], [sid], "--prueba" in sys.argv)
