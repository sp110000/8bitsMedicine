"""V8.1 motor 3D (cine3d), lenguaje de dirección y aceptación de persistencia: pytest -q tests/test_v81.py
Las pruebas que necesitan contexto OpenGL (EGL/llvmpipe o GPU) se saltan si no hay contexto."""
import copy, json, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.cine3d import sdf, library, director, looks
from studio import storage, ops

PLAN = ROOT / "samples/v81_multiescala/plan.json"


def plan():
    return json.loads(PLAN.read_text(encoding="utf-8"))


def _gl():
    try:
        from studio.cine3d.renderer import context
        context(); return True
    except Exception:
        return False


GL = pytest.mark.skipif(not _gl(), reason="sin contexto OpenGL (instala libegl1 / Mesa)")


# ------------------------------------------------------------------ compilador SDF: seguridad
def test_sdf_rejects_unknown_prims_ops_materials():
    with pytest.raises(sdf.SceneError):
        sdf.compile_scene({"prim": "system('rm -rf')", "c": [0, 0, 0], "r": 1}, [])
    with pytest.raises(sdf.SceneError):
        sdf.compile_scene({"op": "exec", "children": []}, [])
    with pytest.raises(Exception):
        sdf.compile_scene({"prim": "sphere", "c": [0, 0, 0], "r": 1, "mat": "material_inventado"}, [])


def test_sdf_numbers_are_formatted_not_injected():
    with pytest.raises(sdf.SceneError):
        sdf._f(float("nan"))
    with pytest.raises(sdf.SceneError):
        sdf._f(1e9)
    with pytest.raises((ValueError, TypeError)):
        sdf._f("1.0); discard; (")
    assert sdf._f(-2) == "(-2.00000)"  # negativos entre paréntesis (bug «p.y--2.0» corregido)


def test_sdf_node_limit():
    many = {"op": "union", "children": [{"prim": "sphere", "c": [i, 0, 0], "r": 1} for i in range(sdf.LIMIT_NODES + 5)]}
    with pytest.raises(sdf.SceneError):
        sdf.compile_scene(many, [])


# ------------------------------------------------------------------ biblioteca
def test_library_covers_scales_and_reports_gaps():
    cat = library.catalog()
    for s in ("molecular", "celular", "histologica", "embrionaria"):
        assert cat["by_scale"][s], s
    assert "organica" in cat["missing_by_scale"]  # honesto: aún no hay órganos
    for n, e in cat["entities"].items():
        assert e["source"] and e["fidelity"], n


def test_compose_unknown_entity_is_missing_capability():
    with pytest.raises(library.LibraryError, match="capacidad faltante"):
        library.compose({"entities": [{"id": "x", "type": "corazon_4_camaras"}]})


def test_asset_import_requires_license_and_safe_name(tmp_path, monkeypatch):
    monkeypatch.setattr(library, "ASSETS_DIR", tmp_path)
    (tmp_path / "ok.json").write_text(json.dumps({"license": "CC0-1.0", "source": "propio", "ellipsoids": [{"c": [0, 0, 0], "r": [1, 1, 1]}]}))
    (tmp_path / "sin.json").write_text(json.dumps({"source": "x", "ellipsoids": [{"c": [0, 0, 0], "r": [1, 1, 1]}]}))
    library.asset({"name": "ok"}, {})
    with pytest.raises(library.LibraryError, match="licencia"):
        library.asset({"name": "sin"}, {})
    with pytest.raises(library.LibraryError):
        library.asset({"name": "../../etc/passwd"}, {})


def test_embryo_has_cut_anchors_for_transverse_section():
    _, A, _ = library.compose({"entities": [{"id": "emb", "type": "embryo_cs13"}]})
    for k in ("cut_neural_tube", "cut_aorta", "cut_mesentery", "cut_gonadal_ridge", "cut_gut"):
        assert f"emb.{k}" in A
    # dorsal → ventral en el corte: tubo neural más lejos del centro del arco que el intestino
    assert np.linalg.norm(A["emb.cut_neural_tube"][:2]) > np.linalg.norm(A["emb.cut_gut"][:2])


# ------------------------------------------------------------------ lenguaje de dirección
def test_sample_plan_valid_and_reports_missing_science():
    P, rep = director.validate(plan())
    assert rep["duration"] == pytest.approx(18.5)
    falta = json.dumps(rep["missing_capabilities"], ensure_ascii=False)
    assert "alantoides" in falta and rep["complete"] is False


def test_plan_rejects_unknown_vocabulary_and_bad_numbers():
    for mut, msg in ((lambda p: p["shots"][0].__setitem__("type", "plano_inventado"), "tipo de plano"),
                     (lambda p: p["shots"][0]["camera"].__setitem__("move", "teletransporte"), "movimiento"),
                     (lambda p: p["shots"][0]["camera"].__setitem__("dist", ["__import__('os')"]), "número"),
                     (lambda p: p["shots"][0].__setitem__("dur", 999), "fuera de"),
                     (lambda p: p["shots"][1].__setitem__("transition_in", {"type": "morph_ia"}), "transición")):
        p = plan(); mut(p)
        with pytest.raises(director.PlanError, match=msg):
            director.validate(p)


def test_missing_mechanism_and_anchor_reported():
    p = plan(); p["shots"][3]["mechanism"]["type"] = "apoptosis_masiva"
    p["shots"][1]["labels"].append({"text": "Riñón", "anchor": "emb.rinon"})
    _, rep = director.validate(p)
    falta = json.dumps(rep["missing_capabilities"], ensure_ascii=False)
    assert "apoptosis_masiva" in falta and "emb.rinon" in falta


def test_camera_projection_matches_center():
    eye, tgt = np.array([0, 0, 100.0]), np.array([0, 0, 0.0])
    x, y = director.project(tgt, eye, tgt, 40, 0.0, np.array([0, 1.0, 0]), 540, 960)
    assert (x, y) == pytest.approx((270, 480))
    # un punto a +y aparece por encima del centro (origen de la imagen arriba)
    assert director.project(np.array([0, 10.0, 0]), eye, tgt, 40, 0.0, np.array([0, 1.0, 0]), 540, 960)[1] < 480


def test_dissolve_keeps_palette():
    a = np.zeros((64, 64, 3), np.uint8); b = np.full((64, 64, 3), 200, np.uint8)
    m = director.dissolve(a, b, 0.5)
    cols = {tuple(c) for c in m.reshape(-1, 3)}
    assert cols <= {(0, 0, 0), (200, 200, 200)} and len(cols) == 2  # tramado, no mezcla de color


# ------------------------------------------------------------------ render real (requiere GL)
@GL
def test_render_embryo_pixel_art_and_depth():
    from studio.cine3d.renderer import Renderer3D
    root, A, _ = library.compose({"entities": [{"id": "emb", "type": "embryo_cs13"}]})
    R = Renderer3D(root, 90, 160, "atlas", ss=1, steps=80)
    img = R.render(0.0, [0, -4, 110], [0, -6, 0], fov=42)
    assert img.shape == (160, 90, 3)
    cols = len({tuple(c) for c in img.reshape(-1, 3)})
    assert 6 < cols <= 96  # paleta controlada
    bg = img[0, 0]; assert (np.abs(img.astype(int) - bg).sum(2) > 30).mean() > 0.2  # el embrión ocupa el cuadro


@GL
def test_director_frame_with_labels():
    p = plan(); p["size"] = [180, 320]
    D = director.Director(p, ss=1)
    img, (i, sid) = D.frame(1.0)
    assert sid == "s1_embrion" and img.shape == (640, 360, 3)


# ------------------------------------------------------------------ persistencia: aceptación honesta
def test_drive_acceptance_never_accepts_local_folder(tmp_path, monkeypatch):
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path))
    r = storage.acceptance("escribir")
    assert r["accepted"] is False and r["criteria"]["montaje_real"] is False
    r2 = storage.acceptance("recuperar")
    assert r2["accepted"] is False


def test_mcp_ops_registered():
    for k in ("get_capabilities_3d", "validate_plan", "preview_plan", "render_plan", "export_mesh", "drive_acceptance"):
        assert k in ops.OPS
    r = ops.call("validate_plan", {"plan": plan()})
    assert r["valid"] and r["missing_capabilities"]
