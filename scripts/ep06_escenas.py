"""EP06 «Anatomía de la migración» — escenas E1–E8 (1080×1920, 24 fps). Guion V5 (narración canónica V4.1.1, sin cambios).

Lenguajes visuales y coste (optimización V11: render 3D solo donde aporta; fijos 3D + capas 2D animadas):
  E1  embrión 3D CS16 en órbita que se detiene (máster SDF de la prueba A, reutilizado por hash) + tira de semanas 3–6
  E2  esquema sagital: saco vitelino con CGP cerca de la base del alantoides; recuadro 3D CS10 con su saco vitelino
  E3  plegamiento craneocaudal y lateral (esquema animado): intestino primitivo → intestino posterior con las CGP dentro
  E4  corte transversal 3D (fijo SDF 1440×2560) que se revela; cámara 2D lenta; rótulos secuenciales con la voz
  E5  dos cortes 3D comparados (4,5 y 5,5 semanas; distribución de Mamsen 2012) con las CGP resaltadas
  E6  ruta completa como línea de luz sobre el corte (saco vitelino → intestino → mesenterio → pared dorsal → crestas)
  E7  línea media resaltada (plano fijo)
  E8  acercamiento al epitelio del intestino posterior → plano 3D SDF animado de una CGP aún en el epitelio
Planos 3D: projects/bysp/ep06/produccion/*.shot.json (scripts/cap01_render3d.py). Uso:
    python3 scripts/ep06_escenas.py <trabajo> [E1,E2,...] [--prueba]
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep02_escenas as b
from ep02_escenas import W, H, BG, ORO, TINTA, Vista, vista_img, Lapiz, texto, tramo, Camara, rotulos, panel, cache, an, _esfera
from studio.cine3d.celula2d import ease
from studio import worlds
from studio.cine3d.director import project
from studio.render.shot import shot_hash, camera_at

PLAN = json.loads((ROOT / "plans/ep06/ep06_narracion.json").read_text(encoding="utf-8"))
b.TXT = {s["id"]: s["narration"].lstrip("> ").strip() for s in PLAN["shots"]}; b._MARCAS.clear()
tv, dur = b.tv, b.dur
PROD = ROOT / "projects/bysp/ep06/produccion"; SHOTS = ROOT / "output/v11/shots"
CAP_CGI = "recreación CGI"


# ── planos 3D V11 (máster sin rótulos, direccionado por contenido) ────────────────────────────────────────────
def _spec(nombre):
    p = PROD / nombre if (PROD / nombre).exists() else ROOT / "projects/bysp/ep06" / nombre
    return json.loads(p.read_text(encoding="utf-8"))


def _fot(spec, i=0):
    d = SHOTS / shot_hash(spec) / "master"; n = int(round(float(spec["duration"]) * float(spec.get("fps", 24))))
    p = d / f"f{min(max(0, i), n - 1):05d}.png"
    if not p.exists(): raise FileNotFoundError(f"falta el máster 3D {p} (python3 scripts/cap01_render3d.py …)")
    return Image.open(p).convert("RGB")


def _proy(spec):
    """Anclas del mundo y función de proyección (mundo → píxeles del fijo) con la cámara del plano en t = 0."""
    world = worlds.build(spec["world"]["type"], spec["world"].get("params")); st = world.state(0.0)
    eye, tgt, fov, roll, up = camera_at(spec, world, st, 0.0); w, h = spec["size"]
    P = lambda q: np.array(project(np.asarray(q, float), eye, tgt, fov, roll, np.asarray(up, float), w, h), float)
    return {k: P(v) for k, v in world.anchors(st).items()}, P, world


S_RUTA = "S_corte_ruta.shot.json"
def ruta(): return cache("ep06_ruta", lambda: _fot(_spec(S_RUTA)))
def A_ruta(): return cache("ep06_ruta_A", lambda: _proy(_spec(S_RUTA)))
HZ = 250.0                                                                     # cara de corte del bloque (z = grosor/2)
V0 = (720, 1280), 0.75                                                         # vista completa del fijo 1440×2560


# ── E1 · embrión 3D, órbita que se detiene ─────────────────────────────────────────────────────────────────────
def E1(t, T):
    sid = "E1"; Te = dur(sid); A = _spec("prueba_A_embrion_cs16.shot.json")
    img = _fot(A, int(t * 24)); L = Lapiz()                                    # 8 s de órbita; después, reposo
    b.tira_semanas(L, T, tramo(t, tv(sid, "entre la tercera") - 0.2, tv(sid, "entre la tercera") + 0.6), 3, 6)
    img = L.sobre(img)
    texto(T, (540, 420), "3–6 semanas", 34, TINTA, tramo(t, tv(sid, "entre la tercera"), tv(sid, "entre la tercera") + 0.6))
    texto(T, (60, 1860), "recreación CGI · embrión aprox. CS16 (5,5–6 semanas)", 26, TINTA, 0.75, "lm")
    return img


# ── E2–E3 · esquema sagital del plegamiento (adaptado de EP02 E5, mismo lenguaje visual) ─────────────────────
def plegado(t, T, f, ui, alpha_saco=1.0):
    s, P, Nd = b._plegado(f); img = b.lienzo(); L = Lapiz()
    a_neck = 0.85 * (1 - f) + 0.10 * f; off = lambda k: P + Nd * k
    ect = off(46); end_d = off(-6)
    L.poly(list(map(tuple, ect)) + list(map(tuple, off(-6)[::-1])), (196, 150, 170), 0.95)
    L.linea(list(map(tuple, ect)), (230, 200, 214), 4, 1.0)
    L.linea(list(map(tuple, off(30))), (150, 110, 190), 10, 0.8)                                          # tubo neural
    L.linea(list(map(tuple, end_d)), (236, 200, 96), 6, 1.0)                                              # endodermo
    for lado in (s < -a_neck, s > a_neck):                                                              # intestino anterior/posterior
        if lado.sum() > 2:
            L.linea(list(map(tuple, off(-44)[lado])), (236, 200, 96), 6, 1.0); L.linea(list(map(tuple, off(-60)[lado])), (196, 150, 170), 14, 0.95)
    iA, iB = np.searchsorted(s, -a_neck), np.searchsorted(s, a_neck) - 1; A, B = end_d[iA], end_d[iB]
    mid = (A + B) / 2; nrm = -(Nd[iA] + Nd[iB]) / 2; nrm /= np.linalg.norm(nrm) + 1e-9
    R = 210 - 90 * f; Cs = mid + nrm * (R * 0.85 + 330 * f)
    ang = np.linspace(0, 2 * np.pi, 160); circ = Cs + R * np.stack([np.cos(ang), np.sin(ang)], 1)
    L.linea(list(map(tuple, circ)) + [tuple(circ[0])], (236, 200, 96), 6, 0.95 * alpha_saco)
    for p in (A, B):
        j = np.argmin(np.linalg.norm(circ - p, axis=1)); L.linea([tuple(p), tuple(circ[j])], (236, 200, 96), 6, 0.95)
    ia = np.searchsorted(s, 0.80); base = off(-44)[ia] if s[ia] > a_neck else circ[np.argmin(np.linalg.norm(circ - end_d[ia], axis=1))]
    dirA = -Nd[ia] * 0.4 + np.array([np.cos(f * 1.25 * np.pi * 0.4), np.sin(f * 1.25 * np.pi * 0.4)]); dirA /= np.linalg.norm(dirA)
    L.linea([tuple(base), tuple(base + dirA * 110)], (236, 200, 96), 7, 0.95)                             # alantoides
    pos0 = circ[np.argmin(np.linalg.norm(circ - base, axis=1))]; cg = []
    for k in range(7):                                                                                  # CGP: saco → epitelio posterior
        a0 = pos0 + np.array([np.cos(k * 1.7), np.sin(k * 2.3)]) * (12 + 4 * k)
        ih = np.searchsorted(s, 0.62 + 0.035 * k); a1 = (off(-26)[ih] if s[ih] > a_neck else a0)
        q = a0 + (a1 - a0) * ease(np.clip(ui * 1.3 - 0.05 * k, 0, 1)); L.circ(tuple(q), 8, ORO, 0.95, (255, 240, 200), 2); cg.append(q)
    return img, L, {"saco": tuple(Cs + (-R * 0.7, R * 0.5)), "alantoides": tuple(base + dirA * 110), "cgp": tuple(np.mean(cg, 0)),
                    "posterior": tuple(off(-26)[np.searchsorted(s, 0.7)]), "primitivo": tuple(off(-44)[np.searchsorted(s, -0.75)])}


def E2(t, T):
    sid = "E2"; Te = dur(sid); tc = tv(sid, "las células germinales"); ta = tv(sid, "cerca de la base")
    img, L, q = plegado(t, T, 0.08, 0.0, alpha_saco=tramo(t, 0.3, 1.6))
    halo = tramo(t, tc, tc + 0.6) * (0.55 + 0.45 * np.sin(t * 4.0) ** 2)
    L.circ(q["cgp"], 46, None, halo, ORO, 3)
    img = L.sobre(img); tf = Te - 0.3
    rotulos(T, Vista(), t, [("saco vitelino", q["saco"], (60, 1250), "lm", tv(sid, "el saco vitelino"))], 0.6, tf, an.font(36))
    rotulos(T, Vista(), t, [("alantoides", q["alantoides"], (1020, 600), "rm", ta)], 0.6, tf, an.font(36))
    rotulos(T, Vista(), t, [("esquema", (1000, 330), (1020, 330), "rm")], 0.5, tf, an.font(30))
    img = panel(img, (60, 1300, 1020, 1800), b.emb3d(10.0), tramo(t, 0.6, 1.2), T, "recreación 3D · embrión de unas 4 semanas con su saco vitelino")
    return img


def E3(t, T):
    sid = "E3"; Te = dur(sid); t4 = tv(sid, "el embrión se pliega"); tp = tv(sid, "forma el intestino primitivo", fin=True)
    tc = tv(sid, "las células germinales quedan")
    f = 0.08 + 0.92 * tramo(t, t4, tp); ui = tramo(t, tv(sid, "Este plegamiento"), tc + 0.6)
    img, L, q = plegado(t, T, f, ui); img = L.sobre(img); tf = Te - 0.3
    rotulos(T, Vista(), t, [("intestino primitivo", q["primitivo"], (60, 560), "lm", tp - 0.3)], 0.9, tv(sid, "Su parte caudal") + 0.2, an.font(36))
    rotulos(T, Vista(), t, [("intestino posterior", q["posterior"], (1020, 520), "rm", tv(sid, "es el intestino posterior"))], 0.9, tf, an.font(36))
    rotulos(T, Vista(), t, [("esquema", (1000, 330), (1020, 330), "rm")], 0.5, tf, an.font(30))
    img = panel(img, (60, 1300, 1020, 1800), b.emb3d(10 + 2.3 * (f - 0.08) / 0.92), tramo(t, 0.6, 1.2), T, "recreación 3D · CS10 → CS12")
    return img


# ── E4 · corte transversal: revelación y rótulos secuenciales ─────────────────────────────────────────────────
def E4(t, T):
    sid = "E4"; Te = dur(sid); A, P, _ = A_ruta(); base = ruta()
    t0 = tv(sid, "En el centro")
    cam = Camara([(0, 0, V0[0], V0[1]), (t0, Te - 0.5, (720, 1230), 0.86)]); c, z, _m = cam(t); v = Vista(c, z)
    img = vista_img(base, v, fondo=BG)
    rev = tramo(t, 0.2, 2.2); yl = int(H * rev)                                                       # plano de corte que barre
    if yl < H:
        m = Image.new("L", (W, H), 0); m.paste(255, (0, 0, W, yl)); img = Image.composite(img, b.lienzo(), m.filter(ImageFilter.GaussianBlur(6)))
        L = Lapiz(); L.linea([(0, yl), (W, yl)], ORO, 3, 0.9); L.linea([(0, yl), (W, yl)], ORO, 14, 0.18); img = L.sobre(img)
    tf = Te - 0.3; f = an.font(36)
    G = [("intestino", "intestino", (60, 1500), "lm", tv(sid, "el tubo intestinal")),
         ("mesenterio dorsal", "mesenterio_dorsal", (1020, 1420), "rm", tv(sid, "el mesenterio dorsal")),
         ("aorta dorsal", "aorta_dorsal", (1020, 540), "rm", tv(sid, "la aorta dorsal")),
         ("mesonefros", "mesonefros", (60, 540), "lm", tv(sid, "los mesonefros")),
         ("epitelio celómico", "epitelio_celomico", (60, 1640), "lm", tv(sid, "bajo el epitelio")),
         ("cresta gonadal", "cresta_gonadal", (60, 1420), "lm", tv(sid, "se engrosan las crestas")),
         ("fibras autónomas", "fibras_autonomas", (1020, 460), "rm", tv(sid, "fibras nerviosas"))]
    for g in G:
        rotulos(T, v, t, [(g[0], tuple(A[g[1]]), g[2], g[3], g[4])], 0.0, tf, f)
    tt = tv(sid, "aproximadamente a la altura")
    texto(T, (540, 380), "nivel aprox. T10", 30, TINTA, tramo(t, tt, tt + 0.6) * (1 - tramo(t, tf - 0.3, tf)))
    return img


# ── E5 · dos cortes comparados: 4,5 y 5,5 semanas ────────────────────────────────────────────────────────────
def _corte(st):
    sp = _spec(f"S_corte_{st.replace('.', '')}.shot.json"); from studio.worlds.trunk_section import PGC_SITES
    _, P, _w = _proy(sp); return _fot(sp), [P([x, y, HZ]) for x, y in PGC_SITES[st]]


CAJAS = {"4.5": (81, 190, 999, 1006), "5.5": (81, 1034, 999, 1850)}            # 918×816 (fijo 1080×960 × 0,85)


def E5(t, T):
    sid = "E5"; Te = dur(sid); t45 = tv(sid, "En un embrión"); t55 = tv(sid, "Una semana después")
    tc45 = tv(sid, "se observan en el epitelio"); tc55 = tv(sid, "se encuentran ya")
    img = b.lienzo(); L = Lapiz(); tf = Te - 0.3
    for st, ta, tc, nom in (("4.5", t45 - 0.4, tc45, "4,5 semanas"), ("5.5", t55 - 0.4, tc55, "5,5 semanas")):
        a = tramo(t, ta, ta + 0.7)
        if a <= 0.02: continue
        im, pg = cache(("ep06_corte", st), lambda st=st: _corte(st)); x0, y0, x1, y1 = CAJAS[st]; k = (x1 - x0) / im.width
        sm = im.resize((x1 - x0, y1 - y0), Image.LANCZOS)
        img.paste(Image.blend(Image.new("RGB", sm.size, BG), sm, a), (x0, y0))
        pul = tramo(t, tc, tc + 0.6) * (0.6 + 0.4 * np.sin(t * 4.5) ** 2) * a
        for q in pg:
            qq = (x0 + q[0] * k, y0 + q[1] * k); L.circ(qq, 22, ORO, 0.16 * pul, ORO, 3)
        L.rect(x0, y0, x0 + 300, y0 + 64, BG, 0.62 * a); texto(T, (x0 + 22, y0 + 33), nom, 34, TINTA, a, "lm")
    img = L.sobre(img)
    texto(T, (540, 120), "células germinales resaltadas (círculos)", 26, TINTA, 0.8 * tramo(t, tc45, tc45 + 0.6))
    return img


# ── E6 · ruta completa como línea de luz ─────────────────────────────────────────────────────────────────────
def _polilinea(L, pts, u, col=ORO):
    """Dibuja la fracción u∈[0,1] de la polilínea con resplandor; cabeza luminosa."""
    pts = [np.asarray(p, float) for p in pts]; seg = [np.linalg.norm(b_ - a_) for a_, b_ in zip(pts[:-1], pts[1:])]
    tot = sum(seg); lim = u * tot; out = [pts[0]]; acc = 0.0
    for (a_, b_), s in zip(zip(pts[:-1], pts[1:]), seg):
        if acc + s <= lim: out.append(b_); acc += s
        else: out.append(a_ + (b_ - a_) * (lim - acc) / max(s, 1e-6)); break
    if len(out) < 2 or u <= 0: return
    P = [tuple(p) for p in out]; L.linea(P, col, 22, 0.16); L.linea(P, col, 10, 0.35); L.linea(P, (255, 244, 214), 4, 0.95)
    L.circ(P[-1], 13, (255, 246, 220), 0.95); L.circ(P[-1], 30, col, 0.22)


def E6(t, T):
    sid = "E6"; Te = dur(sid); A, P, _ = A_ruta(); base = ruta()
    cam = Camara([(0, 0, (720, 1260), 0.82)]); c, z, _m = cam(t); v = Vista(c, z); img = vista_img(base, v, fondo=BG); L = Lapiz()
    ti = tv(sid, "al intestino posterior"); tm = tv(sid, "al mesenterio dorsal"); tp = tv(sid, "a la pared dorsal"); tc = tv(sid, "a las crestas gonadales")
    W_ = lambda x, y: v.s(P([x, y, HZ]))
    tronco = [W_(0, -700), W_(0, -170), W_(0, -120), W_(0, 40), W_(0, 230)]                     # saco (ventral, fuera) → pared dorsal
    lado = lambda s: [W_(0, 230), W_(s * 95, 215), W_(s * 160, 120), W_(s * 175, 30)]           # pared dorsal → cresta
    u = (0.25 * tramo(t, 0.4, ti + 0.5) + 0.25 * tramo(t, ti + 0.5, tm + 0.6) + 0.5 * tramo(t, tm + 0.6, tp + 0.7))
    _polilinea(L, tronco, u)
    ul = tramo(t, tp + 0.7, tc + 0.9)
    for s in (-1, 1): _polilinea(L, lado(s), ul)
    img = L.sobre(img); tf = Te - 0.3
    texto(T, (540, 1800), "desde el saco vitelino", 28, TINTA, tramo(t, 0.4, 1.0) * (1 - tramo(t, ti + 0.4, ti + 1.0)))
    rotulos(T, v, t, [("ruta migratoria", tuple(P([0, 40, HZ])), (1020, 520), "rm", tc + 0.6)], 0.0, tf, an.font(36))
    return img


# ── E7 · línea media ──────────────────────────────────────────────────────────────────────────────────────────
def E7(t, T):
    sid = "E7"; Te = dur(sid); A, P, _ = A_ruta(); base = ruta(); v = Vista((720, 1260), 0.82)
    img = vista_img(base, v, fondo=BG); L = Lapiz(); a = tramo(t, 0.3, 1.0) * (0.75 + 0.25 * np.sin(t * 3.0) ** 2)
    p0, p1 = v.s(P([0, -640, HZ])), v.s(P([0, 1000, HZ]))
    L.linea([p0, p1], (160, 210, 255), 16, 0.16 * a); L.discont(p0, p1, (205, 232, 255), 4, 0.95 * a, 18)
    img = L.sobre(img); tf = Te - 0.3
    rotulos(T, v, t, [("línea media", tuple(P([0, -400, HZ])), (1020, 1560), "rm", 0.6)], 0.0, tf, an.font(36))
    return img


# ── E8 · de la escala del corte a una sola célula ─────────────────────────────────────────────────────────────
def E8(t, T):
    sid = "E8"; Te = dur(sid); A, P, _ = A_ruta(); base = ruta(); M = _spec("E8b_microentorno.shot.json")
    q = A["cgp_intestino"]; tz = 2.4; tx0 = 2.0
    if t < tz + 0.6:
        z = V0[1] * (1 + 2.0 * ease(min(1, t / tz))); c = np.array(V0[0]) + (q - np.array(V0[0])) * ease(min(1, t / tz))
        img = vista_img(base, Vista(tuple(c), z), fondo=BG).filter(ImageFilter.GaussianBlur(3.0 * tramo(t, 1.0, tz)))
        L = Lapiz(); L.circ(Vista(tuple(c), z).s(q), 26 * z, ORO, 0.25 * tramo(t, 0.3, 1.0), ORO, 3); img = L.sobre(img)
    else:
        img = None
    if t > tx0:
        m = _fot(M, int((t - tx0) * 24)); k = tramo(t, tx0, tz + 0.6)
        img = m if img is None or k >= 1 else Image.blend(img, m, k)
    texto(T, (60, 1860), "recreación CGI · una CGP aún en el epitelio del intestino posterior (aprox. 4–4,5 semanas)", 24, TINTA,
          0.75 * tramo(t, tz, tz + 0.6), "lm")
    return img


ESC = {"E1": E1, "E2": E2, "E3": E3, "E4": E4, "E5": E5, "E6": E6, "E7": E7, "E8": E8}
HISTO = {"E4", "E5", "E6", "E7"}
PIE = {"E4": "recreación CGI · corte transversal esquemático del tronco", "E5": "recreación CGI · distribución observada (Mamsen 2012)",
       "E6": "esquema de la ruta sobre recreación CGI", "E7": "recreación CGI · corte transversal"}
b.ESC = ESC; b.HISTO = HISTO; b.PIE = PIE

if __name__ == "__main__":
    ids = sys.argv[2].split(",") if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else list(ESC)
    b.render(sys.argv[1], ids, "--prueba" in sys.argv)
