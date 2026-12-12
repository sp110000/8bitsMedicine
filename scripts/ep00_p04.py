"""EP00 · P04 reconstruido (función pedagógica explícita, sincronizado con la narración).

    python3 scripts/ep00_p04.py <trabajo>   → <trabajo>/es/04_P04.mp4 y <trabajo>/limpio/04_P04.mp4 (sustituyen al plano)
Narración (cues reales): [0,35–3,41] «Son las células germinales primordiales:» · [3,79–9,06] «las únicas que, algún día,
podrán formar óvulos o espermatozoides.» · [9,44–14,55] «Todo lo que este embrión transmita a la siguiente generación
pasará por ellas.»
1) CGP identificada, inmóvil, frente a las células somáticas (render del motor; sin migración decorativa).
2) Ramas hacia óvulo / espermatozoide, «según el sexo del embrión» (ESQUEMA ilustrativo, no a escala).
3) Ambos gametos convergen en la siguiente generación (el mismo embrión NIH del episodio) y el arco de la línea
   germinal vuelve a la CGP. Ilustraciones en la capa visual; textos sólo en la versión española (máster limpio sin texto).
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.cine3d.director import Director
from studio.cine3d import anotaciones as an
W0 = Path(sys.argv[1]); W, H, FPS = 1080, 1920, 24
P = json.loads((ROOT / "plans/ep00/ep00_produccion.json").read_text(encoding="utf-8")); P["size"] = [540, 960]; P["upscale"] = 2
P.pop("blender", None)
s = next(x for x in P["shots"] if x["id"] == "P04")
s["mechanism"]["params"]["fases"] = [40, 41, 42, 43, 44]  # CGP en reposo: sin movimiento sin significado
s["camera"] = {"move": "travelling", "target": [-3.0, 1.5, 0.0], "dist": [70, 64], "yaw": [16, 12], "pitch": [32, 30], "fov": 38}
s["labels"] = [{"text": "c", "anchor": {"follow": "c1", "offset": [0, 0, 0]}}, {"text": "r", "anchor": {"follow": "c1", "offset": [6, 0, 0]}},
               {"text": "s", "anchor": [9, 1.2, -9]}]
D = Director(P, ss=1); dur = s["dur"]; n = int(round(dur * FPS))
INK = an.INK; ACC = (236, 170, 96)  # tinta y acento cálido de la CGP
ease = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
def ff_out(p): return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                       "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
def frame_of(mp4, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3)
prev = frame_of(W0 / "limpio/03_P03.mp4", 11.95)          # entrada: fundido corto desde el último fotograma de P03
emb = Image.fromarray(frame_of(W0 / "limpio/02_P02.mp4", 5.0)).crop((40, 300, 1040, 1700)).resize((300, 420), Image.LANCZOS)
mk = Image.new("L", emb.size, 0); ImageDraw.Draw(mk).ellipse((0, 0, 300, 420), fill=255); mk = mk.filter(ImageFilter.GaussianBlur(14))

def ovocito(lay, c, r, a):
    d = ImageDraw.Draw(lay); x, y = c
    d.ellipse((x - r * 1.18, y - r * 1.18, x + r * 1.18, y + r * 1.18), outline=(232, 222, 205, int(150 * a)), width=10)  # zona pelúcida
    for k in range(24, 0, -1):  # citoplasma con sombreado suave
        rr = r * k / 24; g = 1 - k / 24
        d.ellipse((x - rr - r * 0.08 * g, y - rr - r * 0.08 * g, x + rr - r * 0.08 * g, y + rr - r * 0.08 * g),
                  fill=(int(214 + 30 * g), int(196 + 34 * g), int(170 + 40 * g), int(235 * a)))
    d.ellipse((x - r * .32, y - r * .32, x + r * .14, y + r * .14), fill=(196, 170, 150, int(240 * a)))      # vesícula germinal
    d.ellipse((x - r * .16, y - r * .16, x - r * .04, y - r * .04), fill=(130, 96, 92, int(240 * a)))        # nucléolo
def esperma(lay, c, a, t):
    d = ImageDraw.Draw(lay); x, y = c
    pts = [(x + 70 + k * 9, y + 24 * np.sin(k * 0.35 - t * 9) * min(1, k / 8)) for k in range(36)]
    d.line(pts, fill=(226, 228, 236, int(230 * a)), width=5, joint="curve")                                   # flagelo
    d.rounded_rectangle((x + 34, y - 8, x + 74, y + 8), 8, fill=(205, 205, 215, int(240 * a)))               # pieza intermedia
    d.ellipse((x - 26, y - 22, x + 38, y + 22), fill=(236, 236, 244, int(245 * a)))                          # cabeza
    d.ellipse((x - 22, y - 16, x + 10, y + 16), fill=(210, 214, 230, int(245 * a)))                          # acrosoma
def flecha(d, a_, b_, f, col, w=3):
    if f <= 0: return
    b = (a_[0] + (b_[0] - a_[0]) * f, a_[1] + (b_[1] - a_[1]) * f); d.line([a_, b], fill=col, width=w)
    if f > 0.95:
        v = np.subtract(b_, a_); v = v / np.linalg.norm(v); o = np.array([-v[1], v[0]])
        d.polygon([tuple(b), tuple(b - v * 22 + o * 10), tuple(b - v * 22 - o * 10)], fill=col)
OV, SP, NX = (790, 560), (700, 1260), (540, 1560)
pe, pl = ff_out(W0 / "es/04_P04.mp4"), ff_out(W0 / "limpio/04_P04.mp4")
for k in range(n):
    ts = k / FPS; img, labels = D._shot_frame(s, ts, P["look"])
    base = Image.fromarray(img).resize((W, H), Image.LANCZOS)
    L = {t: (p[0] * 2, p[1] * 2) for t, p, *_ in labels if p is not None}; cx, cy = L["c"]; rr = abs(L["r"][0] - cx) or 90
    f2, f3 = ease((ts - 3.7) / 0.9), ease((ts - 9.3) / 0.9)
    scrim = 0.45 * max(f2, f3)                                                   # el esquema se separa de la biología
    vis = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dv = ImageDraw.Draw(vis)
    if scrim > 0:  # oscurece todo salvo la CGP
        m = Image.new("L", (W, H), int(255 * scrim)); ImageDraw.Draw(m).ellipse((cx - rr * 1.5, cy - rr * 1.5, cx + rr * 1.5, cy + rr * 1.5), fill=0)
        vis.paste((4, 6, 14, 255), (0, 0), m.filter(ImageFilter.GaussianBlur(40)))
    glow = ease(ts / 1.2) * (0.55 + 0.1 * np.sin(ts * 2))                         # identificación: halo cálido de la CGP
    dv.ellipse((cx - rr * 1.25, cy - rr * 1.25, cx + rr * 1.25, cy + rr * 1.25), outline=ACC + (int(200 * glow),), width=4)
    if f2 > 0:
        flecha(dv, (cx + rr * 1.3, cy - rr * 0.6), (OV[0] - 190, OV[1] + 60), ease((ts - 4.0) / 1.0), INK + (220,))
        flecha(dv, (cx + rr * 1.3, cy + rr * 0.6), (SP[0] - 50, SP[1] - 40), ease((ts - 6.2) / 1.0), INK + (220,))
        ovocito(vis, OV, 150, ease((ts - 4.8) / 0.8) * (1 - 0.35 * f3)); esperma(vis, SP, ease((ts - 7.0) / 0.8) * (1 - 0.35 * f3), ts)
    if f3 > 0:
        flecha(dv, (OV[0] - 40, OV[1] + 190), (NX[0] + 60, NX[1] - 230), ease((ts - 9.5) / 1.0), ACC + (230,))
        flecha(dv, (SP[0] + 60, SP[1] + 40), (NX[0] + 70, NX[1] - 220), ease((ts - 9.5) / 1.0), ACC + (230,))
        a3 = ease((ts - 10.5) / 0.9); e = emb.copy(); e.putalpha(mk.point(lambda v: int(v * a3))); vis.alpha_composite(e, (NX[0] - 150, NX[1] - 210))
        g = ease((ts - 12.0) / 1.6)  # arco de la línea germinal: de la siguiente generación vuelve a sus propias CGP
        if g > 0:
            pts = [(NX[0] - 160 - 300 * np.sin(np.pi * u) * 0.9, NX[1] - (NX[1] - cy - rr) * u) for u in np.linspace(0, g, 40)]
            for j in range(0, len(pts) - 1, 2): dv.line([pts[j], pts[j + 1]], fill=ACC + (210,), width=4)
    img_l = Image.alpha_composite(base.convert("RGBA"), vis).convert("RGB")
    a_in = min(1.0, ts / 0.5); out_l = (np.asarray(img_l) * a_in + prev * (1 - a_in)).astype(np.uint8)
    # textos (capa de idioma)
    tx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dt = ImageDraw.Draw(tx); fn, fs = an.font(W * 0.034), an.font(W * 0.027)
    def t(x, y, s_, a, f=fn, col=INK):
        if a > 0.02: dt.text((x, y), s_, font=f, fill=col + (int(235 * a),))
    a1 = ease((ts - 0.6) / 0.6) * (1 - f2)
    t(cx - rr - 20, cy - rr * 1.25 - 120, "célula germinal", ease((ts - 0.4) / 0.6), col=ACC); t(cx - rr - 20, cy - rr * 1.25 - 76, "primordial", ease((ts - 0.4) / 0.6), col=ACC)
    if "s" in L: t(L["s"][0] - 40, L["s"][1] + 70, "células somáticas", a1, fs)
    t(OV[0] - 80, OV[1] + 200, "óvulo", ease((ts - 5.2) / 0.6) * (1 - 0.4 * f3)); t(SP[0] - 30, SP[1] + 50, "espermatozoide", ease((ts - 7.4) / 0.6) * (1 - 0.4 * f3))
    t(W * 0.07, H * 0.06, "según el sexo del embrión: una u otra vía", ease((ts - 5.0) / 0.6) * (1 - f3), fs)
    t(W * 0.07, H * 0.06, "línea germinal: la única vía hereditaria", ease((ts - 9.8) / 0.6), fs)
    t(NX[0] - 140, NX[1] + 230, "siguiente generación", ease((ts - 11.0) / 0.6))
    t(W * 0.07, H * 0.06 + 46, "esquema ilustrativo · no a escala", max(ease((ts - 5.0) / 0.6), 0) , fs, (190, 196, 208))
    out_e = np.asarray(an._composite(out_l, tx))
    pl.stdin.write(out_l.tobytes()); pe.stdin.write(np.ascontiguousarray(out_e).tobytes())
    if k % 48 == 0: print(k, n, flush=True)
pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait(); print("P04 listo")
