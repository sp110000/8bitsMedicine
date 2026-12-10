"""Pruebas V7: grafo, MKR, compilador, migración, límites de seguridad, determinismo.
    pytest -q tests/test_v7.py
"""
import copy, json, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.engine import dsl
from studio.knowledge.graph import Graph
from studio.knowledge import mkr
from studio.knowledge.compiler import compile_mkr, CompileError
from studio.bioscene import estimate_timeline

EP02 = ROOT / "projects/mkr/embriologia_ep02_teoria_cromosomica.mkr.json"
EP01 = ROOT / "projects/embriologia_ep01_cgp.bioscene.json"


def _doc():
    return json.loads(EP02.read_text(encoding="utf-8"))


def test_graph_valid_and_ids_persistent():
    G = Graph.load()
    assert G.validate() == []
    assert all(k.startswith("8bm:") for k in G.entities)


def test_mkr_valid_and_science_report():
    d = _doc()
    assert mkr.validate(d, Graph.load()) == []
    rep = mkr.science_report(d)
    assert not rep.get("errors")


def test_mkr_rejects_unknown_claim_reference():
    d = _doc(); d["mechanism"][0]["claims"] = ["no_existe"]
    assert mkr.validate(d, Graph.load())


def test_compile_produces_valid_bioscene2():
    bs = compile_mkr(_doc(), log=lambda *a: None)
    assert bs["bioscene"] == "2.0" if "bioscene" in bs else True
    assert dsl.validate(bs) == []
    assert len(bs["scenes"]) == len(_doc()["mechanism"])


def test_compile_is_deterministic():
    a = compile_mkr(_doc(), log=lambda *a: None); b = compile_mkr(_doc(), log=lambda *a: None)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)


def test_invalid_mkr_does_not_compile():
    d = _doc(); del d["mechanism"]
    with pytest.raises(CompileError):
        compile_mkr(d, log=lambda *a: None)


def test_migration_v01_to_v2_keeps_ep01_valid():
    raw = json.loads(EP01.read_text(encoding="utf-8"))
    m = dsl.migrate(copy.deepcopy(raw))
    assert dsl.validate(m) == []


@pytest.mark.parametrize("bad", [{"exec": "rm -rf /"}, {"command": "ls"}, {"script": "x"}, {"file": "/etc/passwd"}])
def test_forbidden_keys_rejected(bad):
    raw = dsl.migrate(json.loads(EP01.read_text(encoding="utf-8")))
    raw["scenes"][0].update(bad)
    assert dsl.validate(raw), f"clave peligrosa aceptada: {bad}"


def test_render_deterministic_ep02_frame():
    from studio.engine.render import Episode
    bs = compile_mkr(_doc(), log=lambda *a: None)
    tl = estimate_timeline(bs)
    a = np.asarray(Episode(bs, tl).world(20.0)[0]); b = np.asarray(Episode(bs, tl).world(20.0)[0])
    assert (a == b).all()
