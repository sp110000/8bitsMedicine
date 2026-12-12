"""Fase A.5: CS16 v1.2 candidata (opt-in), C-1 v2 (opt-in), sombreado de sección, variantes pixel art, escalado entero."""
import json
from pathlib import Path
import numpy as np, pytest
from studio.cine3d import sdf, library, renderer, director, looks
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.looks import INDEX

PLANS = Path(__file__).resolve().parent.parent / "plans" / "cine3d_fase_a"


def test_v11_por_defecto_identica_y_v12_opt_in():
    n0, A0 = M.build({"heartbeat": False}); n1, A1 = M.build({"heartbeat": False, "version": "1.1"})
    assert json.dumps(n0, sort_keys=True, default=str) == json.dumps(n1, sort_keys=True, default=str)
    n2, A2 = M.build({"heartbeat": False, "version": "1.2"})
    assert json.dumps(n0, sort_keys=True, default=str) != json.dumps(n2, sort_keys=True, default=str)
    assert set(M.V12) <= set(M.V11_IDENT)  # sólo parámetros de proporción declarados
    # la región cefálica se desplaza; el hígado (tronco) apenas cambia (sólo grosor/curvatura)
    assert np.linalg.norm(A2["mesencephalon"] - A0["mesencephalon"]) > 1.0
    assert np.linalg.norm(A2["liver"] - A0["liver"]) < 0.6


def test_c1_v2_solo_se_compila_si_se_usa():
    trans = sorted(renderer.SEE_THROUGH)
    old = library.compose({"entities": [{"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1", "max": 1}}]})[0]
    new = library.compose({"entities": [{"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1}}]})[0]
    c0 = sdf.compile_scene_ex(old, trans)[0]; c2 = sdf.compile_scene_ex(new, trans, multicapa=True)[0]
    assert "kind==9" not in c0 and "#ifdef" not in c0 and "kind==8 ? 3.2" in c0
    assert "kind==9" in c2 and f"{INDEX['c1_nucleolo']}.0" in c2 and "NUCLEOLUS_C1V2" not in c2


def _cell_render(render_kw, cut=None, state=1.0):
    root = library.compose({"entities": [{"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1}}]})[0]
    R = renderer.Renderer3D(root, 90, 160, "neutro", ss=1, **render_kw)
    R.set_instances("c1", [{"pos": [0, 0, 0], "r": 6.0, "dir": [1, 0, 0.2], "phase": 1.3, "mot": 0.0, "state": state}])
    eye = renderer.look_at_orbit([0, 0, 0], 30, 15, 12)
    R.render(0.4, eye, [0, 0, 0], cut=cut); return R.last["mat"]


def test_c1_v2_modalidades():
    TR = {"pgc_peach": 0.7, "pgc_peach_nucleus": 0.55}
    m = _cell_render({"layers": 3, "trans_override": TR})
    assert (m == INDEX["c1_nucleolo"]).sum() > 5          # B: nucléolo visible a través de membrana y envoltura
    cut = [0, 0, 1, 0.89, 0, 0, 0, 7.2]
    m = _cell_render({"layers": 3, "trans_override": TR, "band": 0.25, "envelope": "c1_envoltura", "cut_ao": 0.2, "cut_l": 0.9}, cut)
    assert (m == INDEX["c1_envoltura"]).sum() > 5          # C: banda de la envoltura nuclear en la sección
    assert (m == INDEX["c1_citoplasma"]).sum() > 20 and (m == INDEX["c1_nucleoplasma"]).sum() > 10
    m = _cell_render({"trans_override": {"pgc_peach": 0.0}})  # A: superficie opaca en una capa
    assert (m == INDEX["c1_nucleolo"]).sum() == 0 and (m == INDEX["pgc_peach"]).sum() > 100


def test_paleta_pixel_y_limpieza():
    lut, lev, _ = looks.palette("atlas_pixel"); assert lev.max() <= 5
    q = np.array([[1, 1, 1], [1, 3, 1], [1, 1, 1]]); b = np.zeros_like(q)
    q5 = np.pad(q, 1, mode="edge"); b5 = np.pad(b, 1, mode="edge")
    assert renderer._clean_orphans(q5, b5)[2, 2] == 1     # píxel huérfano → tono de sus vecinos


def test_render_pixel_solo_colores_de_paleta():
    root = library.compose({"entities": [{"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1_v2", "max": 1}}]})[0]
    for look in ("atlas_pixel", "atlas_hd2d"):
        R = renderer.Renderer3D(root, 72, 128, look, ss=1)
        R.set_instances("c1", [{"pos": [0, 0, 0], "r": 6.0, "dir": [1, 0, 0], "phase": 1.3, "mot": 0.0}])
        img = R.render(0.0, renderer.look_at_orbit([0, 0, 0], 30, 15, 12), [0, 0, 0])
        assert img.shape == (128, 72, 3)
    lut, lev, _ = looks.palette("atlas_pixel")
    pal = {tuple(c) for i in range(len(lev)) for c in lut[i, :lev[i]]} | {tuple(looks.LOOKS["atlas_pixel"]["outline_rgb"])}
    # sin gradación ni viñeta el resultado sólo contiene colores de la paleta (+ contorno)
    L = dict(looks.LOOKS["atlas_pixel"]); looks.LOOKS["atlas_pixel"].update(depth_cue=0.0, vignette=0.0)
    try:
        R = renderer.Renderer3D(root, 72, 128, "atlas_pixel", ss=1)
        R.set_instances("c1", [{"pos": [0, 0, 0], "r": 6.0, "dir": [1, 0, 0], "phase": 1.3, "mot": 0.0}])
        img = R.render(0.0, renderer.look_at_orbit([0, 0, 0], 30, 15, 12), [0, 0, 0])
    finally:
        looks.LOOKS["atlas_pixel"].clear(); looks.LOOKS["atlas_pixel"].update(L)
    assert {tuple(c) for c in img.reshape(-1, 3)} <= pal


def test_dof_reajusta_a_paleta():
    lut, lev, _ = looks.palette("atlas_hd2d")
    img = lut[INDEX["bg"], np.random.default_rng(0).integers(0, 5, (40, 30))].astype(np.uint8)
    dep = np.full((40, 30), 500.0); out = renderer._dof_palette(img, dep, 30.0, 0.35, lut, lev, None)
    pal = {tuple(c) for i in range(len(lev)) for c in lut[i, :lev[i]]}
    assert {tuple(c) for c in out.reshape(-1, 3)} <= pal


def test_planes_fase_a5_y_escalado_entero():
    for f in ("fase_a5_c1_v2.json", "fase_a5_cs16_v12.json", "fase_a5_arte_A.json", "fase_a5_arte_B.json", "fase_a5_arte_C.json"):
        director.validate(json.loads((PLANS / f).read_text()))
    p = json.loads((PLANS / "fase_a5_arte_B.json").read_text()); assert p["size"] == [180, 320] and p["upscale"] == 6
    bad = dict(p, upscale=9)
    with pytest.raises(director.PlanError):
        director.validate(bad)
    with pytest.raises(director.PlanError):
        director.validate(dict(p, scenes=dict(p["scenes"], CB=dict(p["scenes"]["CB"], render={"layers": 3, "envelope": "no_existe"}))))
