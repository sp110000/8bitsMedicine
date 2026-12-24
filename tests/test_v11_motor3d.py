"""Demostración del motor 3D (banco EP06): la cámara no atraviesa geometría, las vistas son realmente distintas,
la pieza dura 5–10 s y los rótulos se pueden escribir con la fuente aprobada."""
import importlib.util
import json
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial import cKDTree

from studio.molecular import chromatin as C
from studio.render.shot import _interp_keys
from studio.worlds.chromatin_world import ChromatinWorld

ROOT = Path(__file__).resolve().parents[1]
M3D = ROOT / "projects/bysp/motor3d"


def _geom(w, t):
    st = w.state(t); S = np.asarray(w.card["surface_samples_nm"])
    nuc = np.concatenate([c + S @ R.T for R, c in st["poses"]])
    P, _ = C.dna_path(w.card, st["poses"], w.links, peel=st["peel"])
    return cKDTree(nuc), cKDTree(P[:, :3])


def _mundo(spec):
    p = spec["world"]["params"]
    return ChromatinWorld(seed=p["seed"], breathe=p["breathe"])


def test_camara_m4_no_atraviesa_nucleosomas_ni_adn():
    spec = json.loads((M3D / "M4_cromatina.shot.json").read_text()); w = _mundo(spec); keys = spec["camera"]["keys"]
    peor = 1e9
    for t in np.linspace(0, spec["duration"], 15):
        tr, td = _geom(w, float(spec.get("t0", 0.0)) + t)
        e = np.asarray(_interp_keys(keys, t, "eye"), float)
        peor = min(peor, tr.query(e)[0], td.query(e)[0] - 1.0)       # ADN: radio ≈ 1 nm alrededor del eje
    assert peor > 3.0, peor


def test_tres_vistas_mismo_instante_y_distintas():
    sps = [json.loads((M3D / f"V4_{v}.shot.json").read_text()) for v in "ABC"]
    assert len({s["t0"] for s in sps}) == 1 and len({s["world"]["params"]["breathe"] for s in sps}) == 1
    w = _mundo(sps[0]); tr, td = _geom(w, sps[0]["t0"])
    dirs = []
    for s in sps:
        k = s["camera"]["keys"][0]; e, g = np.asarray(k["eye"], float), np.asarray(k["target"], float)
        assert tr.query(e)[0] > 3.0 and td.query(e)[0] > 3.0
        dirs.append((e - g) / np.linalg.norm(e - g))
    for i in range(3):
        for j in range(i + 1, 3):
            assert np.degrees(np.arccos(np.clip(dirs[i] @ dirs[j], -1, 1))) > 60.0


def _entrega():
    spec = importlib.util.spec_from_file_location("motor3d_entrega", ROOT / "scripts/motor3d_entrega.py")
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_demostracion_dura_5_a_10_s_y_rotulos_con_glifos():
    from studio.render.layers import missing_glyphs
    m = _entrega()
    n = sum(b - a for a, b in (s["frames"] for s in m.SEGMENTOS))
    assert 5.0 <= n / m.FPS <= 10.0
    for s in m.SEGMENTOS:
        for tx in [s["titulo"], s["nota"], m.PIE] + [lb["text"] for lb in s["labels"]]:
            assert not missing_glyphs(tx), tx
        assert (ROOT / s["spec"]).exists()
    assert "no aprobada" in m.PIE


@pytest.mark.parametrize("v", "ABC")
def test_vistas_sin_rotulos(v):
    s = json.loads((M3D / f"V4_{v}.shot.json").read_text())
    assert s["labels"] == [] and s["captions"] == [] and s["world"]["type"] == "chromatin_nucleus"
