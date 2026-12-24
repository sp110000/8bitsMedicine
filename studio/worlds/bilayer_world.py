"""Mundo «bicapa_lipidica»: parche de membrana plasmática con lípidos individuales, colesterol, glucolípidos en la
hemicapa externa y proteínas transmembrana de 7 hélices (modelo procedural; ver studio/render/bilayer_glsl.py)."""
from __future__ import annotations

import numpy as np

CLASSIFICATION = {
    "structures": "procedural con dimensiones de la literatura (área/lípido 0,65 nm², D_HH ≈ 3,9 nm, núcleo ≈ 2,8 nm)",
    "proteins": "haces de 7 hélices α (topología tipo GPCR): modelo, no estructura experimental concreta",
    "asymmetry": "glucolípidos solo fuera; cabezas internas en otro color (PS/PE): convención declarada",
    "time": "agitación térmica ilustrativa, muy ralentizada; sin difusión lateral real",
    "colors": "convención (no son propiedades ópticas)",
}
DEFAULTS = {"half": [16.0, 16.0], "area_nm2": 0.65, "chol": 0.3, "glyco": 0.08, "seed": 1,
            "proteins": [[-5.0, 2.0, 2.2], [7.0, -6.0, 2.2]]}


class BilayerWorld:
    FEATURE = 1.0
    METERS_PER_UNIT = 1e-9

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)

    def scene(self):
        return {"prim": "bilayer", **{k: self.p[k] for k in ("half", "area_nm2", "chol", "glyco", "seed", "proteins")}}

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        pass

    def anchors(self, st):
        pr = self.p["proteins"]
        return {"centro": np.zeros(3), "hemicapa_externa": np.array([0.0, 1.95, 0.0]),
                "hemicapa_interna": np.array([0.0, -1.95, 0.0]), "nucleo_hidrofobico": np.array([0.0, 0.0, 0.0]),
                "proteina": np.array([pr[0][0], 0.0, pr[0][1]]) if pr else np.zeros(3)}
