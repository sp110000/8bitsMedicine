"""EP00 · P05c reconstruido: «Y, mientras avanzan, borran casi toda la memoria química de su ADN.» [0,35–5,1 s de 8,5 s]

    python3 scripts/ep00_p05c.py <trabajo>   → es/07_P05c.mp4 y limpio/07_P05c.mp4
Desmetilación como PÉRDIDA PROGRESIVA de marcas de metilación (5mC) sobre una doble hélice que permanece intacta:
el ADN no desaparece y queda una fracción residual de marcas (≈15 %, esquemático). Textos: sólo nombres y «tiempo comprimido».
"""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.cine3d import anotaciones as an
W0 = Path(sys.argv[1]); W, H, FPS, DUR = 1080, 1920, 24, 8.5
ease = lambda x: 0.0 if x <= 0 else 1.0 if x >= 1 else x * x * (3 - 2 * x)
def frame_of(mp4, t):
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", str(t), "-i", str(mp4), "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True)
    return np.frombuffer(r.stdout, np.uint8).reshape(H, W, 3).astype(np.float32)
prev = frame_of(W0 / "limpio/06_P05b.mp4", 8.55)
BG = np.zeros((H, W, 3), np.float32); yy = np.linspace(0, 1, H)[:, None]; BG[:] = (np.array([10, 14, 28]) * (1 - 0.4 * yy))[..., None].transpose(0, 2, 1)
A, B, ACC = (120, 170, 230), (150, 210, 200), (236, 170, 96)
rng = np.random.default_rng(7); NB = 30                      # pares de bases a lo largo de la hélice
Y0, Y1, CY, AMP = 560, 1500, 960, 150                       # hélice vertical en el centro del núcleo
CpG = sorted(rng.choice(NB, 18, replace=False)); off = rng.uniform(1.0, 6.0, len(CpG))  # instante de pérdida de cada marca
keep = set(rng.choice(len(CpG), 3, replace=False))           # fracción residual: no se borran todas
ff = lambda p: subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                                  "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", str(p)], stdin=subprocess.PIPE)
pe, pl = ff(W0 / "es/07_P05c.mp4"), ff(W0 / "limpio/07_P05c.mp4"); n = int(round(DUR * FPS)); fs = an.font(W * 0.027)
for k in range(n):
    t = k / FPS; ph = 0.35 * t; cross = 1 - ease(t / 0.6); fin = 1 - ease((t - 8.1) / 0.4)
    im = Image.fromarray(BG.astype(np.uint8)).convert("RGBA"); d = ImageDraw.Draw(im)
    d.ellipse((140, 420, 940, 1640), outline=(90, 110, 150, 160), width=3)     # envoltura nuclear (esquema)
    pts = []
    for i in range(NB):
        y = Y0 + (Y1 - Y0) * i / (NB - 1); a = ph + i * 0.42
        x1, x2 = W / 2 + AMP * np.sin(a), W / 2 - AMP * np.sin(a); z = np.cos(a); pts.append((x1, x2, y, z))
        d.line([(x1, y), (x2, y)], fill=(170, 180, 200, 110), width=3)
    for side, col in ((0, A), (1, B)):
        d.line([(p[side], p[2]) for p in pts], fill=col + (230,), width=7, joint="curve")
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); g = ImageDraw.Draw(gl); vis = 0
    for j, i in enumerate(CpG):
        a = 1.0 if j in keep else 1 - ease((t - off[j]) / 0.6)
        if a <= 0.01: continue
        vis += 1; x1, x2, y, z = pts[i]; x = x1 - 26 * np.sign(x1 - W / 2 + 1e-3)
        g.ellipse((x - 13, y - 13, x + 13, y + 13), fill=ACC + (int(240 * a),))
    im.alpha_composite(gl.filter(ImageFilter.GaussianBlur(6))); im.alpha_composite(gl)
    lim = np.asarray(im.convert("RGB")).astype(np.float32)
    lim = (prev * cross + lim * (1 - cross)) * fin
    lim = np.clip(lim, 0, 255).astype(np.uint8)
    tx = an._layer(W, H); dt = ImageDraw.Draw(tx); la = ease((t - 0.8) / 0.5) * fin
    if la > 0.02:
        dt.text((W / 2, Y1 + 70), "ADN", font=fs, fill=an.INK + (int(225 * la),), anchor="mt")
        dt.text((W * 0.07, W * 0.07 + H * 0.06 - 40), "tiempo comprimido", font=an.font(W * 0.03), fill=an.INK + (int(225 * la),))
        x1, x2, y, z = pts[CpG[sorted(keep)[0]]]; x = x1 - 26 * np.sign(x1 - W / 2 + 1e-3); xt = 760 if x > W / 2 else 320
        dt.line([(x, y), (xt, y - 90)], fill=an.INK + (int(150 * la),), width=2)
        dt.text((xt, y - 100), "metilación (5mC)", font=fs, fill=an.INK + (int(225 * la),), anchor="mb")
    pl.stdin.write(lim.tobytes()); pe.stdin.write(np.asarray(an._composite(lim, tx)).tobytes())
pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait(); print("P05c listo", n)
