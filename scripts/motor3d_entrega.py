"""Demostración del motor 3D multiescala (banco de pruebas EP06; experimental, no aprobado para publicación).
Encadena planos 3D ya renderizados —cada uno con su mundo, su cámara 3D y su dinámica— y añade solo capas 2D de
rótulos, leyendas y barra de escala (calculada con la cámara real del fotograma). Escribe también evidencia: hoja de
fotogramas, vistas múltiples del mismo instante y medidas reales de render.

    python3 scripts/motor3d_entrega.py            → output/v11/motor3d/<fecha>/
"""
import json
import math
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio import worlds  # noqa: E402
from studio.cine3d.anotaciones import font  # noqa: E402
from studio.cine3d.director import project  # noqa: E402
from studio.render.layers import label_layer, missing_glyphs  # noqa: E402
from studio.render.shot import camera_at, shot_hash  # noqa: E402

SHOTS = ROOT / "output/v11/shots"; LOG = ROOT / "output/v11/state/cap01_render3d.jsonl"
FPS = 24

# Segmentos: plano, fotogramas [a, b), rótulos/leyendas propios de la demostración (t = tiempo del plano)
SEGMENTOS = [
    {"spec": "projects/bysp/tejido3d/A_migracion.shot.json", "frames": [0, 72], "escala": (10.0, "micrómetros"),
     "titulo": "1 · Tejido: células, espacio intercelular y matriz",
     # sin rótulo de la membrana basal: su ancla queda tapada por una célula mesenquimal en este tramo (layers.py
     # no comprueba oclusión); el grosor exagerado se declara en la nota
     "labels": [{"anchor": "cgp", "text": "CGP migrando (color convencional)", "t": [0.3, 9.0]}],
     "nota": "Intestino posterior, 4–5 sem · tiempo aprox. 150× · grosores exagerados"},
    {"spec": "projects/bysp/kinesina/prueba_F_animacion.shot.json", "frames": [120, 192], "escala": (10.0, "nm"),
     "titulo": "2 · Proteínas: maquinaria molecular en movimiento",
     "labels": [{"anchor": "cabeza_unida", "text": "kinesina-1 (PDB 4HNA)", "t": [5.0, 9.0]},
                {"anchor": "microtubulo", "text": "microtúbulo (tubulina)", "t": [5.6, 9.0]}],
     "nota": "Paso mano sobre mano de 8 nm · tiempo ralentizado"},
    {"spec": "projects/bysp/motor3d/M4_cromatina.shot.json", "frames": [0, 84], "escala": (10.0, "nm"),
     "titulo": "3 · ADN y cromatina en el núcleo",
     "labels": [{"anchor": "fibra", "text": "fibra de cromatina de 10 nm", "t": [0.2, 1.5]},
                {"anchor": "octamero", "text": "nucleosoma (PDB 1KX5)", "t": [1.4, 2.6]},
                {"anchor": "adn_respiracion", "text": "el extremo del ADN se despega", "t": [2.4, 9.0]}],
     "nota": "Colores convencionales · tiempo ralentizado (ms → s)"},
]
PIE = "Recreación CGI 3D experimental · no aprobada para publicación"


def _dir_of(spec):
    """Carpeta del plano: hash vigente; si no tiene fotogramas, la más completa con el mismo id."""
    d = SHOTS / shot_hash(spec)
    if any((d / "master").glob("f*.png")):
        return d
    cands = [x for x in SHOTS.iterdir() if (x / "shot.json").exists() and any((x / "master").glob("f*.png"))
             and json.loads((x / "shot.json").read_text()).get("id") == spec["id"]
             and list(json.loads((x / "shot.json").read_text()).get("size", [])) == list(spec.get("size", []))]
    return max(cands, key=lambda x: (len(list((x / "master").glob("f*.png"))), x.stat().st_mtime))


def _escala(lay, W, H, spec, world, st, t, largo, unidad):
    """Barra de escala en el plano de enfoque: píxeles = largo · H / (2·tan(fov/2)·distancia al ancla enfocada); si no
    cabe, se acorta (10 → 5 → 2 → 1) para que la escala siga visible en los primeros planos."""
    eye, tgt, fov, _r, _u = camera_at(spec, world, st, t)
    lens = spec.get("lens") or {}
    a = world.anchors(st).get(lens.get("focus_on", ""), tgt)
    dist = float(np.linalg.norm(np.asarray(a, float) - eye))
    for f in (1.0, 0.5, 0.2, 0.1):
        px = largo * f * H / (2.0 * math.tan(math.radians(fov) / 2.0) * dist)
        if 8 <= px <= 0.6 * W:
            break
    else:
        return
    texto = f"{largo * f:g} {unidad}"
    d = ImageDraw.Draw(lay); x0, y0 = 0.07 * W, 0.875 * H
    d.rectangle([x0, y0, x0 + px, y0 + 0.004 * H], fill=(236, 238, 242, 230))
    d.text((x0, y0 + 0.008 * H), texto + " (en el plano de foco)", font=font(W * 0.018), fill=(236, 238, 242, 220))


def capa(seg, spec, world, i, W, H, tmp):
    t = i / FPS; st = world.state(float(spec.get("t0", 0.0)) + t)
    eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
    s2 = dict(spec, labels=seg["labels"], captions=[
        {"text": seg["titulo"], "t": [0, 1e9], "pos": [0.06, 0.035], "size": 0.024},
        {"text": seg["nota"], "t": [0, 1e9], "pos": [0.06, 0.075], "size": 0.019},
        {"text": PIE, "t": [0, 1e9], "pos": [0.06, 0.955], "size": 0.017}])
    label_layer(s2, world, st, t, eye, tgt, fov, roll, up, W, H, tmp, i, project)
    lay = Image.open(tmp / f"f{i:05d}.png").convert("RGBA")
    _escala(lay, W, H, spec, world, st, t, *seg["escala"])
    return lay


def main():
    out = ROOT / "output/v11/motor3d" / time.strftime("%Y%m%d-%H%M"); seq = out / "seq"; seq.mkdir(parents=True, exist_ok=True)
    tmp = out / "capas"; tmp.mkdir(exist_ok=True)
    k = 0; hoja = []; medidas = {}
    for seg in SEGMENTOS:
        for tx in [seg["titulo"], seg["nota"], PIE] + [lb["text"] for lb in seg["labels"]]:
            assert not missing_glyphs(tx), (tx, missing_glyphs(tx))
        spec = json.loads((ROOT / seg["spec"]).read_text()); d = _dir_of(spec)
        world = worlds.build(spec["world"]["type"], spec["world"].get("params"))
        W, H = spec["size"]
        rep = json.loads((d / "shot.json").read_text()); ts = [float(v) for v in rep.get("times_s", {}).values()]
        medidas[spec["id"]] = {"carpeta": d.name, "tamano": [W, H], "ss": spec.get("ss", 1), "fotogramas_plano": rep.get("frames"),
                               "s_por_fotograma_medio": round(sum(ts) / len(ts), 2) if ts else None,
                               "compilacion_s": rep.get("compile_s"), "mundo": spec["world"]["type"]}
        a, b = seg["frames"]
        for i in range(a, b):
            im = Image.open(d / "master" / f"f{i:05d}.png").convert("RGBA")
            im.alpha_composite(capa(seg, spec, world, i, W, H, tmp))
            im.convert("RGB").save(seq / f"f{k:05d}.png")
            if i in (a, (a + b) // 2, b - 1):
                hoja.append(im.convert("RGB").resize((360, 640)))
            k += 1
    mp4 = out / "BySP_motor3D_demo_9x16.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(seq / "f%05d.png"), "-c:v", "libx264",
                    "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)], check=True)
    h = Image.new("RGB", (360 * 3, 640 * len(SEGMENTOS)))
    for j, im in enumerate(hoja):
        h.paste(im, (360 * (j % 3), 640 * (j // 3)))
    h.save(out / "hoja_fotogramas.png")
    # evidencia 3D: el mismo instante de M4 (t = 3,3 s) desde tres cámaras distintas, cada una renderizada de nuevo
    vistas = []
    for v in "ABC":
        sp = json.loads((ROOT / f"projects/bysp/motor3d/V4_{v}.shot.json").read_text())
        try:
            dv = _dir_of(sp)
        except ValueError:
            break
        rv = json.loads((dv / "shot.json").read_text())
        medidas[sp["id"]] = {"carpeta": dv.name, "camara_ojo_nm": sp["camera"]["keys"][0]["eye"], "s_fotograma_con_compilacion":
                             rv.get("mean_s_per_frame")}
        im = Image.open(dv / "master" / "f00000.png").convert("RGB").resize((540, 960))
        dr = ImageDraw.Draw(im); dr.text((24, 24), f"vista {v} · mismo instante (t = 3,3 s)", font=font(22), fill=(236, 238, 242))
        vistas.append(im)
    if len(vistas) == 3:
        comp = Image.new("RGB", (540 * 3, 960)); [comp.paste(im, (540 * j, 0)) for j, im in enumerate(vistas)]
        comp.save(out / "M4_tres_vistas_mismo_instante.png")
    medidas["_entorno"] = {"cpu": "4 núcleos, sin GPU (Mesa llvmpipe)", "duracion_s": round(k / FPS, 2), "fotogramas": k,
                           "nota": "s/fotograma medido por plano en su propio render; ver contención en cap01_render3d.jsonl"}
    (out / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1))
    for f in seq.glob("*.png"):
        f.unlink()
    seq.rmdir()
    print(out, k, "fotogramas")


if __name__ == "__main__":
    main()
