"""V11 · núcleo de producción: manifiestos, compilador, cola persistente, caché por contenido, presupuesto.
Pruebas rápidas sin GPU/GL (no renderizan)."""
import copy
import json
import time

import pytest

from studio.production import budget, cas, compiler, manifest
from studio.production.jobs import JobStore

EP = "projects/bysp/piloto/KIN-01.episode.json"
SHOT = "projects/bysp/kinesina/prueba_F_animacion.shot.json"


def test_shot_schema_accepts_reference_and_rejects_code():
    s = manifest.load(SHOT)
    assert manifest.validate(s, "bysp.shot/1") == []
    bad = copy.deepcopy(s); bad["exec"] = "__import__('os').system('x')"
    assert any("exec" in p for p in manifest.validate(bad, "bysp.shot/1"))
    bad = copy.deepcopy(s); bad["camera"]["keys"][0]["eye"] = [0, 1]
    assert manifest.validate(bad, "bysp.shot/1")
    bad = copy.deepcopy(s); bad["world"]["type"] = "Kinesin; rm -rf"
    assert manifest.validate(bad, "bysp.shot/1")


def test_manifest_paths_are_confined():
    with pytest.raises(manifest.ManifestError):
        manifest.load("../../etc/passwd.json")
    with pytest.raises(manifest.ManifestError):
        manifest.resolve_shot({"use": "studio/ops.json"})


def test_episode_compiles_with_content_keys():
    p = compiler.compile_episode(EP, "draft")
    assert p["ok"], (p["errors"], p["missing"])
    assert len(p["shots"]) == 3 and all(s["spec"]["size"] == [540, 960] for s in p["shots"])
    assert abs(p["duration"] - 26.0) < 1e-6
    # cambiar un rótulo no cambia el hash del máster, sí el de la capa de rótulos y el del montaje
    ep = manifest.load(EP); ep2 = copy.deepcopy(ep)
    ep2["scenes"][0]["shots"][0]["labels"][0]["text"] = "mitocondria (orgánulo)"
    p2 = compiler.compile_episode(ep2, "draft")
    assert p2["shots"][0]["hash"] == p["shots"][0]["hash"]
    assert p2["shots"][0]["labels_hash"] != p["shots"][0]["labels_hash"]
    assert p2["compose_key"] != p["compose_key"]
    # cambiar la narración sólo cambia voz y montaje, nunca la geometría
    ep3 = copy.deepcopy(ep); ep3["scenes"][2]["narration"] += " Sin descanso."
    p3 = compiler.compile_episode(ep3, "draft")
    assert [s["hash"] for s in p3["shots"]] == [s["hash"] for s in p["shots"]]
    assert p3["audio"][2]["key"] != p["audio"][2]["key"] and p3["audio"][0]["key"] == p["audio"][0]["key"]


def test_missing_capabilities_are_grouped_not_substituted():
    ep = manifest.load(EP)
    ep["format"] = "surgical_animation"
    ep["scenes"][0]["shots"][0]["world"]["type"] = "intestinal_villus_section"
    ep["scenes"][1]["shots"][0]["labels"].append({"text": "dineína", "anchor": "dineina", "t": [0, 1]})
    ep["scenes"][2]["shots"][0]["profile"] = "master"
    p = compiler.compile_episode(ep, "preview")
    assert not p["ok"]
    assert "format:surgical_animation" in p["missing"] and "world:intestinal_villus_section" in p["missing"]
    assert "anchor:kinesin_transport:dineina" in p["missing"]
    dq = compiler.dev_queue([p])
    assert {d["capability"] for d in dq} >= {"world:intestinal_villus_section", "format:surgical_animation"}


def test_canonical_narration_is_locked():
    ep = manifest.load(EP)
    txt, h = manifest.narration_text(ep)
    ep["narration"]["canonical"] = True; ep["narration"]["approved_sha256"] = h
    assert compiler.compile_episode(ep, "preview")["ok"]
    ep["scenes"][0]["narration"] = ep["scenes"][0]["narration"].replace("neurona", "célula")
    p = compiler.compile_episode(ep, "preview")
    assert not p["ok"] and any("canónica" in e for e in p["errors"])


def test_claims_need_existing_sources_and_glyphs_are_checked():
    ep = manifest.load(EP)
    ep["scenes"][0]["claims"].append({"text": "x", "basis": "consensus", "sources": ["inexistente"]})
    ep["scenes"][0]["shots"][0]["labels"][0]["text"] = "tubulina α"
    p = compiler.compile_episode(ep, "preview")
    assert any("inexistentes" in e for e in p["errors"])
    assert any("sin glifo" in e for e in p["errors"])


def test_jobstore_lifecycle(tmp_path):
    st = JobStore(tmp_path / "j.sqlite")
    a, s1 = st.enqueue("tts", "k1", {"x": 1})
    b, s2 = st.enqueue("compose", "k2", {"y": 2}, deps=[a])
    assert (s1, s2) == ("ready", "blocked")
    assert st.enqueue("tts", "k1", {"x": 1}) == (a, "ready")          # idempotente
    j = st.claim("w1", ("cpu",), lease_s=60)
    assert j["id"] == a and st.claim("w2", ("cpu",)) is None         # el bloqueado no se reparte
    assert st.heartbeat(a, "w1") and not st.heartbeat(a, "intruso")
    assert st.complete(a, "w1", {"ok": 1}, {"path": "/x", "sha256": "0" * 64})
    assert st.get(b)["status"] == "ready"                             # dependencia satisfecha
    j = st.claim("w1", ("cpu",))
    assert st.fail(b, "w1", "fallo transitorio", backoff_s=0) == "ready" and st.get(b)["attempts"] == 1
    j = st.claim("w1", ("cpu",)); st.fail(b, "w1", "x", backoff_s=0); j = st.claim("w1", ("cpu",))
    assert st.fail(b, "w1", "x", backoff_s=0) == "failed"            # agotados los intentos
    st.enqueue("compose", "k2", {"y": 2}, deps=[a])                   # re-encolar explícitamente lo reactiva
    assert st.get(b)["status"] == "blocked"; st.promote(); assert st.get(b)["status"] == "ready"
    # un artefacto ya hecho se reutiliza al encolar (caché)
    st2 = JobStore(tmp_path / "j.sqlite")
    assert st2.artifact(a)["path"] == "/x"


def test_jobstore_stuck_and_cancel(tmp_path):
    st = JobStore(tmp_path / "j.sqlite")
    a, _ = st.enqueue("render_shot", "h1", {}, resource="gl")
    st.enqueue("render_shot", "h2", {}, resource="gl", batch="B")
    j = st.claim("muerto", ("gl",), lease_s=0.01)
    time.sleep(0.05)
    assert st.reap() == [(a, "ready")]                               # arrendamiento vencido → vuelve a la cola
    assert st.get(a)["status"] == "ready"
    j = st.claim("vivo", ("gl",), lease_s=60)
    assert st.cancel(j["id"]) == 1 and st.heartbeat(j["id"], "vivo") is False   # cancelación cooperativa
    assert st.fail(j["id"], "vivo", "cancelado") == "cancelled"
    assert st.cancel(batch="B") == 1 and st.summary()["cancelled"]["n"] == 2


def test_cas_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(cas, "CAS", tmp_path / "cas")
    f = tmp_path / "a.txt"; f.write_text("hola")
    r = cas.put_file(f); r2 = cas.put_file(f)
    assert r == r2 and cas.verify(r["sha256"], ".txt")


def test_budget_never_invents(tmp_path):
    path = tmp_path / "b.jsonl"
    assert budget.per_frame("kinesin_transport", "cinematic", [540, 960], 1, path=path)[0] is None
    rep = {"mean_s_per_frame": 0.4, "times_s": {str(i): 0.4 for i in range(10)}, "size": [540, 960], "ss": 1, "hash": "x",
           "spec": {"steps": 200}}
    budget.record(rep, "kinesin_transport", "cinematic", path=path)
    v, basis, _ = budget.per_frame("kinesin_transport", "cinematic", [540, 960], 1, 200, path=path)
    assert (v, basis) == (0.4, "medida")
    v, basis, _ = budget.per_frame("kinesin_transport", "cinematic", [1080, 1920], 2, 200, path=path)
    assert basis == "escalada" and abs(v - 0.4 * 16) < 1e-6


def test_series_manifest_and_identity_env(monkeypatch):
    from studio import config
    monkeypatch.setenv("BITS_RENDER_PROFILE", "preview"); monkeypatch.delenv("BYSP_RENDER_PROFILE", raising=False)
    assert config.env("RENDER_PROFILE") == "preview"
    monkeypatch.setenv("BYSP_RENDER_PROFILE", "cinematic")
    assert config.env("RENDER_PROFILE") == "cinematic"
    se = {"schema": "bysp.series/1", "id": "S", "title": "t", "version": "0.1.0", "chapters": [
        {"id": "C1", "title": "c", "units": [{"id": "U1", "title": "u", "episodes": [{"id": "KIN-01", "title": "e", "manifest": EP}]}]}]}
    out = compiler.compile_series(se)
    assert out["episodes"][0]["ok"] and out["episodes"][0]["shots"] == 3


def test_subtitulos_en_unidades_de_libass():
    """FontSize de un SRT se mide sobre PlayResY = 288, no en píxeles: el tamaño no debe crecer con el vídeo."""
    import re
    from studio.production.runner import _subtitle_style
    for W, H in ((540, 960), (1080, 1920)):
        st = _subtitle_style(W, H)[1]
        fs = float(re.search(r"FontSize=([\d.]+)", st).group(1)); mv = int(re.search(r"MarginV=(\d+)", st).group(1))
        assert 8 <= fs <= 14 and mv < 288 * 0.2          # ≈ 3–5 % del alto y margen inferior razonable
