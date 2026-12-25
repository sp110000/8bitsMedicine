"""Voces creadas: elección de toma, alineación de fonemas y validación. No carga el modelo."""
import json, sys
import numpy as np
import pytest
from studio import voces_creadas as vc
from studio.novela import validar
from test_novela import copia

SR = vc.SR


@pytest.fixture
def voz(tmp_path, monkeypatch):
    import soundfile as sf
    monkeypatch.setenv("BYSP_PRIVATE", str(tmp_path)); d = vc.carpeta() / "lia"; d.mkdir(parents=True)
    sf.write(d / "ref.wav", tono(200, 1), SR); (d / "voz.json").write_text(json.dumps({"texto": "Hola.", "guia": "f_calida"}), "utf-8"); return "creada:lia"


def tono(f, s): t = np.arange(int(s * SR)) / SR; return sum(.3 / k * np.sin(2 * np.pi * f * k * t) for k in range(1, 9)).astype(np.float32)


def test_la_alineacion_sigue_cambios_de_ritmo():
    rng = np.random.default_rng(1); from scipy.signal import butter, sosfilt
    son = [sosfilt(butter(2, b, "bandpass", fs=SR, output="sos"), rng.standard_normal(SR)) for b in ([200, 600], [1500, 2500], [4000, 7000], [600, 1200])]
    pega = lambda ds: np.concatenate([s[:int(x * SR)] for s, x in zip(son, ds)]).astype(np.float32)
    f = vc.alinear(pega([.2, .2, .2, .2]), pega([.4, .1, .3, .2]))
    assert [f(x) for x in (.2, .4, .6)] == pytest.approx([.4, .5, .8], abs=.04)


def test_prefiere_la_toma_parecida_a_la_muestra():
    r = tono(200, 1); assert vc.tono(r) == pytest.approx(200, abs=5)
    assert vc.distancia(tono(205, 1), r, 1) < vc.distancia(tono(260, 1), r, 1) < vc.distancia(np.zeros(SR, np.float32), r, 1)
    assert vc.distancia(tono(200, 6), r, 1) > 5                        # el modelo a veces no para de hablar


def test_la_novela_solo_admite_voces_creadas_que_existen(voz):
    n = copia(); k = next(iter(n["personajes"])); n["personajes"][k]["voz"] = voz; validar(n)
    n["personajes"][k]["voz"] = "creada:nadie"
    with pytest.raises(ValueError, match="no sirve"): validar(n)
    assert vc.ficha("creada:../lia") is None


def test_generar_reutiliza_la_muestra_y_explica_lo_que_falta(voz, tmp_path, monkeypatch):
    monkeypatch.delenv("VIDEOSCOPE_QWEN", raising=False)
    assert vc.generar([("a", "Hola.", voz)], tmp_path / "t") == {"a": [vc.ficha(voz)["ref"]]}
    with pytest.raises(ValueError, match="VIDEOSCOPE_QWEN"): vc.generar([("b", "Adiós.", voz)], tmp_path / "t")
