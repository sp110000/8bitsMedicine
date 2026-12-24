"""CLI:  python -m studio projects/embriologia_ep01_cgp.bioscene.json [--preview] [--frames 2]   (BioScene, motor V6)
        python -m studio validate archivo.bioscene.json
        python -m studio frame archivo.bioscene.json 12.5 -o frame.png
        python -m studio library -o biblioteca.png
        python -m studio projects/celulas_germinales.json [--no-video]                (formato clásico)
        python -m studio say "texto" -o salida [--voice kokoro:em_alex]
        python -m studio serve [--port 8000]
        python -m studio mcp [--url http://127.0.0.1:8000]      (puente stdio para clientes MCP)
        python -m studio op <list_voices|preview_voice|validate_project|generate_narration|render_preview|
                             render_video|get_render_status|get_render_result> --clave valor … [--wait]"""
import argparse, json, sys
from pathlib import Path

def main(argv=None):
    argv = argv if argv is not None else sys.argv[1:]
    if argv and argv[0] == "serve":
        from .server import serve
        p = argparse.ArgumentParser(); p.add_argument("--port", type=int, default=8000); p.add_argument("--host", default="0.0.0.0")
        a = p.parse_args(argv[1:]); return serve(a.host, a.port)
    if argv and argv[0] == "mcp":  # puente stdio para clientes MCP sin HTTP
        from .mcp import puente
        p = argparse.ArgumentParser(); p.add_argument("--url", default="http://127.0.0.1:8000")
        return puente(p.parse_args(argv[1:]).url)
    if argv and argv[0] == "say":
        from .tts import synthesize, DEFAULT_VOICE
        from .audio import write_wav, to_mp3, normalize_peak
        p = argparse.ArgumentParser(); p.add_argument("text"); p.add_argument("-o", default="voz"); p.add_argument("--voice", default=DEFAULT_VOICE); p.add_argument("--speed", type=float, default=1.0)
        a = p.parse_args(argv[1:]); audio, marks = synthesize(a.text, a.voice, a.speed)
        w = write_wav(a.o + ".wav", normalize_peak(audio)); to_mp3(w, a.o + ".mp3")
        Path(a.o + ".json").write_text(json.dumps(marks, ensure_ascii=False, indent=2), encoding="utf-8"); print(w); return
    if argv and argv[0] == "op":  # operaciones del motor: python -m studio op render_video --project x.json [--wait]
        from . import ops
        name = argv[1]; rest = argv[2:]; args = {}; wait = "--wait" in rest; rest = [x for x in rest if x != "--wait"]
        for k, v in zip(rest[::2], rest[1::2]):
            k = k.lstrip("-").replace("-", "_")
            try: args[k] = json.loads(v)
            except ValueError: args[k] = v
        r = ops.call(name, args)
        if wait and isinstance(r, dict) and r.get("job_id"):
            st = ops.wait(r["job_id"]); r = ops.get_render_result(r["job_id"]) if st["status"] == "done" else st
        print(json.dumps(r, ensure_ascii=False, indent=2)); return
    if argv and argv[0] == "validate":
        from .engine import dsl
        probs = dsl.validate(json.loads(Path(argv[1]).read_text(encoding="utf-8")))
        print("✓ BioScene válido" if not probs else "\n".join(probs)); return 1 if probs else 0
    if argv and argv[0] == "frame":
        from .engine import dsl
        from .bioscene import preview_png
        p = argparse.ArgumentParser(); p.add_argument("src"); p.add_argument("t", type=float); p.add_argument("-o", default="frame.png")
        a = p.parse_args(argv[1:]); print(preview_png(dsl.load(a.src), a.t, a.o)); return
    if argv and argv[0] == "library":
        from .engine.library_sheet import sheet
        p = argparse.ArgumentParser(); p.add_argument("-o", default="biblioteca.png")
        a = p.parse_args(argv[1:]); print(sheet(a.o)); return
    if argv and argv[0].endswith(".bioscene.json"):
        from .bioscene import produce as produce_bs
        p = argparse.ArgumentParser(); p.add_argument("src"); p.add_argument("--preview", action="store_true")
        p.add_argument("-o", "--outdir"); p.add_argument("--frames", type=float, default=None, help="exporta PNG cada N s")
        p.add_argument("--align", choices=["auto", "whisper", "estimate"])
        a = p.parse_args(argv)
        r = produce_bs(a.src, a.outdir, quality="preview" if a.preview else "final", frames_every=a.frames, align_method=a.align)
        print(json.dumps(r, ensure_ascii=False, indent=2)); return
    from .pipeline import produce, load
    p = argparse.ArgumentParser(); p.add_argument("project"); p.add_argument("--no-video", action="store_true"); p.add_argument("-o", "--outdir")
    a = p.parse_args(argv); print(json.dumps(produce(load(a.project), a.outdir, video=not a.no_video), ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
