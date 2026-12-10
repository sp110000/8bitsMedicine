"""Componentes de genética celular: cromosomas, meiosis, fecundación y túbulo seminífero.

Modelo pedagógico 2n = 4 (dos pares de homólogos: A largo, B corto). En humanos
2n = 46: la reducción se declara como simplificación. Colores: materno = rosa,
paterno = azul (convención didáctica, no tinción real). Bandas oscuras de las
cromátidas = patrón tipo bandeo G (esquemático).

Distinciones que el dibujo respeta:
  · Homólogos = un cromosoma materno + uno paterno (mismos loci, alelos quizá distintos).
  · Cromátidas hermanas = dos copias idénticas unidas por el centrómero tras la replicación.
  · La replicación duplica la cantidad de ADN (2c → 4c) sin cambiar el número de cromosomas.
"""
from __future__ import annotations
import math
from .components import component, T, draw_entity
from .palette import get, ramp, dim
from .pixel import lerp, ease, hashf, catmull

MAT, PAT = "oogonium", "spermatogonium"
ALLELE = {"A": get("signal")[3], "a": (150, 240, 80), "B": (255, 150, 60), "b": (90, 220, 230)}
CHROMS = {  # id: (longitud, origen, centrómero, loci [(posición, alelo)])
    "A_m": (18, MAT, 0.40, [(0.22, "A"), (0.75, "B")]),
    "A_p": (18, PAT, 0.40, [(0.22, "a"), (0.75, "B")]),
    "B_m": (11, MAT, 0.30, [(0.65, "b")]),
    "B_p": (11, PAT, 0.30, [(0.65, "b")]),
}


def _sm(a, b, s, s0, s1, kind="inout"):
    return lerp(a, b, ease((s - s0) / (s1 - s0), kind)) if s1 > s0 else b


def chromatid(v, x, y, L, ang, rmp, w, cen, loci, pinch=True, bands=True, off=0.0, part=1.0):
    """Una cromátida: tubo con constricción centromérica, bandas y loci génicos."""
    ux, uy = math.cos(ang), math.sin(ang); px_, py_ = -uy, ux
    n = max(6, int(v.px(L) * 0.8))
    sc = -L / 2 + cen * L
    pts = []
    for i in range(n):
        s = -L / 2 + L * part * i / (n - 1)
        o = off * (1 - 0.85 * math.exp(-((s - sc) / (L * 0.09)) ** 2)) if pinch else off
        pts.append((x + ux * s + px_ * o, y + uy * s + py_ * o))
    rf = lambda u: w * 0.5 * (1 - (0.5 * math.exp(-((-L / 2 + L * part * u - sc) / (L * 0.07)) ** 2) if pinch else 0)) \
        * (0.75 + 0.25 * math.sin(math.pi * min(1, max(0, u)) ) ** 0.3)
    v.tube(pts, rf, rmp[:4])
    if v.px(w) >= 3 and bands:  # bandeo esquemático
        for j in range(1, 7):
            s = -L / 2 + L * part * (j / 7 + 0.03 * math.sin(j * 2.3))
            if abs(s - sc) < L * 0.06:
                continue
            o = off * (1 - 0.85 * math.exp(-((s - sc) / (L * 0.09)) ** 2))
            cx_, cy_ = x + ux * s + px_ * o, y + uy * s + py_ * o
            v.line([(cx_ - px_ * w * 0.35, cy_ - py_ * w * 0.35), (cx_ + px_ * w * 0.35, cy_ + py_ * w * 0.35)], rmp[1],
                   width=max(1, int(v.px(w * 0.12))))
    for pos, al in loci:  # loci génicos: banda de color del alelo
        s = -L / 2 + L * pos
        if s > -L / 2 + L * part:
            continue
        o = off * (1 - 0.85 * math.exp(-((s - sc) / (L * 0.09)) ** 2))
        cx_, cy_ = x + ux * s + px_ * o, y + uy * s + py_ * o
        v.line([(cx_ - px_ * w * 0.5, cy_ - py_ * w * 0.5), (cx_ + px_ * w * 0.5, cy_ + py_ * w * 0.5)], ALLELE[al],
               width=max(1, int(v.px(w * 0.28))))


def chromosome(v, x, y, cid, ang, rep=1.0, cond=1.0, scale=1.0, w=None, sep=0.0, t=0.0, single=False):
    """Cromosoma completo. rep: 0 = una cromátida, 1 = dos cromátidas hermanas.
    cond < 1: cromatina descondensada (hebra). sep: separación de hermanas (anafase II)."""
    L, origin, cen, loci = CHROMS[cid]
    L *= scale; w = w or 3.6 * scale
    rmp = get(origin)
    if cond < 1:  # cromatina en interfase: hebra fina plegada en su territorio
        ux, uy = math.cos(ang), math.sin(ang)
        pts = []
        for i in range(24):
            s = -L / 2 + L * i / 23
            amp = (1 - cond) * L * 0.35
            k = hashf(i, len(cid), ord(cid[0]))
            pts.append((x + ux * s * (0.6 + 0.4 * cond) - uy * amp * math.sin(i * 1.9 + k * 3 + t * 0.4),
                        y + uy * s * (0.6 + 0.4 * cond) + ux * amp * math.sin(i * 1.9 + k * 3 + t * 0.4)))
        v.line(catmull(pts, 60), rmp[3], width=max(1, int(v.px(0.5 * scale))))
        if cond < 0.4:
            return
    if single:
        chromatid(v, x, y, L, ang, rmp, w * 0.72, cen, loci, pinch=False)
        return
    ox = w * 0.36 * (1 + sep * 10)
    px_, py_ = -math.sin(ang), math.cos(ang)
    if rep < 0.999:
        chromatid(v, x, y, L, ang, rmp, w * 0.72, cen, loci, pinch=False)
        if rep > 0.02:  # la copia se sintetiza a lo largo de la molécula
            chromatid(v, x + px_ * ox * 1.8 * rep, y + py_ * ox * 1.8 * rep, L, ang, rmp, w * 0.62, cen, loci, pinch=False, part=rep)
        return
    for sg in (-1, 1):
        chromatid(v, x, y, L, ang, rmp, w * 0.62, cen, loci, off=sg * ox)
    sc = -L / 2 + cen * L
    v.ellipse(x + math.cos(ang) * sc, y + math.sin(ang) * sc, w * 0.32, w * 0.32, rmp[1])  # centrómero


# ----------------------------------------------------------------------------------- meiosis

R = 62.0


def _meiosis(s):
    """Disposición de la célula meiótica para el estadio s∈[0, 9]."""
    P0 = {"A_m": (-20, -10, 0.3), "A_p": (14, 12, -0.8), "B_m": (18, -16, 1.2), "B_p": (-12, 16, 2.0)}
    PAIR = {"A_m": (-17.5, -4, math.pi / 2), "A_p": (-10.5, -4, math.pi / 2), "B_m": (13, 7, math.pi / 2), "B_p": (19, 7, math.pi / 2)}
    META1 = {"A_m": (-4.5, -14, math.pi / 2), "A_p": (4.5, -14, math.pi / 2), "B_p": (-4, 14, math.pi / 2), "B_m": (4, 14, math.pi / 2)}
    ANA1 = {"A_m": (-40, -12, math.pi / 2), "A_p": (40, -12, math.pi / 2), "B_p": (-40, 12, math.pi / 2), "B_m": (40, 12, math.pi / 2)}
    side = {"A_m": -1, "B_p": -1, "A_p": 1, "B_m": 1}
    cxs = {-1: _sm(-30, -46, s, 5, 6), 1: _sm(30, 46, s, 5, 6)}
    TEL1 = {c: (cxs[side[c]], -8 if c[0] == "A" else 8, math.pi / 2) for c in CHROMS}
    META2 = {c: (cxs[side[c]] + (-11 if c[0] == "A" else 10), 0.0, 0.0) for c in CHROMS}
    out = {"chrom": {}, "cells": [], "nuclei": [], "poles": [], "fibers": []}
    for c in CHROMS:
        if s < 2:
            x, y, a = P0[c]; rep = _sm(0, 1, s, 1.05, 1.95); cond = _sm(0.15, 1, s, 0, 1.0)
        elif s < 3:
            u = ease(s - 2); (x0, y0, a0), (x1, y1, a1) = P0[c], PAIR[c]
            x, y, a = lerp(x0, x1, u), lerp(y0, y1, u), lerp(a0, a1, u); rep, cond = 1, 1
        elif s < 4:
            u = ease(s - 3); (x0, y0, a0), (x1, y1, a1) = PAIR[c], META1[c]
            x, y, a = lerp(x0, x1, u), lerp(y0, y1, u), a1; rep, cond = 1, 1
        elif s < 5:
            u = ease(s - 4, "in"); (x0, y0, a0), (x1, y1, a1) = META1[c], ANA1[c]
            x, y, a = lerp(x0, x1, u), lerp(y0, y1, u), a1; rep, cond = 1, 1
        elif s < 6:
            u = ease(s - 5); (x0, y0, a0), (x1, y1, a1) = ANA1[c], TEL1[c]
            x, y, a = lerp(x0, x1, u), lerp(y0, y1, u), a1; rep, cond = 1, 1
        elif s < 7:
            u = ease(s - 6); (x0, y0, a0), (x1, y1, a1) = TEL1[c], META2[c]
            x, y, a = lerp(x0, x1, u), lerp(y0, y1, u), lerp(a0, a1, u); rep, cond = 1, 1
        else:
            x, y, a = META2[c]; rep, cond = 1, 1
        sep = _sm(0, 1, s, 7, 8, "in") if s >= 7 else 0.0
        out["chrom"][c] = (x, y, a, rep, cond, sep)
    # membranas celulares
    if s < 5:
        el = _sm(0, 8, s, 4, 5)
        out["cells"] = [(0, 0, R + el, R - el * 0.4)]
    elif s < 8:
        c = cxs[1]; r = _sm(R * 0.8, 40, s, 5, 6)
        out["cells"] = [(-c, 0, r, r), (c, 0, r, r)]
        if s < 6:
            out["bridge"] = (_sm(R * 0.7, 0, s, 5, 6))
    else:
        dy = _sm(0, 25, s, 8, 9); r = _sm(40, 25, s, 8, 9)
        out["cells"] = [(sx * 46, sy * dy, r, r * (1 - 0.15 * (1 - abs(sy)))) for sx in (-1, 1) for sy in (-1, 1)]
    # envoltura nuclear: desaparece en profase I, reaparece en telofase II
    if s < 2.8:
        out["nuclei"] = [(0, 2, 34, 31, 1 - ease((s - 2.2) / 0.6))]
    if s >= 8.5:
        a = ease((s - 8.5) / 0.5)
        dy = _sm(0, 25, s, 8, 9)
        out["nuclei"] = [(sx * 46, sy * dy, 12, 11, a) for sx in (-1, 1) for sy in (-1, 1)]
    # huso: meiosis I (polos laterales) y meiosis II (polos verticales en cada célula)
    if 2.4 <= s < 5.6:
        a = min(1.0, (s - 2.4) / 0.6, (5.6 - s) / 0.4)
        out["poles"] = [(-R * 0.85, 0, a), (R * 0.85, 0, a)]
        for c, (x, y, *_r) in out["chrom"].items():
            pole = -R * 0.85 if side[c] < 0 else R * 0.85
            if s >= 2.9:
                out["fibers"].append(((pole, 0), (x, y), a))
    if 6.2 <= s < 8.6:
        a = min(1.0, (s - 6.2) / 0.5, (8.6 - s) / 0.4)
        for sx in (-1, 1):
            cx = cxs[1] * sx
            out["poles"] += [(cx, -32, a), (cx, 32, a)]
        for c, (x, y, *_r) in out["chrom"].items():
            for sg in (-1, 1):
                out["fibers"].append(((x, sg * 32), (x, y), a))
    return out


def _counter(s):
    if s < 1.5:
        return "2n = 4 cromosomas · ADN 2c", "Interfase (G1)"
    if s < 2.2:
        return "2n = 4 cromosomas · ADN 4c", "Fase S: replicación"
    if s < 5.5:
        return "2n = 4 cromosomas · ADN 4c", ["Profase I: homólogos apareados", "Metafase I", "Anafase I: se separan homólogos"][min(2, int(s - 2.2))]
    if s < 8.5:
        return "n = 2 por célula · ADN 2c", ["Telofase I", "Metafase II", "Anafase II: se separan hermanas"][min(2, int(s - 5.5))]
    return "n = 2 por célula · ADN 1c", "Cuatro espermátidas haploides"


@component("meiotic_cell", "celular", 4,
           params={"stage": "0 interfase → 1 condensación → 2 replicada → 3 sinapsis → 4 metafase I → 5 anafase I → "
                    "6 telofase I → 7 metafase II → 8 anafase II → 9 cuatro células haploides"},
           anchors=("center", "nucleus", "pair_A", "pair_B", "pole_L", "pole_R", "cell_L", "cell_R", "A_m", "A_p", "B_m", "B_p"),
           states=("interfase", "fase S", "profase I", "metafase I", "anafase I", "telofase I", "metafase II", "anafase II", "espermátidas"),
           doc="Espermatocito en meiosis con núcleo, cromatina, cromosomas homólogos materno/paterno, cromátidas hermanas, "
               "centrosomas, huso, citocinesis y orgánulos. Expone el recuento de cromosomas y de ADN.")
class MeioticCell:
    def info(self, p):
        c, ph = _counter(p.get("stage", 0)); return {"counter": c, "phase": ph}

    def anchors(self, p):
        L = _meiosis(p.get("stage", 0))
        a = {"center": T(p, 0, 0), "nucleus": T(p, 0, 2), "pole_L": T(p, -R * 0.85, 0), "pole_R": T(p, R * 0.85, 0),
             "cell_L": T(p, -46, 0), "cell_R": T(p, 46, 0)}
        for c, (x, y, *_r) in L["chrom"].items():
            a[c] = T(p, x, y)
        a["pair_A"] = T(p, *[(u + w) / 2 for u, w in zip(L["chrom"]["A_m"][:2], L["chrom"]["A_p"][:2])])
        a["pair_B"] = T(p, *[(u + w) / 2 for u, w in zip(L["chrom"]["B_m"][:2], L["chrom"]["B_p"][:2])])
        return a

    def draw(self, v, p, t):
        s_ = p.get("scale", 1); st = p.get("stage", 0.0); L = _meiosis(st)
        cyto, mem = get("sertoli"), get("peach")
        # citoplasma + membrana plasmática (sombreado escalonado)
        if L.get("bridge"):
            v.tube([T(p, -L["cells"][0][0] * 0 - 30, 0), T(p, 30, 0)], L["bridge"] * s_ * 0.6, dim(cyto, 0.9)[1:])
        for i, (cx, cy, rx, ry) in enumerate(L["cells"]):
            x, y = T(p, cx, cy)
            v.shaded_blob(x, y, rx * s_ + 2.5 * s_, ry * s_ + 2.5 * s_, mem[1:4], wobble=0.015, seed=i, t=t * 0.4, highlight=False)
            v.shaded_blob(x, y, rx * s_, ry * s_, dim(cyto, 0.8), wobble=0.015, seed=i, t=t * 0.4)
            if v.ppu * s_ > 1.4:  # orgánulos anclados a cada célula (continuidad)
                for k in range(int(5 * rx / R) + 2):
                    a = 2 * math.pi * hashf(i, k, 3); rr = 0.62 + 0.25 * hashf(k, i, 5)
                    draw_entity(v, "mitochondrion", x + math.cos(a) * rx * rr * s_, y + math.sin(a) * ry * rr * s_,
                                1.6 * s_, a + 1.2, t, {})
                for k in range(3):  # retículo endoplásmico rugoso (arcos con ribosomas)
                    a0 = 2 * math.pi * hashf(i, k, 9)
                    pts = [(x + math.cos(a0 + j * 0.12) * rx * (0.52 + 0.05 * k) * s_, y + math.sin(a0 + j * 0.12) * ry * (0.52 + 0.05 * k) * s_) for j in range(7)]
                    v.line(pts, cyto[4], width=1)
                    if v.ppu * s_ > 3:
                        for q in pts[::2]:
                            v.dot(*q, get("mito")[3])
        # envoltura nuclear con poros, nucléolo
        for (nx, ny, rx, ry, a) in L["nuclei"]:
            if a <= 0.02:
                continue
            x, y = T(p, nx, ny)
            env = get("neural")
            if a > 0.5:
                v.ellipse(x, y, rx * s_ + 1.2 * s_, ry * s_ + 1.2 * s_, env[3])
                v.ellipse(x, y, rx * s_, ry * s_, dim(get("neural"), 0.45)[2])
            n = int(26 * a)
            for k in range(n):  # poros nucleares / fragmentos de envoltura
                ang = 2 * math.pi * k / 26
                v.ellipse(x + math.cos(ang) * rx * s_, y + math.sin(ang) * ry * s_, 1.0 * s_, 1.0 * s_, env[4])
            if st < 1.0 and rx > 20:
                v.shaded_blob(x + 8 * s_, y - 6 * s_, 6 * s_, 5 * s_, get("neural")[:4], seed=4)  # nucléolo
        # huso: centrosomas con centriolos, fibras y ásteres
        for (fx, fy), (tx, ty), a in L["fibers"]:
            if a > 0.3:
                v.line([T(p, fx, fy), T(p, tx, ty)], (150, 220, 200) if a > 0.7 else (80, 130, 130), width=1)
        for (px_, py_, a) in L["poles"]:
            if a < 0.3:
                continue
            x, y = T(p, px_, py_)
            for k in range(10):  # áster
                ang = 2 * math.pi * k / 10
                v.line([(x, y), (x + math.cos(ang) * 7 * s_, y + math.sin(ang) * 7 * s_)], (110, 170, 160), width=1)
            v.ellipse(x, y, 2.4 * s_, 2.4 * s_, get("signal")[2])
            v.rect(x - 1.4 * s_, y - 0.5 * s_, x + 1.4 * s_, y + 0.5 * s_, get("signal")[4])
            v.rect(x - 0.5 * s_, y - 1.4 * s_, x + 0.5 * s_, y + 1.4 * s_, get("signal")[4])
        # cromosomas
        for c, (x, y, a, rep, cond, sep) in L["chrom"].items():
            wx, wy = T(p, x, y)
            if st >= 7:  # anafase II: cada cromátida hermana a un polo
                d = lerp(1.2, 22, sep) * s_
                for sg in (-1, 1):
                    dy = _sm(0, 25, st, 8, 9) * sg * s_ if st >= 8 else 0
                    chromosome(v, wx, wy + sg * d * (1 if st < 8 else 0) + dy, c, a, scale=s_, single=True)
            else:
                chromosome(v, wx, wy, c, a, rep=rep, cond=cond, scale=s_, t=t)


# ----------------------------------------------------------------------------------- primer plano

@component("homolog_pair", "molecular", 4,
           params={"rep": "0 = sin replicar, 1 = dos cromátidas hermanas", "scale": "tamaño"},
           anchors=("maternal", "paternal", "locus_m", "locus_p", "locus2_m", "locus2_p", "sisters_m", "centromere_m"),
           doc="Par de cromosomas homólogos en primer plano: materno y paterno, loci génicos con alelos, centrómero, "
               "cromátidas hermanas y bandeo. A gran aumento muestra la fibra de cromatina.")
class HomologPair:
    def info(self, p):
        r = p.get("rep", 1.0)
        return {"counter": "1 cromátida por cromosoma · ADN 2c" if r < 0.5 else "2 cromátidas · ADN 4c · mismos cromosomas"}

    def anchors(self, p):
        sc = p.get("scale", 1.0) * 5.5
        L, _, cen, loci = CHROMS["A_m"]
        y = lambda u: (-L / 2 + L * u) * sc
        return {"maternal": T(p, -24, 0), "paternal": T(p, 24, 0),
                "locus_m": T(p, -24, y(loci[0][0])), "locus_p": T(p, 24, y(loci[0][0])),
                "locus2_m": T(p, -24, y(loci[1][0])), "locus2_p": T(p, 24, y(loci[1][0])),
                "sisters_m": T(p, -24, y(0.9)), "centromere_m": T(p, -24, y(cen))}

    def draw(self, v, p, t):
        sc = p.get("scale", 1.0) * 5.5; rep = p.get("rep", 1.0)
        cx, cy = T(p, 0, 0)  # contexto: nucleoplasma tenue (seguimos dentro del núcleo)
        v.ellipse(cx, cy, 70 * p.get("scale", 1.0), 92 * p.get("scale", 1.0), get("pgc_nucleus")[0], depth=0.9)
        v.ellipse(cx, cy, 58 * p.get("scale", 1.0), 80 * p.get("scale", 1.0), get("pgc_nucleus")[1], depth=0.9)
        for c, dx in (("A_m", -24), ("A_p", 24)):
            x, y = T(p, dx, 0)
            chromosome(v, x, y, c, math.pi / 2, rep=rep, scale=sc, w=3.4 * sc * 0.55)
            if v.px(sc) > 14:  # fibra de cromatina: bucles finos en el borde (sólo a gran aumento)
                Lc = CHROMS[c][0] * sc
                for k in range(18):
                    yy = y - Lc / 2 + Lc * (k + 0.5) / 18
                    xx = x + (1 if k % 2 else -1) * sc * 1.05
                    v.ellipse(xx, yy, 0.18 * sc, 0.3 * sc, get(CHROMS[c][1])[2])


# ----------------------------------------------------------------------------------- fecundación

@component("fertilization", "celular", 4,
           params={"stage": "0 espermatozoide se acerca → 1 fusión → 2 segundo corpúsculo polar y pronúcleos → "
                    "3 pronúcleos se aproximan → 4 cromosomas de ambos en el primer huso (2n)"},
           anchors=("oocyte", "sperm", "zona", "polar1", "polar2", "pronucleus_f", "pronucleus_m", "spindle", "corona"),
           doc="Ovocito en metafase II con zona pelúcida, corona radiada y primer corpúsculo polar; entrada del "
               "espermatozoide, segundo corpúsculo polar, pronúcleos y primer huso mitótico del cigoto.")
class Fertilization:
    def info(self, p):
        s = p.get("stage", 0)
        if s < 2:
            return {"counter": "Ovocito II (n) + espermatozoide (n)", "phase": "Fecundación"}
        if s < 3.6:
            return {"counter": "Pronúcleos: n + n", "phase": "Pronúcleos"}
        return {"counter": "Cigoto: 2n = 4 (humano: 2n = 46)", "phase": "Dotación diploide restablecida"}

    def _sperm(self, s):
        path = [(190, -80), (130, -50), (95, -30), (68, -18)]
        u = ease(min(1.0, s), "out")
        k = min(len(path) - 2, int(u * (len(path) - 1))); f = u * (len(path) - 1) - k
        x = lerp(path[k][0], path[k + 1][0], f); y = lerp(path[k][1], path[k + 1][1], f)
        if s > 1:
            x, y = lerp(68, 26, ease(min(1, s - 1))), lerp(-18, 8, ease(min(1, s - 1)))
        return x, y

    def anchors(self, p):
        s = p.get("stage", 0)
        fx, fy = (lerp(-26, -9, ease(max(0, min(1, s - 2.6)))), -6)
        mx, my = (lerp(26, 9, ease(max(0, min(1, s - 2.6)))), 6)
        return {"oocyte": T(p, 0, 0), "sperm": T(p, *self._sperm(s)), "zona": T(p, -52, 52), "polar1": T(p, 54, -50),
                "polar2": T(p, -44, -62), "pronucleus_f": T(p, fx, fy), "pronucleus_m": T(p, mx, my), "spindle": T(p, 0, 0),
                "corona": T(p, -70, -60)}

    def draw(self, v, p, t):
        s_ = p.get("scale", 1); st = p.get("stage", 0.0)
        ox, oy = T(p, 0, 0)
        # corona radiada (células foliculares)
        for k in range(26):
            a = 2 * math.pi * k / 26 + 0.1 * math.sin(k)
            rr = 92 + 6 * hashf(k, 2)
            v.shaded_blob(ox + math.cos(a) * rr * s_, oy + math.sin(a) * rr * s_, 7 * s_, 5.5 * s_, get("peach")[1:5], rot=a, seed=k, steps=3)
        # zona pelúcida (glucoproteica, tramada) + espacio perivitelino
        v.ellipse(ox, oy, 82 * s_, 82 * s_, get("amnion")[2])
        v.ellipse(ox, oy, 78 * s_, 78 * s_, get("amnion")[3])
        v.ellipse(ox, oy, 73 * s_, 73 * s_, get("navy")[2])
        # corpúsculos polares
        v.shaded_blob(*T(p, 54, -50), 8 * s_, 7 * s_, get("sertoli"), seed=3)
        if st >= 1.6:
            a = ease((st - 1.6) / 0.6)
            v.shaded_blob(*T(p, lerp(-38, -44, a), lerp(-50, -62, a)), 7 * s_ * a + 0.5, 6 * s_ * a + 0.5, get("sertoli"), seed=4)
        # ovoplasma con gránulos corticales
        v.shaded_blob(ox, oy, 68 * s_, 68 * s_, dim(get("gonad"), 0.85), seed=9)
        if v.ppu * s_ > 1.0:
            for k in range(40):
                a = 2 * math.pi * k / 40
                v.dot(ox + math.cos(a) * 64 * s_, oy + math.sin(a) * 64 * s_, get("gonad")[5])
            for k in range(16):
                a = 2 * math.pi * hashf(k, 1); rr = 20 + 36 * hashf(k, 2)
                draw_entity(v, "mitochondrion", ox + math.cos(a) * rr * s_, oy + math.sin(a) * rr * s_, 1.6 * s_, a, t, {})
        # cromosomas maternos: metafase II en la corteza → segundo corpúsculo polar + pronúcleo femenino
        if st < 2:
            x, y = T(p, -36, -44)
            v.line([T(p, -48, -52), T(p, -24, -36)], (150, 220, 200), width=1)
            sep = ease(max(0, (st - 1.1) / 0.6), "in")
            for c, dy in (("A_m", -5), ("B_p", 5)):
                cid = c
                if sep <= 0:
                    chromosome(v, x + dy * 0.6, y + dy, cid, -0.6 + math.pi / 2, scale=s_ * 0.8)
                else:
                    chromosome(v, x + dy * 0.6 - 6 * sep, y + dy - 8 * sep, cid, -0.6 + math.pi / 2, scale=s_ * 0.8, single=True)
                    chromosome(v, x + dy * 0.6 + 4 * sep, y + dy + 6 * sep, cid, -0.6 + math.pi / 2, scale=s_ * 0.8, single=True)
        # espermatozoide
        sx, sy = T(p, *self._sperm(min(st, 2)))
        if st < 1.4:
            tail = []
            for i in range(26):
                d = i * 4.0
                tail.append((sx + d * 0.9 * s_, sy - d * 0.45 * s_ + math.sin(t * 14 - i * 0.6) * (1 + i * 0.12) * s_))
            v.line(tail, get("bone")[4] if st < 1 else get("bone")[2], width=max(1, int(v.px(0.8))))
            v.shaded_blob(sx, sy, 6.5 * s_, 4.2 * s_, get(PAT), rot=-0.45, seed=2, steps=3)
            v.ellipse(sx - 2 * s_, sy + 1 * s_, 2.4 * s_, 1.6 * s_, get("signal")[2])  # acrosoma
        # pronúcleos
        if st >= 1.8:
            a = ease((st - 1.8) / 0.6)
            an = self.anchors(p)
            for key, cids, org in (("pronucleus_f", ("A_m", "B_p"), MAT), ("pronucleus_m", ("A_p", "B_m"), PAT)):
                x, y = an[key]
                env = 1 - ease(max(0, (st - 3.3) / 0.4))
                if env > 0.05:
                    v.ellipse(x, y, 13 * s_ * a, 13 * s_ * a, get(org)[2])
                    v.ellipse(x, y, 11.5 * s_ * a, 11.5 * s_ * a, dim(get(org), 0.5)[1])
                if st < 3.6:
                    for j, c in enumerate(cids):
                        chromosome(v, x + (j - 0.5) * 9 * s_, y, c, 1.3 + j, rep=_sm(0, 1, st, 2.6, 3.4), cond=_sm(0.2, 1, st, 2.2, 3.5), scale=s_ * 0.75, t=t)
        # primer huso mitótico del cigoto: 2n restablecido
        if st >= 3.6:
            a = ease((st - 3.6) / 0.4)
            for pole in (-30, 30):
                v.ellipse(*T(p, 0, pole), 2.4 * s_, 2.4 * s_, get("signal")[3])
            for j, c in enumerate(("A_m", "A_p", "B_m", "B_p")):
                x0 = (-21 + j * 14)
                fx, fy = self.anchors(p)["pronucleus_f" if c in ("A_m", "B_p") else "pronucleus_m"]
                x = lerp(fx, T(p, x0, 0)[0], a); y = lerp(fy, T(p, x0, 0)[1], a)
                for pole in (-30, 30):
                    v.line([T(p, 0, pole), (x, y)], (120, 190, 170), width=1)
                chromosome(v, x, y, c, 0.0, scale=s_ * 0.8)


# ----------------------------------------------------------------------------------- túbulo seminífero

@component("seminiferous_tubule", "tisular", 3,
           params={"r": "radio"},
           anchors=("center", "lumen", "spermatocyte", "spermatogonia", "spermatids", "sertoli", "leydig", "basement"),
           doc="Túbulo seminífero (corte transversal, adulto): membrana basal y células mioides, células de Sertoli, "
               "espermatogonias basales, espermatocitos con cromosomas condensados, espermátidas y espermatozoides "
               "hacia la luz; intersticio con células de Leydig y capilares.")
class SeminiferousTubule:
    SPC = -0.62  # ángulo del espermatocito destacado

    def anchors(self, p):
        r = p.get("r", 110)
        return {"center": T(p, 0, 0), "lumen": T(p, 0, 0), "basement": T(p, r * 0.98, 0),
                "spermatocyte": T(p, math.cos(self.SPC) * r * 0.74, math.sin(self.SPC) * r * 0.74),
                "spermatogonia": T(p, math.cos(2.4) * r * 0.9, math.sin(2.4) * r * 0.9),
                "spermatids": T(p, math.cos(1.2) * r * 0.5, math.sin(1.2) * r * 0.5),
                "sertoli": T(p, math.cos(-2.2) * r * 0.7, math.sin(-2.2) * r * 0.7),
                "leydig": T(p, -r * 1.22, r * 0.55)}

    def draw(self, v, p, t):
        s_ = p.get("scale", 1); r = p.get("r", 110) * s_
        cx, cy = T(p, 0, 0)
        lod = v.ppu * s_
        # intersticio: células de Leydig y capilares
        for k in range(9):
            a = 2 * math.pi * k / 9 + 0.35
            rr = r * (1.25 + 0.1 * hashf(k, 1))
            x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
            if k % 3 == 0:
                v.tube([(x - 10 * s_, y - 6 * s_), (x + 12 * s_, y + 4 * s_)], 3.2 * s_, get("blood")[1:5], lumen=(0.4, get("blood")[1]))
            else:
                for j in range(4):
                    v.shaded_blob(x + (j % 2) * 8 * s_, y + (j // 2) * 7 * s_, 4.5 * s_, 4 * s_, get("yolk")[1:5], seed=k * 4 + j, steps=3)
        # lámina propia (células mioides) y membrana basal
        v.ellipse(cx, cy, r + 5 * s_, r + 5 * s_, get("mesoderm")[1])
        v.ellipse(cx, cy, r + 2 * s_, r + 2 * s_, get("mesoderm")[3])
        v.ellipse(cx, cy, r, r, get("sertoli")[1])
        # epitelio seminífero: células de Sertoli radiales
        for k in range(14):
            a = 2 * math.pi * k / 14
            pts = [(cx + math.cos(a + 0.05 * math.sin(i)) * r * (0.97 - i * 0.12), cy + math.sin(a + 0.05 * math.sin(i)) * r * (0.97 - i * 0.12)) for i in range(5)]
            v.tube(pts, lambda u: (7 - 3 * u) * s_, get("sertoli")[1:5])
            if lod > 0.8:
                x, y = pts[1]; v.ellipse(x, y, 2.4 * s_, 3 * s_, get("sertoli")[0])
        # luz con colas de espermatozoides
        v.ellipse(cx, cy, r * 0.36, r * 0.36, get("navy")[2])
        for k in range(18):
            a = 2 * math.pi * k / 18 + 0.2
            hx, hy = cx + math.cos(a) * r * 0.42, cy + math.sin(a) * r * 0.42
            tail = [(hx - math.cos(a) * i * 2.2 * s_ + math.sin(t * 6 + k + i * 0.7) * 0.8 * s_,
                     hy - math.sin(a) * i * 2.2 * s_ + math.cos(t * 6 + k + i * 0.7) * 0.8 * s_) for i in range(9)]
            v.line(tail, get("bone")[3], width=1)
            v.ellipse(hx, hy, 2.0 * s_, 1.3 * s_, get(PAT)[3])
        # capas celulares germinales, de la base a la luz
        layers = [(0.9, 24, "spermatogonium", 4.6), (0.74, 18, "spermatocyte", 6.6), (0.56, 26, "spermatid", 3.4)]
        for rf, n, kind, cr in layers:
            for k in range(n):
                a = 2 * math.pi * (k + 0.5) / n + rf
                if kind == "spermatocyte" and abs(math.atan2(math.sin(a - self.SPC), math.cos(a - self.SPC))) < 0.12:
                    a = self.SPC  # el espermatocito destacado (anclaje persistente)
                x, y = cx + math.cos(a) * r * rf, cy + math.sin(a) * r * rf
                if kind == "spermatogonium":
                    draw_entity(v, "spermatogonium", x, y, cr * s_, a, t, {"halo": 0})
                elif kind == "spermatocyte":
                    v.shaded_blob(x, y, cr * s_, cr * s_, dim(get("sertoli"), 0.9), seed=k, steps=4)
                    v.ellipse(x, y, cr * 0.62 * s_, cr * 0.62 * s_, dim(get("neural"), 0.45)[2])
                    if lod > 1.2:  # cromosomas condensados visibles (profase I)
                        for j in range(4):
                            b = a + j * 1.6
                            q = [(x + math.cos(b) * cr * 0.4 * s_, y + math.sin(b) * cr * 0.4 * s_),
                                 (x + math.cos(b + 0.9) * cr * 0.1 * s_, y + math.sin(b + 0.9) * cr * 0.1 * s_)]
                            v.line(q, get(MAT if j % 2 else PAT)[3], width=max(1, int(v.px(0.6 * s_))))
                else:
                    v.shaded_blob(x, y, cr * s_, cr * 0.9 * s_, get("leuko")[1:], seed=k, steps=3, highlight=False)
                    v.dot(x, y, get(PAT)[2])
