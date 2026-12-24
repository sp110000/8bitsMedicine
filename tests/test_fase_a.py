"""Fase A: material durazno, evidencia, embryo_cs16, latido. Compatibilidad hacia atrás."""
import copy, json
from pathlib import Path
import numpy as np
import pytest
from studio import evidence
from studio.cine3d import looks, library, sdf, mechanisms, director

OLD_ORDER = ["bg", "chorion", "amnion", "skin", "neural", "somite", "heart", "yolk", "vessel", "endothelium", "ecm", "blood",
             "gut", "mesenchyme", "mesen_cell", "epithelium", "ridge", "pgc", "pgc_nucleus", "nucleolus", "notochord",
             "coelom", "lipid_head", "lipid_tail", "kit", "kinase", "scf", "phosphate", "signal"]


def test_material_indices_unchanged():
    for i, n in enumerate(OLD_ORDER):
        assert looks.INDEX[n] == i
    assert looks.BASE["pgc"][0][0] == [6, 38, 42]  # el verde azulado original no cambia
    assert looks.BASE["myocardium"][2] == 0.0 and "pgc_peach" in looks.INDEX


def test_cell_population_material():
    n, _ = library.cell_population({"group": "g", "kind": "pgc"}, {})
    assert n["mat"] == "pgc"
    n, _ = library.cell_population({"group": "g", "kind": "pgc", "material": "pgc_peach", "material2": "pgc_peach_nucleus"}, {})
    assert n["mat"] == "pgc_peach"
    with pytest.raises(library.LibraryError):
        library.cell_population({"group": "g", "material": "heart"}, {})


def test_evidence_rules():
    with pytest.raises(evidence.EvidenceError):
        evidence.declare("2", "experimental", refs=["x"])  # falta especie y sistema
    with pytest.raises(evidence.EvidenceError):
        evidence.declare("1A", "embrionario")  # sin referencia
    d = evidence.declare("1B", "clinico", refs=["r"])
    shot = {"evidence": {"register": "1A", "domain": "embrionario", "refs": ["r"]}}
    assert any("sobrecerteza" in e for e in evidence.check_shot(shot, d))
    assert evidence.check_shot({"evidence": {"register": "4", "domain": "estructural", "refs": ["r"]}}, d) == []
    assert evidence.check_shot({"mechanism": {"params": {"time_scale": 0.25}}}, d)  # cámara lenta sin rótulo
    assert evidence.check_shot({}, d, required=True)
    assert evidence.badge(d).startswith("1B")


def test_all_mechanisms_declare_evidence():
    for k, m in mechanisms.MECHANISMS.items():
        assert "evidence" in m, k


def test_cs16_entity():
    n, A, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16"}]})
    _, _, nodes = sdf.compile_scene(n, [])
    assert nodes <= sdf.LIMIT_NODES
    assert abs(A["e.mm_per_unit"] * A["e.greatest_length_units"] - 10.0) < 1e-6
    for a in ("heart", "hand_plate", "foot_plate", "gonadal_ridge_l", "cut_trunk", "eye"):
        assert f"e.{a}" in A
    n13, _, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs13"}]})
    assert json.dumps(n13, default=str) != json.dumps(n, default=str)  # no es CS13 escalado


def test_beat_op():
    code, _, _ = sdf.compile_scene({"op": "beat", "bpm": 150, "children": [{"prim": "sphere", "r": 1, "mat": "myocardium"}]}, [])
    assert "uTime*2.5" in code
    with pytest.raises(sdf.SceneError):
        sdf.compile_scene({"op": "beat", "bpm": 500, "children": [{"prim": "sphere", "r": 1}]}, [])


def test_latido_sync():
    w = [mechanisms.beat_wave(t, 150) for t in np.arange(0, 0.4, 0.01)]
    assert max(w) > 0.9 and w[0] < 0.05
    assert abs(mechanisms.beat_wave(0.03, 150) - mechanisms.beat_wave(0.43, 150)) < 1e-9  # período 0,4 s
    p = {"vessel": [[0, 0, 0], [10, 0, 0]], "n_rbc": 1, "bpm": 150, "flow": 0.5, "spread": 0}
    xs = [mechanisms.latido(p, t, {"rbc"})["rbc"][0]["pos"][0] for t in np.arange(0, 0.41, 0.02)]
    d = np.diff(xs); d = d[d > -5]
    assert d[:3].mean() > 2 * d[-5:].mean()  # avanza más en sístole que en diástole


def test_plan_validation_and_compat():
    plan = json.loads((Path(__file__).parent.parent / "plans/cine3d_fase_a/fase_a_validacion_cs16.json").read_text())
    director.validate(copy.deepcopy(plan))
    bad = copy.deepcopy(plan); bad["shots"][6]["evidence"]["register"] = "1A"
    with pytest.raises(director.PlanError):
        director.validate(bad)
    old = {"engine": "cine3d", "scenes": {"s": {"entities": [{"id": "e", "type": "embryo_cs13"}]}},
           "shots": [{"id": "a", "scene": "s", "dur": 1, "scale_bar": "1 mm"}]}
    director.validate(copy.deepcopy(old))  # un plan antiguo sigue siendo válido sin `evidence`
