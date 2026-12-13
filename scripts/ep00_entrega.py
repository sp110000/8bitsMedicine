"""EP00 · entrega en español: sonido (SFX + música original), mezcla, créditos y montaje con la apertura aprobada.

    python3 scripts/ep00_entrega.py <trabajo>   (tras scripts/ep00_final.py)
Stems independientes (versión inglesa): master_limpio.mp4, narracion.wav, ambiente_sfx.wav, musica.wav, subtitulos.srt.
Salida: <trabajo>/BySP_EP00_es_1080x1920_24fps.mp4 = apertura cinematográfica + episodio + créditos (© sólo aquí).
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep00_sonido, ep00_musica
from ep00_render import loudnorm
from studio import brand
from studio.cine3d import anotaciones as an
W0 = Path(sys.argv[1]); st = W0 / "stems"; SR = 48000; FPS = 24
PLAN = ROOT / "plans/ep00/ep00_produccion.json"; APERTURA = ROOT / "output/apertura/embriologia_v2/BySP_apertura_Embriologia_C01_E00.mp4"
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)
if not (st / "ambiente_sfx.wav").exists(): ep00_sonido.main(PLAN, st)
if not (st / "musica.wav").exists(): ep00_musica.main(st)
# mezcla española: voz −16 LUFS; SFX −5 dB y música −8 dB bajo la voz (ataque 80 ms, liberación 600 ms)
v, _ = sf.read(st / "narracion.wav", dtype="float32"); v = v if v.ndim == 1 else v.mean(1)
a, _ = sf.read(st / "ambiente_sfx.wav", dtype="float32"); m, _ = sf.read(st / "musica.wav", dtype="float32")
T = json.loads((st / "episodio.json").read_text(encoding="utf-8"))["duracion_s"]; N = int(round(T * SR)); NC = 8 * SR
pad = lambda x, k: np.pad(x, ((0, max(0, k - len(x))),) + ((0, 0),) * (x.ndim - 1))[:k]
v, a, m = pad(v, N + NC), pad(a, N + NC), pad(m, N + NC)
# Corte editorial (dirección, 2026-12-13): fuera la declaración metodológica «En este documental diremos siempre de dónde
# procede cada dato. / Y diremos también lo que todavía no sabemos.» y su plano ilustrativo (P06d). Sin sustituto.
# El episodio salta del final de P06c (tras «…experimentos en otras especies.») al inicio de P07 con un encadenado de X s.
CORTE = (96.2, 106.7); X = 0.35          # fundido 95,85-96,2 s: entre «…otras especies.» (fin 95,83) y la frase eliminada (96,21)
DESPLAZ = CORTE[1] - CORTE[0] + X                  # segundos que se adelanta todo lo posterior al corte
def cortar(x):
    i0, i1, k = int((CORTE[0] - X) * SR), int(CORTE[1] * SR), int(X * SR)
    ph = np.linspace(0, np.pi / 2, k); fo, fi = np.cos(ph), np.sin(ph)
    sh = (lambda c: c[:, None]) if x.ndim > 1 else (lambda c: c)
    return np.concatenate([x[:i0], x[i0:i0 + k] * sh(fo) + x[i1:i1 + k] * sh(fi), x[i1 + k:]])
v, a, m = cortar(v), cortar(a), cortar(m); N = int(round((T - DESPLAZ) * SR))
w = int(0.05 * SR); on = (np.sqrt(np.convolve(v ** 2, np.ones(w) / w, "same")) > 0.01).astype(float); g = np.empty(len(v)); cur = 0.0
for i in range(0, len(v), 480):
    cur += (on[i] - cur) * (1 - np.exp(-0.01 / (0.08 if on[i] > cur else 0.6))); g[i:i + 480] = cur
mix = np.stack([v, v], 1) + a * (1 - 0.44 * g)[:, None] + m * (1 - 0.6 * g)[:, None]
sf.write(W0 / ".mix.wav", mix.astype(np.float32), SR, subtype="FLOAT"); loudnorm(W0 / ".mix.wav", st / "mezcla_es.wav"); (W0 / ".mix.wav").unlink()
# créditos (8 s): atribuciones de terceros + cierre corporativo «BySP | VideoScope FILMS» con copyright
cr = W0 / "creditos.mp4"; plan = json.loads(PLAN.read_text(encoding="utf-8"))
p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(cr)], stdin=subprocess.PIPE)
lay = Image.new("RGB", (1080, 1920), (5, 8, 18)); d = ImageDraw.Draw(lay); f1, f2 = an.font(34), an.font(27); y = 700
d.text((540, y), "créditos", font=f1, fill=an.INK, anchor="mm"); y += 90
d.text((540, y), "dirección científica y producción · Santiago Polo, MD", font=f2, fill=an.INK, anchor="mm"); y += 80
for tx in brand.third_party_credits(plan):
    from studio.engine.render import wrap
    for ln_ in wrap(tx, f2, 900):
        d.text((540, y), ln_, font=f2, fill=(200, 206, 216), anchor="mm"); y += 42
    y += 24
d.text((540, y + 20), "renderizado complementario: Blender Cycles · música y sonido originales BySP", font=f2, fill=(200, 206, 216), anchor="mm")
base = np.asarray(lay, np.float32)
for k in range(4 * FPS):
    al = min(1, k / 12, (4 * FPS - k) / 12); p.stdin.write((base * al).astype(np.uint8).tobytes())
from studio.brand import videoscope as vs          # cierre corporativo con la identidad conjunta definitiva
fc = an.font(24); cl = brand.copyright_line(brand.config())
for k in range(4 * FPS):
    t = k / FPS; im = vs.closing_at(1080, 1920, t, cl)
    p.stdin.write((np.asarray(im.convert("RGB"), np.float32) * min(1, k / 8, (4 * FPS - k) / 10)).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
# montaje: apertura (con su música) + episodio + créditos (cola de la música)
vc = st / "video_es_corte.mp4"                      # mismo corte en imagen: encadenado (disolución) de X s
ff("-i", st / "video_es_marca.mp4", "-filter_complex", f"[0:v]trim=0:{CORTE[0]},setpts=PTS-STARTPTS[a];[0:v]trim={CORTE[1]},setpts=PTS-STARTPTS[b];"
   f"[a][b]xfade=transition=fade:duration={X}:offset={CORTE[0] - X},format=yuv420p[v]", "-map", "[v]", "-c:v", "libx264", "-crf", "12", vc)
ep = W0 / ".episodio_es.mp4"; ff("-i", vc, "-i", cr, "-i", st / "mezcla_es.wav", "-filter_complex",
     "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", "-map", "2:a", "-c:v", "libx264", "-crf", "14", "-preset", "medium",
     "-pix_fmt", "yuv420p", "-c:a", "pcm_s24le", "-shortest", ep)
out = W0 / "BySP_EP00_es_1080x1920_24fps.mp4"
ff("-i", APERTURA, "-i", ep, "-filter_complex", "[0:v]fps=24,format=yuv420p[a];[1:v]fps=24,format=yuv420p[b];"
   "[0:a]aresample=48000,aformat=channel_layouts=stereo[x];[1:a]aresample=48000,aformat=channel_layouts=stereo[y];"
   "[a][x][b][y]concat=n=2:v=1:a=1[v][au]", "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "14", "-preset", "slow",
   "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart",
   "-metadata", "title=Embriología · C01 · EP00 Prólogo (es)", "-metadata", "copyright=© 2026 Santiago Polo Ballesteros. All rights reserved.", out)
ep.unlink(); print(out, out.stat().st_size // 1024 // 1024, "MB")
# SRT final: sin la declaración metodológica, adelantado tras el corte y desplazado por la apertura (13 s)
import re
APER = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(APERTURA)],
                            capture_output=True, text=True).stdout)
ts_ = lambda x: sum(float(p) * f for p, f in zip(x.replace(",", ".").split(":"), (3600, 60, 1)))
fmt = lambda t: f"{int(t // 3600):02d}:{int(t // 60 % 60):02d}:{int(t % 60):02d},{int(round(t * 1000)) % 1000:03d}"
out_srt, n = [], 0
for blk in re.split(r"\n\s*\n", (st / "subtitulos.srt").read_text(encoding="utf-8").strip()):
    L = blk.splitlines(); a0, a1 = (ts_(x.strip()) for x in L[1].split("-->")); txt = "\n".join(L[2:])
    if CORTE[0] - X <= a0 < CORTE[1]: continue                        # cue dentro del tramo eliminado
    if a0 >= CORTE[1]: a0, a1 = a0 - DESPLAZ, a1 - DESPLAZ
    n += 1; out_srt.append(f"{n}\n{fmt(a0 + APER)} --> {fmt(a1 + APER)}\n{txt}\n")
(W0 / "BySP_EP00_es.srt").write_text("\n".join(out_srt), encoding="utf-8"); print("SRT", n, "subtítulos")
