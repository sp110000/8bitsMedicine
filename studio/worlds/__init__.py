"""Registro de MUNDOS biológicos persistentes y reutilizables.

Un mundo es un objeto con la interfaz:
    scene() → árbol de nodos SDF (datos)          state(t) → estado del mecanismo en t (s)
    apply(renderer, state)                        anchors(state) → {nombre: punto 3D} para cámara y rótulos
    CLASSIFICATION (dict)                         FEATURE (tamaño característico) · METERS_PER_UNIT
Los planos (studio/render/shot.py) sólo referencian mundos por nombre y parámetros declarativos: nunca código.
"""
from __future__ import annotations

import numpy as np

_REGISTRY = {}


def register(name, factory, scale, description, classification, feature, meters_per_unit, params=None):
    _REGISTRY[name] = {"factory": factory, "scale": scale, "description": description, "classification": classification,
                       "feature": feature, "meters_per_unit": meters_per_unit, "params": params or {}}


def get(name):
    if name not in _REGISTRY:
        raise KeyError(f"capacidad faltante — mundo '{name}' no existe (disponibles: {sorted(_REGISTRY)})")
    return _REGISTRY[name]


def catalog():
    return {k: {kk: vv for kk, vv in v.items() if kk != "factory"} for k, v in _REGISTRY.items()}


def build(name, params=None):
    w = get(name)
    obj = w["factory"](**(params or {}))
    obj.FEATURE = getattr(obj, "FEATURE", w["feature"]); obj.METERS_PER_UNIT = getattr(obj, "METERS_PER_UNIT", w["meters_per_unit"])
    return obj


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


def _kinesin(**p):
    from ..molecular.kinesin import KinesinWorld
    return KinesinWorld(**p)


def _static(**p):
    return StaticWorld(**p)


def _register_defaults():
    from ..molecular.kinesin import CLASSIFICATION as KC
    register("kinesin_transport", _kinesin, "molecular",
             "Kinesina-1 transportando una mitocondria sobre un microtúbulo (PDB 4HNA; ciclo mano sobre mano)",
             KC, feature=4.0, meters_per_unit=1e-9, params={"step_s": "segundos por paso (visual)", "start_site": "dímero inicial"})
    register("cine3d_compose", _static, "cualquiera",
             "Escenario compuesto con entidades de la biblioteca cine3d (embrión CS16, saco vitelino, tejidos…)",
             {"structures": "según la ficha de cada entidad (library.catalog())"}, feature=1.0, meters_per_unit=None,
             params={"entities": "lista de entidades cine3d", "mechanism": "mecanismo cine3d opcional"})


_register_defaults()
