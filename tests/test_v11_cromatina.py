"""Cromatina 3D: nucleosoma de PDB 1KX5, ADN B procedimental continuo y mundo chromatin_nucleus. Comprobaciones
geométricas y de compilación sin GPU (el activo .npz se reconstruye desde RCSB si falta en la caché)."""
import math

import numpy as np
import pytest

from studio import worlds
from studio.molecular import chromatin as C
from studio.molecular.surface import card as _card
from studio.render import dna_glsl as DNA
from studio.render.scenegen import compile_v11


@pytest.fixture(scope="module")
def card():
    return _card("nucleosome_1kx5")


def test_parametros_adn_b_y_medidas_del_cristal(card):
    assert C.TWIST == pytest.approx(2 * math.pi / 10.5) and C.RISE == pytest.approx(0.334)
    m = card["dna_model"]
    assert m["core_bp"] == 62 and 0.9 < m["phosphate_radius_nm"] < 1.0
    ax = np.asarray(card["dna_axis_local_nm"])
    assert ax.shape == (147, 3)
    r = np.linalg.norm(ax[:, :2], axis=1)
    assert 3.9 < np.median(r) < 4.5                       # radio del superhélice medido (≈ 4,2 nm)
    ph = np.asarray(card["dna_phase_rad"])
    assert np.all(np.diff(ph) >= 0)                        # hélice dextrógira: la fase crece con el índice de pb
    assert 30 < math.degrees(np.median(np.diff(ph))) < 38


def test_procedencia_del_activo(card):
    s = card["source"]
    assert s["id"] == "1KX5" and len(s["file_sha256"]) == 64 and s["license"]
    n = card["label_names"]
    assert len(n) == 6 and "H3" in n[0] and "H4" in n[1] and "H2A" in n[2] and "H2B" in n[3] and "ADN" in n[4] and "bases" in n[5]


def test_fibra_sin_choques(card):
    poses, links = C.layout(card, n=12, seed=4)
    P = np.array([c for _, c in poses])
    d = np.linalg.norm(P[:, None] - P[None], axis=2) + np.eye(len(P)) * 1e3
    assert d.min() >= 11.0                                  # partículas de ≈ 11 nm de diámetro sin solaparse
    assert all(25 <= b <= 50 for b in links)                # conectores de la fibra irregular (ChromEMT)


def test_adn_continuo_y_fase_coherente(card):
    poses, links = C.layout(card, n=12, seed=4)
    P, U = C.dna_path(card, poses, links)
    ok = U[:-1, 3] > 0.5
    seg = np.linalg.norm(np.diff(P[:, :3], axis=0), axis=1)[ok]
    # tramos cortos y sin puntos repetidos (en el conector, cuerdas de ≤ 2,8 nm sobre una curva suave: flecha < 0,1 nm)
    assert seg.max() < 2.8 and seg.min() > 0.05
    # fase por longitud de arco ≈ giro B (la corrección en el conector reparte el desajuste)
    rate = np.diff(P[:, 3])[ok] / seg
    assert np.median(rate) == pytest.approx(C.OMEGA, rel=0.08)
    u = U[:, :3][U[:, 3] > 0.5]
    assert np.allclose(np.linalg.norm(u, axis=1), 1.0, atol=1e-3)


def test_respiracion_solo_mueve_el_extremo_del_nucleosoma_marcado(card):
    poses, links = C.layout(card, n=12, seed=4)
    P0, _ = C.dna_path(card, poses, links)
    P1, _ = C.dna_path(card, poses, links, peel={5: 1.0})
    moved = np.where(np.linalg.norm(P1[:, :3] - P0[:, :3], axis=1) > 1e-6)[0]
    assert len(moved) > 0
    assert np.linalg.norm(P1[moved, :3] - P0[moved, :3], axis=1).max() > 1.0   # despegue visible (> 1 nm)
    # los puntos que se mueven pertenecen a un único conector (el que sale del nucleosoma 5)
    assert moved.max() - moved.min() < 40


def test_mundo_registrado_compila_con_etiquetas_suavizadas():
    w = worlds.build("chromatin_nucleus", {})
    info = worlds.get("chromatin_nucleus")
    assert "render/dna_glsl.py" in info["sources"] and "molecular/chromatin.py" in info["sources"]
    code, g = compile_v11(w.scene(), [], organico=True)
    assert "sdDNA0" in code and "uDNAP0" in code and "mvLab8" in code and "uML0a" in code and "uML0b" in code
    assert g.mv_labels.get("nucleosome_1kx5") == 6
    assert len(g.rig) == 12


def test_estado_y_aplicacion(card):
    w = worlds.build("chromatin_nucleus", {})

    class Rec:
        def __init__(self): self.rig, self.arr = {}, {}
        def set_rigid(self, k, M): self.rig[k] = np.asarray(M)
        def set_array(self, n, a): self.arr[n] = np.asarray(a)

    r = Rec(); w.apply(r, w.state(2.0))
    assert len(r.rig) == 12 and {"uDNAP0", "uDNAU0", "uDNAC0"} <= set(r.arr)
    assert r.arr["uDNAP0"].shape == (w.n_pts, 4)
    # fluctuación térmica acotada (≤ amp_deg, ≤ amp_nm)
    s0, s1 = w.state(0.0), w.state(1.7)
    for (R0, c0), (R1, c1) in zip(s0["poses"], s1["poses"]):
        assert np.linalg.norm(c1 - c0) <= 2 * 0.6 + 1e-6
        ang = math.degrees(math.acos(np.clip((np.trace(R0.T @ R1) - 1) / 2, -1, 1)))
        assert ang <= 2 * 5.0 + 1e-6
    # la respiración llega a w = 1 y vuelve
    ws = [w.state(t)["peel"].get(5, 0.0) for t in np.linspace(0, 6, 61)]
    assert max(ws) > 0.99 and ws[0] == 0.0


def test_dna_path_rechaza_parametros_invalidos():
    class G:
        dna_slots = {}; dna = []; crowd = False
    with pytest.raises(ValueError):
        DNA.emit(G(), {"slot": 5}, lambda m: "0.0")
    with pytest.raises(ValueError):
        DNA.arrays(np.zeros((300, 4)), np.zeros((300, 4)), 256, 8)
