"""Identidad corporativa (BySP Studios desde v2.0; antes 8bitsMedicine Studios): capa de composición independiente de los motores.

Se aplica sobre el vídeo ya montado, a la resolución FINAL (1080×1920, 2160×3840…), nunca a la rejilla interna
del píxel: la tipografía queda nítida y el motor (cine3d o 2.5D) no cambia. Dos elementos:

- **Marca de agua** permanente (por defecto arriba a la izquierda, dentro de la zona segura de Shorts/TikTok/Reels).
- **Cierre** de 1,5–2 s al final del episodio, dentro de su duración total. Sin introducción corporativa.

Recursos centralizados en `studio/brand/assets/` (tipografías OFL y logotipo original de historiasclinicas.net) y
parámetros en `brand.json`. Un plan/proyecto puede sobrescribirlos con `"brand": {...}`; MCP: get_brand / set_brand /
preview_brand. Las sobrescrituras de sesión se guardan en output/brand.json (nunca en el repositorio).
"""
from __future__ import annotations
import copy
import functools
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "assets"
DEFAULTS = json.loads((HERE / "brand.json").read_text(encoding="utf-8"))
POSITIONS = ("top_left", "top_right", "bottom_left", "bottom_right")
EDITABLE = {  # lo que MCP/planes pueden cambiar, con sus límites (los textos de marca no se editan por MCP)
    "watermark.enabled": bool, "watermark.position": POSITIONS, "watermark.width": (0.15, 0.45),
    "watermark.max_height": (0.03, 0.10), "watermark.opacity": (0.3, 1.0), "watermark.margin_x": (0.02, 0.2),
    "watermark.margin_y": (0.02, 0.3), "watermark.shadow": bool, "watermark.logo_plate": bool,
    "watermark.mode": ("animated", "static"), "watermark.hold": (1.0, 6.0), "watermark.transition": (0.5, 2.0),
    "watermark.symbol_width": (0.08, 0.14), "watermark.lockup_text_width": (0.18, 0.32),
    "watermark.reserve_zone": bool,  # reservar la zona de identidad aunque no se dibuje (composición posterior)
    "end_card.enabled": bool, "end_card.duration": (1.5, 2.0), "end_card.logo_plate": bool,
}


class BrandError(ValueError):
    pass


def _session_file():
    from studio.config import OUTPUT
    return OUTPUT / "brand.json"


def _merge(base, over):
    out = copy.deepcopy(base)
    for path, v in _flatten(over).items():
        if path not in EDITABLE:
            raise BrandError(f"parámetro de marca no editable: {path} (editables: {sorted(EDITABLE)})")
        rule = EDITABLE[path]
        if rule is bool:
            if not isinstance(v, bool):
                raise BrandError(f"{path}: true | false")
        elif isinstance(rule, tuple) and isinstance(rule[0], str):
            if v not in rule:
                raise BrandError(f"{path}: {' | '.join(rule)}")
        else:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or not rule[0] <= v <= rule[1]:
                raise BrandError(f"{path}: número en [{rule[0]}, {rule[1]}]")
            v = float(v)
        sec, key = path.split(".")
        out[sec][key] = v
    return out


def _flatten(d, pre=""):
    out = {}
    for k, v in (d or {}).items():
        if isinstance(v, dict):
            out.update(_flatten(v, f"{pre}{k}."))
        else:
            out[f"{pre}{k}"] = v
    return out


def config(override=None):
    """Configuración efectiva: brand.json ← sobrescrituras de sesión (set_brand) ← las del plan/proyecto."""
    cfg = copy.deepcopy(DEFAULTS)
    f = _session_file()
    if f.exists():
        cfg = _merge(cfg, json.loads(f.read_text(encoding="utf-8")))
    return _merge(cfg, override) if override else cfg


def set_session(changes):
    """Guarda sobrescrituras validadas para las próximas producciones de la sesión."""
    f = _session_file(); cur = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
    flat = {**_flatten(cur), **_flatten(changes)}
    _merge(DEFAULTS, _unflatten(flat))  # valida
    f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(_unflatten(flat), indent=1), encoding="utf-8")
    return config()


def reset_session():
    f = _session_file()
    if f.exists():
        f.unlink()
    return config()


def _unflatten(flat):
    out = {}
    for k, v in flat.items():
        a, b = k.split("."); out.setdefault(a, {})[b] = v
    return out


# ------------------------------------------------------------------ tipografía
@functools.lru_cache(maxsize=64)
def _font(kind, size):
    return ImageFont.truetype(str(ASSETS / DEFAULTS["fonts"][kind]), max(6, int(round(size))))


def _rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def _tracked(d, xy, text, font, fill, tracking):
    """Texto con espaciado entre letras (tracking en px)."""
    x, y = xy
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill); x += font.getlength(ch) + tracking
    return x


def _tracked_width(text, font, tracking):
    return sum(font.getlength(c) for c in text) + tracking * (len(text) - 1)


def _fit_tracking(text, font, width):
    return max(0.0, (width - sum(font.getlength(c) for c in text)) / max(1, len(text) - 1))


def _ink_box(font, text):
    """Caja de tinta real (sin el interlineado): alinea por la tinta, no por la línea tipográfica."""
    return font.getbbox(text)


@functools.lru_cache(maxsize=16)
def _logo(px, plate=False):
    """Logotipo original (sin redibujar). Con `plate`, sobre una placa blanca redondeada: el logo está diseñado para
    fondo claro y sus trazos azul marino desaparecen sobre fondos oscuros."""
    im = Image.open(ASSETS / DEFAULTS["logo"]).convert("RGBA")
    bb = im.getbbox(); im = im.crop(bb)
    inner = px * 0.80 if plate else px
    s = inner / max(im.size)
    im = im.resize((max(1, round(im.width * s)), max(1, round(im.height * s))), Image.LANCZOS)
    if not plate:
        return im
    k = 4; P = int(round(px))  # placa con antialias (4×)
    big = Image.new("L", (P * k, P * k), 0)
    ImageDraw.Draw(big).rounded_rectangle([0, 0, P * k - 1, P * k - 1], radius=int(P * k * 0.22), fill=255)
    tile = Image.new("RGBA", (P, P), (255, 255, 255, 0)); tile.putalpha(big.resize((P, P), Image.LANCZOS))
    tile.alpha_composite(im, ((P - im.width) // 2, (P - im.height) // 2))
    return tile


def _domain_line(img, x, y, size, cfg, logo=True, plate=True):
    """[logo original] historiasclinicas.net — tipografía del ERP; blanco + naranja original sólo en «.net»."""
    d = ImageDraw.Draw(img); f = _font("erp", size)
    a, b = cfg["domain"]; bb = f.getbbox(a + b)
    lx = x
    if logo:
        L = _logo(int(round(size * 1.55)), plate)
        cy = y + (bb[1] + bb[3]) / 2
        img.alpha_composite(L, (int(round(lx)), int(round(cy - L.height / 2))))
        lx += L.width + size * 0.35
    d.text((lx, y), a, font=f, fill=_rgb(cfg["colors"]["text"]) + (255,))
    d.text((lx + f.getlength(a), y), b, font=f, fill=_rgb(cfg["colors"]["net"]) + (255,))
    return lx + f.getlength(a + b) - x


def _domain_width(size, cfg, logo=True, plate=True):
    f = _font("erp", size); a, b = cfg["domain"]
    return (_logo(int(round(size * 1.55)), plate).width + size * 0.35 if logo else 0) + f.getlength(a + b)


# ------------------------------------------------------------------ marca de agua
def watermark_layout(W, H, cfg=None):
    """Tamaños y caja (x, y, w, h) de la marca de agua a resolución final."""
    cfg = cfg or config(); wm = cfg["watermark"]
    bw = W * wm["width"]; hmax = H * wm["max_height"]
    for _ in range(40):
        f1 = _font("display", 10); s1 = 10 * bw / f1.getlength(cfg["name"])  # el nombre ocupa el ancho…
        s1 = min(s1, 100 * bw / _domain_width(30, cfg, plate=wm.get("logo_plate", True)))  # …salvo que el dominio sea más ancho (v2.0 BySP)
        b1 = _font("display", s1).getbbox(cfg["name"]); h1 = b1[3] - b1[1]
        s2 = s1 * 0.36; b2 = _font("display", s2).getbbox("STUDIOS"); h2 = b2[3] - b2[1]
        s3 = s1 * 0.30
        h3 = max(_font("erp", s3).getbbox("hl")[3] - _font("erp", s3).getbbox("hl")[1], s3 * 1.55)
        gap1, gap2 = s1 * 0.10, s1 * 0.16
        total = h1 + gap1 + h2 + gap2 + h3
        if total <= hmax:
            break
        bw *= 0.97  # se reduce el ancho hasta respetar la altura máxima
    pad = 6
    w, h = int(round(bw)) + 2 * pad, int(round(total)) + 2 * pad
    mx, my = W * wm["margin_x"], H * wm["margin_y"]
    pos = wm["position"]
    x = mx - pad if pos.endswith("left") else W - mx - w + pad
    y = my - pad if pos.startswith("top") else H - my - h + pad
    return {"box": [int(round(x)), int(round(y)), w, h], "sizes": [s1, s2, s3], "width": bw, "pad": pad,
            "gaps": [gap1, gap2], "heights": [h1, h2, h3], "height": total}


def watermark(W, H, cfg=None):
    """Capa RGBA (W×H) con la marca de agua (fondo transparente, opacidad de brand.json)."""
    cfg = cfg or config(); L = watermark_layout(W, H, cfg); wm = cfg["watermark"]
    x0, y0, w, h = L["box"]; pad = L["pad"]; s1, s2, s3 = L["sizes"]
    tile = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(tile)
    white = _rgb(cfg["colors"]["text"]) + (255,)
    f1 = _font("display", s1); b1 = f1.getbbox(cfg["name"])
    y = pad - b1[1]; d.text((pad - b1[0] + (L["width"] - (b1[2] - b1[0])) / 2, y), cfg["name"], font=f1, fill=white)  # centrado
    y = pad + L["heights"][0] + L["gaps"][0]
    f2 = _font("display", s2); text2 = cfg["studios"]; b2 = f2.getbbox(text2)
    _tracked(d, (pad, y - b2[1]), text2, f2, white, _fit_tracking(text2, f2, L["width"]))
    y += L["heights"][1] + L["gaps"][1]
    fe = _font("erp", s3); be = fe.getbbox("hl")
    _domain_line(tile, pad, y - be[1] + (L["heights"][2] - (be[3] - be[1])) / 2, s3, cfg, plate=wm.get("logo_plate", True))
    if wm.get("shadow", True):  # sombra suave: legible sobre anatomía clara sin añadir un fondo opaco
        a = np.asarray(tile)[..., 3]
        sh = Image.fromarray(a).filter(ImageFilter.GaussianBlur(max(1.5, s1 * 0.06)))
        sh = Image.fromarray((np.asarray(sh, np.float32) * 0.55).astype(np.uint8))
        shadow = Image.new("RGBA", tile.size, _rgb(cfg["colors"]["shadow"]) + (0,)); shadow.putalpha(sh)
        tile = Image.alpha_composite(shadow, tile)
    arr = np.asarray(tile).copy(); arr[..., 3] = (arr[..., 3].astype(np.float32) * wm["opacity"]).astype(np.uint8)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.alpha_composite(Image.fromarray(arr), (x0, y0))
    return out


def reserved_rect(W, H, cfg=None):
    """Zona que los rótulos y textos del motor deben evitar (marca de agua + margen), o None si está desactivada."""
    cfg = cfg or config()
    if not cfg["watermark"]["enabled"] and not cfg["watermark"].get("reserve_zone", False):
        return None
    # identidad suspendida (dic. 2026): con reserve_zone la zona se reserva aunque no se dibuje, para que una
    # identidad futura pueda componerse sobre el máster limpio sin mover rótulos ni repetir el render
    if _animated(cfg):
        x, y, w, h = anim_layout(W, H, cfg)["box"]; m = int(W * 0.015)
    else:
        x, y, w, h = watermark_layout(W, H, cfg)["box"]; m = int(W * 0.015)
    return [x - m, y - m, x + w + m, y + h + m]


# ------------------------------------------------------------------ cierre
def waves(W, H, t=0.0):
    """v2.0 BySP · ondas azules de la referencia aprobada (cinta de filamentos luminosos en el tercio inferior),
    con deriva lenta. SÓLO para las secuencias corporativas de apertura y cierre, nunca en la marca de agua.
    Devuelve luz aditiva RGB float32 (H×W×3), calculada a media resolución."""
    w, h = max(2, W // 2), max(2, H // 2)
    x = np.linspace(0, 1, w, dtype=np.float32)[None, :]; y = np.arange(h, dtype=np.float32)[:, None]
    acc = np.zeros((h, w), np.float32); haze = np.zeros((h, w), np.float32)
    yc = h * 0.86; amp = h * 0.035
    for i in range(18):
        k = i / 17.0
        yi = (yc + amp * np.sin(2 * np.pi * (x * (0.9 + 0.25 * k) + 0.07 * t) + k * 1.9)
              + h * 0.03 * (k - 0.5) * np.sin(2 * np.pi * (x * 0.55 - 0.04 * t) + 0.8))
        sig = 0.55 + 0.9 * (1 - abs(k - 0.5) * 2)
        acc += (0.35 + 0.65 * np.clip(np.sin(np.pi * x), 0, None) ** 0.6) * np.exp(-((y - yi) ** 2) / (2 * sig ** 2)) * (0.25 + 0.35 * (1 - abs(k - 0.5) * 2))
        if i % 4 == 0: haze += np.exp(-((y - yi) ** 2) / (2 * (h * 0.02) ** 2)) * 0.12
    acc = np.clip(acc, 0, 1.6)
    rgb = acc[..., None] * np.array([70, 150, 255], np.float32) + haze[..., None] * np.array([20, 70, 170], np.float32) \
        + (acc ** 2)[..., None] * np.array([40, 40, 0], np.float32)
    return np.asarray(Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)


def copyright_line(cfg=None):
    """Línea oficial de propiedad intelectual (año y titular configurables en brand.json → copyright)."""
    c = (cfg or config())["copyright"]
    return f"© {c['year']} {c['holder']}. {c['rights']}".strip()


def end_card_layers(W, H, cfg=None, t=0.0, copyright=False):
    """(fondo RGBA, texto RGBA) del cierre a resolución final. Composición editorial centrada. v2.0: ondas azules.
    copyright=True añade la línea de propiedad intelectual, discreta, al pie (sin mover el resto de la composición)."""
    cfg = cfg or config(); col = cfg["colors"]
    bg = Image.new("RGBA", (W, H), _rgb(col["background"]) + (255,))
    # viñeta muy suave: profundidad sin degradados llamativos
    yy, xx = np.mgrid[0:H, 0:W]; r = np.hypot((xx - W / 2) / W, (yy - H * 0.47) / H * 0.9)
    v = np.clip(1.0 - np.maximum(0, r - 0.25) * 0.55, 0.78, 1.0)[..., None]
    base = np.asarray(bg)[..., :3] * v
    if cfg.get("waves", False): base = base + waves(W, H, t)
    bg = Image.fromarray(np.concatenate([np.clip(base, 0, 255).astype(np.uint8), np.full((H, W, 1), 255, np.uint8)], 2))
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tx)
    white = _rgb(col["text"]) + (255,); muted = _rgb(col["muted"]) + (255,)
    bw = W * 0.62
    f1 = _font("display", 10); s1 = 10 * bw / f1.getlength(cfg["name"])
    fit = W * 0.84  # v2.0: con un nombre corto, presentador, crédito y dominio también deben caber
    s1 = min(s1, 100 * fit / _tracked_width(cfg["presenter"], _font("display", 22), 5),
             100 * fit / _domain_width(27, cfg, plate=cfg["end_card"].get("logo_plate", True)),
             100 * fit / _font("display", 100 * cfg["end_card"].get("credit_scale", 0.25)).getlength(cfg["credit"]))
    f1 = _font("display", s1)
    b1 = f1.getbbox(cfg["name"]); h1 = b1[3] - b1[1]
    fp = _font("display", s1 * 0.22); tp = cfg["presenter"]; trp = s1 * 0.05
    fS = _font("display", s1 * 0.30); bS = fS.getbbox(cfg["studios"]); hS = bS[3] - bS[1]
    ft = _font("display", s1 * 0.34)
    fc = _font("display", s1 * cfg["end_card"].get("credit_scale", 0.25))
    s3 = s1 * 0.27
    hp = fp.getbbox(tp)[3] - fp.getbbox(tp)[1]; ht = ft.getbbox(cfg["tagline"])[3] - ft.getbbox(cfg["tagline"])[1]
    hc = fc.getbbox(cfg["credit"])[3] - fc.getbbox(cfg["credit"])[1]; hd = s3 * 1.55
    g = s1 * 0.32
    total = hp + g * 1.3 + h1 + s1 * 0.14 + hS + g * 1.4 + ht + g * 1.6 + hc + g * 1.1 + hd
    y = H * 0.47 - total / 2
    wp = _tracked_width(tp, fp, trp); _tracked(d, ((W - wp) / 2, y - fp.getbbox(tp)[1]), tp, fp, muted, trp); y += hp + g * 1.3
    d.text(((W - (b1[2] - b1[0])) / 2 - b1[0], y - b1[1]), cfg["name"], font=f1, fill=white); y += h1 + s1 * 0.14
    _tracked(d, ((W - bw) / 2, y - bS[1]), cfg["studios"], fS, white, _fit_tracking(cfg["studios"], fS, bw)); y += hS + g * 1.4
    # filete fino: separación editorial
    ly = y - g * 0.7; d.line([(W / 2 - bw * 0.08, ly), (W / 2 + bw * 0.08, ly)], fill=_rgb(col["net"]) + (230,), width=max(1, W // 540))
    bt = ft.getbbox(cfg["tagline"]); d.text(((W - (bt[2] - bt[0])) / 2 - bt[0], y - bt[1]), cfg["tagline"], font=ft, fill=muted)
    y += ht + g * 1.6
    bc = fc.getbbox(cfg["credit"]); d.text(((W - (bc[2] - bc[0])) / 2 - bc[0], y - bc[1]), cfg["credit"], font=fc, fill=muted)
    y += hc + g * 1.1
    pl = cfg["end_card"].get("logo_plate", True)
    wd = _domain_width(s3, cfg, plate=pl); fe = _font("erp", s3); be = fe.getbbox("hl")
    _domain_line(tx, (W - wd) / 2, y + (hd - (be[3] - be[1])) / 2 - be[1], s3, cfg, plate=pl)
    if copyright and cfg.get("copyright", {}).get("enabled", True):
        cc = cfg["copyright"]; line = copyright_line(cfg)
        fr = _font("erp", max(8, s3 * cc.get("scale", 0.42)))
        fr = fr if fr.getlength(line) <= W * 0.84 else _font("erp", fr.size * W * 0.84 / fr.getlength(line))
        br = fr.getbbox(line); d.text(((W - (br[2] - br[0])) / 2 - br[0], H * cc.get("y", 0.935) - br[1]), line, font=fr,
                                      fill=muted[:3] + (200,))
    return bg, tx, {"name_size": s1, "credit_size": fc.size, "credit_ratio": round(fc.size / s1, 3)}


def end_card_frames(W, H, fps, cfg=None, opening=False, duration=None, copyright=None):
    """Secuencia RGBA del cierre: el fondo entra en 0,35 s sobre el último plano, los textos en cascada.
    opening=True (v2.0): la misma composición como apertura corporativa: fondo opaco desde el inicio, textos que
    entran y salen, y fundido final a transparente sobre el episodio."""
    cfg = cfg or config(); D = float(duration or cfg["end_card"]["duration"]); n = max(1, int(round(D * fps)))
    if copyright is None: copyright = not opening  # el copyright sólo va en los créditos finales; misma duración
    bg, tx, _ = end_card_layers(W, H, cfg, copyright=copyright)
    B = np.asarray(bg).astype(np.float32); T = np.asarray(tx).astype(np.float32)
    def ease(u): u = min(1.0, max(0.0, u)); return u * u * (3 - 2 * u)
    for i in range(n):
        t = i / fps
        if cfg.get("waves", False): B = np.asarray(end_card_layers(W, H, cfg, t)[0]).astype(np.float32)  # deriva de las ondas
        ab, at = ease(t / 0.35), ease((t - 0.2) / 0.45)
        if opening: ab, at = 1.0 - ease((t - (D - 0.4)) / 0.4), ease((t - 0.15) / 0.5) * (1.0 - ease((t - (D - 0.55)) / 0.4))
        a_t = T[..., 3:] / 255 * at; a_b = ab
        alpha = np.clip(a_b + a_t[..., 0] * (1 - a_b), 0, 1)
        rgb = np.where(alpha[..., None] > 0, (B[..., :3] * a_b * (1 - a_t) + T[..., :3] * a_t) / np.maximum(alpha[..., None], 1e-6), 0)
        yield Image.fromarray(np.concatenate([np.clip(rgb, 0, 255), alpha[..., None] * 255], 2).astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ composición con ffmpeg
def compose_args(W, H, fps, T, workdir, cfg=None, end_card=True, src="[0:v]", first_input=1):
    """Entradas y filtro ffmpeg que añaden la marca a un vídeo W×H de T s. Devuelve (inputs, filtro, etiqueta)."""
    cfg = cfg or config(); work = Path(workdir); work.mkdir(parents=True, exist_ok=True)
    inputs, chain, cur, k = [], [], src, first_input
    D = float(cfg["end_card"]["duration"])
    card = end_card and cfg["end_card"]["enabled"] and T > D + 0.5
    ts = T - D if card else T + 1
    if cfg["watermark"]["enabled"] and _animated(cfg):
        # marca animada: secuencia RGBA de 0 a hold+transition s (identidad completa → 8BM) y 8BM fijo hasta el cierre
        ad = work / "marca_animada"; ad.mkdir(exist_ok=True)
        for q in ad.glob("*.png"): q.unlink()
        n = 0
        for n, im in enumerate(watermark_anim_frames(W, H, fps, cfg)):
            im.save(ad / f"{n:04d}.png", compress_level=1)
        ta = (n + 1) / fps
        p = work / "marca_8bm.png"; watermark_compact(W, H, cfg).save(p)
        inputs += ["-framerate", str(fps), "-i", str(ad / "%04d.png")]
        chain.append(f"[{k}:v]format=rgba[wa]"); chain.append(f"{cur}[wa]overlay=0:0:eof_action=pass:enable='lt(t,{min(ta, ts):.4f})'[ba]")
        cur = "[ba]"; k += 1
        inputs += ["-loop", "1", "-framerate", str(fps), "-i", str(p)]
        chain.append(f"{cur}[{k}:v]overlay=0:0:shortest=1:enable='between(t,{ta:.4f},{ts:.4f})'[bw]"); cur = "[bw]"; k += 1
    elif cfg["watermark"]["enabled"]:
        p = work / "marca_de_agua.png"; watermark(W, H, cfg).save(p)
        inputs += ["-loop", "1", "-framerate", str(fps), "-i", str(p)]
        chain.append(f"{cur}[{k}:v]overlay=0:0:shortest=1:enable='lt(t,{ts:.4f})'[bw]"); cur = "[bw]"; k += 1
    if card:
        cd = work / "cierre"; cd.mkdir(exist_ok=True)
        for q in cd.glob("*.png"): q.unlink()
        for i, im in enumerate(end_card_frames(W, H, fps, cfg)):
            im.save(cd / f"{i:04d}.png", compress_level=1)
        inputs += ["-framerate", str(fps), "-i", str(cd / "%04d.png")]
        chain.append(f"[{k}:v]format=rgba,setpts=PTS-STARTPTS+{ts:.4f}/TB[card]")
        chain.append(f"{cur}[card]overlay=0:0:eof_action=pass[bc]"); cur = "[bc]"; k += 1
    return inputs, ";".join(chain), cur, {"watermark": cfg["watermark"]["enabled"], "end_card": bool(card),
                                           "end_card_start": round(ts, 3) if card else None}


def _probe(mp4):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(mp4)],
                         capture_output=True, text=True, check=True).stdout
    j = json.loads(out); s = j["streams"][0]; a, b = s["r_frame_rate"].split("/")
    return s["width"], s["height"], float(a) / float(b), float(j["format"]["duration"])


def apply(mp4, cfg=None, crf=16, log=print):
    """Post-composición de un MP4 ya montado (motor 2.5D/remaster): marca de agua + cierre, audio intacto.
    Sustituye el archivo en el mismo sitio y devuelve el informe."""
    cfg = cfg or config(); mp4 = Path(mp4)
    if not (cfg["watermark"]["enabled"] or cfg["end_card"]["enabled"]):
        return {"watermark": False, "end_card": False}
    W, H, fps, T = _probe(mp4)
    work = mp4.parent / ".marca"; inputs, filt, out, rep = compose_args(W, H, round(fps), T, work, cfg)
    tmp = mp4.with_suffix(".marca.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(mp4), *inputs, "-filter_complex", filt, "-map", out, "-map", "0:a?",
           "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-profile:v", "high", "-pix_fmt", "yuv420p",
           "-c:a", "copy", "-movflags", "+faststart", str(tmp)]
    subprocess.run(cmd, check=True); tmp.replace(mp4)
    import shutil; shutil.rmtree(work, ignore_errors=True)
    log(f"[marca] marca de agua {'sí' if rep['watermark'] else 'no'} · cierre {'desde ' + str(rep['end_card_start']) + ' s' if rep['end_card'] else 'no'}")
    return rep


def preview(W=1080, H=1920, background=None, cfg=None, t_card=None, t_mark=None):
    """PNG de verificación: fotograma con la marca de agua (sobre `background` o el fondo corporativo) y,
    si t_card se indica, el cierre en ese instante."""
    cfg = cfg or config()
    base = Image.open(background).convert("RGBA").resize((W, H), Image.NEAREST) if background else \
        Image.new("RGBA", (W, H), _rgb(cfg["colors"]["background"]) + (255,))
    if t_card is not None:
        fps = 30; frames = list(end_card_frames(W, H, fps, cfg)); i = min(len(frames) - 1, int(t_card * fps))
        return Image.alpha_composite(base, frames[i]).convert("RGB")
    if not cfg["watermark"]["enabled"]:
        return base.convert("RGB")
    if _animated(cfg):
        return Image.alpha_composite(base, watermark_at(W, H, 0.0 if t_mark is None else t_mark, cfg)).convert("RGB")
    return Image.alpha_composite(base, watermark(W, H, cfg)).convert("RGB")


# ------------------------------------------------------------------ marca de agua animada (v1.1: 8BM)
def _animated(cfg):
    return cfg["watermark"].get("mode", "static") == "animated" and (ASSETS / cfg.get("symbol", "")).is_file()


@functools.lru_cache(maxsize=4)
def _symbol():
    return Image.open(ASSETS / DEFAULTS["symbol"]).convert("RGBA")


def _ease(u):
    u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)  # smootherstep: sin tirones al empezar/acabar


def anim_layout(W, H, cfg=None):
    """Geometría de la identidad completa (texto | filete | 8BM) y del 8BM compacto, a resolución final."""
    cfg = cfg or config(); wm = cfg["watermark"]; sym = _symbol()
    sw = W * wm["symbol_width"]; sh = sw * sym.height / sym.width
    tcfg = copy.deepcopy(cfg); tcfg["watermark"]["width"] = wm["lockup_text_width"]; tcfg["watermark"]["max_height"] = min(wm["max_height"], sh / H)
    T = watermark_layout(W, H, tcfg)
    mx, my = W * wm["margin_x"], H * wm["margin_y"]
    gap = W * 0.022
    tw, th = T["box"][2], T["box"][3]
    total = tw + gap + sw
    left = wm["position"].endswith("left"); top = wm["position"].startswith("top")
    x0 = mx - T["pad"] if left else W - mx - total
    y0 = my if top else H - my - sh
    text_xy = (x0, y0 + (sh - th) / 2)
    sym_full = (x0 + tw + gap, y0); sym_compact = (mx if left else W - mx - sw, y0)
    box = [int(x0), int(y0 - 2), int(total + 2), int(max(sh, th) + 4)]
    return {"symbol_size": (sw, sh), "text_cfg": tcfg, "text_box": T["box"], "text_xy": text_xy, "divider_x": x0 + tw + gap / 2,
            "sym_full": sym_full, "sym_compact": sym_compact, "box": box, "left": left}


def watermark_at(W, H, t, cfg=None, ss=2):
    """Capa RGBA W×H de la marca en el instante t: 0–hold identidad completa; hold→hold+transición el texto se
    contrae y se desvanece hacia el símbolo y el 8BM se desliza a su posición compacta; después sólo 8BM.
    Se compone a ss× y se reduce con filtro de área: movimiento subpíxel sin parpadeo; tipografía sin deformar
    (sólo escalado uniforme)."""
    cfg = cfg or config(); wm = cfg["watermark"]; L = anim_layout(W, H, cfg)
    tr = wm["transition"]; ut = _ease((t - wm["hold"]) / (tr * 0.5))  # 1.ª mitad: el texto se contrae y se desvanece
    u = _ease((t - wm["hold"] - tr * 0.3) / (tr * 0.7))                 # después: el 8BM se desliza a la esquina
    canvas = Image.new("RGBA", (W * ss, H * ss), (0, 0, 0, 0))
    a_text = 1.0 - ut
    if a_text > 0.002:
        tile = _text_tile(W, H, json.dumps(L["text_cfg"], sort_keys=True))
        sc = 1.0 - 0.3 * ut  # contracción uniforme anclada al lado del símbolo
        tw, th = tile.size; nw, nh = max(1, int(round(tw * sc * ss))), max(1, int(round(th * sc * ss)))
        # v2.0 · nitidez: el bloque de texto se dibuja de forma nativa a ss× (antes: 1× ampliado y reducido de nuevo)
        hi = _text_tile(W * ss, H * ss, json.dumps(L["text_cfg"], sort_keys=True))
        im = hi if (hi.width, hi.height) == (nw, nh) else hi.resize((nw, nh), Image.LANCZOS)
        ax = (L["text_xy"][0] + L["text_box"][2]) if L["left"] else L["text_xy"][0]
        x = ax * ss - nw if L["left"] else ax * ss
        y = (L["text_xy"][1] + th * (1 - sc) / 2) * ss
        arr = np.asarray(im).copy(); arr[..., 3] = (arr[..., 3] * a_text).astype(np.uint8)
        canvas.alpha_composite(Image.fromarray(arr), (int(round(x)), int(round(y))))
        dv = int(round((L["divider_x"] + (L["sym_compact"][0] - L["sym_full"][0]) * u) * ss))
        d = ImageDraw.Draw(canvas); sw, sh = L["symbol_size"]
        d.line([(dv, int((L["sym_full"][1] + sh * 0.18) * ss)), (dv, int((L["sym_full"][1] + sh * 0.82) * ss))],
               fill=(255, 255, 255, int(150 * a_text)), width=max(1, ss))
    sw, sh = L["symbol_size"]
    sx = L["sym_full"][0] + (L["sym_compact"][0] - L["sym_full"][0]) * u; sy = L["sym_full"][1]
    s_img = _symbol().resize((int(round(sw * ss)), int(round(sh * ss))), Image.LANCZOS)
    if wm.get("shadow", True):
        a = s_img.getchannel("A").filter(ImageFilter.GaussianBlur(max(1.5, sw * ss * 0.03)))
        shd = Image.new("RGBA", s_img.size, _rgb(cfg["colors"]["shadow"]) + (0,)); shd.putalpha(a.point(lambda v: int(v * 0.5)))
        canvas.alpha_composite(shd, (int(round(sx * ss)), int(round(sy * ss))))
    canvas.alpha_composite(s_img, (int(round(sx * ss)), int(round(sy * ss))))
    out = canvas.resize((W, H), Image.BOX)
    arr = np.asarray(out).copy(); arr[..., 3] = (arr[..., 3].astype(np.float32) * wm["opacity"]).astype(np.uint8)
    return Image.fromarray(arr)


@functools.lru_cache(maxsize=4)
def _text_tile(W, H, tcfg_json):
    """Bloque «8bitsMedicine / STUDIOS / [logo] historiasclinicas.net» recortado (la marca v1.0, sin opacidad)."""
    tcfg = json.loads(tcfg_json); tcfg["watermark"]["opacity"] = 1.0
    full = watermark(W, H, tcfg); x, y, w, h = watermark_layout(W, H, tcfg)["box"]
    return full.crop((x, y, x + w, y + h))


def watermark_anim_frames(W, H, fps, cfg=None):
    cfg = cfg or config(); wm = cfg["watermark"]; n = int(round((wm["hold"] + wm["transition"]) * fps))
    for i in range(n):
        yield watermark_at(W, H, i / fps, cfg)


def watermark_compact(W, H, cfg=None):
    cfg = cfg or config(); wm = cfg["watermark"]
    return watermark_at(W, H, wm["hold"] + wm["transition"] + 1.0, cfg)


# ------------------------------------------------------------------ descripción de YouTube
def third_party_credits(plan=None, cfg=None):
    """Atribuciones de recursos de terceros que aplican a un plan (brand.json → third_party)."""
    cfg = cfg or config(); txt = json.dumps(plan or {}, ensure_ascii=False)
    nih = '"embryo_cs16"' in txt and ('"version": "1.2"' in txt or "body_volume" in txt)
    ok = {"always": True, "narration": bool(plan and any(s.get("narration") for s in plan.get("shots", []))),
          "embryo_cs16_nih": nih}
    return [x["text"] for x in cfg.get("third_party", []) if ok.get(x["applies"], False)]


def youtube_description(title, summary="", references=(), plan=None, cfg=None):
    """Plantilla de descripción de YouTube: resumen, referencias, atribuciones de terceros y copyright oficial."""
    cfg = cfg or config(); out = [title, "", summary.strip()] if summary else [title]
    if references: out += ["", "Referencias:"] + [f"• {r}" for r in references]
    tp = third_party_credits(plan, cfg)
    if tp: out += ["", "Recursos de terceros:"] + [f"• {r}" for r in tp]
    out += ["", f"{cfg['brand']} · {cfg['credit']} · {''.join(cfg['domain'])}", copyright_line(cfg)]
    return "\n".join(out).strip() + "\n"


# ------------------------------------------------------------------ apertura académica (plantilla permanente)
def jerarquia_lineas(j):
    """Jerarquía académica → [(rol, texto)]: asignatura · capítulo NN + título · episodio NN + título.
    j = {"asignatura": str, "capitulo": {"n": int, "titulo": str}, "episodio": {"n": int, "titulo": str}}"""
    for k in ("asignatura", "capitulo", "episodio"):
        if not j.get(k): raise ValueError(f"jerarquía académica incompleta: falta «{k}»")
    return [("asignatura", j["asignatura"].lower()),
            ("etiqueta", f"capítulo {int(j['capitulo']['n']):02d}"), ("titulo", j["capitulo"]["titulo"]),
            ("etiqueta", f"episodio {int(j['episodio']['n']):02d}"), ("titulo", j["episodio"]["titulo"])]


def academic_opening(W, H, j, cfg=None, background=None, t=None):
    """Apertura académica (fotograma RGB). Fondo azul marino (o un fotograma del episodio, oscurecido y desenfocado);
    asignatura y etiquetas en Instrument Sans minúscula espaciada; títulos en Cormorant Garamond.
    t (s) anima la entrada en cascada; None = fotograma completo."""
    cfg = cfg or config(); col = cfg["colors"]
    bg = Image.new("RGB", (W, H), _rgb(col["background"]))
    if background is not None:
        b = (Image.fromarray(background) if isinstance(background, np.ndarray) else background).convert("RGB").resize((W, H), Image.LANCZOS)
        b = b.filter(ImageFilter.GaussianBlur(W / 90)); arr = np.asarray(b, np.float32) * 0.32 + np.asarray(bg, np.float32) * 0.68
        bg = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(tx)
    white = _rgb(col["text"]); muted = _rgb(col["muted"]); net = _rgb(col["net"])
    u = W / 1080; L = jerarquia_lineas(j)
    fa, fe, ft = _font("erp", 30 * u), _font("erp", 24 * u), _font("display", 66 * u)
    rows = []
    for rol, s in L:
        f = {"asignatura": fa, "etiqueta": fe, "titulo": ft}[rol]
        tr = {"asignatura": 9 * u, "etiqueta": 6 * u, "titulo": 0}[rol]
        if rol == "titulo" and f.getlength(s) > W * 0.82: f = _font("display", 66 * u * W * 0.82 / f.getlength(s))
        bb = f.getbbox(s); rows.append((rol, s, f, tr, bb[3] - bb[1], bb))
    gap = {"asignatura": 120 * u, "etiqueta": 26 * u, "titulo": 84 * u}
    total = sum(h + gap[r] for r, _, _, _, h, _ in rows) - gap[rows[-1][0]]
    y = H * 0.46 - total / 2; x0 = W * 0.12; out_a = []
    for i, (rol, s, f, tr, h, bb) in enumerate(rows):
        a = 1.0 if t is None else min(1.0, max(0.0, (t - 0.3 - i * 0.35) / 0.6)); a = a * a * (3 - 2 * a)
        fill = (white if rol == "titulo" else muted) + (int(255 * a),)
        _tracked(d, (x0, y - bb[1] + (1 - a) * 12 * u), s, f, fill, tr)
        if rol == "asignatura":  # filete naranja bajo la asignatura (acento de la identidad)
            ly = y + h + 46 * u; d.line([(x0, ly), (x0 + 70 * u * a, ly)], fill=net + (int(230 * a),), width=max(1, round(2 * u)))
        y += h + gap[rol]
    return Image.alpha_composite(bg.convert("RGBA"), tx).convert("RGB")
