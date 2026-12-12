"""EP00 · animatic con narración (voz A) + STEMS separados + manifiesto de episodio (composición posterior).

    python3 scripts/ep00_render.py plans/ep00/ep00_prologo.json output/ep00/animatic [--fps 12 --ss 1]

Salida (en <out>/stems/):
  master_limpio.mp4   imagen sin audio, sin marca, sin subtítulos quemados (títulos académicos incluidos)
  narracion.wav       voz A, loudnorm 2 pasadas I=-16 LUFS TP=-1.5 LRA=11 lineal, 48 kHz (sin otros efectos)
  subtitulos.srt      capa 1 (texto científico)
  mezcla_revision.mp4 master + narración, sólo para revisión
  episodio.json       segmentos, duraciones y huecos corporativos VACÍOS (marca de agua, logo, eslogan, cortinilla,
                      créditos, cierre, identidad sonora); música y SFX = null
"""
import argparse, hashlib, json, re, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.cine3d.director import render_plan

SLOTS = ["marca_de_agua", "logotipo", "eslogan", "cortinilla_productora", "creditos_apertura", "creditos_cierre",
         "tarjeta_final", "identidad_sonora"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def loudnorm(src, dst, I=-16, TP=-1.5, LRA=11):
    m = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(src), "-af", f"loudnorm=I={I}:TP={TP}:LRA={LRA}:print_format=json",
                        "-f", "null", "-"], capture_output=True, text=True).stderr
    j = json.loads(m[m.rindex("{"):m.rindex("}") + 1])
    af = (f"loudnorm=I={I}:TP={TP}:LRA={LRA}:measured_I={j['input_i']}:measured_TP={j['input_tp']}:measured_LRA={j['input_lra']}"
          f":measured_thresh={j['input_thresh']}:offset={j['target_offset']}:linear=true")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-af", af, "-ar", "48000", "-c:a", "pcm_s24le", str(dst)], check=True)
    return j


def stems(plan, meta, out):
    st = out / "stems"; st.mkdir(parents=True, exist_ok=True); mp4 = Path(meta["mp4"])
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(mp4), "-an", "-c:v", "copy", "-movflags", "+faststart",
                    "-metadata", "artist=Santiago Polo, MD", "-metadata", "comment=Cinematic Atlas · master limpio",
                    str(st / "master_limpio.mp4")], check=True)
    ln = loudnorm(out / f"voz_{meta['look']}.wav", st / "narracion.wav")
    shutil.copyfile(meta["srt"], st / "subtitulos.srt")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(st / "master_limpio.mp4"), "-i", str(st / "narracion.wav"),
                    "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest",
                    str(st / "mezcla_revision.mp4")], check=True)
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(st / "master_limpio.mp4")], capture_output=True, text=True).stdout)
    t = 0.0; segs = []
    for s in plan["shots"]:
        d = float(meta["durations"].get(s["id"], s["dur"]))
        segs.append({"id": s["id"], "inicio": round(t, 3), "dur": round(d, 3),
                     "tipo": s.get("rol") or ("previsualizacion_recurso_pendiente" if s.get("placeholder") else "plano")}); t += d
    ep = plan["episodio"]
    man = {"capitulo": ep["capitulo"], "episodio": ep["id"], "titulo_academico": ep["titulo_academico"], "autor": ep["autor"],
           "identidad_artistica": "Cinematic Atlas", "estado": plan.get("estado", "ANIMATIC · pendiente de aprobación de dirección"),
           "duracion_s": round(dur, 3), "fps": meta["fps"], "segmentos": segs,
           "apertura_narrativa": [x["id"] for x in segs if x["tipo"] == "titulo_academico"],
           "stems": {"master_limpio": {"archivo": "master_limpio.mp4", "sha256": sha(st / "master_limpio.mp4")},
                     "narracion": {"archivo": "narracion.wav", "sha256": sha(st / "narracion.wav"), "voz": "voz_a",
                                   "loudnorm_medido": {k: ln[k] for k in ("input_i", "input_tp", "input_lra")}},
                     "subtitulos": {"archivo": "subtitulos.srt", "capa": 1, "sha256": sha(st / "subtitulos.srt")},
                     "musica": None, "sfx": None},
           "huecos_corporativos": {k: None for k in SLOTS},
           "nota": "Identidad comercial suspendida: ningún elemento corporativo en el master. Los huecos se rellenan en "
                   "composición (studio.brand.apply) sin repetir el render biológico. Ensamblaje de capítulo: "
                   "scripts/ensamblar_capitulo.py (huecos sólo al inicio y al final del capítulo)."}
    (st / "episodio.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    return man


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("out")
    ap.add_argument("--fps", type=int, default=12); ap.add_argument("--ss", type=int, default=1)
    a = ap.parse_args(); out = Path(a.out)
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
    meta = render_plan(plan, out, ss=a.ss, fps=a.fps, log=lambda m: print(m, flush=True))
    meta["durations"] = {x["id"]: x["dur"] for x in plan["shots"]}  # duraciones efectivas tras ajustar a la voz
    for a in (meta.get("narration") or {}).get("adjusted", []): meta["durations"][a["shot"]] = a["to"]
    m = stems(plan, meta, out); print(json.dumps({k: m[k] for k in ("duracion_s", "estado")}, ensure_ascii=False))
