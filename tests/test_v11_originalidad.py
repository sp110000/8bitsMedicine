import numpy as np
from studio.production import originalidad as org


def _e(seed, n=6, mundo="m", cam=None, reuso=None):
    rng = np.random.default_rng(seed)
    fr = [rng.uniform(0, 255, (64, 36)).astype(np.float32) for _ in range(n)]
    return {"ep": str(seed), "plano": f"P{seed}", "mundo": mundo, "camara": cam, "reuso": reuso,
            "huellas": [f"{org.dhash(f):016x}" for f in fr]}


def test_identico_y_distinto():
    a, b = _e(1), _e(2)
    assert org.comparar(a, dict(a, ep="9")) == 1.0
    assert org.comparar(a, b) < 0.2


def test_orden_y_velocidad_no_ocultan_repeticion():
    a = _e(3, 8); c = dict(a, huellas=a["huellas"][::2][::-1])   # más rápido y al revés
    assert org.comparar(c, a) == 1.0


def test_director_exige_razon_de_reuso():
    import pytest
    from studio.cine3d import director as D
    with pytest.raises(D.PlanError):
        D.validate({"engine": "cine3d", "scenes": {"s": {"entities": []}},
                    "shots": [{"id": "a", "scene": "s", "dur": 2.0, "reuso": {"de": "EP07-E3"}}]})
