"""Estimación de cómputo basada SÓLO en mediciones registradas (data/benchmarks/render_v11.jsonl).

Cada render real añade una línea (mundo, perfil, resolución, supermuestreo, pasos, s/fotograma, RAM, máquina).
La estimación escala por número de píxeles internos desde la medición más parecida y declara su base:
  «medida»   — misma configuración ya medida en esta clase de máquina
  «escalada» — mismo mundo/perfil, otra resolución (escala lineal por píxeles: aproximación declarada)
  «sin datos» — no hay medición: no se inventa una cifra (est_s = None)
"""
from __future__ import annotations

import json
import os
import platform
import shutil
import time
from pathlib import Path

from .manifest import ROOT

BENCH = ROOT / "data" / "benchmarks" / "render_v11.jsonl"


def host_class():
    """Clase de máquina: misma CPU/núcleos/GPU → mediciones comparables."""
    gpu = "nvidia" if shutil.which("nvidia-smi") else "cpu-llvmpipe"
    return os.environ.get("BYSP_HOST_CLASS") or f"{platform.machine()}-{os.cpu_count()}c-{gpu}"


def record(rep, world, profile="cinematic", note=None, path=BENCH):
    """Registra un informe de render_shot (sólo si midió fotogramas)."""
    if not rep.get("mean_s_per_frame"):
        return None
    ts = sorted(rep.get("times_s", {}).values())
    row = {"date": time.strftime("%Y-%m-%d"), "host": host_class(), "world": world, "profile": profile,
           "size": rep["size"], "ss": rep["ss"], "steps": rep.get("spec", {}).get("steps"), "frames": len(ts),
           "mean_s_per_frame": rep["mean_s_per_frame"], "p95_s_per_frame": ts[int(0.95 * (len(ts) - 1))] if ts else None,
           "compile_s": rep.get("compile_s"), "peak_rss_mb": rep.get("peak_rss_mb"), "shot": rep.get("hash"), "note": note}
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return row


def _rows(path=BENCH):
    if not path.exists():
        return []
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x.strip()]


def per_frame(world, profile, size, ss, steps=None, host=None, path=BENCH):
    """→ (s_por_fotograma | None, base, medición usada)."""
    host = host or host_class()
    px = size[0] * size[1] * ss * ss
    rows = [r for r in _rows(path) if r["world"] == world and r["profile"] == profile and r["host"] == host and r["frames"] >= 3]
    if not rows:
        return None, "sin datos", None
    exact = [r for r in rows if list(r["size"]) == list(size) and r["ss"] == ss and (steps is None or r.get("steps") == steps)]
    if exact:
        r = max(exact, key=lambda r: r["frames"])
        return r["mean_s_per_frame"], "medida", r
    r = min(rows, key=lambda r: abs(r["size"][0] * r["size"][1] * r["ss"] ** 2 - px))
    k = px / (r["size"][0] * r["size"][1] * r["ss"] ** 2)
    return round(r["mean_s_per_frame"] * k, 3), "escalada", r


def summarize(items):
    """items: [{est_s, basis}] → totales y desglose por base (para el informe del plan)."""
    known = [i["est_s"] for i in items if i.get("est_s") is not None]
    unknown = sum(1 for i in items if i.get("est_s") is None)
    by = {}
    for i in items:
        by[i.get("basis", "?")] = by.get(i.get("basis", "?"), 0) + 1
    tot = sum(known)
    return {"known_s": round(tot, 1), "known_h": round(tot / 3600, 2), "unestimated_items": unknown, "basis": by,
            "host": host_class(), "note": "estimación a partir de mediciones registradas; no incluye colas ni fallos"}
