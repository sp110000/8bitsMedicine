"""Mundo «perfiles_moleculares»: la MISMA estructura experimental (nucleosoma, PDB 1KX5) en distintos perfiles de
representación (decisión del director, 16-12-2026). Cambian el suavizado de la superficie, el etiquetado y los
materiales; las coordenadas atómicas son siempre las del PDB.

Perfiles 3D (este mundo):
  · convencional — superficie molecular (~4 Å) con la convención de color habitual de las figuras del nucleosoma
    (H3 azul, H4 verde, H2A amarillo, H2B rojo, ADN gris claro) y contorno de lámina científica (post);
  · superficie   — la misma superficie con la paleta de BySP y luz PBR (perfil por defecto de los planos);
  · atomico      — aproximación de esferas de van der Waals (σ = 0,055 nm, volumen físico), colores CPK por elemento;
  · organico     — superficie suavizada (~7 Å: forma global) con material translúcido de color artístico.
El perfil «microscopía simulada» (crio-ME) se genera con studio/render/microscopy.py (`cryoem_particles`).

Ninguno de estos colores es una propiedad óptica: las moléculas son menores que la longitud de onda de la luz.
"""
from __future__ import annotations

import math

import numpy as np

CLASSIFICATION = {
    "structures": "experimental (PDB 1KX5: octámero de histonas de Xenopus laevis + 147 pb de ADN; rayos X, 1,9 Å)",
    "verification": "identidad con histonas humanas 94–100 % (data/molecular/verificacion_estructuras.json)",
    "profiles": "cambian suavizado, etiquetas y materiales; nunca las coordenadas",
    "colors": "convenciones (figuras del nucleosoma; CPK por elemento) o color artístico: no son propiedades ópticas",
    "time": "giro de presentación (no es un movimiento molecular)",
}

PERFILES = {
    "convencional": {"asset": "nucleosome_1kx5", "mats": ["conv_h3", "conv_h4", "conv_h2a", "conv_h2b", "conv_adn", "conv_adn"],
                     "titulo": "Convencional (lámina científica)"},
    "superficie": {"asset": "nucleosome_1kx5", "mats": ["mol_blue", "mol_membrane_protein", "mol_teal", "mol_chromatin",
                                                         "mol_orange", "mol_lipid"], "titulo": "Superficie molecular"},
    "atomico": {"asset": "nucleosome_1kx5_atomico", "mats": ["cpk_c", "cpk_n", "cpk_o", "cpk_s", "cpk_p"],
                "titulo": "Atómico (van der Waals, CPK)"},
    "organico": {"asset": "nucleosome_1kx5_organico", "mats": ["org_proteina"] * 4 + ["org_adn"] * 2,
                 "titulo": "Orgánico cinematográfico"},
}
DEFAULTS = {"perfil": "superficie", "spin_deg_s": 24.0, "tilt_deg": 18.0, "phase_deg": 0.0}


def _rot(axis, ang):
    a = np.asarray(axis, float); a /= np.linalg.norm(a); x, y, z = a; c, s = math.cos(ang), math.sin(ang); C1 = 1 - c
    return np.array([[c + x*x*C1, x*y*C1 - z*s, x*z*C1 + y*s], [y*x*C1 + z*s, c + y*y*C1, y*z*C1 - x*s],
                     [z*x*C1 - y*s, z*y*C1 + x*s, c + z*z*C1]])


class MolecularProfileWorld:
    FEATURE = 1.0
    METERS_PER_UNIT = 1e-9

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)
        if self.p["perfil"] not in PERFILES:
            raise ValueError(f"perfil desconocido: {self.p['perfil']} (válidos: {sorted(PERFILES)})")

    def scene(self):
        pf = PERFILES[self.p["perfil"]]
        return {"op": "rigid", "slot": 0, "bound": 7.6, "children": [{"prim": "mvol", "name": pf["asset"], "mats": pf["mats"]}]}

    def _R(self, t):
        # marco del activo: z = eje superhelicoidal, y = eje diádico. Vista frontal del disco con inclinación y giro.
        a = math.radians(float(self.p["phase_deg"]) + float(self.p["spin_deg_s"]) * t)
        return _rot([0, 1, 0], a) @ _rot([1, 0, 0], math.radians(float(self.p["tilt_deg"])))

    def state(self, t):
        return {"t": t, "events": [], "R": self._R(t)}

    def apply(self, R, st):
        M = np.eye(4); M[:3, :3] = st["R"]; R.set_rigid(0, M)

    def anchors(self, st):
        Rm = st["R"]
        return {"centro": np.zeros(3), "adn": Rm @ np.array([0.0, 4.6, 0.0]), "octamero": Rm @ np.array([0.0, -1.2, 1.0])}
