"""Entrega de la iteración 3: escena orgánica A3 (MP4 con rótulos y limpio, comparación A2→A3 misma cámara y mismo
instante, hoja de fotogramas), prueba de bicapa B1 (MP4) y medidas reales (s/fotograma, calidad temporal 0,5 vs 1,0).

    python3 scripts/iteracion3_entrega.py   → output/v11/iteracion3/<fecha>/
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scripts.motor3d_entrega import _dir_of  # noqa: E402
from scripts.organica_entrega import _rotulo  # noqa: E402
from studio.render.layers import encode, render_labels  # noqa: E402

FPS = 24


def _med(d):
    rep = json.loads((d / "shot.json").read_text()); ts = [float(v) for k, v in rep["times_s"].items() if int(k) >= 2]
    return {"carpeta": d.name, "fotogramas": len(rep["times_s"]), "s_mediana": round(float(np.median(ts)), 2),
            "s_media": round(float(np.mean(ts)), 2), "compilacion_s": rep.get("compile_s")}


def main():
    out = ROOT / "output/v11/iteracion3" / time.strftime("%Y%m%d-%H%M"); out.mkdir(parents=True, exist_ok=True)
    med = {}
    a3 = json.loads((ROOT / "projects/bysp/tejido3d/A3_organica.shot.json").read_text()); d3 = _dir_of(a3)
    a2 = json.loads((ROOT / "projects/bysp/tejido3d/A2_organica.shot.json").read_text()); d2 = _dir_of(a2)
    encode(d3, out / "BySP_escena_organica_v3_9x16.mp4", FPS, labels_dir=render_labels(a3, d3))
    encode(d3, out / "BySP_escena_organica_v3_9x16_limpio.mp4", FPS)
    filas = []
    for f in (0, 96, 150):
        a = _rotulo(Image.open(d2 / "master" / f"f{f:05d}.png").convert("RGB"), "ANTES · A2", f"fotograma {f}, nativo Full HD")
        b = _rotulo(Image.open(d3 / "master" / f"f{f:05d}.png").convert("RGB"), "DESPUÉS · A3", f"fotograma {f}, render interno 0,5")
        c = Image.new("RGB", (a.size[0] * 2, a.size[1])); c.paste(a, (0, 0)); c.paste(b, (a.size[0], 0))
        filas.append(c.resize((c.size[0] // 3, c.size[1] // 3), Image.LANCZOS))
    h = Image.new("RGB", (filas[0].size[0] * 3, filas[0].size[1]))
    for j, c in enumerate(filas):
        h.paste(c, (j * c.size[0], 0))
    h.save(out / "A2_vs_A3_misma_camara.png")
    for f in (96, 150):
        Image.open(d3 / "master" / f"f{f:05d}.png").save(out / f"A3_f{f:03d}_limpio.png")
    med["T3D-A3"] = dict(_med(d3), internal_scale=a3.get("internal_scale"))
    med["T3D-A2"] = _med(d2)
    b1 = json.loads((ROOT / "projects/bysp/molecular/B1_bicapa.shot.json").read_text()); db = _dir_of(b1)
    if (db / "master" / "f00000.png").exists():
        encode(db, out / "BySP_bicapa_lipidica_9x16.mp4", FPS, labels_dir=render_labels(b1, db))
        med["MEM-B1"] = dict(_med(db), internal_scale=b1.get("internal_scale"))
    (out / "medidas.json").write_text(json.dumps(med, ensure_ascii=False, indent=1))
    print(out)


if __name__ == "__main__":
    main()
