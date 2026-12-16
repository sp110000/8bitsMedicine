"""Iteración 2 del motor 3D (respuesta del director, 16-12-2026): célula orgánica v2, red de matriz horneada, gel,
control de oclusión de rótulos, contorno ilustrativo, perfiles moleculares y verificación de estructuras.
Sin GL: comprueban geometría, datos y validaciones."""
import json
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_red_de_matriz_conectada_y_periodica():
    from studio.render.ecm_bake import bake
    G, meta = bake(tile=4.0, n=32, spacing=1.0, keep=0.7, wave=0.2, r=(0.03, 0.05), node_boost=1.4, seed=2)
    assert G.shape == (32, 32, 32, 2) and meta["fibrillas"] > 10
    d = np.sqrt(G[..., 0].astype(np.float32)); rad = G[..., 1].astype(np.float32)
    assert (d < rad).mean() > 0.001                                  # hay fibrillas dentro de la tesela
    assert 0.03 <= rad.min() and rad.max() <= 0.05 * (1 + 2 * 0.4) + 1e-3   # radios declarados (+ engrosamiento en los dos nodos)
    # periodicidad: la distancia en la cara x = 0 y en la cara x = n−1 son vecinas (sin costura)
    assert np.abs(d[:, :, 0] - d[:, :, -1]).mean() < 0.2


def test_celula_organica_v2_estado_y_anclas():
    from studio.worlds.tissue_organic import BLEB, FILO, TissueOrganicWorld
    w = TissueOrganicWorld(seed=3)
    for t in (0.0, 1.3, 2.7, 5.9):
        st = w.state(t)
        assert len(st["filo"]) == len(FILO) and len(st["blebs"]) == len(BLEB)
        for a, ra, b, rb in st["filo"]:
            assert 1.0 < np.linalg.norm(b - a) < 4.0 and ra > rb > 0     # filopodio: cono fino que se extiende/retrae
        assert all(0.0 <= r <= 1.2 for _, r in st["blebs"])            # ampollas que brotan y se reabsorben
        A = w.anchors(st)
        assert {"cgp", "nucleo", "filopodio", "ampolla"} <= set(A)
    sc = w.scene(); cell = sc["children"][3]
    assert cell["prim"] == "organic_cell" and cell["mat"] == "pgc_peach"
    assert sc["children"][2]["fiber"]["kind"] == "mesh"


def test_celula_organica_rechaza_medio_fuera_de_rango():
    from studio.render.cell_glsl import _medium
    from studio.render.tissue_glsl import TissueError
    assert "{SIG_N}" in _medium({})
    with pytest.raises(TissueError):
        _medium({"nuc": [0.5, 1.4, 0.2, 0.2]})


def test_control_de_oclusion_de_rotulos(tmp_path):
    from studio.cine3d.looks import INDEX
    from studio.render.layers import _visible
    dep = np.full((48, 27), 20.0, np.float16); mat = np.full((48, 27), INDEX["mesen_cell"], np.float16)
    mat[20:28, 10:18] = INDEX["pgc_peach"]; dep[20:28, 10:18] = 30.0
    f = tmp_path / "a00000.npz"; np.savez_compressed(f, depth=dep, mat=mat)
    W, H = 108, 192
    centro = (14 * 4, 24 * 4)                                    # píxel del ancla en la imagen completa (¼ en el AOV)
    assert _visible({"mat": ["pgc_peach"]}, centro, W, H, f, 31.0)
    assert not _visible({"mat": ["pgc_peach"]}, (2 * 4, 2 * 4), W, H, f, 31.0)
    assert not _visible({}, (2 * 4, 2 * 4), W, H, f, 40.0)       # algo a 20 delante de un ancla a 40 (r = 10)
    assert _visible({}, centro, W, H, tmp_path / "no_existe.npz", 40.0)


def test_contorno_ilustrativo_en_bordes_de_material():
    from studio.render.post import _outline
    mat = np.zeros((40, 40), np.float32); mat[:, 20:] = 3
    a = {"mat": mat, "depth": np.full((40, 40), 10.0, np.float32), "hit": np.ones((40, 40), np.float32),
         "rgb": np.zeros((40, 40, 3), np.float32)}
    k = _outline(a, 0.9)
    assert k[:, 19:21].min() < 0.5 and k[:, :10].min() > 0.99


def test_perfiles_moleculares_mismas_coordenadas():
    from studio import worlds
    from studio.worlds.molecular_profiles import PERFILES
    cards = {}
    for p, pf in PERFILES.items():
        w = worlds.build("perfiles_moleculares", {"perfil": p})
        node = w.scene()["children"][0]
        assert node["prim"] == "mvol" and len(node["mats"]) >= 5
        cards[p] = json.loads((ROOT / "data/molecular" / f"{pf['asset']}.json").read_text())
    for c in cards.values():                                       # mismo PDB, misma masa y volumen físico
        assert c["source"]["id"] == "1KX5"
        assert c["bake"]["mass_da"] == cards["superficie"]["bake"]["mass_da"]
        assert abs(c["bake"]["volume_nm3"] - c["bake"]["target_volume_nm3"]) / c["bake"]["target_volume_nm3"] < 0.02
    assert cards["atomico"]["recipe"]["labels"] == "elementos"
    with pytest.raises(ValueError):
        worlds.build("perfiles_moleculares", {"perfil": "inventado"})


def test_verificacion_de_estructuras_registrada():
    v = json.loads((ROOT / "data/molecular/verificacion_estructuras.json").read_text())
    by = {(c["pdb"], c["cadena"]): c for c in v["cadenas"]}
    assert by[("4HNA", "A")]["organismo_estructura"].lower().startswith("ovis aries")
    assert by[("4HNA", "K")]["humana"] is True
    assert by[("1KX5", "A")]["organismo_estructura"].lower().startswith("xenopus")
    for c in v["cadenas"]:
        assert c["ortologo_humano"]["identidad_pct"] >= 90.0 and c["reconstruido_o_simplificado"]


def test_alineamiento_local_identidad():
    from studio.molecular.verify import local_identity
    i, cols, cov = local_identity("MKTAYIAKQR", "GGMKTAYIAKQRGG")
    assert i == 1.0 and cols == 10 and cov == 1.0
    i2, _, _ = local_identity("MKTAYIAKQR", "MKTAYLAKQR")
    assert 0.85 <= i2 < 1.0


def test_esquema_acepta_gel_y_celula_volumetrica():
    from studio.production import manifest
    for f in ("tejido3d/A2_organica", "transicion/T1_tejido_membrana", "transicion/T2_membrana_nucleo"):
        spec = json.loads((ROOT / "projects/bysp" / f"{f}.shot.json").read_text())
        assert manifest.validate(spec, "bysp.shot/1") == []
    spec = json.loads((ROOT / "projects/bysp/tejido3d/A2_organica.shot.json").read_text())
    spec["env"]["gel"]["density"] = 3.0
    assert manifest.validate(spec, "bysp.shot/1")
