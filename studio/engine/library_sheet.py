"""Hoja de la biblioteca: renderiza cada entidad y estructura con varios niveles de
detalle (LOD) y estados. Sirve como catálogo visual, exportación de sprites y
referencia de regresión visual."""
from __future__ import annotations
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from .components import REGISTRY, ENTITY_TYPES, draw_entity
from .palette import get
from .pixel import View


def _tile(fn, zoom, size=(120, 120)):
    img = Image.new("RGB", size, get("navy")[1])
    v = View(img, 0, 0, zoom); v.h = size[1] / 0.445 * 0.5  # centra (FRAME_CY)
    fn(v)
    return img


def entity_tiles():
    states = {
        "pgc": [("reposo", {}), ("migrando", {"moving": 1.0}), ("KIT+SCF", {"kit": 1, "bound": 0.6}),
                ("mitosis", {"divide": 0.6}), ("apoptosis", {"apoptosis": 0.6})],
        "oogonium": [("", {})], "spermatogonium": [("", {})], "rbc_primitive": [("", {})], "rbc": [("", {})],
        "leukocyte": [("", {})], "neuron": [("", {})], "mitochondrion": [("", {})], "signal": [("", {})],
        "dna": [("", {})], "epiblast_cell": [("", {})],
    }
    out = []
    for typ, sts in states.items():
        for name, st in sts:
            zoom = 9 if typ not in ("neuron", "dna") else 5
            out.append((f"{typ} {name}".strip(), _tile(lambda v, typ=typ, st=st: draw_entity(v, typ, 0, 0, 4, 0.0, 1.0, st), zoom)))
    return out


def structure_tiles():
    demo = {
        "embryo_sagittal": [{"fold": 0.0, "allantois": 1.0}, {"fold": 0.5, "allantois": 1}, {"fold": 1.0, "allantois": 1}],
        "body_section": [{}], "neural_tube": [{}], "aorta": [{"r": 10}], "mesonephros": [{"side": 1}],
        "gonadal_ridge": [{"side": 1, "growth": 1, "cords": 1}], "dorsal_mesentery": [{}], "gut_section": [{"r": 14}],
        "gonad_fate": [{"split": 0}, {"split": 1, "detail": 1}], "organism": [{"m_sacrococcygeal": 1}], "chorion": [{"r": 150}],
    }
    zooms = {"embryo_sagittal": 0.62, "body_section": 0.42, "gonad_fate": 0.45, "organism": 0.3, "chorion": 0.3,
             "neural_tube": 1.6, "aorta": 3, "mesonephros": 2, "gonadal_ridge": 2.6, "dorsal_mesentery": 1.6, "gut_section": 3}
    out = []
    for name, variants in demo.items():
        for i, p in enumerate(variants):
            pp = dict(p, x=0, y=0)
            out.append((f"{name} {i}" if len(variants) > 1 else name,
                        _tile(lambda v, name=name, pp=pp: REGISTRY[name].draw(v, pp, 1.0), zooms[name])))
    return out


def sheet(out_png, scale=3, cols=6):
    tiles = entity_tiles() + structure_tiles()
    tw, th = 120, 120
    rows = (len(tiles) + cols - 1) // cols
    S = Image.new("RGB", (cols * (tw + 4) + 4, rows * (th + 16) + 4), get("navy")[0])
    d = ImageDraw.Draw(S)
    for i, (name, im) in enumerate(tiles):
        x = 4 + (i % cols) * (tw + 4); y = 4 + (i // cols) * (th + 16)
        S.paste(im, (x, y)); d.text((x + 2, y + th + 2), name[:22], fill=(220, 225, 255))
    S = S.resize((S.width * scale, S.height * scale), Image.NEAREST)
    S.save(out_png)
    sprites = Path(out_png).with_suffix("")
    sprites.mkdir(exist_ok=True)
    for name, im in tiles:  # sprites individuales (exportables)
        im.resize((tw * scale, th * scale), Image.NEAREST).save(sprites / (name.replace(" ", "_").replace("+", "") + ".png"))
    return out_png
