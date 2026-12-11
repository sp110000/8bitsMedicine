"""Benchmark reproducible Fase A.1: s/fotograma del embrión CS16 v1.1 (y v1.0 como referencia) en vista previa (ss=1)
y cinematográfica (ss=2), 540×960, 6 fotogramas consecutivos a 24 fps. Uso: python scripts/fase_a1_benchmark.py OUT.json"""
import json, os, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.director import Director
P = json.loads((Path(__file__).resolve().parent.parent / "plans/cine3d_fase_a/fase_a1_validacion_cs16_v1_1.json").read_text())
res = {"cpu": os.cpu_count(), "frames": 6, "fps": 24, "size": [540, 960], "runs": {}}
for sid in ("N_lateral_izq", "A_lateral_izq", "L_latido", "Z_antes_lateral"):
    for ss in (1, 2):
        pl = json.loads(json.dumps(P)); sh = next(s for s in pl["shots"] if s["id"] == sid); sh["dur"] = 2.0; pl["shots"] = [sh]
        D = Director(pl, ss=ss); c = time.time(); D.frame(0.0); warm = time.time() - c; ts = []
        for f in range(1, 7):
            c = time.time(); D.frame(f / 24); ts.append(time.time() - c)
        res["runs"][f"{sid}_ss{ss}"] = {"warmup_s": round(warm, 2), "mean_s": round(float(np.mean(ts)), 3), "max_s": round(float(np.max(ts)), 3)}
        print(sid, ss, res["runs"][f"{sid}_ss{ss}"], flush=True)
Path(sys.argv[1]).write_text(json.dumps(res, indent=1))
