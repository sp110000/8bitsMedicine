"""EP00 · regresión: latido con subida suave, pulso de la prominencia cardíaca (sin ventana), rótulos móviles,
tarjetas de título/previsualización, marcadores fijos, voz A sin sustitución y plan del episodio."""
import json
from pathlib import Path

import numpy as np
import pytest

from studio.cine3d.director import Director, validate, card_text, overlay
from studio.cine3d.mechanisms import MECHANISMS, instancias_fijas

ROOT = Path(__file__).resolve().parents[1]
PLAN = ROOT / "plans" / "ep00" / "ep00_prologo.json"


def _glsl(params):
    from studio.cine3d.director import compose
    from studio.cine3d.sdf import compile_scene
    root = compose({"entities": [{"id": "e", "type": "embryo_cs16", "params": params}]})[0]
    return compile_scene(root, {})[0]


def test_plan_ep00_valido_completo_y_limpio():
    P, rep = validate(json.loads(PLAN.read_text(encoding="utf-8")))
    assert rep["complete"], rep["missing_capabilities"]
    assert P["look"] == "atlas_cine" and P["voice"] == "voz_a" and P["subtitles"] is False and "brand" not in P
    emb = P["scenes"]["emb"]["entities"][0]["params"]
    assert emb["heartbeat"] and not emb.get("heart_window") and emb["beat_rise"] > 0 and emb["prominence_beat"] > 0
    txt = json.dumps(P, ensure_ascii=False).lower()
    assert "8bitsmedicine" not in txt and "8bm" not in txt
    assert P["shots"][0].get("rol") == "titulo_academico" and not P["shots"][0].get("narration")


def test_latido_subida_explicita_y_prominencia():
    s0 = _glsl({"version": "1.2", "heartbeat": True})
    s1 = _glsl({"version": "1.2", "heartbeat": True, "beat_rise": 0.32, "prominence_beat": 0.035})
    assert "smoothstep(0.0,0.32" in s1 and "smoothstep(0.0,0.32" not in s0
    assert s1.count("smoothstep(0.0,0.32") > s0.count("smoothstep(0.0,0.32")


def test_rotulos_movil_mas_grandes_que_por_defecto():
    img = np.zeros((480, 270, 3), np.uint8)
    lab = [("Cresta gonadal", (135, 240), 0.0, 1.0)]
    a = overlay(img, {"caption": "Corte anatómico", "label_style": "movil"}, 0.5, lab, k=4)
    b = overlay(img, {"caption": "Corte anatómico"}, 0.5, lab, k=4)
    ink = lambda x: int((x[:300].sum(-1) > 200).sum())  # píxeles de texto en el tercio superior (leyenda)
    assert ink(a) > ink(b) * 1.3


def test_tarjetas_titulo_y_previsualizacion():
    base = np.zeros((1920, 1080, 3), np.uint8)
    t0 = card_text(base, {"title": "Células germinales primordiales", "dur": 3.0}, 0.0)
    t1 = card_text(base, {"title": "Células germinales primordiales", "dur": 3.0}, 1.5)
    assert t0.max() == 0 and t1.max() > 200  # fundido de entrada
    p = card_text(base, {"placeholder": "PREVISUALIZACIÓN · recurso pendiente: x", "dur": 5}, 1.0)
    assert p.max() > 100


def test_instancias_fijas_aparecen_sin_movimiento():
    pr = {"grupo": "pgc", "r": 0.4, "items": [[1, 2, 3], [4, 5, 6]], "t_on": [0.0, 2.0]}
    assert len(instancias_fijas(pr, 1.0, {"pgc"})["pgc"]) == 1
    a = instancias_fijas(pr, 5.0, {"pgc"})["pgc"]; b = instancias_fijas(pr, 9.0, {"pgc"})["pgc"]
    assert a == b and a[1]["pos"] == [4.0, 5.0, 6.0] and abs(a[0]["r"] - 0.4) < 1e-9
    assert MECHANISMS["instancias_fijas"]["evidence"]["register"] == "4"


def test_voz_a_no_sustituye_si_falta_la_cache(tmp_path, monkeypatch):
    import studio.config as cfg
    from studio import tts
    monkeypatch.setattr(cfg, "OUTPUT", tmp_path)
    with pytest.raises(RuntimeError, match="no se sustituye"):
        tts._synth_qwen_a("Frase inexistente en la caché.", "8BM_Voice_V1", 1.0)
    assert tts.voz_a_sintesis("la memoria de su ADN.") == "la memoria de su a de ene."
    assert tts.voz_a_clave("x") == tts.voz_a_clave("x") != tts.voz_a_clave("y")
