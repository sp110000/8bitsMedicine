"""Compilador curricular: estructura de un libro indexado → manifiesto maestro de serie (bysp.series/1).

Jerarquía: Asignatura → Capítulo (capítulo del libro) → Unidad (sección) → Episodio (subsección o sección).
Cada episodio queda «proposed» con objetivos de aprendizaje de la fuente, páginas de procedencia y licencia; la
serie no se produce hasta que dirección la revise y apruebe. No se generan guiones aquí.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .ingest import connect

OBJ_RE = re.compile(r"(?:you will be able to|serás capaz de|podrás)\s*:?", re.I)
BULLET = re.compile(r"^\s*[•·▪‣◦-]\s*")


def objectives(c, doc, page_start, page_end):
    """Objetivos de aprendizaje declarados por la fuente: viñetas que siguen a «you will be able to:» (las líneas de
    continuación en minúscula se unen a su viñeta; el primer renglón sin viñeta que empieza en mayúscula cierra)."""
    rows = c.execute("SELECT text FROM chunks WHERE doc=? AND CAST(page AS INTEGER) BETWEEN ? AND ? ORDER BY rowid LIMIT 8",
                     (doc, page_start, min(page_end, page_start + 1))).fetchall()
    txt = "\n".join(r["text"] for r in rows)
    m = OBJ_RE.search(txt)
    if not m:
        return []
    items = []
    for ln in txt[m.end():].split("\n"):
        ln = ln.strip()
        if not ln:
            continue
        if BULLET.match(ln):
            items.append(BULLET.sub("", ln))
        elif items and ln[:1].islower():
            items[-1] += " " + ln
        elif items:
            break
    return [re.sub(r"\s+", " ", x).strip()[:200] for x in items if len(x) >= 12][:8]


def _slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-")[:24]


def chapter_to_series(doc, chapter_match, series_id, subject, prefix, title=None, db=None, episode_level_offset=2):
    """chapter_match: texto (o regex) del título del capítulo en el TOC del libro."""
    c = connect(db)
    d = c.execute("SELECT * FROM documents WHERE id LIKE ?", (doc + "%",)).fetchone()
    if not d:
        raise ValueError(f"documento no indexado: {doc}")
    secs = [dict(r) for r in c.execute("SELECT * FROM sections WHERE doc=? ORDER BY idx", (d["id"],)).fetchall()]
    ch = next((s for s in secs if re.search(chapter_match, s["title"], re.I)), None)
    if not ch:
        raise ValueError(f"capítulo no encontrado: {chapter_match}")
    kids = lambda s: [x for x in secs if x["parent"] == s["idx"]]
    chapter_objectives = objectives(c, d["id"], ch["page_start"], ch["page_end"])
    units = []
    for k, u in enumerate(kids(ch), 1):
        if re.search(r"(key terms|chapter review|interactive link|review questions|critical thinking|references|"
                     r"chapter objectives|^introduction$)", u["title"].strip(), re.I):
            continue
        sub = [x for x in kids(u) if not re.search(r"(review|questions|key terms)", x["title"], re.I)]
        eps_src = sub or [u]
        eps = []
        for j, e in enumerate(eps_src, 1):
            eps.append({"id": f"{prefix}-U{len(units) + 1:02d}-E{j:02d}", "title": e["title"], "status": "proposed", "format": "educational_short",
                        "learning_objectives": objectives(c, d["id"], e["page_start"], e["page_end"]),
                        "source_refs": [{"doc": d["id"][:12], "title": d["title"], "license": d["license"],
                                         "pages": [e["page_start"], e["page_end"]], "section": e["title"]}],
                        "entities": [], "mechanisms": []})
        units.append({"id": f"{prefix}-U{len(units) + 1:02d}", "title": u["title"], "episodes": eps})
    c.close()
    return {"schema": "bysp.series/1", "id": series_id, "title": title or ch["title"], "subject": subject, "version": "0.1.0",
            "status": "draft", "defaults": {"format": "educational_short", "aspect": "9:16", "language": "es"},
            "sources": [{"id": d["id"][:12], "citation": f"{d['title']}" + (f", {d['edition']}" if d["edition"] else ""),
                         "license": d["license"], "url": d["source_url"]}],
            "chapters": [{"id": prefix, "title": ch["title"], "units": units,
                          "learning_objectives": chapter_objectives}],
            "provenance": {"generated_by": "studio.biblio.curriculum", "source_doc": d["id"], "chapter_pages": [ch["page_start"], ch["page_end"]],
                           "note": "títulos y objetivos en el idioma de la fuente; traducción y guion son pasos editoriales posteriores"}}


def save(series, path):
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(series, ensure_ascii=False, indent=1), encoding="utf-8")
    return p
