"""V11: mundos, compilación de escenas (sin GL), hash de contenido, rótulos y física de microscopía."""
import copy
import json
from pathlib import Path

import numpy as np
import pytest

from studio import worlds
from studio.render import layers
from studio.render.scenegen import compile_v11
from studio.render.shot import shot_hash

ROOT = Path(__file__).resolve().parents[1]
GL_WORLDS = ["kinesin_transport", "trunk_cross_section", "pgc_microenvironment", "cell_landscape"]


@pytest.mark.parametrize("name", GL_WORLDS)
def test_mundo_compila_y_declara_anclas(name):
    w = worlds.build(name, {})
    code, g = compile_v11(w.scene(), [], organico=True)
    assert "vec2 mapS(vec3 p, bool inclT)" in code
    st = w.state(0.5)
    A = w.anchors(st)
    declared = worlds.get(name)["anchors"] or []
    assert set(declared) <= set(A), set(declared) - set(A)
    assert all(np.all(np.isfinite(v)) for v in A.values())
    assert worlds.get(name)["classification"]


def test_operador_bound_y_nest_v11():
    sph = {"prim": "sphere", "c": [0, 0, 0], "r": 1.0, "mat": "mesen_cell"}
    code, _ = compile_v11({"op": "bound", "c": [0, 0, 0], "b": [1.5, 1.5, 1.5], "children": [sph]}, [])
    assert "sdBox(" in code and "if(" in code
    nest = {"op": "nest", "children": [sph, dict(sph, r=0.5, mat="c1_nucleoplasma")]}
    code, _ = compile_v11(nest, [])
    assert ".x<0.0)" in code and "&&" not in code.split("vec2 mapS")[1].split("return")[0].split("if(")[-1]
    with pytest.raises(Exception):
        compile_v11({"op": "bound", "b": [0, 1, 1], "children": [sph]}, [])


def test_pgc_se_mueve_y_protrusion_ciclica():
    w = worlds.build("pgc_microenvironment", {})
    a, b = w.state(0.0), w.state(4.0)
    assert b["c"][0] - a["c"][0] == pytest.approx(4.0 * w.p["speed"])
    L = [np.linalg.norm(w.state(t)["front"][2] - w.state(t)["c"]) for t in np.linspace(0, 3.2, 9)]
    assert max(L) - min(L) > 1.5                      # la protrusión se extiende y se retrae


def test_corte_tronco_estructuras_en_su_sitio():
    w = worlds.build("trunk_cross_section", {})
    A = w.anchors(w.state(0))
    assert A["tubo_neural"][1] > A["notocorda"][1] > A["aorta_dorsal"][1] > A["mesenterio_dorsal"][1] > A["intestino"][1]
    assert A["cresta_gonadal"][0] < 0 < A["cresta_gonadal_der"][0]
    assert abs(A["cresta_gonadal"][0]) < abs(A["mesonefros"][0])      # cresta medial al mesonefros
    assert w.METERS_PER_UNIT == 1e-6


def test_hash_ignora_rotulos_y_no_camara():
    spec = json.loads((ROOT / "projects/bysp/ep06/prueba_B_corte_transversal.shot.json").read_text())
    h = shot_hash(spec)
    s2 = copy.deepcopy(spec); s2["labels"][0]["text"] = "otro"; s2["captions"] = []; s2["notes"] = {}
    assert shot_hash(s2) == h
    assert layers.label_hash(s2) != layers.label_hash(spec)
    s3 = copy.deepcopy(spec); s3["camera"]["keys"][0]["fov"] += 1
    assert shot_hash(s3) != h


@pytest.mark.parametrize("f", sorted((ROOT / "projects/bysp").glob("**/*.shot.json")))
def test_planos_v11_validos_y_sin_glifos_faltantes(f):
    from studio.production import manifest
    spec = json.loads(f.read_text())
    assert manifest.validate(spec, "bysp.shot/1") == []
    for x in spec.get("labels", []) + spec.get("captions", []):
        assert layers.missing_glyphs(x["text"]) == [], (f.name, x["text"])


def test_texto_aprox():
    assert layers._text("≈ CS16", "es") == "aprox. CS16"
    assert layers._text({"es": "núcleo", "en": "nucleus"}, "en") == "nucleus"


def test_microscopia_fisica():
    from studio.render import microscopy as M
    assert M.resolution_nm(510, 1.49) == pytest.approx(208.8, abs=0.5)
    assert M.electron_wavelength_A(300) == pytest.approx(0.01969, abs=2e-5)
    r = np.array([0.0, M.resolution_nm(510, 1.49)])
    assert M.airy_psf(r, 510, 1.49)[1] < 1e-3          # primer cero del disco de Airy en el radio de Rayleigh
    a = M.TIRFAssay(seed=3); b = M.TIRFAssay(seed=3)
    fa, fb = a.frame(1.0), b.frame(1.0)
    assert np.array_equal(fa[0], fb[0]) and np.array_equal(fa[1], fb[1])     # reproducible por semilla


def test_hash_por_mundo(tmp_path):
    """Editar las fuentes declaradas por un mundo cambia sólo la huella de sus planos."""
    from studio.render import shot
    src = tmp_path / "mundo_prueba.py"; src.write_text("A = 1\n")
    worlds.register("_prueba_hash", lambda **p: None, "x", "x", {"x": "x"}, 1.0, None, sources=[str(src)])
    try:
        k0, t0 = shot.code_version("kinesin_transport"), shot.code_version("_prueba_hash")
        src.write_text("A = 2\n")
        assert shot.code_version("_prueba_hash") != t0
        assert shot.code_version("kinesin_transport") == k0
    finally:
        worlds._REGISTRY.pop("_prueba_hash", None)


def test_campo_molecular_y_actina():
    sph = {"prim": "molfield", "cell": 20, "rmin": 2.0, "rmax": 5.0, "palette": ["mol_teal", "mol_gold"],
           "masks": [{"shape": "box", "c": [0, 0, -50], "b": [500, 500, 50], "keep": "inside"},
                     {"shape": "ellipsoid", "c": [0, 0, 0], "r": [80, 80, 80], "keep": "outside"},
                     {"shape": "ellipsoid", "c": [0, 0, 0], "r": [200, 200, 200], "keep": "band", "offset": 0, "width": 5}]}
    code, _ = compile_v11({"op": "union", "children": [sph, {"prim": "actin", "a": [0, 0, 0], "b": [100, 0, 0], "mat": "mol_actin"}]}, [])
    fn = code[code.index("vec2 sdMF0"):]
    assert "transpose(" in fn                                   # rejilla girada, máscaras en coordenadas del mundo
    assert fn.count("if(e>0.0) return vec2(e+gap") == 3          # salidas tempranas: dentro, fuera y banda
    assert "sdActin(" in code
    with pytest.raises(Exception):                              # la molécula debe caber en su celda con margen
        compile_v11(dict(sph, rmax=6.0), [])


def test_jaula_de_clatrina():
    from studio.worlds.cell_landscape import truncated_icosahedron
    V, E = truncated_icosahedron(46.0)
    assert len(V) == 60 and len(E) == 90
    L = np.linalg.norm(V[E[0][0]] - V[E[0][1]])
    assert 17.0 < L < 19.5                                       # pata proximal de la clatrina ≈ 18 nm
