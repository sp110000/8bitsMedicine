"""Estabilidad temporal del motor 3D (V8.1): órbita, dolly y seguimiento celular con la MISMA trayectoria,
sin reducir el movimiento, comparando la pixelización por cobertura (ss=2) contra muestreo directo (ss=1)
y con texturas ancladas al mundo (detail) frente a sin textura.

Métricas (iguales a tools/stability_bench.py para poder comparar con el 2.5D):
  shimmer  = fracción de píxeles que hacen A→B→A en 3 fotogramas consecutivos (parpadeo puro; el movimiento
             real no vuelve atrás en 1/24 s)
  moving   = fracción de píxeles que cambian entre fotogramas (cuánto movimiento hay: NO debe bajar)
  shimmer_per_motion = shimmer / moving
Uso: python tools/stability3d.py [--out docs/v81/estabilidad3d]
"""
from __future__ import annotations
import argparse, json, math, sys, time
from pathlib import Path
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def metrics(frames):
    """Misma definición que tools/stability_bench.py (motor 2.5D): luminancia, umbral 12, retorno ≤ 4."""
    import cv2
    G = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in frames]).astype(np.int16)
    d = np.diff(G, axis=0)
    a = np.abs(d[:-1]) > 12; b = np.abs(d[1:]) > 12; back = np.abs(G[2:] - G[:-2]) <= 4
    sh = float((a & b & back).mean()); mv = float((np.abs(d) > 12).mean())
    return {"shimmer": round(sh, 4), "moving": round(mv, 4), "shimmer_per_motion": round(sh / max(mv, 1e-6), 3)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=str(ROOT / "docs/v81/estabilidad3d"))
    ap.add_argument("--n", type=int, default=36); a = ap.parse_args()
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from studio.cine3d.library import compose
    from studio.cine3d.renderer import Renderer3D, look_at_orbit
    root, A, _ = compose({"entities": [{"id": "emb", "type": "embryo_cs13"}, {"id": "ys", "type": "yolk_sac"}]})
    fps = 24.0
    moves = {  # misma trayectoria para todas las variantes; velocidades de un plano real
        "orbita": lambda k: (look_at_orbit([0, -4, 0], 120, -25 + 45 * k / (4 * fps), 10), [0, -4, 0], 40),
        "dolly": lambda k: ([0, -4, 140 - 60 * k / (3 * fps)], [0, -6, 0], 40),
        "travelling": lambda k: ([-30 + 40 * k / (3 * fps), -4, 90], [-30 + 40 * k / (3 * fps), -6, 0], 40),
    }
    res = {}
    for ss, detail, tag in ((1, 0.5, "ss1_textura"), (2, 0.5, "ss2_textura"), (2, 0.0, "ss2_sin_textura")):
        R = Renderer3D(root, 270, 480, "atlas", ss=ss); R.render(0, [0, 0, 100], [0, 0, 0])
        for name, fn in moves.items():
            fr = []; t0 = time.time()
            for k in range(a.n):
                eye, tgt, fov = fn(k); fr.append(R.render(k / fps, list(eye), tgt, fov=fov, detail=detail))
            m = metrics(fr); m["ms_frame"] = round(1000 * (time.time() - t0) / a.n)
            res.setdefault(name, {})[tag] = m
            Image.fromarray(np.concatenate([fr[0], fr[a.n // 2], fr[-1]], 1)).resize((810 * 2, 480 * 2), Image.NEAREST) \
                .save(out / f"{name}_{tag}.png")
            print(name, tag, m, flush=True)
    bench2d = ROOT / "docs/v81/estabilidad2d.json"
    if bench2d.exists():
        res["referencia_2.5D"] = json.loads(bench2d.read_text())
    (out / "estabilidad3d.json").write_text(json.dumps(res, indent=1))


if __name__ == "__main__":
    main()
