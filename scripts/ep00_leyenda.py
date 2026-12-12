"""Sustituye la leyenda superior de un segmento ES sin re-renderizar: la franja superior se recupera del máster limpio
(mismos píxeles) y se dibuja la leyenda nueva con el formato aprobado (misma tipografía, tamaño y posición).

    python3 scripts/ep00_leyenda.py <es.mp4> <limpio.mp4> <salida.mp4> "línea 1" ["línea 2"]
"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from studio.cine3d import anotaciones as an
es, li, out, *lin = sys.argv[1:]; W, H = 1080, 1920; f = an.font(W * 0.03); Y1 = int(H * 0.06 + 4 * f.size * 1.45 + 30)  # cubre leyendas antiguas de hasta 4 líneas
rd = lambda p: subprocess.Popen(["ffmpeg", "-v", "error", "-i", p, "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], stdout=subprocess.PIPE)
a, b = rd(es), rd(li)
wr = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", "24", "-i", "-",
                       "-c:v", "libx264", "-crf", "10", "-pix_fmt", "yuv420p", out], stdin=subprocess.PIPE)
lay = an._layer(W, H); d = ImageDraw.Draw(lay)
for i, x in enumerate(lin): d.text((W * 0.07, H * 0.06 + i * f.size * 1.45), an.minus(x), font=f, fill=an.INK + (225,))
n = 0
while True:
    x, y = a.stdout.read(W * H * 3), b.stdout.read(W * H * 3)
    if len(x) < W * H * 3: break
    fr = np.frombuffer(x, np.uint8).reshape(H, W, 3).copy(); fr[:Y1] = np.frombuffer(y, np.uint8).reshape(H, W, 3)[:Y1]
    wr.stdin.write(np.asarray(an._composite(fr, lay)).tobytes()); n += 1
wr.stdin.close(); wr.wait(); print(out, n)
