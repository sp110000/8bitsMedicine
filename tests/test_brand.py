"""Identidad corporativa BySP Studios (antes 8bitsMedicine Studios): capa de composición independiente de los motores."""
import hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
import pytest
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio import brand, ops

W, H = 1080, 1920


@pytest.fixture(autouse=True)
def _no_session(monkeypatch, tmp_path):
    monkeypatch.setattr(brand, "_session_file", lambda: tmp_path / "brand.json")


def test_official_assets_are_the_originals_with_licenses():
    a = brand.ASSETS
    assert hashlib.sha256((a / "logo_historiasclinicas_net.png").read_bytes()).hexdigest() == \
        "5188ee8a4772c2f84cbaf4350d855ac72d6fa1b8510651613de900d339248e16"  # assets/marca/logo.png del ERP
    assert "SIL Open Font License" in (a / "OFL-CormorantGaramond.txt").read_text(encoding="utf-8")
    assert "SIL Open Font License" in (a / "OFL-InstrumentSans.txt").read_text(encoding="utf-8")
    assert brand._font("display", 40).getname() == ("Cormorant Garamond", "SemiBold")
    assert brand._font("erp", 40).getname() == ("Instrument Sans", "SemiBold")


def test_watermark_size_opacity_transparency_and_position():
    cfg = brand.config(); L = brand.watermark_layout(W, H, cfg)
    assert L["width"] <= 0.30 * W + 1 and L["height"] <= 0.06 * H + 1  # la altura máxima puede reducir el ancho
    a = np.asarray(brand.watermark(W, H, cfg))[..., 3]
    assert a.max() <= round(0.90 * 255) + 1  # opacidad 90 %
    x, y, w, h = L["box"]; outside = a.copy(); outside[y:y + h, x:x + w] = 0
    assert outside.max() == 0  # fondo transparente fuera de la marca
    assert x < W * 0.1 and 0.08 * H < y < 0.15 * H  # arriba a la izquierda, bajo la barra superior de las plataformas
    cfg2 = brand.config({"watermark": {"position": "top_right"}})
    assert brand.watermark_layout(W, H, cfg2)["box"][0] > W / 2
    assert brand.reserved_rect(W, H, brand.config({"watermark": {"enabled": False, "reserve_zone": False}})) is None
    assert brand.reserved_rect(W, H, brand.config({"watermark": {"enabled": False}})) is not None  # zona reservada por defecto (identidad suspendida)


def test_watermark_is_native_resolution_not_pixel_grid():
    a = np.asarray(brand.watermark(2160, 3840))[..., 3]
    assert len(np.unique(a)) > 20  # tipografía con antialias a la resolución final (no bloques de píxel)


def test_end_card_credit_is_quarter_of_brand_size_and_duration_limits():
    _, tx, info = brand.end_card_layers(W, H)
    assert 0.22 <= info["credit_ratio"] <= 0.28
    frames = list(brand.end_card_frames(W, H, 30))
    assert 45 <= len(frames) <= 60  # 1,5–2 s
    last = np.asarray(frames[-1]); assert last[..., 3].min() == 255  # termina opaco
    assert tuple(last[5, 5, :3]) == pytest.approx(brand._rgb("#071321"), abs=12)
    for bad in ({"end_card": {"duration": 3}}, {"watermark": {"opacity": 2}}, {"name": "otro"}, {"watermark": {"position": "centro"}}):
        with pytest.raises(brand.BrandError):
            brand.config(bad)


def test_session_settings_and_mcp_ops():
    assert ops.set_brand(watermark={"position": "bottom_left", "opacity": 0.8})["config"]["watermark"]["position"] == "bottom_left"
    assert brand.config()["watermark"]["opacity"] == 0.8
    assert ops.set_brand(reset=True)["config"]["watermark"]["position"] == "top_left"
    g = ops.get_brand(); assert "watermark.position" in g["editable"] and "name" not in g["editable"]
    with pytest.raises(ops.OpError):
        ops.preview_brand(background="/etc/passwd")


def test_apply_keeps_duration_and_audio_and_ends_on_card(tmp_path):
    src = tmp_path / "v.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "testsrc2=size=270x480:rate=12:duration=4",
                    "-f", "lavfi", "-i", "sine=frequency=440:duration=4", "-shortest", "-pix_fmt", "yuv420p", str(src)], check=True)
    ref = tmp_path / "ref.png"; subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.5", "-i", str(src), "-frames:v", "1", str(ref)], check=True)
    # identidad suspendida por defecto: la post-composición sobre un máster limpio sigue disponible para la identidad futura
    rep = brand.apply(src, brand.config({"watermark": {"enabled": True}, "end_card": {"enabled": True}}), log=lambda *a: None)
    assert rep["end_card"] and abs(rep["end_card_start"] - 2.2) < 0.1
    W_, H_, fps, T = brand._probe(src); assert (W_, H_) == (270, 480) and abs(T - 4) < 0.15
    st = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(src)],
                        capture_output=True, text=True).stdout.split()
    assert "audio" in st
    out = tmp_path / "f.png"; subprocess.run(["ffmpeg", "-v", "error", "-ss", "0.5", "-i", str(src), "-frames:v", "1", str(out)], check=True)
    x, y, w, h = brand.watermark_layout(270, 480)["box"]
    a, b = np.asarray(Image.open(ref), np.int16), np.asarray(Image.open(out), np.int16)
    assert np.abs(a[y:y + h, x:x + w] - b[y:y + h, x:x + w]).mean() > 8  # la marca está
    assert np.abs(a[-60:, -60:] - b[-60:, -60:]).mean() < 4             # el resto del cuadro no cambia
    end = tmp_path / "e.png"; subprocess.run(["ffmpeg", "-v", "error", "-sseof", "-0.1", "-i", str(src), "-frames:v", "1", str(end)], check=True)
    e = np.asarray(Image.open(end), np.int16); assert np.abs(e[5, 5] - np.array(brand._rgb("#071321"))).max() < 16


def test_plan_brand_override_is_validated():
    from studio.cine3d import director
    p = json.loads((ROOT / "samples/v81_multiescala/plan.json").read_text(encoding="utf-8"))
    p["brand"] = {"watermark": {"opacity": 9}}
    with pytest.raises(director.PlanError, match="brand"):
        director.validate(p)
    p["brand"] = {"watermark": {"position": "top_right"}}
    assert director.validate(p)[0]["brand"]["watermark"]["position"] == "top_right"


def test_marca_animada_8bm():
    """v1.1: identidad completa 0–3 s → transición 3–4 s → sólo 8BM (≈11 % del ancho), estable fuera de la transición."""
    import numpy as np
    from studio import brand
    c = brand.config(); W, H = 1080, 1920
    assert c["watermark"]["mode"] == "animated"
    L = brand.anim_layout(W, H, c)
    assert abs(L["symbol_size"][0] / W - 0.11) < 0.005
    a0, a1 = np.asarray(brand.watermark_at(W, H, 0.5, c)), np.asarray(brand.watermark_at(W, H, 2.5, c))
    b0, b1 = np.asarray(brand.watermark_at(W, H, 4.2, c)), np.asarray(brand.watermark_at(W, H, 9.0, c))
    assert (a0 == a1).all() and (b0 == b1).all()          # sin parpadeo antes y después de la transición
    assert a0[..., 3].astype(bool).sum() > 1.8 * b0[..., 3].astype(bool).sum()  # el texto desaparece
    assert a0[..., 3].max() <= int(255 * 0.9) + 1        # opacidad 90 %
    st = brand.config({"watermark": {"mode": "static"}})  # producciones anteriores: marca v1.0 intacta
    assert brand.reserved_rect(W, H, st) is not None


def test_identidad_suspendida_por_defecto_y_zona_reservada():
    """Dic. 2026: sin marca de agua ni cierre por defecto; la zona de identidad sigue reservada para componerla después."""
    cfg = brand.config()
    assert not cfg["watermark"]["enabled"] and not cfg["end_card"]["enabled"]
    on = brand.config({"watermark": {"enabled": True}})
    assert brand.reserved_rect(1080, 1920, cfg) == brand.reserved_rect(1080, 1920, on)  # mismos rótulos con o sin identidad
    assert cfg["author"] == "Santiago Polo, MD"


def test_identidad_bysp_capa_independiente():
    cfg = brand.config()
    assert cfg["name"] == "BySP" and cfg["studios"] == "STUDIOS" and cfg["domain"] == ["historiasclinicas", ".net"]
    assert cfg["symbol"] == "logo_bysp.png" and (brand.ASSETS / cfg["symbol"]).is_file() and cfg["tagline"] == ""
    assert cfg["author"] == "Santiago Polo, MD"
    assert not cfg["watermark"]["enabled"] and not cfg["end_card"]["enabled"]  # másteres limpios por defecto
    _, tx, _ = brand.end_card_layers(W, H)
    a = np.asarray(tx)[..., 3]; m = int(W * 0.03)
    assert a[:, :m].max() == 0 and a[:, -m:].max() == 0  # ningún texto del cierre se sale del cuadro


def test_ondas_solo_en_secuencias_corporativas():
    bg, _, _ = brand.end_card_layers(W, H)
    b = np.asarray(bg)[..., 2].astype(int)
    assert b[int(H * 0.86)].max() > b[int(H * 0.5)].max() + 60  # ondas azules en el tercio inferior del cierre
    cfg = brand.config({"watermark": {"enabled": True}})
    for t in (0.0, 5.0):
        a = np.asarray(brand.watermark_at(W, H, t, cfg))[..., 3]
        assert a[int(H * 0.3):].max() == 0  # la marca de agua sigue transparente fuera de su zona: sin ondas
    op = list(brand.end_card_frames(W, H, 10, brand.config(), opening=True, duration=3.0))
    assert np.asarray(op[0])[..., 3].min() == 255 and np.asarray(op[-1])[..., 3].max() < 40  # apertura: opaca → transparente


def test_copyright_oficial_solo_en_creditos_finales():
    from studio import brand
    c = brand.config(); assert brand.copyright_line(c) == "© 2026 Santiago Polo Ballesteros. All rights reserved."
    c2 = json.loads(json.dumps(c)); c2["copyright"]["year"] = 2027; c2["copyright"]["holder"] = "X"
    assert brand.copyright_line(c2) == "© 2027 X. All rights reserved."  # parámetros configurables
    W, H = 270, 480
    a = np.asarray(brand.end_card_layers(W, H, c)[1]); b = np.asarray(brand.end_card_layers(W, H, c, copyright=True)[1])
    diff = np.argwhere((a != b).any(2)); assert len(diff) and diff[:, 0].min() > H * 0.85  # sólo al pie
    assert len(list(brand.end_card_frames(W, H, 10, c))) == round(c["end_card"]["duration"] * 10)  # misma duración
    op = np.asarray(list(brand.end_card_frames(W, H, 10, c, opening=True, duration=1.0))[5])
    opn = np.asarray(list(brand.end_card_frames(W, H, 10, c, opening=True, duration=1.0, copyright=False))[5])
    assert (op == opn).all()  # la apertura no lleva copyright
    assert not c["watermark"]["enabled"] and not c["end_card"]["enabled"]  # másteres limpios


def test_descripcion_youtube_con_terceros_y_copyright():
    from studio import brand
    P = json.loads((ROOT / "plans" / "ep00" / "ep00_prologo.json").read_text(encoding="utf-8"))
    d = brand.youtube_description("EP00", "Resumen", ["Ref A"], P)
    assert d.rstrip().endswith("© 2026 Santiago Polo Ballesteros. All rights reserved.")
    assert "SIL Open Font License" in d and "CC BY 4.0" in d and "Apache-2.0" in d and "• Ref A" in d
    assert "CC BY 4.0" not in brand.youtube_description("X", plan={"shots": []})


def test_apertura_cine_jerarquia_y_guion():
    from studio.brand import apertura_cine as ac
    j = {"asignatura": "Embriología", "capitulo": {"n": 1, "titulo": "Células germinales primordiales"}, "episodio": {"n": 0, "titulo": "Prólogo"}}
    tx = ac.text_field(j); assert tx.shape[2] == 3 and (tx[..., 0] < 0).any() and (tx[..., 1] < 0).any() and (tx[..., 2] < 0).any()
    assert (tx[..., 0] < 0).sum() > (tx[..., 1] < 0).sum()  # la asignatura domina la composición
    s0, s1 = ac.state(0.0), ac.state(ac.DUR)
    assert s0["revc"] == 0 and s1["revc"] == 1 and s1["reve"] == 1 and s0["eye"][2] > 100
