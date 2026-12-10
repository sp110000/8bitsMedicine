"""Orquestador BioScene: archivo .bioscene.json → narración → alineación → video → QA.

Orden deliberado: primero se genera la voz; su duración real fija la duración
de cada escena y los eventos biológicos se anclan a frases/palabras narradas.
"""
from __future__ import annotations
import hashlib
import json
import shutil
import time
from pathlib import Path
import numpy as np
from .config import OUTPUT, SAMPLE_RATE
from .audio import write_wav, to_mp3, normalize_peak
from .narration import narrate, to_srt, save_timeline
from .engine import dsl


def _slug(doc):
    m = doc["meta"]
    import re, unicodedata
    s = unicodedata.normalize("NFKD", f"{m['series']}-ep{m['episode']:02d}-{m['topic']}").encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60]


def narration_for(doc, out, log=print, align_method=None):
    """Genera (o reutiliza de caché) narración + timeline con marcas por palabra."""
    nar = doc.get("narration", {})
    proj = {"voice": nar.get("voice", "kokoro:em_alex"), "speed": nar.get("speed", 1.0),
            "max_speed": nar.get("max_speed", 1.12), "duration": doc.get("output", {}).get("duration", 60),
            "fit": True, "gap": nar.get("gap", 0.75), "lead_in": nar.get("lead_in", 0.6),
            "scenes": [{"text": s["narration"]} for s in doc["scenes"]]}
    key = hashlib.sha1(json.dumps(proj, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:12]
    cache = out / f".narration_{key}.json"
    wav = out / "narracion.wav"
    method = align_method or nar.get("align", "auto")
    if cache.exists() and wav.exists():
        tl = json.loads(cache.read_text(encoding="utf-8"))
        if method == "estimate" or tl.get("alignment", {}).get("method", "").startswith("whisper"):
            log(f"[voz] reutilizando narración en caché ({key})"); return tl, wav
    audio, tl = narrate(proj, log=log)
    audio = normalize_peak(audio)
    write_wav(wav, audio); to_mp3(wav, out / "narracion.mp3")
    from .align import align
    align(tl, wav, method=method, log=log)
    cache.write_text(json.dumps(tl, ensure_ascii=False), encoding="utf-8")
    return tl, wav


def produce(src, outdir=None, quality="final", video=True, qa=True, log=print, frames_every=None, align_method=None):
    t0 = time.time()
    if not isinstance(src, dict):
        _raw = json.loads(Path(src).read_text(encoding="utf-8"))
        doc = _raw if _raw.get("engine") == "cine" else dsl.load(src)
    else:
        doc = src
    if doc.get("engine") == "cine":
        from .cine import schema as cine_schema
        probs = cine_schema.validate(doc)
        for w in cine_schema.warnings(doc):
            log(f"[cine] aviso: {w}")
    else:
        probs = dsl.validate(doc)
    if probs:
        raise dsl.BioSceneError("\n".join(probs))
    out = Path(outdir or OUTPUT / _slug(doc)); out.mkdir(parents=True, exist_ok=True)
    ta = time.time()
    tl, wav = narration_for(doc, out, log, align_method)
    t_audio = time.time() - ta
    if not (out / "narracion.mp3").exists():
        to_mp3(wav, out / "narracion.mp3")
    save_timeline(tl, out / "timeline.json")
    (out / "subtitulos.srt").write_text(to_srt(tl), encoding="utf-8")
    (out / "episodio.bioscene.json").write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"[voz] {tl['voice']} · velocidad {tl['speed']} · alineación {tl.get('alignment', {})}")
    res = {"dir": str(out), "wav": str(wav), "mp3": str(out / "narracion.mp3"), "srt": str(out / "subtitulos.srt"),
           "timeline": str(out / "timeline.json"), "bioscene": str(out / "episodio.bioscene.json")}
    if video:
        from .engine.render import render_video
        name = "video.mp4" if quality == "final" else "preview.mp4"
        mp4, layout, ents, perf = render_video(doc, tl, wav, out / name, quality=quality, log=log,
                                               frames_dir=(out / "frames") if frames_every else None, frame_every=frames_every)
        res["mp4"] = str(mp4)
        if doc.get("brand", {}) is not False:  # identidad corporativa: capa independiente, a resolución final
            from . import brand
            res["brand"] = brand.apply(mp4, brand.config(doc.get("brand") or None), log=log)
        perf["audio_seconds"] = round(t_audio, 1)
        res["perf"] = perf; log(f"[rendimiento] {perf}")
        (out / "layout.json").write_text(json.dumps(layout), encoding="utf-8")
        (out / "entities.json").write_text(json.dumps(ents), encoding="utf-8")
        (out / "perf.json").write_text(json.dumps(perf, indent=2), encoding="utf-8")
        if qa and quality == "final":
            from . import qa as qa_mod
            rep = qa_mod.run(mp4, wav, tl, layout, out / "qa", expect=(1080, 1920, 30, tl["duration"]), entities=ents, doc=doc)
            res["qa"] = {"passed": rep["passed"], "failed": [c["check"] for c in rep["checks"] if not c["pass"]],
                         "sheet": rep["contact_sheet"]}
            log(f"[qa] {'OK' if rep['passed'] else 'FALLOS: ' + ', '.join(res['qa']['failed'])}")
    rv = doc.get("review", {})
    res["review"] = rv.get("status", "borrador")
    if rv.get("status") != "aprobado":
        log("[revisión] episodio NO aprobado por el médico responsable: no publicar hasta su aprobación.")
    res["seconds"] = round(time.time() - t0, 1)
    return res


def preview_png(doc, t, out_png, tl=None):
    """Fotograma de previsualización (sin narración real: usa duraciones estimadas si no hay timeline)."""
    from .engine.render import Episode
    if tl is None:
        tl = estimate_timeline(doc)
    from .engine.render import make_episode
    ep = make_episode(doc, tl)
    img, _ = ep.frame(float(t))
    img.save(out_png)
    return out_png


def estimate_timeline(doc, wps=2.55):
    """Timeline aproximado (≈2,55 palabras/s) para previsualizar sin sintetizar voz. Marcado como estimado."""
    from .textnorm import split_sentences
    T = doc.get("output", {}).get("duration", 60); t = 0.6; scenes = []
    for s in doc["scenes"]:
        st = t; sents = []
        for x in split_sentences(s["narration"]):
            d = len(x.split()) / wps
            sents.append({"text": x, "start": t, "end": t + d}); t += d + 0.3
        scenes.append({"index": len(scenes), "start": st, "speech_end": t, "sentences": sents}); t += 0.75
    k = min(1.0, (T - 2.5) / t)
    for sc in scenes:
        sc["start"] *= k; sc["speech_end"] *= k
        for x in sc["sentences"]:
            x["start"] *= k; x["end"] *= k
    for i, sc in enumerate(scenes):
        sc["end"] = scenes[i + 1]["start"] if i + 1 < len(scenes) else T
        sc["start"] = 0.0 if i == 0 else sc["start"]
    tl = {"duration": T, "outro_start": scenes[-1]["speech_end"] + 0.5, "speed": 1.0, "voice": "estimada", "scenes": scenes}
    from .align import _estimate_sentence
    for sc in scenes:
        for x in sc["sentences"]:
            x["words"] = _estimate_sentence(x)
    tl["alignment"] = {"method": "estimate", "coverage": 0.0}
    return tl
