"""Biblioteca de estadios de Carnegie 9–17 (semanas 3–6 posfecundación). Activo maestro reutilizable (V6.2).

Cada estadio se construye con SU PROPIA morfología: qué estructuras existen, cuántas hay y cómo se relacionan.
No es un modelo escalado o deformado: las somitas se añaden, los neuroporos se cierran, los arcos faríngeos
aparecen en orden craneocaudal, los esbozos de los miembros emergen, se aplanan en placas y forman rayos digitales.

Datos (edad posfecundación, longitud máxima, somitas e hitos): O'Rahilly R, Müller F. Developmental stages in human
embryos: revised and new measurements. Cells Tissues Organs 2010;192:73-84; O'Rahilly & Müller, Developmental Stages
in Human Embryos, Carnegie Inst. Publ. 637 (1987); Hill MA, Embryology (UNSW), páginas «Carnegie Stage 9…17».
Las edades son medias aproximadas (± 1 día); las longitudes, intervalos publicados.

Simplificaciones declaradas (mostrar en pantalla «geometría esquemática»):
- escala NORMALIZADA por estadio para el encuadre (la longitud real se rotula); el estadio 9 crece de ~2 mm a ~13 mm
  en el estadio 17 (×6);
- superficie lisa, sin pliegues finos; la translucidez es aproximada (dispersión subsuperficial del material);
- el amnios y el corion no se muestran (sí el saco vitelino y el pedículo de conexión);
- la curvatura del cuerpo y el tamaño relativo de la cabeza se interpolan de las tablas por estadio.

Sistema: plano sagital x-y, +z = lado izquierdo, cabeza arriba-izquierda, dorsal hacia fuera del arco.
"""
from __future__ import annotations

import math

import numpy as np

VERSION = "1.0"
FIDELITY = "esquemática anatómica por estadio (pendiente de validación del director médico)"
SOURCES = ("O'Rahilly & Müller 2010, Cells Tissues Organs 192:73; O'Rahilly & Müller 1987, Carnegie Publ. 637; "
           "Hill MA, Embryology UNSW (Carnegie Stages 9–17); Langman 15.ª ed. caps. 5–6")

# estadio: edad (días posfecundación), longitud máxima (mm, intervalo), somitas (intervalo), hitos externos
STAGES = {
    9:  dict(dias=20, mm=(1.5, 2.5), somitas=(1, 3), hitos="primeras somitas; surco neural profundo; pliegues neurales abiertos; disco sobre el saco vitelino"),
    10: dict(dias=22, mm=(2.0, 3.5), somitas=(4, 12), hitos="los pliegues neurales empiezan a fusionarse (región cervical); neuroporos abiertos; prominencia cardíaca; primer arco"),
    11: dict(dias=24, mm=(2.5, 4.5), somitas=(13, 20), hitos="cierre del neuroporo rostral; arcos 1–2; vesícula óptica; fosita ótica; curvatura incipiente"),
    12: dict(dias=26, mm=(3.0, 5.0), somitas=(21, 29), hitos="cierre del neuroporo caudal; arcos 1–3; esbozo del miembro superior; curvatura en C"),
    13: dict(dias=28, mm=(4.0, 6.0), somitas=(30, 34), hitos="arcos 1–4; esbozo del miembro inferior; vesícula ótica cerrada; placoda del cristalino"),
    14: dict(dias=32, mm=(5.0, 7.0), somitas=None, hitos="fosita del cristalino y copa óptica; miembro superior alargado; prominencia hepática"),
    15: dict(dias=33, mm=(7.0, 9.0), somitas=None, hitos="vesícula del cristalino cerrada; placa de la mano; fositas nasales"),
    16: dict(dias=37, mm=(8.0, 11.0), somitas=None, hitos="placa del pie; montículos auriculares; pigmento retiniano visible"),
    17: dict(dias=41, mm=(11.0, 14.0), somitas=None, hitos="rayos digitales en la mano; cabeza mayor; tronco más recto"),
}

CURV = {9: 0, 10: 25, 11: 120, 12: 225, 13: 280, 14: 290, 15: 285, 16: 270, 17: 245}   # grados de arco del eje
HEAD = {9: 0.0, 10: 0.20, 11: 0.26, 12: 0.30, 13: 0.33, 14: 0.36, 15: 0.39, 16: 0.42, 17: 0.46}  # radio cefálico relativo
PARAMS = {"stage": "estadio de Carnegie 9–17 (entero)", "size": "escala del modelo (1.0)", "yolk": "mostrar saco vitelino (true)",
          "intestino": "tubo intestinal interno (intestino primitivo; anterior/medio/posterior según estadio) (false)",
          "alantoides": "divertículo alantoideo desde la pared caudal del saco vitelino hacia el pedículo (false)",
          "cgp": "'saco' (pared del saco vitelino junto a la base del alantoides) | 'intestino' (epitelio del intestino posterior) | null"}
# EP06 E2–E3 (Langman 15.ª cap. 6 y 16; Larsen 6.ª cap. 16; Mamsen 2012): a 3–4 semanas las CGP se reconocen en la pared del
# saco vitelino cerca de la base del alantoides; el plegamiento (≈ CS10–12) incorpora la porción dorsal del saco vitelino
# como intestino primitivo; el intestino posterior (caudal) contiene las CGP en su epitelio. Posiciones ilustrativas.
ANCHORS = ["head", "heart", "eye", "otic", "upper_limb", "lower_limb", "tail", "yolk_sac", "neuropore_rostral",
           "neuropore_caudal", "somites", "arches", "center"]


def ficha(stage):
    d = dict(STAGES[int(stage)]); d["estadio"] = int(stage); d["semana"] = round(d["dias"] / 7, 1); return d


def _E(c, r, rot=0.0, mat=None):
    n = {"prim": "ellipsoid", "c": [float(x) for x in c], "r": [float(x) for x in r], "rot": [0, 0, float(rot)]}
    if mat:
        n["mat"] = mat
    return n


def _axis(stage, L=40.0, n=24):
    """Eje corporal (cabeza → cola) como arco de curvatura total CURV[stage]: la cabeza arriba a la izquierda, el dorso
    convexo hacia fuera; con la curvatura en C la cola se curva bajo la prominencia cardíaca. Centrado en el origen."""
    C = CURV[stage]; u = np.linspace(0, 1, n)
    if C < 5:
        P = np.c_[np.linspace(-L / 2, L / 2, n), np.zeros(n)]; N = np.tile([0.0, 1.0], (n, 1))
    else:
        R = L / math.radians(C); th0 = math.radians(90 + min(C / 2, 60)); th = th0 - math.radians(C) * u
        P = np.c_[R * np.cos(th), R * np.sin(th)]; N = np.c_[np.cos(th), np.sin(th)]
    P = P - P.mean(0)
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True)
    return P, T, N, u


def build(p):
    st = int(p.get("stage", 16)); s = float(p.get("size", 1.0))
    if st not in STAGES:
        raise ValueError("embryo_carnegie: estadio 9–17")
    L = 40.0 * s; P, T, N, u = _axis(st, L)
    n = len(P); kids, inner, cav, fine = [], [], [], []
    X = lambda i, d=0.0, z=0.0: np.r_[P[i] + N[i] * d, z]   # noqa: E731  punto a distancia d dorsal (+) / ventral (−)
    disc = st == 9
    # ---------------------------------------------------------------- cuerpo
    if disc:     # disco embrionario trilaminar alargado, convexo dorsalmente, sobre el saco vitelino
        w = np.interp(u, [0, 0.2, 0.6, 1], [0.32, 0.36, 0.30, 0.16]) * L * 0.5
        for i in range(0, n, 2):
            kids.append(_E(X(i), [L / n * 1.6, 1.5 * s, w[i]], math.degrees(math.atan2(T[i, 1], T[i, 0])), "embryo_skin"))
        # pliegues neurales elevados a ambos lados del surco neural (abiertos en toda la longitud)
        for zs in (1, -1):
            pts = [X(i, 0.9 * s, zs * w[i] * 0.28).tolist() for i in range(1, n - 6, 2)]
            kids.append({"prim": "chain", "pts": pts, "radii": [1.4 * s] * len(pts), "k": 0.6 * s, "mat": "embryo_skin"})
        cav.append({"prim": "chain", "pts": [X(i, 1.6 * s).tolist() for i in range(1, n - 6, 2)], "radii": [0.55 * s] * len(range(1, n - 6, 2))})
    else:
        r0 = 3.2 * s * (1 + 0.25 * (st - 10) / 7)
        rad = r0 * np.interp(u, [0, 0.15, 0.45, 0.8, 1.0], [0.9, 1.0, 1.05, 0.7, 0.25])
        kids.append({"prim": "chain", "pts": [X(i).tolist() for i in range(n)], "radii": rad.tolist(), "k": 2.0 * s, "mat": "embryo_skin"})
        # tubo neural dorsal; neuroporos abiertos (surco) según estadio
        open_r = st <= 10; open_c = st <= 11
        i0 = 2 if not open_r else 4; i1 = n - 2 if not open_c else n - 5
        ridge = [X(i, rad[i] * 0.82).tolist() for i in range(i0, i1)]
        kids.append({"prim": "chain", "pts": ridge, "radii": [r * 0.32 for r in rad[i0:i1]], "k": 1.0 * s, "mat": "embryo_skin"})
        if open_r:
            cav.append({"prim": "chain", "pts": [X(i, rad[i] * 0.95).tolist() for i in range(0, 5)], "radii": [0.45 * s] * 5})
        if open_c:
            cav.append({"prim": "chain", "pts": [X(i, rad[i] * 0.95).tolist() for i in range(n - 6, n)], "radii": [0.4 * s] * 6})
        # cabeza: rombencéfalo, mesencéfalo (vértice) y prosencéfalo, crecen con el estadio
        hr = HEAD[st] * L * 0.5
        hc = X(1, hr * 0.15)
        kids += [_E(hc, [hr, hr * 0.95, hr * 0.85], 0, "embryo_skin"),
                 _E(X(0, hr * 0.55) + np.r_[T[0] * -hr * 0.3, 0], [hr * 0.8, hr * 0.75, hr * 0.7], 0, "embryo_skin")]
        if st >= 13:   # prosencéfalo prominente, ventral al mesencéfalo
            kids.append(_E(X(0, -hr * 0.35) + np.r_[T[0] * -hr * 0.55, 0], [hr * 0.78, hr * 0.8, hr * 0.72], -25, "embryo_skin"))
    # ---------------------------------------------------------------- somitas (pares, añadidas en orden craneocaudal)
    smin, smax = STAGES[st]["somitas"] or (34, 34)
    ns = (smin + smax) // 2
    if st >= 15:
        ns = 0      # desde el estadio 15 dejan de verse como relieves definidos en la superficie (dermomiotomos)
    if ns:
        span = (0.18, 0.18 + min(0.78, 0.023 * ns)) if not disc else (0.42, 0.42 + 0.03 * ns)
        for k in range(ns):
            uu = span[0] + (span[1] - span[0]) * (k + 0.5) / ns; i = int(round(uu * (n - 1)))
            rr = (rad[i] if not disc else 1.0 * s)
            sz = max(0.45 * s, min(1.3 * s, (span[1] - span[0]) * L / ns * 0.45))
            for zs in (1, -1):
                c = X(i, (rr * 0.62) if not disc else 1.2 * s, zs * (rr * 0.74 if not disc else 2.6 * s))
                fine.append(_E(c, [sz, sz * 0.8, sz * 0.9], math.degrees(math.atan2(T[i, 1], T[i, 0])), "somite"))
    A = {"center": np.zeros(3), "tail": np.r_[P[-1], 0], "head": np.r_[P[0], 0], "somites": np.r_[P[n // 2], 0]}
    if not disc:
        hr = HEAD[st] * L * 0.5
        # ------------------------------------------------------------ arcos faríngeos (1 → 4, craneocaudal)
        narc = {10: 1, 11: 2, 12: 3}.get(st, 4 if st <= 15 else 2)   # 16–17: el 2.º arco cubre 3–4 (seno cervical)
        for a in range(narc):
            i = 2 + a
            c = X(i, -rad[i] * 0.55, rad[i] * 0.55)
            kids.append(_E(c, [rad[i] * 0.28, rad[i] * 0.16 * (1 - 0.15 * a), rad[i] * 0.35], math.degrees(math.atan2(T[i, 1], T[i, 0])) + 70, "embryo_skin"))
        A["arches"] = X(2, -rad[2] * 0.6, rad[2] * 0.6)
        # ------------------------------------------------------------ prominencia cardíaca (ventral, bajo los arcos)
        i = 5; hc = X(i, -rad[i] * (0.75 + 0.05 * (st - 10)))
        hs = rad[i] * (0.55 + 0.04 * min(st - 10, 5))
        kids.append(_E(hc, [hs * 1.1, hs, hs * 0.95], 20, "embryo_skin")); A["heart"] = hc
        if st >= 14:   # prominencia hepática, caudal a la cardíaca
            i = 9; kids.append(_E(X(i, -rad[i] * 0.7), [rad[i] * 0.6, rad[i] * 0.55, rad[i] * 0.6], 0, "embryo_skin"))
        # ------------------------------------------------------------ ojo: vesícula óptica → cristalino → pigmento
        if st >= 11:
            ec = X(1, -hr * 0.25, hr * 0.62) + np.r_[T[1] * -hr * 0.45, 0]
            er = hr * (0.16 + 0.015 * (st - 11))
            kids.append(_E(ec, [er, er, er * 0.55], 0, "embryo_skin"))
            if st >= 14:          # fosita / vesícula del cristalino (depresión), pigmento desde el 16
                cav.append(_E(ec + np.r_[0, 0, er * 0.62], [er * 0.38, er * 0.38, er * 0.14]))
            if st >= 16:
                inner.append(_E(ec + np.r_[0, 0, er * 0.15], [er * 0.75, er * 0.75, er * 0.35], 0, "neural"))
            A["eye"] = ec
        # ------------------------------------------------------------ oído: placoda/fosita (10–12) → vesícula cerrada
        oc = X(2, rad[2] * 0.25, rad[2] * 0.85)
        if 10 <= st <= 12:
            cav.append(_E(oc + np.r_[0, 0, rad[2] * 0.15], [rad[2] * 0.18] * 3))
        A["otic"] = oc
        if st >= 16:  # montículos auriculares alrededor del 1.er surco faríngeo
            for k in range(6):
                a = k / 6 * 2 * math.pi
                fine.append(_E(X(3, -rad[3] * 0.3, rad[3] * 0.92) + np.r_[math.cos(a) * rad[3] * 0.2, math.sin(a) * rad[3] * 0.2, 0],
                               [rad[3] * 0.07] * 3, 0, "embryo_skin"))
        if st >= 15:  # fositas nasales
            cav.append(_E(X(0, -hr * 0.6, hr * 0.35) + np.r_[T[0] * -hr * 0.9, 0], [hr * 0.08, hr * 0.12, hr * 0.08]))
        # ------------------------------------------------------------ miembros: esbozo → placa → rayos digitales
        for (uu, s0, nombre, plate_at) in ((0.36, 12, "upper_limb", 15), (0.70, 13, "lower_limb", 16)):
            if st < s0:
                continue
            i = int(round(uu * (n - 1))); g = (st - s0 + 1)
            ln = rad[i] * (0.35 + 0.22 * g); base = X(i, -rad[i] * 0.2, rad[i] * 0.75)
            d = np.r_[-N[i] * 0.55 + T[i] * 0.45, 0.55]; d /= np.linalg.norm(d)
            tip = base + d * ln
            kids.append({"prim": "chain", "pts": [base.tolist(), tip.tolist()], "radii": [rad[i] * 0.42, rad[i] * 0.28], "k": 1.0 * s, "mat": "embryo_skin"})
            if st >= plate_at:     # placa aplanada (mano / pie)
                pc = tip + d * rad[i] * 0.25
                kids.append(_E(pc, [rad[i] * 0.42, rad[i] * 0.22, rad[i] * 0.38], math.degrees(math.atan2(d[1], d[0])), "embryo_skin"))
                if nombre == "upper_limb" and st >= 17:   # rayos digitales: crestas radiales en la placa de la mano
                    for f in range(4):
                        a = (f - 1.5) * 0.32
                        rd = np.r_[d[0] * math.cos(a) - d[1] * math.sin(a), d[0] * math.sin(a) + d[1] * math.cos(a), d[2]]
                        fine.append({"prim": "chain", "pts": [(pc).tolist(), (pc + rd * rad[i] * 0.42).tolist()],
                                     "radii": [rad[i] * 0.1, rad[i] * 0.09], "k": 0.25 * s, "mat": "embryo_skin"})
            A[nombre] = tip
        A["neuropore_rostral"] = X(1, rad[1] * 0.95); A["neuropore_caudal"] = X(n - 3, rad[n - 3] * 0.95)
    # ---------------------------------------------------------------- saco vitelino + pedículo (ventral, medio)
    if p.get("yolk", True):
        i = n // 2 if not disc else n // 2
        k_y = {9: 0.9, 10: 0.75, 11: 0.62, 12: 0.52, 13: 0.45, 14: 0.4, 15: 0.36, 16: 0.33, 17: 0.3}[st]
        yc = X(i, -(L * 0.12 + L * k_y * 0.35) if not disc else -L * 0.28)
        yr = L * k_y * (0.3 if st < 14 else 0.22) if not disc else L * 0.3
        kids_y = [_E(yc, [yr, yr, yr], 0, "gut")]
        if not disc:
            kids_y.append({"prim": "chain", "pts": [X(i, -rad[i] * 0.6).tolist(), yc.tolist()], "radii": [rad[i] * 0.35, yr * 0.18], "k": 0.8 * s, "mat": "gut"})
        A["yolk_sac"] = yc
        if p.get("alantoides") and not disc:
            ib = int(round(0.78 * (n - 1)))                       # base: pared caudal del saco / intestino posterior
            a0 = yc + (X(ib, -rad[ib] * 0.6) - yc) * 0.55; a1 = a0 + (X(n - 1, -rad[n - 1] * 1.6) - a0) * 0.9
            kids_y.append({"prim": "chain", "pts": [a0.tolist(), (0.5 * (a0 + a1) + np.r_[0, 0, 0.0]).tolist(), a1.tolist()],
                           "radii": [yr * 0.07, yr * 0.055, yr * 0.04], "k": 0.4 * s, "mat": "gut"})
            A["alantoides"] = 0.5 * (a0 + a1); A["base_alantoides"] = a0
        if p.get("cgp") == "saco" and not disc:
            c0 = A.get("base_alantoides", yc + np.r_[0, 0, yr])
            rng = np.random.default_rng(6)
            for k in range(14):                                     # racimo de CGP en la pared, junto a la base
                d = rng.normal(size=3); d /= np.linalg.norm(d)
                q = yc + (c0 + d * yr * 0.25 - yc) / np.linalg.norm(c0 + d * yr * 0.25 - yc) * yr * 1.0
                kids_y.append(_E(q, [yr * 0.045] * 3, 0, "pgc_peach"))
            A["cgp"] = c0
    else:
        kids_y = []
    if p.get("intestino") and not disc:                            # intestino primitivo (dentro del cuerpo)
        lo_i = int(round(0.12 * (n - 1))); hi_i = int(round(0.92 * (n - 1)))
        if st <= 10:   # bolsas: intestino anterior y posterior, el medio abierto al saco vitelino
            segs = [range(lo_i, int(0.34 * (n - 1))), range(int(0.66 * (n - 1)), hi_i)]
        else:
            segs = [range(lo_i, hi_i)]
        for sg in segs:
            idx = list(sg)
            pts = [X(i, -rad[i] * 0.42).tolist() for i in idx[::max(1, len(idx) // 6)]]
            if len(pts) >= 2:
                inner.append({"prim": "chain", "pts": pts, "radii": [rad[idx[0]] * 0.2] * len(pts), "k": 0.5 * s, "mat": "gut"})
        ih = int(round(0.8 * (n - 1))); A["intestino_posterior"] = X(ih, -rad[ih] * 0.42); A["intestino"] = X(n // 2, -rad[n // 2] * 0.42)
        if p.get("cgp") == "intestino":
            rng = np.random.default_rng(7)
            for k in range(8):
                i = int(round((0.72 + 0.16 * rng.random()) * (n - 1)))
                inner.append(_E(X(i, -rad[i] * (0.42 + 0.17 * rng.choice([-1, 1]))), [rad[i] * 0.1] * 3, 0, "pgc_peach"))
            A["cgp"] = A["intestino_posterior"]
    body = {"op": "smooth", "k": 1.6 * s, "children": kids, "mat": "embryo_skin"}
    if fine:   # relieves finos (somitas, montículos, rayos) con fusión corta: no se los «traga» la fusión del cuerpo
        body = {"op": "smooth", "k": 0.45 * s, "children": [body] + fine, "mat": "embryo_skin"}
    if cav:
        body = {"op": "subtract", "children": [body, {"op": "union", "children": cav}]}
    node = {"op": "union", "children": [body] + inner + kids_y}
    return node, A
