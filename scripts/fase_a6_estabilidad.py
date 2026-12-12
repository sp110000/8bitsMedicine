"""Fase A.6 · evaluación de estabilidad temporal del pixel art sobre los fotogramas REALES del render final.

    python3 scripts/fase_a6_estabilidad.py RENDER_DIR OUT_PREFIX [--px 4]

Lee los PNG máster (1080×1920) y los muestrea en la rejilla interna (un píxel por bloque de `px`), de modo que cada
celda es un «píxel del arte». Métricas por transición de fotograma:
  cambio      fracción de celdas cuyo color cambia (movimiento total: cámara, latido, migración)
  reversion   fracción de celdas con patrón A→B→A en tres fotogramas consecutivos (parpadeo de un fotograma)
  aislado     reversiones de celdas cuyos 8 vecinos NO cambian (centelleo puntual, el más visible)
  salto_q     transiciones en las que >25 % de las celdas del sujeto cambian a la vez sin corte de plano (salto de
              cuantización / pop)
Salidas: OUT_PREFIX.json (resumen + series), OUT_PREFIX_serie.png (series temporales) y OUT_PREFIX_mapa.png
(mapa acumulado de reversiones: dónde parpadea). No sustituye la revisión visual del vídeo.
"""
import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw


def load(dirs, px):
    files = sorted(p for d in dirs for p in Path(d).glob("*.png"))
    fr = []
    for f in files:
        a = np.asarray(Image.open(f).convert("RGB"))[px // 2::px, px // 2::px]
        fr.append((a[..., 0].astype(np.int32) << 16) | (a[..., 1].astype(np.int32) << 8) | a[..., 2])
    return np.stack(fr)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("render"); ap.add_argument("out"); ap.add_argument("--px", type=int, default=4)
    ap.add_argument("--fps", type=float, default=24)
    a = ap.parse_args()
    dirs = sorted(d for d in Path(a.render).glob("frames_*/*") if d.is_dir())
    F = load(dirs, a.px); n, h, w = F.shape
    bg = np.bincount(F[0].ravel() % 997).argmax()  # (sólo para el umbral del sujeto, aproximado)
    ch = (F[1:] != F[:-1])
    rev = (F[2:] == F[:-2]) & (F[1:-1] != F[:-2])
    # aislado: la celda revierte y ninguno de sus 8 vecinos cambia en la transición de entrada
    nb = np.zeros_like(ch[:-1])
    c0 = ch[:-1]
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                nb |= np.roll(np.roll(c0, dy, 1), dx, 2)
    iso = rev & ~nb
    cambio = ch.mean((1, 2)); reversion = rev.mean((1, 2)); aislado = iso.sum((1, 2))
    saltos = [int(i) for i in np.where(cambio > 0.25)[0]]
    res = {"fotogramas": int(n), "rejilla": [int(w), int(h)], "px": a.px,
           "cambio_medio": round(float(cambio.mean()), 4), "cambio_max": round(float(cambio.max()), 4),
           "reversion_media": round(float(reversion.mean()), 5), "reversion_max": round(float(reversion.max()), 5),
           "reversion_p95": round(float(np.percentile(reversion, 95)), 5),
           "aislados_medio_por_fotograma": round(float(aislado.mean()), 2), "aislados_max": int(aislado.max()),
           "saltos_cuantizacion": saltos,
           "por_segundo": [{"s": k, "cambio": round(float(cambio[int(k * a.fps):int((k + 1) * a.fps)].mean()), 4),
                            "reversion": round(float(reversion[int(k * a.fps):int((k + 1) * a.fps)].mean()), 5),
                            "aislados": round(float(aislado[int(k * a.fps):int((k + 1) * a.fps)].mean()), 2)}
                           for k in range(int(n / a.fps) + 1) if int(k * a.fps) < n - 2]}
    Path(a.out + ".json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    # serie temporal
    W, H = 900, 300; im = Image.new("RGB", (W, H), (6, 9, 20)); d = ImageDraw.Draw(im)
    for vals, col, sc, name in ((cambio, (120, 160, 255), 1.0, "cambio"), (reversion, (255, 140, 90), 10.0, "reversión ×10")):
        pts = [(40 + i * (W - 60) / max(1, len(vals) - 1), H - 30 - min(1.0, v * sc) * (H - 60)) for i, v in enumerate(vals)]
        d.line(pts, fill=col, width=2)
    d.text((40, 8), "azul: fraccion de pixeles que cambian - naranja: reversion A-B-A x10 (parpadeo)", fill=(220, 220, 220))
    for k in range(int(n / a.fps) + 1):
        x = 40 + k * a.fps * (W - 60) / max(1, n - 2); d.line([(x, H - 30), (x, H - 24)], fill=(150, 150, 150)); d.text((x - 3, H - 20), str(k), fill=(150, 150, 150))
    im.save(a.out + "_serie.png")
    # mapa de reversiones (dónde parpadea), sobre el fotograma central atenuado
    acc = rev.sum(0).astype(np.float32); acc = np.clip(acc / max(1.0, np.percentile(acc[acc > 0], 99) if (acc > 0).any() else 1), 0, 1)
    mid = np.asarray(Image.open(sorted(p for dd in dirs for p in dd.glob("*.png"))[n // 2]).convert("RGB"))[a.px // 2::a.px, a.px // 2::a.px]
    m = (mid * 0.35).astype(np.uint8); m[..., 0] = np.maximum(m[..., 0], (acc * 255).astype(np.uint8)); m[..., 1] = np.maximum(m[..., 1], (acc * 180).astype(np.uint8))
    Image.fromarray(m).resize((w * 2, h * 2), Image.NEAREST).save(a.out + "_mapa.png")
    print(json.dumps({k: v for k, v in res.items() if k != "por_segundo"}))


if __name__ == "__main__":
    main()
