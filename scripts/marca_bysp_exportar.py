"""BySP Studios · exporta la identidad como capas independientes (reutiliza studio.brand; nada se rehace).

    python3 scripts/marca_bysp_exportar.py output/marca_bysp [--master clip_limpio.mp4]

Salida: simbolo_bysp.png · logotipo_bysp.png (identidad completa, transparente) · marca_agua_animada.mov y
cierre_bysp.mov / apertura_bysp.mov (ProRes 4444 con alfa, 1080×1920, 30 fps) · marca_agua_compacta.png · previsualizacion_bysp.mp4
(composición sobre una COPIA de un máster limpio existente: el máster original no se toca).
"""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio import brand

ON = {"watermark": {"enabled": True}, "end_card": {"enabled": True}}


def mov(frames, out, fps):
    with tempfile.TemporaryDirectory() as d:
        for i, im in enumerate(frames): im.save(f"{d}/{i:05d}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps), "-i", f"{d}/%05d.png", "-c:v", "prores_ks",
                        "-profile:v", "4444", "-pix_fmt", "yuva444p10le", "-metadata", "artist=Santiago Polo, MD", str(out)], check=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--master"); ap.add_argument("--plan"); ap.add_argument("--resumen", default=""); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True); W, H, fps = 1080, 1920, 30
    cfg = brand.config(ON); full = brand.config({**ON, "watermark": {"enabled": True, "opacity": 1.0}})
    shutil.copyfile(brand.ASSETS / cfg["symbol"], out / "simbolo_bysp.png")
    L = brand.anim_layout(W, H, full); x, y, w, h = L["box"]
    brand.watermark_at(W, H, 0.0, full).crop((x - 8, y - 8, x + w + 8, y + h + 8)).save(out / "logotipo_bysp.png")
    mov(brand.watermark_anim_frames(W, H, fps, cfg), out / "marca_agua_animada.mov", fps)
    brand.watermark_compact(W, H, cfg).save(out / "marca_agua_compacta.png")
    mov(brand.end_card_frames(W, H, fps, cfg), out / "cierre_bysp.mov", fps)
    mov(brand.end_card_frames(W, H, fps, cfg, opening=True, duration=3.0), out / "apertura_bysp.mov", fps)
    if a.plan:  # plantilla de descripción de YouTube: atribuciones de terceros + copyright oficial
        P = json.loads(Path(a.plan).read_text(encoding="utf-8"))
        (out / "descripcion_youtube.txt").write_text(brand.youtube_description(P.get("title", ""), a.resumen,
                                                     P.get("references", []), P, cfg), encoding="utf-8")
    if a.master:
        prev = out / "previsualizacion_bysp.mp4"; shutil.copyfile(a.master, prev); print(brand.apply(prev, cfg))
    print("\n".join(sorted(p.name for p in out.iterdir())))
