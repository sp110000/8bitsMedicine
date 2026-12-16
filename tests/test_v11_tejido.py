"""Biblioteca de tejido 3D (directiva 9): compilación, validación de parámetros, mundo hindgut_tissue y garantías
geométricas que se pueden comprobar sin GPU."""
import math

import numpy as np
import pytest

from studio import worlds
from studio.cine3d.sdf import SceneError
from studio.render import tissue_glsl as T
from studio.render.scenegen import compile_v11


def _world(**p):
    return worlds.build("hindgut_tissue", p)


def test_registrado_con_fuentes_propias():
    w = worlds.get("hindgut_tissue")
    assert "render/tissue_glsl.py" in w["sources"] and "worlds/tissue_micro.py" in w["sources"]
    assert "hipótesis" in w["classification"]["motion"]


def test_compila_y_declara_ranuras_de_empuje():
    code, g = compile_v11(_world().scene(), ["basement_membrane"], organico=True)
    assert "sdMes" in code and "sdEpi" in code and "sdBM" in code
    assert {3, 4} <= g.seg                     # envolvente de la CGP: ranuras animadas
    assert "{" not in "".join(x for x in code.split("\n") if "{K}" in x)


def test_literales_glsl_negativos_entre_parentesis():
    assert T._f(-10) == "(-10.0)" and T._f(0) == "0.0" and T._f(2.5) == "2.5"
    with pytest.raises(T.TissueError):
        T._f(float("nan"))


@pytest.mark.parametrize("bad", [{"r": [5.0, 6.0]}, {"spacing": 0.5}, {"density": 1.5}, {"tunnels": [[0, 0, 0, 1, 1]]},
                                 {"fiber": {"r": [0.5, 1.0], "cell": 2.0}}])
def test_parametros_fuera_de_rango_rechazados(bad):
    node = dict({"prim": "mesen_field", "spacing": 11.0, "r": [2.4, 3.1]}, **bad)
    with pytest.raises(SceneError):
        compile_v11(node, [], organico=True)


def test_cgp_avanza_y_se_deforma_con_volumen_acotado():
    w = _world()
    s0, s1 = w.state(0.0), w.state(4.0)
    assert np.linalg.norm(s1["c"] - s0["c"]) == pytest.approx(1.6 * 4.0, rel=1e-6)   # velocidad declarada
    exts = [w.state(t)["ext"] for t in np.linspace(0, 3, 13)]
    assert max(exts) - min(exts) > 0.9                                            # ciclo de protrusión
    radios = [w.state(t)["rear"][3] for t in np.linspace(0, 3, 13)]
    assert max(radios) / min(radios) < 1.15                                       # sin cambios de volumen bruscos


def test_envolvente_contiene_a_la_cgp():
    """La envolvente que recorta a las células vecinas (ranuras 3–4) debe contener el cuerpo dibujado (ranuras 0–1)
    con margen ≥ el redondeo de la unión suave: así ninguna célula vecina penetra en la CGP."""
    class Rec:
        def __init__(self): self.seg = {}
        def set_rigid(self, *a, **k): pass
        def set_seg(self, j, a, ra, b, rb): self.seg[j] = (np.asarray(a), ra, np.asarray(b), rb)
    w = _world()
    for t in np.linspace(0, 8, 17):
        R = Rec(); w.apply(R, w.state(t))
        for body, env in ((0, 3), (1, 4)):
            a, ra, b, rb = R.seg[body]; ea, era, eb, erb = R.seg[env]
            assert np.allclose(a, ea) and np.allclose(b, eb)
            assert era - ra >= 2.6 / 4 + 0.35 and erb - rb >= 2.6 / 4 + 0.35


def test_camino_de_camara_despejado_en_los_planos():
    import json
    from pathlib import Path
    s = json.loads(Path("projects/bysp/tejido3d/A_migracion.shot.json").read_text())
    path = s["world"]["params"]["clear_path"]
    assert len(path) >= 5 and all(len(p) == 3 for p in path)
    code, _ = compile_v11(_world(**s["world"]["params"]).scene(), [], organico=True)
    assert code.count("alive=false") >= len(path)        # cada tramo del camino elimina células


def test_fase_salida_abre_lamina_y_epitelio():
    w = _world(fase="salida")
    s0, s8 = w.state(0.0), w.state(8.0)
    assert s0["c"][1] > 3.0 and s8["c"][1] < -6.0          # de la base del epitelio al mesénquima
    code, g = compile_v11(w.scene(), [], organico=True)
    bm = code[code.index("vec2 sdBM"):code.index("vec2 sdBM") + 400]
    assert "if(true) d=tisSmax" in bm                     # la lámina se abre alrededor de la envolvente
    assert "if(false)" not in code[code.index("vec2 sdEpi"):code.index("vec2 sdEpi") + 3000].split("float m=")[0]
