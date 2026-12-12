"""Ensamblaje de un capítulo continuo a partir de los stems de sus episodios (sin intros ni créditos intermedios).

    python3 scripts/ensamblar_capitulo.py SALIDA ep_dir1/stems ep_dir2/stems ...

Concatena master_limpio.mp4 (re-codifica sólo el contenedor de vídeo final), narracion.wav y subtitulos.srt con
desfases. Los huecos corporativos se declaran UNA vez, al inicio y al final del capítulo (vacíos mientras la
identidad esté suspendida). Los títulos académicos de cada episodio se conservan: forman parte del relato.
"""
import json, re, subprocess, sys
from pathlib import Path


def _t(s):
    h, m, r = s.split(":"); sec, ms = r.split(","); return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def _f(x):
    ms = int(round(x * 1000)); return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def main(out, eps):
    out = Path(out); out.mkdir(parents=True, exist_ok=True); eps = [Path(e) for e in eps]
    mans = [json.loads((e / "episodio.json").read_text(encoding="utf-8")) for e in eps]
    (out / "v.txt").write_text("".join(f"file '{(e / 'master_limpio.mp4').resolve()}'\n" for e in eps))
    (out / "a.txt").write_text("".join(f"file '{(e / 'narracion.wav').resolve()}'\n" for e in eps))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(out / "v.txt"), "-c", "copy",
                    str(out / "capitulo_master_limpio.mp4")], check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(out / "a.txt"), "-c", "copy",
                    str(out / "capitulo_narracion.wav")], check=True)
    cues, off, idx = [], 0.0, []
    for e, m in zip(eps, mans):
        for blk in re.split(r"\n\s*\n", (e / "subtitulos.srt").read_text(encoding="utf-8").strip()):
            ln = blk.splitlines()
            if len(ln) >= 3:
                a, b = ln[1].split(" --> "); cues.append((_t(a) + off, _t(b) + off, "\n".join(ln[2:])))
        idx.append({"episodio": m["episodio"], "inicio": round(off, 3), "dur": m["duracion_s"], "titulo_academico": m["titulo_academico"]})
        off += m["duracion_s"]
    (out / "capitulo_subtitulos.srt").write_text("\n".join(f"{i + 1}\n{_f(a)} --> {_f(b)}\n{t}\n" for i, (a, b, t) in enumerate(cues)),
                                                 encoding="utf-8")
    slots = list(mans[0]["huecos_corporativos"])
    man = {"capitulo": mans[0]["capitulo"], "duracion_s": round(off, 3), "episodios": idx,
           "huecos_corporativos": {"inicio": {k: None for k in slots}, "final": {k: None for k in slots}},
           "nota": "sin intros ni créditos intermedios; música y SFX por capítulo, pendientes"}
    (out / "capitulo.json").write_text(json.dumps(man, indent=1, ensure_ascii=False), encoding="utf-8")
    for f in ("v.txt", "a.txt"): (out / f).unlink()
    return man


if __name__ == "__main__":
    print(json.dumps(main(sys.argv[1], sys.argv[2:]), ensure_ascii=False)[:400])
