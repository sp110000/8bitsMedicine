"""Banco de estabilidad temporal con movimientos de cámara EQUIVALENTES para todas las variantes.

    PYTHONPATH=. python3 tools/stability_bench.py --out docs/v81/estabilidad [--ss 1,2,3]

El mismo mundo, el mismo tramo de tiempo y la MISMA trayectoria de cámara (no se reduce el movimiento):
  travelling  : desplazamiento lateral de 120 u. en 2 s a zoom 2,2
  dolly       : zoom 1,5 → 3,2 en 2 s (acercamiento continuo)
  seguimiento : sigue a una CGP en migración a zoom 4,2 con deriva de cámara en mano
Métricas sobre los fotogramas internos (sin compresión): parpadeo A→B→A, píxeles en movimiento,
cociente parpadeo/movimiento, densidad de bordes, colores, ms por fotograma.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.cine import episode as EPI
from studio.cine.camera import Camera

MOVES = {
    "travelling": dict(scene=2, t0=24.5, keys=[(0, -60, -40, 2.2), (2, 60, -40, 2.2)], track=None),
    "dolly": dict(scene=3, t0=30.0, keys=[(0, 0, 40, 1.5), (2, 0, 40, 3.2)], track=None),
    "seguimiento": dict(scene=3, t0=33.0, keys=[(0, 0, 40, 4.2), (2, 0, 40, 4.2)], track="pgc"),
}


def _cam(ep, k):
    v = ep._last[k][1]
    sc = getattr(v, "k", 1); V = getattr(v, "v", v)
    return V.ox / sc, V.oy / sc, V.z / sc, V.W / sc, V.H / sc


def compensated(frames, cams):
    """Inestabilidad COMPENSADA: se deforma cada fotograma con la transformación EXACTA de la cámara hacia el
    siguiente y se mide lo que no coincide (no cuenta el movimiento legítimo de cámara)."""
    res, flick = [], []
    G = [cv2.cvtColor(f, cv2.COLOR_RGB2GRAY).astype(np.float32) for f in frames]
    def warp(a, ca, cb):
        oa, pa, za, W, H = ca; ob, pb, zb, _, _ = cb; s = zb / za
        M = np.float32([[s, 0, (oa - W / 2) * s - ob + W / 2], [0, s, (pa - H / 2) * s - pb + H / 2]])
        return cv2.warpAffine(a, M, (a.shape[1], a.shape[0]), flags=cv2.INTER_NEAREST, borderValue=-1)
    for i in range(len(G) - 2):
        w0 = warp(G[i], cams[i], cams[i + 1]); w2 = warp(G[i + 2], cams[i + 2], cams[i + 1])
        ok = (w0 >= 0) & (w2 >= 0)
        ok[:, :12] = ok[:, -12:] = False; ok[:12] = ok[-12:] = False
        d01 = np.abs(G[i + 1] - w0) > 12; d12 = np.abs(G[i + 1] - w2) > 12
        res.append(float(d01[ok].mean()))
        flick.append(float((d01 & d12 & (np.abs(w0 - w2) <= 4))[ok].mean()))
    return round(float(np.mean(res)), 4), round(float(np.mean(flick)), 4)


def metrics(frames):
    G = np.stack([cv2.cvtColor(f, cv2.COLOR_RGB2GRAY) for f in frames]).astype(np.int16)
    d = np.diff(G, axis=0)
    a = np.abs(d[:-1]) > 12; b = np.abs(d[1:]) > 12; back = np.abs(G[2:] - G[:-2]) <= 4
    sh = float((a & b & back).mean()); mv = float((np.abs(d) > 12).mean())
    e = float(np.mean([(np.abs(np.diff(g, axis=1)) > 12).mean() for g in G]))
    q = frames[len(frames) // 2].astype(np.int32)
    cols = len(np.unique((q[..., 0] << 16) | (q[..., 1] << 8) | q[..., 2]))
    return {"shimmer": round(sh, 4), "moving": round(mv, 4), "shimmer_per_motion": round(sh / max(mv, 1e-6), 3),
            "edge_density": round(e, 4), "colors": cols}


def run(ss, doc, tl, out):
    doc = json.loads(json.dumps(doc)); doc.setdefault("output", {})["supersample"] = ss
    ep = EPI.CineEpisode(doc, tl)
    res = {}
    for name, mv in MOVES.items():
        k = mv["scene"]; W = ep.worlds[k]; t0 = mv["t0"]
        keys = [{"t": t0 + a, "x": x, "y": y, "zoom": z, "ease": "linear", "track_w": 1.0 if mv["track"] else 0.0}
                for a, x, y, z in mv["keys"]]
        tr = (lambda W=W: (lambda t: W.anchors(t).get("pgc", (0, 0))))() if mv["track"] else None
        ep.cams[k] = Camera(keys, track=tr, handheld=1.2 if mv["track"] else 0.0, seed=3)
        F, C = [], []; t_start = time.perf_counter()
        for i in range(36):
            img, _ = ep.draw_scene(k, t0 + i / 30)
            F.append(img); C.append(_cam(ep, k))
        ms = (time.perf_counter() - t_start) / 36 * 1000
        r = metrics(F); r["ms_frame"] = round(ms)
        r["residual_compensated"], r["flicker_compensated"] = compensated(F, C)
        res[name] = r
        from PIL import Image
        Image.fromarray(F[24]).save(out / f"{name}_ss{ss}.png")
        print(ss, name, r, flush=True)
    return res


if __name__ == "__main__":
    a = sys.argv[1:]
    out = Path(a[a.index("--out") + 1]) if "--out" in a else ROOT / "docs/v81/estabilidad"
    sss = [int(x) for x in (a[a.index("--ss") + 1] if "--ss" in a else "1,2").split(",")]
    out.mkdir(parents=True, exist_ok=True)
    doc = json.loads((ROOT / "projects/v8/embriologia_ep01_cgp.cine.json").read_text(encoding="utf-8"))
    tl = json.loads((ROOT / "samples/ep01_v8/timeline.json").read_text(encoding="utf-8"))
    R = {f"ss{ss}": run(ss, doc, tl, out) for ss in sss}
    (out / "estabilidad.json").write_text(json.dumps(R, ensure_ascii=False, indent=1), encoding="utf-8")
