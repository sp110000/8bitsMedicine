"""Comparación objetiva V7.x ↔ V8 sobre escenas equivalentes del mismo episodio.

    PYTHONPATH=. python3 tools/compare_versions.py A.mp4:A_timeline.json:etiqueta B.mp4:B_timeline.json:etiqueta ... --out DIR

- Métricas de studio/cine/metrics.py sobre cada MP4 (misma región del mundo, mismos criterios).
- Fotogramas emparejados en el punto medio de cada escena equivalente (por índice de escena) y recortes 1:1.
- Clip comparativo lado a lado (escena por escena, 2 s de cada una) con FFmpeg.
"""
import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.cine.metrics import analyze, frames


def mids(tl):
    sc = tl["scenes"]
    return [((s["start"] + (sc[i + 1]["start"] if i + 1 < len(sc) else tl["duration"])) / 2) for i, s in enumerate(sc)]


def main():
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]); out.mkdir(parents=True, exist_ok=True)
    vids = [a.split(":") for a in args if a.count(":") == 2]
    rep = {}
    for mp4, tlp, name in vids:
        print("métricas", name, flush=True)
        m = analyze(mp4, samples=14, windows=3); rep[name] = m
    (out / "metricas.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1), encoding="utf-8")
    # fotogramas emparejados
    T = [mids(json.loads(Path(tlp).read_text(encoding="utf-8"))) for _, tlp, _ in vids]
    n = min(len(t) for t in T)
    tw, th = 270, 480
    sheet = Image.new("RGB", (n * (tw + 6) + 6, len(vids) * (th + 22) + 6), (8, 10, 24)); d = ImageDraw.Draw(sheet)
    crops = Image.new("RGB", (len(vids) * 366 + 6, n * 446 + 6), (8, 10, 24)); dc = ImageDraw.Draw(crops)
    for r, ((mp4, _, name), ts) in enumerate(zip(vids, T)):
        for c in range(n):
            f = next(frames(mp4, ts[c], 0.04))
            im = Image.fromarray(f)
            im.save(out / f"{name}_escena{c + 1}.png")
            x, y = 6 + c * (tw + 6), 6 + r * (th + 22)
            sheet.paste(im.resize((tw, th), Image.LANCZOS), (x, y)); d.text((x, y + th + 4), f"{name} · escena {c + 1}", fill=(255, 200, 160))
            crops.paste(im.crop((360, 640, 720, 1080)), (6 + r * 366, 6 + c * 446))
            dc.text((10 + r * 366, 8 + c * 446), f"{name} · e{c + 1} (1:1)", fill=(255, 255, 0))
    sheet.save(out / "comparativa_escenas.png"); crops.save(out / "comparativa_recortes_1a1.png")
    # clip lado a lado: 2 s del punto medio de cada escena
    parts = []
    for c in range(n):
        p = out / f"_par{c}.mp4"
        ins = []
        for (mp4, _, _), ts in zip(vids, T):
            ins += ["-ss", f"{max(0, ts[c] - 1):.2f}", "-t", "2", "-i", mp4]
        fl = "".join(f"[{i}:v]scale=540:960:flags=area,setsar=1[v{i}];" for i in range(len(vids)))
        fl += "".join(f"[v{i}]" for i in range(len(vids))) + f"hstack=inputs={len(vids)}[o]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", *ins, "-filter_complex", fl, "-map", "[o]", "-r", "30",
                        "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", str(p)], check=True)
        parts.append(p)
    lst = out / "_lista.txt"; lst.write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy",
                    str(out / "comparativa_lado_a_lado.mp4")], check=True)
    for p in parts + [lst]:
        p.unlink()
    print(json.dumps({k: {x: v[x] for x in ("spatial", "pixel_grid", "temporal", "bytes", "bitrate_kbps")} for k, v in rep.items()},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
