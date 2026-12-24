"""Regresiones de la auditoría de Main (2026-12-24): causas reales de los cuatro fallos heredados."""
import json

import pytest

from studio import config
from studio.production import compiler, manifest


def test_modelos_ausentes_se_detectan_aunque_exista_la_variable(tmp_path, monkeypatch):
    monkeypatch.setenv("BYSP_MODELS", str(tmp_path))
    monkeypatch.setattr(config, "MODELS", tmp_path)
    for voz in ("kokoro:em_alex", "narrador_es_piper", "piper:es_MX-ald-medium"):
        ok, motivo = compiler._voice_ok(voz)
        assert not ok and "download_models" in motivo


def test_cada_modelo_tiene_huella():
    assert set(config.MODEL_SHA256) == set(config.MODEL_FILES)
    assert all(len(v) == 64 for v in config.MODEL_SHA256.values())


@pytest.mark.parametrize("reuso,valido", [
    ({"de": "EP07", "razon": "recapitulación explícita del guion"}, True),
    ({"de": "EP07"}, False), ("EP07", False),
    ({"de": "EP07", "razon": "recapitulación explícita", "otro": 1}, False)])
def test_reuso_declarado_exige_origen_y_razon(reuso, valido):
    f = next(p for p in sorted((config.ROOT / "projects" / "bysp").rglob("*.shot.json"))
             if manifest.validate(json.loads(p.read_text(encoding="utf-8")), "bysp.shot/1") == [])
    spec = json.loads(f.read_text(encoding="utf-8"))
    spec["notes"] = {**spec.get("notes", {}), "reuso": reuso}
    assert (manifest.validate(spec, "bysp.shot/1") == []) is valido
