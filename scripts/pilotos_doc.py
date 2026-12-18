"""Pilotos documentales (directriz de dirección documental): 8–12 planos de 1,5–3 s por piloto, alternando CGI 3D
(escala, sujeto y momento distintos en cada plano), infografías científicas animadas, mapas y evidencia simulada.

  python3 scripts/pilotos_doc.py specs              # escribe los planos 3D en projects/bysp/pilotos_doc/<P>/
  python3 scripts/pilotos_doc.py infografias        # dibuja las infografías (CPU, sin GPU) en output/v11/pilotos_doc/
  python3 scripts/pilotos_doc.py montar DIR_3D      # monta cada piloto + storyboard (PNG + Markdown)

Las gráficas cuantitativas sólo usan cifras del guion canónico; los esquemas cualitativos se rotulan como tales.
"""
import json, math, os, subprocess, sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, R); sys.path.insert(0, os.path.join(R, "scripts"))
from studio.worlds import cap01_pilotos as W  # noqa: E402
import pilotos_v7 as V  # noqa: E402

FONT = os.path.join(R, "studio/brand/assets/InstrumentSans-SemiBold.ttf")
OUT = os.path.join(R, "output/v11/pilotos_doc")
WW, HH, FPS = 1080, 1920, 24


def F(px):
    return ImageFont.truetype(FONT, int(px))


def sv(t, a, b):
    return W._suave((t - a) / max(b - a, 1e-6))


# ═══════════════════════════════════════════════ guion de planos (storyboard)
# kind: 3d (mundo, t0, cámara inicio→fin) · info (función de dibujo) · histo (filtro de evidencia simulada sobre un 3D)
def cam07(t0, e, g, fov=36):
    w = W.MigracionAdhesion()
    return lambda t: dict(eye=(np.array([w._x(t0 + t), 0, 0]) + e(t)).round(3).tolist(),
                          target=(np.array([w._x(t0 + t), 0, 0]) + g).round(3).tolist(), fov=fov)


def board():
    q = W.QuimiotaxisGradiente(); C = W.SURV
    P07 = [
        dict(id="01", kind="3d", dur=2.5, world="hindgut_tissue", params={"seed": 3}, t0=2.0, escala="tisular", desde="projects/bysp/ep07/final/E3/0_EP07-E3.shot.json",
             camara_propia=([-21.32, -9.46, -1.32], [-8.18, -14.86, 1.05], [-18.51, -10.76, -0.21], [-8.18, -14.86, 1.05], 56),
             cams=([-44, 14, 44], [-8, -12, 0], [-34, 6, 32], [-6, -12, 0], 50), label=("mesénquima del mesenterio dorsal", "mesenquima"),
             concepto="Contexto: la CGP dentro del mesénquima del intestino posterior", recurso="CGI 3D · plano general de contexto (travelling dentro del mesénquima, por el camino de la CGP)"),
        dict(id="02", kind="info", dur=3.0, fn="timeline07", escala="embrionaria (tiempo)",
             concepto="Transporte pasivo (plegamiento) → salida → migración activa (4–5 semanas)", recurso="Infografía: cronología animada"),
        dict(id="03", kind="3d", dur=2.0, t0=0.0, escala="celular (macro)", cams=("lat",),
             label=("protrusión anterior", "frente"), concepto="Protrusión: el frente se extiende", recurso="CGI 3D · macro lateral a ras de la matriz"),
        dict(id="04", kind="3d", dur=2.5, t0=0.9, escala="celular (desde la matriz)", cams=("bajo",),
             label=("adhesión: integrinas", "adhesion"), concepto="Nueva adhesión de integrinas bajo el frente", recurso="CGI 3D · contrapicado desde debajo de las fibrillas"),
        dict(id="05", kind="info", dur=2.5, fn="ciclo07", escala="conceptual",
             concepto="Ciclo protrusión–adhesión–contracción–desprendimiento", recurso="Infografía: diagrama de ciclo (esquema cualitativo)"),
        dict(id="06", kind="3d", dur=2.0, t0=5.2, escala="subcelular (primerísimo plano)", cams=("adh",),
             label=None, concepto="La adhesión ancla la célula a una fibrilla", recurso="CGI 3D · primerísimo plano con foco corto"),
        dict(id="07", kind="3d", dur=2.5, t0=2.6, escala="celular", cams=("cola",),
             label=("la cola se desprende", "cola"), concepto="Contracción y desprendimiento posterior (fibra de retracción)", recurso="CGI 3D · tres cuartos posterior"),
        dict(id="08", kind="3d", dur=2.0, t0=8.0, escala="celular (cenital)", cams=("cenit",),
             label=None, concepto="Avance sobre la red de fibrillas", recurso="CGI 3D · cenital"),
        dict(id="09", kind="info", dur=2.5, fn="traza07", escala="conceptual (tiempo)",
             concepto="El cuerpo avanza a saltos: sólo durante la contracción", recurso="Infografía: trayectoria (modelo ilustrativo)"),
        dict(id="10", kind="3d", dur=2.0, t0=14.0, escala="tisular (alejamiento)", cams=("aleja",),
             label=None, concepto="Cierre: la célula sigue su camino", recurso="CGI 3D · travelling de alejamiento"),
    ]
    P08 = [
        dict(id="01", kind="3d", dur=2.5, t0=0.0, escala="tisular (campo)", cams=([-14, 62, 52], [4, 2, 0], [2, 48, 40], [8, 2, 0], 52),
             label=("CXCL12", "gradiente"), concepto="Campo de quimiocina alrededor de la CGP", recurso="CGI 3D · gran plano picado"),
        dict(id="02", kind="info", dur=2.5, fn="curva08", escala="conceptual",
             concepto="Gradiente: la concentración crece hacia la fuente", recurso="Infografía: curva de concentración (esquema cualitativo)"),
        dict(id="03", kind="3d", dur=2.0, t0=1.0, escala="tisular (fuente)", cams=([20, 10, 26], [34, 5, 0], [24, 8, 18], [34, 5, -4], 40),
             label=("tejido fuente", "fuente"), concepto="Tejidos dorsales y mesonefros secretan CXCL12 (ratón)", recurso="CGI 3D · primer plano del tejido fuente"),
        dict(id="04", kind="3d", dur=2.5, t0=4.5, escala="molecular-celular", cams=("mem",),
             label=("CXCR4 ocupado", "receptor"), concepto="CXCL12 se une a CXCR4 en el lado que mira a la fuente", recurso="CGI 3D · a ras de la membrana"),
        dict(id="05", kind="info", dur=3.0, fn="via08", escala="molecular (diagrama)",
             concepto="CXCL12 → CXCR4 → genes de migración y de supervivencia (células humanas en cultivo)", recurso="Infografía: diagrama de señalización"),
        dict(id="06", kind="3d", dur=1.8, t0=7.5, escala="molecular (macro)", cams=("rec",),
             label=None, concepto="Receptores ocupados frente a libres", recurso="CGI 3D · macro molecular"),
        dict(id="07", kind="info", dur=3.0, fn="split08", escala="tisular (comparación)",
             concepto="Gradiente orienta; CXCL12 uniforme: salen del intestino pero quedan dispersas (ratón)", recurso="Pantalla dividida: comparación esquemática"),
        dict(id="08", kind="3d", dur=2.5, t0=11.0, escala="celular", cams=("lado",),
             label=("se polariza hacia la fuente", "frente"), concepto="Polarización: protrusión hacia la fuente", recurso="CGI 3D · lateral que acompaña"),
        dict(id="09", kind="3d", dur=2.2, t0=18.0, escala="celular", cams=("contra",),
             label=None, concepto="Avance dirigido hacia la fuente", recurso="CGI 3D · contraplano"),
    ]
    P13 = [
        dict(id="01", kind="info", dur=3.0, fn="mapa13", escala="anatómica (cuerpo)",
             concepto="Localizaciones en la línea media: niños y adultos", recurso="Mapa anatómico de orientación (esquemático)"),
        dict(id="02", kind="3d", dur=2.0, t0=0.0, escala="tisular", cams=([-7, 13, 68], [-1, 5, 2], [-3, 11, 58], [-1, 5, 2], 40),
             label=("CGP extraviadas", "apoptosis"), concepto="CGP fuera de la ruta en el mesénquima caudal", recurso="CGI 3D · plano general"),
        dict(id="03", kind="3d", dur=2.5, t0=2.4, escala="celular (macro)", cams=([22, 7, -16], [8, 3, -5], [19, 6, -14], [8, 3, -5], 34),
             label=None, concepto="Muerte programada: retracción y fragmentación", recurso="CGI 3D · macro"),
        dict(id="04", kind="3d", dur=2.0, t0=4.5, escala="celular", cams=([10, 8, 20], [1, 3, 2], [7, 6, 16], [1, 3, 2], 36),
             label=("una sobrevive (hipótesis)", "cgp"), concepto="Hipótesis de la célula germinal: una CGP sobrevive", recurso="CGI 3D · primer plano"),
        dict(id="05", kind="info", dur=2.5, fn="cifra13", escala="clínica (epidemiología)",
             concepto="Teratoma sacrococcígeo: aprox. 1 de cada 35 000 nacimientos; el tumor más frecuente del recién nacido", recurso="Motion graphics: cifra"),
        dict(id="06", kind="3d", dur=2.5, t0=8.5, escala="tisular (tiempo comprimido)", cams=([45, 23, 52], [1, 3, 2], [37, 19, 46], [1, 3, 2], 40),
             label=("masa encapsulada", "masa"), concepto="Crecimiento de una masa encapsulada", recurso="CGI 3D · lateral, tiempo comprimido"),
        dict(id="07", kind="3d", dur=3.0, t0=15.0, escala="tisular (corte)", cams=([6, 8, 62], [1, 3, 2], [5, 7, 52], [1, 3, 2], 38),
             label=("corte progresivo", "corte"), concepto="Sección progresiva de la masa", recurso="Visualización anatómica: corte dinámico"),
        dict(id="08", kind="histo", dur=2.5, t0=22.0, escala="histológica", cams=([1.5, 3.5, 40], [1, 3, 2], [1.2, 3.2, 36], [1, 3, 2], 30),
             label=None, concepto="Tejidos de varias capas germinales: quistes, cartílago, tejido neural, pigmento", recurso="Microscopía simulada (aspecto H-E): cara de corte en plano frontal"),
        dict(id="09", kind="info", dur=3.0, fn="hipotesis13", escala="conceptual",
             concepto="Teoría germinal (predominante, hipótesis) frente a alternativas", recurso="Infografía: árbol de hipótesis"),
    ]
    return {"P07": P07, "P08": P08, "P13": P13}


# ═══════════════════════════════════════════════ cámaras de los planos 3D
def rec(q, tt, k):
    st = q.state(tt - float(q.p.get("t0", 0.0))); r, d = q._rec_pos(st, int(q.dock[0]))
    return ((r + d * 7.0 + np.array([0, 2.0, 0]) + np.cross(d, [0, 1, 0]) * (1.5 * k)).tolist(), r.tolist(), 30)


def camara(P, s, t):
    k = sv(t, 0, s["dur"])
    c = s["cams"]
    if len(c) == 5:
        e = np.array(c[0]) * (1 - k) + np.array(c[2]) * k; g = np.array(c[1]) * (1 - k) + np.array(c[3]) * k
        return dict(eye=e.round(3).tolist(), target=g.round(3).tolist(), fov=c[4])
    tt = s["t0"] + t
    if P == "P07":
        w = W.MigracionAdhesion(); x = w._x(tt)
        m = {"lat": ([x + 6, 2.0, 30 - 6 * k], [x + 6, 0.5, 0], 30),
             "bajo": ([x + 10, -9.0, 13 - 3 * k], [x + 8, 0.5, 0], 38),
             "adh": ([x + 13 + 1.5 * k, 1.5, 11], [x + 9.5, -0.8, 0], 30),
             "cola": ([x - 20 + 3 * k, 13, 20], [x - 3, 1.0, 0], 36),
             "cenit": ([x + 2, 40 - 4 * k, 6], [x + 2, 0, 0], 44),
             "aleja": ([x - 6, 8 + 10 * k, 30 + 30 * k], [x + 4, 1, 0], 40)}[c[0]]
    else:
        q = W.QuimiotaxisGradiente(); cc = q._c(tt)
        m = {"mem": ((cc + [13, 6, 9 - 3 * k]).tolist(), (cc + [5, 1, 0]).tolist(), 34),
             "rec": rec(q, tt, k),
             "lado": ((cc + [2 - 4 * k, 7, 30]).tolist(), (cc + [5, 0, 0]).tolist(), 38),
             "contra": ((cc + [-20, 9, -14 + 4 * k]).tolist(), (cc + [12, 1, 0]).tolist(), 42)}[c[0]]
    return dict(eye=np.round(m[0], 3).tolist(), target=np.round(m[1], 3).tolist(), fov=m[2])


def specs():
    B = board(); base = {"P07": V.p07(), "P08": V.p08(), "P13": V.p13()}
    tipo = {"P07": "migracion_adhesion", "P08": "quimiotaxis_gradiente", "P13": "teratoma_seccion"}
    for P, L in B.items():
        d = f"{R}/projects/bysp/pilotos_doc/{P}"; os.makedirs(d, exist_ok=True)
        for s in L:
            if s["kind"] == "info":
                continue
            sp = json.loads(json.dumps(base[P]))
            sp.update(id=f"DOC-{P}-{s['id']}", title=f"{P} · plano {s['id']}", duration=s["dur"], captions=[],
                      world={"type": s.get("world", tipo[P]), "params": dict(s.get("params", {}), **({} if "world" in s else {"t0": s["t0"]}))})
            sp["camera"] = {"up": [0, 1, 0], "keys": [dict(t=round(float(t), 3), **camara(P, s, float(t)))
                                                      for t in np.linspace(0, s["dur"], 5)]}
            sp["labels"] = [{"text": s["label"][0], "anchor": s["label"][1], "t": [0.25, s["dur"] - 0.15]}] if s.get("label") else []
            sp["notes"] = dict(sp.get("notes", {}), concepto=s["concepto"], recurso=s["recurso"])
            if "desde" in s:                                   # plano de contexto: manifiesto existente, sin rótulos
                o = json.load(open(os.path.join(R, s["desde"])))
                sp = dict(o, id=sp["id"], title=sp["title"], duration=s["dur"], captions=[], labels=sp["labels"], notes=sp["notes"])
                c = s["camara_propia"]                         # originalidad: cámara diseñada para este plano
                sp["camera"] = {"up": [0, 1, 0], "keys": [dict(t=round(float(t), 3), eye=(np.array(c[0]) * (1 - sv(t, 0, s["dur"])) + np.array(c[2]) * sv(t, 0, s["dur"])).round(3).tolist(),
                                target=(np.array(c[1]) * (1 - sv(t, 0, s["dur"])) + np.array(c[3]) * sv(t, 0, s["dur"])).round(3).tolist(), fov=c[4])
                                for t in np.linspace(0, s["dur"], 5)], "follow": "cgp"}
            if s["kind"] in ("histo",) or s["cams"][0] == "adh":   # nitidez: sin desenfoque de lente
                sp["lens"] = {"focal_mm": 50, "fstop": 16.0, "subject_mm": 3000, "focus_on": sp.get("lens", {}).get("focus_on", "cgp")}
            json.dump(sp, open(f"{d}/{s['id']}_{P}.shot.json", "w"), ensure_ascii=False, indent=1)
        print(d)


# ═══════════════════════════════════════════════ infografías (PIL, 1080×1920)
PAL = {"P07": (224, 160, 96), "P08": (232, 196, 82), "P13": (196, 150, 200)}
FG, DIM = (236, 238, 242), (150, 156, 166)


def lienzo(P):
    a = np.linspace(0, 1, HH)[:, None, None]
    top = np.array({"P07": (30, 20, 14), "P08": (8, 16, 26), "P13": (28, 20, 30)}[P]); bot = top * 0.35
    img = (top * (1 - a) + bot * a) * np.ones((1, WW, 1))
    return Image.fromarray(img.astype(np.uint8), "RGB")


def txt(d, xy, s, px, col=FG, a=1.0, anchor="la"):
    c = tuple(int(v * a + 0 * (1 - a)) for v in col)
    d.text(xy, s, font=F(px), fill=c, anchor=anchor)


def titulo(d, s, sub, k, acc):
    txt(d, (80, 330), s, 64, FG, k); d.line([(80, 420), (80 + 600 * k, 420)], fill=acc, width=5)
    if sub:
        txt(d, (80, 445), sub, 34, DIM, k)


def pie(d, s, k):
    txt(d, (80, 1700), s, 28, DIM, k)


def flecha(d, a, b, col, w=6):
    d.line([a, b], fill=col, width=w); ang = math.atan2(b[1] - a[1], b[0] - a[0])
    for s in (2.6, -2.6):
        d.line([b, (b[0] + 26 * math.cos(ang + s), b[1] + 26 * math.sin(ang + s))], fill=col, width=w)


def timeline07(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.5)
    titulo(d, "De pasajera a viajera", "semanas 4–5 del desarrollo humano", k, acc)
    pasos = [("plegamiento del embrión", "transporte pasivo"), ("salida del epitelio", "propuesta: tipo transición epitelio-mesénquima"),
             ("mesénquima del mesenterio dorsal", "migración activa, ameboide")]
    x0, y0 = 140, 640
    for i, (a, b) in enumerate(pasos):
        ki = sv(t, 0.4 + 0.7 * i, 0.9 + 0.7 * i); y = y0 + i * 330
        d.ellipse([x0 - 18, y - 18, x0 + 18, y + 18], fill=acc if ki > 0.5 else (70, 60, 50))
        if i < 2:
            d.line([(x0, y + 22), (x0, y + 22 + 286 * sv(t, 0.9 + 0.7 * i, 1.3 + 0.7 * i))], fill=acc, width=5)
        txt(d, (x0 + 60, y - 34), a, 46, FG, ki); txt(d, (x0 + 60, y + 22), b, 34, acc if i != 1 else DIM, ki)
    pie(d, "Mamsen 2012 (embriones humanos) · narración EP07", k)
    return im


def ciclo07(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4)
    titulo(d, "El ciclo de la migración", None, k, acc)
    cx, cy, rr = 540, 1000, 300; fases = ["protrusión", "adhesión", "contracción", "desprendimiento"]
    act = int(min(3, t / dur * 4.2))
    d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], outline=(80, 70, 60), width=4)
    for i, f in enumerate(fases):
        a = -math.pi / 2 + i * math.pi / 2; x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
        on = i == act; r = 30 if on else 20
        d.ellipse([x - r, y - r, x + r, y + r], fill=acc if on or i < act else (90, 80, 70))
        txt(d, (x, y + (-70 if math.sin(a) < -0.5 else 70 if math.sin(a) > 0.5 else -62)), f, 44 if on else 36, FG if on else DIM, k, anchor="mm")
    a = -math.pi / 2 + (t / dur) * 2 * math.pi * 1.05
    flecha(d, (cx + (rr - 60) * math.cos(a - 0.3), cy + (rr - 60) * math.sin(a - 0.3)), (cx + (rr - 60) * math.cos(a), cy + (rr - 60) * math.sin(a)), acc)
    pie(d, "esquema cualitativo · modelo general de la migración celular", k)
    return im


def traza07(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4); w = W.MigracionAdhesion()
    titulo(d, "Avanza a saltos", "posición del cuerpo celular en el tiempo", k, acc)
    x0, y0, ww, hh = 140, 1450, 820, 760
    d.line([(x0, y0), (x0 + ww, y0)], fill=DIM, width=3); d.line([(x0, y0), (x0, y0 - hh)], fill=DIM, width=3)
    txt(d, (x0 + ww, y0 + 20), "tiempo", 30, DIM, k, "ra"); txt(d, (x0 - 10, y0 - hh - 50), "posición", 30, DIM, k)
    T = 16.0; n = int(200 * sv(t, 0.2, dur - 0.2)); pts = []
    for i in range(n + 1):
        tt = T * i / 200; pts.append((x0 + ww * tt / T, y0 - hh * (w._x(tt) - w._x(0)) / (w._x(T) - w._x(0) + 1e-6)))
    if len(pts) > 1:
        d.line(pts, fill=acc, width=7)
    pie(d, "modelo ilustrativo del mundo 3D, tiempo acelerado: no son medidas", k)
    return im


def curva08(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4)
    titulo(d, "Un gradiente químico", "más CXCL12 cuanto más cerca de la fuente", k, acc)
    x0, y0, ww, hh = 140, 1400, 820, 700
    d.line([(x0, y0), (x0 + ww, y0)], fill=DIM, width=3); d.line([(x0, y0), (x0, y0 - hh)], fill=DIM, width=3)
    txt(d, (x0 + ww, y0 + 20), "distancia a la fuente →  cerca", 30, DIM, k, "ra"); txt(d, (x0 - 10, y0 - hh - 50), "concentración de CXCL12", 30, DIM, k)
    n = int(160 * sv(t, 0.3, dur - 0.3)); pts = [(x0 + ww * i / 160, y0 - hh * (math.exp(3 * i / 160) - 1) / (math.e ** 3 - 1)) for i in range(n + 1)]
    if len(pts) > 1:
        d.line(pts, fill=acc, width=7)
    rng = np.random.default_rng(1)
    for i in range(int(260 * k)):
        u = rng.uniform() ** 0.4; yy = y0 + 60 + rng.uniform(0, 110); d.ellipse([x0 + ww * u - 5, yy - 5, x0 + ww * u + 5, yy + 5], fill=acc)
    pie(d, "esquema cualitativo: sin unidades ni valores medidos", k)
    return im


def via08(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; azul = (90, 140, 255); k = sv(t, 0, 0.4)
    titulo(d, "Leer la señal", "eje CXCL12–CXCR4", k, acc)
    caja = lambda y, s, col, kk: (d.rounded_rectangle([200, y, 880, y + 120], 24, outline=col, width=5), txt(d, (540, y + 60), s, 44, FG, kk, "mm"))
    k1, k2, k3 = sv(t, 0.3, 0.8), sv(t, 0.9, 1.4), sv(t, 1.5, 2.1)
    if k1 > 0: caja(620, "CXCL12 (quimiocina)", acc, k1)
    if k2 > 0: flecha(d, (540, 750), (540, 750 + 110 * k2), FG); caja(880, "CXCR4 (receptor)", azul, k2)
    if k3 > 0:
        flecha(d, (480, 1010), (330, 1010 + 150 * k3), FG); flecha(d, (600, 1010), (750, 1010 + 150 * k3), FG)
        d.rounded_rectangle([90, 1180, 520, 1320], 24, outline=DIM, width=4); txt(d, (305, 1250), "genes de migración", 36, FG, k3, "mm")
        d.rounded_rectangle([560, 1180, 990, 1320], 24, outline=DIM, width=4); txt(d, (775, 1250), "genes de supervivencia", 36, FG, k3, "mm")
    pie(d, "evidencia: células humanas semejantes a germinales (modelo celular)", k)
    return im


def split08(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4)
    txt(d, (80, 300), "Ratón: cortes de intestino en cultivo", 44, FG, k)
    d.line([(540, 420), (540, 1560)], fill=DIM, width=3)
    txt(d, (270, 450), "gradiente", 42, acc, k, "mm"); txt(d, (810, 450), "CXCL12 uniforme", 42, acc, k, "mm")
    for xo, grad in ((0, True), (540, False)):
        for x in range(10):                        # fondo: concentración
            a = (x / 9 if grad else 0.5); d.rectangle([xo + 40 + x * 46, 520, xo + 86 + x * 46, 1520], fill=(int(20 + 60 * a), int(26 + 46 * a), 30))
        d.rectangle([xo + 40, 980, xo + 140, 1080], outline=DIM, width=3); txt(d, (xo + 90, 1100), "intestino", 26, DIM, k, "ma")
        rng = np.random.default_rng(7)
        for i in range(26):
            a0 = rng.uniform(0, 2 * math.pi); r0 = rng.uniform(0, 1); u = sv(t, 0.3, dur)
            if grad:
                x = xo + 90 + u * (220 + 170 * r0); y = 1030 + 60 * math.sin(a0) * (1 - 0.5 * u) + 90 * (r0 - 0.5) * u
            else:
                x = xo + 90 + u * 210 * math.cos(a0) * (0.4 + r0); y = 1030 + u * 420 * math.sin(a0) * (0.4 + r0)
                x = max(xo + 50, min(xo + 500, x))
            d.ellipse([x - 11, y - 11, x + 11, y + 11], fill=(250, 200, 160))
    txt(d, (270, 1600), "se orientan", 36, FG, sv(t, 1.5, 2.0), "mm"); txt(d, (810, 1600), "salen, pero dispersas", 36, FG, sv(t, 1.5, 2.0), "mm")
    pie(d, "simulación esquemática de partículas · narración EP08", k)
    return im


def cuerpo(d, cx, top, s, col):
    d.ellipse([cx - 70 * s, top, cx + 70 * s, top + 160 * s], outline=col, width=4)
    d.rounded_rectangle([cx - 120 * s, top + 180 * s, cx + 120 * s, top + 620 * s], int(80 * s), outline=col, width=4)
    d.line([(cx, top), (cx, top + 640 * s)], fill=(120, 100, 130), width=2)


def mapa13(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4)
    titulo(d, "Siguen la línea media", "tumores germinales fuera de la gónada", k, acc)
    for cx, s, nom, sitios, t0 in ((290, 0.85, "niños", [("cráneo", 0.12), ("sacrococcígea", 0.98)], 0.5),
                                   (790, 1.0, "adultos", [("cráneo", 0.12), ("mediastino", 0.42), ("retroperitoneo", 0.7)], 1.3)):
        top = 640; cuerpo(d, cx, top, s, DIM); txt(d, (cx, top - 60), nom, 42, FG, k, "mm")
        for j, (n, f) in enumerate(sitios):
            kk = sv(t, t0 + 0.35 * j, t0 + 0.35 * j + 0.3); y = top + f * 640 * s
            if kk > 0:
                r = 10 + 12 * kk; d.ellipse([cx - r, y - r, cx + r, y + r], fill=acc)
                txt(d, (cx + (40 if cx > 540 else -40), y), n, 32, FG, kk, "lm" if cx > 540 else "rm")
    pie(d, "mapa esquemático de orientación · narración EP13", k)
    return im


def cifra13(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4)
    txt(d, (540, 620), "teratoma sacrococcígeo", 48, DIM, k, "mm")
    n = int(35000 * sv(t, 0.2, 1.3)); txt(d, (540, 860), "1 de cada", 60, FG, k, "mm")
    txt(d, (540, 1010), f"{n:,}".replace(",", " "), 150, acc, k, "mm"); txt(d, (540, 1150), "nacimientos (aprox.)", 54, FG, k, "mm")
    txt(d, (540, 1330), "el tumor más frecuente del recién nacido", 40, FG, sv(t, 1.3, 1.8), "mm")
    pie(d, "estimación citada en la narración canónica EP13", k)
    return im


def hipotesis13(P, t, dur):
    im = lienzo(P); d = ImageDraw.Draw(im); acc = PAL[P]; k = sv(t, 0, 0.4)
    titulo(d, "¿De dónde surgen?", "origen de los tumores germinales extragonadales", k, acc)
    k1, k2 = sv(t, 0.4, 0.9), sv(t, 1.1, 1.7)
    d.rounded_rectangle([90, 640, 990, 860], 26, outline=acc, width=5)
    txt(d, (540, 710), "teoría de la célula germinal", 46, FG, k1, "mm"); txt(d, (540, 790), "predominante · HIPÓTESIS", 36, acc, k1, "mm")
    alts = ["células madre embrionarias desplazadas", "células madre neurales", "poblaciones de la hipófisis (intracraneales)"]
    txt(d, (90, 940), "alternativas", 36, DIM, k2)
    for i, a in enumerate(alts):
        kk = sv(t, 1.2 + 0.3 * i, 1.6 + 0.3 * i); y = 1010 + i * 130
        d.rounded_rectangle([90, y, 990, y + 100], 20, outline=DIM, width=3); txt(d, (130, y + 50), a, 36, FG, kk, "lm")
    txt(d, (90, 1450), "objeción: no se han demostrado CGP en el cerebro fetal humano", 32, FG, sv(t, 2.2, 2.7))
    pie(d, "narración EP13 · Oosterhuis y Looijenga 2019", k)
    return im


def infografias(sel=None):
    for P, L in board().items():
        for s in L:
            if s["kind"] != "info" or (sel and P not in sel):
                continue
            os.makedirs(f"{OUT}/{P}", exist_ok=True); mp4 = f"{OUT}/{P}/{s['id']}.mp4"; fn = globals()[s["fn"]]
            n = int(round(s["dur"] * FPS))
            pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WW}x{HH}", "-r", str(FPS), "-i", "-",
                                   "-c:v", "libx264", "-crf", "16", "-pix_fmt", "yuv420p", mp4], stdin=subprocess.PIPE)
            for i in range(n):
                pr.stdin.write(np.asarray(fn(P, i / FPS, s["dur"]).convert("RGB")).tobytes())
            pr.stdin.close(); pr.wait(); print(mp4)


# ═══════════════════════════════════════════════ montaje y storyboard
CONV = {"P07": "recreación CGI · tiempo acelerado · CGP melocotón e integrinas turquesa: colores convencionales",
        "P08": "recreación CGI · CXCL12 dorado y CXCR4 azul: colores convencionales · moléculas muy aumentadas",
        "P13": "recreación CGI esquemática · tiempo comprimido · colores convencionales"}


def montar(dir3d):
    B = board(); filas = []
    for P, L in B.items():
        parts = []
        for s in L:
            src = f"{OUT}/{P}/{s['id']}.mp4" if s["kind"] == "info" else s.get("reuso") or f"{dir3d}/{P}/{s['id']}.mp4"
            dst = f"{OUT}/{P}/n_{s['id']}.mp4"; vf = f"scale={WW}:{HH},fps={FPS},setsar=1"
            if s["kind"] == "histo":                   # evidencia simulada: ampliación del corte final (plano 07), campo de microscopio, tono H-E
                vf = (f"scale={WW}:{HH},fps={FPS},setsar=1"
                      + ",colorchannelmixer=rr=0.6:rg=0.3:rb=0.2:gr=0.3:gg=0.45:gb=0.25:br=0.45:bg=0.25:bb=0.45,eq=saturation=1.25:contrast=1.15,vignette=angle=0.9")
                if False:
                  vf += (",colorchannelmixer=rr=0.6:rg=0.3:rb=0.2:gr=0.3:gg=0.45:gb=0.25:br=0.45:bg=0.25:bb=0.45,eq=saturation=1.25:contrast=1.15,"
                       "vignette=angle=0.9")
            if s["kind"] != "info":
                vf += f",drawtext=fontfile={FONT}:text='{CONV[P] if s['kind'] != 'histo' else 'simulación de aspecto hematoxilina-eosina: no es una preparación real'}'" \
                      f":fontcolor=0xECEEF2@0.8:fontsize=19:x=76:y=h*0.905"
            subprocess.run(["ffmpeg", "-v", "error", "-y"] + (["-ss", str(s["ss"])] if "ss" in s else []) + ["-i", src, "-t", str(s["dur"]), "-vf", vf, "-an", "-c:v", "libx264", "-crf", "16",
                            "-pix_fmt", "yuv420p", dst], check=True)
            parts.append(dst)
        lst = f"{OUT}/{P}/lista.txt"; open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        fin = f"{OUT}/BySP_piloto_doc_{P}.mp4"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", fin], check=True)
        # storyboard: fotograma central de cada plano
        th = []
        for s, p in zip(L, parts):
            png = p.replace(".mp4", ".png")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(s["dur"] * 0.6), "-i", p, "-frames:v", "1", "-vf", "scale=216:384", png], check=True)
            th.append((s, Image.open(png).convert("RGB")))
        cols = 5; rows = math.ceil(len(th) / cols); sb = Image.new("RGB", (cols * 228 + 12, rows * 470 + 70), (12, 14, 18)); d = ImageDraw.Draw(sb)
        d.text((14, 18), f"Storyboard piloto {P}", font=F(30), fill=FG)
        for i, (s, im) in enumerate(th):
            x, y = 12 + (i % cols) * 228, 70 + (i // cols) * 470; sb.paste(im, (x, y))
            d.text((x, y + 390), f"{s['id']} · {s['dur']:.1f} s", font=F(18), fill=FG)
            d.text((x, y + 414), s["recurso"].split("·")[0][:30], font=F(15), fill=DIM)
            d.text((x, y + 434), s["escala"][:30], font=F(15), fill=DIM)
        sb.save(f"{OUT}/storyboard_{P}.png")
        from studio.production import originalidad as org      # registro histórico + verificación antes de entregar
        for s_, p_ in zip(L, parts):
            sp_ = f"{R}/projects/bysp/pilotos_doc/{P}/{s_['id']}_{P}.shot.json"
            if s_["kind"] != "info":
                org.registrar(f"piloto_{P}", f"DOC-{P}-{s_['id']}", p_, json.load(open(sp_)) if os.path.exists(sp_) else None)
        inf = org.verificar(f"piloto_{P}", f"{OUT}/originalidad_{P}.json"); print(P, "originalidad:", inf["veredicto"])
        from studio.cine3d.director import ritmo
        print(P, "ritmo:", ritmo([{"id": s_["id"], "dur": s_["dur"], "justificacion": s_.get("justificacion")} for s_ in L]))
        for s in L:
            filas.append(f"| {P} | {s['id']} | {s['dur']:.1f} | {s['concepto']} | {s['recurso']} | {s['escala']} |")
        print(fin)
    open(f"{OUT}/storyboard.md", "w").write("| Piloto | Plano | s | Mecanismo / concepto | Recurso audiovisual | Escala |\n|---|---|---|---|---|---|\n"
                                            + "\n".join(filas) + "\n")


if __name__ == "__main__":
    {"specs": lambda: specs(), "infografias": lambda: infografias(sys.argv[2:] or None),
     "montar": lambda: montar(sys.argv[2])}[sys.argv[1]]()
