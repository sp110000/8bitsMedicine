"""Mundo «organulos»: banco de orgánulos 3D procedurales (µm). Hoy: mitocondrias con crestas lamelares irregulares
(studio/render/organelle_glsl.py). Se ampliará con RE, Golgi, vesículas, citoesqueleto y ribosomas."""
from __future__ import annotations

import numpy as np

CLASSIFICATION = {
    "structures": "procedural fundado en tomografía electrónica (crestas lamelares, uniones de cresta, EIM)",
    "colors": "convención (no son propiedades ópticas)",
    "time": "deriva lenta de presentación",
}
DEFAULTS = {"mitos": [{"a": [-1.4, 0.0, 0.0], "b": [1.4, 0.1, 0.2], "r": 0.34, "cristae": 12, "seed": 3}]}


class OrganelleWorld:
    FEATURE = 0.05
    METERS_PER_UNIT = 1e-6

    def __init__(self, **p):
        self.p = dict(DEFAULTS, **p)

    def scene(self):
        ch = [dict({"prim": "mitochondrion"}, **m) for m in self.p["mitos"]]
        return ch[0] if len(ch) == 1 else {"op": "union", "children": ch}

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        pass

    def anchors(self, st):
        m = self.p["mitos"][0]
        return {"centro": np.zeros(3), "mitocondria": 0.5 * (np.asarray(m["a"]) + np.asarray(m["b"]))}
