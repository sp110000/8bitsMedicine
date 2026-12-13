"""EP02 «Cronología del desarrollo» — escenas E1–E9 (1080×1920, 24 fps).

Norma de realismo (PROTOCOLO §5), nivel por plano:
  E1 eje comparativo (abstracto) + espécimen CS16 recreado (fotográfico-procedural)
  E2/E3 serie Carnegie recreada (procedural, escala relativa real; referencias UNSW solo de estilo)
  E4 corte H&E recreado del disco (realista) + zona difusa «esquema» (no observado en humanos)
  E5 esquema sagital del plegamiento (proceso no observable en un único corte) — rotulado «esquema»
  E6 corte transversal H&E recreado ~5 semanas con CGP en tránsito (realista)
  E7 gráfico (abstracto, datos Tang 2015)   E8 gónadas H&E recreadas (realista)   E9 eje maestro (abstracto)

Uso: python3 scripts/ep02_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from studio.cine3d import anotaciones as an, carnegie as cg
from studio.cine3d.celula2d import ease
from ep01_e4 import rotulos, tramo, Camara
import ep02_secciones as sec

W, H, FPS = 1080, 1920, 24
BG = (10, 14, 28); ORO = (255, 208, 92); CIAN = (120, 190, 220); GRIS = (110, 118, 140); TINTA = an.INK
PLAN = json.loads((ROOT / "plans/ep02/ep02_narracion.json").read_text())
TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}
VOZ0 = 0.35                                                    # la voz entra 0,35 s después del corte (montaje)


# ── tiempos: marcas reales de la voz A si existen; si no, estimación por caracteres ───────────────────────────
_MARCAS = {}


def _marcas(sid):
    if sid not in _MARCAS:
        try:
            from studio import tts
            a, m = tts.synthesize(TXT[sid], voice="voz_a", speed=1.0); _MARCAS[sid] = (m, len(a) / 24000)
        except Exception:
            n = len(TXT[sid]); _MARCAS[sid] = ([{"text": TXT[sid], "start": 0.0, "end": n / 14.5}], n / 14.5)
    return _MARCAS[sid]


def tv(sid, frase, fin=False):
    """Instante de escena en que la voz dice `frase` (inicio, o fin si fin=True)."""
    m, _ = _marcas(sid); txt = TXT[sid]; ci = txt.find(frase); assert ci >= 0, frase
    ci += len(frase) if fin else 0; pos = 0
    for k in m:
        i = txt.find(k["text"].strip(), pos)
        if i < 0: continue
        j = i + len(k["text"].strip()); pos = j
        if i <= ci <= j: return VOZ0 + k["start"] + (k["end"] - k["start"]) * (ci - i) / max(1, j - i)
    return VOZ0 + m[-1]["end"]


def dur(sid, cola=1.2):
    return VOZ0 + _marcas(sid)[1] + cola


# ── utilidades de imagen ──────────────────────────────────────────────────────────────────────────────────────
class Vista:
    """Cámara 2D: mundo → pantalla con centro c y zoom z."""
    def __init__(self, c=(540, 960), z=1.0): self.c = np.array(c, float); self.z = z
    def s(self, q): q = np.asarray(q, float); return tuple((q - self.c) * self.z + (W / 2, H / 2))


def vista_img(img, v, fondo=BG):
    """Recorta/escala una imagen de mundo (PIL) según la vista."""
    iz = 1 / v.z; a = (iz, 0, v.c[0] - W / 2 * iz, 0, iz, v.c[1] - H / 2 * iz)
    return img.transform((W, H), Image.AFFINE, a, resample=Image.BICUBIC, fillcolor=fondo)


class Lapiz:
    """Dibujo vectorial suavizado (2×) sobre capa RGBA."""
    def __init__(self): self.im = Image.new("RGBA", (2 * W, 2 * H), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
    def linea(self, pts, col, w=3, a=1.0):
        self.d.line([(2 * x, 2 * y) for x, y in pts], fill=tuple(col) + (int(255 * a),), width=int(2 * w), joint="curve")
    def circ(self, q, r, col, a=1.0, borde=None, w=2):
        x, y = q; f = tuple(col) + (int(255 * a),) if col is not None else None
        o = tuple(borde) + (int(255 * a),) if borde is not None else None
        self.d.ellipse((2 * (x - r), 2 * (y - r), 2 * (x + r), 2 * (y + r)), fill=f, outline=o, width=int(2 * w))
    def rect(self, x0, y0, x1, y1, col, a=1.0):
        self.d.rectangle((2 * x0, 2 * y0, 2 * x1, 2 * y1), fill=tuple(col) + (int(255 * a),))
    def poly(self, pts, col, a=1.0):
        self.d.polygon([(2 * x, 2 * y) for x, y in pts], fill=tuple(col) + (int(255 * a),))
    def discont(self, p0, p1, col, w=2, a=1.0, paso=14):
        p0, p1 = np.array(p0, float), np.array(p1, float); L = np.linalg.norm(p1 - p0); n = max(1, int(L / paso))
        for k in range(0, n, 2): self.linea([p0 + (p1 - p0) * k / n, p0 + (p1 - p0) * min(1, (k + 1) / n)], col, w, a)
    def sobre(self, base):
        lay = self.im.resize((W, H), Image.LANCZOS); b = base.convert("RGBA"); b.alpha_composite(lay); return b.convert("RGB")


def texto(T, xy, s, px, col=TINTA, a=1.0, anc="mm"):
    if a > 0.02: T.text(xy, s, font=an.font(px), fill=tuple(col) + (int(232 * a),), anchor=anc)


def lienzo(): return Image.new("RGB", (W, H), BG)


# ── especímenes Carnegie (caché) ──────────────────────────────────────────────────────────────────────────────
_ESP = {}


def esp(s, px_mm):
    k = (s, px_mm)
    if k not in _ESP: _ESP[k] = cg.especimen(s, px_mm)
    return _ESP[k]


def pegar(img, spr, q, escala=1.0, a=1.0):
    """Pega un sprite RGBA centrado en q (pantalla)."""
    if escala != 1.0:
        w, h = max(1, int(spr.width * escala)), max(1, int(spr.height * escala)); spr = spr.resize((w, h), Image.LANCZOS)
    if a < 1: spr = spr.copy(); spr.putalpha(spr.getchannel("A").point(lambda v: int(v * a)))
    img.paste(spr, (int(q[0] - spr.width / 2), int(q[1] - spr.height / 2)), spr)


# ── recuadros de referencia anatómica (orientación del estudiante) ───────────────────────────────────────────
def panel(img, caja, cont, a=1.0, T=None, nota=None):
    """Recuadro oscuro translúcido con borde fino; `cont` (RGBA) se ajusta y centra dentro."""
    if a <= 0.02: return img
    x0, y0, x1, y1 = caja; b = img.convert("RGBA"); lay = Image.new("RGBA", b.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rounded_rectangle(caja, 18, fill=BG + (int(205 * a),), outline=TINTA + (int(110 * a),), width=2); b.alpha_composite(lay)
    c = cont.copy(); c.thumbnail((x1 - x0 - 24, y1 - y0 - (58 if nota else 24)), Image.LANCZOS)
    if a < 1: c.putalpha(c.getchannel("A").point(lambda v: int(v * a)))
    b.alpha_composite(c, (int((x0 + x1 - c.width) / 2), int(y0 + 12 + (y1 - y0 - (58 if nota else 24) - c.height) / 2)))
    if T is not None and nota: texto(T, ((x0 + x1) / 2, y1 - 26), nota, 24, TINTA, a * 0.9)
    return b.convert("RGB")


def _esfera(w, h, col, luz=(-0.5, -0.6)):
    """Ovoide sombreado (difusa + especular) RGBA."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32); X = (xx - w / 2) / (w / 2); Y = (yy - h / 2) / (h / 2); r2 = X ** 2 + Y ** 2
    m = r2 < 1; Z = np.sqrt(np.clip(1 - r2, 0, 1)); L = np.array([luz[0], luz[1], 0.62]); L /= np.linalg.norm(L)
    dif = np.clip(X * L[0] + Y * L[1] + Z * L[2], 0, 1); esp_ = np.clip(dif, 0, 1) ** 24
    rgb = np.array(col, np.float32)[None, None] * (0.35 + 0.65 * dif)[..., None] + 255 * 0.35 * esp_[..., None]
    a = (np.clip((1 - r2) * 18, 0, 1) * 255) * m
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a]).astype(np.uint8), "RGBA")


def plano(im, p0, p1, col=ORO, w=4):
    """Línea discontinua del plano de corte sobre un recuadro RGBA (coordenadas relativas 0–1)."""
    im = im.copy(); d = ImageDraw.Draw(im); W_, H_ = im.size; p0 = np.array(p0) * (W_, H_); p1 = np.array(p1) * (W_, H_); n = 16
    for k in range(0, n, 2): d.line([tuple(p0 + (p1 - p0) * k / n), tuple(p0 + (p1 - p0) * (k + 1) / n)], fill=col + (255,), width=w)
    return im


def loc_disco(u):
    """Disco embrionario en vista dorsal (ovoide) con estría primitiva (sem. 3) y el plano transversal del corte."""
    im = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); im.alpha_composite(_esfera(300, 380, (222, 196, 186)), (60, 20))
    d = ImageDraw.Draw(im)
    if u > 0: d.line([(210, 230), (210, 380)], fill=(150, 90, 110, int(255 * u)), width=10); d.ellipse((198, 220, 222, 244), fill=(150, 90, 110, int(255 * u)))
    return plano(im, (0.06, 0.62), (0.94, 0.62))


def loc_tronco():
    """Embrión CS15–16 (~5,5 semanas) con el plano transversal a la altura del mesonefros y las crestas gonadales."""
    e = esp(15.5, 40).copy(); return plano(e, (0.60, 0.58), (1.0, 0.50))


def loc_gonada(sexo):
    im = Image.new("RGBA", (420, 320), (0, 0, 0, 0)); col = (226, 190, 190) if sexo == "ovario" else (214, 186, 200)
    im.alpha_composite(_esfera(330, 210, col), (45, 55)); im = plano(im, (0.06, 0.5), (0.94, 0.5))
    d = ImageDraw.Draw(im); d.rectangle((250, 140, 290, 180), outline=ORO + (255,), width=3); return im


PIE = {"E4": "recreación histológica · corte transversal del disco embrionario",
       "E6": "recreación histológica · corte transversal del tronco (~5,5 semanas)",
       "E8": "recreación histológica · cortes de ovario y testículo fetales"}


# ── E1 · dos relojes ──────────────────────────────────────────────────────────────────────────────────────────
X0, SEM = 150.0, 68.0                                   # x(semana posfecundación) = X0 + (w + 2)·SEM
def xs(w_pf): return X0 + (w_pf + 2) * SEM
YP, YG = 860.0, 1120.0


def regla(L, y, w0, w1, num0, arriba, col, a, avance=1.0, T=None, fs=34):
    w1v = w0 + (w1 - w0) * avance
    if avance <= 0: return
    L.linea([(xs(w0), y), (xs(w1v), y)], col, 4, a)
    for k in range(int(np.ceil(w0)), int(w1v) + 1):
        h = 18; L.linea([(xs(k), y - h), (xs(k), y + h)], col, 3, a)
        if T is not None: texto(T, (xs(k), y + (-50 if arriba else 50)), str(k - w0 + num0 if num0 is not None else k), fs, col, a * 0.95)


def E1(t, T):
    sid = "E1"; img = lienzo(); L = Lapiz()
    t_pf = tv(sid, "Los embriólogos"); t_eg = tv(sid, "la obstetricia"); t_2 = tv(sid, "unas dos semanas")
    t_aq = tv(sid, "Aquí usaremos"); t_gs = tv(sid, "«semanas de gestación»")
    a_eg = 1 - 0.6 * tramo(t, t_aq, t_aq + 0.8) + 0.6 * tramo(t, t_gs, t_gs + 0.6) * (1 - tramo(t, t_gs + 1.6, t_gs + 2.2))
    col_pf = tuple(int(c) for c in np.array(TINTA) + (np.array(ORO) - TINTA) * tramo(t, t_aq, t_aq + 0.8))
    regla(L, YP, 0, 10, 0, True, col_pf, 1.0, tramo(t, t_pf, t_pf + 1.4), T)
    regla(L, YG, -2, 10, 0, False, CIAN, a_eg, tramo(t, t_eg, t_eg + 1.6), T)
    for w, y, c, t0, a in ((0, YP, col_pf, t_pf, 1.0), (-2, YG, CIAN, t_eg, a_eg)):         # orígenes
        al = tramo(t, t0, t0 + 0.4) * a
        if al > 0: L.circ((xs(w), y), 10, c, al)
    ab = tramo(t, t_2, t_2 + 0.6)                                                             # llave «2 semanas»
    if ab > 0:
        yb = (YP + YG) / 2; L.linea([(xs(-2), YG - 30), (xs(-2), yb), (xs(0), yb), (xs(0), YP + 30)], ORO, 3, ab)
        texto(T, (xs(-1), yb - 26), "2 semanas", 32, ORO, ab)
    fa = tramo(t, t_2 + 0.2, t_2 + 0.7); fb = tramo(t, t_aq + 0.3, t_aq + 0.8)                 # fórmulas
    texto(T, (540, 420), "EG = EPF + 2 semanas", 52, TINTA, fa * (1 - 0.55 * fb))
    texto(T, (540, 500), "EPF = EG − 2 semanas", 52, ORO, fb)
    sp = tramo(t, t_aq + 0.4, t_aq + 1.0)                                                     # mismo embrión, dos edades
    if sp > 0:
        x = xs(37 / 7); L.discont((x, YP - 80), (x, YG + 70), ORO, 2, sp * 0.8)
        pegar(img, esp(16, 14), (x, YP - 160), 1.0, sp)
    img = L.sobre(img)
    tf = dur(sid) - 0.3
    rotulos(T, Vista(), t, [("posfecundación (EPF)", (xs(0) - 14, YP), (60, YP - 140), "lm", t_pf + 1.4),
                            ("gestacional (EG)", (xs(-2), YG), (60, YG + 130), "lm", t_eg + 1.6)], 0.0, tf, an.font(34))
    return img


# ── E2/E3 · serie Carnegie ────────────────────────────────────────────────────────────────────────────────────
PXMM = 14                                                    # px de mundo por mm (escala relativa real)
ESTADIOS = list(range(10, 24))


def _serie():
    xs_, x = {}, 0.0
    for s in ESTADIOS:
        w = esp(s, PXMM).width; xs_[s] = x + w / 2; x += w + 46
    return xs_, x


def E2(t, T):
    sid = "E2"; pos, Ltot = _serie(); Y = 900.0
    t1 = tv(sid, "que clasifican"); t2 = tv(sid, "Por eso"); t3 = tv(sid, "es solo aproximada")
    def pose(a, b, z): c = ((pos[a] + pos[b]) / 2, Y); return c, z
    p1, p2, p3 = pose(10, 14, 1.75), pose(15, 19, 1.05), pose(20, 23, 0.72); pt = ((pos[10] + pos[23]) / 2, Y + 40), 1080 / (Ltot + 60)
    cam = Camara([(0, 0, p1[0], p1[1]), (t1 - 0.2, t1 + 1.4, p2[0], p2[1]), (t2 - 0.2, t2 + 1.4, p3[0], p3[1]),
                  (t3 + 0.3, t3 + 1.8, pt[0], pt[1])])
    c, z, mov = cam(t); v = Vista(c, z); img = lienzo(); L = Lapiz()
    for s in ESTADIOS:
        q = v.s((pos[s], Y)); spr = esp(s, PXMM)
        if -spr.width * z < q[0] < W + spr.width * z: pegar(img, spr, q, z)
    reposos = [(0.0, t1 - 0.2, range(10, 15)), (t1 + 1.4, t2 - 0.2, range(15, 20)), (t2 + 1.4, t3 + 0.3, range(20, 24))]
    # eje de días con bandas de incertidumbre (pantalla fija)
    ya, d0, d1 = 1560.0, 20, 62; xd = lambda d: 90 + (d - d0) / (d1 - d0) * 820
    ae = tramo(t, 0.3, 0.9) * (1 - tramo(t, t3 + 0.3, t3 + 0.9))
    if ae > 0:
        L.linea([(xd(d0), ya), (xd(d1), ya)], TINTA, 3, ae * 0.8)
        for d in range(20, 61, 10): L.linea([(xd(d), ya - 10), (xd(d), ya + 10)], TINTA, 2, ae * 0.8); texto(T, (xd(d), ya + 40), str(d), 30, TINTA, ae * 0.9)
        texto(T, (xd(d1) + 12, ya), "días", 30, TINTA, ae * 0.9, "lm")
        for i, (r0, r1, grupo) in enumerate(reposos):
            for j, s in enumerate(grupo):
                a = ae * (0.25 + 0.75 * tramo(t, r0 + 0.45 + 0.08 * j, r0 + 0.75 + 0.08 * j) * (1 - tramo(t, r1, r1 + 0.4)))
                da, db, _, _ = cg.TABLA[s]; yb = ya - 30 - 14 * (s - 10)
                L.rect(xd(da), yb - 5, xd(db), yb + 5, ORO, a * 0.85)
    for r0, r1, grupo in reposos:                                                          # estadio · mm bajo cada espécimen
        for j, s in enumerate(grupo):
            a0 = r0 + 0.45 + 0.4 * j; al = tramo(t, a0, a0 + 0.3) * (1 - tramo(t, r1, r1 + 0.3))
            if al <= 0.02: continue
            _, _, la, lb = cg.TABLA[s]; q = v.s((pos[s], Y)); yb = q[1] + esp(s, PXMM).height * z / 2 + 40
            texto(T, (q[0], yb), f"CS{s}", 34, TINTA, al); texto(T, (q[0], yb + 40), f"{la:g}–{lb:g} mm".replace(".", ","), 28, TINTA, al * 0.85)
    sb = 1 - tramo(t, t3 + 0.3, t3 + 0.9)                                                  # barra de escala 1 mm
    if sb > 0: L.linea([(900 - PXMM * z, 1420), (900, 1420)], TINTA, 4, sb); texto(T, (900 - PXMM * z / 2, 1390), "1 mm", 28, TINTA, sb)
    img = L.sobre(img)
    rotulos(T, v, t, [("estadios de Carnegie", (pos[16], Y - 60), (540, 640), "mm")], t3 + 1.8, dur(sid) - 0.3, an.font(38))
    return img


T_SEM0, T_SEM1 = 0.0, 10.0
def xw(w): return 110 + (w - T_SEM0) / (T_SEM1 - T_SEM0) * 860
YEJE = 1060.0


def eje_maestro(L, T, a, hasta=10.0, fs=30):
    L.linea([(xw(0), YEJE), (xw(hasta), YEJE)], TINTA, 3, a * 0.85)
    for k in range(0, int(hasta) + 1):
        L.linea([(xw(k), YEJE - 12), (xw(k), YEJE + 12)], TINTA, 2, a * 0.85); texto(T, (xw(k), YEJE + 44), str(k), fs, TINTA, a * 0.9)
    texto(T, (xw(hasta), YEJE + 90), "semanas posfecundación", 28, TINTA, a * 0.8, "rm")


EJE_CS = (10, 12, 14, 16, 18, 20, 23)


def escala_eje(s): return min(1.0, 105 / max(esp(s, PXMM).size))


def pos_eje(s): return esp_en_eje(s), YEJE - 85 - 125 * (EJE_CS.index(s) % 2)


def esp_en_eje(s):
    da, db, _, _ = cg.TABLA[s]; return xw((da + db) / 2 / 7)


def E3(t, T):
    sid = "E3"; pos, Ltot = _serie(); Y = 900.0; Te = dur(sid)
    z0 = 1080 / (Ltot + 60); c0 = np.array(((pos[10] + pos[23]) / 2, Y + 40)); img = lienzo(); L = Lapiz()
    u = tramo(t, 0.3, Te - 1.2)
    for i, s in enumerate(ESTADIOS):
        q0 = (np.array((pos[s], Y)) - c0) * z0 + (W / 2, H / 2); uu = ease(np.clip((u * 1.25 - i * 0.018), 0, 1))
        if s not in EJE_CS: pegar(img, esp(s, PXMM), q0, z0, 1 - tramo(t, 0.2, 1.0)); continue
        q1 = np.array(pos_eje(s)); q = q0 + (q1 - q0) * uu; e1 = escala_eje(s)
        pegar(img, esp(s, PXMM), q, z0 + (e1 - z0) * uu, 1.0)
    eje_maestro(L, T, tramo(t, 0.6, Te - 0.8))
    return L.sobre(img)


# ── E4 · disco bilaminar → trilaminar (H&E) ───────────────────────────────────────────────────────────────────
_CACHE = {}


def cache(k, f):
    if k not in _CACHE: _CACHE[k] = f()
    return _CACHE[k]


def _discos():
    sec.escala(2); d2 = Image.fromarray(sec.disco(2)); d3 = Image.fromarray(sec.disco(3))
    m = lambda a, b: Image.fromarray((sec._capa(a, b) * 255).astype(np.uint8))
    epi, hip, mes, end = m(-23, 23), m(23, 37), m(23, 58), m(58, 72); sec.escala(1); return d2, d3, epi, hip, mes, end


CAPAS = {"ecto": (90, 140, 235), "meso": (215, 70, 70), "endo": (235, 195, 60)}     # convención clásica de atlas


def teñir(img, v, masc, col, a):
    """Codificación de capas germinales: velo de color translúcido + contorno fino (sobre la recreación H&E)."""
    if a <= 0.01: return img
    mm = vista_img(masc, v, fondo=0).convert("L"); c = Image.new("RGB", (W, H), col)
    img = Image.composite(c, img, mm.point(lambda p: int(p * 0.30 * a)))
    b = mm.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    return Image.composite(c, img, b.point(lambda p: int(min(255, p) * 0.85 * a)))


def tira_semanas(L, T, a, w0, w1, parpadeo=1.0):
    """Indicador temporal compacto (y≈330): semanas 0–10 con el intervalo [w0, w1] resaltado."""
    if a <= 0.02: return
    x = lambda w: 200 + w * 68; y = 330
    L.rect(150, 290, 930, 385, BG, 0.55 * a)                                       # placa discreta (legible sobre tejido)
    L.linea([(x(0), y), (x(10), y)], TINTA, 2, a * 0.6)
    for k in range(11): L.linea([(x(k), y - 7), (x(k), y + 7)], TINTA, 2, a * 0.6)
    L.rect(x(w0), y - 7, x(w1), y + 7, ORO, a * 0.9 * parpadeo)
    texto(T, (x(0), y + 34), "0", 24, TINTA, a * 0.7); texto(T, (x(10), y + 34), "10 sem", 24, TINTA, a * 0.7)


def E4(t, T):
    sid = "E4"; d2, d3, epi, hip, mes, end = cache("discos", _discos)
    t3 = tv(sid, "durante la tercera"); te = tv(sid, "el epiblasto"); tn = tv(sid, "no se ha observado")
    cam = Camara([(0, 0, (540, 1000), 1.0), (0.0, 1.4, (540, 1000), 1.12)]); c, z, mov = cam(t); v = Vista(c, z)
    u = tramo(t, t3, t3 + 1.6); base = Image.blend(d2, d3, u) if 0 < u < 1 else (d3 if u >= 1 else d2)
    img = vista_img(base, v, fondo=(246, 238, 242))
    k2 = tramo(t, 1.0, 1.8) * (1 - u); k3 = tramo(t, t3 + 0.8, t3 + 1.8)                    # capas: 2 → 3
    img = teñir(img, v, epi, CAPAS["ecto"], max(k2, k3)); img = teñir(img, v, hip, CAPAS["endo"], k2)
    img = teñir(img, v, mes, CAPAS["meso"], k3); img = teñir(img, v, end, CAPAS["endo"], k3)
    ah = tramo(t, te - 0.3, te + 0.5) * (1 - 0.5 * tramo(t, tn, tn + 0.8))                     # epiblasto resaltado
    if ah > 0:
        m = vista_img(epi, v, fondo=0).convert("L"); borde = m.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
        oro = Image.new("RGB", (W, H), ORO); img = Image.composite(oro, img, borde.point(lambda p: int(min(255, p) * 0.9 * ah)))
        img = Image.composite(oro, img, m.point(lambda p: int(p * 0.16 * ah)))
    L = Lapiz(); az = tramo(t, tn, tn + 1.0)                                                  # origen: zona difusa (no observado)
    if az > 0:
        halo = Image.new("L", (W, H), 0); ImageDraw.Draw(halo).ellipse(v.s((600, 1000)) + v.s((960, 1000)), fill=0)
        q0, q1 = v.s((560, 940)), v.s((900, 1060))
        ImageDraw.Draw(halo).ellipse((q0[0], q0[1], q1[0], q1[1]), fill=255)
        halo = halo.filter(ImageFilter.GaussianBlur(38)).point(lambda p: int(p * 0.55 * az * (0.85 + 0.15 * np.sin(6 * t))))
        img = Image.composite(Image.new("RGB", (W, H), ORO), img, halo)
        cx, cy = (q0[0] + q1[0]) / 2, (q0[1] + q1[1]) / 2; rx, ry = (q1[0] - q0[0]) / 2, (q1[1] - q0[1]) / 2
        th = np.linspace(0, 2 * np.pi, 49)
        for k in range(0, 48, 2):
            L.linea([(cx + rx * np.cos(th[k]), cy + ry * np.sin(th[k])), (cx + rx * np.cos(th[k + 1]), cy + ry * np.sin(th[k + 1]))], ORO, 3, az * 0.9)
    tira_semanas(L, T, tramo(t, 0.4, 1.0), 2, 3)
    img = L.sobre(img); tf = dur(sid) - 0.3
    img = panel(img, (700, 400, 1030, 720), loc_disco(u), tramo(t, 0.6, 1.2), T, "vista dorsal")
    rotulos(T, v, t, [("epiblasto", (300, 990), (60, 820), "lm"),
                      ("hipoblasto", (360, 1058), (60, 1180), "lm")], 1.4, t3 + 0.6, an.font(36))
    rotulos(T, v, t, [("epiblasto", (300, 990), (60, 820), "lm"), ("mesodermo", (330, 1080), (60, 1180), "lm"),
                      ("endodermo", (380, 1130), (60, 1260), "lm")], t3 + 1.6, tf, an.font(36))
    rotulos(T, v, t, [("esquema", (900, 1000), (1020, 820), "rm", tn + 1.0)], 0, tf, an.font(32))
    return img


# ── E5 · plegamiento (esquema sagital) ────────────────────────────────────────────────────────────────────────
def _plegado(f, n=121):
    """Línea media del embrión (s∈[−1,1], cabeza −1) y normal dorsal, con plegamiento f∈[0,1]."""
    s = np.linspace(-1, 1, n); Lm = 640.0; th = f * 1.25 * np.pi * s / 2               # ángulo de la tangente
    ds = Lm / (n - 1); tx, ty = np.cos(th), np.sin(th)
    x = np.cumsum(tx) * ds; y = np.cumsum(ty) * ds
    x -= x[n // 2]; y -= y[n // 2]; P = np.stack([x + 540, y + 640], 1)
    Nd = np.stack([ty, -tx], 1)                                                         # normal dorsal (arriba al inicio)
    return s, P, Nd


def E5(t, T):
    sid = "E5"; t4 = tv(sid, "Durante la cuarta"); tp = tv(sid, "intestino posterior", fin=True); Te = dur(sid)
    f = 0.08 + 0.92 * tramo(t, t4, tp - 0.3); s, P, Nd = _plegado(f); img = lienzo(); L = Lapiz()
    a_neck = 0.85 * (1 - f) + 0.10 * f                                                  # semiancho de la comunicación con el saco
    off = lambda k: P + Nd * k
    ect = off(46); end_d = off(-6)
    L.poly(list(map(tuple, ect)) + list(map(tuple, off(-6)[::-1])), (196, 150, 170), 0.95)              # cuerpo (ecto+meso)
    L.linea(list(map(tuple, ect)), (230, 200, 214), 4, 1.0)
    L.linea(list(map(tuple, off(30))), (150, 110, 190), 10, 0.8)                                          # tubo neural
    L.linea(list(map(tuple, end_d)), (236, 200, 96), 6, 1.0)                                              # endodermo
    tubo = np.abs(s) > a_neck
    for lado in (s < -a_neck, s > a_neck):                                                              # intestino anterior/posterior
        if lado.sum() > 2:
            L.linea(list(map(tuple, off(-44)[lado])), (236, 200, 96), 6, 1.0); L.linea(list(map(tuple, off(-60)[lado])), (196, 150, 170), 14, 0.95)
    # saco vitelino: circunferencia bajo la comunicación
    iA, iB = np.searchsorted(s, -a_neck), np.searchsorted(s, a_neck) - 1; A, B = end_d[iA], end_d[iB]
    mid = (A + B) / 2; nrm = -(Nd[iA] + Nd[iB]) / 2; nrm /= np.linalg.norm(nrm) + 1e-9
    R = 210 - 90 * f; Cs = mid + nrm * (R * 0.85 + 330 * f)
    ang = np.linspace(0, 2 * np.pi, 160); circ = Cs + R * np.stack([np.cos(ang), np.sin(ang)], 1)
    L.linea(list(map(tuple, circ)) + [tuple(circ[0])], (236, 200, 96), 6, 0.95)
    for p in (A, B):                                                                     # cuello (conducto vitelino)
        j = np.argmin(np.linalg.norm(circ - p, axis=1)); L.linea([tuple(p), tuple(circ[j])], (236, 200, 96), 6, 0.95)
    # alantoides: divertículo desde la región caudal hacia el pedículo
    ia = np.searchsorted(s, 0.80); base = off(-44)[ia] if s[ia] > a_neck else circ[np.argmin(np.linalg.norm(circ - end_d[ia], axis=1))]
    dirA = -Nd[ia] * 0.4 + np.array([np.cos(f * 1.25 * np.pi * 0.4), np.sin(f * 1.25 * np.pi * 0.4)]); dirA /= np.linalg.norm(dirA)
    L.linea([tuple(base), tuple(base + dirA * 110)], (236, 200, 96), 7, 0.95)
    # CGP: de la pared del saco (cerca del alantoides) al epitelio del intestino posterior
    pos0 = circ[np.argmin(np.linalg.norm(circ - base, axis=1))]
    ui = tramo(t, tv(sid, "ese plegamiento"), tp + 0.2)
    for k in range(7):
        a0 = pos0 + np.array([np.cos(k * 1.7), np.sin(k * 2.3)]) * (12 + 4 * k)
        ih = np.searchsorted(s, 0.62 + 0.035 * k); a1 = (off(-26)[ih] if s[ih] > a_neck else a0)
        q = a0 + (a1 - a0) * ease(np.clip(ui * 1.3 - 0.05 * k, 0, 1)); L.circ(tuple(q), 8, ORO, 0.95, (255, 240, 200), 2)
    img = L.sobre(img); tf = Te - 0.3
    rotulos(T, Vista(), t, [("saco vitelino", tuple(Cs + (-R * 0.7, R * 0.5)), (60, 1250), "lm"),
                            ("alantoides", tuple(base + dirA * 110), (1020, 600), "rm")], 0.9, t4 + 0.3, an.font(36))
    rotulos(T, Vista(), t, [("intestino posterior", tuple(off(-26)[np.searchsorted(s, 0.7)]), (1020, 520), "rm")], tp - 0.2, tf, an.font(36))
    rotulos(T, Vista(), t, [("esquema", (1000, 330), (1020, 330), "rm")], 0.5, tf, an.font(30))
    img = panel(img, (60, 1300, 1020, 1800), emb3d(10 + 2.3 * (f - 0.08) / 0.92), tramo(t, 0.6, 1.2), T, "recreación 3D · CS10 → CS12")
    texto(T, (540, 1860), "arriba: corte sagital medio (esquema) · abajo: el mismo embrión en 3D", 26, TINTA, 0.85)
    return img


def emb3d(s):
    """Embrión CS10–12 recreado en 3D (vista lateral, cabeza a la izquierda, como el corte sagital) con su saco vitelino."""
    s = round(s * 20) / 20
    def f():
        e = esp(s, 120); w, h = e.size; im = Image.new("RGBA", (max(w, 600) + 40, h + 260), (0, 0, 0, 0))
        r = int(120 - 45 * (s - 10) / 2.3); sac = _esfera(2 * r, 2 * r, (232, 206, 140)); sac.putalpha(sac.getchannel("A").point(lambda v: int(v * 0.85)))
        cx = im.width // 2; im.alpha_composite(sac, (cx - r + 10, int(10 + h * 0.55)))              # unido a la cara ventral
        im.alpha_composite(e, ((im.width - w) // 2, 10)); return im
    return cache(("emb3d", s), f)


# ── E6 · ruta de las CGP (corte transversal H&E) ──────────────────────────────────────────────────────────────
def _transversal():
    sec.escala(2); im = Image.fromarray(sec.transversal()); sec.escala(1); return im


def R2(k): return np.array(sec.REF[k], float) * 2


def ruta_cgp(i, u):
    """u∈[0,1]: intestino → mesenterio dorsal → cresta (izq./dcha. alternas)."""
    lado = "cresta_i" if i % 2 else "cresta_d"; j = (i * 0.37) % 1 - 0.5
    pts = [R2("intestino") + (j * 40, -40), R2("mesenterio") + (j * 20, 130), R2("mesenterio") + (j * 16, 20), R2(lado) + (j * 30, 10 * j)]
    seg = np.clip(u * 3, 0, 2.999); k = int(seg); return pts[k] + (pts[k + 1] - pts[k]) * ease(seg - k)


def E6(t, T):
    sid = "E6"; base = cache("transv", _transversal)
    t45 = tv(sid, "A las cuatro semanas"); t55 = tv(sid, "a las cinco y media"); Te = dur(sid)
    m, g = R2("mesenterio") + (0, 70), (R2("cresta_i") + R2("cresta_d")) / 2 + (0, 10)
    cam = Camara([(0, 0, (540, 960), 1.0), (t45 - 1.6, t45 - 0.1, tuple(m), 2.3), (t55 - 1.2, t55 + 0.3, tuple(g), 1.7)])
    c, z, mov = cam(t); v = Vista(c, z); img = vista_img(base, v, fondo=(246, 238, 242)); L = Lapiz()
    for i in range(9):
        u = np.clip((t - 0.8 - 0.25 * i) / (t55 + 0.2 - 0.8 - 0.25 * i), 0, 1)
        u = 0.62 * min(1, u / 0.55) if t < t45 + 0.8 else u                                # se agrupan en el mesenterio a 4,5 sem
        q = v.s(ruta_cgp(i, u)); r = 11 * z
        L.circ(q, r * 1.5, ORO, 0.22); L.circ(q, r, (240, 226, 236), 0.95, (120, 60, 120), max(1, z))
        L.circ(q, r * 0.45, (90, 50, 120), 0.9)
    tira_semanas(L, T, tramo(t, 0.4, 1.0), 4, 6)
    img = L.sobre(img); tf = Te - 0.3
    img = panel(img, (730, 420, 1030, 700), cache("loc_tronco", loc_tronco), tramo(t, 0.6, 1.2), T, "CS15–16")
    rotulos(T, v, t, [("mesenterio dorsal", tuple(R2("mesenterio") + (0, 90)), (1020, 760), "rm"),
                      ("4,5 semanas", tuple(R2("mesenterio") + (0, 90)), (1020, 820), "rm")], t45 - 0.1, t55 - 1.2, an.font(36))
    rotulos(T, v, t, [("crestas gonadales", tuple(R2("cresta_d")), (1020, 760), "rm"),
                      ("5,5 semanas", tuple(R2("cresta_d")), (1020, 820), "rm")], t55 + 0.3, tf, an.font(36))
    return img


# ── E7 · metilación sobre el eje ──────────────────────────────────────────────────────────────────────────────
def E7(t, T):
    sid = "E7"; Te = dur(sid); img = lienzo(); L = Lapiz()
    tm = tv(sid, "su genoma pierde"); t16 = tv(sid, "dieciséis"); t5 = tv(sid, "cerca del cinco")
    xa = lambda w: 150 + (w - 3) / 7 * 800; ya = lambda p: 1300 - p / 20 * 600
    ae = tramo(t, 0.2, 1.0)
    L.rect(xa(4), ya(20), xa(6), ya(0), CIAN, 0.16 * tramo(t, 0.6, 1.4))                      # migración 4–6 sem
    L.linea([(xa(3), ya(0)), (xa(10), ya(0))], TINTA, 3, ae); L.linea([(xa(3), ya(0)), (xa(3), ya(20))], TINTA, 3, ae)
    for w in range(3, 11): L.linea([(xa(w), ya(0) - 8), (xa(w), ya(0) + 8)], TINTA, 2, ae); texto(T, (xa(w), ya(0) + 40), str(w), 30, TINTA, ae)
    for p in (0, 5, 10, 15, 20): L.linea([(xa(3) - 8, ya(p)), (xa(3), ya(p))], TINTA, 2, ae); texto(T, (xa(3) - 18, ya(p)), f"{p} %", 28, TINTA, ae, "rm")
    texto(T, (xa(10), ya(0) + 90), "semanas posfecundación", 28, TINTA, ae * 0.8, "rm")
    texto(T, ((xa(4) + xa(6)) / 2, ya(20) - 30), "migración", 28, CIAN, tramo(t, 0.9, 1.5) * 0.9)
    a1 = tramo(t, t16 - 0.2, t16 + 0.3)
    if a1 > 0: L.circ((xa(5.5), ya(16)), 12, ORO, a1); texto(T, (xa(5.5) + 26, ya(16) - 34), "16 %", 34, ORO, a1, "lm")
    a2 = tramo(t, t5 - 0.4, t5 + 0.6)
    if a2 > 0:
        p0, p1 = np.array((xa(5.5), ya(16))), np.array((xa(7), ya(4.5)))
        L.discont(p0, p0 + (p1 - p0) * a2, ORO, 3, 0.85)
        b = tramo(t, t5, t5 + 0.6); L.rect(xa(7), ya(4.5) - 6, xa(7) + (xa(9) - xa(7)) * b, ya(4.5) + 6, ORO, b)
        texto(T, (xa(8), ya(4.5) - 40), "4,5 %", 34, ORO, b)
    img = L.sobre(img)
    rotulos(T, Vista(), t, [("metilación CpG (mediana)", (xa(3), ya(20)), (60, 560), "lm", tm),
                            ("embriones humanos", (xa(9), ya(4.5)), (1020, 1480), "rm", tm + 0.4)], 1.0, Te - 0.3, an.font(34))
    return img


# ── E8 · ovario / testículo ───────────────────────────────────────────────────────────────────────────────────
def _gonadas():
    ov, me = sec.gonada("ovario", 540, 480, k=2, mascara=True); te = sec.gonada("testiculo", 540, 480, k=2, seed=3)
    return Image.fromarray(ov), Image.fromarray((me * 255).astype(np.uint8)), Image.fromarray(te)


def E8(t, T):
    sid = "E8"; ov, me, te = cache("gon", _gonadas); Te = dur(sid); tm = tv(sid, "entran en meiosis")
    z = 1.0 + 0.08 * tramo(t, 0, 1.4); img = lienzo()
    for k, g in enumerate((ov, te)):
        w, h = int(1080 * z), int(960 * z); gi = g.resize((w, h), Image.BICUBIC).crop(((w - 1080) // 2, (h - 960) // 2, (w - 1080) // 2 + 1080, (h - 960) // 2 + 960))
        if k == 0:
            am = tramo(t, tm - 0.2, tm + 0.6) * (0.8 + 0.2 * np.sin(4 * t))
            mm = me.resize((w, h)).crop(((w - 1080) // 2, (h - 960) // 2, (w - 1080) // 2 + 1080, (h - 960) // 2 + 960))
            borde = mm.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
            gi = Image.composite(Image.new("RGB", gi.size, ORO), gi, borde.point(lambda p: int(min(255, p) * am)))
        img.paste(gi, (0, 960 * k))
    L = Lapiz(); L.linea([(0, 960), (1080, 960)], BG, 6, 1.0); img = L.sobre(img)
    ap = tramo(t, 0.6, 1.2)
    img = panel(img, (760, 400, 1010, 640), cache("loc_ov", lambda: loc_gonada("ovario")), ap, T, "ovario")
    img = panel(img, (760, 1150, 1010, 1390), cache("loc_te", lambda: loc_gonada("testiculo")), ap, T, "testículo")
    ys = np.argwhere(np.asarray(me)[::4, ::4] > 0); q = tuple((ys[len(ys) // 2][::-1] * 4 * z - ((1080 * z - 1080) / 2, (960 * z - 960) / 2)))
    rotulos(T, Vista(), t, [("ovario", (540, 860), (60, 880), "lm"), ("testículo", (540, 1060), (60, 1040), "lm")], 1.4, Te - 0.3, an.font(38))
    rotulos(T, Vista(), t, [("meiosis", q, (1020, 720), "rm", tm + 0.2)], 1.4, Te - 0.3, an.font(36))
    return img


# ── E9 · el calendario completo; la primera fecha, incierta ───────────────────────────────────────────────────
EVENTOS = [(2.0, 3.0, "?"), (3.0, 4.0, None), (4.0, 4.6, None), (4.0, 6.0, None), (7.0, 9.0, None), (9.0, 10.0, None)]


def E9(t, T):
    sid = "E9"; Te = dur(sid); tp = tv(sid, "Pero su primera"); cam = Camara([(0, 0, (540, 1000), 1.0), (tp - 0.2, tp + 2.2, (xw(2.5), 1000), 2.4)])
    c, z, mov = cam(t); v = Vista(c, z); L = Lapiz(); img = lienzo()
    for s in EJE_CS: pegar(img, esp(s, PXMM), v.s(pos_eje(s)), escala_eje(s) * z, 0.9)
    L.linea([v.s((xw(0), YEJE)), v.s((xw(10), YEJE))], TINTA, 3, 0.85)
    for k in range(11):
        L.linea([v.s((xw(k), YEJE - 12)), v.s((xw(k), YEJE + 12))], TINTA, 2, 0.85); texto(T, v.s((xw(k), YEJE + 44)), str(k), int(30 * min(z, 1.4)), TINTA, 0.9)
    for i, (a, b, _) in enumerate(EVENTOS[1:]):
        y = YEJE + 90 + 22 * i; L.linea([v.s((xw(a), y)), v.s((xw(b), y))], ORO, 7 * min(z, 1.6), 0.9)
    img = L.sobre(img)
    ab = tramo(t, tp + 0.4, tp + 1.6)                                                       # primera fecha: difusa
    cap = Image.new("RGBA", (W, H), (0, 0, 0, 0)); Lq = ImageDraw.Draw(cap); y = YEJE + 70
    q0, q1 = v.s((xw(2.0), y - 6)), v.s((xw(3.0), y + 6))
    fl = 0.75 + 0.25 * np.sin(9 * t) * ab
    Lq.rectangle((q0[0], q0[1], q1[0], q1[1]), fill=ORO + (int(235 * fl),))
    cap = cap.filter(ImageFilter.GaussianBlur(0.5 + 22 * ab)); b = img.convert("RGBA"); b.alpha_composite(cap); img = b.convert("RGB")
    qq = v.s((xw(2.5), y)); texto(T, (qq[0], qq[1] - 90), "?", 64, ORO, ab * fl)
    return img


HISTO = {"E4", "E6", "E8"}


_VELO = None


def velo(lim):
    """Velo oscuro suave en la franja superior (bajo las marcas corporativas) en planos claros; no altera las marcas."""
    global _VELO
    if _VELO is None:
        y = np.arange(H, dtype=np.float32); _VELO = (0.62 * np.clip(1 - y / 300, 0, 1) ** 1.6)[:, None, None]
    return (lim * (1 - _VELO) + np.array(BG, np.float32) * _VELO).astype(np.uint8)


def componer(lim, tx, histo=False, sid=None):
    """Rótulos blancos (estilo de la casa); sobre tejido claro se refuerza el halo oscuro difuso para legibilidad."""
    if not histo: return np.asarray(an._composite(lim, tx))
    ImageDraw.Draw(tx).text((60, 1860), PIE.get(sid, "recreación histológica"), font=an.font(26), fill=an.INK + (190,), anchor="lm")
    base = Image.fromarray(lim).convert("RGBA"); a = tx.split()[3]
    for r, k in ((10, 0.75), (4, 0.85)):
        sh = Image.new("RGBA", tx.size, (12, 14, 30, 0)); sh.putalpha(a.filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(r)).point(lambda v: int(min(255, v * 1.6) * k)))
        base = Image.alpha_composite(base, sh)
    return np.asarray(Image.alpha_composite(base, tx).convert("RGB"))


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7, "E8": E8, "E9": E9}


def render(trabajo, ids, prueba=False):
    out = Path(trabajo); (out / "es").mkdir(parents=True, exist_ok=True); (out / "limpio").mkdir(exist_ok=True)
    for sid in ids:
        D = dur(sid, 0.8 if sid == "E3" else 1.2)
        ff = lambda p: subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                                         "-i", "-", "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
        pe, pl = ff(out / f"es/{sid}.mp4"), ff(out / f"limpio/{sid}.mp4"); n = int(round(D * FPS)); paso = 6 if prueba else 1
        for f in range(0, n, paso):
            t = f / FPS; tx = an._layer(W, H); Td = ImageDraw.Draw(tx); im = ESC[sid](t, Td)
            fade = tramo(t, 0, 0.4) * (1 - tramo(t, D - 0.3, D))
            lim = (np.asarray(im, np.float32) * fade + np.array(BG) * (1 - fade)).astype(np.uint8)
            fe = componer(velo(lim) if sid in HISTO else lim, tx, sid in HISTO, sid)
            for _ in range(paso): pl.stdin.write(lim.tobytes()); pe.stdin.write(fe.tobytes())
        pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait()
        (out / f"{sid}.json").write_text(json.dumps({"dur": D})); print(sid, n, "fotogramas", round(D, 2), "s", flush=True)


if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    render(sys.argv[1], ids, "--prueba" in sys.argv)
