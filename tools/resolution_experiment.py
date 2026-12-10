"""Experimento de resolución interna del motor V8 (mismo encuadre, mismo instante).

    PYTHONPATH=. python3 tools/resolution_experiment.py [t ...] [--out docs/v8/resolucion]

Para cada resolución interna se renderiza el MUNDO (sin textos) y se lleva a 1080×1920 por el camino que le
corresponde: ×3 / ×2 / ×1 vecino-más-cercano (enteros) y, para 720×1280, escalado no entero (×1,5) — que obliga
a filtrar o a duplicar píxeles de forma irregular. Mide tiempo, memoria pico, nitidez, colores, rejilla de píxel.
"""
import json, sys, time, tracemalloc
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from studio.cine.episode import CineEpisode
from studio.cine.metrics import spatial, pixel_grid

RES = [(360, 640), (540, 960), (720, 1280), (1080, 1920)]


def main():
    args = sys.argv[1:]
    out = Path(args[args.index("--out") + 1]) if "--out" in args else ROOT / "docs/v8/resolucion"
    times = [float(a) for a in args if a.replace(".", "").isdigit()] or [27.0, 35.0]
    out.mkdir(parents=True, exist_ok=True)
    doc = json.loads((ROOT / "projects/v8/embriologia_ep01_cgp.cine.json").read_text(encoding="utf-8"))
    tl_p = ROOT / "samples/ep01_v8/timeline.json"
    tl = json.loads(tl_p.read_text(encoding="utf-8")) if tl_p.exists() else json.loads((ROOT / "samples/ep01_v7/timeline.json").read_text())
    rows = []
    for t in times:
        tiles = []
        for w, h in RES:
            d = json.loads(json.dumps(doc)); d["output"]["internal"] = [w, h]
            ep = CineEpisode.__new__(CineEpisode)
            try:
                CineEpisode.__init__(ep, d, tl)
            except ValueError:  # 720×1280 no escala por entero a 1080×1920: se permite sólo para el experimento
                d["output"]["internal"] = [540, 960]; CineEpisode.__init__(ep, d, tl); ep.aw, ep.ah = w, h; ep.__dict__.pop("_vig", None)
            k = ep.scene_at(t)
            ep.draw_scene(k, t)  # calentamiento (simulaciones en caché)
            tracemalloc.start(); t0 = time.perf_counter()
            img, _ = ep.draw_scene(k, t)
            dt = time.perf_counter() - t0; peak = tracemalloc.get_traced_memory()[1]; tracemalloc.stop()
            im = Image.fromarray(img)
            if 1080 % w == 0:
                final = im.resize((1080, 1920), Image.NEAREST); path = f"×{1080 // w} vecino"
            else:
                final = im.resize((1080, 1920), Image.NEAREST); path = "×1,5 vecino (irregular)"
                im.resize((1080, 1920), Image.BICUBIC).save(out / f"t{t:04.1f}_{w}x{h}_bicubico.png")
            a = np.asarray(final.convert("RGB"))
            m = spatial(a); g = pixel_grid(a, tol=0)
            final.save(out / f"t{t:04.1f}_{w}x{h}.png")
            rows.append({"t": t, "internal": f"{w}×{h}", "to_1080": path, "ms_world": round(dt * 1000),
                         "peak_mb": round(peak / 2**20, 1), "si": round(m["si"], 1), "edge_density": round(m["edge_density"], 4),
                         "unique_colors": m["unique_colors"], "grid2": round(g[2], 3), "grid3": round(g[3], 3)})
            tiles.append(final.crop((380, 640, 700, 1060)))  # recorte 1:1 a resolución final
            print(rows[-1], flush=True)
        sheet = Image.new("RGB", (len(tiles) * 326, 430), (8, 10, 24))
        for i, tt in enumerate(tiles):
            sheet.paste(tt, (i * 326 + 3, 5))
        sheet.save(out / f"comparativa_t{t:04.1f}.png")
    (out / "resultados.json").write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
