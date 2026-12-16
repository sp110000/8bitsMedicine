"""Mundo «hindgut_tissue» (directiva 9 · EP06–EP07): microambiente TRIDIMENSIONAL del intestino posterior embrionario
humano (≈ 4–5 semanas) por el que migra una célula germinal primordial (CGP). La cámara se mueve DENTRO del tejido.

Compartimentos (de la luz hacia el mesénquima), cada uno con geometría propia — ninguno es fondo ni textura:
  · epitelio endodérmico del intestino posterior: columnas poligonales (Voronoi 2D) seudoestratificadas, unidas por un
    complejo de unión apical (cinturón; color convencional); polaridad ápico-basal; caras laterales en contacto;
  · membrana basal (lámina basal: colágeno IV + laminina): lámina continua y ondulada bajo el epitelio;
  · mesénquima esplácnico: células estrelladas (Voronoi 3D: no se interpenetran; contactos por prolongaciones),
    separadas por un espacio intersticial hidratado (rico en ácido hialurónico/proteoglicanos: medio participativo
    tenue, no vacío) con fibrillas de matriz (fibronectina/colágeno) de orientación preferente;
  · CGP: célula deformable (soma + protrusión anterior + urópodo) que avanza por los espacios del mesénquima, aparta a
    las células vecinas (el Voronoi se recalcula con sus centros desplazados → se deforman) y desvía las fibrillas.

Marco y unidades: µm (METERS_PER_UNIT = 1e-6); y = hacia la luz intestinal (+), membrana basal en y ≈ 0.

Escalas reales vs. mostradas (declaradas en CLASSIFICATION y en pantalla):
  · membrana basal ≈ 0,1 µm real → 0,5 µm (5×); fibrillas de fibronectina ≈ 10–100 nm → 0,2–0,35 µm de diámetro;
  · tiempo acelerado: CGP de ratón ≈ 30–60 µm/h in vivo/ex vivo; aquí ≈ 1,6 µm/s (≈ 100–200×);
  · hendidura intercelular epitelial ≈ 20 nm → 0,24 µm; densidad de fibrillas ilustrativa.
"""
from __future__ import annotations

import math

import numpy as np

CLASSIFICATION = {
    "geometry": "esquemática tisular con tamaños del orden real (CGP ≈ 13 µm; células mesenquimatosas ≈ 8–10 µm; epitelio ≈ 18 µm)",
    "motion": "ilustrativo: locomoción con protrusión anterior y urópodo descrita en ratón (Molyneaux 2001; Gomperts 1994); "
              "en humanos la dinámica no está observada directamente (hipótesis por homología)",
    "exaggerated": ["membrana basal ≈ 5× más gruesa", "fibrillas de matriz ≈ 3–10× más gruesas", "hendiduras intercelulares ≈ 10×",
                    "tiempo acelerado ≈ 100–200×"],
    "conventions": ["CGP en color melocotón (convención BySP)", "complejo de unión apical en violeta (convención)"],
    "omitted": ["glicocáliz y moléculas individuales (escala nm)", "vasos del plexo vitelino", "hemidesmosomas (propios de "
                "epitelios estratificados; el endodermo intestinal se une a la laminina por integrinas sin hemidesmosomas tipo I)"],
    "human_evidence": "CGP en el epitelio y el mesénquima del intestino posterior y el mesenterio dorsal a 4–5 semanas (Mamsen 2012)",
    "sources": ["Mamsen LS et al. 2012, Int J Dev Biol 56:771", "Molyneaux KA et al. 2001, Dev Biol 240:488",
                "Gomperts M et al. 1994, Development 120:135", "Yurchenco PD 2011, Cold Spring Harb Perspect Biol 3:a004911",
                "Toole BP 2001, Semin Cell Dev Biol 12:79 (ácido hialurónico en el mesénquima embrionario)",
                "ffrench-Constant C et al. 1991, Development 113:1365 (fibronectina en la ruta de las CGP, ratón)"],
}

DEFAULTS = {"seed": 3, "speed": 1.6, "p0": [-14.0, -13.0, 0.0], "dir": [1.0, -0.32, 0.18], "t_max": 10.0,
            "mesen_density": 0.7, "spacing": 12.0, "fiber_density": 0.7, "fiber_dir": [1.0, -0.25, 0.35],
            "clear_path": [], "clear_r": 6.0, "epi_h": 18.0, "fase": "mesenquima"}
# fase «mesenquima»: la CGP avanza por el mesénquima bajo la membrana basal (EP07, migración).
# fase «salida»: la CGP parte de la base del epitelio y atraviesa la membrana basal hacia el mesénquima (EP06 E8 / EP07 E2).
#   Las columnas epiteliales se apartan y la lámina basal se abre alrededor de la célula. Cómo cruza la CGP la membrana
#   basal (degradación, deformación o paso por discontinuidades) no está establecido: HIPÓTESIS, rotular en pantalla.
SALIDA = {"p0": [-6.0, 6.4, 0.0], "dir": [0.25, -1.0, 0.12], "speed": 2.0}
SLOT_NUC = 0
SEG_REAR, SEG_FRONT, SEG_RUFFLE, ENV_BODY, ENV_FRONT = 0, 1, 2, 3, 4
PGC_R = 6.2
Y0, AMP, HALF = 0.0, 1.2, 0.25


def _M(c):
    M = np.eye(4); M[:3, 3] = c
    return M


class TissueMicroWorld:
    FEATURE = 3.0
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        base = dict(DEFAULTS, **(SALIDA if p.get("fase") == "salida" else {}))
        self.p = dict(base, **p)
        d = np.asarray(self.p["dir"], float); self.D = d / np.linalg.norm(d)
        self.P0 = np.asarray(self.p["p0"], float)
        a = np.array([0.0, 1.0, 0.0]); self.S = np.cross(self.D, a); self.S /= np.linalg.norm(self.S)   # lateral
        self.N = np.cross(self.S, self.D)

    def _c(self, t):
        return self.P0 + self.D * float(self.p["speed"]) * t

    def scene(self):
        p = self.p
        L = float(p["speed"]) * float(p["t_max"])
        tunnels = [[*(self.P0 - self.D * 9).tolist(), *(self.P0 + self.D * (L + 9)).tolist(), PGC_R * 0.55]]   # camino de la CGP
        cp = [np.asarray(x, float) for x in p.get("clear_path") or []]
        for a, b in zip(cp[:-1], cp[1:]):
            tunnels.append([*a.tolist(), *b.tolist(), float(p["clear_r"])])
        lay = {"y0": Y0, "amp": AMP, "half": HALF}
        epi = dict(lay, prim="epi_field", height=float(p["epi_h"]), spacing=5.4, gap=0.12, seed=float(p["seed"]) + 1,
                   box=[0, -10, 110, 90], mat="epithelium", nuc_mat="c1_nucleoplasma", junction_mat="mol_membrane_protein")
        bm = dict(lay, prim="bm_sheet", mat="basement_membrane")
        if p["fase"] == "salida":                       # el epitelio y la lámina basal se apartan alrededor de la CGP
            epi.update(push=[ENV_BODY, ENV_FRONT], push_r=1.5, env_gap=0.3)
            bm.update(push=[ENV_BODY, ENV_FRONT], env_gap=0.35)
        mes = dict(lay, prim="mesen_field", spacing=float(p["spacing"]), seed=float(p["seed"]), density=float(p["mesen_density"]),
                   r=[2.4, 3.1], gap=0.25, proc_len=0.95, ceiling_gap=1.4, box=[0, -45, -10, 110, 44, 90], tunnels=tunnels[:12],
                   push=[ENV_BODY, ENV_FRONT], push_r=3.0, env_gap=0.35, mat="mesen_cell", nuc_mat="c1_nucleoplasma",
                   fiber={"dir": list(p["fiber_dir"]), "cell_len": 14.0, "cell": 6.0, "r": [0.05, 0.1], "density": float(p["fiber_density"]),
                          "seed": float(p["seed"]) + 9, "warp": 3.0, "mat": "ecm",
                          "box": [0, -22, 0, 55, 22, 40]})
        r = PGC_R
        pgc = {"op": "smooth", "k": 2.6, "children": [
            {"prim": "seg", "slot": SEG_REAR, "mat": "pgc_peach"},
            {"prim": "seg", "slot": SEG_FRONT, "mat": "pgc_peach"},
            {"prim": "seg", "slot": SEG_RUFFLE, "mat": "pgc_peach"}]}
        nuc = {"op": "rigid", "slot": SLOT_NUC, "bound": r, "children": [{"op": "union", "children": [
            {"prim": "sphere", "c": [0, 0, 0], "r": 3.9, "mat": "pgc_peach_nucleus"},
            {"prim": "sphere", "c": [1.2, 1.0, 0.8], "r": 0.9, "mat": "nucleolus_peach"},
            {"prim": "sphere", "c": [-0.9, -0.6, 1.1], "r": 0.7, "mat": "nucleolus_peach"}]}]}
        return {"op": "union", "children": [epi, bm, mes, pgc, nuc]}

    def state(self, t):
        c = self._c(t); D, S, N = self.D, self.S, self.N
        ph = t * 2 * math.pi / 3.0                     # ciclo protrusión–tracción ≈ 3 s (ilustrativo, acelerado)
        ext = 0.5 + 0.5 * math.sin(ph)                 # 0 = retraída · 1 = extendida
        sq = 0.35 * math.sin(ph + 1.2)                 # alargamiento ↔ estrechamiento del soma (volumen ≈ constante)
        rear_a = c - D * (4.2 + 0.6 * (1 - ext)) + N * 0.4
        body_r = PGC_R * (1.0 - 0.06 * sq)
        front_b = c + D * (PGC_R + 2.0 + 4.0 * ext) + S * (1.2 * math.sin(ph * 0.5)) + N * (0.6 * math.cos(ph * 0.7))
        ruffle_a = c + D * 2.5 + S * 2.5; ruffle_b = ruffle_a + D * (2.0 + 1.5 * ext) + S * 2.0 - N * 0.8
        return {"t": t, "events": [], "c": c, "ext": ext,
                "rear": (rear_a, 3.6, c + D * 0.5, body_r),
                "front": (c + D * 2.0, PGC_R * 0.72, front_b, 1.2 + 0.4 * ext),
                "ruffle": (ruffle_a, 1.6, ruffle_b, 0.7 + 0.3 * ext),
                "nuc": c - D * 0.9 + N * 0.3}

    def apply(self, R, st):
        R.set_rigid(SLOT_NUC, _M(st["nuc"]))
        for slot, key in ((SEG_REAR, "rear"), (SEG_FRONT, "front"), (SEG_RUFFLE, "ruffle")):
            a, ra, b, rb = st[key]; R.set_seg(slot, a, ra, b, rb)
        a, ra, b, rb = st["rear"]; R.set_seg(ENV_BODY, a, ra + 1.4, b, rb + 1.2)        # envolvente (no se dibuja)
        a, ra, b, rb = st["front"]; R.set_seg(ENV_FRONT, a, ra + 1.2, b, rb + 1.2)

    def anchors(self, st):
        c = st["c"]
        return {k: np.asarray(v, float) for k, v in {
            "cgp": c, "nucleo": st["nuc"] + self.S * 2.0, "protrusion": st["front"][2],
            "membrana_basal": [c[0] + 6, Y0, c[2] - 4], "epitelio": [c[0] - 10, Y0 + 9.0, c[2] - 6],
            "mesenquima": c + np.array([-14.0, -8.0, -10.0]), "matriz_extracelular": c + self.S * 9.0 - self.N * 4.0,
            "centro": c}.items()}
