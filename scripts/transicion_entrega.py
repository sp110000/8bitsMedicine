"""Montaje de la prueba de continuidad multiescala (tejido → … → ADN). Encadena planos 3D YA renderizados con fundidos
de 0,5 s en el punto de foco y añade solo capas 2D: rótulos (con control de oclusión), campo de visión real del
fotograma (2·d·tan(fov/2)·ancho/alto, con d = distancia de la cámara al objetivo enfocado), escalera de niveles y
barra de escala. Experimental: no aprobado para publicación.

    python3 scripts/transicion_entrega.py   → output/v11/transicion/<fecha>/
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
from scripts.motor3d_entrega import _dir_of  # noqa: E402
from studio import worlds  # noqa: E402
from studio.cine3d.anotaciones import font  # noqa: E402
from studio.cine3d.director import project  # noqa: E402
from studio.render.layers import label_layer, missing_glyphs  # noqa: E402
from studio.render.shot import camera_at  # noqa: E402

FPS = 24; W, H = 1080, 1920; FUNDIDO = 12
NIVELES = ["tejido", "espacio intercelular", "membrana", "citoplasma", "núcleo", "cromatina", "ADN"]
SEGMENTOS = [
    {"spec": "projects/bysp/transicion/T1_tejido_membrana.shot.json", "frames": [0, 60],
     "niveles": [(0, 0), (22, 1), (46, 2)], "titulo": "Tejido → espacio intercelular → membrana",
     "extra": [{"anchor": "objetivo", "text": "membrana de la CGP con microvellosidades", "t": [1.7, 2.5]}],
     "nota": "Intestino posterior, 4–5 sem · contraste óptico realzado"},
    {"spec": "projects/bysp/transicion/T2_membrana_nucleo.shot.json", "frames": [0, 84],
     "niveles": [(0, 2), (26, 3), (64, 4)], "titulo": "Membrana → citoplasma → envoltura nuclear",
     "extra": [], "nota": "Región celular genérica (ilustrativa) · sección de aprox. 150 nm"},
    {"spec": "projects/bysp/motor3d/M4_cromatina.shot.json", "frames": [0, 84],
     "niveles": [(0, 5), (50, 6)], "titulo": "Núcleo → cromatina → ADN",
     "extra": [], "nota": "Nucleosoma PDB 1KX5 · ADN B · tiempo ralentizado"},
]
M4_LABELS = [{"anchor": "fibra", "text": "fibra de cromatina de 10 nm", "t": [0.2, 1.5]},
             {"anchor": "octamero", "text": "nucleosoma (PDB 1KX5)", "t": [1.4, 2.6]},
             {"anchor": "adn_respiracion", "text": "ADN: doble hélice", "t": [2.4, 3.5]}]
PIE = "Recreación CGI 3D experimental · no aprobada para publicación"


class _ConObjetivo:
    """Mundo con un ancla más: el objetivo de la cámara (el punto enfocado) en este fotograma."""
    def __init__(self, w, tgt):
        self.w, self.tgt = w, tgt

    def anchors(self, st):
        return dict(self.w.anchors(st), objetivo=np.asarray(self.tgt, float))


def _campo(spec, world, st, t, w, h):
    eye, tgt, fov, _r, _u = camera_at(spec, world, st, t)
    d = float(np.linalg.norm(np.asarray(tgt, float) - eye))
    return 2.0 * d * math.tan(math.radians(fov) / 2.0) * w / h * float(world.METERS_PER_UNIT)


def _fmt(m):
    return f"{m * 1e6:.1f} micras".replace(".", ",") if m >= 1e-6 else f"{m * 1e9:.0f} nm"


def _hud(lay, campo, nivel):
    d = ImageDraw.Draw(lay)
    d.text((0.06 * W, 0.835 * H), f"campo de visión: {_fmt(campo)}", font=font(W * 0.024), fill=(240, 242, 246, 235))
    x = 0.70 * W; y0 = 0.30 * H
    for k, n in enumerate(NIVELES):
        on = k == nivel; y = y0 + k * 0.045 * H
        d.ellipse([x, y + 8, x + 14, y + 22], fill=(255, 196, 150, 240) if on else (150, 152, 160, 150))
        if k < len(NIVELES) - 1:
            d.line([x + 7, y + 24, x + 7, y + 0.045 * H + 6], fill=(150, 152, 160, 120), width=2)
        d.text((x + 26, y), n, font=font(W * (0.021 if on else 0.017)), fill=(250, 250, 252, 245) if on else (190, 192, 200, 170))


def capa(seg, spec, world, i, tmp):
    t = i / FPS; st = world.state(float(spec.get("t0", 0.0)) + t)
    eye, tgt, fov, roll, up = camera_at(spec, world, st, t)
    labs = (spec.get("labels") or M4_LABELS) + seg["extra"]
    s2 = dict(spec, labels=labs, captions=[
        {"text": "Prueba de continuidad multiescala", "t": [0, 1e9], "pos": [0.06, 0.035], "size": 0.024},
        {"text": seg["titulo"], "t": [0, 1e9], "pos": [0.06, 0.075], "size": 0.02},
        {"text": seg["nota"], "t": [0, 1e9], "pos": [0.06, 0.105], "size": 0.017},
        {"text": PIE, "t": [0, 1e9], "pos": [0.06, 0.955], "size": 0.017}])
    w2 = _ConObjetivo(world, tgt)
    sw, sh = spec["size"]
    label_layer(s2, w2, st, t, eye, tgt, fov, roll, up, W, H, tmp, i, project)
    lay = Image.open(tmp / f"f{i:05d}.png").convert("RGBA")
    nivel = max(n for f0, n in seg["niveles"] if i >= f0)
    return lay, _campo(spec, world, st, t, sw, sh), nivel


def main():
    out = ROOT / "output/v11/transicion" / time.strftime("%Y%m%d-%H%M"); seq = out / "seq"; seq.mkdir(parents=True, exist_ok=True)
    clips, medidas = [], {}
    for seg in SEGMENTOS:
        spec = json.loads((ROOT / seg["spec"]).read_text()); d = _dir_of(spec)
        for tx in [seg["titulo"], seg["nota"], PIE] + [lb["text"] for lb in (spec.get("labels") or M4_LABELS) + seg["extra"]]:
            assert not missing_glyphs(tx), (tx, missing_glyphs(tx))
        world = worlds.build(spec["world"]["type"], spec["world"].get("params"))
        rep = json.loads((d / "shot.json").read_text()); ts = [float(v) for v in rep.get("times_s", {}).values()]
        medidas[spec["id"]] = {"carpeta": d.name, "tamano_render": spec["size"], "s_por_fotograma_mediana": round(float(np.median(ts)), 2) if ts else None,
                               "mundo": spec["world"]["type"]}
        tmp = out / "capas" / spec["id"]; tmp.mkdir(parents=True, exist_ok=True)
        fr = []
        a, b = seg["frames"]
        for i in range(a, b):
            im = Image.open(d / "master" / f"f{i:05d}.png").convert("RGB")
            if im.size != (W, H):
                im = im.resize((W, H), Image.LANCZOS)
            lay, campo, nivel = capa(seg, spec, world, i, tmp)
            fr.append((im.convert("RGBA"), lay, campo, nivel))
        clips.append(fr)
        medidas[spec["id"]]["campo_inicio_fin"] = [_fmt(fr[0][2]), _fmt(fr[-1][2])]
    k = 0; hoja = []
    for c, fr in enumerate(clips):
        nxt = clips[c + 1] if c + 1 < len(clips) else None
        body = fr[FUNDIDO if c > 0 else 0: len(fr) - (FUNDIDO if nxt else 0)]
        for im, lay, campo, nivel in body:
            o = im.copy(); o.alpha_composite(lay); _hud(o, campo, nivel); o.convert("RGB").save(seq / f"f{k:05d}.png"); k += 1
        if nxt:                                         # fundido en el punto de foco: cambio de representación (nivel de detalle)
            for j in range(FUNDIDO):
                u = (j + 0.5) / FUNDIDO; u = u * u * (3 - 2 * u)
                A, B = fr[len(fr) - FUNDIDO + j], nxt[j]
                o = Image.blend(A[0], B[0], u); o.alpha_composite(A[1] if u < 0.5 else B[1])
                campo = math.exp((1 - u) * math.log(A[2]) + u * math.log(B[2]))
                _hud(o, campo, A[3] if u < 0.5 else B[3]); o.convert("RGB").save(seq / f"f{k:05d}.png"); k += 1
                if j == FUNDIDO // 2:
                    hoja.append(o.convert("RGB").resize((360, 640)))
        hoja.insert(len(hoja), Image.open(seq / f"f{k - 1:05d}.png").resize((360, 640)))
    mp4 = out / "BySP_transicion_multiescala_9x16.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", str(seq / "f%05d.png"), "-c:v", "libx264",
                    "-preset", "medium", "-crf", "16", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(mp4)], check=True)
    h = Image.new("RGB", (360 * len(hoja), 640))
    for j, im in enumerate(hoja):
        h.paste(im, (360 * j, 0))
    h.save(out / "hoja_transicion.png")
    medidas["_entorno"] = {"cpu": "4 núcleos, sin GPU (Mesa llvmpipe)", "fotogramas": k, "duracion_s": round(k / FPS, 2),
                           "salida": [W, H], "nota": "TR-1 y TR-2 se renderizan a 720×1280 y se escalan (Lanczos) a 1080×1920"}
    (out / "medidas.json").write_text(json.dumps(medidas, ensure_ascii=False, indent=1))
    for f in seq.glob("*.png"):
        f.unlink()
    seq.rmdir()
    print(out, k)


if __name__ == "__main__":
    main()
