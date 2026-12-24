"""Mundo «chromatin_nucleus»: fibra de cromatina en el nucleoplasma (escala nm), construida desde estructuras
experimentales. Banco de pruebas EP06: el núcleo de una CGP.

Entidades:
  · nucleosomas: superficie de PDB 1KX5 (octámero + 125 pb), colores por histona (convención);
  · ADN B continuo entre partículas: dos esqueletos, surcos mayor y menor, pares de bases apilados (dna_glsl);
  · nucleoplasma: proteínas difusas al fondo (campo molecular) y medio participativo.
Dinámica (escala de tiempo ralentizada, declarada):
  · fluctuación térmica de cada nucleosoma (giro ≤ 3°, traslación ≤ 0,4 nm) con los conectores recalculados;
    la disposición deja ≥ 2,2 nm entre superficies, así que la fluctuación nunca produce interpenetración;
  · «respiración» del nucleosoma marcado: los ≈ 10 pb del extremo se despegan y se vuelven a enrollar
    (exposición espontánea de sitios: Polach & Widom 1995, J Mol Biol 254:130; Li et al. 2005, NSMB 12:46).
    In vitro, el desenrollado dura ms y se repite cada ≈ 250 ms. Aquí se muestra a cámara lenta.
Unidades: nm (METERS_PER_UNIT = 1e-9).
"""
from __future__ import annotations

import math

import numpy as np

from ..molecular import chromatin as C
from ..molecular.surface import card as _card
from ..render import dna_glsl as DNA

CLASSIFICATION = {
    "geometry": "estructura experimental (nucleosoma PDB 1KX5, 1,9 Å; superficie a ~4 Å) + modelo de ADN B con parámetros medidos",
    "motion": "ilustrativo, a cámara lenta: fluctuación térmica y respiración del nucleosoma (in vitro, escala de ms)",
    "conventions": ["histonas: H3 azul, H4 violeta, H2A verde azulado, H2B azul oscuro", "ADN: esqueleto naranja, bases ocre"],
    "arrangement": "fibra irregular de 10 nm con conectores de 25–50 pb (Ou et al. 2017, ChromEMT), no fibra regular de 30 nm",
    "species": "histonas de Xenopus laevis en el cristal (secuencias muy conservadas en humanos)",
    "sources": ["Davey CA et al. 2002, J Mol Biol 319:1097 (PDB 1KX5)", "Ou HD et al. 2017, Science 357:eaag0025",
                "Polach KJ & Widom J 1995, J Mol Biol 254:130", "Li G et al. 2005, Nat Struct Mol Biol 12:46"],
}
DEFAULTS = {"seed": 4, "n": 12, "breathe": 5, "amp_deg": 3.0, "amp_nm": 0.4, "crowd_density": 0.42, "clear_path": [], "clear_r": 9.0}
MATS = ["mol_blue", "mol_membrane_protein", "mol_teal", "mol_chromatin", "mol_orange", "mol_lipid"]


def _rotm(axis, ang):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); x, y, z = a; c, s = math.cos(ang), math.sin(ang); C1 = 1 - c
    return np.array([[c + x*x*C1, x*y*C1 - z*s, x*z*C1 + y*s], [y*x*C1 + z*s, c + y*y*C1, y*z*C1 - x*s], [z*x*C1 - y*s, z*y*C1 + x*s, c + z*z*C1]])


class ChromatinWorld:
    FEATURE = 1.5
    METERS_PER_UNIT = 1e-9

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)
        self.card = _card("nucleosome_1kx5")
        self.poses, self.links = C.layout(self.card, n=int(self.p["n"]), seed=int(self.p["seed"]))
        ctr = np.mean([c for _, c in self.poses], axis=0)
        self.poses = [(R, c - ctr) for R, c in self.poses]                 # fibra centrada en el origen
        rng = np.random.default_rng(int(self.p["seed"]) + 100)
        self.fl = [(rng.normal(size=3), rng.normal(size=3), rng.uniform(0.5, 1.1), rng.uniform(0, 6.28)) for _ in self.poses]
        P, U = C.dna_path(self.card, self.poses, self.links)
        self.n_pts = int(math.ceil((len(P) + 8) / 8.0) * 8)

    def scene(self):
        rb = float(np.max(np.linalg.norm(np.asarray(self.card["surface_samples_nm"]), axis=1))) + 0.5   # colas incluidas
        nuc = [{"op": "rigid", "slot": k, "bound": round(rb, 2), "children": [{"prim": "mvol", "name": "nucleosome_1kx5", "mats": MATS}]}
               for k in range(len(self.poses))]
        dna = {"prim": "dna_path", "slot": 0, "n": self.n_pts, "chunk": 8, "mat": "mol_orange", "base_mat": "mol_lipid"}
        P = np.array([c for _, c in self.poses]); lo, hi = P.min(0) - 12, P.max(0) + 12
        # nucleoplasma: proteínas no histónicas (≈ 100 mg/ml) como fondo; fuera de la fibra y del recorrido de la cámara
        masks = [{"shape": "box", "c": ((lo + hi) / 2).tolist(), "b": ((hi - lo) / 2 + 4).tolist(), "keep": "outside"}]
        cr = float(self.p["clear_r"])
        masks += [{"shape": "ellipsoid", "c": list(map(float, q)), "r": [cr, cr, cr], "keep": "outside"} for q in self.p["clear_path"][:14]]
        crowd = {"prim": "molfield", "cell": 15.0, "rmin": 2.0, "rmax": 3.8, "density": float(self.p["crowd_density"]), "seed": 7,
                 "kinds": {"globular": 0.6, "complex": 0.4}, "palette": ["cytosol_crowder", "mol_glyco"], "masks": masks}
        # volumen envolvente de la fibra: fuera de él no se recorre el ADN (acelera el fondo y las sombras)
        fib = {"op": "bound", "c": ((lo + hi) / 2).tolist(), "b": ((hi - lo) / 2).tolist(), "margin": 0.6, "children": [*nuc, dna]}
        return {"op": "union", "children": [fib, crowd]}

    def _poses_at(self, t):
        out = []
        a_deg, a_nm = float(self.p["amp_deg"]), float(self.p["amp_nm"])
        for (R, c), (ax, dv, f, ph) in zip(self.poses, self.fl):
            ang = math.radians(a_deg) * math.sin(f * t + ph); d = dv / np.linalg.norm(dv) * a_nm * math.sin(0.8 * f * t + ph * 1.7)
            out.append((_rotm(ax, ang) @ R, c + d))
        return out

    def state(self, t):
        b = int(self.p["breathe"]); w = 0.5 - 0.5 * math.cos(2 * math.pi * min(1.0, max(0.0, (t - 0.8) / 5.0)))
        return {"t": t, "events": [], "poses": self._poses_at(t), "peel": {b: w} if 0 <= b < len(self.poses) - 1 else {}}

    def apply(self, R, st):
        for k, (Rk, ck) in enumerate(st["poses"]):
            M = np.eye(4); M[:3, :3] = Rk; M[:3, 3] = ck; R.set_rigid(k, M)
        P, U = C.dna_path(self.card, st["poses"], self.links, peel=st["peel"])
        Pp, Uu, Cc = DNA.arrays(P, U, self.n_pts, 8)
        R.set_array("uDNAP0", Pp); R.set_array("uDNAU0", Uu); R.set_array("uDNAC0", Cc)

    def anchors(self, st):
        b = int(self.p["breathe"]); Rb, cb = st["poses"][b]
        ax = np.asarray(self.card["dna_axis_local_nm"])
        return {"nucleosoma": cb, "adn_respiracion": cb + Rb @ ax[140], "octamero": cb + Rb @ np.array([0.0, -1.5, 0.0]),
                "fibra": np.mean([c for _, c in st["poses"]], axis=0), "adn_conector": cb + Rb @ ax[146] + Rb @ (ax[146] - ax[140]) * 1.2,
                "centro": np.zeros(3)}
