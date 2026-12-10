"""Narración por escenas con marcas temporales y ajuste automático a la duración objetivo."""
from __future__ import annotations
import math
import json
import numpy as np
from .config import SAMPLE_RATE, DEFAULT_DURATION
from .tts import synthesize, DEFAULT_VOICE

LEAD_IN, SCENE_GAP, TAIL = 0.5, 0.55, 1.2
MAX_SPEED, MIN_SPEED = 1.30, 0.90

def _build(scenes, voice, speed, gap=SCENE_GAP, lead=LEAD_IN):
    sil = lambda s: np.zeros(int(s * SAMPLE_RATE), np.float32)
    parts, timeline, t = [sil(lead)], [], lead
    for i, sc in enumerate(scenes):
        audio, marks = synthesize(sc.get("text", ""), voice=voice, speed=speed)
        d = len(audio) / SAMPLE_RATE
        timeline.append({"index": i, "start": t, "speech_end": t + d,
                         "sentences": [{**m, "start": round(m["start"] + t, 3), "end": round(m["end"] + t, 3)} for m in marks]})
        parts += [audio, sil(gap)]; t += d + gap
    return np.concatenate(parts), timeline

def narrate(project: dict, log=print):
    """project = {voice, speed, duration, fit, scenes:[{text,...}]}.
    Devuelve (audio exacto de `duration` s, timeline)."""
    voice = project.get("voice", DEFAULT_VOICE)
    speed = float(project.get("speed", 1.0))
    target = float(project.get("duration", DEFAULT_DURATION))
    scenes = project["scenes"]
    max_speed = float(project.get("max_speed", MAX_SPEED))
    gap0 = float(project.get("gap", SCENE_GAP)); lead = float(project.get("lead_in", LEAD_IN))
    audio, tl = _build(scenes, voice, speed, gap0, lead)
    need = len(audio) / SAMPLE_RATE + TAIL
    if project.get("fit", True) and need > target:
        new = min(max_speed, speed * need / target * 1.02)
        log(f"[fit] narración {need:.1f}s > {target:.0f}s → velocidad {speed:.2f}→{new:.2f}")
        speed = new; audio, tl = _build(scenes, voice, speed, gap0, lead)
        need = len(audio) / SAMPLE_RATE + TAIL
    while need > target and gap0 > 0.3 and len(scenes) > 1:
        # V8: antes que acelerar más o recortar, se acortan las pausas entre escenas (mín. 0,3 s)
        gap0 = max(0.3, gap0 - 0.15)
        audio, tl = _build(scenes, voice, speed, gap0, lead)
        need = len(audio) / SAMPLE_RATE + TAIL
        log(f"[fit] pausas entre escenas → {gap0:.2f}s · narración {need:.1f}s")
    if need > target and project.get("overflow", "extend") == "extend":
        # nunca se corta contenido académico: la duración se amplía y se informa
        log(f"[warn] la narración ({need:.1f}s) no cabe en {target:.0f}s sin cortar: duración ampliada a {math.ceil(need * 10) / 10:.1f}s.")
        target = math.ceil(need * 10) / 10
    slack = target - need
    if slack > 0 and len(scenes) > 1:
        # reparte parte del tiempo sobrante como respiración entre escenas; el resto es el cierre
        extra = min(0.9, slack * 0.4 / len(scenes))
        if extra > 0.05:
            audio, tl = _build(scenes, voice, speed, gap0 + extra, lead)
    if need > target:
        log(f"[warn] la narración ({need:.1f}s) excede {target:.0f}s aun acelerada: se recorta. Acorta el guion.")
    n = int(target * SAMPLE_RATE)
    audio = np.pad(audio, (0, max(0, n - len(audio))))[:n]
    # cada escena dura hasta el inicio de la siguiente; la última se extiende al final
    for i, s in enumerate(tl):
        s["end"] = tl[i + 1]["start"] if i + 1 < len(tl) else target
        s["start"] = 0.0 if i == 0 else s["start"]
    last = tl[-1]["speech_end"] + 0.8
    outro = round(last, 3) if target - last >= 3.0 else None
    return audio, {"duration": target, "outro_start": outro, "speed": round(speed, 3), "voice": voice, "scenes": tl}

def to_srt(timeline) -> str:
    f = lambda x: f"{int(x//3600):02d}:{int(x%3600//60):02d}:{int(x%60):02d},{int(round(x%1*1000)):03d}"
    out, k = [], 1
    for sc in timeline["scenes"]:
        for s in sc["sentences"]:
            out.append(f"{k}\n{f(s['start'])} --> {f(s['end'])}\n{s['text']}\n"); k += 1
    return "\n".join(out)

def save_timeline(timeline, path):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(timeline, fh, ensure_ascii=False, indent=2)
