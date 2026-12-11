"""Benchmark reproducible y pequeño (Fase A): s/fotograma del plano de validación CS16 (V08, embrión completo
con latido) en vista previa (ss=1) y calidad cinematográfica (ss=2), 540×960, N fotogramas consecutivos a 24 fps.
Uso: python scripts/fase_a_benchmark.py OUT.json [--n 6]"""
import argparse, json, os, platform, subprocess, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.director import Director
from studio.cine3d.library import compose
import numpy as np

ap = argparse.ArgumentParser(); ap.add_argument("out"); ap.add_argument("--n", type=int, default=6); a = ap.parse_args()
plan = json.loads((Path(__file__).resolve().parent.parent / "plans/cine3d_fase_a/fase_a_validacion_cs16.json").read_text())
_, A, _ = compose(plan["scenes"]["emb"])
plan["shots"] = [s for s in plan["shots"] if s["id"] == "V08_P01_composicion"]
plan["shots"][0]["dur"] = 2.0
plan["shots"][0]["mechanism"]["params"]["vessel"] = [np.round(q, 3).tolist() for q in A["e.aorta_path"]]
res = {"cpu": os.cpu_count(), "python": platform.python_version(), "frames": a.n, "fps": 24, "size": [540, 960], "runs": {}}
try:
    res["gl"] = subprocess.run(["glxinfo", "-B"], capture_output=True, text=True).stdout.split("renderer string:")[1].splitlines()[0].strip()
except Exception:
    res["gl"] = "desconocido"
for ss in (1, 2):
    D = Director(copy := json.loads(json.dumps(plan)), ss=ss)
    c = time.time(); D.frame(0.0); warm = time.time() - c  # compilación del shader + primer fotograma
    ts = []
    for f in range(1, a.n + 1):
        c = time.time(); D.frame(f / 24); ts.append(time.time() - c)
    res["runs"][f"ss{ss}"] = {"warmup_s": round(warm, 2), "s_per_frame_mean": round(float(np.mean(ts)), 3),
                              "s_per_frame_max": round(float(np.max(ts)), 3), "per_frame": [round(x, 3) for x in ts]}
    print(ss, res["runs"][f"ss{ss}"], flush=True)
Path(a.out).write_text(json.dumps(res, indent=1, ensure_ascii=False))
