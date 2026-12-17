"""Banco GPU/CPU reproducible del motor 3D: MISMAS specs, resolución y parámetros científicos que en el contenedor CPU.
Funciona en cualquier máquina con EGL (NVIDIA en Colab/Kaggle gratuitos, o Mesa llvmpipe en CPU) y escribe un JSON
comparable con output/v11/state/motor3d_bench.jsonl.

    python3 scripts/gpu_bench.py [--out resultados_gpu] [--reps 3] [--quick]

Además (sin --quick): verifica que GLSL corre en NVIDIA y no en llvmpipe (aborta salvo --permitir-cpu), muestrea
nvidia-smi (VRAM, utilización, potencia), y hace una prueba SOSTENIDA de N fotogramas consecutivos de A2 a escala
interna 1,0 (Full HD nativo) y 0,5, con calidad temporal (tSSIM, parpadeo) de 0,5 frente a la nativa.

Planos: T3D-A2 (escena orgánica v2, fotogramas 0/96/144/191), T3D-A v1 (fotograma 96) y TR-2 (paisaje molecular).
"""
import argparse
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from scripts.motor3d_bench import bench  # noqa: E402

CASOS = [("projects/bysp/tejido3d/A2_organica.shot.json", [0, 96, 144, 191]),
         ("projects/bysp/tejido3d/A_migracion.shot.json", [96]),
         ("projects/bysp/transicion/T2_membrana_nucleo.shot.json", [40])]


def gpu_info():
    try:
        return subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total,driver_version", "--format=csv,noheader"],
                              capture_output=True, text=True, timeout=20).stdout.strip() or "sin nvidia-smi"
    except Exception:
        return "sin nvidia-smi"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default="resultados_gpu"); ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--quick", action="store_true", help="solo A2 fotograma 144")
    ap.add_argument("--permitir-cpu", action="store_true", help="no abortar si el contexto es de software")
    ap.add_argument("--sostenido", type=int, default=48, help="fotogramas consecutivos de A2 por escala (0 = no)")
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    from studio.render import gpuinfo
    info = {"gpu": gpu_info(), "python": platform.python_version(), "maquina": platform.machine()}
    try:
        gi = gpuinfo.gl_info(); info.update(gl_renderer=gi["GL_RENDERER"], gl_vendor=gi["GL_VENDOR"],
                                             gl_version=gi["GL_VERSION"], ctx_s=gi["ctx_s"])
        info["software"] = gpuinfo.es_software(gi)
    except Exception as e:
        info["gl_renderer"] = f"error: {e}"; info["software"] = True
    print(json.dumps(info, ensure_ascii=False), flush=True)
    if info["software"] and not a.permitir_cpu:
        sys.exit("ABORTADO: GLSL corre en software (%s), no en GPU. Active la GPU del cuaderno." % info["gl_renderer"])
    mu = gpuinfo.Muestreador().__enter__()
    res = {"entorno": info, "medidas": []}
    from PIL import Image
    for sp, frames in (CASOS[:1] if a.quick else CASOS):
        spec = json.loads((ROOT / sp).read_text())
        for f in ([144] if a.quick else frames):
            t0 = time.time()
            rec, img = bench(spec, f, 1.0, a.reps, {"name": "base"}); rec["gl"] = info["gl_renderer"]
            rec["gpu"] = mu.resumen(t0, time.time())
            res["medidas"].append(rec); print(json.dumps(rec, ensure_ascii=False), flush=True)
            Image.fromarray(img).save(out / f"{spec['id']}_f{f:03d}.png")
            (out / "gpu_bench.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    if a.sostenido and not a.quick:
        from studio.render.calidad_temporal import comparar
        from studio.render.shot import render_shot
        spec = json.loads((ROOT / CASOS[0][0]).read_text()); dirs = {}
        for isc in (1.0, 0.5):
            sp = dict(spec, internal_scale=isc); fr_s = list(range(96, 96 + a.sostenido))
            t0 = time.time()
            rep = render_shot(sp, out / "sostenido", frames=fr_s, labels=False, log=lambda m: None)
            tt = [rep["times_s"][str(i)] for i in fr_s if str(i) in rep.get("times_s", {})]
            dirs[isc] = Path(rep["dir"]) / "master"
            rec = {"prueba": "sostenido", "spec": spec["id"], "internal_scale": isc, "fotogramas": len(tt),
                   "pared_s": round(time.time() - t0, 1), "compile_s": rep.get("compile_s"), "primer_f_s": tt[0] if tt else None,
                   "s_mediana": round(sorted(tt[1:])[len(tt[1:]) // 2], 3) if len(tt) > 1 else None,
                   "s_ultimos10": round(sum(tt[-10:]) / max(1, len(tt[-10:])), 3), "gpu": mu.resumen(t0, time.time())}
            res["medidas"].append(rec); print(json.dumps(rec, ensure_ascii=False), flush=True)
            (out / "gpu_bench.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
        fr = lambda d: sorted(d.glob("f*.png"))  # noqa: E731
        q = comparar(fr(dirs[1.0]), fr(dirs[0.5])); q["prueba"] = "calidad_temporal 0.5 vs 1.0"
        res["medidas"].append(q); print(json.dumps(q), flush=True)
        (out / "gpu_bench.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    mu.__exit__()
    print("listo:", out, time.strftime("%H:%M:%S"))


if __name__ == "__main__":
    main()
