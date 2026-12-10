"""Auditoría a resolución INTERNA (antes de escalar y comprimir): mide la riqueza real de lo que dibuja cada motor.

    PYTHONPATH=. python3 tools/audit_internal.py --out docs/v8/auditoria

Para el mismo episodio (EP01) y los puntos medios de sus escenas, compara el motor V7 (BioScene 2.0, 360×640)
con el V8 (cine, 540×960): colores distintos, área plana (vecindario 3×3 idéntico), densidad de bordes,
nº de regiones de color (detalle), fracción de píxeles que cambian entre fotogramas consecutivos (animación),
y tiempo por fotograma.
"""
import json, sys, time
from pathlib import Path
import numpy as np
import cv2
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.engine.render import make_episode


def stats(a, b=None):
    a = np.asarray(a.convert("RGB")) if hasattr(a, "convert") else a
    H, W = a.shape[:2]
    y0, y1 = int(H * 0.085), int(H * 0.78)  # zona del mundo (sin HUD ni subtítulos)
    w = a[y0:y1]
    q = (w[..., 0].astype(np.int32) << 16) | (w[..., 1].astype(np.int32) << 8) | w[..., 2]
    flat = np.ones_like(q, bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            flat &= np.roll(np.roll(q, dy, 0), dx, 1) == q
    g = cv2.cvtColor(w, cv2.COLOR_RGB2GRAY)
    edges = (np.abs(np.diff(g.astype(np.int16), axis=1)) > 0).mean()
    # regiones de color conectadas (detalle): etiquetado por color
    _, lab = np.unique(q, return_inverse=True)
    lab = lab.reshape(q.shape).astype(np.int32)
    regions = 0
    for v in np.unique(lab)[:400]:
        n, _ = cv2.connectedComponents((lab == v).astype(np.uint8), connectivity=4)
        regions += n - 1
    out = {"px": f"{W}×{H}", "colors": int(len(np.unique(q))), "flat_area": round(float(flat.mean()), 3),
           "edge_px": round(float(edges), 3), "regions_per_kpx": round(regions / (q.size / 1000), 2)}
    if b is not None:
        bb = np.asarray(b.convert("RGB"))[y0:y1]
        out["changed_px_next_frame"] = round(float((np.abs(bb.astype(np.int16) - w).max(2) > 0).mean()), 3)
    return out


def run(doc, tl, label):
    ep = make_episode(doc, tl)
    sc = tl["scenes"]; rows = []
    for i, s in enumerate(sc):
        t = (s["start"] + (sc[i + 1]["start"] if i + 1 < len(sc) else tl["duration"])) / 2
        ep.frame(t)  # calentamiento
        t0 = time.perf_counter(); _, low = ep.frame(t); dt = time.perf_counter() - t0
        _, low2 = ep.frame(t + 1 / 30)
        r = stats(low, low2); r.update({"engine": label, "scene": i + 1, "t": round(t, 2), "ms_frame": round(dt * 1000)})
        rows.append(r); print(r, flush=True)
        low.save(OUT / f"{label}_escena{i + 1}_interna.png")
    return rows


if __name__ == "__main__":
    a = sys.argv[1:]
    OUT = Path(a[a.index("--out") + 1]) if "--out" in a else ROOT / "docs/v8/auditoria"
    OUT.mkdir(parents=True, exist_ok=True)
    v7doc = json.loads((ROOT / "samples/ep01_v7/episodio.bioscene.json").read_text(encoding="utf-8"))
    v7tl = json.loads((ROOT / "samples/ep01_v7/timeline.json").read_text(encoding="utf-8"))
    v8doc = json.loads((ROOT / "projects/v8/embriologia_ep01_cgp.cine.json").read_text(encoding="utf-8"))
    p8 = ROOT / "samples/ep01_v8/timeline.json"
    v8tl = json.loads(p8.read_text(encoding="utf-8")) if p8.exists() else v7tl
    rows = run(v7doc, v7tl, "V7") + run(v8doc, v8tl, "V8")
    agg = {}
    for lab in ("V7", "V8"):
        R = [r for r in rows if r["engine"] == lab]
        agg[lab] = {k: round(float(np.mean([r[k] for r in R])), 3) for k in
                    ("colors", "flat_area", "edge_px", "regions_per_kpx", "changed_px_next_frame", "ms_frame")}
        agg[lab]["px"] = R[0]["px"]
    (OUT / "auditoria_interna.json").write_text(json.dumps({"por_escena": rows, "media": agg}, ensure_ascii=False, indent=1),
                                                encoding="utf-8")
    print(json.dumps(agg, ensure_ascii=False, indent=1))
