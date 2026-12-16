"""Comparativa experimental V11: mismo sujeto, cámara y resolución con SDF PBR (CINEMATIC) y Blender Cycles (MASTER).

    python tools/compare_v11_engines.py [--t 5.0] [--size 540 960] [--samples 32 64 128]
Salida: output/v11/comparativa/<fecha>/ (PNG por motor, lado a lado, informe JSON con tiempos y RAM medidos).
Mide también la estabilidad temporal del ruido de Cycles (dos semillas, escena estática).
"""
import argparse, json, sys, time
from pathlib import Path
import numpy as np
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from studio.render import cycles as C
from studio.render.shot import render_shot

ap = argparse.ArgumentParser(); ap.add_argument("--t", type=float, default=5.0); ap.add_argument("--size", type=int, nargs=2, default=[540, 960])
ap.add_argument("--samples", type=int, nargs="+", default=[32, 64, 128]); ap.add_argument("--eevee", action="store_true")
o = ap.parse_args()
spec = json.loads((ROOT / "projects/bysp/kinesina/prueba_F_animacion.shot.json").read_text())
spec.update({"size": o.size, "fps": 24}); spec.pop("labels", None); spec.pop("captions", None)
out = ROOT / "output/v11/comparativa" / time.strftime("%Y%m%d-%H%M"); out.mkdir(parents=True, exist_ok=True)
rep = {"subject": "kinesina-1 sobre microtúbulo (PDB 4HNA), fotograma t=%.2f s del plano KIN-F" % o.t, "size": o.size, "runs": []}
i = int(round(o.t * 24))
for ss in (1, 2):
    s2 = dict(spec, ss=ss); t0 = time.time()
    r = render_shot(s2, out / "sdf", frames=[i], labels=False, log=lambda *a: None)
    p = Path(r["dir"]) / "master" / f"f{i:05d}.png"; dst = out / f"sdf_pbr_ss{ss}.png"; dst.write_bytes(p.read_bytes())
    rep["runs"].append({"engine": "sdf_pbr (ModernGL, Mesa llvmpipe CPU)", "ss": ss, "frame_s": r["times_s"].get(str(i)),
                        "compile_s": r.get("compile_s"), "wall_s": round(time.time() - t0, 2), "peak_rss_mb": r.get("peak_rss_mb"), "png": dst.name})
    print(rep["runs"][-1], flush=True)
sj = C.export_frame(spec, o.t, out / "cycles_scene")
for n in o.samples:
    png = out / f"cycles_{n}spp.png"
    r = C.render(sj, png, samples=n); r["png"] = png.name; rep["runs"].append(r); print(r, flush=True)
png_b = out / f"cycles_{o.samples[1] if len(o.samples) > 1 else o.samples[0]}spp_seed1.png"
r = C.render(sj, png_b, samples=o.samples[1] if len(o.samples) > 1 else o.samples[0], seed=1); r["png"] = png_b.name; rep["runs"].append(r)
try:
    a = np.asarray(Image.open(out / f"cycles_{o.samples[1] if len(o.samples) > 1 else o.samples[0]}spp.png").convert("L"), float)
    b = np.asarray(Image.open(png_b).convert("L"), float)
    rep["cycles_seed_flicker_mean_abs_8bit"] = round(float(np.abs(a - b).mean()), 3)
    rep["cycles_seed_flicker_p99_8bit"] = round(float(np.percentile(np.abs(a - b), 99)), 2)
except Exception as e:
    rep["cycles_seed_flicker_error"] = str(e)
if o.eevee:
    r = C.render(sj, out / "eevee.png", engine="EEVEE", timeout=900); r["png"] = "eevee.png"; rep["runs"].append(r); print(r, flush=True)
# lado a lado
ims = [Image.open(out / r["png"]).convert("RGB") for r in rep["runs"] if r.get("png") and (out / r["png"]).exists()]
if ims:
    W, H = ims[0].size; sh = Image.new("RGB", (W * len(ims), H))
    for k, im in enumerate(ims):
        sh.paste(im.resize((W, H)), (k * W, 0))
    sh.save(out / "lado_a_lado.png")
(out / "informe.json").write_text(json.dumps(rep, ensure_ascii=False, indent=1))
print(out)
