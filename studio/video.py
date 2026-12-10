"""Render vertical 1080×1920 @30 fps con Pillow → FFmpeg (H.264 + AAC).

Diseño «8-bit clínico»: fondo oscuro con rejilla de píxeles, titular por escena,
viñetas que aparecen sincronizadas con la frase narrada y subtítulos con
resaltado progresivo de palabras. Los frames se envían crudos a FFmpeg por stdin
(sin archivos intermedios: apto para Colab y tablets con poco disco)."""
from __future__ import annotations
import functools, math, subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from .config import VIDEO_W as W, VIDEO_H as H, FPS, ROOT

FONT_DIRS = ["/usr/share/fonts/truetype/dejavu", "/usr/share/fonts/truetype/liberation", str(ROOT / "assets" / "fonts")]
FONT_CANDIDATES = {"bold": ["DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"],
                   "regular": ["DejaVuSans.ttf", "LiberationSans-Regular.ttf"],
                   "mono": ["DejaVuSansMono-Bold.ttf", "LiberationMono-Bold.ttf"]}

@functools.lru_cache(maxsize=64)
def font(kind, size):
    for d in FONT_DIRS:
        for n in FONT_CANDIDATES[kind]:
            p = Path(d) / n
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default(size)

def hex2rgb(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def wrap(text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur); cur = w
    return lines + ([cur] if cur else [])

ease = lambda x: 1 - (1 - max(0.0, min(1.0, x))) ** 3

class Theme:
    def __init__(self, d):
        self.bg1 = hex2rgb(d.get("bg1", "#0b1026")); self.bg2 = hex2rgb(d.get("bg2", "#1b0f3a"))
        self.accent = hex2rgb(d.get("accent", "#34e8c4")); self.accent2 = hex2rgb(d.get("accent2", "#ff5d8f"))
        self.text = hex2rgb(d.get("text", "#f4f6ff")); self.muted = hex2rgb(d.get("muted", "#9aa3c7"))
        self.brand = d.get("brand", "8bitsMedicine")

def _background(th: Theme, title: str):
    img = Image.new("RGB", (W, H)); px = ImageDraw.Draw(img)
    for y in range(0, H, 8):  # degradado en bandas de 8 px: estética pixelada
        k = y / H; c = tuple(int(a + (b - a) * k) for a, b in zip(th.bg1, th.bg2))
        px.rectangle([0, y, W, y + 8], fill=c)
    grid = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(grid)
    for x in range(0, W, 40): g.line([x, 0, x, H], fill=(255, 255, 255, 10))
    for y in range(0, H, 40): g.line([0, y, W, y], fill=(255, 255, 255, 10))
    img.paste(grid, (0, 0), grid); d = ImageDraw.Draw(img)
    # marca
    s = 12
    for i in (1, 3, 4, 5, 7):  # cruz médica de 3×3 píxeles
            d.rectangle([60 + (i % 3) * s, 70 + (i // 3) * s, 60 + (i % 3) * s + s - 2, 70 + (i // 3) * s + s - 2], fill=th.accent2)
    d.text((112, 66), th.brand, font=font("mono", 40), fill=th.text)
    tl = wrap(title.upper(), font("mono", 26), W - 160)
    d.text((62, 128), tl[0] if tl else "", font=font("mono", 26), fill=th.muted)
    return img

def _scene_layers(sc, idx, n, th):
    head = Image.new("RGBA", (W, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(head)
    chip = f"{idx + 1:02d}/{n:02d}"
    d.rectangle([60, 10, 60 + font("mono", 32).getlength(chip) + 36, 66], fill=th.accent)
    d.text((78, 16), chip, font=font("mono", 32), fill=th.bg1)
    f = font("bold", 78); y = 100
    for ln in wrap(sc.get("heading", ""), f, W - 140)[:4]:
        d.text((60, y), ln, font=f, fill=th.text); y += 96
    d.rectangle([60, y + 14, 220, y + 26], fill=th.accent2)
    bullets = []
    fb = font("regular", 50)
    for b in sc.get("bullets", []):
        lines = wrap(b, fb, W - 220)
        im = Image.new("RGBA", (W, 64 * len(lines) + 30), (0, 0, 0, 0)); bd = ImageDraw.Draw(im)
        bd.rectangle([70, 22, 94, 46], fill=th.accent)
        for k, ln in enumerate(lines): bd.text((130, 8 + 64 * k), ln, font=fb, fill=th.text)
        bullets.append(im)
    image = None
    if sc.get("image") and Path(sc["image"]).exists():
        image = Image.open(sc["image"]).convert("RGBA"); image.thumbnail((W - 120, 560))
    return {"head": head, "head_h": y + 40, "bullets": bullets, "image": image}

def _alpha(im, a):
    if a >= 1: return im
    im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * a))); return im

CELL = ["..####..", ".#oooo#.", "#oo##oo#", "#o####o#", "#o####o#", "#oo##oo#", ".#oooo#.", "..####.."]

@functools.lru_cache(maxsize=8)
def cell_sprite(rgb, px=10):
    im = Image.new("RGBA", (8 * px, 8 * px), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for y, row in enumerate(CELL):
        for x, c in enumerate(row):
            if c != ".":
                col = rgb + (255,) if c == "#" else tuple(int(v * 0.45) for v in rgb) + (200,)
                d.rectangle([x * px, y * px, x * px + px - 1, y * px + px - 1], fill=col)
    return im

def draw_cells(fr, t, top, bottom, th, n=7):
    """Células 8-bit migrando de izquierda a derecha (decorativo, determinista)."""
    if bottom - top < 140: return
    for k in range(n):
        spr = cell_sprite(th.accent if k % 3 else th.accent2, 8 + (k % 3) * 2)
        sp = 60 + 23 * ((k * 37) % 5)
        x = int((k * 211 + t * sp) % (W + 200)) - 100
        y = int(top + (bottom - top - spr.height) * (0.5 + 0.42 * math.sin(t * 0.9 + k * 1.7)))
        fr.paste(spr, (x, y), spr)

def draw_outro(fr, d, t, t0, project, th):
    a = ease((t - t0) / 0.5)
    ov = Image.new("RGBA", (W, H), th.bg1 + (int(255 * a),)); fr.paste(ov, (0, 0), ov)
    d.text((60, 300), "EN RESUMEN", font=font("mono", 44), fill=th.accent)
    y = 400
    for i, sc in enumerate(project["scenes"]):
        ai = ease((t - t0 - 0.3 - 0.35 * i) / 0.35)
        if ai <= 0: continue
        x = int(60 + (1 - ai) * 60)
        d.rectangle([x, y + 14, x + 30, y + 44], fill=th.accent2)
        for k, ln in enumerate(wrap(sc.get("heading", ""), font("bold", 54), W - 220)[:2]):
            d.text((x + 60, y + 64 * k), ln, font=font("bold", 54), fill=th.text)
        y += 64 * min(2, len(wrap(sc.get("heading", ""), font("bold", 54), W - 220))) + 40
    cta = project.get("cta", "Sigue a 8bitsMedicine para más medicina en 60 segundos")
    for k, ln in enumerate(wrap(cta, font("mono", 38), W - 160)):
        d.text((60, H - 520 + 52 * k), ln, font=font("mono", 38), fill=th.accent)

def render(project, timeline, audio_path, out_path, log=print):
    th = Theme(project.get("theme", {})); scenes = project["scenes"]; T = timeline["duration"]
    bg = _background(th, project.get("title", ""))
    layers = [_scene_layers(sc, i, len(scenes), th) for i, sc in enumerate(scenes)]
    # subtítulos preformateados
    fs = font("bold", 50)
    subs = [(s, wrap(s["text"], fs, W - 200)[:4]) for sc in timeline["scenes"] for s in sc["sentences"]]
    nframes = int(round(T * FPS))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "pipe:0",
           "-i", str(audio_path), "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", project.get("preset", "veryfast"),
           "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-af", "loudnorm=I=-14:TP=-1.5",
           "-t", f"{T:.3f}", "-movflags", "+faststart", str(out_path)]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for fi in range(nframes):
            t = fi / FPS
            si = max(i for i, s in enumerate(timeline["scenes"]) if s["start"] <= t + 1e-6)
            tsc = timeline["scenes"][si]; L = layers[si]; local = t - tsc["start"]
            fr = bg.copy()
            a = ease(local / 0.45); dx = int((1 - a) * 80)
            fr.paste(_alpha(L["head"], a), (dx, 220), _alpha(L["head"], a))
            y = 220 + L["head_h"] + 10
            if L["image"] is not None:
                im = _alpha(L["image"], a); fr.paste(im, ((W - im.width) // 2, y), im); y += im.height + 30
            sents = tsc["sentences"]; nb = len(L["bullets"])
            for j, b in enumerate(L["bullets"]):
                # viñeta j aparece con su frase (o proporcionalmente si no coinciden en número)
                if sents:
                    k = min(len(sents) - 1, j if nb <= len(sents) else int(j * len(sents) / nb))
                    t0 = sents[k]["start"] - tsc["start"]
                else:
                    t0 = 0.5 + j
                ab = ease((local - t0) / 0.35)
                if ab > 0:
                    bb = _alpha(b, ab); fr.paste(bb, (int((1 - ab) * 60), y), bb)
                y += b.height + 6
            draw_cells(fr, t, y + 20, H - 420 - 66 * 3, th)
            d = ImageDraw.Draw(fr, "RGBA")
            outro = timeline.get("outro_start")
            if outro is not None and t >= outro:
                draw_outro(fr, d, t, outro, project, th); cur = None
            # subtítulo activo con resaltado palabra a palabra (estimado por nº de caracteres)
            else:
                cur = next(((s, ls) for s, ls in subs if s["start"] <= t < s["end"] + 0.25), None)
            if cur:
                s, ls = cur; prog = (t - s["start"]) / max(0.01, s["end"] - s["start"])
                total = sum(len(l) + 1 for l in ls); said = prog * total; acc = 0
                by = H - 330 - 66 * len(ls)
                d.rounded_rectangle([60, by - 28, W - 60, H - 300], 18, fill=(5, 8, 20, 200), outline=th.accent + (255,), width=3)
                for k, ln in enumerate(ls):
                    x = (W - fs.getlength(ln)) / 2
                    for w in ln.split(" "):
                        col = th.text if acc + len(w) / 2 <= said else th.muted
                        d.text((x, by + 66 * k), w, font=fs, fill=col); x += fs.getlength(w + " "); acc += len(w) + 1
            # barra de progreso pixelada
            seg = 27; done = int(seg * t / T)
            for k in range(seg):
                x0 = 60 + k * ((W - 120) // seg)
                d.rectangle([x0, H - 150, x0 + (W - 120) // seg - 8, H - 126], fill=th.accent if k < done else (255, 255, 255, 40))
            d.text((60, H - 110), project.get("footer", "Contenido educativo · no sustituye consejo médico"), font=font("regular", 28), fill=th.muted)
            ff.stdin.write(fr.tobytes())
            if fi % (FPS * 10) == 0: log(f"[video] {t:4.0f}s / {T:.0f}s")
    finally:
        ff.stdin.close(); rc = ff.wait()
    if rc: raise RuntimeError(f"ffmpeg terminó con código {rc}")
    return Path(out_path)
