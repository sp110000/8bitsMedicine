"""Identidad conjunta definitiva «BySP | VideoScope FILMS» (diseño aprobado por el director).

No se redibuja: se extrae de la referencia aprobada (assets/videoscope_films_ref.jpg) separando el fondo azul marino
(desmezcla de alfa), de modo que composición, proporciones y tipografía son las del original.
- lockup(): identidad RGBA con fondo transparente (para escenas médicas).
- watermark_at(W, H, t): marca de agua animada en la esquina superior derecha. Transición inicial (0–1,2 s): entra el
  símbolo, crece el filete y aparece el texto; después la identidad COMPLETA permanece fija (no se reduce al símbolo).
- card(W, H): la identidad sobre su azul marino corporativo, para composiciones corporativas (cierre).
"""
import functools
from pathlib import Path
import numpy as np
from PIL import Image
REF = Path(__file__).parent / "assets/videoscope_films_ref.jpg"
NAVY = (7, 19, 33)
BOX = (40, 48, 756, 324)            # recorte con aire alrededor de la tinta (53–741 × 62–310)
DIV = (0.400, 0.450)                 # franja del filete vertical (fracción del ancho del recorte): separa símbolo y texto


@functools.lru_cache(maxsize=1)
def lockup():
    p = np.asarray(Image.open(REF).convert("RGB").crop(BOX)).astype(np.float32); bg = np.array(NAVY, np.float32)
    a = np.clip(((p - bg) / (255 - bg)).max(2), 0, 1)
    a = np.where(a < 0.06, 0, (a - 0.06) / 0.94)                 # quita el grano de compresión del fondo
    rgb = np.clip(bg + (p - bg) / np.maximum(a[..., None], 1e-3), 0, 255)
    return Image.fromarray(np.dstack([rgb, a * 255]).astype(np.uint8), "RGBA")


def _scaled(w):
    L = lockup(); return L.resize((int(w), int(round(L.height * w / L.width))), Image.LANCZOS)


def _ease(u):
    u = min(1.0, max(0.0, u)); return u * u * u * (u * (6 * u - 15) + 10)


def reveal(L, t, opacity=1.0):
    """Transición inicial (≈1,2 s): símbolo → filete (crece desde el centro) → texto (revelado desde el filete)."""
    w, h = L.size; arr = np.asarray(L).astype(np.float32); A = arr[..., 3] / 255; xs = np.arange(w)[None, :] / w
    s, d, tx = _ease(t / 0.5), _ease((t - 0.35) / 0.4), _ease((t - 0.55) / 0.65)
    yy = np.abs(np.arange(h)[:, None] / h - 0.5) * 2
    k = (xs < DIV[0]) * s + ((xs >= DIV[0]) & (xs < DIV[1])) * (yy <= d) * d + (xs >= DIV[1]) * tx * ((xs - DIV[1]) / (1 - DIV[1]) <= tx * 1.15)
    arr[..., 3] = np.clip(A * k * opacity, 0, 1) * 255; return Image.fromarray(arr.astype(np.uint8), "RGBA")


def watermark_at(W, H, t, width=0.30, margin_x=0.055, margin_y=0.11, opacity=0.85, shadow=True):
    """Capa W×H, esquina superior derecha. Tamaño discreto (30 % del ancho), márgenes de seguridad, sin fondo."""
    L = _scaled(W * width); x0, y0 = int(W - W * margin_x - L.width), int(H * margin_y)
    im = reveal(L, t, opacity); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shadow:
        from PIL import ImageFilter
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.55)))
        lay.alpha_composite(sh, (x0 + 1, y0 + 2))
    lay.alpha_composite(im, (x0, y0)); return lay


def card_at(W, H, t, width=0.62, y=None):
    """Cierre corporativo: la identidad entra con la misma transición sobre su azul marino."""
    c = Image.new("RGBA", (W, H), NAVY + (255,)); L = _scaled(W * width)
    c.alpha_composite(reveal(L, t), ((W - L.width) // 2, int(y if y is not None else (H - L.height) / 2))); return c


def card(W, H, width=0.62, y=None):
    """Identidad sobre azul marino (cierre corporativo)."""
    c = Image.new("RGBA", (W, H), NAVY + (255,)); L = _scaled(W * width)
    c.alpha_composite(L, ((W - L.width) // 2, int(y if y is not None else (H - L.height) / 2))); return c


# ------------------------------------------------------------------ historiasclinicas.net (estándar corporativo)
def _hc(size):
    """Logotipo ORIGINAL de historiasclinicas.net + dominio, con el renderizador corporativo existente (brand._domain_line):
    la placa blanca es la del recurso original (sus trazos azul marino desaparecen sobre fondo oscuro). Sin fondo."""
    from studio import brand
    cfg = brand.config(); w = int(brand._domain_width(size, cfg) + 4); h = int(size * 2.2)
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); brand._domain_line(im, 2, h * 0.5 - size * 0.62, size, cfg)
    return im.crop(im.getbbox())


def hc_at(W, H, t, size=0.029, margin_x=0.055, margin_y=0.11, width=0.30, opacity=0.85, shadow=True):
    """Esquina superior izquierda, centrado verticalmente con BySP | VideoScope FILMS; entra con un fundido breve
    al compás de la transición aprobada (0,3–0,9 s). Capa W×H transparente."""
    L = _hc(W * size); lh = _scaled(W * width).height
    x0, y0 = int(W * margin_x), int(H * margin_y + (lh - L.height) / 2)
    a = _ease((t - 0.3) / 0.6) * opacity; arr = np.asarray(L).astype(np.float32); arr[..., 3] *= a
    im = Image.fromarray(arr.astype(np.uint8), "RGBA"); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if shadow:
        from PIL import ImageFilter
        sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sh.putalpha(im.getchannel("A").filter(ImageFilter.GaussianBlur(4)).point(lambda v: int(v * 0.55)))
        lay.alpha_composite(sh, (x0 + 1, y0 + 2))
    lay.alpha_composite(im, (x0, y0)); return lay


def corporate_at(W, H, t):
    """Capa corporativa completa del episodio: historiasclinicas.net (sup. izq.) + BySP | VideoScope FILMS (sup. der.)."""
    lay = hc_at(W, H, t); lay.alpha_composite(watermark_at(W, H, t)); return lay


def closing_at(W, H, t, cl=None):
    """Cierre corporativo aprobado (misma animación y duración) + historiasclinicas.net centrado debajo."""
    from PIL import ImageDraw
    from studio.cine3d import anotaciones as an
    im = card_at(W, H, t - 0.2); L = _hc(W * 0.036); a = _ease((t - 1.2) / 0.5)
    arr = np.asarray(L).astype(np.float32); arr[..., 3] *= a; Lw = _scaled(W * 0.62).height
    im.alpha_composite(Image.fromarray(arr.astype(np.uint8), "RGBA"), ((W - L.width) // 2, int((H + Lw) / 2 + H * 0.045)))
    if cl:
        ImageDraw.Draw(im).text((W / 2, H * 0.833), cl, font=an.font(24), fill=(150, 160, 178, int(255 * a)), anchor="mm")
    return im
