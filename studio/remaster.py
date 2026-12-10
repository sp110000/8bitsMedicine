"""Remasterización de vídeos originales aprobados: se conserva la imagen original (sus animaciones
anatómicas, sin sustituirlas), se elimina la narración antigua y se genera una nueva con voz neuronal
propia; cada escena se resincroniza con su nueva locución.

Proyecto (JSON, sin campos ejecutables):
{
  "remaster": "1.0",
  "id": "embriologia_ep01",
  "title": "Células germinales primordiales",
  "source_video": "projects/originales/ep01.mp4",      # dentro de projects/ u output/uploads/
  "voice": "kokoro:em_alex", "speed": 1.0, "max_speed": 1.12,
  "subtitles": {"burn": true, "cover_box": [0.04, 0.76, 0.92, 0.12]},   # opcional: tapa subtítulos antiguos (fracciones)
  "scenes": [ {"id": "linaje", "start": 0.0, "end": 8.5, "narration": "…"}, … ],
  "review": {"status": "pendiente"}
}

Resincronización por escena (sin inventar contenido):
  - si la nueva voz cabe en la escena original → imagen intacta, la voz empieza en el corte;
  - si no cabe → primero se ralentiza la imagen hasta ×1.25 (movimiento aún natural) y, si hace falta,
    se prolonga el último fotograma; el informe lo declara escena a escena.
"""
from __future__ import annotations
import json, subprocess
from pathlib import Path
import numpy as np
from .config import OUTPUT, ROOT, SAMPLE_RATE

MAX_SLOW = 1.25
LEAD = 0.35
TAIL_GAP = 0.45
FORBIDDEN = {"exec", "command", "script", "shell", "cmd", "python", "filter", "ffmpeg"}


def _src(doc):
    p = Path(doc["source_video"])
    p = (ROOT / p).resolve() if not p.is_absolute() else p.resolve()
    ok = any(a in p.parents for a in [(ROOT / "projects").resolve(), (OUTPUT / "uploads").resolve(), (ROOT / "samples").resolve()])
    if not ok:
        raise ValueError("source_video fuera de projects/, samples/ u output/uploads/")
    return p


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True, check=True)
    j = json.loads(r.stdout); v = next(s for s in j["streams"] if s["codec_type"] == "video")
    n, d = map(int, v["r_frame_rate"].split("/"))
    return {"w": v["width"], "h": v["height"], "fps": n / d, "duration": float(j["format"]["duration"]),
            "audio": any(s["codec_type"] == "audio" for s in j["streams"])}


def validate(doc):
    probs = []

    def walk(x, d=0):
        if d > 8:
            probs.append("anidamiento excesivo"); return
        if isinstance(x, dict):
            for k, v in x.items():
                if k.lower() in FORBIDDEN:
                    probs.append(f"clave no permitida: {k}")
                walk(v, d + 1)
        elif isinstance(x, list):
            for v in x:
                walk(v, d + 1)
    walk(doc)
    if doc.get("remaster") != "1.0":
        probs.append("remaster debe ser '1.0'")
    sc = doc.get("scenes")
    if not isinstance(sc, list) or not sc or len(sc) > 40:
        probs.append("scenes: lista de 1–40 escenas"); return probs
    try:
        src = _src(doc)
        if not src.is_file():
            probs.append(f"vídeo original no encontrado: {doc['source_video']}")
        elif src.stat().st_size > 500_000_000:
            probs.append("vídeo original > 500 MB")
        else:
            dur = probe(src)["duration"]
            if sc[-1]["end"] > dur + 0.1:
                probs.append(f"la última escena termina en {sc[-1]['end']} s pero el vídeo dura {dur:.2f} s")
    except (KeyError, ValueError) as e:
        probs.append(str(e))
    prev = 0.0
    for i, s in enumerate(sc):
        for k in ("id", "start", "end", "narration"):
            if k not in s:
                probs.append(f"escena {i}: falta {k}")
        if "start" in s and "end" in s:
            if not (0 <= s["start"] < s["end"]):
                probs.append(f"escena {s.get('id', i)}: start/end inválidos")
            if s["start"] + 1e-3 < prev:
                probs.append(f"escena {s.get('id', i)}: se solapa con la anterior")
            prev = s["end"]
        if len(str(s.get("narration", ""))) > 1200:
            probs.append(f"escena {s.get('id', i)}: narración demasiado larga")
    cb = (doc.get("subtitles") or {}).get("cover_box")
    if cb is not None and (len(cb) != 4 or not all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in cb)):
        probs.append("subtitles.cover_box: 4 fracciones entre 0 y 1")
    return probs


def describe(doc):
    p = probe(_src(doc))
    return {"title": doc.get("title"), "source": p, "scenes": [s["id"] for s in doc["scenes"]],
            "review": doc.get("review", {}).get("status", "pendiente")}


def preview(doc, out, times=None):
    src = _src(doc); dur = probe(src)["duration"]
    times = times or [round(s["start"] + (s["end"] - s["start"]) / 2, 2) for s in doc["scenes"]][:12]
    files = []
    for t in times:
        p = Path(out) / f"orig_t{t:05.1f}.png"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{min(t, dur - 0.05):.2f}", "-i", str(src), "-frames:v", "1",
                        "-vf", "scale=540:-2:flags=neighbor", str(p)], check=True)
        files.append({"t": t, "path": str(p)})
    return {"frames": files, "timeline": "original"}


# ------------------------------------------------------------------ narración
def narrate(doc, out, log=print):
    from .tts import synthesize, DEFAULT_VOICE
    from .audio import write_wav, to_mp3, normalize_peak
    from .narration import to_srt, save_timeline
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    cache = out / ".remaster_narr.json"
    key = json.dumps([doc["scenes"], doc.get("voice"), doc.get("speed"), doc.get("max_speed")], sort_keys=True, ensure_ascii=False)
    if cache.exists() and (out / "narracion_escenas.npz").exists():
        c = json.loads(cache.read_text(encoding="utf-8"))
        if c["key"] == key:
            log("[voz] reutilizando narración en caché"); return c["plan"]
    voice = doc.get("voice", DEFAULT_VOICE); base = float(doc.get("speed", 1.0)); vmax = float(doc.get("max_speed", 1.12))
    clips, plan = {}, []
    for s in doc["scenes"]:
        L = s["end"] - s["start"]
        sp = base
        a, marks = synthesize(s["narration"], voice, sp)
        need = len(a) / SAMPLE_RATE + LEAD + TAIL_GAP
        if need > L * MAX_SLOW and sp < vmax:  # acelera lo justo y nunca por encima de max_speed
            sp = min(vmax, sp * need / (L * MAX_SLOW))
            a, marks = synthesize(s["narration"], voice, sp)
        clips[s["id"]] = a.astype(np.float32)
        plan.append({"id": s["id"], "speed": round(sp, 3), "speech": round(len(a) / SAMPLE_RATE, 3), "marks": marks})
        log(f"[voz] {s['id']}: {len(a) / SAMPLE_RATE:.1f} s de voz para {L:.1f} s de imagen (velocidad {sp:.2f})")
    np.savez_compressed(out / "narracion_escenas.npz", **clips)
    cache.write_text(json.dumps({"key": key, "plan": plan}, ensure_ascii=False), encoding="utf-8")
    return plan


def retime(doc, plan):
    """Plan de montaje: duración nueva de cada escena y cómo se consigue."""
    rows, t = [], 0.0
    for s, p in zip(doc["scenes"], plan):
        L = s["end"] - s["start"]; need = p["speech"] + LEAD + TAIL_GAP
        if need <= L:
            slow, hold, how = 1.0, 0.0, "imagen intacta"
        elif need <= L * MAX_SLOW:
            slow, hold, how = need / L, 0.0, f"imagen ralentizada ×{need / L:.2f}"
        else:
            slow, hold = MAX_SLOW, need - L * MAX_SLOW
            how = f"imagen ralentizada ×{MAX_SLOW:.2f} + {hold:.1f} s de último fotograma"
        new = L * slow + hold
        rows.append({"id": s["id"], "src": [s["start"], s["end"]], "new_start": round(t, 3), "new_len": round(new, 3),
                     "slow": round(slow, 3), "hold": round(hold, 3), "how": how, "voice_at": round(t + LEAD, 3)})
        t += new
    return rows


def _ass(timeline, W, H, path, box=None):
    f = lambda x: f"{int(x // 3600)}:{int(x % 3600 // 60):02d}:{x % 60:05.2f}"
    fs = int(H * 0.026)
    head = ("[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 0\n\n[V4+ Styles]\n"
            "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, "
            "StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n"
            "Style: S,DejaVu Sans,%d,&H00FFFFFF,&H00FFFFFF,&H002A1A12,&HE0281A10,-1,0,0,0,100,100,0,0,3,%d,0,2,%d,%d,%d,1\n\n"
            "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n") % (
        W, H, fs, max(2, fs // 4), int(W * 0.08), int(W * 0.08),
        int(H * (1 - box[1] - box[3]) + H * box[3] * 0.25) if box else int(H * 0.15))
    lines = [f"Dialogue: 0,{f(s['start'])},{f(s['end'])},S,,0,0,0,,{s['text']}" for sc in timeline["scenes"] for s in sc["sentences"]]
    Path(path).write_text(head + "\n".join(lines) + "\n", encoding="utf-8")


def render(doc, out, log=print, quality="final"):
    from .audio import write_wav, to_mp3, normalize_peak
    from .narration import to_srt, save_timeline
    from .align import align
    out = Path(out); src = _src(doc); info = probe(src)
    plan = narrate(doc, out, log)
    clips = np.load(out / "narracion_escenas.npz")
    rows = retime(doc, plan)
    total = rows[-1]["new_start"] + rows[-1]["new_len"]
    # audio nuevo
    mix = np.zeros(int((total + 0.2) * SAMPLE_RATE), np.float32)
    tl = {"voice": doc.get("voice", "kokoro:em_alex"), "speed": max(p["speed"] for p in plan), "duration": round(total, 3), "scenes": []}
    for r, p in zip(rows, plan):
        a = clips[r["id"]]; i = int(r["voice_at"] * SAMPLE_RATE); mix[i:i + len(a)] += a[: len(mix) - i]
        tl["scenes"].append({"index": len(tl["scenes"]), "start": r["voice_at"], "speech_end": r["voice_at"] + p["speech"],
                             "sentences": [{**m, "start": round(m["start"] + r["voice_at"], 3), "end": round(m["end"] + r["voice_at"], 3)} for m in p["marks"]]})
    wav = write_wav(out / "narracion.wav", normalize_peak(mix)); to_mp3(wav, out / "narracion.mp3")
    tl["alignment"] = align(tl, wav, method=doc.get("align", "auto"), log=log)
    save_timeline(tl, out / "timeline.json"); (out / "subtitulos.srt").write_text(to_srt(tl), encoding="utf-8")
    # imagen: segmentos retemporizados (sin audio original)
    W, H = (info["w"], info["h"]) if quality == "final" else (info["w"] // 2 // 2 * 2, info["h"] // 2 // 2 * 2)
    fps = round(info["fps"]) or 30
    segdir = out / "segmentos"; segdir.mkdir(exist_ok=True)
    lst = []
    for r in rows:
        p = segdir / f"{r['id']}_{quality}.mp4"
        vf = [f"setpts={r['slow']:.4f}*(PTS-STARTPTS)", f"fps={fps}"]
        if r["hold"] > 0:
            vf.append(f"tpad=stop_mode=clone:stop_duration={r['hold']:.3f}")
        vf.append(f"scale={W}:{H}:flags=neighbor")
        cb = (doc.get("subtitles") or {}).get("cover_box")
        if cb:
            vf.append(f"drawbox=x=iw*{cb[0]}:y=ih*{cb[1]}:w=iw*{cb[2]}:h=ih*{cb[3]}:color=0x0a0f24:t=fill")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{r['src'][0]:.3f}", "-to", f"{r['src'][1]:.3f}", "-i", str(src),
                        "-an", "-vf", ",".join(vf), "-t", f"{r['new_len']:.3f}", "-c:v", "libx264", "-preset",
                        "medium" if quality == "final" else "veryfast", "-crf", "16" if quality == "final" else "24",
                        "-pix_fmt", "yuv420p", str(p)], check=True)
        lst.append(p); log(f"[imagen] {r['id']}: {r['how']}")
    (segdir / "lista.txt").write_text("".join(f"file '{p.name}'\n" for p in lst), encoding="utf-8")
    name = "video.mp4" if quality == "final" else "preview.mp4"
    vf = []
    if (doc.get("subtitles") or {}).get("burn", True):
        _ass(tl, W, H, out / "subtitulos.ass", (doc.get("subtitles") or {}).get("cover_box")); vf = ["-vf", f"ass={out / 'subtitulos.ass'}"]
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(segdir / "lista.txt"), "-i", str(wav),
                    *vf, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "medium" if quality == "final" else "veryfast",
                    "-crf", "16" if quality == "final" else "24", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                    "-shortest", "-movflags", "+faststart", str(out / name)], check=True)
    report = {"source": str(src), "source_info": info, "new_duration": round(total, 2), "scenes": rows,
              "alignment": tl["alignment"], "review": doc.get("review", {}).get("status", "pendiente"),
              "note": "La imagen procede íntegramente del vídeo original aprobado; sólo se sustituye la voz y se retemporiza."}
    (out / "remaster_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    sheet = None
    try:
        from .qa import contact_sheet
        sheet = contact_sheet(out / name, out / "hoja_de_contacto.png", [round(x, 1) for x in np.linspace(0.6, total - 0.6, 12)])
    except Exception as e:
        log(f"[qa] hoja de contacto no generada: {e}")
    from .ops import _rel
    return {"mp4": _rel(out / name), "mp3": _rel(out / "narracion.mp3"), "srt": _rel(out / "subtitulos.srt"),
            "contact_sheet": _rel(sheet) if sheet else None, "report": _rel(out / "remaster_report.json"),
            "paths": {"mp4": str(out / name), "mp3": str(out / "narracion.mp3")},
            "duration": round(total, 2), "review": report["review"]}
