"""Fase A.6 · regresión: pistas `animate`, ciclo migratorio de C-1 v2, look atlas_cine y planes de las tres pruebas."""
import json
from pathlib import Path

import numpy as np
import pytest

from studio.cine3d.director import Director, PlanError, validate
from studio.cine3d.looks import LOOKS, NAMES, INDEX
from studio.cine3d.mechanisms import MECHANISMS, c1_migracion

ROOT = Path(__file__).resolve().parents[1]
PLANS = [ROOT / "plans" / "cine3d_fase_a" / f"fase_a6_prueba0{i}.json" for i in (1, 2, 3)]


def _plan(i):
    return json.loads(PLANS[i - 1].read_text())


def test_planes_a6_validos_y_breves():
    for i in (1, 2, 3):
        P, rep = validate(_plan(i))
        assert rep["complete"], rep["missing_capabilities"]
        assert 8.0 <= rep["duration"] <= 12.0
        assert P["fps"] == 24 and P["look"] == "atlas_cine" and P["size"] == [270, 480] and P["upscale"] == 4
        assert not any(s.get("narration") for s in P["shots"])


def test_animate_rechaza_claves_y_materiales_no_declarados():
    P = _plan(3)
    P["shots"][0]["animate"]["brillo"] = [1, 2]
    with pytest.raises(PlanError):
        validate(P)
    P = _plan(3)
    P["shots"][0]["animate"]["trans.pgc_peach"] = [0, 0.5]  # no declarado translúcido en la escena
    with pytest.raises(PlanError):
        validate(P)
    P = _plan(3)
    P["shots"][0]["animate"]["lift"] = [0, 9]
    with pytest.raises(PlanError):
        validate(P)


class _R:
    def __init__(self, look):
        self.look = look; self.see = {"pgc_peach_membrane": 0.0}; self.vals = {}

    def _set(self, k, v):
        self.vals[k] = v


def test_animate_aplica_y_restaura_valores_base():
    D = Director(_plan(1)); R = _R("atlas_cine"); s = D.plan["shots"][0]
    D._animate(R, s, 0.0)
    assert R.vals["uKeyI"] == pytest.approx(0.0) and R.vals["uAmb"] == pytest.approx(0.0)
    D._animate(R, s, 1.0)
    assert R.vals["uKeyI"] == pytest.approx(LOOKS["atlas_cine"]["key_i"])
    D._animate(R, dict(s, animate={}), 0.0)  # un plano sin pistas recupera los valores del look
    assert R.vals["uKeyI"] == pytest.approx(LOOKS["atlas_cine"]["key_i"]) and R.vals["uAmb"] == pytest.approx(LOOKS["atlas_cine"]["ambient"])


def test_ciclo_migratorio_ordenado_y_extremo_frontal_fijo():
    p = {"pos": [0, 0, 0], "dir": [1, 0, 0], "r": 6.0, "fases": [1.5, 3.5, 6.0, 8.5, 10.5]}
    it = lambda t: c1_migracion(p, t, {"c1"})["c1"][0]
    a = it(0.5)
    assert a["mot"] == 0 and a["div"] == pytest.approx(1.0) and a["pos"][0] == 0  # reposo: sin polarizar ni avanzar
    assert it(3.5)["mot"] == pytest.approx(1.0)
    # durante el desplazamiento del cuerpo el extremo frontal (centro + r·(1+0.38·ext)) apenas se mueve
    tip = [it(t)["pos"][0] + 6.0 * (1 + 0.38 * (it(t)["div"] - 1)) for t in np.linspace(6.0, 8.5, 11)]
    assert max(tip) - min(tip) < 0.15
    assert it(8.5)["pos"][0] > 3.0                       # el cuerpo avanza
    assert it(10.9)["apo"] < it(8.5)["apo"]               # la cola se retrae
    assert c1_migracion(p, 7.0, {"c1"}) == c1_migracion(p, 7.0, {"c1"})  # determinista
    ev = MECHANISMS["c1_migracion"]["evidence"]
    assert ev and "4" in json.dumps(ev, ensure_ascii=False)


def test_look_atlas_cine_sin_tramado_con_silueta():
    L = LOOKS["atlas_cine"]
    assert L["dither"] is False and L["edges"] == "silueta" and L["clean"] is True and L["outline_rgb"] == [6, 8, 26]


def test_prueba01_se_revela_con_la_luz():
    P = _plan(1); P["size"] = [108, 192]; P["upscale"] = 2
    D = Director(P, ss=1, steps=60)
    a, _ = D.frame(0.2); b, _ = D.frame(8.0)
    assert a.mean() < b.mean()
