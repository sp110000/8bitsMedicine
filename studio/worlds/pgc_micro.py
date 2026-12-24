"""Mundo «pgc_microenvironment» (EP06, prueba C): una célula germinal primordial (CGP) en el mesénquima subepitelial
de la cresta gonadal, bajo el epitelio celómico y su membrana basal, con células mesenquimatosas y fibras de matriz.

Marco y unidades: µm (METERS_PER_UNIT = 1e-6); y = hacia el celoma (+, epitelio arriba), x = dirección de avance de
la CGP, z = hacia la cámara (cara de corte del bloque en z = z_cut).

Qué es esquemático (declarado en CLASSIFICATION y en pantalla):
  · grosor de la membrana basal exagerado (≈ 0,5 µm frente a ≈ 0,1 µm) para que se vea;
  · la CGP se muestra con un cuarto recortado para ver núcleo y nucléolos;
  · morfología y movimiento de la CGP ilustrativos: la protrusión anterior y la locomoción se basan en modelos de
    ratón; la dinámica de la migración humana no está observada directamente (matriz de evidencia de EP06).
"""
from __future__ import annotations

import math

import numpy as np

CLASSIFICATION = {
    "geometry": "esquemática celular (tamaños del orden real: CGP ≈ 13 µm, núcleo ≈ 8 µm, epitelio ≈ 7 µm de alto)",
    "motion": "ilustrativo; locomoción ameboide con protrusión anterior descrita en ratón (Gomperts 1994; Molyneaux 2001)",
    "exaggerated": ["membrana basal ≈ 12× más gruesa que la real (bm_half 0.6: por debajo, el ε de normales producía anillos)"],
    "cutaway": "un cuarto de la CGP recortado para mostrar el núcleo",
    "human_evidence": "posición en la cresta gonadal a 5–6 semanas documentada (Mamsen 2012); la dinámica no",
    "sources": ["Gomperts M et al. 1994, Development 120:135", "Molyneaux KA et al. 2001, Dev Biol 240:488",
                "Mamsen LS et al. 2012, Int J Dev Biol 56:771"],
}

DEFAULTS = {"seed": 5, "speed": 1.6, "x0": -13.0, "n_mesen": 16, "n_fibers": 26, "z_cut": 10.5, "fase": "mesenquima", "epi_h": 3.85}
# fase "mesenquima": la CGP avanza bajo la membrana basal (cresta gonadal, 5–6 semanas; prueba C de EP06).
# fase "epitelio": la CGP está en la base del epitelio del intestino posterior, aún sin salir (EP06 E8; ≈ 4–4,5 semanas).
# fase "salida": parte de la posición de «epitelio» y atraviesa la membrana basal hacia el mesénquima entre t_salida[0]
#   y t_salida[1] (EP07 E2; mecanismo tipo transición epitelio-mesénquima = hipótesis; trayectoria ilustrativa).
#   El epitelio se dibuja seudoestratificado (núcleos a alturas distintas) y más alto (epi_h); altura ilustrativa.
SLOT_PGC, SEG_FRONT, SEG_BACK = 0, 0, 1
PGC_R, PGC_Y = 6.5, -8.2


def _M(c, ang=0.0):
    ca, sa = math.cos(ang), math.sin(ang)
    M = np.eye(4); M[:3, :3] = [[ca, -sa, 0], [sa, ca, 0], [0, 0, 1]]; M[:3, 3] = c
    return M


class PGCMicroWorld:
    FEATURE = 3.0
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)
        rng = np.random.default_rng(int(self.p["seed"]))
        # células mesenquimatosas: lejos del corredor de la CGP
        self.cells = []
        tries = 0
        while len(self.cells) < int(self.p["n_mesen"]) and tries < 4000:
            tries += 1
            c = rng.uniform([-34, -27, -22], [34, -3.5, 6])
            if abs(c[1] - PGC_Y) < 9.5 and -24 < c[0] < 16 and abs(c[2]) < 10:
                continue
            if any(np.linalg.norm(c - q["c"]) < 9.0 for q in self.cells):
                continue
            ax = rng.normal(size=3); ax[1] *= 0.4; ax /= np.linalg.norm(ax)
            procs = []
            for _ in range(int(rng.integers(2, 4))):
                d = rng.normal(size=3); d /= np.linalg.norm(d)
                L = rng.uniform(6, 11); procs.append((d, L))
            self.cells.append({"c": c, "ax": ax, "procs": procs, "r": rng.uniform(2.2, 2.8)})
        self.fibers = []
        tries = 0
        while len(self.fibers) < int(self.p["n_fibers"]) and tries < 4000:
            tries += 1
            a = rng.uniform([-38, -28, -24], [38, -1.5, 8]); d = rng.normal(size=3); d[1] *= 0.5; d /= np.linalg.norm(d)
            L = rng.uniform(12, 30); ph = rng.uniform(0, 6.28)
            pts = [(a + d * L * u + np.array([0, 0.6 * math.sin(u * 5 + ph), 0.6 * math.cos(u * 4 + ph)])).tolist() for u in np.linspace(0, 1, 5)]
            if self._crosses_corridor(pts) or self._crosses_cells(pts):
                continue                                         # sin fibras que atraviesen la CGP en su recorrido
            self.fibers.append(pts)
        self.epi = [(x + (3.5 if (k % 2) else 0.0), z) for k, z in enumerate(np.arange(-26.0, 12.0, 6.2)) for x in np.arange(-40.0, 42.0, 7.0)]

    def _crosses_cells(self, pts):
        """¿Atraviesa la fibra el cuerpo de alguna célula mesenquimatosa?"""
        P = np.array(pts)
        for a, b in zip(P[:-1], P[1:]):
            for u in np.linspace(0, 1, 10):
                q = a + (b - a) * u
                for c in self.cells:
                    v = q - c["c"]; along = float(np.clip(v @ c["ax"], -3.2, 3.2))
                    if np.linalg.norm(v - c["ax"] * along) < c["r"] + 0.5:
                        return True
        return False

    def _crosses_corridor(self, pts, t_max=16.0):
        """¿Pasa la fibra por el volumen que barre la CGP (cuerpo + protrusión) durante t ∈ [0, t_max]?"""
        x0 = float(self.p["x0"]) - PGC_R * 1.6; x1 = float(self.p["x0"]) + float(self.p["speed"]) * t_max + PGC_R + 6.5
        P = np.array(pts)
        for a, b in zip(P[:-1], P[1:]):
            for u in np.linspace(0, 1, 12):
                q = a + (b - a) * u
                if x0 < q[0] < x1 and math.hypot(q[1] - PGC_Y, q[2]) < PGC_R + 2.2:
                    return True
        return False

    # ------------------------------------------------------------------------------------------------ geometría
    def _pgc(self):
        r = PGC_R
        body = {"op": "smooth", "k": 2.0, "children": [
            {"prim": "ellipsoid", "c": [0, 0, 0], "r": [r * 1.04, r * 0.94, r], "mat": "pgc_peach"},
            {"prim": "sphere", "c": [-r * 0.7, -0.4, 0.3], "r": r * 0.55, "mat": "pgc_peach"}]}        # parte posterior
        cut = {"prim": "box", "c": [-1.0 + r, r, r], "b": [r, r, r], "mat": "pgc_peach"}                  # cuarto recortado
        shape = {"op": "subtract", "children": [body, cut]}
        return {"op": "rigid", "slot": SLOT_PGC, "bound": r * 1.9, "children": [{"op": "nest", "children": [
            shape,
            # membrana plasmática: borde visible en las caras del recorte (en la superficie externa, la célula opaca)
            {"op": "intersect", "children": [
                {"op": "shell", "t": 0.32, "children": [dict(body, mat="pgc_peach_membrane", children=[
                    dict(k, mat="pgc_peach_membrane") for k in body["children"]])]},
                dict(cut, b=[r + 0.6] * 3, mat="pgc_peach_membrane")]},
            {"prim": "sphere", "c": [-0.9, 0.2, 0.0], "r": 4.0, "mat": "pgc_peach_nucleus"},
            {"op": "shell", "t": 0.18, "children": [{"prim": "sphere", "c": [-0.9, 0.2, 0.0], "r": 4.0, "mat": "c1_envoltura"}]},
            {"prim": "sphere", "c": [-1.0, 1.6, 1.7], "r": 0.95, "mat": "nucleolus_peach"},   # sobre la cara x = −1
            {"prim": "sphere", "c": [0.9, 0.0, 1.4], "r": 0.75, "mat": "nucleolus_peach"}]}]}    # sobre la cara y = 0

    def scene(self):
        p = self.p; zc = float(p["z_cut"]); eh = float(p["epi_h"]); top = 0.35 + 2 * eh; en_epi = p["fase"] in ("epitelio", "salida")
        rng = np.random.default_rng(int(p["seed"]) + 7)
        ny = {(x, z): (4.0 if not en_epi else float(rng.uniform(3.0, top - 3.0))) for x, z in self.epi}   # seudoestratificado
        pocket = {"prim": "sphere", "c": self._c0().tolist(), "r": PGC_R * 1.1, "mat": "epithelium"}
        # epitelio celómico: columnas fusionadas (apical ondulado) + núcleos, en teselas con volumen envolvente
        epi = []
        for x0 in np.arange(-44.0, 44.0, 22.0):
            cells = [(x, z) for x, z in self.epi if x0 - 3.5 <= x < x0 + 18.5
                     and not (en_epi and math.hypot(x - self._c0()[0], z - self._c0()[2]) < PGC_R * 1.25)]
            if not cells:
                continue
            tile = {"op": "nest", "children": [
                {"op": "intersect", "children": [
                    {"op": "smooth", "k": 1.0, "children": [{"prim": "capsule", "a": [x, 1.6, z], "b": [x, top - 2.85, z], "r": 3.6,
                                                             "mat": "epithelium"} for x, z in cells]},
                    {"prim": "box", "c": [0, 0.35 + eh, -9], "b": [44, eh, 21], "mat": "epithelium"}]},
                *[{"prim": "ellipsoid", "c": [x, ny[(x, z)], z], "r": [2.0, 2.4, 2.0], "mat": "c1_nucleoplasma"} for x, z in cells]]}
            if en_epi and p.get("pocket", True):                                        # hueco que ocupa la CGP entre las células
                tile = {"op": "subtract", "children": [tile, pocket]}
            epi.append({"op": "bound", "c": [x0 + 7.5, 0.35 + eh, -9], "b": [15.0, eh + 0.75, 22.0], "margin": 2.5, "children": [tile]})
        bt = float(p.get("bm_half", 0.6))
        bm = {"prim": "box", "c": [0, 0.35 - bt, -9], "b": [44, bt, 21], "round": 0.1, "mat": "basement_membrane"}
        mesen = []
        for c in self.cells:
            a = c["c"] - c["ax"] * 3.2; b = c["c"] + c["ax"] * 3.2
            cell = {"op": "smooth", "k": 1.2, "children": [
                {"prim": "capsule", "a": a.tolist(), "b": b.tolist(), "r": c["r"], "mat": "mesen_cell"},
                *[{"prim": "chain", "pts": [c["c"].tolist(), (c["c"] + d * L * 0.5).tolist(), (c["c"] + d * L).tolist()],
                   "radii": [0.9, 0.45, 0.2], "mat": "mesen_cell"} for d, L in c["procs"]]]}
            ext = max([L for _, L in c["procs"]] + [3.2 + c["r"]]) + 1.2
            mesen.append({"op": "bound", "c": c["c"].tolist(), "b": [ext] * 3, "margin": 2.5, "children": [
                {"op": "nest", "children": [cell, {"prim": "ellipsoid", "c": c["c"].tolist(), "r": [2.6, 1.5, 1.5], "mat": "c1_nucleoplasma"}]}]})
        fibers = []
        for f in self.fibers:
            P = np.array(f); lo, hi = P.min(0) - 0.6, P.max(0) + 0.6
            fibers.append({"op": "bound", "c": ((lo + hi) / 2).tolist(), "b": ((hi - lo) / 2).tolist(), "margin": 2.5,
                           "children": [{"prim": "chain", "pts": f, "radii": [0.16] * 5, "mat": "ecm"}]})
        pgc = {"op": "smooth", "k": 1.6, "children": [
            self._pgc(),
            {"prim": "seg", "slot": SEG_FRONT, "mat": "pgc_peach"},
            {"prim": "seg", "slot": SEG_BACK, "mat": "pgc_peach"}]}
        tissue = {"op": "union", "children": [*epi, bm, *mesen, *fibers]}
        ct = max(20.0, top + 2.0); clip = {"prim": "box", "c": [0, (ct - 40) / 2, zc - 40], "b": [60, (ct + 40) / 2, 40], "mat": "ecm"}                    # cara de corte z = z_cut
        return {"op": "union", "children": [{"op": "intersect", "children": [tissue, clip]}, pgc]}

    # ------------------------------------------------------------------------------------------------ dinámica
    def _c0(self):
        """Centro de la CGP en fase «epitelio»: apoyada en la membrana basal, entre las células epiteliales."""
        return np.array([float(self.p["x0"]), 0.35 + PGC_R * 0.98, float(self.p["z_cut"]) - float(self.p.get("pgc_dz", 3.0))])   # asoma en la cara de corte

    def state(self, t):
        p = self.p
        if p["fase"] == "salida":                                    # descenso a través de la membrana basal
            a, b_ = p.get("t_salida", [1.0, 7.0]); u = min(1.0, max(0.0, (t - a) / (b_ - a))); u = u * u * (3 - 2 * u)
            c = self._c0() + np.array([0.0, (PGC_Y - 1.5 - self._c0()[1]) * u, 0.0]); ph = t * 2 * math.pi / 3.2
            L = 2.0 + 3.0 * math.sin(math.pi * u)                       # protrusión basal que abre camino (ilustrativa)
            return {"t": t, "events": [], "c": c, "ang": 0.0,
                    "front": (c + [0.3, -PGC_R * 0.7, 0.0], 2.4, c + [0.6, -PGC_R - L, 0.3 * math.sin(ph)], 1.0 + 0.3 * math.sin(ph)),
                    "back": (c + [0.0, PGC_R * 0.6, 0.0], 2.0, c + [0.0, PGC_R * 0.9, 0.2], 1.2)}
        if p["fase"] == "epitelio":                                  # inmóvil; leves cambios de forma (sin protrusión dirigida)
            c = self._c0(); ph = t * 2 * math.pi / 4.0
            return {"t": t, "events": [], "c": c, "ang": 0.0,
                    "front": (c + [PGC_R * 0.6, -0.4, 0.0], 2.4, c + [PGC_R * 0.95, -0.8 + 0.2 * math.sin(ph), 0.3], 1.4),
                    "back": (c + [-PGC_R * 0.6, -0.3, 0.0], 2.0, c + [-PGC_R * 0.9, -0.6, 0.2], 1.2)}
        x = float(p["x0"]) + float(p["speed"]) * t
        c = np.array([x, PGC_Y + 0.35 * math.sin(t * 1.1), 0.0])
        ph = t * 2 * math.pi / 3.2                                   # ciclo de protrusión ≈ 3 s (ilustrativo)
        L = 3.2 + 2.0 * (0.5 + 0.5 * math.sin(ph))
        fa = c + [PGC_R * 0.75, 0.5, 0.0]
        fb = c + [PGC_R + L, 0.9 + 0.6 * math.sin(ph * 0.5), 0.6 * math.cos(ph * 0.7)]
        ba = c + [-PGC_R * 1.0, -0.6, 0.0]; bb = c + [-PGC_R * 1.35, -1.1, 0.2]                         # cola (urópodo) corta
        return {"t": t, "events": [], "c": c, "ang": 0.04 * math.sin(t * 0.8),
                "front": (fa, 2.6, fb, 0.9 + 0.3 * math.sin(ph)), "back": (ba, 2.0, bb, 1.1)}

    def apply(self, R, st):
        R.set_rigid(SLOT_PGC, _M(st["c"], st["ang"]))
        a, ra, b, rb = st["front"]; R.set_seg(SEG_FRONT, a, ra, b, rb)
        a, ra, b, rb = st["back"]; R.set_seg(SEG_BACK, a, ra, b, rb)

    def anchors(self, st):
        c = st["c"]
        cell = min(self.cells, key=lambda q: abs(q["c"][2] - 2) + abs(q["c"][1] + 16))
        fib = self.fibers[0]
        return {k: np.asarray(v, float) for k, v in {
            "cgp": c + [0.5, -PGC_R * 0.6, PGC_R * 0.6], "nucleo": c + [1.6, 2.2, 3.0], "nucleolo": c + [-1.0, 1.6, 2.6],
            "membrana_plasmatica": c + [-PGC_R * 0.5, -PGC_R * 0.75, PGC_R * 0.3], "protrusion": st["front"][2],
            "membrana_basal": [c[0] + 12, 0.1, 6.0], "epitelio_celomico": [c[0] - 6, 6.0, 4.0], "epitelio": [c[0] - 12, 0.35 + float(self.p["epi_h"]) * 1.6, 4.0],
            "celula_mesenquimatosa": cell["c"], "matriz_extracelular": fib[2], "centro": c}.items()}
