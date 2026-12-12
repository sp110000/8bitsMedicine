"""EP00 · previsualizaciones fijas por plano (look atlas_cine, ss2) + hoja de contactos. Sin voz.

    python3 scripts/ep00_previs.py plans/ep00/ep00_prologo.json output/ep00/previs [--u 0.6]
"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "scripts"))
from PIL import Image
from studio.cine3d.director import Director
from fase_a6_animatic import sheet

ap = argparse.ArgumentParser(); ap.add_argument("plan"); ap.add_argument("out"); ap.add_argument("--u", type=float, default=0.6)
ap.add_argument("--ss", type=int, default=2); ap.add_argument("--solo", default="")
a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
D = Director(json.loads(Path(a.plan).read_text(encoding="utf-8")), ss=a.ss); tl, T = D.timeline(); fr, ts = [], []
for t0, t1, s in tl:
    if a.solo and s["id"] not in a.solo.split(","): continue
    t = t0 + (t1 - t0) * (a.u if not s.get("title") else 0.5); img, _ = D.frame(t)
    Image.fromarray(img).save(out / f"{s['id']}.png"); fr.append(img); ts.append(t); print(s["id"], f"{t:.1f}s", flush=True)
if not a.solo: sheet(fr, ts, out / "hoja_planos.png", cols=8, w=200, title="EP00 · previsualización por plano · atlas_cine")
