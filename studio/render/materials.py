"""Biblioteca de materiales biológicos físicamente basados (data/materials/bio_pbr.json).

Independiente de las paletas educativas: los looks de paleta siguen usando looks.BASE; el perfil CINEMATIC, el
backend Cycles y la microscopía leen estos parámetros. Un material sin ficha hereda un albedo del tono medio de su
rampa y se marca `basis: "derived"` (aparece en el informe para que se le dé ficha propia).
"""
from __future__ import annotations

import functools
import json
from pathlib import Path

import numpy as np

from ..cine3d.looks import BASE, NAMES

LIB = Path(__file__).resolve().parents[2] / "data" / "materials" / "bio_pbr.json"
DEFAULT = {"roughness": 0.55, "specular": 0.35, "sss": 0.0, "sss_color": "#ffffff", "transmission": 0.0, "emission": 0.0}


def srgb_to_linear(c):
    c = np.asarray(c, np.float64)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _hex(h):
    h = h.lstrip("#")
    return np.array([int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)])


@functools.lru_cache(maxsize=1)
def library():
    return json.loads(LIB.read_text(encoding="utf-8"))["materials"]


def get(name):
    lib = library()
    if name in lib:
        return dict(DEFAULT, **lib[name], name=name)
    ramp = BASE[name][0]
    mid = np.array(ramp[min(len(ramp) - 1, int(round((len(ramp) - 1) * 0.65)))]) / 255.0
    return dict(DEFAULT, albedo="#%02x%02x%02x" % tuple(int(x * 255) for x in mid), sss=float(BASE[name][1]) * 0.8,
                sss_color="#ffb0a0", sss_radius_rel=0.15, basis="derived", name=name)


def uniforms(meters_per_unit=None, feature=1.0):
    """Arrays por índice de material (orden de looks.NAMES) para el shader PBR.
    sss_radius en unidades de escena: sss_radius_m / meters_per_unit si la escena declara su escala física;
    si no, sss_radius_rel × tamaño característico (`feature`)."""
    alb, pbr, sssc, sssr, emit = [], [], [], [], []
    for n in NAMES:
        m = get(n)
        alb.append(tuple(srgb_to_linear(_hex(m["albedo"]))))
        pbr.append((float(m["roughness"]), 0.08 * float(m["specular"]), float(m["sss"]), float(m.get("transmission", 0.0))))
        sssc.append(tuple(srgb_to_linear(_hex(m["sss_color"]))))
        if "sss_radius_m" in m and meters_per_unit:
            r = float(m["sss_radius_m"]) / float(meters_per_unit)
        else:
            r = float(m.get("sss_radius_rel", 0.15)) * float(feature)
        sssr.append(max(r, 1e-4))
        emit.append(float(m.get("emission", 0.0)))
    return {"uAlb": alb, "uPBR": pbr, "uSSSC": sssc, "uSSSR": sssr, "uEmit": emit}


def report(used):
    """Clasificación de los materiales usados (natural / convention / illustrative / derived) para el informe."""
    out = {}
    for n in sorted(set(used)):
        m = get(n)
        out[n] = {"basis": m.get("basis"), "notes": m.get("notes", "")}
    return out
