"""Capítulo 01 · montaje y entrega en español de un episodio (EP06–EP15), generalizado de scripts/ep05_entrega.py.

    python3 scripts/cap01_entrega.py <NN> <trabajo>     (tras epNN_escenas.py en el mismo <trabajo>)
Segmentos (es/ y limpio/) → máster limpio y versión con rótulos; voz A por plano (+0,35 s); música original
(ep00_musica, misma identidad); capa corporativa; créditos + cierre; apertura del episodio; SRT; medidas por etapa.
"""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
from scipy.signal import resample_poly
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
import ep00_musica
from ep00_render import loudnorm
from studio import brand
from studio.tts import synthesize
from studio.config import SAMPLE_RATE as VSR
from studio.cine3d import anotaciones as an
from studio.cine3d.voice import to_srt
from studio.brand import videoscope as vs
from PIL import Image, ImageDraw

import time
NN = sys.argv[1]; W0 = Path(sys.argv[2]); st = W0 / "stems"; T_INI = time.time(); ETAPAS = {}; st.mkdir(parents=True, exist_ok=True); SR = 48000; FPS = 24
PLAN = json.loads((ROOT / f"plans/ep{NN}/ep{NN}_narracion.json").read_text(encoding="utf-8"))
APERTURA = ROOT / f"output/apertura/embriologia_ep{NN}/BySP_apertura_EMB-C01-E{NN}_es.mp4"
AP_COMPLETA = APERTURA; APERTURA = st / "apertura_1s.mp4"   # decisión del director 2026-12-17: solo el último segundo
subprocess.run(["ffmpeg", "-y", "-v", "error", "-sseof", "-1", "-i", str(AP_COMPLETA), "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p",
                "-c:a", "aac", "-b:a", "256k", "-ar", "48000", str(APERTURA)], check=True)
TITULO = PLAN["episodio"]["titulo"]
ff = lambda *a: subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)
dur = lambda p: float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout)
IDS = [s["id"] for s in PLAN["shots"]]
D = {k: dur(W0 / f"limpio/{k}.mp4") for k in IDS}; T0 = {}; acc = 0.0
for k in IDS: T0[k] = acc; acc += D[k]
T = acc; N = int(round(T * SR))
# voz y subtítulos
voz = np.zeros(N + 8 * SR, np.float32); cues = []
for s in PLAN["shots"]:
    a, m = synthesize(s["narration"].lstrip("> ").strip(), voice="voz_a", speed=1.0); a = resample_poly(a, SR, VSR).astype(np.float32)
    t = T0[s["id"]] + 0.35; i = int(t * SR); voz[i:i + len(a)] += a
    assert t + len(a) / SR <= T0[s["id"]] + D[s["id"]] + 0.01, f"la voz de {s['id']} no cabe"
    cues += [{"text": x["text"], "start": t + x["start"], "end": t + x["end"]} for x in m]
ETAPAS["voz_s"] = round(time.time() - T_INI, 1)
voz *= min(1.0, 0.89 / (np.abs(voz).max() or 1)); sf.write(st / "narracion.wav", voz[:N], SR, subtype="FLOAT")
# música (misma identidad que EP00)
ep = {"capitulo": "CAP01", "episodio": f"EP{NN}", "id_global": f"EMB-C01-E{NN}", "idioma": "es", "titulo_academico": f"Células germinales primordiales ({NN}/15) — {TITULO}",
      "duracion_s": round(T, 3), "fps": FPS, "estado": "PRODUCCIÓN ES · pendiente de validación de dirección",
      "segmentos": [{"id": k, "inicio": round(T0[k], 3), "dur": round(D[k], 3), "tipo": "plano"} for k in IDS], "stems": {}}
(st / "episodio.json").write_text(json.dumps(ep, ensure_ascii=False, indent=1), encoding="utf-8")
if not (st / "musica.wav").exists(): ep00_musica.main(st)
m, _ = sf.read(st / "musica.wav", dtype="float32"); pad = lambda x, k: np.pad(x, ((0, max(0, k - len(x))),) + ((0, 0),) * (x.ndim - 1))[:k]
v, m = pad(voz, N + 8 * SR), pad(m, N + 8 * SR)
w = int(0.05 * SR); on = (np.sqrt(np.convolve(v ** 2, np.ones(w) / w, "same")) > 0.01).astype(float); g = np.empty(len(v)); cur = 0.0
for i in range(0, len(v), 480):
    cur += (on[i] - cur) * (1 - np.exp(-0.01 / (0.08 if on[i] > cur else 0.6))); g[i:i + 480] = cur
mix = np.stack([v, v], 1) + m * (1 - 0.6 * g)[:, None]
if (st / "sfx.wav").exists():                      # efectos sonoros del episodio (opcional), con ducking más suave
    fx, _ = sf.read(st / "sfx.wav", dtype="float32"); mix += pad(fx, len(mix)) * (1 - 0.35 * g)[:, None]
ETAPAS["musica_mezcla_s"] = round(time.time() - T_INI - ETAPAS["voz_s"], 1)
sf.write(W0 / ".mix.wav", mix.astype(np.float32), SR, subtype="FLOAT"); loudnorm(W0 / ".mix.wav", st / "mezcla_es.wav"); (W0 / ".mix.wav").unlink()
# vídeo: concatenación + capa corporativa
for cap in ("es", "limpio"):
    lst = W0 / f"{cap}_lista.txt"; segs = []
    for k in IDS:
        p = W0 / f"{cap}/{k}.mp4"
        segs.append(f"file '{p}'")
    lst.write_text("\n".join(segs)); ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", st / ("video_es.mp4" if cap == "es" else "master_limpio.mp4"))
subprocess.run([sys.executable, str(ROOT / "scripts/ep00_marca.py"), str(st / "video_es.mp4"), str(st / "video_es_marca.mp4")], check=True)
# créditos (4 s) + cierre corporativo (4 s)
cr = W0 / "creditos.mp4"
p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-crf", "12", "-pix_fmt", "yuv420p", str(cr)], stdin=subprocess.PIPE)
lay = Image.new("RGB", (1080, 1920), (5, 8, 18)); d = ImageDraw.Draw(lay); f1, f2 = an.font(34), an.font(27); y = 800
d.text((540, y), "créditos", font=f1, fill=an.INK, anchor="mm"); y += 90
d.text((540, y), "dirección científica y producción · Santiago Polo, MD", font=f2, fill=an.INK, anchor="mm"); y += 70
d.text((540, y), "moléculas, fluorescencia, 3D y esquemas: recreaciones originales BySP", font=f2, fill=(200, 206, 216), anchor="mm"); y += 50
d.text((540, y), "música y sonido originales BySP", font=f2, fill=(200, 206, 216), anchor="mm")
_cx = ROOT / f"plans/ep{NN}/ep{NN}_creditos.json"          # créditos y atribuciones adicionales (p. ej., CC BY)
if _cx.exists():
    y += 80; f3 = an.font(21)
    for ln in json.loads(_cx.read_text(encoding="utf-8"))["lineas"]:
        d.text((540, y), ln, font=f3, fill=(176, 184, 196), anchor="mm"); y += 34
base = np.asarray(lay, np.float32)
for k in range(4 * FPS):
    al = min(1, k / 12, (4 * FPS - k) / 12); p.stdin.write((base * al).astype(np.uint8).tobytes())
cl = brand.copyright_line(brand.config())
for k in range(4 * FPS):
    im = vs.closing_at(1080, 1920, k / FPS, cl); p.stdin.write((np.asarray(im.convert("RGB"), np.float32) * min(1, k / 8, (4 * FPS - k) / 10)).astype(np.uint8).tobytes())
p.stdin.close(); p.wait()
epv = W0 / ".episodio_es.mp4"
ff("-i", st / "video_es_marca.mp4", "-i", cr, "-i", st / "mezcla_es.wav", "-filter_complex", "[0:v][1:v]concat=n=2:v=1[v]", "-map", "[v]", "-map", "2:a",
   "-c:v", "libx264", "-crf", "14", "-pix_fmt", "yuv420p", "-c:a", "pcm_s24le", "-shortest", epv)
out = W0 / f"BySP_EP{NN}_es_1080x1920_24fps.mp4"; ap = dur(APERTURA)
ff("-i", APERTURA, "-i", epv, "-filter_complex", "[0:v]fps=24,format=yuv420p[a];[1:v]fps=24,format=yuv420p[b];"
   "[0:a]aresample=48000,aformat=channel_layouts=stereo[x];[1:a]aresample=48000,aformat=channel_layouts=stereo[y];"
   "[a][x][b][y]concat=n=2:v=1:a=1[v][au]", "-map", "[v]", "-map", "[au]", "-c:v", "libx264", "-crf", "14", "-preset", "slow",
   "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", "24", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-movflags", "+faststart",
   "-metadata", f"title=Embriología · C01 · EP{NN} {TITULO} (es)", "-metadata", "copyright=© 2026 Santiago Polo Ballesteros. All rights reserved.", out)
epv.unlink()
(W0 / f"BySP_EP{NN}_es.srt").write_text(to_srt([{"text": c["text"], "start": round(c["start"] + ap, 3), "end": round(c["end"] + ap, 3)} for c in cues]), encoding="utf-8")
ETAPAS["total_s"] = round(time.time() - T_INI, 1)
(W0 / "entrega_medidas.json").write_text(json.dumps({"episodio": f"EP{NN}", "dur_s": round(dur(out), 2), "subtitulos": len(cues), "etapas": ETAPAS,
                                                     "loadavg": os.getloadavg()}, ensure_ascii=False, indent=1))
print(out, round(dur(out), 2), "s;", len(cues), "subtítulos; apertura", ap)

# ── originalidad (principio permanente): registrar los planos y bloquear repeticiones no declaradas entre episodios
from studio.production import originalidad as org
_doc = ROOT / f"projects/bysp/ep{NN}/doc"
if (W0 / "escenas.json").exists():      # escenas por oración (estilo EP00–EP05): cada bloque E es un plano
    org.reemplazar(NN); _t = ap
    for _k in IDS:
        _ru = json.loads((ROOT / "projects/bysp/escenas_reuso.json").read_text()).get(f"EP{NN}-{_k}-esc") if (ROOT / "projects/bysp/escenas_reuso.json").exists() else None
        org.registrar(NN, f"EP{NN}-{_k}-esc", out, {"notes": {"reuso": _ru}} if _ru else None, _t, D[_k]); _t += D[_k]
elif (_doc / "plan.json").exists():        # dirección documental (sustituye a la versión V6 en la comparación; la V6 se conserva)
    org.registrar_doc(NN, out, _doc / "plan.json", _doc, offset=ap)
else:
    org.registrar_episodio(NN, out, ROOT / f"projects/bysp/ep{NN}/final", offset=ap)
inf = org.verificar(NN, W0 / "informe_originalidad.json")
print(f"originalidad EP{NN}: {inf['veredicto']} ({inf['repeticiones_no_declaradas']} repeticiones no declaradas)")
if inf["repeticiones_no_declaradas"]:
    (W0 / "NO_ENTREGAR.txt").write_text("Bloqueado por el control de originalidad: ver informe_originalidad.json\n", encoding="utf-8")
    sys.exit(2)
