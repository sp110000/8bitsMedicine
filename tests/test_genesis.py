"""GÉNESIS (BySP Studios): pruebas del módulo studio/genesis. pytest -q tests/test_genesis.py
Las pruebas que necesitan OpenGL se saltan si no hay contexto (como en test_v81.py)."""
import json, math, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.genesis import post, clips, qa

MAN = ROOT / "series/genesis/manifests/phase3_tests.json"
SCENES = ["planet", "landscape", "settlement", "mechanism", "lab"]


def _gl():
    try:
        from studio.cine3d.renderer import context
        context(); return True
    except Exception:
        return False


GL = pytest.mark.skipif(not _gl(), reason="sin contexto OpenGL (instala libegl1 / Mesa)")


def test_manifest_is_complete_and_vertical():
    m = json.loads(MAN.read_text(encoding="utf-8"))
    ids = [s["id"] for s in m["shots"]]
    assert len(ids) == 5 and len(set(ids)) == 5
    assert {s["scene"] for s in m["shots"]} == set(SCENES), "las 5 pruebas deben usar 5 escenas distintas"
    for s in m["shots"]:
        w, h = s.get("internal", [540, 960])
        assert abs(w / h - 9 / 16) < 1e-6, "composición nativa vertical, no recorte"
        assert 6.0 <= s["duration"] <= 10.0
        assert s.get("camera_rationale"), "todo movimiento de cámara debe estar justificado"


def test_catmull_hits_keyframes_and_is_continuous():
    keys = [{"t": 0, "v": [0.0]}, {"t": 1, "v": [1.0]}, {"t": 2, "v": [3.0]}]
    assert clips.catmull(keys, 0)[0] == 0 and clips.catmull(keys, 1)[0] == pytest.approx(1)
    a, b = clips.catmull(keys, 1 - 1e-4)[0], clips.catmull(keys, 1 + 1e-4)[0]
    assert abs(a - b) < 1e-2


def test_aces_monotonic_and_bounded():
    x = np.linspace(0, 50, 1000, dtype=np.float32)
    y = post.aces(x)
    assert y.min() >= 0 and y.max() <= 1 and np.all(np.diff(y) >= -1e-7)


def test_dof_keeps_focus_plane_sharp():
    rng = np.random.default_rng(0)
    img = rng.random((64, 36, 3)).astype(np.float32)
    depth = np.full((64, 36), 5.0, np.float32)
    out = post.dof(img, depth, focus=5.0, aperture=0.5)
    assert np.allclose(out, img, atol=1e-5)


def test_gear_ratio_in_shader_matches_kinematics():
    """El shader D debe declarar ω2 = −ω1·N1/N2 con N1=24, N2=40 y un desfase de medio paso."""
    src = (ROOT / "studio/genesis/shaders/mechanism.glsl").read_text()
    assert "N1=24.0, N2=40.0" in src and "-a1*N1/N2+PI/N2" in src
    r1, r2 = 0.25 * 24 / 2, 0.25 * 40 / 2
    assert "r1+r2" in src and r1 + r2 == pytest.approx(8.0)


def test_lab_inverse_kinematics_reaches_targets():
    """Réplica en Python de la cinemática inversa del shader E: el efector alcanza el objetivo."""
    L1, L2 = 0.55, 0.45
    for d in [(0.5, 0.1), (0.3, -0.2), (0.7, 0.05)]:
        rh, dy = d; dist = math.hypot(rh, dy)
        c2 = (dist ** 2 - L1 ** 2 - L2 ** 2) / (2 * L1 * L2); q2 = -math.acos(max(-1, min(1, c2)))
        q1 = math.atan2(dy, rh) - math.atan2(L2 * math.sin(q2), L1 + L2 * math.cos(q2))
        x = L1 * math.cos(q1) + L2 * math.cos(q1 + q2); y = L1 * math.sin(q1) + L2 * math.sin(q1 + q2)
        assert x == pytest.approx(rh, abs=1e-9) and y == pytest.approx(dy, abs=1e-9)


def test_originality_thresholds_distinguish_identical_from_different():
    rng = np.random.default_rng(1)
    a = (rng.random((480, 270, 3)) * 255).astype(np.uint8)
    b = np.zeros_like(a); b[:240] = 200
    sig = lambda im: {"hashes": [qa.dhash(im)], "hist": np.ones(48) / 48, "edges": np.asarray(im[::10, ::10, 0], np.float32)}
    same = qa.compare(sig(a), sig(a.copy()))
    assert qa.is_same_shot(same)
    diff = qa.compare(sig(a), sig(b))
    assert not qa.is_same_shot(diff)
    regraded = {**same, "hist_bhattacharyya": 0.6}
    assert qa.is_same_shot(regraded), "cambiar sólo el color no crea un plano nuevo"


@GL
@pytest.mark.parametrize("scene", SCENES)
def test_every_scene_compiles_and_is_finite_and_not_black(scene):
    from studio.genesis.render import SceneRenderer
    r = SceneRenderer(scene, 54, 96)
    m = json.loads(MAN.read_text(encoding="utf-8"))
    shot = next(s for s in m["shots"] if s["scene"] == scene)
    eye, tgt, fov, roll = clips.camera_at(shot, 1.0)
    f = r.render(1.0 + shot.get("time_offset", 0), eye, tgt, fov, roll)
    rgb = post.finish(f, shot.get("look", {}), 108, 192)
    assert rgb.shape == (192, 108, 3)
    assert rgb.mean() > 8, "la escena no puede salir negra"


@GL
def test_render_is_deterministic():
    from studio.genesis.render import SceneRenderer
    r = SceneRenderer("planet", 54, 96)
    a = r.render(0.0, (2.2, 1.0, 4.6), (0, -0.35, 0), 32, -0.1)
    b = r.render(0.0, (2.2, 1.0, 4.6), (0, -0.35, 0), 32, -0.1)
    assert np.array_equal(a, b), "P01 debe ser reproducible bit a bit (cierre circular de EP29)"
