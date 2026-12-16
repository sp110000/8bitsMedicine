"""Entrega de la escena orgánica v2 (T3D-A2): MP4 con rótulos (control de oclusión), hoja de fotogramas, comparación
ANTES/DESPUÉS con la misma cámara y el mismo instante que T3D-A (v1) y medidas reales de render.

    python3 scripts/organica_entrega.py [png_v2_misma_camara]   → output/v11/organica/<fecha>/

El PNG «v2 con la cámara de v1» se renderiza aparte con scripts/motor3d_bench.py (--scale 1 --png …) sobre una copia
de A_migracion.shot.json con el mundo hindgut_tissue_v2 (mismo instante: fotograma 96).
"""
import json
import shutil
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scripts.motor3d_entrega import _dir_of  # noqa: E402
from studio.cine3d.anotaciones import font  # noqa: E402
from studio.render.layers import encode, render_labels  # noqa: E402

FPS = 24


def _rotulo(im, txt, sub=None):
    d = ImageDraw.Draw(im); W = im.size[0]
    d.rectangle([0, 0, W, int(W * 0.11)], fill=(10, 8, 10))
    d.text((int(W * 0.04), int(W * 0.022)), txt, font=font(W * 0.04), fill=(240, 240, 244))
    if sub:
        d.text((int(W * 0.04), int(W * 0.068)), sub, font=font(W * 0.026), fill=(200, 200, 208))
    return im


def main():
    out = ROOT / "output/v11/organica" / time.strftime("%Y%m%d-%H%M"); out.mkdir(parents=True, exist_ok=True)
    spec = json.loads((ROOT / "projects/bysp/tejido3d/A2_organica.shot.json").read_text()); d = _dir_of(spec)
    ld = render_labels(spec, d)
    encode(d, out / "BySP_escena_organica_v2_9x16.mp4", FPS, labels_dir=ld)
    encode(d, out / "BySP_escena_organica_v2_9x16_limpio.mp4", FPS)
    n = int(round(spec["duration"] * FPS)); sel = np.linspace(0, n - 1, 6).astype(int)
    h = Image.new("RGB", (360 * 3, 640 * 2))
    for j, i in enumerate(sel):
        h.paste(Image.open(d / "master" / f"f{i:05d}.png").convert("RGB").resize((360, 640)), (360 * (j % 3), 640 * (j // 3)))
    h.save(out / "hoja_fotogramas.png")
    for i in (96, 150, 191):
        shutil.copy(d / "master" / f"f{i:05d}.png", out / f"A2_f{i:03d}_limpio.png")
    rep = json.loads((d / "shot.json").read_text()); ts = [float(v) for k, v in rep["times_s"].items() if int(k) >= 2]
    med = {"T3D-A2": {"carpeta": d.name, "tamano": spec["size"], "fotogramas": n, "s_por_fotograma_mediana": round(float(np.median(ts)), 2),
                      "s_por_fotograma_media": round(float(np.mean(ts)), 2), "compilacion_s": rep.get("compile_s"),
                      "nota": "mediana sin los 2 primeros fotogramas (JIT); contención: ver output/v11/state"}}
    qa = list((d / "labels").glob("**/qa_oclusion.jsonl")) + list(d.glob("labels_*/qa_oclusion.jsonl"))
    med["rotulos_ocultos_omitidos"] = sum(len(f.read_text().splitlines()) for f in qa)
    # antes / después: misma cámara y mismo instante (fotograma 96 de T3D-A)
    v1 = json.loads((ROOT / "projects/bysp/tejido3d/A_migracion.shot.json").read_text())
    d1 = _dir_of(v1); r1 = json.loads((d1 / "shot.json").read_text())
    t1 = [float(v) for k, v in r1["times_s"].items() if int(k) >= 2]
    med["T3D-A (v1)"] = {"carpeta": d1.name, "s_por_fotograma_mediana": round(float(np.median(t1)), 2)}
    if len(sys.argv) > 1 and Path(sys.argv[1]).exists():
        a = _rotulo(Image.open(d1 / "master" / "f00096.png").convert("RGB"), "ANTES · v1", "esfera lisa, fibras-cable, espacio vacío")
        b = _rotulo(Image.open(sys.argv[1]).convert("RGB").resize(a.size), "DESPUÉS · v2", "misma cámara, mismo instante")
        c = Image.new("RGB", (a.size[0] * 2, a.size[1])); c.paste(a, (0, 0)); c.paste(b, (a.size[0], 0))
        c.save(out / "antes_despues_misma_camara.png")
        c.resize((c.size[0] // 2, c.size[1] // 2), Image.LANCZOS).save(out / "antes_despues_misma_camara_mitad.png")
    (out / "medidas.json").write_text(json.dumps(med, ensure_ascii=False, indent=1))
    print(out)


if __name__ == "__main__":
    main()
