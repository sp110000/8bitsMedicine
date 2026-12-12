"""Fase A.5 · coste por fotograma (mediana de 3 tras un calentamiento) de: variantes artísticas A/B/C (mismos planos)
y C-1 v1.1 frente a v2 en las cuatro modalidades. CPU (llvmpipe) si no hay GPU: cifras relativas, no de producción.
Uso: python scripts/fase_a5_benchmark.py OUT.json"""
import json, statistics, sys, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.director import Director
from studio.cine3d.renderer import gl_info

P = Path("plans/cine3d_fase_a")


def bench(plan_file, ids=None, ss=2, n=3):
    plan = json.loads((P / plan_file).read_text()); D = Director(plan, ss=ss); tl, _ = D.timeline(); out = {}
    for t0, t1, s in tl:
        if ids and s["id"] not in ids: continue
        D.frame(t0 + 0.4)  # calentamiento (compilación del shader)
        ts = []
        for _ in range(n):
            c = time.time(); D.frame(t0 + 0.4); ts.append(time.time() - c)
        out[s["id"]] = round(statistics.median(ts), 3)
        print(plan_file, s["id"], out[s["id"]], flush=True)
    return out, plan["size"], plan.get("upscale", 2)


res = {"gl": gl_info(), "ss": 2, "repeticiones": 3, "arte": {}, "c1": {}}
for v in "ABC":
    t, size, up = bench(f"fase_a5_arte_{v}.json")
    res["arte"][v] = {"resolucion_interna": size, "escalado": up, "final": [size[0] * up, size[1] * up], "s_fotograma": t}
ids = [f"{v}_{m}_{c}" for v in ("v11", "v2") for m in "ABCD" for c in ("frontal", "nucleo")]
res["c1"], _, _ = bench("fase_a5_c1_v2.json", ids)
Path(sys.argv[1]).write_text(json.dumps(res, indent=1, ensure_ascii=False))
