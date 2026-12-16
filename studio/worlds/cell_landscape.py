"""Mundo «cell_landscape»: paisaje molecular mesoescalar de una región de célula eucariota (estilo de ilustración
molecular: citoplasma abarrotado, membranas como bicapas, orgánulos en sección).

Unidades: nm (METERS_PER_UNIT = 1e-9). Marco: x horizontal, y hacia la membrana plasmática (arriba), z hacia la
cámara. El bloque visible es una LÁMINA de ≈ 160 nm de grosor (z ∈ [−160, 0]); las membranas y los orgánulos se
cortan en z = 0 (se ven en sección) y las moléculas, que se deciden por su centro, aparecen enteras.

Qué es dato y qué es convención (CLASSIFICATION, y en pantalla «colores convencionales»):
  · dimensiones del orden real: bicapa ≈ 4–5 nm; ribosoma ≈ 25 nm; microtúbulo 25 nm (red 13 PF desde PDB 4HNA);
    actina ≈ 7 nm (subida 2,75 nm, giro −166,6°); jaula de clatrina de 60 vértices (arista ≈ 18 nm); espacio
    perinuclear ≈ 35 nm; poro nuclear ≈ 100–120 nm; ocupación macromolecular del citosol del orden del 20 %;
  · formas de las proteínas solubles: arquetipos genéricos (globular, complejo, ribosoma), NO estructuras
    concretas; colores convencionales de ilustración (las moléculas no tienen color a esta escala);
  · disposición de los orgánulos: composición ilustrativa, no una región celular reconstruida (p. ej. por
    crio-tomografía).
"""
from __future__ import annotations

import itertools
import math

import numpy as np

CLASSIFICATION = {
    "style": "ilustración molecular mesoescalar con colores convencionales",
    "scales": "del orden real (ver docstring del módulo)",
    "molecules": "arquetipos genéricos (no estructuras concretas), salvo la tubulina (PDB 4HNA)",
    "layout": "composición ilustrativa; no es una región reconstruida de datos de crio-ET",
    "sources": ["Goodsell DS. The Machinery of Life, 2.ª ed. (2009): convención de paisaje molecular",
                "Milo R, Phillips R. Cell Biology by the Numbers (2015): tamaños y concentraciones",
                "Fotin A et al. 2004, Nature 432:573 (jaula de clatrina)", "Holmes KC et al. 1990, Nature 347:44 (actina)"],
}

DEFAULTS = {"seed": 3, "slab": 150.0, "density": 1.0}
PAL_CYTO = ["mol_teal", "mol_green", "mol_orange", "mol_gold", "mol_blue", "mol_pink"]
PHI = (1 + 5 ** 0.5) / 2


def truncated_icosahedron(radius):
    """60 vértices y 90 aristas (jaula de clatrina «balón»), escalados al radio pedido."""
    base = [(0, 1, 3 * PHI), (1, 2 + PHI, 2 * PHI), (PHI, 2, 2 * PHI + 1)]
    V = set()
    for b in base:
        for k in range(3):                                   # permutaciones cíclicas (pares)
            c = b[k:] + b[:k]
            for sg in itertools.product((1, -1), repeat=3):
                V.add(tuple(round(x * s, 9) for x, s in zip(c, sg)))
    V = np.array(sorted(V)); V *= radius / np.linalg.norm(V[0])
    edge = min(np.linalg.norm(V[0] - V[j]) for j in range(1, len(V)))
    E = [(i, j) for i in range(len(V)) for j in range(i + 1, len(V)) if abs(np.linalg.norm(V[i] - V[j]) - edge) < 1e-6 * radius]
    return V, E


def _shell(node, t=2.3):
    return {"op": "shell", "t": t, "children": [node]}


class CellLandscapeWorld:
    FEATURE = 14.0      # escala de AO/sombras ≈ tamaño de una proteína grande
    METERS_PER_UNIT = 1e-9

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)
        S = float(self.p["slab"])
        self.slab = {"shape": "box", "c": [0, 0, -S / 2 - 4], "b": [2000, 2000, S / 2], "keep": "inside"}
        self.cell_sphere = {"c": [0, -4200, 0], "R": 5000.0}            # membrana plasmática: y ≈ 800 en x = 0
        self.mito = {"c": [-390, 140, -70], "r": [230, 420, 165]}
        self.nuc = {"c": [100, -3300, 0], "R": 2600.0}                   # envoltura nuclear: y ≈ −700 en x = 100
        self.er = [{"c": [300 + 95 * k, 40 - 30 * k, -80], "b": [16, 300 - 25 * k, 190]} for k in range(3)]
        # dos microtúbulos a la misma profundidad: el horizontal termina (extremo +) antes de cruzar el vertical
        self.mt = [{"axis": "y", "c": [-60, 40, -30], "x0": -700, "x1": 700}, {"axis": "x", "c": [0, -440, -30], "x0": -10, "x1": 720}]
        self.ves = [{"c": [150, 470, -22], "r": 36}, {"c": [-150, -170, -18], "r": 30}]      # cortadas por la cara z = 0
        self.ccv = {"c": [330, 640, -55], "R": 46.0, "rv": 27.0}
        rng = np.random.default_rng(int(self.p["seed"]))
        self.actin = []
        for _ in range(11):
            y = rng.uniform(688, 748); z = rng.uniform(-70, -12); x0 = rng.uniform(-700, -200); L = rng.uniform(500, 1100)
            a = np.array([x0, y, z]); d = np.array([1.0, rng.uniform(-0.08, 0.08), rng.uniform(-0.15, 0.15)]); d /= np.linalg.norm(d)
            self.actin.append((a, a + d * L))
        n_free, tries = 0, 0
        while n_free < 9 and tries < 400:                    # filamentos sueltos en el citosol (sin atravesar orgánulos)
            tries += 1
            a = np.array([rng.uniform(-150, 250), rng.uniform(-350, 600), rng.uniform(-60, -14)])
            d = rng.normal(size=3); d[2] *= 0.2; d /= np.linalg.norm(d); L = rng.uniform(150, 420)
            if self._free_segment(a, a + d * L):
                self.actin.append((a, a + d * L)); n_free += 1

    def _free_segment(self, a, b, margin=14.0):
        """True si el segmento a–b queda en el citosol: fuera de mitocondria, núcleo, RE, vesículas y la jaula."""
        cs, m, n = self.cell_sphere, self.mito, self.nuc
        for t in np.linspace(0.0, 1.0, 48):
            q = a + (b - a) * t
            if np.linalg.norm(q - cs["c"]) > cs["R"] - 60:                       # fuera de la célula / corteza
                return False
            if np.sum(((q - m["c"]) / (np.asarray(m["r"]) + margin)) ** 2) < 1.0:
                return False
            if np.linalg.norm(q - n["c"]) < n["R"] + margin:
                return False
            for e in self.er:
                if np.all(np.abs(q - e["c"]) < np.asarray(e["b"]) + margin + 22):
                    return False
            for v in self.ves + [{"c": self.ccv["c"], "r": self.ccv["R"]}]:
                if np.linalg.norm(q - v["c"]) < v["r"] + margin:
                    return False
            for tb in self.mt:                                                  # no atravesar el microtúbulo
                k = 0 if tb["axis"] == "x" else 1
                off = np.delete(q - tb["c"], k)
                if np.linalg.norm(off) < 12.5 + margin:
                    return False
        return True

    # ------------------------------------------------------------------------------------------------ máscaras
    def _cyto_masks(self, cortex=True):
        """Máscaras del citosol. cortex=False deja entrar proteínas pequeñas entre los filamentos de la corteza."""
        cs, m, n = self.cell_sphere, self.mito, self.nuc
        ms = [self.slab,
              {"shape": "ellipsoid", "c": cs["c"], "r": [cs["R"]] * 3, "keep": "inside", "margin": 10},
              {"shape": "ellipsoid", "c": m["c"], "r": [x + 12 for x in m["r"]], "keep": "outside"},
              {"shape": "ellipsoid", "c": n["c"], "r": [n["R"] + 14] * 3, "keep": "outside"},
              {"shape": "ellipsoid", "c": self.ccv["c"], "r": [self.ccv["R"] + 10] * 3, "keep": "outside"},
              ]
        if cortex:
            ms.append({"shape": "box", "c": [0, 718, -85], "b": [800, 40, 80], "keep": "outside"})    # corteza de actina
        ms += [{"shape": "box", "c": e["c"], "b": e["b"], "keep": "outside", "margin": 20} for e in self.er]   # deja citosol entre cisternas
        ms += [{"shape": "ellipsoid", "c": v["c"], "r": [v["r"] + 8] * 3, "keep": "outside"} for v in self.ves]
        for t in self.mt:
            h, mid = abs(t["x1"] - t["x0"]) / 2, (t["x0"] + t["x1"]) / 2
            if t["axis"] == "x":
                b, c = [h, 16, 16], [t["c"][0] + mid, t["c"][1], t["c"][2]]
            else:                                          # eje y (rot −90°): tramos simétricos respecto de c
                assert abs(mid) < 1e-9, "microtúbulo vertical: x0 = −x1"
                b, c = [16, h, 16], list(t["c"])
            ms.append({"shape": "box", "c": c, "b": b, "keep": "outside", "margin": 2})
        return ms

    # ------------------------------------------------------------------------------------------------ geometría
    def scene(self):
        p = self.p; dens = float(p["density"]); seed = float(p["seed"])
        cs, m, n = self.cell_sphere, self.mito, self.nuc
        S = float(p["slab"])
        front = {"prim": "box", "c": [0, 0, -(S + 40) / 2], "b": [3000, 3000, (S + 40) / 2], "mat": "mol_lipid"}  # lámina z ∈ [−S−40, 0]
        cut = lambda node: {"op": "intersect", "children": [node, front]}
        bump = lambda node, a=0.55: {"op": "displace", "amp": a, "freq": 0.9, "children": [node]}
        # membranas (bicapas ≈ 4,6 nm), cortadas en z = 0
        pm = cut(bump(_shell({"prim": "sphere", "c": cs["c"], "r": cs["R"], "mat": "mol_lipid"})))
        mito_outer = {"prim": "ellipsoid", "c": m["c"], "r": m["r"], "mat": "mol_lipid"}
        inner_r = [x - 16 for x in m["r"]]
        inner = {"prim": "ellipsoid", "c": m["c"], "r": inner_r, "mat": "mol_lipid"}
        cristae = []
        for k in range(7):
            y = m["c"][1] - 330 + k * 105; side = -1 if k % 2 else 1
            cristae.append({"prim": "ellipsoid", "c": [m["c"][0] + side * 70, y, m["c"][2]], "r": [165, 9, 140], "mat": "mol_lipid"})
        crist = {"op": "intersect", "children": [_shell({"op": "union", "children": cristae}), inner]}
        mito = cut({"op": "union", "children": [bump(_shell(mito_outer)), bump(_shell(inner)), bump(crist)]})
        ne = {"op": "union", "children": [_shell({"prim": "sphere", "c": n["c"], "r": n["R"], "mat": "mol_lipid"}),
                                         _shell({"prim": "sphere", "c": n["c"], "r": n["R"] - 35, "mat": "mol_lipid"})]}
        pores, npc = [], []
        for px in (-130, 330):
            py = n["c"][1] + math.sqrt(n["R"] ** 2 - (px - n["c"][0]) ** 2) - 17
            pores.append({"prim": "capsule", "a": [px, py - 80, -75], "b": [px, py + 80, -75], "r": 42})
            npc.append({"prim": "torus", "c": [px, py, -75], "R": 52, "r": 17, "mat": "mol_membrane_protein"})
        nuclear = cut({"op": "union", "children": [{"op": "subtract", "children": [bump(ne), {"op": "union", "children": pores}]}, *npc]})
        er = cut({"op": "union", "children": [bump(_shell({"prim": "box", "c": e["c"], "b": e["b"], "round": 14, "mat": "mol_lipid"}))
                                             for e in self.er]})
        ves = cut({"op": "union", "children": [bump(_shell({"prim": "sphere", "c": v["c"], "r": v["r"], "mat": "mol_lipid"})) for v in self.ves]
                   + [bump(_shell({"prim": "sphere", "c": self.ccv["c"], "r": self.ccv["rv"], "mat": "mol_lipid"}))]})
        V, E = truncated_icosahedron(self.ccv["R"]); C = np.array(self.ccv["c"], float)
        cage = {"op": "bound", "c": C.tolist(), "b": [self.ccv["R"] + 6] * 3, "margin": 3.0, "children": [{"op": "union", "children": [
            {"prim": "capsule", "a": (C + V[i]).tolist(), "b": (C + V[j]).tolist(), "r": 2.6, "mat": "mol_clathrin"} for i, j in E]
            + [{"prim": "sphere", "c": (C + v).tolist(), "r": 4.2, "mat": "mol_clathrin"} for v in V]}]}
        mts = []
        for t in self.mt:
            node = {"prim": "mt_lattice", "name": "tubulin_ab_4hna", "mats": ["tubulin_alpha", "tubulin_beta"], "x0": t["x0"], "x1": t["x1"],
                    "c": t["c"]}
            if t["axis"] == "y":
                node["rot"] = [0, 0, -90]
            mts.append(node)
        actin = [{"op": "bound", "c": ((a + b) / 2).tolist(), "b": (np.abs(b - a) / 2 + 8).tolist(), "margin": 3.0,
                  "children": [{"prim": "actin", "a": a.tolist(), "b": b.tolist(), "mat": "mol_actin"}]} for a, b in self.actin]
        # campos moleculares
        cyto, cyto_small = self._cyto_masks(), self._cyto_masks(cortex=False)
        fields = [
            {"prim": "molfield", "cell": 36, "rmin": 5.5, "rmax": 9.2, "density": 0.92 * dens, "seed": seed,
             "kinds": {"globular": 0.35, "complex": 0.3, "fibrous": 0.12, "ribosome": 0.23}, "palette": PAL_CYTO, "masks": cyto},
            {"prim": "molfield", "cell": 14, "rmin": 2.0, "rmax": 3.6, "density": 0.85 * dens, "seed": seed + 7,
             "kinds": {"globular": 0.75, "complex": 0.25, "ribosome": 0.0}, "palette": PAL_CYTO, "masks": cyto_small},
            {"prim": "molfield", "cell": 22, "rmin": 3.0, "rmax": 5.7, "density": 0.85 * dens, "seed": seed + 3,
             "kinds": {"globular": 0.45, "complex": 0.35, "fibrous": 0.2, "ribosome": 0.0}, "palette": PAL_CYTO, "masks": cyto_small},
            {"prim": "molfield", "cell": 13, "rmin": 1.6, "rmax": 3.2, "density": 0.9 * dens, "seed": seed + 14,
             "kinds": {"globular": 0.6, "complex": 0.4}, "palette": ["mol_mito_matrix", "mol_pink", "mol_blue"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": m["c"], "r": [x - 8 for x in inner_r], "keep": "inside"}]
             + [{"shape": "ellipsoid", "c": c["c"], "r": [x + 6 for x in c["r"]], "keep": "outside"} for c in cristae]},
            {"prim": "molfield", "cell": 20, "rmin": 2.0, "rmax": 5.2, "density": 1.0 * dens, "seed": seed + 13,
             "kinds": {"globular": 0.5, "complex": 0.45, "ribosome": 0.05}, "palette": ["mol_mito_matrix", "mol_pink", "mol_blue"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": m["c"], "r": [x - 8 for x in inner_r], "keep": "inside"}]
             + [{"shape": "ellipsoid", "c": c["c"], "r": [x + 8 for x in c["r"]], "keep": "outside"} for c in cristae]},
            {"prim": "molfield", "cell": 16, "rmin": 3.4, "rmax": 4.1, "density": 0.8 * dens, "seed": seed + 17, "jitter": 0.0,
             "kinds": {"globular": 0.3, "complex": 0.7}, "palette": ["mol_membrane_protein"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": m["c"], "r": list(m["r"]), "keep": "band", "offset": 0.0, "width": 3.0}]},
            {"prim": "molfield", "cell": 20, "rmin": 3.2, "rmax": 5.1, "density": 0.95 * dens, "seed": seed + 19,
             "kinds": {"globular": 0.3, "complex": 0.7, "ribosome": 0.0}, "palette": ["mol_chromatin", "mol_blue", "mol_chromatin", "mol_pink"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": n["c"], "r": [n["R"] - 50] * 3, "keep": "inside"}]},
            {"prim": "molfield", "cell": 13, "rmin": 1.8, "rmax": 3.1, "density": 0.9 * dens, "seed": seed + 21,
             "kinds": {"globular": 0.5, "complex": 0.5}, "palette": ["mol_chromatin", "mol_blue"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": n["c"], "r": [n["R"] - 46] * 3, "keep": "inside"}]},
            {"prim": "molfield", "cell": 26, "rmin": 3.8, "rmax": 6.7, "density": 0.45 * dens, "seed": seed + 23,
             "kinds": {"globular": 0.6, "complex": 0.4}, "palette": ["mol_glyco", "mol_teal"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": cs["c"], "r": [cs["R"]] * 3, "keep": "outside", "margin": 12}]},
            {"prim": "molfield", "cell": 16, "rmin": 3.0, "rmax": 4.1, "density": 0.7 * dens, "seed": seed + 29, "jitter": 0.0,
             "kinds": {"globular": 1.0, "complex": 0.0}, "palette": ["mol_membrane_protein"],
             "masks": [self.slab, {"shape": "ellipsoid", "c": cs["c"], "r": [cs["R"]] * 3, "keep": "band", "offset": 0.0, "width": 5.0}]},
        ]
        for k, e in enumerate(self.er):                     # ribosomas unidos al RE rugoso (cara citosólica)
            fields.append({"prim": "molfield", "cell": 30, "rmin": 7.4, "rmax": 7.7, "density": 0.85 * dens, "seed": seed + 31 + k,
                           "jitter": 0.0, "kinds": {"ribosome": 1.0, "globular": 0.0, "complex": 0.0}, "palette": ["mol_ribosome"],
                           "masks": [self.slab, {"shape": "box", "c": e["c"], "b": e["b"], "keep": "band", "offset": 22.0, "width": 8.0}]})
            fields.append({"prim": "molfield", "cell": 18, "rmin": 3.0, "rmax": 4.6, "density": 0.5 * dens, "seed": seed + 41 + k,
                           "kinds": {"globular": 0.7, "complex": 0.3}, "palette": ["mol_teal", "mol_blue"],
                           "masks": [self.slab, {"shape": "box", "c": e["c"], "b": [max(e["b"][0] - 9, 1), e["b"][1] - 6, e["b"][2] - 6], "keep": "inside"}]})
        for v in self.ves:                                   # contenido de las vesículas
            fields.append({"prim": "molfield", "cell": 14, "rmin": 1.8, "rmax": 3.2, "density": 0.55 * dens, "seed": seed + 51,
                           "kinds": {"globular": 0.7, "complex": 0.3}, "palette": ["mol_orange", "mol_gold"],
                           "masks": [self.slab, {"shape": "ellipsoid", "c": v["c"], "r": [v["r"] - 9] * 3, "keep": "inside"}]})
        return {"op": "union", "children": [pm, mito, nuclear, er, ves, cage, *mts, *actin, *fields]}

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        pass

    def anchors(self, st):
        cs, m, n = self.cell_sphere, self.mito, self.nuc
        ymem = cs["c"][1] + math.sqrt(cs["R"] ** 2 - 380 ** 2)
        ynuc = n["c"][1] + math.sqrt(n["R"] ** 2 - (-300 - n["c"][0]) ** 2)
        e = self.er[0]
        A = {"membrana_plasmatica": [-380, ymem, 0], "actina": [*((self.actin[0][0] + self.actin[0][1]) / 2)[:2], -20],
             "clatrina": (np.asarray(self.ccv["c"]) + self.ccv["R"] * np.array([0.55, 0.3, 0.78])).tolist(), "mitocondria": [m["c"][0], m["c"][1] + m["r"][1], 0],
             "crestas": [m["c"][0] + 70, m["c"][1] - 15, 0], "microtubulo": [self.mt[0]["c"][0], 300, -68],
             "reticulo_endoplasmatico": [e["c"][0] - e["b"][0], e["c"][1] + 120, 0],
             "ribosoma_re": [e["c"][0] - e["b"][0] - 22, e["c"][1] - 60, -40], "envoltura_nuclear": [-300, ynuc, 0],
             "poro_nuclear": [-130, n["c"][1] + math.sqrt(n["R"] ** 2 - 230 ** 2) - 17, 0], "cromatina": [100, -850, -40],
             "vesicula": [self.ves[0]["c"][0], self.ves[0]["c"][1], 0], "citosol": [80, 150, -40], "centro": [0, 40, -80]}
        return {k: np.asarray(v, float) for k, v in A.items()}
