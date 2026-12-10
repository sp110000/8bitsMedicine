"""CLI:  python -m studio projects/celulas_germinales.json [--no-video]
        python -m studio say "texto" -o salida [--voice kokoro:em_alex]
        python -m studio serve [--port 8000]"""
import argparse, json, sys
from pathlib import Path

def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if argv and argv[0] == "serve":
        from .server import serve
        p = argparse.ArgumentParser(); p.add_argument("--port", type=int, default=8000); p.add_argument("--host", default="0.0.0.0")
        a = p.parse_args(argv[1:]); return serve(a.host, a.port)
    if argv and argv[0] == "say":
        from .tts import synthesize, DEFAULT_VOICE
        from .audio import write_wav, to_mp3, normalize_peak
        p = argparse.ArgumentParser(); p.add_argument("text"); p.add_argument("-o", default="voz"); p.add_argument("--voice", default=DEFAULT_VOICE); p.add_argument("--speed", type=float, default=1.0)
        a = p.parse_args(argv[1:]); audio, marks = synthesize(a.text, a.voice, a.speed)
        w = write_wav(a.o + ".wav", normalize_peak(audio)); to_mp3(w, a.o + ".mp3")
        Path(a.o + ".json").write_text(json.dumps(marks, ensure_ascii=False, indent=2), encoding="utf-8"); print(w); return
    from .pipeline import produce, load
    p = argparse.ArgumentParser(); p.add_argument("project"); p.add_argument("--no-video", action="store_true"); p.add_argument("-o", "--outdir")
    a = p.parse_args(argv); print(json.dumps(produce(load(a.project), a.outdir, video=not a.no_video), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
