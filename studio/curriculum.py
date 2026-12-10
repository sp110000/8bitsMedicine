"""Motor de series: Asignatura → Unidad → Tema → Episodio (→ Escena → Evento en BioScene).
Importa un temario externo (JSON o CSV número;título;unidad) SIN inventar episodios ni renumerar:
los episodios importados quedan en estado «sin_guion» hasta que el médico aporte el contenido."""
from __future__ import annotations
import csv, io, json, time
from pathlib import Path
from .config import ROOT

CUR = ROOT / "data" / "curriculum"
FIELDS = ("number", "title", "unit", "objectives", "prerequisites", "script", "refs", "bioscene", "mkr",
          "review_state", "production_state", "version", "file", "modified")


def load(subject="embriologia"):
    return json.loads((CUR / f"{subject}.json").read_text(encoding="utf-8"))


def episodes(cur):
    for u in cur["units"]:
        for t in u["topics"]:
            for e in t["episodes"]:
                yield u, t, e


def import_syllabus(text, subject="embriologia", fmt="auto"):
    """Fusiona un temario: añade episodios que faltan; nunca sobrescribe ni renumera los existentes.
    Devuelve informe con conflictos (mismo número, distinto título) para revisión humana."""
    cur = load(subject)
    if fmt == "auto":
        fmt = "json" if text.lstrip().startswith(("[", "{")) else "csv"
    rows = json.loads(text) if fmt == "json" else [
        {"number": r[0], "title": r[1], "unit": r[2] if len(r) > 2 else "?"}
        for r in csv.reader(io.StringIO(text), delimiter=";") if r and r[0].strip().isdigit()]
    if isinstance(rows, dict):
        rows = rows.get("episodes", [])
    have = {e["number"]: e for _, _, e in episodes(cur)}
    added, conflicts = [], []
    for r in rows:
        n = int(r["number"]); title = str(r["title"]).strip()[:200]
        if n in have:
            if have[n]["title"].lower() != title.lower():
                conflicts.append({"number": n, "existing": have[n]["title"], "imported": title})
            continue
        unit = str(r.get("unit", "?"))[:20]
        u = next((x for x in cur["units"] if x["id"] == unit), None)
        if u is None:
            u = {"id": unit, "name": str(r.get("unit_name", unit))[:80], "topics": []}; cur["units"].append(u)
        if not u["topics"]:
            u["topics"].append({"id": f"{unit}.T?", "name": "(sin tema asignado)", "episodes": []})
        u["topics"][-1]["episodes"].append({"number": n, "title": title, "unit": unit, "objectives": [], "prerequisites": [],
                                            "refs": [], "bioscene": None, "mkr": None, "review_state": "sin_guion",
                                            "production_state": "pendiente", "version": None,
                                            "modified": time.strftime("%Y-%m-%d")})
        added.append(n)
    for u in cur["units"]:
        for t in u["topics"]:
            t["episodes"].sort(key=lambda e: e["number"])
    (CUR / f"{subject}.json").write_text(json.dumps(cur, ensure_ascii=False, indent=1), encoding="utf-8")
    return {"added": added, "conflicts": conflicts}
