"""Fase A.4: multicapa opt-in (C-1), corte local, revelación selectiva, signo por paridad, superficie/volumen corporal."""
import copy, json
import numpy as np, pytest
from studio.cine3d import sdf, volumes, library, renderer, director
from studio.cine3d.looks import INDEX, NAMES


def _c1_scene():
    return library.compose({"entities": [{"id": "c", "type": "cell_population", "params": {"group": "c1", "kind": "pgc_c1", "max": 1}}]})[0]


def test_default_shader_unchanged_and_multicapa_opt_in():
    root = _c1_scene(); trans = sorted(renderer.SEE_THROUGH)
    c0 = sdf.compile_scene_ex(root, trans)[0]; c1 = sdf.compile_scene_ex(root, trans, multicapa=True)[0]
    assert "MULTICAPA" not in c0 and "gPeel" not in c0
    assert c1.startswith("#define MULTICAPA") and "gPeel<2" in c1
    assert "uInner" in renderer.FRAG_MULTI and "uInner" not in renderer.FRAG and "uCutS" not in renderer.FRAG


def test_new_materials_appended_at_end():
    # los índices anteriores no cambian (paletas e imágenes doradas)
    assert NAMES[38:40] == ["c1_citoplasma", "c1_nucleoplasma"]  # A.5 añade más materiales DESPUÉS
    assert set(renderer.MULTI_INNER.values()) <= set(INDEX)


def _render(**kw):
    R = renderer.Renderer3D(_c1_scene(), 90, 160, "neutro", ss=1, **kw)
    R.set_instances("c1", [{"pos": [0, 0, 0], "r": 6.0, "dir": [1, 0, 0.2], "phase": 1.3, "mot": 0.0}])
    eye = renderer.look_at_orbit([0, 0, 0], 34, 15, 12)
    return R, eye


def test_multicapa_reveals_nucleolus_and_no_background_inside_cell():
    R, eye = _render()
    R.render(0.4, eye, [0, 0, 0]); m0 = R.last["mat"].copy()
    R3, _ = _render(layers=3, trans_override=renderer.MULTI_TRANS)
    R3.render(0.4, eye, [0, 0, 0]); m3 = R3.last["mat"]
    assert (m0 == INDEX["nucleolus_peach"]).sum() == 0          # v1.1: el nucléolo queda oculto
    assert (m3 == INDEX["nucleolus_peach"]).sum() > 5           # multicapa: visible
    assert (m3 == INDEX["pgc_peach_nucleus"]).sum() + (m3 == INDEX["c1_nucleoplasma"]).sum() > 20
    # dentro de la silueta celular no aparece el fondo
    cell = m3 != INDEX["bg"]; ys, xs = np.nonzero(cell); cy, cx = int(ys.mean()), int(xs.mean())
    assert m3[cy - 3:cy + 4, cx - 3:cx + 4].min() != INDEX["bg"]


def test_cut_section_materials_and_focus():
    R, eye = _render(layers=3, trans_override=renderer.MULTI_TRANS)
    R.render(0.4, eye, [0, 0, 0], cut=[0, 0, 1, 0.0, 0, 0, 0, 7.2]); m = R.last["mat"]
    assert (m == INDEX["c1_citoplasma"]).sum() > 20 and (m == INDEX["c1_nucleoplasma"]).sum() > 10
    Rf, _ = _render(layers=3, trans_override=renderer.MULTI_TRANS, focus="nucleolus_peach")
    Rf.render(0.4, eye, [0, 0, 0]); assert (Rf.last["mat"] == INDEX["nucleolus_peach"]).sum() > 5


def test_director_render_options_validated():
    P = json.load(open("plans/cine3d_fase_a/fase_a4_c1_multicapa.json"))
    director.validate(copy.deepcopy(P))
    bad = copy.deepcopy(P); bad["scenes"]["B"]["render"]["focus"] = "no_existe"
    with pytest.raises(director.PlanError):
        director.validate(bad)
    bad = copy.deepcopy(P); bad["scenes"]["B"]["render"]["capas"] = 3
    with pytest.raises(director.PlanError):
        director.validate(bad)


def test_parity_sign_matches_pseudonormal_on_closed_mesh():
    n = 40; lo, hi = np.array([-1.0] * 3), np.array([1.0] * 3); g = np.linspace(-1, 1, 48)
    X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    D = np.minimum(np.sqrt((X - 0.3) ** 2 + Y ** 2 + Z ** 2) - 0.4, np.sqrt(X ** 2 + (Y + 0.3) ** 2) - 0.15 + np.maximum(np.abs(Z) - 0.7, 0))
    v, f = volumes.grid_to_mesh(D.transpose(2, 1, 0).copy(), lo, hi)
    S = volumes.mesh_to_sdf(v, f, lo, hi, n, sign="paridad")
    gg = np.linspace(-1, 1, n); X, Y, Z = np.meshgrid(gg, gg, gg, indexing="ij")
    ref = np.minimum(np.sqrt((X - 0.3) ** 2 + Y ** 2 + Z ** 2) - 0.4, np.sqrt(X ** 2 + (Y + 0.3) ** 2) - 0.15 + np.maximum(np.abs(Z) - 0.7, 0)).transpose(2, 1, 0)
    bad = (S < 0) != (ref < 0)
    assert bad.sum() < 30 and (not bad.any() or np.abs(ref[bad]).max() < 0.02)


def test_surface_only_and_body_volume(tmp_path, monkeypatch):
    monkeypatch.setattr(volumes, "VOL_DIR", tmp_path)
    volumes.save("cuerpo", np.ones((8, 8, 8), np.float32), [-1] * 3, [1] * 3, {"source": "prueba", "license": "CC-BY-4.0"})
    n, _, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"body_volume": "cuerpo"}}]})
    assert [x[0] for x in sdf.compile_scene_ex(n, [])[3]] == ["cuerpo"]
    s, A, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"surface_only": True}}]})
    assert "e.head" in A and sdf.compile_scene_ex(s, [])[2] < sdf.compile_scene_ex(library.compose({"entities": [{"id": "e", "type": "embryo_cs16"}]})[0], [])[2]


def test_nih_provenance_record():
    rec = json.load(open("data/externos/nih3d_3DPX-016953/PROCEDENCIA.json"))
    assert rec["licencia"]["identificador"] == "CC-BY-4.0" and len(rec["archivo"]["sha256"]) == 64
    assert rec["archivo"]["md5"] == rec["archivo"]["etag_publicado"]


def test_signo_devanado_cascaras_solapadas():
    """El número de devanado trata como interior el solape de dos cáscaras (autointersección); la paridad no."""
    import numpy as np
    from studio.cine3d import volumes as V
    lo, hi = np.array([-1.] * 3), np.array([1.] * 3); g = np.linspace(-1, 1, 48); X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    s1 = (np.sqrt((X - .15) ** 2 + Y ** 2 + Z ** 2) - .45).transpose(2, 1, 0).copy(); s2 = (np.sqrt((X + .2) ** 2 + Y ** 2 + Z ** 2) - .45).transpose(2, 1, 0).copy()
    v1, f1 = V.grid_to_mesh(s1, lo, hi); v2, f2 = V.grid_to_mesh(s2, lo, hi)
    v = np.vstack([v1, v2]); f = np.vstack([f1, f2 + len(v1)])
    g = np.linspace(-1, 1, 40); X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    ref = np.minimum(np.sqrt((X - .15) ** 2 + Y ** 2 + Z ** 2) - .45, np.sqrt((X + .2) ** 2 + Y ** 2 + Z ** 2) - .45).transpose(2, 1, 0)
    err = {sg: int(((V.mesh_to_sdf(v, f, lo, hi, 40, sign=sg, exact=True) < 0) != (ref < 0))[np.abs(ref) > .06].sum()) for sg in ("paridad", "devanado")}
    assert err["devanado"] < err["paridad"] / 10
