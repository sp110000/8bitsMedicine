"""EP00 · producción final local (sin Drive): render por planos directo a segmentos de vídeo, sin acumular PNG.

    python3 scripts/ep00_final.py <trabajo>        (reanudable: se saltan los segmentos ya verificados)
Por plano: (Blender Cycles si el plano lo declara) → fotogramas en memoria → dos segmentos H.264 casi sin pérdida (CRF 10):
  es/<i>_<plano>.mp4     versión española con rótulos y títulos (formato aprobado)
  limpio/<i>_<plano>.mp4 máster biológico sin texto (base de la versión inglesa)
Tras verificar el número de fotogramas se borran los PNG de Blender del plano (salvo el último: transiciones).
Después: stems (narración, SRT, episodio.json) en <trabajo>/stems.
"""
import json, os, shutil, subprocess, sys, time
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from studio.cine3d.director import Director
from studio.cine3d.voice import prepare as prepare_voice, to_srt
BLENDER = os.environ.get("BYSP_BLENDER", "/tmp/claude-0/s/095190938286/scratchpad/blender/blender-4.2.3-linux-x64/blender")
SPP, ESC = int(os.environ.get("BYSP_SPP", 16)), float(os.environ.get("BYSP_ESCALA", 0.5))
W0 = Path(sys.argv[1]); W0.mkdir(parents=True, exist_ok=True); BL = W0 / "blender"
log = lambda m: print(time.strftime("%H:%M:%S"), m, flush=True)
P = json.loads((ROOT / "plans/ep00/ep00_produccion.json").read_text(encoding="utf-8"))
P["size"] = [540, 960]; P["upscale"] = 2; P["blender"]["dir"] = str(BL)  # 1080×1920 final (×2 Lanczos + texto nítido)
plan, track, cues, narr = prepare_voice(json.loads(json.dumps(P)), log)
D = Director(plan, ss=1); D.cues = cues; tl, T = D.timeline(); fps = plan["fps"]

def frames_of(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries",
                        "stream=nb_read_packets", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip()
    return int(r) if r.isdigit() else -1

def pipe(path):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(fps),
                             "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "10", "-pix_fmt", "yuv420p", str(path)],
                            stdin=subprocess.PIPE)

def blender(pid):
    env = dict(os.environ, BYSP_SECUENCIA=str(ROOT / "output/ep00_blender/secuencia_ep00.json"), BYSP_PLANOS=pid, BYSP_VARIANTE="bysp")
    subprocess.run([BLENDER, "-b", "-P", str(ROOT / "scripts/blender/render_cs16.py"), "--", str(ROOT / "output/blender_poc"),
                    "nih_cs16.obj", str(BL), "CYCLES", str(SPP), str(ESC), "OIDN"], env=env, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

starts = [int(round(t0 * fps)) for t0, _, _ in tl]; N = int(round(T * fps)); segs = []
for i, (t0, t1, s) in enumerate(tl):
    f0, f1 = starts[i], (starts[i + 1] if i + 1 < len(tl) else N); n = f1 - f0
    es, li = W0 / "es" / f"{i:02d}_{s['id']}.mp4", W0 / "limpio" / f"{i:02d}_{s['id']}.mp4"; es.parent.mkdir(exist_ok=True); li.parent.mkdir(exist_ok=True)
    segs.append((es, li))
    if os.environ.get("BYSP_SOLO") and s["id"] not in os.environ["BYSP_SOLO"].split(","): continue
    if frames_of(es) == n and frames_of(li) == n: log(f"{s['id']}: ya verificado"); continue
    if s["id"] in plan["blender"]["planos"]:
        log(f"{s['id']}: Blender Cycles {SPP} spp"); blender(s["id"])
        if i + 1 < len(tl) and tl[i + 1][2]["id"] in plan["blender"]["planos"]: pass
    pe, pl = pipe(es), pipe(li); t = time.time()
    for f in range(f0, f1):
        img, _ = D.frame(f / fps)
        pe.stdin.write(np.ascontiguousarray(img, np.uint8).tobytes())
        pl.stdin.write(np.ascontiguousarray(D.limpio[-1] if D.limpio else img, np.uint8).tobytes())
    pe.stdin.close(); pl.stdin.close(); pe.wait(); pl.wait()
    assert frames_of(es) == n and frames_of(li) == n, f"verificación fallida en {s['id']}"
    log(f"{s['id']}: {n} fotogramas · {(time.time() - t) / n:.2f} s/f")
    prev = tl[i - 1][2]["id"] if i else None  # limpieza progresiva: PNG de Blender ya integrados (salvo el último)
    for pid in {s["id"], prev} & set(plan["blender"]["planos"]):
        if pid == s["id"] and i + 1 < len(tl): pass
        fs = sorted((BL / pid).glob("[0-9]*.png"))
        for q in fs[:-1]: q.unlink(); q.with_suffix(".json").unlink(missing_ok=True)

if os.environ.get("BYSP_SOLO"): raise SystemExit(0)
st = W0 / "stems"; st.mkdir(exist_ok=True)
for k, (col) in (("es", 0), ("limpio", 1)):
    lst = W0 / f"{k}.txt"; lst.write_text("".join(f"file '{p[col]}'\n" for p in segs))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    str(st / ("video_es.mp4" if k == "es" else "master_limpio.mp4"))], check=True)
from ep00_render import loudnorm, sha
import soundfile as sf
from studio.config import SAMPLE_RATE
sf.write(W0 / "voz.wav", track, SAMPLE_RATE); ln = loudnorm(W0 / "voz.wav", st / "narracion.wav")
(st / "subtitulos.srt").write_text(to_srt(cues), encoding="utf-8")
ep = plan["episodio"]; seg = [{"id": s["id"], "inicio": round(t0, 3), "dur": round(t1 - t0, 3),
       "tipo": s.get("rol") or "plano"} for t0, t1, s in tl]
(st / "episodio.json").write_text(json.dumps({"capitulo": ep["capitulo"], "episodio": ep["id"], "id_global": plan.get("id_global"),
    "idioma": "es", "titulo_academico": ep["titulo_academico"], "autor": ep["autor"], "duracion_s": round(T, 3), "fps": fps,
    "estado": plan.get("estado"), "segmentos": seg, "blender": plan["blender"],
    "stems": {"master_limpio": "master_limpio.mp4", "video_es": "video_es.mp4", "narracion": "narracion.wav", "subtitulos": "subtitulos.srt",
              "musica": None, "sfx": None}}, indent=1, ensure_ascii=False), encoding="utf-8")
shutil.rmtree(BL, ignore_errors=True); (W0 / "voz.wav").unlink(missing_ok=True)
log(f"EP00 imagen y voz listos: {T:.1f} s")
