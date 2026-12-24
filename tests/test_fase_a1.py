"""Fase A.1: embrión maestro CS16 v1.1, looks neutro/atlas_v2, rótulos v2, C-1, compatibilidad."""
import copy, json
from pathlib import Path
import numpy as np
from studio.cine3d import library, sdf, looks, mechanisms, director
from studio.cine3d.masters import embryo_cs16 as M


def test_v10_preserved_and_v11_default():
    assert "embryo_cs16_v1_0" in library.ENTITIES and library.ENTITIES["embryo_cs16"]["version"] == M.VERSION == "1.1"
    n10, A10, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16_v1_0"}]})
    n11, A11, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16"}]})
    assert json.dumps(n10, default=str) != json.dumps(n11, default=str)
    assert abs(A11["e.mm_per_unit"] * A11["e.greatest_length_units"] - 10.0) < 1e-6
    _, _, nodes = sdf.compile_scene(n11, ["body_wall"]); assert nodes <= sdf.LIMIT_NODES
    for a in M.ANCHORS:
        assert f"e.{a}" in A11, a


def test_heart_not_exposed_and_window():
    def mats(n, acc):
        if isinstance(n, dict):
            if "mat" in n: acc.add(n["mat"])
            for c in n.get("children", []): mats(c, acc)
        return acc
    n, _, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16"}]})
    w, _, _ = library.compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": {"heart_window": True}}]})
    assert "body_wall" not in mats(n, set()) and "body_wall" in mats(w, set())
    # el corazón no está dentro de `nest` (allí sólo asignaría material y no se vería por la ventana)
    top = n["children"][0]["children"]
    assert any(c.get("mat") == "myocardium" for c in top if c.get("op") != "nest")


def test_atlas_look_unchanged_and_new_looks():
    a = looks.LOOKS["atlas"]
    assert a["key"] == [-0.55, 0.7, 0.45] and a["fill"] == [0.6, -0.2, 0.5] and not a.get("dither") and not a.get("camera_key")
    assert looks.LOOKS["neutro"]["camera_key"] and looks.LOOKS["atlas_v2"]["dither"]


def test_layout_labels_no_overlap():
    items = [(f"Rótulo {i}", (300 + (i % 2) * 8, 600 + i * 6)) for i in range(8)]
    out = director.layout_labels(items, 1080, 1920, lambda t: 14 * len(t), 40)
    boxes = [b for _, _, b, _ in out if b]
    assert len(boxes) >= 6
    for i, a in enumerate(boxes):
        assert 0 <= a[0] and a[2] <= 1080
        for b in boxes[i + 1:]:
            assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1]
    for txt, anc, b, end in out:  # la línea nace exactamente en el ancla
        assert anc in [p for _, p in items]


def test_c1_kind_and_evidence_by():
    code, _, _ = sdf.compile_scene({"op": "instances", "group": "c1", "kind": "pgc_c1", "max": 1, "mat": "pgc_peach", "mat2": "pgc_peach_nucleus"}, [])
    assert "kind==8" in code and f"{looks.INDEX['nucleolus_peach']}.0" in code
    m = mechanisms.MECHANISMS["celula_c1"]
    assert m["evidence_by"]["reposo"]["register"] == "1A" and m["evidence"]["register"] == "4"
    r = mechanisms.celula_c1({"estado": "migracion"}, 1.0, {"c1"})["c1"][0]; assert r["mot"] == 1.0
    plan = json.loads((Path(__file__).parent.parent / "plans/cine3d_fase_a/fase_a1_validacion_cs16_v1_1.json").read_text())
    director.validate(copy.deepcopy(plan))
    bad = copy.deepcopy(plan)
    s = next(x for x in bad["shots"] if x["id"] == "N_c1_migracion"); s["evidence"]["register"] = "1A"
    try:
        director.validate(bad); assert False, "debía rechazar 1A en migración"
    except director.PlanError:
        pass
