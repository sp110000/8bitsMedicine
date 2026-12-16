"""Capítulo 01 · render de los planos 3D V11 (máster sin rótulos) de una lista de specs. Reanudable por fotograma.

    python3 scripts/cap01_render3d.py <spec.shot.json> [...]      → output/v11/shots/<hash>/master/
Registra tiempos y RSS en output/v11/state/cap01_render3d.jsonl (medidas reales; señala si hubo otra carga en CPU).
"""
import json, os, resource, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.render.shot import render_shot, shot_hash

OUT = ROOT / "output/v11/shots"; LOG = ROOT / "output/v11/state/cap01_render3d.jsonl"


def main(paths):
    LOG.parent.mkdir(parents=True, exist_ok=True)
    for p in paths:
        spec = json.loads(Path(p).read_text(encoding="utf-8")); t0 = time.time(); la0 = os.getloadavg()[0]
        h = shot_hash(spec)        # antes del render: la carpeta de fotogramas usa el código vigente al empezar
        r = render_shot(spec, OUT, labels=False, log=lambda *a: print(*a, flush=True))
        rec = {"spec": str(p), "id": spec["id"], "hash": r.get("hash", h), "size": spec.get("size"), "ss": spec.get("ss", 1),
               "frames": r.get("frames"), "wall_s": round(time.time() - t0, 1), "mean_s_per_frame": r.get("mean_s_per_frame"),
               "peak_rss_mb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1),
               "loadavg_inicio": round(la0, 2), "loadavg_fin": round(os.getloadavg()[0], 2), "fin": time.strftime("%Y-%m-%dT%H:%M:%S")}
        with LOG.open("a") as f: f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(json.dumps(rec, ensure_ascii=False), flush=True)


if __name__ == "__main__":
    main(sys.argv[1:])
