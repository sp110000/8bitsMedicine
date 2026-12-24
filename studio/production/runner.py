"""Manejadores de trabajos (lista CERRADA). Cada manejador recibe sólo datos JSON ya validados por el compilador.

    python -m studio.production.runner <db> <job_id> <owner> <result.json>
Lo lanza el trabajador en un subproceso aislado (un fallo del contexto GL o de memoria no tumba la cola).
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

from .manifest import ROOT

OUT = Path(os.environ.get("BYSP_OUTPUT_DIR", ROOT / "output" / "v11"))
SHOTS = OUT / "shots"
STAGES = OUT / "stages"
ENTREGAS = OUT / "entregas"
SR = 48000


class NonRetryable(Exception):
    """Error de contenido (no de máquina): reintentar no lo arregla."""


def _ff(*a):
    subprocess.run(["ffmpeg", "-y", "-v", "error", *map(str, a)], check=True)


def _dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


# ------------------------------------------------------------------------------------------------ render
def h_render_shot(p, ctx):
    from ..render.shot import render_shot
    from . import budget
    rep = render_shot(p["spec"], SHOTS, labels=False, log=ctx["log"], should_stop=ctx["should_stop"])
    if not rep["complete"]:
        raise RuntimeError("plano incompleto (cancelado o interrumpido); lo hecho queda en caché")
    if rep.get("times_s") and len(rep["times_s"]) >= 3:
        budget.record(rep, p["spec"]["world"]["type"], p["spec"].get("profile", "cinematic"), note=p["spec"].get("id"))
    return {"dir": rep["dir"], "frames": rep["frames"], "mean_s_per_frame": rep["mean_s_per_frame"],
            "peak_rss_mb": rep.get("peak_rss_mb")}, {"kind": "shot", "path": rep["dir"]}


def h_labels(p, ctx):
    from ..render.layers import render_labels
    d = render_labels(p["spec"], SHOTS / p["shot_hash"], p["lang"], log=ctx["log"])
    return {"dir": str(d) if d else None}, {"kind": "labels", "path": str(d) if d else None}


# ------------------------------------------------------------------------------------------------ audio
def h_tts(p, ctx):
    import soundfile as sf
    from scipy.signal import resample_poly
    from .. import tts
    from ..config import SAMPLE_RATE
    from . import cas
    d = STAGES / "tts" / p["key"]; d.mkdir(parents=True, exist_ok=True)
    a, marks = tts.synthesize(p["text"], voice=p["voice"], speed=p["speed"])
    a = resample_poly(a, SR, SAMPLE_RATE).astype(np.float32)
    tmp = d / ".voz.wav"; sf.write(tmp, a, SR, subtype="FLOAT"); os.replace(tmp, d / "voz.wav")
    (d / "marks.json").write_text(json.dumps(marks, ensure_ascii=False, indent=1), encoding="utf-8")
    c = cas.put_file(d / "voz.wav")
    return {"dir": str(d), "seconds": round(len(a) / SR, 3), "sentences": len(marks)}, {"kind": "tts", "path": str(d), **c}


def h_music(p, ctx):
    import soundfile as sf
    from . import music
    d = STAGES / "music" / p["key"]; d.mkdir(parents=True, exist_ok=True)
    x = music.bed(p["duration"], p.get("id") or "contemplativo_re", seed=int(p.get("seed", 7)), level_db=float(p.get("gain_db", -28)))
    tmp = d / ".musica.wav"; sf.write(tmp, x, SR, subtype="FLOAT"); os.replace(tmp, d / "musica.wav")
    return {"dir": str(d), "seconds": round(len(x) / SR, 3)}, {"kind": "music", "path": str(d)}


# ------------------------------------------------------------------------------------------------ montaje
def _srt(cues):
    from ..cine3d.voice import to_srt
    return to_srt(cues)


# libass mide FontSize, márgenes y contorno de un SRT sobre una resolución virtual de 384×288 (PlayResX/Y), NO sobre
# los píxeles del vídeo: hay que expresar los tamaños en esas unidades (fallo del piloto 3: subtítulos ≈ 3× grandes).
ASS_PLAY_X, ASS_PLAY_Y = 384, 288
SUB_FONT_FRAC = 0.036      # altura del cuerpo de letra / alto del vídeo (≈ 35 px a 960, ≈ 69 px a 1920)


def _subtitle_style(W, H):
    from ..cine3d.anotaciones import FONT
    size = round(ASS_PLAY_Y * SUB_FONT_FRAC, 1)
    return FONT.parent, (f"FontName=Instrument Sans SemiBold,FontSize={size},PrimaryColour=&H00F2F0EC,OutlineColour=&H80101010,"
                         f"BorderStyle=1,Outline=0.6,Shadow=0,MarginV={int(ASS_PLAY_Y * 0.10)},"
                         f"MarginL={int(ASS_PLAY_X * 0.08)},MarginR={int(ASS_PLAY_X * 0.08)}")


def h_compose(p, ctx):
    """Planos + capas + voz + música + subtítulos → entregables (limpio y publicación) y su manifiesto."""
    import soundfile as sf
    from ..render.layers import encode, label_hash
    from . import cas
    plan = p["plan"]; ep = plan["episode"]; lang = plan["lang"]
    out = ENTREGAS / ep["id"] / f"{ep['version']}-{lang}-{plan['compose_key'][:8]}"
    work = out / ".work"; work.mkdir(parents=True, exist_ok=True)
    fps = {s["fps"] for s in plan["shots"]}; sizes = {tuple(s["spec"]["size"]) for s in plan["shots"]}
    if len(fps) != 1 or len(sizes) != 1:
        raise NonRetryable(f"planos con fps/tamaño distintos: {fps} {sizes}")
    fps = fps.pop(); W, H = sizes.pop()
    clean, lab = [], []
    for i, s in enumerate(plan["shots"]):
        sd = SHOTS / s["hash"]
        if not all((sd / "master" / f"f{j:05d}.png").exists() for j in range(s["frames"])):
            raise RuntimeError(f"faltan fotogramas del plano {s['id']} ({s['hash']})")
        ld = sd / f"labels_{lang}_{label_hash(s['spec'], lang)}"
        a = work / f"{i:03d}_limpio.mp4"; b = work / f"{i:03d}_rotulos.mp4"
        if not a.exists():
            encode(sd, a, fps, crf=10)
        if not b.exists():
            encode(sd, b, fps, crf=10, labels_dir=ld if ld.exists() else None)
        clean.append(a); lab.append(b)
    for name, parts in (("limpio", clean), ("rotulos", lab)):
        lst = work / f"{name}.txt"; lst.write_text("".join(f"file '{x.name}'\n" for x in parts))
        _ff("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", work / f"{name}_v.mp4")
    T = _dur(work / "limpio_v.mp4"); N = int(round(T * SR))
    # voz por escena (nunca se recorta ni se acelera: si no cabe, error de contenido)
    voz = np.zeros(N, np.float32); cues = []
    for sc in plan["scenes"]:
        if not sc.get("audio"):
            continue
        d = STAGES / "tts" / sc["audio"]
        a, sr = sf.read(d / "voz.wav", dtype="float32"); marks = json.loads((d / "marks.json").read_text(encoding="utf-8"))
        t0 = sc["t0"] + float(p.get("lead_in", 0.35)); i0 = int(t0 * SR)
        end_allowed = sc["t0"] + sc["duration"] - 0.15
        if t0 + len(a) / SR > end_allowed + 1e-3:
            raise NonRetryable(f"la locución de {sc['id']} ({len(a) / SR:.2f} s) no cabe en la escena ({sc['duration']:.2f} s): "
                               "alarga los planos; el texto no se modifica")
        voz[i0:i0 + len(a)] += a[: max(0, N - i0)]
        cues += [{"text": m["text"], "start": round(t0 + m["start"], 3), "end": round(t0 + m["end"], 3)} for m in marks]
    has_voice = bool(cues)
    mix = np.stack([voz, voz], 1) * 0.92
    if plan.get("music"):
        m, _ = sf.read(STAGES / "music" / plan["music"]["key"] / "musica.wav", dtype="float32")
        m = np.pad(m, ((0, max(0, N - len(m))), (0, 0)))[:N]
        env = np.convolve(np.abs(voz), np.ones(int(0.25 * SR)) / int(0.25 * SR), "same")
        duck = 1.0 - 0.6 * np.clip(env / (env.max() * 0.25 + 1e-9), 0, 1)
        mix += m * duck[:, None]
    sf.write(work / "mezcla_pre.wav", mix, SR, subtype="FLOAT")
    _ff("-i", work / "mezcla_pre.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", SR, "-c:a", "pcm_s24le", out / "mezcla.wav")
    if has_voice:
        sf.write(out / "narracion.wav", voz, SR, subtype="FLOAT")
        (out / f"subtitulos_{lang}.srt").write_text(_srt(cues), encoding="utf-8")
    # entregables: máster limpio (sin texto ni marca) y versión de publicación (rótulos + subtítulos)
    _ff("-i", work / "limpio_v.mp4", "-i", out / "mezcla.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac",
        "-b:a", "256k", "-shortest", "-movflags", "+faststart", out / "master_limpio.mp4")
    vf = []
    if has_voice and plan.get("subtitles", {}).get("burn", True):
        fdir, style = _subtitle_style(W, H)
        srt = (out / f"subtitulos_{lang}.srt").resolve()
        vf = ["-vf", f"subtitles={srt}:fontsdir={fdir}:force_style='{style}'"]
    pub = out / f"publicacion_{lang}.mp4"
    _ff("-i", work / "rotulos_v.mp4", "-i", out / "mezcla.wav", "-map", "0:v", "-map", "1:a", *vf, "-c:v", "libx264",
        "-preset", "slow", "-crf", "16", "-profile:v", "high", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
        "-shortest", "-movflags", "+faststart", pub)
    brand_rep = None
    if plan.get("brand", {}).get("watermark") or plan.get("brand", {}).get("end_card"):
        from .. import brand
        cfg = brand.config({"watermark": {"enabled": bool(plan["brand"].get("watermark"))},
                            "end_card": {"enabled": bool(plan["brand"].get("end_card"))}})
        brand_rep = brand.apply(pub, cfg, log=ctx["log"])
    files = {}
    for f in sorted(out.glob("*")):
        if f.is_file():
            files[f.name] = cas.put_file(f)
    man = {"schema": "bysp.delivery/1", "episode": ep, "lang": lang, "quality": plan["quality"], "compose_key": plan["compose_key"],
           "duration_s": round(T, 3), "fps": fps, "size": [W, H], "shots": [{k: s[k] for k in ("id", "hash", "labels_hash", "world",
           "profile", "backend", "classification")} for s in plan["shots"]], "narration_sha256": plan.get("narration_sha256"),
           "sources": plan.get("sources"), "approvals": plan.get("approvals"), "brand": brand_rep,
           "files": {k: {"sha256": v["sha256"], "bytes": v["bytes"]} for k, v in files.items()},
           "approval_state": {"technical": "pendiente (QA automática)", "scientific": "pendiente", "editorial": "pendiente",
                              "direction": "pendiente"},
           "created": time.strftime("%Y-%m-%dT%H:%M:%S")}
    (out / "entrega.json").write_text(json.dumps(man, ensure_ascii=False, indent=1), encoding="utf-8")
    import shutil
    shutil.rmtree(work, ignore_errors=True)
    return {"dir": str(out), "duration_s": round(T, 3), "files": sorted(files)}, {"kind": "delivery", "path": str(out)}


# ------------------------------------------------------------------------------------------------ QA técnica
def h_qa(p, ctx):
    from . import qa
    rep = qa.check_delivery(p["dir"], p["plan"])
    (Path(p["dir"]) / "qa.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    if not rep["passed"]:
        raise NonRetryable("QA técnica: " + "; ".join(rep["failures"]))
    return rep, {"kind": "qa", "path": str(Path(p["dir"]) / "qa.json")}


HANDLERS = {"render_shot": h_render_shot, "labels": h_labels, "tts": h_tts, "music": h_music, "compose": h_compose, "qa": h_qa}


def main(db, jid, owner, result_path):
    from .jobs import JobStore
    st = JobStore(db); job = st.get(jid)
    if job is None or job["kind"] not in HANDLERS:
        raise SystemExit(f"trabajo desconocido o manejador no registrado: {jid}")
    flag = Path(result_path).with_suffix(".cancel")
    ctx = {"log": lambda *a: print(*a, flush=True), "should_stop": lambda: flag.exists()}
    try:
        res, art = HANDLERS[job["kind"]](job["payload"], ctx)
        out = {"ok": True, "result": res, "artifact": art}
    except NonRetryable as e:
        out = {"ok": False, "retry": False, "error": str(e)}
    except Exception as e:  # noqa: BLE001 — se registra y el trabajador decide si reintenta
        import traceback
        out = {"ok": False, "retry": True, "error": f"{type(e).__name__}: {e}\n{traceback.format_exc()[-1500:]}"}
    tmp = Path(result_path).with_suffix(".tmp"); tmp.write_text(json.dumps(out, ensure_ascii=False)); os.replace(tmp, result_path)


if __name__ == "__main__":
    main(*sys.argv[1:5])
