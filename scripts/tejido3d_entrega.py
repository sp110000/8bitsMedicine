"""Entrega de la validación 3D (directiva 9): MP4 1080×1920 con y sin rótulos, hoja de fotogramas, tres vistas del
mismo instante, comparativa antes/después con los planos 2.5D anteriores y medidas reales.

    python3 scripts/tejido3d_entrega.py        → output/v11/tejido3d/<fecha>/
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.cine3d.anotaciones import font  # noqa: E402
from studio.render.layers import encode, render_labels  # noqa: E402

SPECS = ROOT / "projects/bysp/tejido3d"; SHOTS = ROOT / "output/v11/shots"
LOG = ROOT / "output/v11/state/cap01_render3d.jsonl"
ANTES = {"EP06-C (2.5D, corte fijo)": ("1b4b19e249293c5f8d68", 96), "EP06-E8b (2.5D, corte fijo)": ("81c5a0abf9cc1e8f3d31", 40)}


def _dir_of(spec_id):
    """Carpeta del plano según el registro de render (el hash puede venir de una versión anterior del código)."""
    rec = [json.loads(x) for x in LOG.read_text().splitlines() if x.strip()]
    rec = [r for r in rec if r["id"] == spec_id]
    d = SHOTS / rec[-1]["hash"]
    if not any((d / "master").glob("f*.png")):   # registro con hash recalculado tras cambiar el código: buscar por id
        cands = [x for x in SHOTS.iterdir() if (x / "shot.json").exists() and any((x / "master").glob("f*.png"))
                 and json.loads((x / "shot.json").read_text()).get("id") == spec_id]
        d = max(cands, key=lambda x: (len(list((x / "master").glob("f*.png"))), x.stat().st_mtime))
    return d, rec[-1]


def _rot(im, text, W):
    d = ImageDraw.Draw(im); f = font(W * 0.03)
    d.rectangle([0, 0, im.width, int(W * 0.06)], fill=(10, 10, 14)); d.text((W * 0.03, W * 0.012), text, font=f, fill=(236, 238, 242))
    return im


def main():
    out = ROOT / "output/v11/tejido3d" / time.strftime("%Y%m%d-%H%M"); out.mkdir(parents=True, exist_ok=True)
    spec = json.loads((SPECS / "A_migracion.shot.json").read_text())
    d, rec = _dir_of("T3D-A")
    lab = render_labels(spec, d, "es")
    encode(d, out / "T3D-A_prueba_3D_9x16_limpio.mp4", 24)
    encode(d, out / "T3D-A_prueba_3D_9x16.mp4", 24, labels_dir=lab)
    # hoja de fotogramas (movimiento de cámara + CGP)
    idx = [0, 48, 96, 144, 191]
    ims = [Image.open(d / "master" / f"f{i:05d}.png").resize((432, 768)) for i in idx]
    sheet = Image.new("RGB", (432 * len(ims), 768 + 60), (10, 10, 14))
    for k, (i, im) in enumerate(zip(idx, ims)):
        sheet.paste(im, (432 * k, 60)); ImageDraw.Draw(sheet).text((432 * k + 14, 14), f"t = {i / 24:.1f} s", font=font(30), fill=(236, 238, 242))
    sheet.save(out / "T3D-A_hoja_fotogramas.png")
    # tres vistas del mismo instante (t = 4 s)
    vistas, recs = [], {}
    for v in ("lateral", "inferior", "posterior"):
        dv, rv = _dir_of(f"T3D-V-{v}"); recs[v] = rv
        vistas.append(_rot(Image.open(dv / "master" / "f00000.png").resize((540, 960)), f"vista {v} · t = 4 s", 540))
    comp = Image.new("RGB", (540 * 3, 960)); [comp.paste(im, (540 * k, 0)) for k, im in enumerate(vistas)]
    comp.save(out / "T3D-V_tres_vistas_mismo_instante.png")
    # antes / después
    cols = []
    for name, (h, i) in ANTES.items():
        p = SHOTS / h / "master" / f"f{i:05d}.png"
        if p.exists():
            cols.append(_rot(Image.open(p).resize((540, 960)), f"ANTES · {name}", 540))
    for i in (48, 144):
        cols.append(_rot(Image.open(d / "master" / f"f{i:05d}.png").resize((540, 960)), f"AHORA · tejido 3D, t = {i / 24:.0f} s", 540))
    ab = Image.new("RGB", (540 * len(cols), 960)); [ab.paste(im, (540 * k, 0)) for k, im in enumerate(cols)]
    ab.save(out / "comparativa_antes_despues.png")
    med = {"T3D-A": rec, "vistas": recs,
           "nota": "Medido en el contenedor (4 CPU, sin GPU, llvmpipe) con la voz A generándose a la vez (≈ 1,5 núcleos): "
                   "los tiempos están inflados por esa contención."}
    (out / "medidas.json").write_text(json.dumps(med, ensure_ascii=False, indent=1))
    print(out)


if __name__ == "__main__":
    main()
