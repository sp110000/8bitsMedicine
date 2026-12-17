"""Banco GPU/CPU reproducible del motor 3D: MISMAS specs, resolución y parámetros científicos que en el contenedor CPU.
Funciona en cualquier máquina con EGL (NVIDIA en Colab/Kaggle gratuitos, o Mesa llvmpipe en CPU) y escribe un JSON
comparable con output/v11/state/motor3d_bench.jsonl.

    python3 scripts/gpu_bench.py [--out resultados_gpu] [--reps 3] [--quick]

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
    a = ap.parse_args(); out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    import moderngl
    info = {"gpu": gpu_info(), "python": platform.python_version(), "maquina": platform.machine()}
    try:
        c = moderngl.create_standalone_context(backend="egl"); info["gl_renderer"] = c.info["GL_RENDERER"]; c.release()
    except Exception as e:
        info["gl_renderer"] = f"error: {e}"
    print(json.dumps(info, ensure_ascii=False), flush=True)
    res = {"entorno": info, "medidas": []}
    from PIL import Image
    for sp, frames in (CASOS[:1] if a.quick else CASOS):
        spec = json.loads((ROOT / sp).read_text())
        for f in ([144] if a.quick else frames):
            rec, img = bench(spec, f, 1.0, a.reps, {"name": "base"}); rec["gl"] = info["gl_renderer"]
            res["medidas"].append(rec); print(json.dumps(rec, ensure_ascii=False), flush=True)
            Image.fromarray(img).save(out / f"{spec['id']}_f{f:03d}.png")
            (out / "gpu_bench.json").write_text(json.dumps(res, ensure_ascii=False, indent=1))
    print("listo:", out, time.strftime("%H:%M:%S"))


if __name__ == "__main__":
    main()
