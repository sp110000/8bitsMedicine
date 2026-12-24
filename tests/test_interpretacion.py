"""Voz con fonemas y visemas: sincronía comprobada contra la señal acústica, no contra las etiquetas."""
import numpy as np
import pytest

from studio import interpretacion as I
from studio.config import MODELS

con_modelos = pytest.mark.skipif(not (MODELS / "kokoro-v1.0.onnx").exists(), reason="requiere tools/download_models.py")


@con_modelos
@pytest.mark.parametrize("voz", ["kokoro:em_alex", "ia_femenina", "f_natural", "f_calida", "m_grave", "ia_femenina_piper", "narrador_es_piper", "piper:es_MX-ald-medium"])
def test_vocales_y_oclusivas_coinciden_con_la_energia(voz):
    r = I.interpretar("Papá tapa la caja. Pepe toca la tapa de la pipa. Tito pata y Paco copa.", voz)
    db = 10 * np.log10(np.convolve(r["audio"] ** 2, np.ones(240) / 240, "same") + 1e-7)
    media = lambda grupo: np.mean([db[int(a * I.SR):int(b * I.SR)].mean() for f, a, b in r["phonemes"] if f in grupo and b - a > 0.02])
    assert media("aeoi") - media("ptk") > 10  # dB; con un desfase de 70 ms era negativo


@con_modelos
def test_marcas_pausas_y_direccion():
    n = I.interpretar("Hola. Adiós.", "narrador_es_piper")
    p = I.interpretar("Hola. [pausa 1.5] Adiós.", "narrador_es_piper")
    assert 1.4 < p["duration"] - n["duration"] < 1.8
    assert I.interpretar("Hola. Adiós.", "narrador_es_piper", emocion="triste")["duration"] > n["duration"] * 1.1
    assert "pausa" not in " ".join(m["text"] for m in p["marks"])
    t = [x for v in p["visemes"] for x in (v["start"], v["end"])]
    assert all(b >= a for a, b in zip(t, t[1:])) and t[-1] <= p["duration"]
    assert np.abs(p["audio"]).max() <= 0.9


def test_boca_cierra_en_bilabial_y_es_continua():
    v = [{"v": "A", "start": 0, "end": .15}, {"v": "PBM", "start": .15, "end": .25}, {"v": "O", "start": .25, "end": .4}]
    assert I.boca(v, .07)[0] > .9 and I.boca(v, .2)[0] < .05 and I.boca(v, .33)[1] > .7 and I.boca(v, 1) == (0, 0, 0)
    c = np.array([I.boca(v, t)[0] for t in np.arange(-.05, .5, .005)])
    assert np.abs(np.diff(c)).max() < .2


@pytest.mark.parametrize("kw", [{"voz": "no"}, {"emocion": "no"}, {"velocidad": 9}, {"texto": "[pausa 1]"}])
def test_entradas_invalidas(kw):
    with pytest.raises(ValueError):
        I.interpretar(**{"texto": "Hola", **kw})


def test_catalogo_no_da_por_disponible_lo_que_no_funciona():
    d = I.disponibilidad()
    assert len(d) == 18 and not d["edge:es-CO-GonzaloNeural"]["available"] and not d["voz_a"]["available"]
