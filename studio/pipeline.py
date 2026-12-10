"""Orquestador: proyecto JSON → narración (WAV/MP3) + timeline + SRT + MP4."""
from __future__ import annotations
import json, re, time
from pathlib import Path
from .config import OUTPUT
from .narration import narrate, to_srt, save_timeline
from .audio import write_wav, to_mp3, normalize_peak, probe

def slug(s):
    import unicodedata
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:60] or "proyecto"

def produce(project: dict, outdir=None, video=True, log=print) -> dict:
    t0 = time.time(); out = Path(outdir or OUTPUT / slug(project.get("title", "proyecto"))); out.mkdir(parents=True, exist_ok=True)
    audio, tl = narrate(project, log=log); audio = normalize_peak(audio)
    wav = write_wav(out / "narracion.wav", audio); mp3 = to_mp3(wav, out / "narracion.mp3")
    save_timeline(tl, out / "timeline.json"); (out / "subtitulos.srt").write_text(to_srt(tl), encoding="utf-8")
    log(f"[audio] listo en {time.time() - t0:.1f}s (velocidad {tl['speed']})")
    res = {"dir": str(out), "wav": str(wav), "mp3": str(mp3), "timeline": str(out / "timeline.json"), "srt": str(out / "subtitulos.srt")}
    if video:
        from .video import render
        mp4 = render(project, tl, wav, out / "video.mp4", log=log); res["mp4"] = str(mp4); res["probe"] = probe(mp4)
    res["seconds"] = round(time.time() - t0, 1); log(f"[ok] {res['seconds']}s → {out}")
    return res

def load(path): return json.loads(Path(path).read_text(encoding="utf-8"))
