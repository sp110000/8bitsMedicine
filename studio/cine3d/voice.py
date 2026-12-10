"""Narración de un plan de rodaje 3D: voz neuronal Kokoro (la misma de los episodios V7/V8) + subtítulos.

Cada plano puede llevar `"narration": "texto"`. La voz se sintetiza frase a frase (marcas exactas para subtítulos)
y se coloca al inicio de su plano. Si la locución no cabe, el plano se ALARGA (nunca se corta contenido académico)
y se informa en `narration.adjusted`. El trazado 3D no cambia: sólo la duración del plano y la pista de audio.
"""
from __future__ import annotations
import math
import numpy as np

LEAD, TAIL = 0.35, 0.45   # silencio antes de hablar y respiración final dentro de cada plano


def has_narration(plan):
    return any(s.get("narration") for s in plan["shots"])


def prepare(plan, log=print, reserve_end=0.0):
    """plan validado → (plan con duraciones ajustadas, audio float32 de toda la pieza, cues, informe).
    reserve_end: segundos finales sin voz (cierre corporativo); si la locución llega hasta ahí, se alarga el último plano."""
    from studio.tts import synthesize, DEFAULT_VOICE
    from studio.config import SAMPLE_RATE as SR
    voice = plan.get("voice", DEFAULT_VOICE); speed = float(plan.get("speed", 1.0))
    parts, adjusted = [], []
    for s in plan["shots"]:
        txt = (s.get("narration") or "").strip()
        if not txt:
            parts.append((s, None, [])); continue
        audio, marks = synthesize(txt, voice=voice, speed=speed)
        need = LEAD + len(audio) / SR + TAIL
        if need > s["dur"]:
            new = math.ceil(need * 10) / 10
            adjusted.append({"shot": s["id"], "from": s["dur"], "to": new})
            log(f"[voz] plano {s['id']}: la locución ({need:.1f} s) no cabe en {s['dur']:.1f} s → plano ampliado a {new:.1f} s")
            s["dur"] = new
        parts.append((s, audio, marks))
    t0, last_end = 0.0, 0.0
    for s, audio, marks in parts:
        if audio is not None:
            last_end = t0 + LEAD + len(audio) / SR
        t0 += s["dur"]
    deficit = last_end + 0.15 - (t0 - reserve_end)
    if reserve_end and deficit > 0:
        s = plan["shots"][-1]; new = math.ceil((s["dur"] + deficit) * 10) / 10
        adjusted.append({"shot": s["id"], "from": s["dur"], "to": new, "motivo": "cierre corporativo sin voz"})
        log(f"[voz] último plano {s['id']} ampliado a {new:.1f} s para que la voz termine antes del cierre")
        s["dur"] = new
    T = sum(s["dur"] for s in plan["shots"])
    track = np.zeros(int(round(T * SR)) + 1, np.float32); cues = []; t0 = 0.0
    for s, audio, marks in parts:
        if audio is not None:
            a = int(round((t0 + LEAD) * SR)); track[a:a + len(audio)] += audio[:max(0, len(track) - a)]
            cues += [{"text": m["text"], "start": round(t0 + LEAD + m["start"], 3), "end": round(t0 + LEAD + m["end"], 3)}
                     for m in marks]
        t0 += s["dur"]
    pk = float(np.abs(track).max()) or 1.0
    track = track * min(1.0, 0.89 / pk)
    return plan, track, cues, {"voice": voice, "speed": speed, "adjusted": adjusted, "cues": len(cues),
                               "duration": round(T, 2)}


def cue_at(cues, t):
    for c in cues:
        if c["start"] <= t < c["end"] + 0.15:
            return c["text"]
    return None


def to_srt(cues):
    def ts(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
    return "\n".join(f"{i + 1}\n{ts(c['start'])} --> {ts(c['end'])}\n{c['text']}\n" for i, c in enumerate(cues))
