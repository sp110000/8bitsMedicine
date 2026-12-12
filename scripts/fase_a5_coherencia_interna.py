"""Fase A.5 · coherencia espacial entre la superficie externa (v1.1 / v1.2) y las estructuras internas EXISTENTES
(cavidades cardíacas; tubo neural, notocorda, aorta, intestino, mesonefros, crestas gonadales; ojos). No deforma nada:
mide qué fracción de cada estructura queda fuera de la superficie corporal y la holgura mínima (u y mm).
Uso: python scripts/fase_a5_coherencia_interna.py OUT.json"""
import json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from studio.cine3d.masters import embryo_cs16 as M
from studio.cine3d.renderer import sample_volume

lo, hi, n = np.array([-26.0, -24.0, -14.0]), np.array([26.0, 28.0, 14.0]), 160


def walk(node, out):
    if isinstance(node, dict):
        if "prim" in node and node.get("mat"): out.append(node)
        for c in node.get("children", []): walk(c, out)


def pts(nd, k=400):
    rng = np.random.default_rng(0)
    if nd["prim"] == "ellipsoid":
        u = rng.normal(size=(k, 3)); u /= np.linalg.norm(u, axis=1, keepdims=True); return np.asarray(nd["c"]) + u * np.asarray(nd["r"])
    if nd["prim"] == "chain":
        P = np.asarray(nd["pts"]); return P  # eje (las secciones son mucho menores que la holgura)
    return np.zeros((0, 3))


res = {}
for ver in ("1.1", "1.2"):
    node, A = M.build({"heartbeat": False, "version": ver})
    D, _ = sample_volume(A["outer_node"], lo, hi, n)
    def sdf(P):
        q = (P - lo) / (hi - lo) * (n - 1); return map_coordinates(D, [q[:, 2], q[:, 1], q[:, 0]], order=1, mode="nearest")
    prims = []; walk(node, prims); mpu = A["mm_per_unit"]; r = {}
    for nd in prims:
        if nd["mat"] in ("embryo_skin",): continue
        P = pts(nd)
        if not len(P): continue
        d = sdf(P); key = nd["mat"]
        e = r.setdefault(key, {"n": 0, "fuera": 0, "holgura_min_u": 1e9})
        e["n"] += len(P); e["fuera"] += int((d > 0).sum()); e["holgura_min_u"] = round(min(e["holgura_min_u"], float(-d.max())), 3)
    for e in r.values():
        e["frac_fuera"] = round(e["fuera"] / e["n"], 4); e["holgura_min_mm"] = round(e["holgura_min_u"] * mpu, 3)
    res[ver] = r
res["nota"] = ("myocardium = cavidades cardíacas (elipsoides; el corazón va por fuera de `nest` y debe quedar bajo la pared); "
               "retina_pigment/lens = ojos, que se APOYAN sobre la superficie (su fracción «fuera» es esperable); "
               "el resto = ejes de los tubos internos. Holgura negativa = sobresale.")
Path(sys.argv[1]).write_text(json.dumps(res, indent=1, ensure_ascii=False)); print(json.dumps(res, indent=1, ensure_ascii=False))
