"""Pruebas del motor V6:  python tests/test_engine.py   (o pytest -q tests)

Regresión visual: compara fotogramas de arte (360×640) con tests/golden/. Para
regenerar tras un cambio visual APROBADO por revisión humana:
    BITS_UPDATE_GOLDEN=1 python tests/test_engine.py
"""
import copy, json, os, sys
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.engine import dsl
from studio.engine.render import Episode, ART_W, ART_H
from studio.engine.pixel import View
from studio.engine.components import REGISTRY, draw_entity
from studio.bioscene import estimate_timeline

EP = ROOT / "projects" / "embriologia_ep01_cgp.bioscene.json"
GOLD = ROOT / "tests" / "golden"
GOLD_TIMES = [2.0, 12.0, 18.0, 25.0, 33.0, 41.0, 47.0, 55.0]


def _doc():
    return dsl.load(EP)


def test_dsl_valid_and_versioned():
    d = _doc(); assert dsl.validate(d) == []
    bad = copy.deepcopy(d); bad["bioscene"] = "9.9"
    assert any("versión" in p for p in dsl.validate(bad))
    bad = copy.deepcopy(d); bad["scenes"][0]["events"][0]["do"] = "teleport"
    assert any("teleport" in p for p in dsl.validate(bad))
    bad = copy.deepcopy(d); bad["worlds"]["sagital"]["structures"][1]["type"] = "dragon"
    assert any("dragon" in p for p in dsl.validate(bad))
    bad = copy.deepcopy(d); bad["scenes"][0]["labels"][0]["anchor"] = "nada.centro"
    assert any("inexistente" in p for p in dsl.validate(bad))


def test_time_references():
    tl = {"start": 10.0, "end": 20.0, "sentences": [
        {"text": "Hola mundo.", "start": 10.5, "end": 12.0, "words": [{"w": "Hola", "start": 10.5, "end": 11}, {"w": "mundo.", "start": 11, "end": 12}]},
        {"text": "Adiós.", "start": 13.0, "end": 14.0, "words": [{"w": "Adiós.", "start": 13, "end": 14}]}]}
    assert dsl.resolve_time(2, tl) == 12.0 and dsl.resolve_time("end", tl) == 20.0
    assert dsl.resolve_time({"pct": 0.5}, tl) == 15.0
    assert dsl.resolve_time({"sentence": 1, "offset": 0.5}, tl) == 13.5
    assert dsl.resolve_time({"word": "mundo"}, tl) == 11
    assert dsl.resolve_time({"word": "adios"}, tl) == 13  # insensible a tildes


def test_deterministic_frames():
    d = _doc(); tl = estimate_timeline(d)
    a = np.asarray(Episode(d, tl).world(30.0)[0]); b = np.asarray(Episode(d, tl).world(30.0)[0])
    assert np.array_equal(a, b)


def test_nearest_neighbor_pixel_grid():
    """El arte escalado debe estar formado por bloques 3×3 idénticos (sin suavizado)."""
    d = _doc(); ep = Episode(d, estimate_timeline(d))
    img, low = ep.frame(20.0)
    a = np.asarray(img)[300:1398]  # zona de animación (entre HUD y subtítulos)
    blocks = a.reshape(a.shape[0] // 3, 3, a.shape[1] // 3, 3, 3)
    same = (blocks == blocks[:, :1, :, :1]).all(axis=(1, 3, 4))
    assert same.mean() > 0.97, same.mean()  # las líneas guía de etiquetas y textos son las únicas excepciones


def test_lod_reveals_detail():
    """Al acercar la cámara se dibujan estructuras nuevas (células), no una ampliación."""
    p = {"x": 0, "y": 0, "fold": 0.0, "allantois": 0.5}
    far = Image.new("RGB", (360, 640)); REGISTRY["embryo_sagittal"].draw(View(far, 60, 0, 1.0), p, 0)
    near = Image.new("RGB", (360, 640)); REGISTRY["embryo_sagittal"].draw(View(near, 60, 0, 5.0), p, 0)
    # el número de transiciones de color a lo largo del disco aumenta con el detalle celular
    edges = lambda im: int((np.abs(np.diff(np.asarray(im).astype(int), axis=1)).sum(2) > 0).sum())
    assert edges(near) > edges(far) * 1.5


def test_behaviors_have_meaning():
    """La migración avanza por la ruta; la apoptosis elimina; la mitosis duplica."""
    d = _doc(); ep = Episode(d, estimate_timeline(d))
    k = next(i for i, s in enumerate(d["scenes"]) if s["id"] == "crestas")
    s0 = ep.tl["scenes"][k]
    rt = ep.runtime(k); n0 = len(rt.sim.group("pgc")); stray0 = len(rt.sim.group("stray"))
    rt.advance(s0["end"] - 0.05)
    assert len(rt.sim.group("pgc")) > n0, "la proliferación debe aumentar el número de CGP"
    assert stray0 == 1 and len(rt.sim.group("stray")) == 0, "la CGP extraviada debe eliminarse por apoptosis"
    # las CGP terminan cerca de las crestas gonadales
    L = rt.anchor("grL.center", rt.t); R = rt.anchor("grR.center", rt.t)
    dist = [min(np.hypot(a.x - L[0], a.y - L[1]), np.hypot(a.x - R[0], a.y - R[1])) for a in rt.sim.group("pgc")]
    assert np.median(dist) < 20, np.median(dist)


def test_entity_types_distinct():
    """Tipos celulares distintos no deben compartir el mismo sprite."""
    def spr(t):
        im = Image.new("RGB", (64, 64)); v = View(im, 0, 0, 6); v.h = 64 / 0.445 * 0.5
        draw_entity(v, t, 0, 0, 4, 0, 1.0, {}); return np.asarray(im)
    types = ["pgc", "oogonium", "spermatogonium", "rbc_primitive", "rbc", "leukocyte", "neuron", "mitochondrion"]
    sprites = [spr(t) for t in types]
    for i in range(len(types)):
        for j in range(i + 1, len(types)):
            assert not np.array_equal(sprites[i], sprites[j]), (types[i], types[j])


def test_visual_regression():
    d = _doc(); ep = Episode(d, estimate_timeline(d))
    GOLD.mkdir(parents=True, exist_ok=True)
    worst = 0.0
    for t in GOLD_TIMES:
        art = np.asarray(ep.world(t)[0]).astype(int)
        f = GOLD / f"art_{t:05.1f}.png"
        if os.environ.get("BITS_UPDATE_GOLDEN") or not f.exists():
            Image.fromarray(art.astype(np.uint8)).save(f); continue
        ref = np.asarray(Image.open(f).convert("RGB")).astype(int)
        diff = float(np.abs(art - ref).mean()); worst = max(worst, diff)
        assert diff < 2.0, f"regresión visual en t={t}: diferencia media {diff:.2f}"
    print(f"   diferencia máxima con golden: {worst:.3f}")


def test_server_requires_token():
    os.environ["BITS_TOKEN"] = "test-token"
    import importlib, urllib.request, urllib.error
    import studio.server as srvmod
    importlib.reload(srvmod)
    s = srvmod.serve_background(8799)
    try:
        def code(u, h=None):
            try:
                return urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:8799" + u, headers=h or {})).status
            except urllib.error.HTTPError as e:
                return e.code
        assert code("/") == 200
        assert code("/api/voices") == 401
        assert code("/api/voices", {"X-Token": "x"}) == 401
        assert code("/api/voices", {"X-Token": "test-token"}) == 200
    finally:
        s.shutdown()


def test_default_voice_matches_docs():
    from studio.tts import DEFAULT_VOICE
    assert DEFAULT_VOICE == "kokoro:em_alex"
    assert "em_alex" in (ROOT / "README.md").read_text(encoding="utf-8")


if __name__ == "__main__":
    for k, f in list(globals().items()):
        if k.startswith("test_"):
            f(); print("✓", k)
