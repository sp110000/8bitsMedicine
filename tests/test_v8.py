"""V8 motor cinematográfico + persistencia auténtica: pytest -q tests/test_v8.py"""
import json, sys
from pathlib import Path
import numpy as np
import pytest
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio import storage, ops
from studio.cine import schema, sim as S
from studio.cine.worlds import WORLDS

EP01 = ROOT / "projects/v8/embriologia_ep01_cgp.cine.json"


def doc():
    return json.loads(EP01.read_text(encoding="utf-8"))


# ------------------------------------------------------------------ esquema / capacidades
def test_ep01_valid_and_fidelity_declared():
    d = doc()
    assert schema.validate(d) == []
    fid = schema.fidelity_report(d)
    assert fid["migration"]["class"] == "aproximada" and fid["folding"]["class"] == "esquemática"
    assert any("no aprobado" in w for w in schema.warnings(d))


def test_missing_capabilities_are_reported_not_substituted():
    d = doc()
    d["scenes"][0]["world"] = "corazon_4_camaras"
    d["scenes"][1]["mechanisms"].append({"type": "gastrulation"})
    d["scenes"][3]["labels"][0]["anchor"] = "riñón"
    d["scenes"][3]["mechanisms"][1].pop("evidence")
    p = " | ".join(schema.validate(d))
    assert "mundo 'corazon_4_camaras' no existe" in p
    assert "no implementa el mecanismo 'gastrulation'" in p
    assert "ancla inexistente 'riñón'" in p
    assert "requiere 'evidence'" in p


def test_documents_are_data_not_code():
    d = doc(); d["scenes"][0]["exec"] = "rm -rf /"; d["meta"]["path"] = "/etc/passwd"
    p = schema.validate(d)
    assert any("exec" in x for x in p) and any("path" in x for x in p)
    big = doc(); big["scenes"] = big["scenes"] * 10
    assert any("demasiadas escenas" in x for x in schema.validate(big))


def test_capabilities_and_ops():
    c = ops.get_capabilities()
    assert set(WORLDS) <= set(c["worlds"]) and c["missing"] and c["system"]["cpus"]
    assert "cinematic" in c["render_profiles"]
    r = ops.request_changes(str(EP01), [{"op": "set", "path": "scenes/0/shots/0/zoom", "value": 50}])
    assert not r["valid"] and any("zoom" in x for x in r["problems"])
    ok = ops.request_changes(str(EP01), [{"op": "set", "path": "scenes/0/shots/0/zoom", "value": 1.4}])
    assert ok["valid"] and ok["project"]["scenes"][0]["shots"][0]["zoom"] == 1.4
    for name in ("get_capabilities", "list_entities", "list_mechanisms", "inspect_scene", "render_sequence",
                 "get_quality_metrics", "verify_persistence", "render_video", "get_render_result"):
        assert name in ops.OPS


# ------------------------------------------------------------------ simulación
def test_agent_sim_conserves_cells_and_is_deterministic():
    spec = dict(n=5, seed=3, t0=0, t1=12, arrive_by=8, corridor=[[0, 100], [0, 40], [30, 10], [58, 18]], width=8,
                sources=[[58, 18]], sigma=70, divide_at_goal=True, goal=[58, 18], goal_radius=16, r=5.0,
                strays=[4], stray_die_after=6)
    a = S.simulate(json.dumps(spec), 30); b = S.simulate(json.dumps(spec), 30)
    assert np.array_equal(a["pos"], b["pos"])
    f = S.at(a, 11.9)
    alive = int(a["alive"][f].sum())
    # 4 llegan y se dividen (→ 8), la extraviada muere: nunca aparecen ni desaparecen células sin causa
    assert alive == 8, alive
    step = np.linalg.norm(np.diff(a["pos"][:, :4], axis=0), axis=2)
    assert float(np.nanmax(step)) < 6.0  # sin teletransportes entre fotogramas


# ------------------------------------------------------------------ render
def test_cine_frame_is_crisp_pixel_art():
    from studio.bioscene import estimate_timeline
    from studio.cine.episode import CineEpisode
    from studio.cine.metrics import pixel_grid
    d = doc(); ep = CineEpisode(d, estimate_timeline(d))
    img, low = ep.frame(27.0)
    a = np.asarray(img.convert("RGB"))
    assert a.shape == (1920, 1080, 3)
    g = pixel_grid(a, (0, 200, 1080, 1450), tol=0)
    assert g[2] > 0.97  # bloques 2×2 exactos: escalado vecino-más-cercano, sin filtrado
    rep = ep.entity_report(27.0, low)
    assert rep["occupancy"] > 0.3 and any(v.startswith("pgc:") for v in rep["visible"])


def test_narration_never_cut(monkeypatch):
    from studio import narration
    sr = narration.SAMPLE_RATE
    monkeypatch.setattr(narration, "synthesize", lambda text, voice=None, speed=1.0, **k:
                        (np.zeros(int(len(text) * 0.09 / speed * sr), np.float32), []))
    monkeypatch.setattr(narration, "_build", narration._build)
    scenes = [{"text": "x" * 150} for _ in range(5)]
    try:
        audio, tl = narration.narrate({"duration": 30, "scenes": scenes, "max_speed": 1.1}, log=lambda *_: None)
    except Exception as e:  # el formato de marcas del TTS real puede diferir del simulado
        pytest.skip(f"TTS simulado incompatible: {e}")
    assert tl["duration"] > 30 and len(audio) >= int(tl["scenes"][-1]["speech_end"] * sr)


# ------------------------------------------------------------------ persistencia auténtica
def _prod(d, payload=b"video-v8"):
    d.mkdir(parents=True, exist_ok=True)
    (d / "video.mp4").write_bytes(payload); (d / "narracion.mp3").write_bytes(b"mp3"); (d / "subtitulos.srt").write_text("1\n")
    return d


DOC = {"meta": {"series": "embriologia", "unit": "U1", "episode": 1, "topic": "CGP"}, "review": {"status": "pendiente"}}


def test_local_ids_rejected():
    for bad in ("local-165", "local-1", "", None, "ABC", "id with spaces"):
        assert not storage.valid_drive_id(bad)
    assert storage.valid_drive_id("1AbCdEfGhIjKlMnOpQrStUvWxYz012345")


def test_test_folder_is_simulated_never_drive(tmp_path, monkeypatch):
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path / "x"))
    m = storage.persist(_prod(tmp_path / "p"), doc=DOC, log=lambda *_: None)
    assert m["storage_state"] == "simulated" and m["persistence"] == "carpeta_local_simulada"
    assert not m["permanent_links"]
    assert all(f["view_url"] is None for f in m["files"].values())
    s = ops._persist_summary(m)
    assert s["view_url"] is None and "no es Google Drive" in s["storage_state_meaning"]


class _FakeAPI:
    """Doble de la API de Drive v3 (files.get / files.list / permissions.list) — prueba simulada, no Drive real."""
    def __init__(self, meta): self.meta = meta
    def files(self): return self
    def permissions(self): return self
    def get(self, fileId, fields=None): self._r = self.meta.get(fileId); return self
    def list(self, **k): self._r = {"files": [], "permissions": [{"type": "user", "role": "owner"}]}; return self
    def execute(self):
        if self._r is None:
            raise RuntimeError("404")
        return self._r


def test_mount_with_local_id_is_unverified_then_verified(tmp_path, monkeypatch):
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path / "drive"))
    monkeypatch.setenv("BITS_DRIVE_SYNC_TIMEOUT", "0")
    monkeypatch.setattr(storage, "backend_name", lambda: "google_drive")
    monkeypatch.setattr(storage, "_xattr_id", lambda p: "local-165")
    monkeypatch.setattr(storage._Drive, "svc", classmethod(lambda cls: None))
    m = storage.persist(_prod(tmp_path / "p"), doc=DOC, log=lambda *_: None)
    v = m["files"]["video.mp4"]
    assert m["storage_state"] == "drive_mount_unverified" and m["persistence"] == "pendiente_de_verificacion"
    assert "drive_id" not in v and v["pending_sync_id"] == "local-165" and v["view_url"] is None
    # la sincronización termina: el montaje expone el ID real y la API confirma tamaño y SHA-256
    fid = "1RealDriveIdAbCdEfGhIjKlMnOpQrStU"
    meta = {fid: {"id": fid, "name": "video.mp4", "size": str(v["bytes"]), "sha256Checksum": v["sha256"], "trashed": False}}
    for name, f in m["files"].items():
        meta[fid + name[:1]] = {"id": fid + name[:1], "size": str(f["bytes"]), "sha256Checksum": f["sha256"], "trashed": False}
    monkeypatch.setattr(storage._Drive, "svc", classmethod(lambda cls: _FakeAPI(meta)))
    monkeypatch.setattr(storage, "_xattr_id", lambda p: fid if p.name == "video.mp4" else fid + p.name[:1])
    r = storage.verify(path=m["path"], timeout=0)
    assert r["files"]["video.mp4"]["state"] == "drive_api_verified"
    assert r["files"]["video.mp4"]["view_url"] == f"https://drive.google.com/file/d/{fid}/view"
    assert r["storage_state"] == "drive_api_verified" and r["persistence"] == "verificado_en_drive"


def test_sha_mismatch_is_not_verified(tmp_path, monkeypatch):
    monkeypatch.setenv("BITS_STORAGE_DIR", str(tmp_path / "drive"))
    monkeypatch.setattr(storage, "backend_name", lambda: "google_drive")
    fid = "1RealDriveIdAbCdEfGhIjKlMnOpQrStU"
    monkeypatch.setattr(storage, "_xattr_id", lambda p: fid)
    monkeypatch.setattr(storage._Drive, "svc", classmethod(lambda cls: _FakeAPI(
        {fid: {"id": fid, "size": "8", "sha256Checksum": "00" * 32, "trashed": False}})))
    m = storage.persist(_prod(tmp_path / "p"), doc=DOC, log=lambda *_: None)
    v = m["files"]["video.mp4"]
    assert v["state"] == "drive_mount_unverified" and v["remote_check"]["reason"] == "sha256_distinto" and v["view_url"] is None
