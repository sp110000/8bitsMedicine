"""EP00 · identidad conjunta definitiva «BySP | VideoScope FILMS» (entra animada y permanece completa) como CAPA independiente.

    python3 scripts/ep00_marca.py <entrada.mp4> <salida.mp4> [inicio_s] [desde_s] [hasta_s]
Se compone sólo sobre la versión de publicación; el máster limpio no se toca. Fondo transparente, sin ondas.
Posición superior derecha, con margen de seguridad; las leyendas van arriba a la izquierda.
"""
import subprocess, sys
import numpy as np
from PIL import Image
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.brand import videoscope as vs
src, dst = sys.argv[1], sys.argv[2]; t0 = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
a = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0; b = sys.argv[5] if len(sys.argv) > 5 else None
W, H, FPS = 1080, 1920, 24
TR = 1.2                                   # transición inicial; después la identidad completa queda fija
fin = vs.watermark_at(W, H, 99.0); cache = {}
def capa(t):
    if t < 0: return None
    if t > TR: return fin
    k = int(round(t * FPS))
    if k not in cache: cache[k] = vs.watermark_at(W, H, k / FPS)
    return cache[k]
rd = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(a), *(["-to", b] if b else []), "-i", src, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
wr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-ss", str(a), *(["-to", b] if b else []), "-i", src, "-map", "0:v", "-map", "1:a?", "-c:v", "libx264", "-crf", "12",
                       "-pix_fmt", "yuv420p", "-c:a", "copy", "-shortest", dst], stdin=subprocess.PIPE)
i = 0
while True:
    buf = rd.stdout.read(W * H * 3)
    if len(buf) < W * H * 3: break
    L = capa(a + i / FPS - t0)
    if L is None: wr.stdin.write(buf)
    else:
        im = Image.frombuffer("RGB", (W, H), buf).convert("RGBA"); im.alpha_composite(L); wr.stdin.write(im.convert("RGB").tobytes())
    i += 1
wr.stdin.close(); wr.wait(); print(dst, i, "fotogramas")
