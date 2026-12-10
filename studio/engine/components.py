"""Biblioteca de componentes biológicos procedurales.

Cada componente se registra con metadatos (nivel de organización, capa por
defecto, parámetros, anclajes, estados) y expone:
  draw(v, p, t)   → dibuja en una View con los parámetros p ya resueltos en t
  anchors(p)      → {nombre: (x, y) | [(x, y), …]} puntos/trayectorias anatómicas

Los niveles de detalle (LOD) dependen de v.ppu (píxeles por unidad de mundo):
al acercar la cámara aparecen células, núcleos, túbulos o receptores que no se
dibujan en planos generales. Nunca se amplía un mapa de bits.

Convención anatómica de las vistas sagitales: craneal a la izquierda, caudal a
la derecha, dorsal arriba.
"""
from __future__ import annotations
import math
from .palette import get, dim
from .pixel import catmull, resample, lerp, lerp_pts, hashf, point_at, ease

REGISTRY: dict = {}


def component(name, level, layer, params=None, anchors=(), states=(), doc=""):
    def deco(cls):
        cls.meta = {"name": name, "level": level, "layer": layer, "params": params or {},
                    "anchors": list(anchors), "states": list(states), "doc": doc}
        REGISTRY[name] = cls()
        return cls
    return deco


def T(p, x, y):
    """Local → mundo según x, y, scale del componente."""
    s = p.get("scale", 1.0)
    return p.get("x", 0) + x * s, p.get("y", 0) + y * s


def TP(p, pts):
    return [T(p, x, y) for x, y in pts]


# ==============================================================================
# NIVEL ANATÓMICO / TISULAR — embriología
# ==============================================================================

@component("chorion", "anatómico", 2, params={"r": "radio", "villi": "nº de vellosidades"},
           doc="Cavidad coriónica con trofoblasto y vellosidades coriónicas.")
class Chorion:
    def draw(self, v, p, t):
        r = p.get("r", 170); n = int(p.get("villi", 44)); rm = get("chorion")
        cx, cy = T(p, 0, 0); s = p.get("scale", 1)
        for i in range(n):  # vellosidades: dedos radiales
            a = 2 * math.pi * i / n + 0.05 * math.sin(i * 7.1)
            L = r * s * (0.12 + 0.06 * hashf(i, 3))
            p0 = (cx + math.cos(a) * r * s * 0.98, cy + math.sin(a) * r * s * 0.98)
            p1 = (cx + math.cos(a) * (r * s + L), cy + math.sin(a) * (r * s + L))
            v.line([p0, p1], rm[2], width=max(1, v.px(3 * s)))
            v.ellipse(p1[0], p1[1], 2.2 * s, 2.2 * s, rm[3])
        v.ellipse(cx, cy, r * s * 1.02, r * s * 1.02, rm[1])
        v.ellipse(cx, cy, r * s * 0.97, r * s * 0.97, rm[2])
        v.ellipse(cx, cy, r * s * 0.93, r * s * 0.93, get("navy")[2])  # cavidad coriónica (celoma extraembrionario)
        if v.ppu * s > 1.2:  # mesodermo extraembrionario reticulado
            for i in range(90):
                a = 2 * math.pi * hashf(i, 11); rr = r * s * (0.3 + 0.6 * hashf(i, 12))
                v.dot(cx + math.cos(a) * rr, cy + math.sin(a) * rr, get("navy")[4])

    def anchors(self, p):
        return {"center": T(p, 0, 0)}


def _sag(p):
    """Geometría del embrión sagital en función del plegamiento f∈[0,1].
    f=0: disco bilaminar/trilaminar plano (sem 2-3). f=1: embrión plegado en C (sem 4-5)."""
    f = p.get("fold", 0.0)
    L = 144 + 10 * f
    T0 = 8 + 26 * f
    k = f / 50.0  # curvatura
    N = 48
    top, bot, mid, gut = [], [], [], []
    for i in range(N):
        s = -L / 2 + L * i / (N - 1)
        if k < 1e-4:
            x, y, nx, ny = s, 0.0, 0.0, -1.0
        else:
            R = 1 / k; th = s / R
            x, y = R * math.sin(th), R - R * math.cos(th)
            nx, ny = math.sin(th), -math.cos(th)
        head = 1 + 0.9 * f * math.exp(-((s + L / 2 - 18) / 22) ** 2)  # cabeza voluminosa
        tail = 1 - 0.35 * f * math.exp(-((s - L / 2) / 14) ** 2)
        th_ = T0 * head * tail
        top.append((x, y)); bot.append((x - nx * th_, y - ny * th_))
        mid.append((x - nx * th_ * 0.5, y - ny * th_ * 0.5))
        gut.append((x - nx * th_ * 0.62, y - ny * th_ * 0.62))
    # saco vitelino
    vent0 = bot[N // 2]
    ys_r = lerp(54, 26, f)
    duct = 22 * f
    ys_c = (vent0[0] + 4 * f, vent0[1] + duct + ys_r * (1 - 0.06 * f))
    # alantoides: de la pared posterior del saco vitelino (f=0) a la cloaca (f=1)
    a0 = -0.95
    al_base0 = (ys_c[0] + math.cos(a0) * ys_r, ys_c[1] + math.sin(a0) * ys_r)
    cl = gut[N - 6]
    al_base = (lerp(al_base0[0], cl[0], f), lerp(al_base0[1], cl[1], f))
    stalk0 = [(L / 2 - 2, 2), (L / 2 + 26, -20), (L / 2 + 50, -62)]
    stalk1 = [bot[int(N * 0.66)], (bot[int(N * 0.66)][0] + 10, bot[int(N * 0.66)][1] + 40), (62, 150)]
    stalk = lerp_pts(stalk0, stalk1, f)
    al_tip0 = (L / 2 + 30, -26)
    al_tip1 = (stalk1[1][0] + 4, stalk1[1][1] + 28)
    al_tip = (lerp(al_tip0[0], al_tip1[0], f), lerp(al_tip0[1], al_tip1[1], f))
    al_mid = (lerp((al_base0[0] + al_tip0[0]) / 2 + 6, (cl[0] + al_tip1[0]) / 2 + 8, f),
              lerp((al_base0[1] + al_tip0[1]) / 2, (cl[1] + al_tip1[1]) / 2, f))
    # zona de células germinales: pared del saco vitelino junto a la alantoides → pared del intestino posterior
    a1 = -0.62
    z0 = (ys_c[0] + math.cos(a1) * ys_r * 0.93, ys_c[1] + math.sin(a1) * ys_r * 0.93)
    z1 = gut[N - 9]
    zone = (lerp(z0[0], z1[0], f), lerp(z0[1], z1[1], f))
    # epiblasto posterior (origen propuesto, sem 2-3)
    epi_post = mid[int(N * 0.86)] if f < 0.5 else mid[int(N * 0.8)]
    # amnios: cúpula (f=0) → envoltura (f=1)
    dome = [(-L / 2 - 2, 0)] + [(-L / 2 + L * i / 20, -math.sin(math.pi * i / 20) * 58) for i in range(21)] + [(L / 2 + 2, 0)]
    env = [(x + (x - 0) * 0.16, y - 14 - abs(x) * 0.02) for x, y in top]
    am_top = lerp_pts(dome, env, f)
    route = [gut[N - 9], gut[N - 14], gut[N - 19], mid[N - 21], top[N - 22]]  # por la pared del intestino posterior, hacia dorsal
    return dict(f=f, L=L, top=top, bot=bot, mid=mid, gut=gut, ys_c=ys_c, ys_r=ys_r, vent0=vent0, al_base=al_base,
                al_mid=al_mid, al_tip=al_tip, stalk=stalk, zone=zone, epi_post=epi_post, am_top=am_top, route=route, N=N)


@component("embryo_sagittal", "anatómico", 3,
           params={"fold": "plegamiento 0→1 (sem 3→5)", "allantois": "crecimiento 0→1", "heart": "latido 0/1",
                   "highlight": "estructura resaltada"},
           anchors=("pgc_zone", "epiblast_posterior", "yolk_sac", "allantois", "allantois_base", "hindgut",
                    "connecting_stalk", "amnion", "head", "hindgut_route"),
           states=("disco plano", "plegado"),
           doc="Embrión en corte sagital medio: amnios, disco (epiblasto/hipoblasto), saco vitelino con islotes "
               "sanguíneos, alantoides, pedículo de fijación; con el plegamiento forma intestino, corazón y somitas.")
class EmbryoSagittal:
    def anchors(self, p):
        g = _sag(p)
        return {"pgc_zone": T(p, *g["zone"]), "epiblast_posterior": T(p, *g["epi_post"]),
                "yolk_sac": T(p, *g["ys_c"]), "allantois": T(p, *g["al_mid"]), "allantois_base": T(p, *g["al_base"]),
                "hindgut": T(p, *g["gut"][g["N"] - 10]), "connecting_stalk": T(p, *g["stalk"][1]),
                "amnion": T(p, 0, -40 + 10 * g["f"]), "head": T(p, *g["mid"][4]),
                "hindgut_route": TP(p, g["route"]), "disc_center": T(p, *g["mid"][g["N"] // 2]),
                "heart": T(p, *g["bot"][14]), "yolk_wall": T(p, g["ys_c"][0], g["ys_c"][1] + g["ys_r"])}

    def draw(self, v, p, t):
        g = _sag(p); f = g["f"]; s = p.get("scale", 1); hl = p.get("highlight")
        ppu = v.ppu * s
        # amnios (cavidad amniótica con líquido)
        am = TP(p, g["am_top"]) + list(reversed(TP(p, g["top"])))
        v.poly(am, fill=get("amnion")[1])
        v.line(TP(p, g["am_top"]), get("amnion")[3], width=max(1, v.px(1.6 * s)))
        if ppu > 2.2:  # células amnióticas planas
            for i, (x, y) in enumerate(resample(TP(p, g["am_top"]), 40)):
                v.ellipse(x, y, 1.2 * s, 0.7 * s, get("amnion")[4])
        # pedículo de fijación / cordón
        v.tube(TP(p, catmull(g["stalk"], 12)), lambda u: (11 - 4 * u) * s * (1 + 0.3 * f), get("mesoderm")[:4])
        # saco vitelino: mesodermo esplácnico externo + endodermo interno + islotes sanguíneos
        ycx, ycy = T(p, *g["ys_c"]); yr = g["ys_r"] * s
        yr_ = get("yolk") if hl in (None, "yolk_sac") else dim(get("yolk"), 0.7)
        v.shaded_blob(ycx, ycy, yr, yr * 0.97, yr_, wobble=0.015, seed=3, t=t * 0.3)
        if f > 0.02:  # conducto vitelino
            v.tube(TP(p, [g["vent0"], (g["ys_c"][0], g["ys_c"][1] - g["ys_r"] * 0.9)]), 6 * s * (1 - 0.3 * f), get("yolk")[1:5])
        if ppu > 1.3:
            for i in range(26):  # islotes sanguíneos en la pared del saco vitelino
                a = 2 * math.pi * i / 26 + 0.3
                if math.sin(a) < -0.85:
                    continue
                rr = yr * 0.88
                x, y = ycx + math.cos(a) * rr, ycy + math.sin(a) * rr
                v.ellipse(x, y, 2.0 * s, 1.4 * s, get("blood")[2])
                if ppu > 3:
                    v.dot(x, y, get("blood")[4])
            if ppu > 2.4:  # endodermo cúbico interno
                for i in range(48):
                    a = 2 * math.pi * i / 48
                    v.ellipse(ycx + math.cos(a) * yr * 0.78, ycy + math.sin(a) * yr * 0.78, 1.5 * s, 1.5 * s, get("yolk")[3])
        # alantoides (divertículo)
        ag = min(1.0, p.get("allantois", 1.0))
        if ag > 0.01:
            pts = catmull([g["al_base"], g["al_mid"], g["al_tip"]], 16)
            n = max(2, int(len(pts) * ag))
            arm = get("allantois") if hl in (None, "allantois") else dim(get("allantois"), 0.7)
            v.tube(TP(p, pts[:n]), lambda u: (5.0 - 1.6 * u) * s, arm[:5], lumen=(0.35, arm[0]))
        # cuerpo del embrión: mesodermo + epiblasto/ectodermo dorsal + hipoblasto/endodermo ventral
        body = TP(p, g["top"]) + list(reversed(TP(p, g["bot"])))
        v.poly(body, fill=get("mesoderm")[1])
        mid_poly = TP(p, g["top"]) + list(reversed(TP(p, g["mid"])))
        v.poly(mid_poly, fill=get("epiblast")[2] if f < 0.4 else get("peach")[3])
        v.line(TP(p, g["top"]), get("epiblast")[4] if f < 0.4 else get("peach")[4], width=max(1, v.px(1.2 * s)))
        v.line(TP(p, g["bot"]), get("endoderm")[3], width=max(1, v.px(1.8 * s)))
        v.poly(body, fill=None, outline=get("peach")[0])
        if f > 0.25:  # tubo intestinal (endodermo) dentro del cuerpo
            u = (f - 0.25) / 0.75
            gp = TP(p, g["gut"][6:g["N"] - 4])
            v.tube(gp, 3.2 * s * u + 0.4, get("endoderm")[1:5], lumen=(0.35, get("endoderm")[0]))
        if f > 0.35:  # tubo neural y somitas dorsales
            u = min(1.0, (f - 0.35) / 0.4)
            nt = TP(p, [((a[0] + b[0]) / 2 * 0.86 + a[0] * 0.14, (a[1] + b[1]) / 2 * 0.86 + a[1] * 0.14)
                        for a, b in zip(g["top"], g["mid"])][3:-3])
            v.line(nt, get("neural")[3], width=max(1, v.px(2.2 * s * u)))
            if ppu > 1.0:
                for i in range(12, g["N"] - 6, 2):
                    a, b = g["top"][i], g["mid"][i]
                    x, y = T(p, a[0] * 0.55 + b[0] * 0.45, a[1] * 0.55 + b[1] * 0.45)
                    v.ellipse(x, y, 1.7 * s * u, 1.7 * s * u, get("mesoderm")[4])
            # prominencia cardíaca con latido (el corazón late desde ~día 22)
            hx, hy = T(p, *g["bot"][14])
            beat = 1 + 0.08 * max(0.0, math.sin(t * 2 * math.pi * 2.2)) ** 6 * p.get("heart", 1)
            v.shaded_blob(hx + 4 * s, hy + 6 * s, 9 * s * u * beat, 8 * s * u * beat, get("blood"), seed=5)
            # arcos faríngeos
            for j in range(3):
                x, y = T(p, *g["bot"][7 + j * 2])
                v.ellipse(x, y + 2 * s, 2.5 * s * u, 2.2 * s * u, get("peach")[2])
        # LOD celular: epiblasto cilíndrico e hipoblasto cúbico (sólo de cerca)
        if ppu > 2.6:
            top, mid, bot = g["top"], g["mid"], g["bot"]
            for i in range(1, g["N"] - 1):
                for sub in (0.0, 0.5):
                    j = i + sub
                    a = top[int(j)]; b = mid[int(j)]
                    if not v.visible(*T(p, *a), 6):
                        continue
                    x, y = T(p, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                    hh = math.dist(a, b) * s * 0.46
                    rot = math.atan2(b[1] - a[1], b[0] - a[0]) - math.pi / 2
                    col = get("epiblast") if f < 0.4 else get("peach")
                    v.shaded_blob(x, y, 1.25 * s, hh, col[1:], rot=rot, seed=i, steps=2, highlight=False)
                    nx_, ny_ = T(p, a[0] * 0.35 + b[0] * 0.65, a[1] * 0.35 + b[1] * 0.65)
                    v.ellipse(nx_, ny_, 0.7 * s, 0.9 * s, col[0])
                c = bot[i]
                x, y = T(p, *c)
                v.shaded_blob(x, y, 1.5 * s, 1.2 * s, get("endoderm")[1:], seed=i + 99, steps=2, highlight=False)


@component("body_section", "anatómico", 3, params={"rx": "semieje", "ry": "semieje"},
           anchors=("dorsal", "ventral", "coelom"),
           doc="Corte transversal del embrión (sem 5) a nivel del intestino posterior: pared corporal, "
               "ectodermo de superficie, mesénquima y celoma intraembrionario.")
class BodySection:
    def anchors(self, p):
        return {"dorsal": T(p, 0, -90), "ventral": T(p, 0, 92), "coelom": T(p, 0, 26)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); cx, cy = T(p, 0, 0)
        v.shaded_blob(cx, cy, 128 * s, 104 * s, get("mesoderm")[:5], wobble=0.02, seed=1, highlight=False)
        pts = v.blob_pts(cx, cy, 128 * s, 104 * s, wobble=0.02, seed=1)
        v.line(pts + pts[:1], get("peach")[4], width=max(1, v.px(1.6 * s)))  # ectodermo de superficie
        if v.ppu * s > 1.4:  # mesénquima laxo: células estrelladas
            for i in range(160):
                a = 2 * math.pi * hashf(i, 1); r = math.sqrt(hashf(i, 2))
                x, y = cx + math.cos(a) * r * 118 * s, cy + math.sin(a) * r * 94 * s
                v.dot(x, y, get("mesoderm")[4 if i % 3 else 3], size=1 + (v.ppu * s > 3))
        # celoma intraembrionario (cavidad peritoneal primitiva)
        v.shaded_blob(cx, cy + 26 * s, 92 * s, 56 * s, get("navy")[1:4], wobble=0.03, seed=8, highlight=False, outline=False)
        cp = v.blob_pts(cx, cy + 26 * s, 92 * s, 56 * s, wobble=0.03, seed=8)
        v.line(cp + cp[:1], get("mesoderm")[4], width=1)  # mesotelio


@component("neural_tube", "tisular", 4, anchors=("center",), doc="Tubo neural con conducto central, notocorda y somitas.")
class NeuralTube:
    def anchors(self, p):
        return {"center": T(p, 0, 0)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); x, y = T(p, 0, 0)
        for side in (-1, 1):  # somitas (dermomiotomo + esclerotomo)
            v.shaded_blob(x + side * 38 * s, y + 10 * s, 17 * s, 13 * s, get("mesoderm")[1:], seed=2 + side)
            v.ellipse(x + side * 42 * s, y + 4 * s, 10 * s, 3 * s, get("mesoderm")[4])
        v.shaded_blob(x, y, 13 * s, 20 * s, get("neural"), seed=4)
        v.ellipse(x, y, 2 * s, 9 * s, get("neural")[0])
        if v.ppu * s > 2.5:  # neuroepitelio pseudoestratificado
            for i in range(22):
                a = 2 * math.pi * i / 22
                v.dot(x + math.cos(a) * 8 * s, y + math.sin(a) * 13 * s, get("neural")[4])
        v.shaded_blob(x, y + 28 * s, 5 * s, 5 * s, get("neural")[1:], seed=7)  # notocorda


@component("aorta", "tisular", 4, anchors=("lumen",), doc="Aorta dorsal con eritrocitos primitivos (nucleados).")
class Aorta:
    def anchors(self, p):
        return {"lumen": T(p, 0, 0)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); x, y = T(p, 0, 0); r = p.get("r", 10) * s
        beat = 1 + 0.06 * max(0.0, math.sin(t * 2 * math.pi * 2.2)) ** 4
        v.shaded_blob(x, y, r * beat, r * 0.9 * beat, get("blood"), seed=11)
        v.ellipse(x, y, r * 0.7 * beat, r * 0.62 * beat, get("blood")[1])
        if v.ppu * s > 1.6:  # eritrocitos primitivos nucleados atravesando el plano
            for i in range(7):
                ph = (t * 0.6 + hashf(i, 4)) % 1.0
                a = 2 * math.pi * hashf(i, 5) + t * 0.3
                rr = r * 0.45 * math.sqrt(hashf(i, 6))
                draw_entity(v, "rbc_primitive", x + math.cos(a) * rr, y + math.sin(a) * rr, 2.0 * s,
                            0, t + i, {"scale_pulse": math.sin(ph * math.pi)})


@component("mesonephros", "tisular", 4, params={"side": "-1 izquierda / 1 derecha"}, anchors=("center",),
           doc="Mesonefros con túbulos y glomérulos (LOD alto).")
class Mesonephros:
    def anchors(self, p):
        return {"center": T(p, 0, 0)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); x, y = T(p, 0, 0)
        v.shaded_blob(x, y, 24 * s, 26 * s, get("kidney"), wobble=0.04, seed=21 + p.get("side", 1))
        if v.ppu * s > 1.5:
            for i in range(6):  # túbulos mesonéfricos
                a = 2 * math.pi * i / 6 + 0.4
                cx_, cy_ = x + math.cos(a) * 12 * s, y + math.sin(a) * 13 * s
                v.ellipse(cx_, cy_, 4 * s, 3.4 * s, get("kidney")[4])
                v.ellipse(cx_, cy_, 1.6 * s, 1.3 * s, get("kidney")[1])
            v.shaded_blob(x - p.get("side", 1) * 6 * s, y - 4 * s, 4.5 * s, 4.5 * s, get("blood")[1:], seed=3)  # glomérulo
            v.ellipse(x + p.get("side", 1) * 14 * s, y - 16 * s, 3 * s, 3 * s, get("kidney")[3])  # conducto mesonéfrico
            v.ellipse(x + p.get("side", 1) * 14 * s, y - 16 * s, 1.2 * s, 1.2 * s, get("kidney")[0])


@component("gonadal_ridge", "tisular", 4,
           params={"side": "-1/1", "growth": "engrosamiento del epitelio celómico 0→1", "cords": "cordones sexuales 0→1",
                   "glow": "resaltado"},
           anchors=("center", "surface"),
           doc="Cresta gonadal: engrosamiento del epitelio celómico y mesénquima subyacente, medial al mesonefros.")
class GonadalRidge:
    def anchors(self, p):
        return {"center": T(p, 0, 0), "surface": T(p, p.get("side", 1) * -3, 8)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); x, y = T(p, 0, 0); g = 0.75 + 0.35 * p.get("growth", 0.0)
        side = p.get("side", 1)
        rm = get("gonad")
        if p.get("glow", 0) > 0:
            k = p["glow"] * (0.6 + 0.4 * math.sin(t * 5))
            v.ellipse(x, y, 13 * s * g + 3 * k, 19 * s * g + 3 * k, rm[2])
        v.shaded_blob(x, y, 10 * s * g, 18 * s * g, rm, rot=side * 0.35, wobble=0.04, seed=31 + side)
        if v.ppu * s > 1.6:  # epitelio celómico (células cúbicas en superficie)
            pts = v.blob_pts(x, y, 10.5 * s * g, 18.5 * s * g, rot=side * 0.35, n=26)
            for i, (px_, py_) in enumerate(pts):
                if (px_ - x) * side < 2 * s:
                    v.ellipse(px_, py_, 1.3 * s, 1.3 * s, rm[4])
        c = p.get("cords", 0.0)
        if c > 0.01:  # cordones sexuales primitivos
            for j in range(4):
                yy = y + (-11 + j * 7) * s * g
                L = 7 * s * g * c
                v.line([(x + side * -6 * s, yy), (x + side * -6 * s + side * L, yy + 2 * s)], rm[1], width=max(1, v.px(1.5 * s)))


@component("dorsal_mesentery", "tisular", 4, params={"top": "y local superior", "bottom": "y local inferior"},
           anchors=("route_left", "route_right", "top", "bottom"),
           doc="Mesenterio dorsal: lámina de mesodermo esplácnico que suspende el intestino de la pared posterior.")
class DorsalMesentery:
    def anchors(self, p):
        tp, bt = p.get("top", -22), p.get("bottom", 22)
        return {"top": T(p, 0, tp), "bottom": T(p, 0, bt)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); tp, bt = p.get("top", -22), p.get("bottom", 22)
        pts = [T(p, 0, tp + (bt - tp) * i / 10) for i in range(11)]
        rm = get("mesoderm") if not p.get("glow") else get("peach")
        v.tube(pts, lambda u: (4.6 - 1.6 * math.sin(u * math.pi)) * s, rm[1:5])
        if v.ppu * s > 2:
            for i in range(14):
                x, y = T(p, (hashf(i, 9) - 0.5) * 4, tp + (bt - tp) * hashf(i, 8))
                v.dot(x, y, rm[4])


@component("gut_section", "tisular", 4, params={"r": "radio"}, anchors=("wall", "lumen"),
           doc="Intestino posterior en corte: endodermo epitelial, luz y mesodermo esplácnico.")
class GutSection:
    def anchors(self, p):
        return {"wall": T(p, 0, -p.get("r", 13) * 0.8), "lumen": T(p, 0, 0)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); x, y = T(p, 0, 0); r = p.get("r", 13) * s
        v.shaded_blob(x, y, r, r, get("mesoderm")[1:], seed=41)
        v.shaded_blob(x, y, r * 0.72, r * 0.72, get("endoderm"), seed=42, highlight=False)
        v.ellipse(x, y, r * 0.32, r * 0.28, get("endoderm")[0])
        if v.ppu * s > 2.2:
            for i in range(18):
                a = 2 * math.pi * i / 18
                v.ellipse(x + math.cos(a) * r * 0.52, y + math.sin(a) * r * 0.52, 1.1 * s, 1.5 * s, get("endoderm")[4])


@component("gonad_fate", "anatómico", 4,
           params={"split": "separación indiferenciada→ovario/testículo 0→1", "detail": "maduración 0→1"},
           anchors=("ovary", "testis", "center"),
           doc="Destino gonadal: ovario (cordones corticales con ovogonias) y testículo (cordones testiculares "
               "con células de Sertoli y espermatogonias, túnica albugínea).")
class GonadFate:
    def anchors(self, p):
        sp = ease(p.get("split", 0)); return {"ovary": T(p, -78 * sp, 0), "testis": T(p, 78 * sp, 0), "center": T(p, 0, 0)}

    def draw(self, v, p, t):
        s = p.get("scale", 1); sp = ease(p.get("split", 0)); d = p.get("detail", sp)
        for side in (-1, 1):
            x, y = T(p, side * 78 * sp, 0)
            if side == 1:  # testículo
                v.shaded_blob(x, y, lerp(46, 58, sp) * s, lerp(64, 76, sp) * s, get("sertoli"), seed=51)
                v.ellipse(x, y, 54 * s * sp + 1, 72 * s * sp + 1, get("sertoli")[1]) if sp > 0.3 else None
                v.shaded_blob(x, y, lerp(44, 50, sp) * s, lerp(62, 68, sp) * s, get("gonad")[1:], seed=52, highlight=False)
                for j in range(5):  # cordones testiculares
                    yy = y + (-48 + j * 24) * s
                    pts = [(x + (-36 + i * 9) * s, yy + 5 * s * math.sin(i * 1.3 + j)) for i in range(9)]
                    cp = catmull(pts, 22)
                    v.tube(cp, 6.6 * s, get("sertoli")[1:4])
                    if v.ppu * s > 0.8:
                        for k, (cx_, cy_) in enumerate(resample(cp, 9)):
                            col = "spermatogonium" if d > 0.5 else "pgc"
                            draw_entity(v, col, cx_, cy_, 3.0 * s, 0, t + k + j, {"morph": d})
            else:  # ovario
                v.shaded_blob(x, y, lerp(46, 52, sp) * s, lerp(64, 66, sp) * s, get("gonad"), seed=53)
                v.ellipse(x, y, 24 * s, 34 * s, get("gonad")[3])  # médula
                if v.ppu * s > 0.8:
                    for k in range(22):  # nidos corticales de ovogonias
                        a = 2 * math.pi * k / 22 + 0.2
                        cx_, cy_ = x + math.cos(a) * 38 * s * 1.0, y + math.sin(a) * 50 * s
                        for m in range(6):
                            b = 2 * math.pi * m / 6
                            v.ellipse(cx_ + math.cos(b) * 4.2 * s, cy_ + math.sin(b) * 4.2 * s, 1.2 * s, 1.2 * s, get("gonad")[4])
                        col = "oogonium" if d > 0.5 else "pgc"
                        draw_entity(v, col, cx_, cy_, 3.0 * s, 0, t + k, {"morph": d})


@component("organism", "organismo", 3, params={"m_<lugar>": "intensidad del marcador 0→1 (sacrococcygeal, mediastinum, retroperitoneum, pineal, gonads)"},
           anchors=("sacrococcygeal", "mediastinum", "retroperitoneum", "pineal", "gonads", "head", "pelvis"),
           doc="Recién nacido (vista frontal) para correlación clínica: localizaciones de línea media.")
class Organism:
    PTS = {"pineal": (0, -150), "mediastinum": (0, -66), "retroperitoneum": (0, -8), "gonads": (0, 46),
           "sacrococcygeal": (0, 62), "head": (0, -150), "pelvis": (0, 40)}

    def anchors(self, p):
        return {k: T(p, *xy) for k, xy in self.PTS.items()}

    def draw(self, v, p, t):
        s = p.get("scale", 1); sk = get("skin")
        for side in (-1, 1):
            # piernas flexionadas (postura neonatal) y pies
            v.tube(catmull([T(p, side * 22, 52), T(p, side * 34, 96), T(p, side * 26, 140)], 10), lambda u: (15 - 5 * u) * s, sk[1:5])
            v.shaded_blob(*T(p, side * 30, 148), 12 * s, 7 * s, sk, seed=70 + side, highlight=False)
            # brazos desde los hombros, manos cerradas
            v.tube(catmull([T(p, side * 38, -92), T(p, side * 56, -52), T(p, side * 50, -12)], 10), lambda u: (11 - 3 * u) * s, sk[1:5])
            v.shaded_blob(*T(p, side * 48, -6), 8 * s, 8 * s, sk, seed=72 + side, highlight=False)
        v.shaded_blob(*T(p, 0, -18), 47 * s, 78 * s, sk, seed=61)  # tronco
        v.shaded_blob(*T(p, 0, 8), 40 * s, 30 * s, sk[1:], seed=63, highlight=False)  # abdomen prominente
        v.tube([T(p, 0, -108), T(p, 0, -96)], 14 * s, sk[1:5])  # cuello
        v.shaded_blob(*T(p, 0, -148), 46 * s, 46 * s, sk, seed=62)  # cabeza (proporción neonatal ~1/4)
        v.ellipse(*T(p, -14, -140), 3 * s, 2 * s, sk[0]); v.ellipse(*T(p, 14, -140), 3 * s, 2 * s, sk[0])  # ojos cerrados
        v.ellipse(*T(p, 0, 12), 2 * s, 2 * s, sk[1])  # cordón umbilical (muñón)
        if v.ppu * s > 1.25:  # estructuras internas sólo de cerca
            for i in range(17):
                v.ellipse(*T(p, 0, -92 + i * 9.4), 3.4 * s, 2.6 * s, dim(get("bone"), 0.55, sk[2])[3])
        for i, key in enumerate(("sacrococcygeal", "mediastinum", "retroperitoneum", "pineal", "gonads")):
            k = p.get("m_" + key, 0)
            if k <= 0.01:
                continue
            mx, my = T(p, *self.PTS[key])
            if key == "gonads":
                for sd in (-1, 1):
                    v.shaded_blob(mx + sd * 12 * s, my, 4 * s * k, 5 * s * k, get("gonad"), seed=sd)
                continue
            pulse = (t * 1.2 + i * 0.25) % 1.0
            v.ellipse(mx, my, (6 + 12 * pulse) * s, (6 + 12 * pulse) * s, None, outline=get("alert")[3 if pulse < 0.6 else 1])
            v.shaded_blob(mx, my, 5 * s * k, 5 * s * k, get("alert"), seed=i)


# ==============================================================================
# NIVEL CELULAR / MOLECULAR — sprites procedurales de entidades activas
# ==============================================================================

ENTITY_TYPES = {
    "pgc": "Célula germinal primordial: grande, redonda, citoplasma claro, núcleo grande con nucléolo; pseudópodos al migrar.",
    "epiblast_cell": "Célula epiblástica cilíndrica.",
    "rbc_primitive": "Eritrocito primitivo embrionario (nucleado, del saco vitelino).",
    "rbc": "Eritrocito maduro bicóncavo, sin núcleo.",
    "leukocyte": "Neutrófilo: núcleo multilobulado y gránulos.",
    "neuron": "Neurona multipolar: soma, dendritas, axón.",
    "mitochondrion": "Mitocondria con crestas.",
    "oogonium": "Ovogonia.",
    "spermatogonium": "Espermatogonia.",
    "signal": "Molécula señalizadora soluble (p. ej., SCF).",
    "dna": "Doble hélice de ADN.",
}


def _blend(ra, rb, u):
    n = min(len(ra), len(rb))
    return tuple(tuple(int(lerp(a, b, u)) for a, b in zip(ra[i], rb[i])) for i in range(n))


def draw_entity(v, typ, x, y, r, heading, t, st=None):
    """Dibuja una entidad activa. st: estado (moving, morph, to, divide, apoptosis, kit, bound, alpha)."""
    st = st or {}
    ppu_r = v.px(r)
    if not v.visible(x, y, r * 3):
        return
    if typ in ("pgc", "oogonium", "spermatogonium"):
        base = get("pgc")
        if typ != "pgc":
            base = _blend(get("pgc"), get(typ), min(1.0, max(0.0, st.get("morph", 1.0) * 2 - 1))) if st.get("morph", 1) < 1 else get(typ)
        if st.get("to"):
            base = _blend(base, get(st["to"]), st.get("morph", 0.0))
        if st.get("from"):
            base = _blend(get(st["from"]), base, st.get("morph", 1.0))
        ap = st.get("apoptosis", 0.0)
        if ap > 0:
            base = _blend(base, get("mesoderm"), min(1, ap * 1.5))
            r = r * (1 - 0.55 * ap)
            for i in range(5):  # cuerpos apoptóticos (blebs)
                a = 2 * math.pi * i / 5 + 0.7
                d = r * (1.0 + 1.8 * ap)
                v.ellipse(x + math.cos(a) * d, y + math.sin(a) * d, r * 0.35 * (1 - ap * 0.6), r * 0.35 * (1 - ap * 0.6), base[3])
            if ap > 0.95:
                return
        dv = st.get("divide", 0.0)
        if dv > 0:  # mitosis: elongación, surco de segmentación y separación
            ax, ay = math.cos(heading + math.pi / 2), math.sin(heading + math.pi / 2)
            sep = r * 1.1 * ease(dv)
            rr = r * (1 - 0.18 * math.sin(dv * math.pi))
            for sgn in (-1, 1):
                v.shaded_blob(x + ax * sep * sgn, y + ay * sep * sgn, rr, rr, base, seed=7 + sgn, t=t, wobble=0.04)
                if ppu_r > 3:
                    v.ellipse(x + ax * sep * sgn, y + ay * sep * sgn, rr * 0.4, rr * 0.4, get("pgc_nucleus")[1])
            return
        if ppu_r > 4 and st.get("halo", 1):  # halo tramado (marcador pedagógico, p. ej., fosfatasa alcalina)
            k = 1.6 + 0.15 * math.sin(t * 4 + x)
            v.ellipse(x, y, r * k, r * k, None, outline=base[2])
        moving = st.get("moving", 0.0)
        bulge = (heading, 0.45 * moving) if moving > 0.05 else None
        v.shaded_blob(x, y, r, r * 0.96, base, wobble=0.05 + 0.06 * moving, seed=int(x * 7) % 13, t=t * 3, bulge=bulge)
        if ppu_r > 2.5:  # núcleo grande, desplazado hacia atrás al migrar
            nx_, ny_ = x - math.cos(heading) * r * 0.18 * moving, y - math.sin(heading) * r * 0.18 * moving
            nr = get("pgc_nucleus") if typ == "pgc" else tuple(c for c in base[:4])
            v.shaded_blob(nx_, ny_, r * 0.5, r * 0.48, nr, seed=3, steps=3, highlight=False)
            if ppu_r > 6:
                v.ellipse(nx_ + r * 0.12, ny_ - r * 0.1, r * 0.13, r * 0.13, base[-1])  # nucléolo
                v.ellipse(nx_ - r * 0.2, ny_ + r * 0.15, r * 0.07, r * 0.07, nr[0])  # cromatina
        if st.get("kit") and ppu_r > 9:  # receptores KIT en la membrana (Y)
            for i in range(10):
                a = 2 * math.pi * i / 10 + 0.3
                bx, by = x + math.cos(a) * r, y + math.sin(a) * r
                ox, oy = math.cos(a), math.sin(a)
                tip = (bx + ox * r * 0.28, by + oy * r * 0.28)
                v.line([(bx, by), tip], get("receptor")[3], width=max(1, v.px(r * 0.06)))
                for sg in (-1, 1):
                    v.line([tip, (tip[0] + (ox - sg * oy * 0.8) * r * 0.14, tip[1] + (oy + sg * ox * 0.8) * r * 0.14)],
                           get("receptor")[3], width=1)
                if st.get("bound", 0) > i / 10:  # ligando SCF unido
                    v.ellipse(tip[0] + ox * r * 0.12, tip[1] + oy * r * 0.12, r * 0.08, r * 0.08, get("signal")[3])
        return
    if typ == "epiblast_cell":
        v.shaded_blob(x, y, r * 0.55, r, get("epiblast")[1:], rot=heading, seed=2, steps=2); return
    if typ == "rbc_primitive":
        k = 1 + 0.1 * st.get("scale_pulse", 0)
        v.shaded_blob(x, y, r * k, r * 0.9 * k, get("blood")[1:], seed=9, steps=2, highlight=False)
        if ppu_r > 2.5:
            v.ellipse(x, y, r * 0.35, r * 0.35, get("blood")[0])
        return
    if typ == "rbc":
        v.shaded_blob(x, y, r, r * 0.92, get("blood"), seed=9, steps=3, highlight=False)
        v.ellipse(x, y, r * 0.45, r * 0.4, get("blood")[1]); return
    if typ == "leukocyte":
        v.shaded_blob(x, y, r, r, get("leuko"), wobble=0.06, seed=4, t=t)
        for i in range(3):
            a = 2 * math.pi * i / 3 + 0.5
            v.ellipse(x + math.cos(a) * r * 0.32, y + math.sin(a) * r * 0.32, r * 0.25, r * 0.25, get("neuron")[2])
        return
    if typ == "neuron":
        for i in range(5):
            a = 2 * math.pi * i / 5 + 0.3
            v.line([(x, y), (x + math.cos(a) * r * 2.2, y + math.sin(a) * r * 2.2),
                    (x + math.cos(a + 0.3) * r * 3, y + math.sin(a + 0.3) * r * 3)], get("neuron")[3], width=max(1, v.px(r * 0.2)))
        v.line([(x, y), (x + math.cos(heading) * r * 6, y + math.sin(heading) * r * 6)], get("neuron")[4], width=max(1, v.px(r * 0.25)))
        v.shaded_blob(x, y, r, r, get("neuron"), seed=6)
        v.ellipse(x, y, r * 0.4, r * 0.4, get("neuron")[0]); return
    if typ == "mitochondrion":
        v.shaded_blob(x, y, r * 1.8, r, get("mito"), rot=heading, seed=8)
        for i in range(-2, 3):
            cx_ = x + math.cos(heading) * i * r * 0.55
            cy_ = y + math.sin(heading) * i * r * 0.55
            v.line([(cx_ - math.sin(heading) * r * 0.6, cy_ + math.cos(heading) * r * 0.6),
                    (cx_ + math.sin(heading) * r * 0.2, cy_ - math.cos(heading) * r * 0.2)], get("mito")[1])
        return
    if typ == "signal":
        a = st.get("alpha", 1.0)
        rm = get("signal")
        v.ellipse(x, y, r, r, rm[3 if a > 0.5 else 2])
        if ppu_r > 2:
            v.dot(x - r * 0.3, y - r * 0.3, rm[4])
        return
    if typ == "dna":
        for i in range(24):
            u = i / 23; yy = y - r * 4 + u * r * 8; ph = u * 4 * math.pi + t
            x1, x2 = x + math.sin(ph) * r, x - math.sin(ph) * r
            v.line([(x1, yy), (x2, yy)], get("neural")[2])
            v.ellipse(x1, yy, r * 0.18, r * 0.18, get("signal")[3]); v.ellipse(x2, yy, r * 0.18, r * 0.18, get("allantois")[3])
        return
    v.ellipse(x, y, r, r, get("peach")[3])


def catalog():
    """Catálogo legible de la biblioteca (para documentación y la PWA)."""
    out = {k: c.meta for k, c in REGISTRY.items()}
    return {"structures": out, "entities": ENTITY_TYPES}

from . import components_genetics  # noqa: E402,F401  (registra los componentes de genética)
