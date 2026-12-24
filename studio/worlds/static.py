"""Adaptador de escenarios cine3d (compose) a la interfaz de mundo V11."""
from __future__ import annotations

import numpy as np


class StaticWorld:
    """Adaptador para escenarios de la biblioteca cine3d (compose): mismas entidades y anclas, sin mecanismo propio
    o con un mecanismo registrado de cine3d que sólo mueve instancias."""

    def __init__(self, entities, mechanism=None, mech_params=None, extra_nodes=None, **_):
        from ..cine3d.library import compose
        root, A, rep = compose({"entities": entities})
        if extra_nodes:
            root = {"op": "union", "children": [root, *extra_nodes]}
        self.root, self.A, self.report = root, A, rep
        self.mechanism, self.mech_params = mechanism, mech_params or {}

    def scene(self):
        return self.root

    def state(self, t):
        return {"t": t, "events": []}

    def apply(self, R, st):
        if self.mechanism:
            from ..cine3d.mechanisms import MECHANISMS
            for g, items in MECHANISMS[self.mechanism]["fn"](self.mech_params, st["t"], R.groups).items():
                R.set_instances(g, items)

    def anchors(self, st):
        return {k: np.asarray(v, float) for k, v in self.A.items() if isinstance(v, np.ndarray) and v.shape == (3,)}
