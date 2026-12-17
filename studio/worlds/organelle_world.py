"""Mundo «organulos»: banco de orgánulos 3D procedurales (µm). Mitocondrias (organelle_glsl.py),
aparato de Golgi con vesículas y RE rugoso con ribosomas (endomembrana_glsl.py). Pendiente: citoesqueleto."""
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
        ch += [dict({"prim": "golgi"}, **g) for g in self.p.get("golgi", [])]
        ch += [dict({"prim": "er_sheets"}, **e) for e in self.p.get("er", [])]
        return ch[0] if len(ch) == 1 else {"op": "union", "children": ch}

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        pass

    def anchors(self, st):
        A = {"centro": np.zeros(3)}
        if self.p["mitos"]:
            m = self.p["mitos"][0]; A["mitocondria"] = 0.5 * (np.asarray(m["a"]) + np.asarray(m["b"]))
        for g in self.p.get("golgi", [])[:1]:
            A["golgi"] = np.asarray(g.get("c", [0, 0, 0]), float)
        for e in self.p.get("er", [])[:1]:
            A["reticulo"] = np.asarray(e.get("c", [0, 0, 0]), float) + np.asarray(e.get("n", [0, 1, 0]), float) * 0.0
        return A
