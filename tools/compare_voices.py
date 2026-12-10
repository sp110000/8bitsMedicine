"""Genera muestras comparables de cada voz y, si está faster-whisper, mide
inteligibilidad (WER) y velocidad (RTF).  python tools/compare_voices.py"""
import re, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.tts import VOICES, synthesize
from studio.audio import write_wav, to_mp3, normalize_peak
from studio.config import SAMPLE_RATE

TEXT = ("Las células germinales primordiales son las precursoras de los gametos. Se originan en el epiblasto, "
        "migran a través del mesenterio dorsal del intestino posterior, y colonizan las crestas gonadales "
        "hacia la sexta semana del desarrollo embrionario.")
OUT = Path(__file__).resolve().parent.parent / "samples"

def main():
    OUT.mkdir(exist_ok=True)
    try:
        from faster_whisper import WhisperModel; asr = WhisperModel("small", device="cpu", compute_type="int8")
    except Exception:
        asr = None
    norm = lambda s: re.sub(r"[^\wáéíóúñü ]", "", s.lower()).split()
    rows = ["| voz | licencia | duración | RTF | WER |", "|---|---|---|---|---|"]
    for key, v in VOICES.items():
        try:
            t = time.time(); a, _ = synthesize(TEXT, key); el = time.time() - t
        except Exception as e:
            rows.append(f"| {key} | {v['license']} | — | — | error: {type(e).__name__} |"); continue
        name = key.replace(":", "_"); w = write_wav(OUT / f"{name}.wav", normalize_peak(a)); to_mp3(w, OUT / f"{name}.mp3"); w.unlink()
        dur = len(a) / SAMPLE_RATE; wer = "—"
        if asr:
            import jiwer
            segs, _ = asr.transcribe(a, language="es", beam_size=5)
            wer = f"{jiwer.wer(' '.join(norm(TEXT)), ' '.join(norm(' '.join(s.text for s in segs)))):.1%}"
        rows.append(f"| {key} | {v['license']} | {dur:.1f}s | {el / dur:.2f} | {wer} |")
    print("\n".join(rows))

if __name__ == "__main__":
    main()
