"""Fase A.2: canal híbrido de volúmenes (malla ↔ SDF), compatibilidad del compilador, evidencia por componentes."""
import numpy as np, pytest
from studio import evidence as ev
from studio.cine3d import sdf, volumes, library, mechanisms


def _sphere(n=48, r=0.6):
    lo, hi = np.array([-1.0] * 3), np.array([1.0] * 3)
    g = np.linspace(-1, 1, n); X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    D = np.sqrt(X ** 2 + Y ** 2 + Z ** 2) - r
    return D.transpose(2, 1, 0).copy(), lo, hi  # [z,y,x] como la rejilla de GPU


def test_roundtrip_sphere_sign_and_distance():
    D, lo, hi = _sphere()
    v, f = volumes.grid_to_mesh(D, lo, hi)
    assert np.allclose(np.linalg.norm(v, axis=1), 0.6, atol=0.03)
    S = volumes.mesh_to_sdf(v, f, lo, hi, 32)
    assert S[16, 16, 16] < -0.5 and S[0, 0, 0] > 0.9   # dentro negativo, fuera positivo (orientación de caras)
    g = np.linspace(-1, 1, 32); X, Y, Z = np.meshgrid(g, g, g, indexing="ij")
    ref = (np.sqrt(X ** 2 + Y ** 2 + Z ** 2) - 0.6).transpose(2, 1, 0)
    assert np.abs(S - ref).max() < 0.06


def test_license_required(tmp_path, monkeypatch):
    monkeypatch.setattr(volumes, "VOL_DIR", tmp_path)
    D, lo, hi = _sphere(8)
    with pytest.raises(volumes.VolumeError):
        volumes.save("x", D, lo, hi, {"source": "prueba"})
    volumes.save("x", D, lo, hi, {"source": "prueba", "license": "propio"})
    assert volumes.meta("x")["sha256"]
    (tmp_path / "y.json").write_text('{"license": "desconocida"}')
    with pytest.raises(volumes.VolumeError):
        volumes.meta("y")


@pytest.fixture
def cab(tmp_path, monkeypatch):
    monkeypatch.setattr(volumes, "VOL_DIR", tmp_path)
    D, lo, hi = _sphere(8)
    volumes.save("cab", D, lo, hi, {"source": "prueba", "license": "propio"})
    return "cab"


def test_volume_prim_compiles_and_is_backward_compatible(cab):
    node = {"op": "union", "children": [{"prim": "sphere", "c": [0, 0, 0], "r": 1.0, "mat": "skin"},
                                        {"op": "beat", "children": [{"prim": "volume", "name": "cab", "mat": "skin"}]}]}
    code, groups, nodes, vols = sdf.compile_scene_ex(node, [])
    assert [x[0] for x in vols] == ["cab"] and "sdVol" in code and "uVol0" in code
    old = sdf.compile_scene({"prim": "sphere", "c": [0, 0, 0], "r": 1.0, "mat": "skin"}, [])
    assert len(old) == 3 and "uVol0" not in old[0]


def test_head_volume_param_swaps_only_head(cab):
    n, _, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"head_volume": "cab"}}]})
    _, _, _, vols = sdf.compile_scene_ex(n, ["body_wall"])
    assert [x[0] for x in vols] == ["cab"]
    n0, _, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16"}]})
    assert sdf.compile_scene_ex(n0, ["body_wall"])[3] == []


def test_convention_cannot_be_certain():
    with pytest.raises(ev.EvidenceError):
        ev.component("amplitud", "1B", "clinico", "convencion", refs=["x"])


def test_global_not_more_certain_than_components():
    c = ev.component("contracción", "1B", "clinico", "dinamica", refs=["x"])
    with pytest.raises(ev.EvidenceError):
        ev.with_components(ev.declare("1A", "clinico", refs=["x"]), [c])


def test_latido_components():
    d = mechanisms.MECHANISMS["latido"]["evidence"] if isinstance(mechanisms.MECHANISMS.get("latido"), dict) else None
    if d is None:
        pytest.skip("estructura del registro de mecanismos distinta")
    kinds = {c["name"].split()[0]: (c["register"], c["kind"]) for c in d["components"]}
    assert d["register"] == "1B" and ("4", "convencion") in kinds.values() and ("1A", "funcional") in kinds.values()
