"""EP00 · P06d reconstruido: «Y diremos también lo que todavía no sabemos.» [0,35–3,47 s de 5,3 s]

    python3 scripts/ep00_p06d.py <trabajo>   → es/11_P06d.mp4 y limpio/11_P06d.mp4
La incertidumbre se representa como COBERTURA DE LOS DATOS en el eje temporal, sin estructuras inventadas:
- derecha: el mismo embrión CS16 (NIH, ≈5,5 semanas) del episodio; trazo continuo = etapas observadas en embriones humanos;
- izquierda: el disco embrionario de P05a (≈2–3 semanas), atenuado; trazo discontinuo = especificación de las CGP no
  observada en humanos (inferida de modelos). Textos: sólo indicadores temporales y «?» (versión ES; máster sin texto).
La frontera continuo/discontinuo es un degradado (no se afirma una fecha exacta de la primera observación).
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.cine3d import anotaciones as an
W0 = Path(sys.argv[1]); W, H, FPS, DUR = 1080, 1920, 24, 5.3
ease = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
def frame_of(mp4, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return Image.frombuffer("RGB", (W, H), r.stdout)
def blob(img, size):
    im = img.resize(size, Image.LANCZOS); m = Image.new("L", size, 0); ImageDraw.Draw(m).ellipse((size[0] * .06, size[1] * .06, size[0] * .94, size[1] * .94), fill=255)
    im.putalpha(m.filter(ImageFilter.GaussianBlur(34))); return im
emb = blob(frame_of(W0 / "limpio/02_P02.mp4", 5.0).crop((40, 300, 1040, 1700)), (360, 504))
disco = blob(frame_of(W0 / "limpio/05_P05a.mp4", 6.0).crop((0, 560, 1080, 1400)), (420, 327))
BG = np.zeros((H, W, 3), np.float32); yy = np.linspace(0, 1, H)[:, None]; BG[:] = (np.array([10, 14, 28]) * (1 - 0.4 * yy))[..., None].transpose(0, 2, 1)
Y = 1180; X0, X1, XB = 150, 930, 470   # eje: semana 2 → semana 5,5; XB ≈ frontera (degradado)
sem = lambda w: X0 + (X1 - X0) * (w - 2) / 3.5
ff = lambda p: subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                  "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
pe, pl = ff(W0 / "es/11_P06d.mp4"), ff(W0 / "limpio/11_P06d.mp4"); n = int(round(DUR * FPS))
for k in range(n):
    t = k / FPS; a0 = ease(t / 0.5); fin = 1 - ease((t - 4.9) / 0.4)
    im = Image.fromarray((BG * a0 * fin).astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im)
    e = emb.copy(); e.putalpha(e.getchannel("A").point(lambda v: int(v * a0 * fin))); im.alpha_composite(e, (int(X1 - 270), Y - 540))
    ad = ease((t - 1.5) / 0.9) * 0.45 * fin
    dc = disco.copy(); dc.putalpha(dc.getchannel("A").point(lambda v: int(v * ad))); im.alpha_composite(dc, (int(X0 - 140), Y - 420))
    f1 = ease((t - 0.3) / 1.3)                          # observado: trazo continuo, de la derecha hacia atrás
    xa = X1 - (X1 - XB) * f1
    if f1 > 0: d.line([(xa, Y), (X1, Y)], fill=an.INK + (int(230 * fin),), width=4)
    f2 = ease((t - 1.6) / 1.2)                          # no observado: discontinuo que se desvanece hacia la izquierda
    xb = XB - (XB - X0) * f2; x = XB
    while x > xb:
        al = int(200 * fin * (0.35 + 0.65 * (x - X0) / (XB - X0))); d.line([(x, Y), (max(xb, x - 16), Y)], fill=an.INK + (al,), width=4); x -= 30
    for w in (2, 3, 4, 5, 5.5):
        xw = sem(w)
        if (xw >= xa) or (xw >= xb and w < 4): d.line([(xw, Y - 10), (xw, Y + 10)], fill=an.INK + (int(170 * fin),), width=2)
    lim = np.asarray(im.convert("RGB"))
    tx = an._layer(W, H); dt = ImageDraw.Draw(tx); fs = an.font(W * 0.027)
    def txt(x, y, s, a):
        if a > 0.02: dt.text((x, y), s, font=fs, fill=an.INK + (int(225 * a * fin),), anchor="mt")
    txt(sem(5.5), Y + 26, "5,5 semanas", ease((t - 0.6) / 0.5)); txt(sem(2), Y + 26, "2 semanas", ease((t - 2.2) / 0.5))
    if (q := ease((t - 2.5) / 0.6)) > 0: dt.text(((X0 + XB) / 2, Y - 70), "?", font=an.font(W * 0.06), fill=an.INK + (int(220 * q * fin),), anchor="mm")
    pl.stdin.write(lim.tobytes()); pe.stdin.write(np.asarray(an._composite(lim, tx)).tobytes())
pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait(); print("P06d listo", n)
