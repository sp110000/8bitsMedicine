"""Alineación temporal por palabras de la narración.

Método 'whisper': transcribe el audio real con faster-whisper (MIT, modelo
abierto, CPU int8) con marcas por palabra y las empareja con el guion mediante
alineación de secuencias. Las palabras que el reconocedor no devuelve (siglas
expandidas, p. ej. «SCF» → «ese ce efe») se interpolan entre vecinas alineadas
y se marcan con aligned=False. El informe declara la cobertura medida.

Método 'estimate': reparto proporcional a la longitud de cada palabra dentro de
la frase (cuyos límites SÍ son exactos, pues cada frase se sintetiza aparte).
Es una estimación y así se etiqueta: nunca se presenta como alineación exacta.
"""
from __future__ import annotations
import difflib
import functools
import re
import unicodedata


def _n(w):
    w = unicodedata.normalize("NFKD", w.lower()).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", w)


def _estimate_sentence(s):
    words = s["text"].split()
    tot = sum(len(w) + 2 for w in words) or 1
    t, out = s["start"], []
    dur = s["end"] - s["start"]
    for w in words:
        d = dur * (len(w) + 2) / tot
        out.append({"w": w, "start": round(t, 3), "end": round(t + d, 3), "aligned": False})
        t += d
    return out


@functools.lru_cache(maxsize=1)
def _model(size):
    from faster_whisper import WhisperModel
    return WhisperModel(size, device="cpu", compute_type="int8")


def _load16k(path):
    """Decodifica el WAV sin PyAV (evita incompatibilidades de versión) y remuestrea a 16 kHz."""
    import wave
    import numpy as np
    with wave.open(str(path)) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
    n = int(len(a) * 16000 / sr)
    return np.interp(np.linspace(0, len(a) - 1, n), np.arange(len(a)), a).astype(np.float32)


def align(timeline, wav_path, method="auto", model="small", log=print):
    """Añade s['words'] a cada frase del timeline. Devuelve informe {method, coverage}."""
    sents = [s for sc in timeline["scenes"] for s in sc["sentences"]]
    rec = None
    if method in ("auto", "whisper"):
        try:
            m = _model(model)
            prompt = " ".join(s["text"] for s in sents)[:800]
            segs, _ = m.transcribe(_load16k(wav_path), language="es", word_timestamps=True, beam_size=5,
                                   initial_prompt=prompt, vad_filter=False)
            rec = [(w.word.strip(), w.start, w.end) for sg in segs for w in (sg.words or [])]
        except Exception as e:  # sin modelo/sin red: se declara la estimación
            if method == "whisper":
                raise
            log(f"[align] whisper no disponible ({type(e).__name__}): estimación por longitud")
    if not rec:
        for s in sents:
            s["words"] = _estimate_sentence(s)
        rep = {"method": "estimate", "coverage": 0.0}
        timeline["alignment"] = rep
        return rep
    script = [(si, w) for si, s in enumerate(sents) for w in s["text"].split()]
    A = [_n(w) for _, w in script]; B = [_n(w[0]) for w in rec]
    sm = difflib.SequenceMatcher(None, A, B, autojunk=False)
    hit = {}
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            hit[blk.a + k] = rec[blk.b + k]
    words = []
    for i, (si, w) in enumerate(script):
        if i in hit:
            _, a, b = hit[i]
            words.append({"si": si, "w": w, "start": a, "end": b, "aligned": True})
        else:
            words.append({"si": si, "w": w, "start": None, "end": None, "aligned": False})
    # interpolación de huecos dentro de cada frase, acotada a los límites exactos de frase
    for si, s in enumerate(sents):
        ws = [w for w in words if w["si"] == si]
        for w in ws:  # una marca alineada fuera de su frase se descarta
            if w["aligned"] and not (s["start"] - 0.3 <= w["start"] <= s["end"] + 0.3):
                w.update(start=None, end=None, aligned=False)
        n = len(ws); i = 0
        while i < n:
            if ws[i]["start"] is not None:
                i += 1; continue
            j = i
            while j < n and ws[j]["start"] is None:
                j += 1
            t0 = ws[i - 1]["end"] if i > 0 else s["start"]
            t1 = ws[j]["start"] if j < n else s["end"]
            span = ws[i:j]; tot = sum(len(x["w"]) + 2 for x in span) or 1; t = t0
            for x in span:
                d = max(0.0, t1 - t0) * (len(x["w"]) + 2) / tot
                x["start"], x["end"] = t, t + d; t += d
            i = j
        prev = s["start"]
        for x in ws:  # monotonía
            x["start"] = round(max(prev, min(x["start"], s["end"])), 3)
            x["end"] = round(max(x["start"], min(x["end"], s["end"])), 3); prev = x["start"]
        s["words"] = [{"w": x["w"], "start": x["start"], "end": x["end"], "aligned": x["aligned"]} for x in ws]
    cov = sum(w["aligned"] for w in words) / max(1, len(words))
    rep = {"method": f"whisper-{model}", "coverage": round(cov, 3)}
    timeline["alignment"] = rep
    log(f"[align] {rep['method']}: {cov:.0%} de las palabras alineadas con el audio real")
    return rep
