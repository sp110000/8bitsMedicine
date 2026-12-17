"""Resolución interna adaptativa POR PLANO: para cada plano, la escala interna más baja cuya calidad (SSIM de
luminancia, reescalado Lanczos a la salida) frente al render nativo supera un umbral en sus fotogramas clave.
El nativo (1,0 = Full HD) sigue siendo la opción de máxima calidad; esto solo propone y mide, no reescribe specs.

    python3 scripts/escala_adaptativa.py SPEC [SPEC…] [--frames 0,96,191] [--umbral 0.95] [--candidatas 0.75,0.85] [--umbral-detalle 0.90]
Política v5: el piso es el perfil de producción (0,75); un plano sube a 0,85 o 1,0 si pierde estructura fina.
Salida: una línea JSON por plano (escala propuesta, SSIM por candidata, s/fotograma medidos) y
output/v11/state/escala_adaptativa.jsonl.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from skimage.metrics import structural_similarity as ssim

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scripts.motor3d_bench import bench  # noqa: E402

Y = np.array([0.2126, 0.7152, 0.0722], np.float32)


def detalle(ref, img):
    """Conservación de estructura fina: correlación de la banda de alta frecuencia (laplaciano) entre el nativo y la
    candidata reescalada. Las fibras de colágeno, microvellosidades y crestas viven en esta banda; el SSIM global
    apenas las pondera (A3 a 0,5: SSIM 0,96 con fibras visiblemente perdidas)."""
    from scipy.ndimage import gaussian_filter
    band = lambda x: gaussian_filter(x, 1.0) - gaussian_filter(x, 3.0)  # noqa: E731  banda de 2–6 px (fibras)
    a, b = band(ref), band(img); a -= a.mean(); b -= b.mean()
    return float((a * b).sum() / max(np.sqrt((a * a).sum() * (b * b).sum()), 1e-9))


def evaluar(spec, frames, umbral, cands, reps=1, umbral_detalle=0.90):
    spec = dict(spec, grade=dict(spec.get("grade") or {}, grain=0.0))   # el grano (por píxel) no es estructura
    ref, out = {}, {"spec": spec["id"], "umbral": umbral, "frames": frames, "candidatas": {}}
    for f in frames:
        r, img = bench(spec, f, 1.0, reps, {"name": "nativo"}); ref[f] = (np.asarray(img, np.float32) @ Y, r["s_mediana"])
    out["nativo_s"] = round(float(np.mean([v[1] for v in ref.values()])), 3)
    elegida = 1.0
    for c in sorted(cands):
        ss, tt, dd = [], [], []
        for f in frames:
            r, img = bench(spec, f, c, reps, {"name": f"isc{c}"}); H, W = ref[f][0].shape
            up = np.asarray(Image.fromarray(img).resize((W, H), Image.LANCZOS), np.float32) @ Y
            ss.append(ssim(ref[f][0], up, data_range=255)); tt.append(r["s_mediana"]); dd.append(detalle(ref[f][0], up))
        out["candidatas"][str(c)] = {"ssim_min": round(min(ss), 4), "detalle_min": round(min(dd), 4), "s": round(float(np.mean(tt)), 3)}
        if min(ss) >= umbral and min(dd) >= umbral_detalle and elegida == 1.0:
            elegida = c
    out["propuesta"] = elegida
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("specs", nargs="+"); ap.add_argument("--frames", default="0,96,191")
    ap.add_argument("--umbral", type=float, default=0.95); ap.add_argument("--candidatas", default="0.75,0.85")
    ap.add_argument("--umbral-detalle", type=float, default=0.90)
    ap.add_argument("--reps", type=int, default=1); a = ap.parse_args()
    log = ROOT / "output/v11/state/escala_adaptativa.jsonl"; log.parent.mkdir(parents=True, exist_ok=True)
    for sp in a.specs:
        spec = json.loads(Path(sp).read_text()); n = int(round(spec["duration"] * spec.get("fps", 24)))
        fr = [min(n - 1, int(x)) for x in a.frames.split(",")]
        r = evaluar(spec, fr, a.umbral, [float(x) for x in a.candidatas.split(",")], a.reps, a.umbral_detalle)
        print(json.dumps(r, ensure_ascii=False), flush=True)
        with open(log, "a") as fh:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
