"""V7.3 persistencia: pytest -q tests/test_storage.py"""
import json, sys
from pathlib import Path
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import storage, remaster


def _prod(d, payload=b"video-v1"):
    d.mkdir(parents=True, exist_ok=True)
    (d / "video.mp4").write_bytes(payload); (d / "narracion.mp3").write_bytes(b"mp3"); (d / "subtitulos.srt").write_text("1\n")
    return d


DOC = {"meta": {"series": "embriologia", "unit": "U1 · GAMETOGÉNESIS", "episode": 1, "topic": "Células germinales"},
       "review": {"status": "pendiente"}, "science": {"references": [{"id": "x", "verify": True}]}}


def test_versions_never_overwrite_and_dedupe(tmp_path, monkeypatch):
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path / "drive"))
    a = storage.persist(_prod(tmp_path / "p1"), doc=DOC, log=lambda *_: None)
    b = storage.persist(_prod(tmp_path / "p1"), doc=DOC, log=lambda *_: None)
    assert a["version"] == b["version"]  # mismo SHA-256 → no duplica
    c = storage.persist(_prod(tmp_path / "p2", b"video-v2"), doc=DOC, log=lambda *_: None)
    assert c["version"].startswith("v002") and a["version"].startswith("v001")
    assert "Embriología/U1 · GAMETOGÉNESIS/EP01 - Células germinales" in c["path"]
    vdir = tmp_path / "drive" / a["path"]
    assert (vdir / "video.mp4").read_bytes() == b"video-v1"  # v001 intacta
    for f in ("proyecto.json", "referencias.json", "informe_tecnico.json", "manifest.json"):
        assert (vdir / f).exists()
    assert a["academic_review"]["status"] == "pendiente" and a["integrity"] == "ok"


def test_recovery_and_integrity_check(tmp_path, monkeypatch):
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path / "drive"))
    m = storage.persist(_prod(tmp_path / "p"), doc=DOC, log=lambda *_: None)
    assert [d["production_id"] for d in storage.find("germinales")] == ["embriologia-ep01"]
    g = storage.get("embriologia-ep01", verify=True); assert g["integrity_check"]["ok"]
    (tmp_path / "drive" / m["path"] / "video.mp4").write_bytes(b"corrupto")
    assert not storage.get("embriologia-ep01", verify=True)["integrity_check"]["ok"]


def test_links_format():
    fid = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"
    l = storage.links(fid)
    assert l["view_url"] == f"https://drive.google.com/file/d/{fid}/view" and f"id={fid}" in l["download_url"]
    assert storage.links("local-165")["view_url"] is None  # V8: un ID temporal nunca produce enlace


def test_no_storage_reports_not_configured(tmp_path, monkeypatch):
    monkeypatch.delenv("BITS_STORAGE_DIR", raising=False)
    monkeypatch.setattr(storage, "DRIVE_MOUNT", tmp_path / "no_existe")
    assert storage.persist(tmp_path, doc=DOC)["persistence"] == "no_configurada"


def _rows(speeches, lens):
    doc = {"scenes": [], "duration": 60}; t = 0
    for i, L in enumerate(lens):
        doc["scenes"].append({"id": f"s{i}", "start": t, "end": t + L, "narration": "x"}); t += L
    plan = [{"id": f"s{i}", "speech": s, "speed": 1, "marks": []} for i, s in enumerate(speeches)]
    return doc, plan


def test_exact_duration_longer_and_shorter():
    for speeches in ([9.2, 9.3, 9.0, 9.4, 8.8, 9.1], [4, 4, 4, 4, 4, 4]):
        doc, plan = _rows(speeches, [10] * 6)
        rows = remaster.retime(doc, plan)
        assert abs(sum(r["new_len"] for r in rows) - 60) < 1e-6
        for r, p in zip(rows, plan):
            assert r["new_len"] >= p["speech"] + remaster.LEAD  # la voz nunca se corta


def test_too_long_narration_proposes_cuts_instead_of_dropping():
    doc, plan = _rows([14] * 6, [10] * 6)
    with pytest.raises(remaster.DurationError):
        remaster.retime(doc, plan)
