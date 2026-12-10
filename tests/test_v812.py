"""V8.1.2 — perfiles de render por hardware y gradación Cinematic Atlas (sin cambiar el motor)."""
import json, sys
from pathlib import Path
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio import hardware, ops, mcp
from studio.cine3d import director, library, looks

PLAN = ROOT / "samples/v81_multiescala/plan.json"
CPU = {"gl": {"renderer": "llvmpipe", "gpu": False}}
GPU = {"gl": {"renderer": "NVIDIA GeForce RTX", "gpu": True}}


def _gl():
    try:
        from studio.cine3d.renderer import context
        context(); return True
    except Exception:
        return False


GL = pytest.mark.skipif(not _gl(), reason="sin contexto OpenGL")


def test_auto_profile_follows_hardware(monkeypatch):
    monkeypatch.delenv("BITS_RENDER_PROFILE", raising=False)
    assert hardware.resolve("auto", CPU)[0] == "cinematic"
    assert hardware.resolve(None, GPU)[0] == "gpu_cinematic"
    assert hardware.resolve("auto", GPU)[1]["ss"] > hardware.PROFILES["cinematic"]["ss"]


def test_gpu_profile_without_gpu_degrades_never_fails():
    assert hardware.resolve("gpu_master4k", CPU)[0] == "master4k"
    assert hardware.resolve("gpu_cinematic", CPU)[0] == "cinematic"
    assert hardware.resolve("gpu_master4k", GPU)[0] == "gpu_master4k"
    with pytest.raises(ValueError):
        hardware.resolve("ultra", CPU)


def test_env_profile_override(monkeypatch):
    monkeypatch.setenv("BITS_RENDER_PROFILE", "preview")
    assert hardware.resolve(None, CPU)[0] == "preview"


def test_cpu_cinematic_keeps_validated_parameters():
    p = hardware.PROFILES["cinematic"]
    assert (p["ss"], p["steps"], p["upscale"], p["crf"]) == (2, 110, 2, 16)


def test_shot_cache_key_includes_steps_only_when_non_default():
    p = json.loads(PLAN.read_text(encoding="utf-8")); p, _ = director.validate(p)
    a = director.shot_hashes(p, "atlas", 2); b = director.shot_hashes(p, "atlas", 2, 110)
    c = director.shot_hashes(p, "atlas", 2, 160)
    assert a == b and all(x != y for x, y in zip(a, c))


def test_mcp_exposes_render_profiles_read_only():
    t = {x["name"]: x for x in mcp.tools()}
    assert t["get_render_profiles"]["annotations"]["readOnlyHint"] is True
    assert "auto" in t["render_plan"]["description"]


def test_atlas_is_default_look_and_only_atlas_is_graded():
    assert looks.LOOKS["atlas"]["depth_cue"] > 0 and looks.LOOKS["atlas"]["vignette"] > 0
    assert not looks.LOOKS["biolum"].get("depth_cue") and not looks.LOOKS["dramatico"].get("vignette")


@GL
def test_atlas_grading_quantized_deterministic_and_keeps_subject():
    from studio.cine3d.renderer import Renderer3D
    root, _, _ = library.compose({"entities": [{"id": "emb", "type": "embryo_cs13"}]})
    R = Renderer3D(root, 90, 160, "atlas", ss=1, steps=80)
    a = R.render(0.0, [0, -4, 110], [0, -6, 0], fov=42); b = R.render(0.0, [0, -4, 110], [0, -6, 0], fov=42)
    assert np.array_equal(a, b)
    vg = np.unique(np.round(R._vig, 6)); assert len(vg) <= 4 and vg.max() == 1.0  # escalones, sin degradado continuo
    assert R._vig[80, 45] == 1.0  # el centro del encuadre no se oscurece


@GL
def test_gpu_supersampling_path_renders_on_cpu_too():
    from studio.cine3d.renderer import Renderer3D
    root, _, _ = library.compose({"entities": [{"id": "emb", "type": "embryo_cs13"}]})
    img = Renderer3D(root, 45, 80, "atlas", ss=3, steps=160).render(0.0, [0, -4, 110], [0, -6, 0], fov=42)
    assert img.shape == (80, 45, 3) and img.std() > 5


@GL
def test_regression_main_thread_context_does_not_break_mcp_gl_thread():
    """Colab: la celda 1 usa el motor en el hilo principal y el servidor MCP en el hilo GL. Antes, el segundo
    fallaba con «cannot create program» porque ambos compartían un contexto ligado al primer hilo."""
    from studio.cine3d.renderer import gl_info, gl_thread, context
    gl_info()                               # contexto en el hilo principal
    assert gl_thread(context) is not context()
    r = ops.preview_plan("projects/v81/multiescala_cgp.plan.json", times=[1.0])
    assert r["frames"][0]["shot"] == "s1_embrion"


# ------------------------------------------------------------------ narración de planes 3D (voz + subtítulos)
def _fake_tts(monkeypatch, seconds_per_sentence=2.0):
    import studio.tts as tts
    from studio.config import SAMPLE_RATE as SR
    from studio.textnorm import split_sentences

    def synth(text, voice=None, speed=1.0, **k):
        ss = split_sentences(text); n = int(seconds_per_sentence * SR)
        marks = [{"text": s, "start": i * seconds_per_sentence, "end": (i + 1) * seconds_per_sentence - 0.1} for i, s in enumerate(ss)]
        return np.full(n * len(ss), 0.1, np.float32), marks
    monkeypatch.setattr(tts, "synthesize", synth)


def _narrated_plan():
    p = json.loads(PLAN.read_text(encoding="utf-8"))
    p["shots"][0]["narration"] = "Primera frase. Segunda frase. Tercera frase."
    p["shots"][1]["narration"] = "Una frase corta."
    return director.validate(p)[0]


def test_narration_extends_shot_never_cuts_and_places_cues(monkeypatch):
    from studio.cine3d import voice
    _fake_tts(monkeypatch)
    p = _narrated_plan(); d0, d1 = p["shots"][0]["dur"], p["shots"][1]["dur"]
    p2, track, cues, rep = voice.prepare(p, log=lambda *a: None)
    assert p2["shots"][0]["dur"] >= voice.LEAD + 6.0 + voice.TAIL > d0          # 3 frases × 2 s no cabían en 4 s
    assert rep["adjusted"][0]["shot"] == p["shots"][0]["id"]
    assert cues[0]["start"] == voice.LEAD and cues[3]["start"] == round(p2["shots"][0]["dur"] + voice.LEAD, 3)
    assert abs(len(track) / 24000 - sum(s["dur"] for s in p2["shots"])) < 0.01
    assert voice.cue_at(cues, cues[1]["start"] + 0.1) == "Segunda frase."
    assert "00:00:00,350 --> 00:00:02,250" in voice.to_srt(cues)


def test_narration_validation_and_cache_key(monkeypatch):
    p = json.loads(PLAN.read_text(encoding="utf-8"))
    for bad, msg in (({"voice": "clon_de_alguien"}, "voz"), ({"speed": 3}, "speed"), ({"subtitles": "si"}, "subtitles")):
        with pytest.raises(director.PlanError, match=msg):
            director.validate({**p, **bad})
    q = json.loads(json.dumps(p)); q["shots"][0]["narration"] = "x" * 601
    with pytest.raises(director.PlanError, match="narration"):
        director.validate(q)
    a = _narrated_plan(); b = json.loads(json.dumps(a)); b["voice"] = "m_grave"
    assert director.shot_hashes(a, "atlas", 2) != director.shot_hashes(b, "atlas", 2)
    assert director.validate(a)[1]["narrated_shots"] == 2


@GL
def test_narrated_render_has_audio_and_srt(monkeypatch, tmp_path):
    import subprocess
    _fake_tts(monkeypatch, 0.5)
    p = json.loads(PLAN.read_text(encoding="utf-8")); p["shots"] = p["shots"][:1]; p["size"] = [96, 160]
    p["shots"][0]["narration"] = "Corazón primitivo."; p["shots"][0]["dur"] = 1.0
    m = director.render_plan(p, tmp_path, ss=1, fps=6, log=lambda *a: None)
    st = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", m["mp4"]],
                        capture_output=True, text=True).stdout.split()
    assert st == ["video", "audio"] and "Corazón primitivo." in Path(m["srt"]).read_text(encoding="utf-8")


@GL
def test_mcp_render_plan_with_voice_persists_with_verified_mechanism(monkeypatch, tmp_path):
    """El plan 3D completo se entrega con los nombres estándar y pasa por storage.persist (el mismo de V7/V8).
    En una carpeta local el estado es «simulated»: nunca se presenta como Drive."""
    _fake_tts(monkeypatch, 0.4)
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path / "almacen"))
    p = json.loads(PLAN.read_text(encoding="utf-8")); p["shots"] = p["shots"][:1]; p["size"] = [96, 160]
    p["shots"][0]["dur"] = 0.6; p["shots"][0]["narration"] = "Prueba de voz."
    p.update({"title": "prueba v812", "subject": "embriologia", "unit": "Pruebas", "episode": 99, "topic": "Prueba 3D"})
    j = ops.render_plan(p, profile="preview")
    st = ops.wait(j["job_id"], timeout=300)
    assert st["status"] == "done", st
    r = ops._load(j["job_id"])["result"]
    names = {x.name for x in Path(r["mp4"]).parent.joinpath("entrega_atlas").iterdir()}
    assert {"preview.mp4", "subtitulos.srt", "narracion.mp3", "proyecto.json"} <= names
    per = r["persistent"]
    assert per.get("storage_state") == "simulated" or per.get("backend") == "folder", per
