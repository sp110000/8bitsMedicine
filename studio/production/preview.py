"""Previsualización para dirección: fotogramas clave de cada plano (calidad «preview») con rótulos, en una hoja
de contacto por pieza. Sin voz ni montaje; sirve para aprobar cámara y composición antes de producir."""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from . import compiler
from .runner import OUT, SHOTS


def preview(src, per_shot=3, quality="preview", log=print):
    from ..render.shot import render_shot
    plan = compiler.compile_episode(src, quality)
    if plan["errors"] or any(k.startswith(("world:", "backend:")) for k in plan["missing"]):
        return {"plan": plan, "sheet": None}
    tiles = []
    for s in plan["shots"]:
        n = s["frames"]; idx = sorted({min(n - 1, int(round(k * (n - 1) / max(per_shot - 1, 1)))) for k in range(per_shot)})
        rep = render_shot(s["spec"], SHOTS, frames=idx, labels=True, log=lambda *a: None)
        d = Path(rep["dir"])
        for i in idx:
            im = Image.open(d / "master" / f"f{i:05d}.png").convert("RGBA")
            lab = d / "labels" / f"f{i:05d}.png"
            if lab.exists():
                im.alpha_composite(Image.open(lab).convert("RGBA"))
            dr = ImageDraw.Draw(im); dr.text((6, 6), f"{s['scene']} {s['id']} t={i / s['fps']:.1f}s", fill=(255, 220, 120, 255))
            tiles.append(im.convert("RGB"))
    W, H = tiles[0].size; cols = per_shot; rows = (len(tiles) + cols - 1) // cols
    sheet = Image.new("RGB", (W * cols, H * rows), (6, 8, 12))
    for k, im in enumerate(tiles):
        sheet.paste(im, ((k % cols) * W, (k // cols) * H))
    out = OUT / "previews" / f"{plan['episode']['id']}_{plan['compose_key'][:8]}.png"
    out.parent.mkdir(parents=True, exist_ok=True); sheet.save(out)
    log(f"hoja de previsualización: {out}")
    return {"plan": plan, "sheet": str(out)}
